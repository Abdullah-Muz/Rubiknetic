#!/bin/bash
# FROZEN.md §7 validation runs V1-V3 on dev seed 50323 only (in parallel); V4 = cmaes.py self-test; V5 = driver --smoke
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/oracle_dist80
V=$D/validation
PY=/home/fwdev/.venvs/rubiknetic/bin/python
mkdir -p $V
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
Z='[[0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0]]'
A='[[0.2,0.2,0.2,0.2,0.2,0.2,0.5,0,0,0,0,0.9]]'
$PY $D/../stress_b1c/stress_run.py --cell dist80 --arm b1c --seed 50323 --out $V > $V/v1_stress.log 2>&1 &
$PY $D/oracle_eval.py --seed 50323 --upto 2 --theta "$Z" --out $V/v1_zero_full.json > $V/v1_zero_full.log 2>&1 &
$PY $D/oracle_eval.py --seed 50323 --upto 0 --theta "$Z" --out $V/v2_zero_upto0.json > $V/v2_zero_upto0.log 2>&1 &
$PY $D/oracle_eval.py --seed 50323 --upto 1 --theta "$Z" --out $V/v2_zero_upto1.json > $V/v2_zero_upto1.log 2>&1 &
$PY $D/oracle_eval.py --seed 50323 --upto 0 --theta "$A" --out $V/v3_actions_upto0.json > $V/v3_actions_upto0.log 2>&1 &
wait
echo VALIDATE_DONE
