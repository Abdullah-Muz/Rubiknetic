#!/bin/bash
# usage: [OUT=dir] [ARGS="..."] [TAG=t] dev_run.sh SEED[:FAULT]...
# development runs on reserve seeds, in parallel; logs in logs/; ARGS are passed to handoff.py, TAG names the variant
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
O=$D/${OUT:-dev_runs}
mkdir -p $D/logs $O
tagof() { s=${1%%:*}; f=${1#*:}; t=$s; [ "$f" != "$1" ] && t=${t}_$f; [ -n "$TAG" ] && t=${t}_$TAG; echo $t; }
for job in "$@"; do
  s=${job%%:*}; f=${job#*:}; extra="$ARGS"
  [ "$f" != "$job" ] && extra="$extra --fault $f"
  [ -n "$TAG" ] && extra="$extra --tag $TAG"
  /home/fwdev/.venvs/rubiknetic/bin/python $D/handoff.py --seed $s --out $O $extra > $D/logs/dev_$(tagof $job).log 2>&1 &
done
wait
for job in "$@"; do grep -h "HANDOFF_DONE" $D/logs/dev_$(tagof $job).log || tail -5 $D/logs/dev_$(tagof $job).log; done
