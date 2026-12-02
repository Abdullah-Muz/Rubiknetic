#!/bin/bash
# usage: queue.sh NPAR JOBFILE   (JOBFILE: one "MODE ARM SEED" per line; finished jobs are skipped by fresh_run.py)
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring/fresh_check_b1c
xargs -P $1 -L 1 bash $D/run_job.sh < $2
echo QUEUE_DONE
