#!/bin/bash
# D53 T-3: S1 Part-2 compile launcher (G6 S1 pilot step 2.2; UNSCORED; PREPARED, NEVER RUN FOR REAL; DRAFT PROPOSAL).
#
# Covers every plan of draft v3.1 after the first twelve: 52000-52002, 52003 (long), 52100-52102, 52010 (machine checks), and the registered plans of
# route "paper" (with --choices P-NNN, the user's row for the registered lists; route "camera" plans nothing beforehand).
# A variant of D49 s1_compile.sh for specs that are NOT pinned in this file: Part 2's three dev-seed specs
# (52000-52002) do not exist yet (their scrambles stay unseen until the G-7 row; S1_PILOT_PLAN.md §3 step 2.1). The
# specs are pinned by a pins file (s1p2_preflight.py make), and the approval row must quote that file's SHA-256.
# It would run
#   g6_compile.py --specs <pinned specs> --keep OUTDIR/plans --out OUTDIR/compile_summary.json --workers 3 --confirm-compile
# after a --dry-run preflight of the same specs, with output through D49 run_logged.sh into OUTDIR/s1p2_compile.log.
# A real compile needs MuJoCo kinematics. ESTIMATE (24.2-32.2 CPU-s per operation, D48; 50 operations for a short solve, 99 for a long one, C1 study;
# 4.3 kB per operation on disk, D10 plans; never measured on a full solve; busy machine: up to 1.9 times longer):
#   3 short plans 1.0-1.4 CPU-h, 1 long 0.7-0.9, 1 machine check 0.3-0.5, stage S (10) 3.4-4.5, stage R (30) 20-27; on 3 workers a third of that;
#   disk 0.2 MB for a short plan, 0.4 MB for a long one, about 15 MB for all 40 registered plans; memory about 2 GB for 3 workers.
#
# REFUSES (exit 2, nothing written) unless ALL hold, in this order:
#   R1 exactly one of --confirm-compile / --dry-run, --pins FILE (an existing file) and OUTDIR are given;
#   R2 --approval P-NNN is a row of the COMMITTED HEAD:docs/DECISION_LOG.md (read through git; never the working copy
#      or another branch, review D53-M1) that mentions G6 AND quotes the full SHA-256 of the pins file (the approval
#      is about exactly these specs); the only row with its number, a plain approval that ends with "APPROVED (USER DECISION yyyy-mm-dd)";
#   R3 the G4 freeze pin checks (g4_freeze_pin.py check: G4 signed off, G-33 a; HEAD's G4 frozen paths = the freeze,
#      which also covers the frozen compile.py / planner.py / compile_batch.py the compile uses);
#   R4 no G4 / MuJoCo / G6 job runs (the /proc scan of s1_compile.sh R4, checked again after the preflight);
#   R5 the checkout is clean (git status --porcelain, untracked included; git.exe fallback; refuses if unreadable);
#   R6 OUTDIR does not exist or is empty;
#   R7 s1p2_preflight.py check: every pinned spec present with its SHA-256, a planned D49 spec, seeds in 52000-52099,
#      each seed with the draw rule the draft gives it (draw = seed + 700000 + 1000 r);
#   R8 the g6_compile.py --dry-run preflight reports no problem.
# With --dry-run it stops after R8: exit 0, nothing written, nothing compiled.
#
# Usage (WSL; any working directory; the checkout is this script's ../..):
#   bash experiments/D53_g6_s1_tools/s1p2_compile.sh --approval P-NNN --pins PINS.json --dry-run OUTDIR
#   bash experiments/D53_g6_s1_tools/s1p2_compile.sh --approval P-NNN --pins PINS.json --confirm-compile OUTDIR
# Environment: S1P2_PY (default /home/fwdev/.venvs/rubiknetic/bin/python). Tests only, honoured ONLY together with
#   S1P2_COMPILE_CMD (a fake compile command; no MuJoCo): S1P2_REPO (checkout root), S1P2_PROC (/proc stand-in),
#   S1P2_TEST_CONFIRM=1 (allows --confirm-compile in test mode); the preflight then skips the block / rule values
#   (--test-any-block). Any of these without S1P2_COMPILE_CMD: refusal. Review D53-L7: in test mode every dry-run /
#   confirm report and the log say "TEST MODE: R7 block / rule check skipped", and --confirm-compile is refused unless
#   S1P2_TEST_CONFIRM=1 is set as well.
# Exit: 0 dry run passed / compiled with every plan ok; 1 the compile ran with a failed plan or gate; 2 refused here;
# 3 g6_compile.py refused (its exit 2 or 3); 130 interrupted.
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
CODE_ROOT=$(cd "$HERE/../.." && pwd)
. "$CODE_ROOT/experiments/D49_g6_offline/run_logged.sh"

