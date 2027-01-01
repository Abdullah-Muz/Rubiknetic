#!/bin/bash
# D47 step 24: several camera setups one after the other, by itself, in the foreground. STEP24_R6_PROTOCOL.md, run card in section 8.
#   bash run_rigs.sh R6 --approval P-NNN [P-MMM] --reader-agreed COMMIT      start, or go on after a stop: the same command
#   bash run_rigs.sh R6 --status                                             which steps are done; no results. NOT while the trial runs: it would count as another run and stop a render part
#   bash run_rigs.sh R6 --close [--because TEXT]                             ends the trial for good and works out its outcome, if a failure is not repaired
# Exit: 0 finished   1 a step failed: STOP and report   2 wrong call   3 not now, or stopped by hand or for lack of memory: same command later   4 not allowed   5 a limit is reached: report
# Starts nothing in the background, ends only processes that it has started itself.
set -uo pipefail
ROOT=/mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff
PY=/home/fwdev/.venvs/rubiknetic/bin/python
cd "$ROOT" || exit 2
[ $# -ge 2 ] || { sed -n 2,8p "$0"; exit 2; }
export OMP_NUM_THREADS=1 LP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src
RUN=experiments/D47_g5_perception/step24_run.py
if [ "$2" = --status ]; then exec nice -n 15 "$PY" -B "$RUN" "$1" --status; fi
exec 9> /tmp/rubiknetic_g5_r1.lock
flock -n 9 || { echo "NOT NOW: another G5 launcher holds the lock"; exit 3; }
exec nice -n 10 "$PY" -B "$RUN" "$@"
