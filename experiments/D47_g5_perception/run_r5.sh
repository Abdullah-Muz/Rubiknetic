#!/bin/bash
# D47 step 23, R5: ONE step per call, in WSL, in the foreground. STEP23_R5_PROTOCOL.md (run card in section 6).
#   bash run_r5.sh STEP --approval P-NNN [P-NNN] --reader-agreed COMMIT
#        STEP: trial-render | trial | render-0 | render-1 | render-2 | verdict | score | moved-render | moved-verdict | moved-score
#   bash run_r5.sh status                                what is done, what comes next
# Exit: 0 step finished (a refusal by d5 is a finished step)   1 the step failed: STOP and report   2 wrong call
#       3 not now (lock, memory, another run): ask again later   4 not allowed (order, approval, files)   124 time limit
# Starts nothing in the background, stops no process.
set -uo pipefail
ROOT=/mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff
D=experiments/D47_g5_perception
PY=/home/fwdev/.venvs/rubiknetic/bin/python
cd "$ROOT" || exit 2
STEP=${1:-}
export OMP_NUM_THREADS=1 LP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src
if [ "$STEP" = status ]; then exec nice -n 15 "$PY" -B "$D/step23_gate.py" status; fi
case "$STEP" in trial-render|trial|render-0|render-1|render-2|verdict|score|moved-render|moved-verdict|moved-score) shift ;; *) sed -n 2,9p "$0"; exit 2 ;; esac
exec 9> /tmp/rubiknetic_g5_r1.lock
flock -n 9 || { echo "NOT NOW: another G5 launcher holds the lock"; exit 3; }
nice -n 15 "$PY" -B "$D/step23_gate.py" "$STEP" "$@" 9>&- || exit $?
LOG=$D/out/step23_run_log.txt
mkdir -p "$D/out"
# --foreground: Ctrl-C reaches the program; without it a stopped step would go on unseen
run() { nice -n 10 timeout --foreground "$1" "$PY" -B "$D/$2" "${@:3}" 9>&-; }
echo "$(date -u +%FT%TZ) START $STEP $*" >> "$LOG"
trap 'echo "interrupted by Ctrl-C"' INT       # so that the end is still logged
case "$STEP" in
  trial-render) run 600 render_step18.py T5 --part 0 ;;
  trial)        run 600 step23_trial.py ;;
  render-?)     run 2400 render_step18.py R5 --part "${STEP#render-}" ;;
  verdict)      run 2400 step23_verdict.py ;;
  score)        run 1200 step23_score.py ;;
  moved-render) run 600 render_step18.py R5M --part 0 ;;
  moved-verdict) run 2400 step23_verdict.py moved ;;
  moved-score)  run 1200 step23_score.py moved ;;
esac
RC=$?
echo "$(date -u +%FT%TZ) END $STEP exit $RC" >> "$LOG"
if [ $RC -eq 0 ]; then echo "STEP $STEP FINISHED (exit 0). Commit its files (run card), then the next step."; else echo "STEP $STEP STOPPED, exit $RC. Change nothing, report."; fi
exit $RC
