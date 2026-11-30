#!/bin/bash
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_core_physics
bash $D/run_one.sh --seed 50033 --nmoves 1 --oracle-align 1.0 --cf-tilt-bound-deg 5 --tag cf_s50033_m1_alignB > $D/log_cf_align.txt 2>&1
