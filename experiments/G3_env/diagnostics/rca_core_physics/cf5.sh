#!/bin/bash
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_core_physics
bash $D/run_one.sh --seed 50033 --nmoves 1 --cf-padA-mu 2.0 --tag cf_s50033_m1_padAmu2 > $D/log_cf_mu2.txt 2>&1
