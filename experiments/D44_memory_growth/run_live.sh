cd /mnt/c/dev/Rubiknetic/experiments/D44_memory_growth
free -g | tee live_free_before.txt
avail=$(free -g | awk '/^Mem:/{print $7}')
if [ "$avail" -lt 5 ]; then echo "SKIP: available ${avail} GB < 5 GB"; exit 0; fi
rm -f live_29899.jsonl
OMP_NUM_THREADS=1 PYTHONPATH=/mnt/c/dev/Rubiknetic/src timeout -s INT 290 /home/fwdev/.venvs/rubiknetic/bin/python -B measure_live.py live_29899.json > live_29899.log 2>&1
echo "exit $?"
