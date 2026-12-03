#!/bin/bash
# P-167: the physically motivated bracket, pad torsional friction 0 m, on the same 14 runs as run_all.sh at 0.009.
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_torsion
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/fwdev/.venvs/rubiknetic/bin/python
T=0.0
mkdir -p $D/runs/t$T $D/logs
for c in "dist80 50712" "dist80 50715" "dist40 50701" "dist80 50701"; do set -- $c
  $PY $D/torsion_run.py --torsion $T probe --cell $1 --seed $2 --out $D/runs/t$T/probe_$1_$2.npz > $D/logs/t${T}_probe_$1_$2.log 2>&1 &
done
for s in 50502 50513 50515 50518 50534; do for a in base b1c; do
  $PY $D/torsion_run.py --torsion $T fresh --arm $a --seed $s --out $D/runs/t$T > $D/logs/t${T}_fresh_${a}_$s.log 2>&1 &
done; done
wait; echo ZERO_DONE; grep -h "DONE\|Error" $D/logs/t${T}_*.log
