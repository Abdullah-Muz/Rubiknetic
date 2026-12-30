#!/bin/bash
# D-3: the five plans (draws 528135, 528137, 528139, 528141, 528143) with the compiler and settings of rounds 3 and 4, the plan gate, the list of the tours. UNSCORED; no simulation step. Only with the user's row.
#   bash experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh --approval P-NNN       in the clone (RUN_CARD.md, step 2); about 1 hour with one process
# A plan that cannot be made, fails the gate or has no operation for its fault goes back to the user: D-3 has no rule for another draw. Nothing is written over.
{
. "$(dirname "$0")/common.sh"
[ $# = 2 ] && [ "$1" = --approval ] || { echo "usage: $0 --approval P-NNN" >&2; exit 2; }
right_place; approved "$2"; pushed; model_there; alone; disk_there
C=experiments/D28_g4_planner
OUT=results/compile_smoke_d3_k8x568.json; LOG=results/compile_smoke_d3.log
for f in "$PLANS" "$C/$OUT" "$D/compiler_commit.txt" "$D/trials.json" "$D/plan_check.json" "$D/plan_summary.json" "$D/compile_provenance.json"; do [ ! -e "$f" ] || die "$f exists; nothing is written over"; done
awk -v a="$(free_gb)" 'BEGIN {exit !(a >= 2)}' || die "only $(free_gb) GB free, 2 GB needed"
. tools/run_logged.sh || die "tools/run_logged.sh cannot be read"
$G rev-parse HEAD > "$D/compiler_commit.txt"
cd "$C" || exit 2
RC=0; run_logged "$LOG" $P -B compile_batch.py --seeds 528135,528137,528139,528141,528143 \
    --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 1 --keep results/compiled/smoke_d3 --out "$OUT" \
    --note "G4 P-188 D-3 fault smoke plans, c1; settings of rounds 3 and 4: run + greedy ranks 1-4,7; 10 mm carry stand gate; continuity 0.2 rad" || RC=$?
echo "compile exit $RC" | tee -a "$LOG"
cd "$REPO" || exit 2
[ "$RC" = 0 ] || { echo "Not all plans were made: back to the user. An interrupted run: remove $PLANS, $C/$OUT and $D/compiler_commit.txt, then the same command." >&2; exit "$RC"; }
$P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds "$SEEDS" --plans "$PLANS" --out "$D/plan_check.json" || die "a plan fails the plan gate: back to the user"
$P -B "$D/make_trials.py" || die "the list was not written: back to the user"
echo; echo "Next: commit and push, then measure_gaps.sh (RUN_CARD.md, step 3):"
echo "  git add $PLANS $C/$OUT $D/compiler_commit.txt $D/plan_check.json $D/trials.json $D/compile_provenance.json $D/plan_summary.json && git add -f $C/$LOG"
exit 0; }
