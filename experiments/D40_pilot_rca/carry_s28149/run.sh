#!/bin/bash
# usage: bash run.sh script.py args...
cd /mnt/c/dev/Rubiknetic/experiments/D40_pilot_rca/carry_s28149
export OMP_NUM_THREADS=1
/home/fwdev/.venvs/rubiknetic/bin/python -B "$@"
