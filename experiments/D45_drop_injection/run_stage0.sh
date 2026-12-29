#!/bin/bash
# D45 stage 0 launcher (UNSCORED development evidence; PROPOSAL; NOT RUN). Runs DESIGN §8 stage 0 through inject.py,
# one trial per process, in the order of README.md "Stage 0 command lines": the 20 dry-runs (no MuJoCo), the A05 clean
# prefix check, then A03-A12 and the C0 sweep. It stops at the first nonzero exit (DESIGN §8 item 4: stop and report);
# the plain `;` command list in README.md did not. Readiness review: STAGE0_READINESS.md.
# Refuses before any simulation when:
#   - --approval does not name a docs/DECISION_LOG.md row that says "D45 stage 0 may be started" and ends in an approval by
#     the user (P-290: the start is asked for on its own; P-201 and P-290 mention D45 but do not allow a start);
#   - tools/run_logged.sh is missing (merge g4-launcher-fix first) or the round-2 pilot has not ended
#     (pilot_r2/logs/PILOT_DONE absent; P-198: stage 0 runs after the round-2 pilot);
#   - inject.py, trials_proposed.json, this script or run_logged.sh differ from the commit, or the tree has any tracked
#     change (the records name HEAD; the prefix check compares against committed references);
#   - another MuJoCo job runs (one job at a time; the D-3 launcher refuses while this one runs);
#   - a dry-run fails.
# inject.py itself refuses MemAvailable < 2 GB, a reserved seed, a non-stage-0 trial and a non-empty output folder.
# Each process runs through run_logged (tools/run_logged.sh: tee -a without the tee hang after an orphaned worker);
# logs go to logs/<id>.log (git-ignored) ending in "<id> exit N"; outputs to runs/<id>/ (git-ignored, never overwritten).
# Run in the FOREGROUND of the user's own WSL terminal, main tree, after g4-d45-inject and g4-launcher-fix are merged:
#   bash experiments/D45_drop_injection/run_stage0.sh --approval P-NNN               # prefix check, then 20 trials
#   bash experiments/D45_drop_injection/run_stage0.sh --approval P-NNN --from A07    # continue after a reviewed stop
# --from skips the dry-run-only trials before it and requires the prefix check's log to end in "A05_prefix exit 0".
# The body is one { ...; exit; } group: bash reads it whole before running it (safe against edits while it runs).
{
cd /mnt/c/dev/Rubiknetic || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src
P=/home/fwdev/.venvs/rubiknetic/bin/python
D=experiments/D45_drop_injection
L=$D/logs
G="git --no-optional-locks"
TRIALS="A03 A04 A05 A06 A07 A08 A09 A10 A11 A12 C0-8-1 C0-8-2 C0-10-1 C0-10-2 C0-11-1 C0-11-2 C0-12-1 C0-12-2 C0-13-1 C0-13-2"
PREFIX=A05
die() { echo "REFUSED: $*" >&2; exit 2; }
usage() { echo "usage: $0 --approval P-NNN [--from TRIAL]" >&2; exit 2; }
APPROVAL=""; FROM=""
while [ $# -gt 0 ]; do
  [ $# -ge 2 ] || usage
  case "$1" in
    --approval) APPROVAL=$2 ;;
    --from) FROM=$2 ;;
    *) usage ;;
  esac
  shift 2
done

# ---- pre-flight (no simulation) ------------------------------------------------------------------------------------
echo "$APPROVAL" | grep -qE '^P-[0-9]+$' || usage
grep -E "^\| $APPROVAL \|" docs/DECISION_LOG.md | grep -F "D45 stage 0 may be started" | grep -qE "\| APPROVED by the user [^|]*\|[[:space:]]*$" \
  || die "docs/DECISION_LOG.md has no row $APPROVAL in which the user allows the start (\"D45 stage 0 may be started\" ... \"| APPROVED by the user ... |\")"
