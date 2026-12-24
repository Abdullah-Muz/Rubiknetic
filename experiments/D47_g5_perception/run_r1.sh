#!/bin/bash
# D47 step 20, R1: ONE step per call, in WSL, in the foreground. STEP20_R1_PROTOCOL.md section 10.7, STEP20_RUN_CARD.md.
#   bash run_r1.sh STEP --approval P-xxx [--looked]     STEP: trial | walk | set-a | fit-a | set-b | fit-ab | score
#   bash run_r1.sh status                                what is done, what comes next
# Exit: 0 step finished (a refusal by d3 is a finished step)   1 the step failed: STOP and report   2 wrong call
#       3 not now (lock, memory, another run of this project): ask again later   4 not allowed (order, approval, files)   124 time limit
# Starts nothing in the background, stops no process, and only names the user's other project.
set -uo pipefail
ROOT=/mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff
D=experiments/D47_g5_perception
PY=/home/fwdev/.venvs/rubiknetic/bin/python
cd "$ROOT" || exit 2
STEP=${1:-}
export OMP_NUM_THREADS=1 LP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src
if [ "$STEP" = status ]; then exec nice -n 15 "$PY" -B "$D/step20_gate.py" status; fi
case "$STEP" in trial|walk|set-a|fit-a|set-b|fit-ab|score) shift ;; *) sed -n 2,8p "$0"; exit 2 ;; esac
exec 9> /tmp/rubiknetic_g5_r1.lock
flock -n 9 || { echo "NOT NOW: another run_r1.sh holds the lock"; exit 3; }
nice -n 15 "$PY" -B "$D/step20_gate.py" "$STEP" "$@" 9>&- || exit $?
LOG=$D/out/step20_run_log.txt
mkdir -p "$D/out"
# --foreground: Ctrl-C reaches the program; without it a stopped step would go on unseen
run() { nice -n 10 timeout --foreground "$1" "$PY" -B "$D/$2" "${@:3}" 9>&-; }
echo "$(date -u +%FT%TZ) START $STEP $*" >> "$LOG"
trap 'echo "interrupted by Ctrl-C"' INT       # so that the end is still logged
case "$STEP" in
  trial)  { [ -f "$D/out/step18_T_p0_inputs.json" ] || run 2400 render_step18.py T --part 0; } && run 1200 step20_trial_check.py ;;
  walk)   run 1200 step20_walk.py ;;
  set-a)  run 2400 render_step18.py R1 --part 0 ;;
  fit-a)  run 1200 step18_s1_from_renders.py R1 0 nominal ;;
  set-b)  run 2400 render_step18.py R1 --part 1 ;;
  fit-ab) run 1200 step18_s1_from_renders.py R1 0+1 nominal ;;
  score)  run 1200 step20_score_r1.py nominal ;;
esac
RC=$?
echo "$(date -u +%FT%TZ) END $STEP exit $RC" >> "$LOG"
if [ $RC -eq 0 ]; then echo "STEP $STEP FINISHED (exit 0). Commit its files (run card), then the next step."; else echo "STEP $STEP STOPPED, exit $RC. Change nothing, report."; fi
exit $RC
