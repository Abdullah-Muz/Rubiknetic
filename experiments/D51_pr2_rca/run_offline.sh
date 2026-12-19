#!/bin/bash
# D51 offline analysis (records only; no simulation). WSL: bash experiments/D51_pr2_rca/run_offline.sh
set -e
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/fwdev/.venvs/rubiknetic/bin/python
for s in extract_tables.py history_scan.py closure_settle.py closure_pose.py turn_pose.py analyse.py; do
  echo "== $s"; $PY -B $s > /dev/null
done
echo "tables/ and results/summary.json written"
