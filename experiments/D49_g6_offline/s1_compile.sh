#!/bin/bash
# D49 S1 compile launcher (G6 stage S1; UNSCORED; PREPARED, NOT RUN; DRAFT PROPOSAL).
#
# Would compile 12 plan specs of s0_dryrun/specs (draft v3.1 §4.1, S1 part 1): the 10 S0 stage-S specs (spec_938000-938009.json:
# random_scramble(10, draw), draws registered as offline planning only, README §15.3) and 2 long ones (spec_880020 and spec_880021.json:
# random states, 105 and 96 operations, development draws, never G6 trial draws) with
#   g6_compile.py --specs <12 specs> --keep OUTDIR/plans --out OUTDIR/summary.json --workers 3 --confirm-compile
# (G4 round-2 compile semantics: k 8, ranks 5/6/8 excluded, 10 mm stand gate, P1 0.2 rad; README §10.1), after a
# --dry-run preflight of the same specs, with the compile's stdout/stderr going through the run_logged copy in this
# folder (run_logged.sh) into OUTDIR/s1_compile.log, so a compile worker left behind cannot hang the launcher.
# A real compile needs MuJoCo kinematics: about 4.6-6.1 CPU-h, 2.0-2.6 h wall on 3 workers, about 2 GB RSS
# (INFERENCE, s0_dryrun/compile_dryrun_cli.txt for the ten, plus 1.3-1.8 CPU-h for the two). It has NEVER run through this launcher.
#
# It REFUSES (exit 2, nothing written) unless ALL of these hold, checked in this order:
#   R1 --confirm-compile is given (prepared only);
#   R2 --approval P-NNN names a row "| P-NNN | ..." of the committed HEAD:docs/DECISION_LOG.md (the log this launch
#      runs with; not the working copy, not another branch); that row mentions G6, says approved
#      without a word that takes it back, is the only row with that number, and ends with the cell "APPROVED (USER DECISION yyyy-mm-dd)";
#   R3 G4 is signed off: a committed docs/DECISION_LOG.md (HEAD only) holds the one agreed sign-off row as the last
#      row that begins like a sign-off, and its freeze commit exists here (the rule of rubiknetic.g6.g4_freeze P7).
#      No PILOT_DONE file is looked at: run_pilot.sh writes it for every exit code, also after a crash (PR3, 2026-12-23);
#   R4 no G4 (or other MuJoCo / G6) job runs: no /proc/*/cmdline matching seq_tour.py, a run.py, run_pilot.sh,
#      compile_batch.py, *replay.py, inject.py, run_stage0.sh, plan_provenance.py, g6_compile.py, g6_exec.py,
#      c13_probe.sh, and no process that carries the marker of a G4 or G6 runner in its environment
#      (E9_SCORED_G4_RESULTS, D49_G6_RESULTS: a worker left behind by a dead runner has no telling command line). Checked again
#      just before the compile; g6_compile.py also checks on its own;
#   R5 the checkout is clean: `git status --porcelain` (untracked files included) is empty; if git cannot read the tree
#      (WSL git cannot follow a Windows worktree link, so git.exe through WSL interop is tried) it refuses;
#   R6 OUTDIR does not exist or is empty;
#   R7 the 12 spec files exist with the SHA-256s pinned below (the files the approval is about);
#   R8 the g6_compile.py --dry-run preflight reports no problem (exit 0).
#
# Usage (WSL; any working directory; the checkout is this script's ../..):
#   bash experiments/D49_g6_offline/s1_compile.sh --approval P-NNN --confirm-compile OUTDIR
# Environment: S1_PY (/home/fwdev/.venvs/rubiknetic/bin/python).
#   Tests only, honoured ONLY together with S1_COMPILE_CMD (a fake compile command called with g6_compile.py's
#   arguments; no MuJoCo): S1_REPO (checkout root), S1_PROC (/proc stand-in). Any of these
#   set without S1_COMPILE_CMD is itself a refusal.
# Exit: 0 compiled, every plan ok; 1 the compile ran with a failed plan or G6 gate (or crashed); 2 refused here;
# 3 g6_compile.py itself refused (its exit 2 or 3: a plan file appeared, or another job started); 130 interrupted.
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/run_logged.sh"

