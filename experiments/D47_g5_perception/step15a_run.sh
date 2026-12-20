#!/bin/bash
# D47 step 15a: run the protocol checks one process at a time (STEP15A_PROTOCOL.md): T2 bench, C1/T1 calls A R X,
# C2/T3 the 12 step-14 shards with the new code. Before each start `free -g` available must be >= 5 GB (wait and
# re-check every 5 min, up to 60 min, then stop). Logs: step15a_<job>.log in this folder. No render, no MuJoCo step.
# Run (WSL): bash /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff/experiments/D47_g5_perception/step15a_run.sh [jobs...]
set -euo pipefail
ROOT=/mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff
D=$ROOT/experiments/D47_g5_perception
PY=/home/fwdev/.venvs/rubiknetic/bin/python
cd "$ROOT" || exit 2
[ "$(pwd)" = "$ROOT" ] || exit 2
JOBS=("$@")
if [ ${#JOBS[@]} -eq 0 ]; then
  JOBS=(bench calls:A calls:R calls:X)
  for p in A R X; do for s in none,low nominal pessimistic stress; do JOBS+=("e2e:$p:$s"); done; done
fi
mem_ok() { [ "$(free -g | awk '/^Mem:/ {print $7}')" -ge 5 ]; }
for j in "${JOBS[@]}"; do
  w=0
  until mem_ok; do
    [ $w -ge 12 ] && { echo "$(date -u +%FT%TZ) STOP: free memory below 5 GB for 60 min before $j"; exit 3; }
    echo "$(date -u +%FT%TZ) waiting for memory before $j: $(free -g | awk '/^Mem:/ {print $7}') GB"; sleep 300; w=$((w + 1))
  done
  IFS=: read -r mode a b <<< "$j"
  log=$D/step15a_${mode}${a:+_$a}${b:+_${b//,/-}}.log
  echo "$(date -u +%FT%TZ) START $j free $(free -g | awk '/^Mem:/ {print $7}') GB load $(cut -d' ' -f1-3 /proc/loadavg)"
  if env OMP_NUM_THREADS=1 PYTHONPATH=src /usr/bin/time -v "$PY" -B "$D/step15a_check.py" "$mode" ${a:+"$a"} ${b:+"$b"} \
       > "$log" 2>&1; then
    echo "$(date -u +%FT%TZ) END $j ok; peak RSS $(awk '/Maximum resident/ {print $6}' "$log") kB"
  else
    echo "$(date -u +%FT%TZ) END $j FAILED (see $log)"; exit 1
  fi
done
echo "$(date -u +%FT%TZ) ALL DONE"
