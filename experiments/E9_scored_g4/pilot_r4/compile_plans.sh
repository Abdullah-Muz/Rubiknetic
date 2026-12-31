#!/bin/bash
# Practice round 4 (PR4): the ten plans with round 3's compiler and settings, round 3's plan gate, the list of the tours, the second forecast. UNSCORED; no simulation step. NOT BEFORE the user's yes and a proof run A that is EQUAL.
#   bash experiments/E9_scored_g4/pilot_r4/compile_plans.sh       in the clone (RUN_CARD.md, step 3); about 2 hours with one process
# A plan that cannot be made or fails the gate goes back to the user; no draw is skipped. Nothing is written over.
{
. "$(dirname "$0")/common.sh"
right_place; pushed; model_there; alone
C=experiments/D28_g4_planner
OUT=results/compile_pilot_r4_k8x568.json; LOG=results/compile_pilot_r4.log
committed "$D/proof_a/RESULT.json"
[ -f "$D/proof_a/RESULT.json" ] && $P -B -c "import json,sys; sys.exit(json.load(open(sys.argv[1]))['word'] != 'EQUAL')" "$D/proof_a/RESULT.json" || die "proof run A is not there or not EQUAL"
for f in "$PLANS" "$C/$OUT" "$D/compiler_commit.txt" "$D/trials.json" "$D/plan_check.json" "$D/beside/angles.json"; do [ ! -e "$f" ] || die "$f exists; nothing is written over"; done
awk -v a="$(free_gb)" 'BEGIN {exit !(a >= 2)}' || die "only $(free_gb) GB free, 2 GB needed"
. tools/run_logged.sh || die "tools/run_logged.sh cannot be read"
$G rev-parse HEAD > "$D/compiler_commit.txt"
cd "$C" || exit 2
RC=0; run_logged "$LOG" $P -B compile_batch.py --seeds 528173,528174,528175,528176,528177,528178,528179,528180,528181,528182 \
    --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 1 --keep results/compiled/pilot_r4 --out "$OUT" \
    --note "G4 practice round 4 PR4 (P-277), c1 only; settings of round 3: run + greedy ranks 1-4,7; 10 mm carry stand gate; continuity 0.2 rad" || RC=$?
echo "compile exit $RC" | tee -a "$LOG"
cd "$REPO" || exit 2
[ "$RC" = 0 ] || exit "$RC"
$P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds 28173-28182 --plans "$PLANS" --out "$D/plan_check.json" || die "a plan fails round 3's gate: back to the user"
$P -B "$D/round_list.py" make --seeds 28173-28182 || exit 2
$P -B "$D/round_list.py" beside || exit 2
echo; echo "Next: commit and push, then measure_gaps.sh (RUN_CARD.md, step 3):"
echo "  git add $PLANS $C/$OUT $D/compiler_commit.txt $D/plan_check.json $D/trials.json $D/beside/angles.json && git add -f $C/$LOG"
exit 0; }
