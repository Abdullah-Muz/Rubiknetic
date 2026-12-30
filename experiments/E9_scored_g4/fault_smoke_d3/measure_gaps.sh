#!/bin/bash
# D-3: all gaps along the five plans, with the turned targets, by round 4's programs. Static geometry, no simulation step; about 15 minutes. After compile_plans.sh and its commit.
#   bash experiments/E9_scored_g4/fault_smoke_d3/measure_gaps.sh --approval P-NNN      exit 1: something touches, was not measured or is below 5 mm: STOP, the user decides
{
. "$(dirname "$0")/common.sh"
[ $# = 2 ] && [ "$1" = --approval ] || { echo "usage: $0 --approval P-NNN" >&2; exit 2; }
right_place; approved "$2"; model_there; alone
[ -f "$D/trials.json" ] || die "there is no list yet: compile_plans.sh comes first"
committed "$D/trials.json" $($P -B "$D/ready.py" plans)
W=$D/gaps_work
[ ! -e "$D/gaps.json" ] || die "$D/gaps.json exists; nothing is written over"
awk -v a="$(free_gb)" 'BEGIN {exit !(a >= 2)}' || die "only $(free_gb) GB free, 2 GB needed"
mkdir -p "$W"
$P -B "$D/gaps_aimed.py" tools "$W/tools" || exit 2
[ -f "$W/plans.json" ] || $P -B "$W/tools/plan_table.py" write --code "$REPO" --plans "$PLANS" --trials "$D/trials.json" --out "$W/plans.json" || exit 2
[ -f "$W/paths.json" ] || $P -B "$W/tools/gap_check.py" measure --code "$REPO" --table "$W/plans.json" --work "$W/parts" --grip-depths trial --out "$W/paths.json" || exit 2
[ -f "$W/aimed.json" ] || $P -B "$D/gaps_aimed.py" measure --tools "$W/tools" --out "$W/aimed.json" || exit 2
rm -f "$W/gaps.json"                                          # from here on seconds; closed in between, the same command does it again: gaps.json is laid down last
$P -B "$D/gaps_aimed.py" together --aimed "$W/aimed.json" --paths "$W/paths.json" --out "$W/gaps.json"; RC=$?
[ -s "$W/gaps.json" ] || exit 2
gzip -c "$W/paths.json" > "$D/gaps_paths.json.gz" && cp "$W/aimed.json" "$D/gaps_aimed.json" && cp "$W/gaps.json" "$D/gaps.json.part" && mv "$D/gaps.json.part" "$D/gaps.json" || exit 2
echo "Next: git add $D/gaps.json $D/gaps_aimed.json $D/gaps_paths.json.gz; commit; push"
exit $RC; }
