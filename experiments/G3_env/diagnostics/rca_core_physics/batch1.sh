#!/bin/bash
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_core_physics
bash $D/run_one.sh --seed 50030 --tag s50030_full > $D/log_s50030_full.txt 2>&1 &
bash $D/run_one.sh --seed 50011 --tag s50011_full > $D/log_s50011_full.txt 2>&1 &
bash $D/run_one.sh --seed 50033 --nmoves 1 --cf-padA-solref 0.002 --tag cf_s50033_m1_padAstiff > $D/log_cf_padAstiff.txt 2>&1 &
wait
echo BATCH1_DONE
