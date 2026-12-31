#!/bin/bash
# G4 pre-freeze pilot round 3 (PR3): plan gate, trial list and runner dry run, after compile_plans.sh (README "Before
# launch" steps 5-6). JSON only, seconds; no MuJoCo model is built (run.py --dry-run reads the list and the plans).
# DRAFT: NOT RUN for real.
#   bash experiments/E9_scored_g4/pilot_r3/prepare.sh
# 1. pilot_r2/check_plans.py on the ten PR3 plans (G1 binding, G2 allowed tag and 10 mm gate, G3 no rank 5/6/8 edge,
#    G4 no 2*pi wrap mismatch, G5 A-chain continuity <= 0.2 rad); writes pilot_r3/plan_check.json unless it exists
#    (compile_plans.sh writes it), in which case the gate is re-run into a temporary file and must agree;
# 2. pilot_r3/make_trials.py --seeds 28163-28172 (c1 on every trial, label PR3) -> pilot_r3/trials.json (refused if it
#    exists);
# 3. run.py smoke --trials pilot_r3/trials.json --dry-run;
# then it prints the explicit `git add` list of the commit that must precede the launch (zero-diff base).
# A plan that fails the gate goes back to the user (a compiler defect, not a draw to skip; round-2 README step 4).
# Tests / dry run: PR3_TEST=1 with PR3_REPO and PR3_P (as run_pilot.sh).
{
REAL_REPO=/mnt/c/dev/Rubiknetic
if [ "${PR3_TEST:-0}" = 1 ]; then
  REPO=${PR3_REPO:?PR3_REPO is required in test mode}
  [ "$(readlink -f "$REPO")" = "$(readlink -f "$REAL_REPO" 2> /dev/null || echo none)" ] \
    && { echo "REFUSED: test mode on the real repository" >&2; exit 2; }
  P=${PR3_P:?PR3_P is required in test mode}
else
  REPO=$REAL_REPO
  P=/home/fwdev/.venvs/rubiknetic/bin/python
fi
cd "$REPO" || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
D=experiments/E9_scored_g4/pilot_r3
PLANS=experiments/D28_g4_planner/results/compiled/pilot_r3
SEEDS=28163-28172
die() { echo "REFUSED: $*" >&2; exit 2; }

[ -d "$PLANS" ] || die "$PLANS does not exist: run compile_plans.sh first"
[ -e "$D/trials.json" ] && die "$D/trials.json exists (built once, then committed; a draft is removed only by the user)"
if [ -f "$D/plan_check.json" ]; then
  TMP=$(mktemp) || die "mktemp"
  rm -f "$TMP"
  $P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds "$SEEDS" --plans "$PLANS" --out "$TMP"; RC=$?
  $P -B -c "import json, sys
a, b = (json.load(open(p, encoding='utf-8')) for p in sys.argv[1:3])
sys.exit(0 if a == b else 1)" "$D/plan_check.json" "$TMP" || { rm -f "$TMP"; die "check_plans.py now gives another result than $D/plan_check.json"; }
  rm -f "$TMP"
else
  $P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds "$SEEDS" --plans "$PLANS" --out "$D/plan_check.json"; RC=$?
fi
echo "check_plans exit $RC"
[ "$RC" = 0 ] || die "a plan fails the static gate (exit $RC): back to the user (not a draw to skip)"
$P -B $D/make_trials.py --seeds "$SEEDS" --plans "$PLANS" --out "$D/trials.json" || die "make_trials.py refused"
$P -B -u experiments/E9_scored_g4/run.py smoke --trials "$D/trials.json" --smoke-dir "$D/run" --dry-run \
  || die "run.py smoke --dry-run refused the trial list"
echo
echo "Next (README 'Before launch' step 7): one commit, explicit paths (the launch commit is the zero-diff base):"
echo "  git add $D/trials.json $D/plan_check.json $D/compiler_commit.txt $PLANS \\"
echo "          experiments/D28_g4_planner/results/compile_pilot_r3_k8x568.json experiments/D28_g4_planner/results/compile_pilot_r3.log"
exit 0; }
