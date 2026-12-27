#!/bin/bash
# Practice round 4 (PR4): all gaps along the ten plans, with the turned targets. Static geometry, no simulation step; about 25 minutes (not tried yet). After compile_plans.sh and its commit.
#   bash experiments/E9_scored_g4/pilot_r4/measure_gaps.sh        exit 1: something touches, was not measured or is below 5 mm: STOP, the user decides
{
. "$(dirname "$0")/common.sh"
right_place; model_there; alone
[ -f "$D/trials.json" ] || die "there is no list yet: compile_plans.sh comes first"
committed "$D/proof_a/RESULT.json" "$D/trials.json" "$D/beside/angles.json" $($P -B "$D/round_list.py" plans)
W=$D/gaps_work; T=experiments/D64_scored_plan_checks
[ ! -e "$D/gaps.json" ] || die "$D/gaps.json exists; nothing is written over"
awk -v a="$(free_gb)" 'BEGIN {exit !(a >= 2)}' || die "only $(free_gb) GB free, 2 GB needed"
mkdir -p "$W"
[ -f "$W/plans.json" ] || $P -B $T/plan_table.py write --code "$REPO" --plans "$PLANS" --trials "$D/trials.json" --out "$W/plans.json" || exit 2
[ -f "$W/paths.json" ] || $P -B $T/gap_check.py measure --code "$REPO" --table "$W/plans.json" --work "$W/parts" --grip-depths trial --out "$W/paths.json" || exit 2
[ -f "$W/aimed.json" ] || $P -B "$D/gaps_aimed.py" measure --out "$W/aimed.json" || exit 2
$P -B "$D/gaps_aimed.py" together --aimed "$W/aimed.json" --paths "$W/paths.json" --out "$D/gaps.json"; RC=$?
gzip -c "$W/paths.json" > "$D/gaps_paths.json.gz"; cp "$W/aimed.json" "$D/gaps_aimed.json"
echo "Next: git add $D/gaps.json $D/gaps_aimed.json $D/gaps_paths.json.gz; commit; push"
exit $RC; }
