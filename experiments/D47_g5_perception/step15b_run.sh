#!/usr/bin/env bash
# D47 step 15b runner (DEVELOPMENT; protocol STEP15B_PROTOCOL.md B7): one process at a time, free >= 5 GB and no
# G4 round-3 compile / pilot job before each start. Usage: step15b_run.sh <log> -- <env/args...> (one job per line
# on stdin: "ENV=.. ENV=.. script args").
set -euo pipefail
cd /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff || exit 1
LOG="experiments/D47_g5_perception/$1"
PY=/home/fwdev/.venvs/rubiknetic/bin/python
while read -r line; do
  [ -z "$line" ] && continue
  for i in $(seq 1 24); do
    avail=$(free -g | awk '/^Mem:/{print $7}')
    g4=$(pgrep -f "compile_plans.sh|run_pilot.sh|E9_scored_g4/run.py" | grep -v "^$$\$" || true)
    if [ "$avail" -ge 5 ] && [ -z "$g4" ]; then break; fi
    echo "$(date -u +%FT%TZ) WAIT avail=${avail}G g4=[${g4}]" >> "$LOG"; sleep 300
  done
  echo "$(date -u +%FT%TZ) START avail=$(free -g | awk '/^Mem:/{print $7}')G load=$(cut -d' ' -f1-3 /proc/loadavg) :: $line" >> "$LOG"
  t0=$(date +%s)
  env OMP_NUM_THREADS=1 PYTHONPATH=src $line > "$LOG.cur" 2>&1 || { echo "$(date -u +%FT%TZ) FAIL :: $line" >> "$LOG"; tail -20 "$LOG.cur" >> "$LOG"; exit 1; }
  grep -v -i "warning\|compile()\|^$" "$LOG.cur" >> "$LOG" || true
  echo "$(date -u +%FT%TZ) END $(( $(date +%s) - t0 )) s :: $line" >> "$LOG"
done
rm -f "$LOG.cur"
echo "$(date -u +%FT%TZ) ALL DONE" >> "$LOG"
