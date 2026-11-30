#!/bin/bash
# usage: run_one.sh <args for rca_run.py>
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
exec /home/fwdev/.venvs/rubiknetic/bin/python experiments/G3_env/diagnostics/rca_core_physics/rca_run.py "$@"
