#!/bin/bash
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_core_physics
bash $D/run_one.sh --seed 50033 --nmoves 1 --oracle-align-closed 0.5 --cf-tilt-bound-deg 15 --tag cf_s50033_m1_alignClosed > $D/log_cf_alignC.txt 2>&1
