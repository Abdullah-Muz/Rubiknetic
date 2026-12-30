#!/bin/bash
# D-3: what is worked out after the last tour, in the clone. Records only, no simulation; about 10 minutes. Nothing is decided, committed or written over.
#   bash experiments/E9_scored_g4/fault_smoke_d3/after_tours.sh [NAME]          default name d3_fault_smoke
# 1. causes of all starts, written before any record is opened    2. report    3. the gate's own verdict program (mode smoke)    4. both judges, each in its own process, compared    5. the reading by D3_READINGS_BEFORE_RUN.md
{
. "$(dirname "$0")/common.sh"
right_place; alone
L=$D/logs; R=$D/run/results; T=$D/trials.json; O=experiments/D36_pilot_report/results; N=${1:-d3_fault_smoke}
[ -e "$L/PILOT_DONE" ] || [ -e "$L/PILOT_INCOMPLETE" ] || die "the tours have not ended (the same command again; or run_smoke.sh --approval P-NNN --end \"why\")"
[ ! -s "$L/HEAD_at_launch.txt" ] || [ "$(awk '$1 == "head" {print $2; exit}' "$L/HEAD_at_launch.txt")" = "$($G rev-parse HEAD)" ] || die "the clone is at another commit than at the first start: other judges, or another page of readings"
$P -B "$R4/starts.py" show "$L" "$R" "$T" | tee "$L/causes.txt"
[ ! -e "$L/PILOT_INCOMPLETE" ] || tee -a "$L/causes.txt" < "$L/PILOT_INCOMPLETE"
for f in "$O/$N.json" "$O/${N}_reading.json" "$O/${N}_rejudge.json" "$O/${N}_verdict.txt"; do [ ! -e "$f" ] || die "$f exists; use another name"; done
$P -B experiments/D36_pilot_report/report.py "$R" --logs "$L" --trials "$T" --name "$N" || die "the report could not be made"
$P -B experiments/E9_scored_g4/verdict.py "$R" --mode smoke --trials "$T" > "$O/${N}_verdict.txt" 2>&1; echo "verdict.py --mode smoke: exit $? (0 pass, 1 not passed or incomplete, 4 invalid)"
W=$(mktemp -d) || exit 1
$P -B tools/g4_criteria_dump.py --results "$R" > "$W/dump.json" 2> "$W/dump.err"; A=$?
$P -B tools/verify_g4.py --results "$R" --trials "$T" --compare "$W/dump.json" --skip-git-check --full > "$W/verify.txt" 2>&1; B=$?
cp "$W/dump.json" "$O/${N}_criteria_dump.json"; cp "$W/verify.txt" "$O/${N}_rejudge.txt"
$P -B tools/post_pr3_lib.py rejudge-compare "$W/verify.txt" $B "$W/dump.json" $A "$O/$N.json" "$O/${N}_rejudge.json" || die "the judges could not be compared"
$P -B "$D/reading.py" "$R" "$T" "$O/${N}_rejudge.json" "$O/${N}_criteria_dump.json" "$L/starts.jsonl" "$O/${N}_reading.json"; RC=$?
echo "Files: $O/$N*. Commit records, logs (git add -f), reports; then the coordinator and the user."
exit $RC; }
