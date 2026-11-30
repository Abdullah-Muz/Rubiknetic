#!/bin/bash
# usage: run_sq.sh <args for sq_run.py>   (one simulation process)
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
exec /home/fwdev/.venvs/rubiknetic/bin/python experiments/G3_env/diagnostics/squaring/sq_run.py "$@"
