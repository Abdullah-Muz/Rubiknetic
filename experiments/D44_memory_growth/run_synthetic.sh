cd /mnt/c/dev/Rubiknetic/experiments/D44_memory_growth
free -m | head -2
PY="/home/fwdev/.venvs/rubiknetic/bin/python -B"
: > synthetic_sizes.jsonl
for w in trace signals rca; do
  for mode in rss tm; do
    OMP_NUM_THREADS=1 $PY synthetic_sizes.py $w 20000 $mode | tee -a synthetic_sizes.jsonl
  done
done
