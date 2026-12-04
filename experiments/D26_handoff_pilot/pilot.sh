#!/bin/bash
# D26 pilot (P-168 HD §6.3 blocks, seeds +10; configuration P-169 + P-170 + P-171): 65 trials, 8 workers.
# Outputs in pilot_runs/ (handoff_<seed>[_<fault>]_<block>.json, trace_*, signals_*); logs in logs/pilot_*.log.
# usage (WSL): bash pilot.sh            # all 65
#              bash pilot.sh --list     # print the job table only
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
P=/home/fwdev/.venvs/rubiknetic/bin/python
O=$D/pilot_runs
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

jobs() {
  for s in $(seq 29810 29824); do echo "$s A1"; done
  for s in $(seq 29825 29834); do echo "$s A2 --start extended"; done
  dl=(2 -2 4 -4 6); i=0
  for s in $(seq 29835 29839); do echo "$s A3 --delta ${dl[$i]}"; i=$((i+1)); done
  for s in $(seq 29840 29854); do echo "$s B1 --hold straddle"; done
  for s in $(seq 29855 29864); do echo "$s B2 --hold straddle --start extended"; done
  s=29865
  for f in F1 F2 F3 F4 F5; do
    echo "$s $f --fault $f"; echo "$((s+1)) $f --fault $f"; s=$((s+2))
  done
}

if [ "$1" = "--list" ]; then jobs; jobs | wc -l; exit 0; fi
mkdir -p $O $D/logs
one() {
  s=$1; b=$2; shift 2
  if ls $O/handoff_${s}_*$b.json > /dev/null 2>&1; then echo "$s $b skipped (record exists)"; return; fi
  $P $D/handoff.py --seed $s --out $O --tag $b "$@" > $D/logs/pilot_${s}_$b.log 2>&1
  echo "$s $b exit=$? $(grep -h HANDOFF_DONE $D/logs/pilot_${s}_$b.log | cut -c1-160)"
}
export -f one; export P D O
jobs | xargs -P 8 -L 1 bash -c 'one "$@"' _
echo PILOT_FINISHED