refuse() { echo "s1_compile REFUSED: $*" >&2; exit 2; }

CONFIRM=0
APPROVAL=""
OUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --confirm-compile) CONFIRM=1 ;;
    --approval) [ $# -ge 2 ] || refuse "--approval needs a decision-log id (P-NNN)"; APPROVAL=$2; shift ;;
    --approval=*) APPROVAL=${1#--approval=} ;;
    -*) refuse "unknown option $1" ;;
    *) [ -z "$OUT" ] || refuse "more than one OUTDIR given"; OUT=$1 ;;
  esac
  shift
done

FAKE=${S1_COMPILE_CMD:-}
if [ -z "$FAKE" ]; then
  for v in S1_REPO S1_PROC; do
    [ -z "${!v:-}" ] || refuse "$v is a test-only override (honoured only with S1_COMPILE_CMD); unset it"
  done
fi
ROOT=${S1_REPO:-$(cd "$HERE/../.." && pwd)}
PROC=${S1_PROC:-/proc}
PY=${S1_PY:-/home/fwdev/.venvs/rubiknetic/bin/python}
WORKERS=3
SPEC_DIR=experiments/D49_g6_offline/s0_dryrun/specs
SPECS_SHA256="
spec_938000.json 53c514c5527ac96878e0bf2cc5f7788c9c0b43ec284bcfcbca5981505c8af10e
spec_938001.json 308c3a5d15597b1452cb8192ecf8ccbad2a190b40ec1216f939a0e8663e3c196
spec_938002.json 800934d59b8fb280932323b92465f3fe7167a11761627e68e589a3f458bf754c
spec_938003.json 188119dfb1bd78e95d7a07e7060e4845d2c3a8d1fb905c1e83e8fa028fcf6cb1
spec_938004.json 7cb6bcded77a0280976dc2997cb7621d93429a846aabe5109aa0b4d3da7dbc19
spec_938005.json 32b9bc84102252b74014ca3192f2f8f57e1d44eef328a4291be0a5847478183e
spec_938006.json 3bb2287c6e3511816db4454d206516f508b08636815502056d1a99fadabdf3db
spec_938007.json aa0a6862f107a2824afa7701195245d6a5187166d2aea40e586dace39126f01f
spec_938008.json 9fba08374c05a916c688dc4b102826fca346edf600adbeb4558f90337dfd0341
spec_938009.json f45cb3abbb70908b722d4a98b0917c2c3a32f8e6dd41cebcb86515c40972db86
spec_880020.json c2d381ba45dd4ecc8c4817c086a76e36737d62b35badc8e1380ac8021b00ecf3
spec_880021.json 45cc969d0200f14cae47e4232e129711d8cb5fab06c510685e20c54a16850458
"
JOB_RE='seq_tour\.py|(^|[ /])run\.py( |$)|run_pilot\.sh|compile_batch\.py|replay\.py|inject\.py|run_stage0\.sh|plan_provenance\.py|g6_compile\.py|g6_exec\.py|c13_probe\.sh'

# ---- R1 --------------------------------------------------------------------------------------------------------------
[ -n "$OUT" ] || refuse "usage: s1_compile.sh --approval P-NNN --confirm-compile OUTDIR"
[ "$CONFIRM" = 1 ] || refuse "prepared only: S1 compiles after PR2 has ended, on a user-approved occasion, with no tour running (README §16); pass --confirm-compile"

# ---- git access (needed by R2 and R3 for HEAD:docs/DECISION_LOG.md and by R5) -------------------------------------------------
GIT=()
GIT_ERR=""
if GIT_ERR=$(git --no-optional-locks -C "$ROOT" rev-parse --verify HEAD 2>&1 > /dev/null); then
  GIT=(git --no-optional-locks -C "$ROOT")