refuse() { echo "s1p2_compile REFUSED: $*" >&2; exit 2; }

CONFIRM=0
DRY=0
APPROVAL=""
PINS=""
CHOICES=""
OUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --confirm-compile) CONFIRM=1 ;;
    --dry-run) DRY=1 ;;
    --approval) [ $# -ge 2 ] || refuse "--approval needs a decision-log id (P-NNN)"; APPROVAL=$2; shift ;;
    --pins) [ $# -ge 2 ] || refuse "--pins needs a file"; PINS=$2; shift ;;
    --choices) [ $# -ge 2 ] || refuse "--choices needs a decision-log id (P-NNN)"; CHOICES=$2; shift ;;
    -*) refuse "unknown option $1" ;;
    *) [ -z "$OUT" ] || refuse "more than one OUTDIR given"; OUT=$1 ;;
  esac
  shift
done

FAKE=${S1P2_COMPILE_CMD:-}
if [ -z "$FAKE" ]; then
  for v in S1P2_REPO S1P2_PROC S1P2_TEST_CONFIRM; do
    [ -z "${!v:-}" ] || refuse "$v is a test-only override (honoured only with S1P2_COMPILE_CMD); unset it"
  done
fi
ROOT=${S1P2_REPO:-$CODE_ROOT}
PROC=${S1P2_PROC:-/proc}
PY=${S1P2_PY:-/home/fwdev/.venvs/rubiknetic/bin/python}
WORKERS=3
JOB_RE='seq_tour\.py|(^|[ /])run\.py( |$)|run_pilot\.sh|compile_batch\.py|replay\.py|inject\.py|run_stage0\.sh|plan_provenance\.py|g6_compile\.py|g6_exec\.py|g6_rerun\.py|c13_probe\.sh'
PYENV=(env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="$CODE_ROOT/src")

# ---- R1 ----------------------------------------------------------------------------------------------------------------
[ -n "$OUT" ] || refuse "usage: s1p2_compile.sh --approval P-NNN --pins PINS.json (--dry-run | --confirm-compile) OUTDIR"
[ $((CONFIRM + DRY)) = 1 ] || refuse "give exactly one of --dry-run (checks only) or --confirm-compile (S1 Part 2 compiles after G4 sign-off, on a user-approved occasion, with no tour running)"
[ -n "$PINS" ] || refuse "no --pins FILE given (s1p2_preflight.py make writes it)"
[ -f "$PINS" ] || refuse "pins file $PINS not found"
PINS=$(cd "$(dirname "$PINS")" && pwd)/$(basename "$PINS")
TESTMODE=""
if [ -n "$FAKE" ]; then
  TESTMODE="TEST MODE: R7 block / rule check skipped (S1P2_COMPILE_CMD set; fake compile command)"
  echo "$TESTMODE"
  [ "$CONFIRM" = 0 ] || [ "${S1P2_TEST_CONFIRM:-}" = 1 ] || refuse "--confirm-compile in test mode (S1P2_COMPILE_CMD set) needs S1P2_TEST_CONFIRM=1 as well: the R7 block / rule check is skipped in test mode"
fi
PINS_SHA=$(sha256sum "$PINS" | cut -d' ' -f1)

# ---- git access (R2 main:docs/DECISION_LOG.md, R5) ------------------------------------------------------------------------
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

