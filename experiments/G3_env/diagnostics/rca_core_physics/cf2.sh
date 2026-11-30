#!/bin/bash
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_core_physics
bash $D/run_one.sh --seed 50033 --nmoves 1 --oracle-moment-null 0.5 --tag cf_s50033_m1_oracleMnull > $D/log_cf_oracle.txt 2>&1
