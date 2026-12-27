#!/bin/bash
# Practice round 4 (PR4): what is worked out after the last tour, in the clone. Records only, no simulation; about 20 minutes. Nothing is decided, committed or written over.
#   bash experiments/E9_scored_g4/pilot_r4/after_round.sh [NAME]          default name pr4_pilot_final
# 1. causes of all starts, written before any record is opened    2. report    3. both judges, each in its own process, and their comparison    4. the reading by the pass rule    5. why a turn failed, how waited releases ended
{
. "$(dirname "$0")/common.sh"
right_place; alone
L=$D/logs; R=$D/run/results; T=$D/trials.json; O=experiments/D36_pilot_report/results; N=${1:-pr4_pilot_final}
[ ! -s "$L/starts.jsonl" ] || $P -B "$D/starts.py" overdue "$L" "$R" "$T"                      # 7 days of silence: INCOMPLETE
[ -e "$L/PILOT_DONE" ] || [ -e "$L/PILOT_INCOMPLETE" ] || die "the round has not ended (start it again; or run_pilot.sh --end \"why\"; after 7 days of silence it is INCOMPLETE by itself)"
$P -B "$D/starts.py" show "$L" "$R" "$T" | tee "$L/causes.txt"
[ ! -e "$L/PILOT_INCOMPLETE" ] || tee -a "$L/causes.txt" < "$L/PILOT_INCOMPLETE"
for f in "$O/$N.json" "$O/${N}_reading.json" "$O/${N}_rejudge.json" "$O/${N}_turns.json"; do [ ! -e "$f" ] || die "$f exists; use another name"; done
$P -B experiments/D36_pilot_report/report.py "$R" --logs "$L" --trials "$T" --name "$N" || die "the report could not be made"
W=$(mktemp -d) || exit 1
$P -B tools/g4_criteria_dump.py --results "$R" > "$W/dump.json" 2> "$W/dump.err"; A=$?
$P -B tools/verify_g4.py --results "$R" --trials "$T" --compare "$W/dump.json" --skip-git-check --full > "$W/verify.txt" 2>&1; B=$?
cp "$W/dump.json" "$O/${N}_criteria_dump.json"; cp "$W/verify.txt" "$O/${N}_rejudge.txt"
$P -B tools/post_pr3_lib.py rejudge-compare "$W/verify.txt" $B "$W/dump.json" $A "$O/$N.json" "$O/${N}_rejudge.json" || die "the judges could not be compared"
$P -B "$D/turn_reading.py" "$R" "$T" --out "$O/${N}_turns.json" || echo "WARNING: the turn reading failed; it changes no verdict"
$P -B "$D/reading.py" "$O/$N.json" "$T" "$O/${N}_rejudge.json" "$O/${N}_reading.json"; RC=$?
echo "Files: $O/$N*. Commit records, logs (git add -f), reports; then the coordinator and the user."
exit $RC; }
