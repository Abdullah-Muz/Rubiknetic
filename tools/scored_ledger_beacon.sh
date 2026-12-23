#!/bin/bash
# Ledger beacon for the G4 scored run (crash-prep section 3.1; review of the crash rules, finding 7; PROPOSAL; not a
# frozen path). Written 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened. UNTESTED when committed
# (laptop on battery, no test run allowed); test: tools/test_scored_ledger_beacon.py (FREEZE_COMMIT_EDITS.md 2.10).
#
# Why: the STARTS.txt hash chain does not show a cut end (integrity.py:144), so deleting the last record and its
# ledger line before the next start would not be visible. This pushes, after every change, the line counts and
# SHA-256 of STARTS.txt and LEDGER.txt to GitHub from a SEPARATE worktree (branch g4-scored-evidence, never the main
# checkout). GitHub's push times are an outside record: a later file with fewer lines, or another hash for the same
# count, shows a removal. It shows how many tours are done, never how they went (no record is read).
#
# Run by the user in Git Bash on Windows (Windows git; WSL git cannot follow a Windows worktree's .git file), started
# before the first scored start, beside the recorder; it ends by itself when STOP_FILE exists (the recorder's stop
# file, created after the last re-run). Because it runs on the Windows side, its heartbeat file also goes on while
# WSL is down (crash-prep 3.1 item 4): one line per period with the UTC time and Windows' free memory, kept outside the
# repository and not pushed.
#
# usage: scored_ledger_beacon.sh RESULTS_DIR EVIDENCE_WORKTREE STOP_FILE [PERIOD_S=60] [HEARTBEAT_FILE]
#   e.g. bash tools/scored_ledger_beacon.sh /c/dev/Rubiknetic/experiments/E9_scored_g4/results \
#        /c/dev/Rubiknetic_wt_scored_evidence /c/dev/g4_scored_evidence/STOP 60 /c/dev/g4_scored_evidence/windows_heartbeat.txt
# Reads only STARTS.txt and LEDGER.txt of RESULTS_DIR; writes only EVIDENCE_WORKTREE/scored_run/LEDGER_BEACON.txt (and
# its commits) and HEARTBEAT_FILE. BEACON_ONCE=1: one cycle, then exit (tests). Exit: 0 ended; 2 refused.
set -uo pipefail
[ $# -ge 3 ] || { echo "usage: $0 RESULTS_DIR EVIDENCE_WORKTREE STOP_FILE [PERIOD_S] [HEARTBEAT_FILE]" >&2; exit 2; }
RES=$1; WT=$2; STOP=$3; PERIOD=${4:-60}; HB=${5:-}
BRANCH=g4-scored-evidence
REL=scored_run/LEDGER_BEACON.txt
die() { echo "REFUSED: $*" >&2; exit 2; }
[ "$(git -C "$WT" rev-parse --abbrev-ref HEAD 2> /dev/null)" = "$BRANCH" ] || die "$WT is not a worktree on $BRANCH"
case "$(cd "$WT" && pwd -P)/" in "$(cd "$RES/.." 2> /dev/null && pwd -P)"/*) die "the worktree lies inside the run's folder";; esac
[ -z "$HB" ] || case "$HB" in "$RES"/*) die "the heartbeat file lies inside the results folder";; esac
mkdir -p "$WT/scored_run"

state() {
  local out="" f
  for f in STARTS.txt LEDGER.txt; do
    if [ -f "$RES/$f" ]; then
      out="$out $f $(grep -c '' "$RES/$f") $(sha256sum "$RES/$f" | cut -c1-64)"
    else
      out="$out $f 0 -"
    fi
  done
  echo "${out# }"
}

free_kb() {   # Windows' free memory (kB); "?" when it cannot be read
  local v
  v=$(powershell.exe -NoProfile -Command "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory" 2> /dev/null | tr -d '\r ')
  echo "${v:-?}"
}

LAST=$(tail -1 "$WT/$REL" 2> /dev/null | cut -d' ' -f2-)
PENDING=0                       # commits not yet on GitHub (also from an earlier run of this script) are pushed first
AHEAD=$(git -C "$WT" rev-list --count "origin/$BRANCH..HEAD" 2> /dev/null || echo 1)
[ "$AHEAD" = 0 ] || PENDING=1
while [ ! -e "$STOP" ]; do
  [ -z "$HB" ] || echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) windows_free_kb $(free_kb)" >> "$HB"
  S=$(state)
  if [ "$S" != "$LAST" ]; then
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $S" >> "$WT/$REL"
    if git -C "$WT" add "$REL" && git -C "$WT" commit -q -m "scored-run beacon: $S"; then
      LAST=$S
      PENDING=1
    else
      echo "beacon: commit failed; retried at the next cycle" >&2
    fi
  fi
  if [ "$PENDING" = 1 ]; then
    if git -C "$WT" push -q origin "$BRANCH" 2> /dev/null; then PENDING=0; else echo "beacon: push failed; retried at the next cycle" >&2; fi
  fi
  [ "${BEACON_ONCE:-0}" = 1 ] && exit 0
  sleep "$PERIOD"
done
echo "beacon ended: $STOP exists"
exit 0
