#!/bin/bash
# D81: the seven flights one after another, then the reading. In a window of its own; one simulation at a time.
{
cd "$(dirname "$0")" || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$(cd ../.. && pwd)/src PYTHONDONTWRITEBYTECODE=1
P=/home/fwdev/.venvs/rubiknetic/bin/python; O=out/drops; mkdir -p $O
for f in ${*:-S1 S2 S3 T1 T2 T3 T4}; do
  [ -f $O/${f}_clean.json ] && { echo "$f is there"; continue; }
  [ "$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)" -ge 4000 ] || { echo "REFUSED: less than 4 GB free" >&2; exit 2; }
  ps -eo args | grep -E "rubiknetic/bin/python .*(seq_tour|replay_square|run\.py|inject\.py|handoff\.py|compile)" | grep -v grep && { echo "REFUSED: another simulation runs" >&2; exit 2; }
  echo "$(date -u +%FT%TZ) $f: start" | tee -a $O/PROGRESS.txt
  $P -B -u drops.py --flight $f > $O/$f.log 2>&1; c=$?
  echo "$(date -u +%FT%TZ) $f: end $c" | tee -a $O/PROGRESS.txt
  [ $c -eq 0 ] || exit $c
done
echo "all flown"; exit 0; }
