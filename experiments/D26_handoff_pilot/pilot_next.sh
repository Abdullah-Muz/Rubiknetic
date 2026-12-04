#!/bin/bash
# D26 step 1 pilot (P-173/P-174; UNSCORED): B->A at FIXED's next grasp (A enters R), fresh seeds 28100-28119.
#   N1 one-layer hold 28100-28109, N2 straddle 28110-28119. Configuration as the D26 pilot (P-169..P-171) + --next R.
# Outputs in pilot_next/; logs in logs/pnext_*.log. Skips seeds that already have a record (resume).
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
P=/home/fwdev/.venvs/rubiknetic/bin/python
O=$D/pilot_next
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
jobs() {
  for s in $(seq 28100 28109); do echo "$s N1"; done
  for s in $(seq 28110 28119); do echo "$s N2 --hold straddle"; done
}
if [ "$1" = "--list" ]; then jobs; jobs | wc -l; exit 0; fi
mkdir -p $O $D/logs
one() {
  s=$1; b=$2; shift 2
  if ls $O/handoff_${s}_$b.json > /dev/null 2>&1; then echo "$s $b skipped (record exists)"; return; fi
  $P $D/handoff.py --seed $s --out $O --tag $b --next R "$@" > $D/logs/pnext_${s}_$b.log 2>&1
  echo "$s $b exit=$? $(grep -h HANDOFF_DONE $D/logs/pnext_${s}_$b.log | cut -c1-160)"
}
export -f one; export P D O
jobs | xargs -P ${WORKERS:-8} -L 1 bash -c 'one "$@"' _
echo PILOT_NEXT_FINISHED
