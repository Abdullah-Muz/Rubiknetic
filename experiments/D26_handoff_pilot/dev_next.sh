#!/bin/bash
# P-173 step 1 development: B->A at FIXED's next grasp (A enters R), on used reserve seeds; outputs in dev_runs6/
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
P=/home/fwdev/.venvs/rubiknetic/bin/python
O=$D/${OUT:-dev_runs6}
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p $O $D/logs
run() { tag=$1; shift; $P $D/handoff.py --out $O --tag $tag --next R "$@" > $D/logs/dev6_${tag}_$2.log 2>&1; }
run nextc1 --seed 29899 &
run nextc1 --seed 29878 &
run nextc1 --seed 29881 &
run nextst --seed 29889 --hold straddle &
run nextst --seed 29890 --hold straddle &
wait
grep -h HANDOFF_DONE $D/logs/dev6_*.log | cut -c1-400
for f in $D/logs/dev6_*.log; do grep -q HANDOFF_DONE $f || { echo "== $f"; tail -5 $f; }; done
