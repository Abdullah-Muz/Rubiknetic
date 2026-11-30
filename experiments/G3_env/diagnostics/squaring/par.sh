#!/bin/bash
# usage: par.sh NPAR "args1" "args2" ...  -- runs sq_run.py jobs, at most NPAR at a time; log per tag in logs/
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring
mkdir -p $D/logs
N=$1; shift
for job in "$@"; do
  while [ $(jobs -rp | wc -l) -ge $N ]; do sleep 2; done
  tag=$(echo $job | sed -E 's/.*--tag ([^ ]+).*/\1/')
  bash $D/run_sq.sh $job > $D/logs/$tag.txt 2>&1 &
done
wait
echo PAR_DONE
