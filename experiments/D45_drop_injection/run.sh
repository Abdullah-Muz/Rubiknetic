#!/bin/bash
# WSL wrapper (offline scripts only; no simulation): bash /mnt/c/dev/Rubiknetic/experiments/D45_drop_injection/run.sh <script.py> [args]
cd /mnt/c/dev/Rubiknetic/experiments/D45_drop_injection
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
script=$1; shift
exec /home/fwdev/.venvs/rubiknetic/bin/python -B "$script" "$@"
