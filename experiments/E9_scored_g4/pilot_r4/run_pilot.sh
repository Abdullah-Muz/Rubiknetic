#!/bin/bash
# Practice round 4 (PR4): the ten tours. UNSCORED. NOT TO BE STARTED before the user has said yes to the first tour (P-277).
#   bash experiments/E9_scored_g4/pilot_r4/run_pilot.sh           starts, or goes on after a break: always the same command
#   bash experiments/E9_scored_g4/pilot_r4/run_pilot.sh --check   every check, nothing is started or written
#   bash experiments/E9_scored_g4/pilot_r4/run_pilot.sh --end "why"   the round is given up although another start would be allowed: INCOMPLETE, with the reason; then after_round.sh
# In a window of its own (RUN_CARD.md). One call is one start; only the planned stop after the first record goes on by itself. Which further start is allowed, starts.py says, by a rule fixed beforehand.
# No record is opened here. The body is one { ...; exit; } group: bash reads it whole before running it.
{
. "$(dirname "$0")/common.sh"
CHECK=0; [ "${1:-}" = --check ] && CHECK=1
right_place; alone
T=$D/trials.json; L=$D/logs; R=$D/run/results
[ ! -e "$L/PILOT_DONE" ] || die "the round has ended; next: after_round.sh"
[ ! -e "$L/PILOT_INCOMPLETE" ] || die "the round is INCOMPLETE: $(cat "$L/PILOT_INCOMPLETE")"
if [ "${1:-}" = --end ]; then
  [ -n "${2:-}" ] || die "--end needs the reason"
  [ -s "$L/starts.jsonl" ] || die "the round has not begun"
  $P -B "$D/starts.py" show "$L" "$R" "$T"
  echo "INCOMPLETE: given up by hand, $(date -u +%Y-%m-%dT%H:%M:%SZ): $2" | tee "$L/PILOT_INCOMPLETE"; exit 4
fi
[ $# -le 1 ] && case "${1:-}" in ""|--check) ;; *) die "unknown: $1";; esac
[ ! -s "$L/starts.jsonl" ] || [ $# = 1 ] || $P -B "$D/starts.py" overdue "$L" "$R" "$T" || exit 4
pushed; model_there
[ -f "$D/proof_a/RESULT.json" ] || die "proof run A has no result (RUN_CARD.md, step 2)"
$P -B "$D/round_list.py" ready --seeds 28173-28182 || die "list, plans, angles, gaps or proof run A are not in order"
for f in $T $D/proof_a/RESULT.json $D/plan_check.json $D/gaps.json $D/beside/angles.json $($P -B "$D/round_list.py" plans); do
  $G ls-files --error-unmatch "$f" > /dev/null 2>&1 || die "$f is not committed"
done
ARGS="smoke --trials $T --smoke-dir $D/run"
$P -B -u experiments/E9_scored_g4/run.py $ARGS --dry-run || die "the runner refuses the list"
if [ -s "$L/HEAD_at_launch.txt" ]; then
  FIRST=$(awk '$1 == "head" {print $2; exit}' "$L/HEAD_at_launch.txt")
  [ "$FIRST" = "$($G rev-parse HEAD)" ] || die "the clone is at another commit than at the first start ($FIRST)"
fi
if [ $CHECK = 1 ]; then echo "CHECK: all in order, nothing started. Free memory $(free_gb) GB."; exit 0; fi
. tools/run_logged.sh || die "tools/run_logged.sh cannot be read"
mkdir -p "$L"
trap 'exit 129' HUP                                          # a closed window leaves a start without an end line: starts.py reads that
while :; do
  K=$($P -B "$D/starts.py" begin "$L" "$R" "$T"); RC=$?
  if [ $RC = 3 ]; then echo DONE > "$L/PILOT_DONE"; echo "All tours have been flown. Next: after_round.sh"; exit 0; fi
  if [ $RC = 4 ]; then echo "$K" | tail -1 | tee "$L/PILOT_INCOMPLETE"; echo "$K"; exit 4; fi
  [ $RC = 0 ] || die "starts.py: $K"
  W0=$(date +%s)
  while ! awk -v a="$(free_gb)" 'BEGIN {exit !(a >= 4)}'; do
    if [ $(($(date +%s) - W0)) -ge "${PR4_MEM_WAIT_MAX_S:-21600}" ]; then
      echo "INTERRUPTED after 0 s: low memory before tour (launcher): $(free_gb) GB free, 4 GB needed" | tee -a "$L/start$K.log"
      $P -B "$D/starts.py" end "$L" "$R" "$T" 3 0; echo "Same command again when there is more memory."; exit 3
    fi
    echo "waiting: $(free_gb) GB free, 4 GB needed"; sleep "${PR4_MEM_POLL_S:-60}"
  done
  [ -s "$L/HEAD_at_launch.txt" ] || { echo "launch_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "head $($G rev-parse HEAD)"; echo "kill_resume 1"; echo "label PR4"; } > "$L/HEAD_at_launch.txt"
  STOP=; ls "$R"/PR4/s?????.json > /dev/null 2>&1 || STOP="--stop-after 1 --stop-point after_link"     # until a first record exists
  $P -B "$D/starts.py" watch "$L/watch$K.json" "$(ps -o pgid= -p $$ | tr -d " ")" "${PR4_WATCH_EVERY_S:-5}" & W=$!
  RC=0; run_logged "$L/start$K.log" $P -u experiments/E9_scored_g4/run.py $ARGS $STOP || RC=$?
  kill "$W" 2> /dev/null; wait "$W" 2> /dev/null
  echo "start$K exit $RC" | tee -a "$L/start$K.log"
  $P -B "$D/starts.py" end "$L" "$R" "$T" "$RC" "${RK_INTERRUPTED:-0}"
  [ "$RC" = 0 ] && continue                                  # the next round of the loop writes PILOT_DONE
  [ "$RC" = 3 ] && [ -n "$STOP" ] && ! grep -q '^INTERRUPTED' "$L/start$K.log" && [ "${RK_INTERRUPTED:-0}" = 0 ] && continue
  $P -B "$D/starts.py" show "$L" "$R" "$T"
  echo "Broken off (exit $RC). Same command again to go on, if the lines above allow it."
  exit "$RC"
done
}