if [ -n "$FROM" ]; then
  echo " $TRIALS " | grep -q " $FROM " || die "--from $FROM is not a stage-0 trial ($TRIALS)"
fi
[ -f tools/run_logged.sh ] || die "tools/run_logged.sh is missing (merge g4-launcher-fix first)"
[ -f experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE ] || die "the round-2 pilot has not ended (pilot_r2/logs/PILOT_DONE absent; P-198)"
DIRTY=$($G status --porcelain -- $D/inject.py $D/trials_proposed.json $D/run_stage0.sh tools/run_logged.sh)
[ -z "$DIRTY" ] || die "a D45 launcher file differs from the commit: $DIRTY"
$G ls-files --error-unmatch $D/inject.py $D/trials_proposed.json $D/run_stage0.sh > /dev/null 2>&1 \
  || die "inject.py, trials_proposed.json or run_stage0.sh is not committed"
TRACKED=$($G status --porcelain --untracked-files=no)
[ -z "$TRACKED" ] || die "the work tree has tracked changes (commit or stash them first):
$TRACKED"
OTHERS=$(ps -eo pid,args | grep -E 'seq_tour\.py|replay\.py|E9_scored_g4/run\.py|compile_batch\.py|plan_provenance\.py|selfcheck\.py|run_pilot\.sh|compile_plans\.sh|run_smoke\.sh|D45_drop_injection/inject\.py' | grep -v grep)
[ -z "$OTHERS" ] || die "another MuJoCo job is running (one job at a time):
$OTHERS"
for t in $TRIALS; do
  $P -B $D/inject.py --trial "$t" --dry-run > /dev/null || die "inject.py --trial $t --dry-run refused (run it by hand to see why)"
done
$P -B $D/inject.py --prefix-check $PREFIX --dry-run > /dev/null || die "inject.py --prefix-check $PREFIX --dry-run refused"
. tools/run_logged.sh || die "cannot read tools/run_logged.sh"
mkdir -p "$L"
free -g
{ echo "launch_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "head $($G rev-parse HEAD)"; echo "approval $APPROVAL";
  echo "from ${FROM:-start}"; } | tee -a "$L/HEAD_at_launch.txt"

one() {   # one inject.py process through run_logged; stops the script on a nonzero exit or a Ctrl-C
  local id=$1; shift
  local RC=0
  run_logged "$L/$id.log" $P -B -u $D/inject.py "$@" || RC=$?
  echo "$id exit $RC" | tee -a "$L/$id.log" >> "$L/STAGE0_PROGRESS.txt"
  echo "$id exit $RC"
  [ "$RK_INTERRUPTED" = 1 ] && { echo "interrupted (Ctrl-C) during $id: stopped; read $L/$id.log"; exit 130; }
  if [ "$RC" != 0 ]; then
    echo "STOP AND REPORT (DESIGN §8 item 4): $id ended with exit $RC (1 stop-and-report flag, 2 refused); read $L/$id.log and runs/$id/summary.json. Continue only on the user's decision (--from <next trial>)."
    exit 1
  fi
}

# ---- the clean prefix check, then the trials --------------------------------------------------------------------------
if [ -z "$FROM" ]; then
  one "${PREFIX}_prefix" --prefix-check $PREFIX
else
  tail -n 1 "$L/${PREFIX}_prefix.log" 2> /dev/null | grep -qx "${PREFIX}_prefix exit 0" \
    || die "--from needs a passed prefix check ($L/${PREFIX}_prefix.log ending in '${PREFIX}_prefix exit 0')"
fi
started=0
[ -z "$FROM" ] && started=1
for t in $TRIALS; do
  [ "$t" = "$FROM" ] && started=1
  [ "$started" = 1 ] || continue
  one "$t" --trial "$t"
done
echo "DONE (D45 stage 0: prefix check and 20 trials, all exit 0)" | tee "$L/STAGE0_DONE"
echo "Next: the stage-0 decisions of DESIGN §8 item 1 go to the user (clear-fall vs partial-load split; C range)."
exit; }
