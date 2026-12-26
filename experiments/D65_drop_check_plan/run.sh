#!/bin/bash
# usage: run.sh script args   one process, no MuJoCo; refuses below 4000 MB available
cd "$(dirname "$0")" || exit 1
a=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
[ "$a" -lt 4000 ] && { echo "only $a MB available"; exit 9; }
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
exec timeout 170 nice -n 15 /home/fwdev/.venvs/rubiknetic/bin/python -B "$@" < /dev/null
