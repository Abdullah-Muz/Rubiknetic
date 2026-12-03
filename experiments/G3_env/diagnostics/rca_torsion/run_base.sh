#!/bin/bash
# The six B0 ("base" in fresh_run) jobs of run_all.sh, relaunched after the arm-name fix.
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_torsion
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/fwdev/.venvs/rubiknetic/bin/python
for js in "0.005 50502" "0.009 50502" "0.009 50513" "0.009 50515" "0.009 50518" "0.009 50534"; do set -- $js
  $PY $D/torsion_run.py --torsion $1 fresh --arm base --seed $2 --out $D/runs/t$1 > $D/logs/t$1_fresh_base_$2.log 2>&1 &
done
wait; echo BASE_DONE
