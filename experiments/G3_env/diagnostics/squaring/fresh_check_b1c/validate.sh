#!/bin/bash
# pre-freeze validation on OLD seeds only (P-159 pilot seeds and P-160 dev seeds; not fresh)
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring/fresh_check_b1c
bash $D/run_job.sh full base 50033 --nmoves 1 --out $D/validation_runs &
bash $D/run_job.sh full cage 50001 --nmoves 1 --out $D/validation_runs &
bash $D/run_job.sh full base 50004 --out $D/validation_runs &
bash $D/run_job.sh start cage 50033 --out $D/validation_runs &
bash $D/run_job.sh start b1c 50300 --out $D/validation_runs &
bash $D/run_job.sh full b1c 50323 --out $D/validation_runs &
bash $D/run_job.sh start base 50300 --out $D/validation_runs &
wait; echo VAL_DONE
