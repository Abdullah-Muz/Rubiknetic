#!/bin/bash
cd /mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_core_physics
export OMP_NUM_THREADS=1
/home/fwdev/.venvs/rubiknetic/bin/python "$@"
