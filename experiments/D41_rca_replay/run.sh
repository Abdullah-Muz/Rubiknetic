#!/bin/bash
# WSL wrapper: bash experiments/D41_rca_replay/run.sh <replay.py or analyse.py args...>
# e.g. bash /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/run.sh replay.py --preset R1
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=/mnt/c/dev/Rubiknetic/src
script=$1; shift
exec /usr/bin/time -v /home/fwdev/.venvs/rubiknetic/bin/python -B -u experiments/D41_rca_replay/$script "$@"
