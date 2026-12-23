#!/bin/bash
# D47 step 18: one Python process, MuJoCo blocked, at least 6000 MB available before the start, at most 10 minutes.
# Usage (WSL): bash /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff/experiments/D47_g5_perception/step18_run.sh script.py [args]
#              ... step18_run.sh pytest tests/test_a.py [tests/test_b.py]      (files are always named)
set -euo pipefail
ROOT=/mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff
cd "$ROOT"
AV=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
[ "$AV" -ge 6000 ] || { echo "STOP: only $AV MB available"; exit 3; }
S=$1; shift
if [ "$S" = pytest ]; then
  [ $# -ge 1 ] || { echo "name the test files"; exit 2; }
  exec env OMP_NUM_THREADS=1 LP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src nice -n 15 timeout 595 /home/fwdev/.venvs/rubiknetic/bin/python -B -c \
    "import sys; sys.modules['mujoco'] = None; import pytest; sys.exit(pytest.main(sys.argv[1:]))" -q -p no:cacheprovider "$@"
fi
exec env OMP_NUM_THREADS=1 LP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src nice -n 15 timeout 595 /home/fwdev/.venvs/rubiknetic/bin/python -B "experiments/D47_g5_perception/$S" "$@"
