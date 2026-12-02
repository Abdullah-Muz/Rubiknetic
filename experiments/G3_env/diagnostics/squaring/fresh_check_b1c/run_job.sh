#!/bin/bash
# usage: run_job.sh MODE ARM SEED [extra args]   (one simulation process; log in logs/)
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring/fresh_check_b1c
mkdir -p $D/logs
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
/home/fwdev/.venvs/rubiknetic/bin/python $D/fresh_run.py --mode $1 --arm $2 --seed $3 "${@:4}" > $D/logs/$1_$2_$3.txt 2>&1
