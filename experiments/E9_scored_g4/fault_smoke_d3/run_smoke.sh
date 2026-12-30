#!/bin/bash
# P-188 D-3: the five planned-fault tours 28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5. UNSCORED. Only after the freeze (P-290) and only with a row in which the user allows them (approval.py).
#   bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --approval P-NNN              starts, or goes on after a break: always the same command; finished tours are never flown again
#   bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --approval P-NNN --gaps P-MMM  the same, if the user has accepted named gaps in a row of its own (ready.py prints its first sentence); then in every start
#   bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --approval P-NNN --check      every check, nothing is started or written
#   bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --approval P-NNN --end "why"  given up although another start would be allowed; then after_tours.sh
# In a window of its own (RUN_CARD.md), from the clone of its own. One call is one start; which further start is allowed says pilot_r4/starts.py by its fixed rule (6 starts; not after two breaks in the same tour that did not clearly come from outside).
# No record is opened here. The body is one { ...; exit; } group: bash reads it whole before running it.
{
. "$(dirname "$0")/common.sh"
usage() { echo "usage: $0 --approval P-NNN [--gaps P-MMM] [--check | --end \"why\"]" >&2; exit 2; }
[ $# -ge 2 ] && [ "$1" = --approval ] || usage
ROW=$2; shift 2; GO=
if [ "${1:-}" = --gaps ]; then [ $# -ge 2 ] || usage; GO=$2; shift 2; fi
case "${1:-}" in "") [ $# = 0 ] || usage;; --check) [ $# = 1 ] || usage;; --end) [ $# = 2 ] && [ -n "$2" ] || { echo "REFUSED: --end needs the reason" >&2; exit 2; };; *) usage;; esac
right_place; [ "${1:-}" = --end ] || approved "$ROW" "$GO"; alone         # giving up needs no row and no internet
T=$D/trials.json; L=$D/logs; R=$D/run/results; S=$R4/starts.py
[ ! -e "$L/PILOT_DONE" ] || die "the tours have ended; next: after_tours.sh"
[ ! -e "$L/PILOT_INCOMPLETE" ] || die "INCOMPLETE: $(cat "$L/PILOT_INCOMPLETE")"
if [ "${1:-}" = --end ]; then
  [ -s "$L/starts.jsonl" ] || die "no tour has been started"
  $P -B "$S" show "$L" "$R" "$T"
  echo "INCOMPLETE: given up by hand, $(date -u +%Y-%m-%dT%H:%M:%SZ): $2" | tee "$L/PILOT_INCOMPLETE"; exit 4
fi
pushed; model_there; disk_there
$P -B "$D/ready.py" --freeze "$FREEZE" --start "$ROW" ${GO:+--go-on "$GO"} --also-log "$MAINLOG" || die "list, plans, gaps or switches are not in order"
committed "$T" "$D/plan_check.json" "$D/gaps.json" "$D/D3_READINGS_BEFORE_RUN.md" $($P -B "$D/ready.py" plans)
ARGS="smoke --trials $T --smoke-dir $D/run"
$P -B -u experiments/E9_scored_g4/run.py $ARGS --dry-run || die "the runner refuses the list"
if [ -s "$L/HEAD_at_launch.txt" ]; then
  FIRST=$(awk '$1 == "head" {print $2; exit}' "$L/HEAD_at_launch.txt")
  [ "$FIRST" = "$($G rev-parse HEAD)" ] || die "the clone is at another commit than at the first start ($FIRST)"
fi
if [ "${1:-}" = --check ]; then echo "CHECK: all in order, nothing started. Free memory $(free_gb) GB, disk $(free_disk_gb) GB."; exit 0; fi
. tools/run_logged.sh || die "tools/run_logged.sh cannot be read"
mkdir -p "$L"
trap 'exit 129' HUP                                          # a closed window leaves a start without an end line: starts.py reads that
k=$($P -B "$S" begin "$L" "$R" "$T"); RC=$?
if [ $RC = 3 ]; then echo DONE > "$L/PILOT_DONE"; echo "All five tours have ended. Next: after_tours.sh"; exit 0; fi
if [ $RC = 4 ]; then echo "$k" | tail -1 | tee "$L/PILOT_INCOMPLETE"; echo "$k"; exit 4; fi
[ $RC = 0 ] || die "starts.py: $k"
W0=$(date +%s)
while ! awk -v a="$(free_gb)" -v n="$NEED_GB" 'BEGIN {exit !(a >= n)}'; do
  if [ $(($(date +%s) - W0)) -ge "${PR4_MEM_WAIT_MAX_S:-21600}" ]; then
    echo "INTERRUPTED after 0 s: low memory before tour (launcher): $(free_gb) GB free, $NEED_GB GB needed" | tee -a "$L/start$k.log"
    $P -B "$S" end "$L" "$R" "$T" 3 0; echo "Same command again when there is more memory."; exit 3
  fi
  echo "waiting: $(free_gb) GB free, $NEED_GB GB needed"; sleep "${PR4_MEM_POLL_S:-60}"
done
[ -s "$L/HEAD_at_launch.txt" ] || { echo "launch_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "head $($G rev-parse HEAD)"; echo "kill_resume 0"; echo "label D3F"; echo "approval $ROW"; echo "gaps ${GO:-in order}"; echo "freeze $FREEZE"; } > "$L/HEAD_at_launch.txt"

# ---- one start -----------------------------------------------------------------------------------------------------
$P -B "$S" watch "$L/watch$k.json" "$(ps -o pgid= -p $$ | tr -d " ")" "${PR4_WATCH_EVERY_S:-5}" & W=$!
RC=0; run_logged "$L/start$k.log" $P -u experiments/E9_scored_g4/run.py $ARGS || RC=$?
kill "$W" 2> /dev/null; wait "$W" 2> /dev/null
echo "start$k exit $RC" | tee -a "$L/start$k.log"                          # 0 complete, 2 refused, 3 interrupted
$P -B "$S" end "$L" "$R" "$T" "$RC" "${RK_INTERRUPTED:-0}"
if [ "$RC" = 0 ]; then
  $P -B "$S" begin "$L" "$R" "$T" > /dev/null                              # writes the cause of this start; no other start follows a complete one
  echo DONE > "$L/PILOT_DONE"; echo "All five tours have ended. Next: after_tours.sh"
else
  $P -B "$S" show "$L" "$R" "$T"
  echo "Broken off (exit $RC). To go on: the same command, if the lines above allow it."
fi
exit $RC; }
