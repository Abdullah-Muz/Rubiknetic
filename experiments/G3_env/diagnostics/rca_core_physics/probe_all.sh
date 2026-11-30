#!/bin/bash
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_core_physics
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
P=/home/fwdev/.venvs/rubiknetic/bin/python
$P $D/t0_probe.py 50000 50001 50002 50003 50007 50008 50009 50010 50011 50012 50013 50014 50015 50016 50017 50018 > $D/log_probe_a.txt 2>&1 &
$P $D/t0_probe.py 50019 50021 50022 50023 50025 50026 50027 50028 50029 50030 50031 50032 50033 50034 50035 50037 50039 > $D/log_probe_b.txt 2>&1 &
wait
echo PROBE_DONE
