#!/bin/bash
# D40 changes: read-only comparison (numpy/json; no MuJoCo). Writes only experiments/D40_pilot_rca/changes/*.json
cd /tmp
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
/home/fwdev/.venvs/rubiknetic/bin/python -B /mnt/c/dev/Rubiknetic/experiments/D40_pilot_rca/changes/${1:-compare.py}
