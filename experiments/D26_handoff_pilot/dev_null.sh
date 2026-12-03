#!/bin/bash
# slice 5 (P-170) development runs of the H3 torque nulling (reserve seeds); outputs in dev_runs5/
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
P=/home/fwdev/.venvs/rubiknetic/bin/python
O=$D/dev_runs5
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p $O $D/logs
run() { tag=$1; shift; $P $D/handoff.py --out $O --tag $tag "$@" > $D/logs/dev5_$tag.log 2>&1; }
run st_null --seed 29896 --hold straddle &
run st_null --seed 29897 --hold straddle &
run c1_null --seed 29898 &
wait
grep -h HANDOFF_DONE $D/logs/dev5_*.log | cut -c1-300
