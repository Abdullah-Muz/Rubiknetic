# usage: queue.sh NPAR jobfile ; each line: ENV_ASSIGNMENTS|args for of_run.py
cd /mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring/offset_fix; mkdir -p logs
PY=/home/fwdev/.venvs/rubiknetic/bin/python
run() { envs="${1%%|*}"; args="${1#*|}"; tag=$(echo "$args" | sed -n 's/.*--tag \([^ ]*\).*/\1/p'); [ -f runs/$tag.json ] && return; env $envs OMP_NUM_THREADS=1 $PY of_run.py $args > logs/$tag.log 2>&1; }
export -f run; export PY
cat "$2" | xargs -P "$1" -I{} bash -c 'run "{}"'
