#!/bin/bash
# usage: run.sh script args ; refuses when under 5000 MB available
a=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
[ "$a" -lt 5000 ] && { echo "only $a MB available"; exit 9; }
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$(dirname "$0")"
exec nice -n 15 /home/fwdev/.venvs/rubiknetic/bin/python -B "$@"
