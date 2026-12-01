#!/bin/bash
# pre-freeze validation on OLD pilot seeds (not fresh): B0 reproduction, cage reproduction, void abort
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring/fresh_check
bash $D/run_job.sh full base 50033 --nmoves 1 --out $D/validation_runs &
bash $D/run_job.sh start cage 50033 --out $D/validation_runs &
bash $D/run_job.sh start base 50033 --out $D/validation_runs &
bash $D/run_job.sh full base 50004 --out $D/validation_runs &
bash $D/run_job.sh full cage 50001 --nmoves 1 --out $D/validation_runs &
wait; echo VAL_DONE
