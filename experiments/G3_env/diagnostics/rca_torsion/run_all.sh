#!/bin/bash
# P-166 (2) pad torsion sensitivity: 2 identity runs at 0.005 + 14 runs at 0.009, 10 in parallel.
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_torsion
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/fwdev/.venvs/rubiknetic/bin/python
mkdir -p $D/runs/t0.005 $D/runs/t0.009 $D/logs
{
  echo "0.005 probe dist80 50712"; echo "0.005 fresh base 50502"
  for c in "dist80 50712" "dist80 50715" "dist40 50701" "dist80 50701"; do echo "0.009 probe $c"; done
  for s in 50502 50513 50515 50518 50534; do echo "0.009 fresh base $s"; echo "0.009 fresh b1c $s"; done
} | xargs -P 10 -L 1 bash -c '
  T=$0; K=$1; A=$2; S=$3; L='$D'/logs/t${T}_${K}_${A}_${S}.log
  if [ $K = probe ]; then '$PY' '$D'/torsion_run.py --torsion $T probe --cell $A --seed $S --out '$D'/runs/t$T/probe_${A}_${S}.npz > $L 2>&1
  else '$PY' '$D'/torsion_run.py --torsion $T fresh --arm $A --seed $S --out '$D'/runs/t$T > $L 2>&1; fi
  echo DONE $T $K $A $S $(tail -n 1 $L)'
echo ALL_DONE