elif [ -z "$FAKE" ] && command -v git.exe > /dev/null 2>&1 && command -v wslpath > /dev/null 2>&1; then
  WROOT=$(wslpath -w "$ROOT" 2>&1) || WROOT=""
  if [ -n "$WROOT" ] && EXE_ERR=$(git.exe --no-optional-locks -C "$WROOT" rev-parse --verify HEAD 2>&1 > /dev/null); then
    GIT=(git.exe --no-optional-locks -C "$WROOT")
  else
    GIT_ERR="git: ${GIT_ERR:-no output}; git.exe: ${EXE_ERR:-wslpath gave no Windows path}"
  fi
fi

# ---- R2 approval row -------------------------------------------------------------------------------------------------
[ -n "$APPROVAL" ] || refuse "no --approval P-NNN given: S1 machine time needs a DECISION_LOG row (decision brief G-12)"
[[ "$APPROVAL" =~ ^P-[0-9]+$ ]] || refuse "--approval '$APPROVAL' is not a decision-log id of the form P-NNN"
ROW=""
ROW_SRC=""
[ ${#GIT[@]} -gt 0 ] || refuse "cannot read the git state of $ROOT, so the committed docs/DECISION_LOG.md is unknown ($(echo "$GIT_ERR" | tr -d '\r' | head -3 | tr '\n' ' '))"
ROW=$("${GIT[@]}" show HEAD:docs/DECISION_LOG.md 2> /dev/null | tr -d '\r' | grep -E "^\| $APPROVAL \|")      # committed, and the same log as in R3
[ -n "$ROW" ] && ROW_SRC="HEAD:docs/DECISION_LOG.md (committed)"
[ -n "$ROW" ] || refuse "approval $APPROVAL is not a row of the committed docs/DECISION_LOG.md at HEAD"
[[ "$ROW" == *G6* ]] || refuse "decision-log row $APPROVAL does not mention G6; name the row that approves the S1 compile"
[ "$(wc -l <<< "$ROW")" = 1 ] || refuse "the decision log has more than one row with the number $APPROVAL; which one counts is not guessed"
grep -qi "approved" <<< "$ROW" || refuse "decision-log row $APPROVAL does not say approved"
! grep -qiE "not approved|to be approved|not yet|withdrawn|revoked|rejected|refused|deferred|denied|superseded|conditional|in principle|unless|subject to|standing approval|\b(open|pending|proposed|proposal)\b" <<< "$ROW" \
  || refuse "decision-log row $APPROVAL is not an approval: ${ROW:0:160}"
YES_RE='\|[[:space:]]*\**APPROVED \(USER DECISION [0-9]{4}-[0-9]{2}-[0-9]{2}\)\**[[:space:]]*\|[[:space:]]*$'
[[ "$ROW" =~ $YES_RE ]] || refuse "decision-log row $APPROVAL: its last cell is not 'APPROVED (USER DECISION yyyy-mm-dd)', the user's own yes"

# ---- R3 G4 signed off (committed text only) ------------------------------------------------------------------------------
[ ${#GIT[@]} -gt 0 ] || refuse "cannot read the git state of $ROOT, so the G4 sign-off is unknown ($(echo "$GIT_ERR" | tr -d '\r' | head -3 | tr '\n' ' '))"
FREEZE_RE='freeze commit [0-9a-f]{40}'
# The one agreed text (FREEZE_COMMIT_EDITS.md section 2.10, ad2f1dd7), the same rule as g4_freeze.signoff_problems: the last row that begins like a sign-off
# must be this text, and its number used once. A sign-off is taken back only by changing its own row; later rows give a warning, never a refusal.
AGREED='^\| P-[0-9]+ \| \*\*G4 signed off; freeze commit [0-9a-f]{40}\.\*\* G4 SIGNED OFF: PASS in simulation \(c1 one-layer receives only, narrowed after PR2\), with the limitations of the G4 report \| \*\*APPROVED \(USER DECISION [0-9]{4}-[0-9]{2}-[0-9]{2}\)\*\* \|$'
TAKEN_BACK='supersed|withdr[ae]w|revok|retract|rescind|cancel|annul|overturn|no longer|any ?more|not signed off|void|mistake|error|suspend|replac|reopen|open again'
signoff_of() {  # stdin: a decision log; prints the sign-off row that stands
  local log last n pid
  log=$(LC_ALL=C grep -E '^\| P-[0-9]+ \|')               # LC_ALL=C: the same characters count as in Python, whatever the language of the system
  last=$(LC_ALL=C grep -niE '^\| P-[0-9]+ \| [[:blank:]*]*G4[[:blank:]*]+signed[ -]?off' <<< "$log" | tail -1)
  n=${last%%:*}
  last=${last#*:}
  LC_ALL=C grep -qE "$AGREED" <<< "$last" || return 1
  pid=$(grep -oE 'P-[0-9]+' <<< "$last" | head -1)
  [ "$(grep -cE "^\| $pid \|" <<< "$log")" = 1 ] || return 1
  tail -n +$((n + 1)) <<< "$log" | grep -iE "\b$pid\b|\bG4\b[^|]{0,60}\b(sign(ed)?[ -]?off|gate|open)" | grep -iE "$TAKEN_BACK" \
    | sed -E "s/^\| (P-[0-9]+) .*/WARNING: row \1 talks about the G4 sign-off $pid in words that may take it back. It does not count: a sign-off is taken back only by changing its own row/" >&2
  echo "$last"
}
SIGNOFF=""
SIGNOFF_SRC=""
for rev in HEAD; do                                      # the log this launch runs with, and no other: a row changed here must not be found unchanged on main
#                                                          (review F1; builder and freeze pin read HEAD as well)
  LOG_TEXT=$("${GIT[@]}" show "$rev:docs/DECISION_LOG.md" 2> /dev/null | tr -d '\r')
  SIGNOFF=$(signoff_of <<< "$LOG_TEXT")
  [ -n "$SIGNOFF" ] && SIGNOFF_SRC="$rev:docs/DECISION_LOG.md" && break
done
[ -n "$SIGNOFF" ] || refuse "G4 is not signed off: no committed decision-log row holds the one agreed text with 'G4 signed off; freeze commit <40-hex>' as the last sign-off row (a PILOT_DONE file proves nothing)"
FREEZE_SHA=$(grep -oE "$FREEZE_RE" <<< "$SIGNOFF" | grep -oE "[0-9a-f]{40}" | head -1)
"${GIT[@]}" cat-file -e "$FREEZE_SHA^{commit}" 2> /dev/null || refuse "the sign-off row names freeze commit $FREEZE_SHA, which does not exist in $ROOT"

# ---- R4 no other job ---------------------------------------------------------------------------------------------------
busy_jobs() {   # "pid: cmdline" of running jobs matching JOB_RE (no grep process, so the pattern cannot match itself)
  local p pid cmd n=0
  for p in "$PROC"/[0-9]*; do
    pid=${p##*/}
    [ "$pid" = "$$" ] || [ "$pid" = "${BASHPID:-}" ] && continue
    cmd=$(tr '\0' ' ' < "$p/cmdline" 2> /dev/null) || continue
    if [[ "$cmd" =~ $JOB_RE ]]; then
      echo "$pid: ${cmd:0:200}"; n=$((n + 1)); [ $n -ge 5 ] && break
    elif { tr '\0' '\n' < "$p/environ" | grep -qE "^(E9_SCORED_G4_RESULTS|D49_G6_RESULTS)="; } 2> /dev/null; then
      echo "$pid: worker of a G4 or G6 runner: ${cmd:0:160}"; n=$((n + 1)); [ $n -ge 5 ] && break
    fi
  done
}
BUSY=$(busy_jobs)
[ -z "$BUSY" ] || refuse "another G4 / MuJoCo / G6 job is running (one job at a time):
$BUSY"

# ---- R5 clean checkout -------------------------------------------------------------------------------------------------
[ ${#GIT[@]} -gt 0 ] || refuse "cannot read the git state of $ROOT (neither git nor git.exe: $(echo "$GIT_ERR" | tr -d '\r' | head -3 | tr '\n' ' ')); refusing rather than assuming a clean tree"
DIRTY=$("${GIT[@]}" status --porcelain 2>&1) || refuse "git status failed: $DIRTY"
[ -z "$DIRTY" ] || refuse "the checkout is not clean (commit or remove these first):
$(echo "$DIRTY" | head -10)"
HEAD_SHA=$("${GIT[@]}" rev-parse HEAD | tr -d '\r')

# ---- R6 output folder ----------------------------------------------------------------------------------------------------
if [ -e "$OUT" ] && { [ ! -d "$OUT" ] || [ ! -r "$OUT" ] || [ -n "$(ls -A "$OUT")" ]; }; then
  refuse "$OUT exists and is not an empty (readable) folder (plan files and the summary are never overwritten)"
fi

# ---- R7 pinned specs ------------------------------------------------------------------------------------------------------
SPEC_LIST=""
while read -r name sha; do
  [ -n "$name" ] || continue
  f="$ROOT/$SPEC_DIR/$name"
  [ -f "$f" ] || refuse "spec $SPEC_DIR/$name not found"
  got=$(sha256sum "$f" | cut -d' ' -f1)
  [ "$got" = "$sha" ] || refuse "spec $SPEC_DIR/$name has SHA-256 $got, pinned $sha (the approval covers the pinned files)"
  SPEC_LIST="${SPEC_LIST:+$SPEC_LIST,}$f"
done <<< "$SPECS_SHA256"

# ---- R8 dry-run preflight (pure Python; written only to the terminal) -------------------------------------------------
if [ -n "$FAKE" ]; then CMD=($FAKE); else CMD=("$PY" -B -u "$ROOT/experiments/D49_g6_offline/g6_compile.py"); fi
ARGS=(--specs "$SPEC_LIST" --keep "$OUT/plans" --out "$OUT/summary.json" --workers "$WORKERS")
DRY=$(cd "$ROOT" && env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="$ROOT/src" \
      "${CMD[@]}" "${ARGS[@]}" --dry-run 2>&1)
RC=$?
[ "$RC" = 0 ] || refuse "g6_compile.py --dry-run reported a problem (exit $RC):
$(echo "$DRY" | grep -E 'PROBLEM|Error|error' | head -10)"
BUSY=$(busy_jobs)
[ -z "$BUSY" ] || refuse "a job started during the preflight:
$BUSY"

# ---- compile ------------------------------------------------------------------------------------------------------------------
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
ARGS=(--specs "$SPEC_LIST" --keep "$OUT/plans" --out "$OUT/summary.json" --workers "$WORKERS")
LOG="$OUT/s1_compile.log"
{
  echo "S1_COMPILE launch_utc=$(date -u +%FT%TZ) host=$(hostname) nproc=$(nproc) memavail_mb=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo 2> /dev/null) fake=$([ -n "$FAKE" ] && echo 1 || echo 0)"
  echo "S1_COMPILE head=$HEAD_SHA root=$ROOT workers=$WORKERS"
  echo "S1_COMPILE approval=$APPROVAL source=$ROW_SRC row=${ROW:0:200}"
  echo "S1_COMPILE g4_signoff=$SIGNOFF_SRC freeze_commit=$FREEZE_SHA row=${SIGNOFF:0:160}"
  echo "S1_COMPILE g6_compile_sha256=$(sha256sum "$ROOT/experiments/D49_g6_offline/g6_compile.py" 2> /dev/null | cut -d' ' -f1) compile_batch_sha256=$(sha256sum "$ROOT/experiments/D28_g4_planner/compile_batch.py" 2> /dev/null | cut -d' ' -f1)"
  echo "$SPECS_SHA256" | sed -e '/^$/d' -e 's/^/S1_COMPILE spec /'
  echo "S1_COMPILE preflight: dry run exit 0"
  echo "$DRY" | grep '^\[dry-run\] would compile' | sed 's/^/S1_COMPILE preflight: /'
} >> "$LOG"
RC=0
run_logged "$LOG" env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="$ROOT/src" \
  bash -c 'cd "$1" && shift && exec "$@"' s1 "$ROOT" "${CMD[@]}" "${ARGS[@]}" --confirm-compile || RC=$?
echo "S1_COMPILE end_utc=$(date -u +%FT%TZ) exit=$RC" | tee -a "$LOG"
[ "$RK_INTERRUPTED" = 1 ] && exit 130
case "$RC" in
  0) exit 0 ;;
  2|3) exit 3 ;;
  *) exit 1 ;;
esac
