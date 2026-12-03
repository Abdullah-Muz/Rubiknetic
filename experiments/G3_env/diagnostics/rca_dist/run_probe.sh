#!/bin/bash
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_dist
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1
PY=/home/fwdev/.venvs/rubiknetic/bin/python
for js in "dist80 50712" "dist80 50715" "dist40 50701" "dist80 50701"; do set -- $js
  $PY $D/probe.py --cell $1 --seed $2 --out $D/probe_$1_$2.npz > $D/probe_$1_$2.log 2>&1 &
done
wait; echo PROBES_DONE; tail -n 2 $D/probe_*.log
