#!/bin/bash
# usage: dev_run.sh SEED... (development runs on reserve seeds, in parallel; logs in logs/)
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p $D/logs
for s in "$@"; do
  /home/fwdev/.venvs/rubiknetic/bin/python $D/handoff.py --seed $s --out $D/dev_runs > $D/logs/dev_$s.log 2>&1 &
done
wait; grep -h "HANDOFF_DONE" $D/logs/dev_*.log
