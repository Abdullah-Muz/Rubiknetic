#!/bin/bash
# slice 4 development runs of the pilot blocks (reserve seeds); outputs in dev_runs4/
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
P=/home/fwdev/.venvs/rubiknetic/bin/python
O=$D/dev_runs4
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p $O $D/logs
run() { tag=$1; shift; $P $D/handoff.py --out $O --tag $tag "$@" > $D/logs/dev4_$tag.log 2>&1; }
run st_cl --seed 29889 --hold straddle --regrasp cl &
run st_cl --seed 29890 --hold straddle --regrasp cl &
run st_clff --seed 29889 --hold straddle &
run st_clff --seed 29890 --hold straddle &
run ext --seed 29891 --start extended &
run ext --seed 29892 --start extended &
run ext_st --seed 29893 --start extended --hold straddle &
run dp6 --seed 29894 --delta 6 &
run dm4 --seed 29895 --delta -4 &
wait
grep -h HANDOFF_DONE $D/logs/dev4_*.log | cut -c1-300
