#!/bin/bash
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_core_physics
bash $D/run_one.sh --seed 50033 --nmoves 1 --cf-kr-grip 5 --tag cf_s50033_m1_KR5 > $D/log_cf_kr5.txt 2>&1
