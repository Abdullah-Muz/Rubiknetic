#!/bin/bash
# Ledger beacon for the G4 scored run (crash-prep section 3.1; review of the crash rules, finding 7, and its closure
# check, question 4; PROPOSAL; not a frozen path). Written 2026-12-23 while PR3's start 3 ran, before any PR3 record
# was opened. Tests: tools/test_scored_ledger_beacon.py (FREEZE_COMMIT_EDITS.md 2.10; a local throwaway remote only).
#
# Why: the STARTS.txt hash chain does not show a cut end (integrity.py:144), so deleting the last record and its
# ledger line before the next start would not be visible. This pushes a sealed note of STARTS.txt and LEDGER.txt to
# GitHub from a SEPARATE worktree (branch g4-scored-evidence, never the main checkout). GitHub's copy is an outside
# record: after the run the secret is published, and tools/check_ledger_beacon.py shows whether every sealed note
# matches a beginning of the final files (both are append-only); a note that matches none shows a removal or a change.
#
# What is pushed, and when (closure check, question 4): at FIXED times, every PUSH_EVERY_S seconds counted from
# 1970-01-01 UTC (default 10800 s: 00:00, 03:00, ... UTC), whatever happened, one line "UTC SEAL", where
# SEAL = SHA-256 of "SECRET UTC STATE" and STATE = "STARTS.txt <lines> <sha256> LEDGER.txt <lines> <sha256>" (an
# absent or empty file: "<name> 0 -"). Neither the times nor the lines show how many tours are done or how they went
# until the secret is published (with the final counts) after the run; no record is read. The secret is a random
# number in SECRET_FILE, made by this script when absent; it is kept outside the repository, the worktree and the
# results folder, and never pushed.
#
# A file read while it is being written: only whole lines (up to the last newline) are sealed, and the two files are
# read one after the other, so a note is still a beginning of each final file. A file changed in place by any other
# way while it is read (not done by run.py, which appends) could seal a state that later looks like tampering; such a
# mismatch is reported with its time and judged against the run's logs, not taken as proof by itself.
#
# Run by the user in Git Bash on Windows (Windows git; WSL git cannot follow a Windows worktree's .git file), started
# before the first scored start, beside the recorder; it ends by itself when STOP_FILE exists (the recorder's stop
# file, created after the last re-run), with one last note and push. The heartbeat (one line every HB_PERIOD_S
# seconds, default 60, with the UTC time and Windows' free memory; kept outside the repository and not pushed) runs
# in its own background loop, so a stuck push cannot stop it, and it goes on while WSL is down (crash-prep 3.1 item 4).
# A push gets PUSH_TIMEOUT_S seconds (default 300), no password prompt (GIT_TERMINAL_PROMPT=0, GCM_INTERACTIVE=never)
# and no automatic gc; a failed push is retried at the next fixed time.
#
# usage: scored_ledger_beacon.sh RESULTS_DIR EVIDENCE_WORKTREE STOP_FILE SECRET_FILE [PUSH_EVERY_S=10800] [HEARTBEAT_FILE]
#   e.g. bash tools/scored_ledger_beacon.sh /c/dev/Rubiknetic/experiments/E9_scored_g4/results \
#        /c/dev/Rubiknetic_wt_scored_evidence /c/dev/g4_scored_evidence/STOP /c/dev/g4_scored_evidence/BEACON_SECRET \
#        10800 /c/dev/g4_scored_evidence/windows_heartbeat.txt
# Reads only STARTS.txt and LEDGER.txt of RESULTS_DIR; writes only EVIDENCE_WORKTREE/scored_run/LEDGER_BEACON.txt (and
# its commits), SECRET_FILE (once) and HEARTBEAT_FILE. BEACON_ONCE=1: one note and one heartbeat line now, then exit
# (tests). Exit: 0 ended; 2 refused.
set -uo pipefail
[ $# -ge 4 ] || { echo "usage: $0 RESULTS_DIR EVIDENCE_WORKTREE STOP_FILE SECRET_FILE [PUSH_EVERY_S] [HEARTBEAT_FILE]" >&2; exit 2; }
RES=$1; WT=$2; STOP=$3; SECRET_FILE=$4; EVERY=${5:-10800}; HB=${6:-}
HB_PERIOD=${HB_PERIOD_S:-60}; PUSH_TIMEOUT=${PUSH_TIMEOUT_S:-300}
BRANCH=g4-scored-evidence
REL=scored_run/LEDGER_BEACON.txt
export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never
G() { git -c gc.auto=0 -C "$WT" "$@"; }
die() { echo "REFUSED: $*" >&2; exit 2; }
inside() { case "$1/" in "$2"/*) return 0;; esac; return 1; }
[[ "$EVERY" =~ ^[0-9]+$ ]] && [ "$EVERY" -ge 1 ] || die "PUSH_EVERY_S must be a whole number of seconds >= 1"
[ "$(G rev-parse --abbrev-ref HEAD 2> /dev/null)" = "$BRANCH" ] || die "$WT is not a worktree on $BRANCH"
RUNDIR=$(cd "$RES/.." 2> /dev/null && pwd -P) || die "cannot open the folder above $RES"
WTP=$(cd "$WT" && pwd -P)
inside "$WTP" "$RUNDIR" && die "the worktree lies inside the run's folder"
SDIR=$(cd "$(dirname "$SECRET_FILE")" 2> /dev/null && pwd -P) || die "the secret file's folder does not exist"
{ inside "$SDIR" "$WTP" || inside "$SDIR" "$RUNDIR"; } && die "the secret file lies inside the worktree or the run's folder"
[ -z "$HB" ] || ! inside "$HB" "$RES" || die "the heartbeat file lies inside the results folder"
if [ ! -s "$SECRET_FILE" ]; then
  (umask 077; head -c 64 /dev/urandom | sha256sum | cut -c1-64 > "$SECRET_FILE") || die "cannot write $SECRET_FILE"
fi
SECRET=$(head -1 "$SECRET_FILE")
[[ "$SECRET" =~ ^[0-9a-f]{64}$ ]] || die "$SECRET_FILE does not hold one 64-digit hex number"
mkdir -p "$WT/scored_run"
TMP=$(mktemp) || die "no temporary file"

state() {   # whole lines only: a copy is taken, and a last line without its newline is left out
  local out="" f n
  for f in STARTS.txt LEDGER.txt; do
    if [ -f "$RES/$f" ] && cp "$RES/$f" "$TMP" 2> /dev/null; then
      if [ -s "$TMP" ] && [ -n "$(tail -c1 "$TMP")" ]; then head -n -1 "$TMP" > "$TMP.w"; mv "$TMP.w" "$TMP"; fi
      n=$(grep -c '' "$TMP")
      if [ "$n" = 0 ]; then out="$out $f 0 -"; else out="$out $f $n $(sha256sum "$TMP" | cut -c1-64)"; fi
    else
      out="$out $f 0 -"
    fi
  done
  echo "${out# }"
}

free_kb() {   # Windows' free memory (kB); "?" when it cannot be read
  local v
  v=$(timeout 30 powershell.exe -NoProfile -Command "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory" 2> /dev/null | tr -d '\r ')
  echo "${v:-?}"
}
heartbeat() { [ -z "$HB" ] || echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) windows_free_kb $(free_kb)" >> "$HB"; }

note() {   # one sealed line, committed; then every commit not yet on the remote is pushed
  local t s seal
  t=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  s=$(state)
  seal=$(printf '%s %s %s' "$SECRET" "$t" "$s" | sha256sum | cut -c1-64)
  echo "$t $seal" >> "$WT/$REL"
  G add "$REL" && G commit -q -m "scored-run beacon" || echo "beacon: commit failed at $t; the line is committed with the next" >&2
  if [ "$(G rev-list --count "origin/$BRANCH..HEAD" 2> /dev/null || echo 1)" != 0 ]; then
    timeout "$PUSH_TIMEOUT" git -c gc.auto=0 -C "$WT" push -q origin "$BRANCH" 2> /dev/null \
      || echo "beacon: push failed or timed out at $t; retried at the next fixed time" >&2
  fi
}

if [ "${BEACON_ONCE:-0}" = 1 ]; then
  heartbeat
  note
  rm -f "$TMP"
  exit 0
fi
HB_PID=
if [ -n "$HB" ]; then
  ( while [ ! -e "$STOP" ]; do heartbeat; sleep "$HB_PERIOD"; done ) &
  HB_PID=$!
fi
trap '[ -z "$HB_PID" ] || kill "$HB_PID" 2> /dev/null; rm -f "$TMP"' EXIT
while [ ! -e "$STOP" ]; do
  now=$(date +%s)
  next=$(( (now / EVERY + 1) * EVERY ))
  while [ ! -e "$STOP" ] && [ "$(date +%s)" -lt "$next" ]; do
    left=$(( next - $(date +%s) ))
    sleep $(( left < 10 ? (left > 0 ? left : 0) : 10 ))
  done
  [ -e "$STOP" ] && break
  note
done
note                            # the last note, after the stop file: the run is over, so its time shows nothing
echo "beacon ended: $STOP exists"
exit 0