# ---- R2 approval row quoting the pins SHA-256 ---------------------------------------------------------------------------
[ -n "$APPROVAL" ] || refuse "no --approval P-NNN given: S1 Part-2 machine time needs a DECISION_LOG row"
[[ "$APPROVAL" =~ ^P-[0-9]+$ ]] || refuse "--approval '$APPROVAL' is not a decision-log id of the form P-NNN"
ROW=""
ROW_SRC=""
[ ${#GIT[@]} -gt 0 ] || refuse "cannot read the committed docs/DECISION_LOG.md of $ROOT ($(echo "$GIT_ERR" | tr -d '\r' | head -3 | tr '\n' ' ')); refusing"
ROW=$("${GIT[@]}" show HEAD:docs/DECISION_LOG.md 2> /dev/null | tr -d '\r' | grep -E "^\| $APPROVAL \|")
[ -n "$ROW" ] && ROW_SRC="HEAD:docs/DECISION_LOG.md (committed)"
[ -n "$ROW" ] || refuse "approval $APPROVAL is not a row of the committed docs/DECISION_LOG.md at HEAD"
[[ "$ROW" == *G6* ]] || refuse "decision-log row $APPROVAL does not mention G6"
[ "$(wc -l <<< "$ROW")" = 1 ] || refuse "the decision log has more than one row with the number $APPROVAL; which one counts is not guessed"
[[ "$ROW" == *"$PINS_SHA"* ]] || refuse "decision-log row $APPROVAL does not quote the pins file SHA-256 $PINS_SHA (the approval must name the exact specs)"
grep -qi "approved" <<< "$ROW" || refuse "decision-log row $APPROVAL does not say approved"
! grep -qiE "not approved|to be approved|not yet|withdrawn|revoked|rejected|refused|deferred|denied|superseded|conditional|in principle|unless|subject to|standing approval|\b(open|pending|proposed|proposal)\b" <<< "$ROW" \
  || refuse "decision-log row $APPROVAL is not an approval: ${ROW:0:160}"
YES_RE='\|[[:space:]]*\**APPROVED \(USER DECISION [0-9]{4}-[0-9]{2}-[0-9]{2}\)\**[[:space:]]*\|[[:space:]]*$'
[[ "$ROW" =~ $YES_RE ]] || refuse "decision-log row $APPROVAL: its last cell is not 'APPROVED (USER DECISION yyyy-mm-dd)', the user's own yes"

# ---- R3 G4 freeze pin (G-33 a) -------------------------------------------------------------------------------------------
PIN_OUT=$(cd "$ROOT" && "${PYENV[@]}" "$PY" -B "$CODE_ROOT/experiments/D53_g6_s1_tools/g4_freeze_pin.py" --repo "$ROOT" check 2>&1)
[ $? = 0 ] || refuse "G4 freeze pin check failed (G-33 a):
$(echo "$PIN_OUT" | head -12)"

# ---- R4 no other job ---------------------------------------------------------------------------------------------------------
busy_jobs() {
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

# ---- R5 clean checkout ---------------------------------------------------------------------------------------------------------
[ ${#GIT[@]} -gt 0 ] || refuse "cannot read the git state of $ROOT ($(echo "$GIT_ERR" | tr -d '\r' | head -3 | tr '\n' ' ')); refusing rather than assuming a clean tree"
DIRTY=$("${GIT[@]}" status --porcelain 2>&1) || refuse "git status failed: $DIRTY"
[ -z "$DIRTY" ] || refuse "the checkout is not clean:
$(echo "$DIRTY" | head -10)"
HEAD_SHA=$("${GIT[@]}" rev-parse HEAD | tr -d '\r')

# ---- R6 output folder --------------------------------------------------------------------------------------------------------
if [ -e "$OUT" ] && { [ ! -d "$OUT" ] || [ ! -r "$OUT" ] || [ -n "$(ls -A "$OUT")" ]; }; then
  refuse "$OUT exists and is not an empty (readable) folder"
fi

# ---- R7 pinned specs -------------------------------------------------------------------------------------------------------------
ANY=()
[ -n "$FAKE" ] && ANY=(--test-any-block)
[ -z "$CHOICES" ] || ANY+=(--choices "$CHOICES" --repo "$ROOT")
SPEC_LIST=$("${PYENV[@]}" "$PY" -B "$HERE/s1p2_preflight.py" check --pins "$PINS" "${ANY[@]}" 2>&1)
RC=$?
[ "$RC" = 0 ] || refuse "pinned specs fail the preflight (s1p2_preflight.py check):
$(echo "$SPEC_LIST" | head -10)"

# ---- R8 g6_compile --dry-run -------------------------------------------------------------------------------------------------------
if [ -n "$FAKE" ]; then CMD=($FAKE); else CMD=("$PY" -B -u "$ROOT/experiments/D49_g6_offline/g6_compile.py"); fi
OUT_PARENT=$(cd "$(dirname "$OUT")" 2> /dev/null && pwd) || refuse "the parent folder of $OUT does not exist"
OUT_ABS="$OUT_PARENT/$(basename "$OUT")"
ARGS=(--specs "$SPEC_LIST" --keep "$OUT_ABS/plans" --out "$OUT_ABS/compile_summary.json" --workers "$WORKERS")
DRYOUT=$(cd "$ROOT" && env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="$ROOT/src" \
         "${CMD[@]}" "${ARGS[@]}" --dry-run 2>&1)
RC=$?
[ "$RC" = 0 ] || refuse "g6_compile.py --dry-run reported a problem (exit $RC):
$(echo "$DRYOUT" | grep -E 'PROBLEM|Error|error' | head -10)"
BUSY=$(busy_jobs)
[ -z "$BUSY" ] || refuse "a job started during the preflight:
$BUSY"

if [ "$DRY" = 1 ]; then
  echo "S1P2 DRY RUN passed R1-R8 (approval $APPROVAL from $ROW_SRC; pins $PINS_SHA; head $HEAD_SHA); nothing compiled, nothing written${TESTMODE:+; $TESTMODE}"
  echo "$DRYOUT" | grep '^\[dry-run\] would compile' || true
  exit 0
fi

# ---- compile ----------------------------------------------------------------------------------------------------------------------
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
ARGS=(--specs "$SPEC_LIST" --keep "$OUT/plans" --out "$OUT/compile_summary.json" --workers "$WORKERS")
LOG="$OUT/s1p2_compile.log"
{
  echo "S1P2_COMPILE launch_utc=$(date -u +%FT%TZ) host=$(hostname) nproc=$(nproc) fake=$([ -n "$FAKE" ] && echo 1 || echo 0)"
  echo "S1P2_COMPILE head=$HEAD_SHA root=$ROOT workers=$WORKERS"
  [ -z "$TESTMODE" ] || echo "S1P2_COMPILE $TESTMODE"
  echo "S1P2_COMPILE approval=$APPROVAL source=$ROW_SRC row=${ROW:0:240}"
  echo "S1P2_COMPILE pins=$PINS sha256=$PINS_SHA"
  echo "S1P2_COMPILE g4_pin: $(echo "$PIN_OUT" | tail -1)"
  echo "S1P2_COMPILE g6_compile_sha256=$(sha256sum "$ROOT/experiments/D49_g6_offline/g6_compile.py" 2> /dev/null | cut -d' ' -f1)"
  echo "$SPEC_LIST" | tr ',' '\n' | while read -r f; do echo "S1P2_COMPILE spec $(basename "$f") $(sha256sum "$f" | cut -d' ' -f1)"; done
  echo "S1P2_COMPILE preflight: dry run exit 0"
} >> "$LOG"
RC=0
run_logged "$LOG" env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="$ROOT/src" \
  bash -c 'cd "$1" && shift && exec "$@"' s1p2 "$ROOT" "${CMD[@]}" "${ARGS[@]}" --confirm-compile || RC=$?
echo "S1P2_COMPILE end_utc=$(date -u +%FT%TZ) exit=$RC" | tee -a "$LOG"
[ "$RK_INTERRUPTED" = 1 ] && exit 130
case "$RC" in
  0) exit 0 ;;
  2|3) exit 3 ;;
  *) exit 1 ;;
esac
