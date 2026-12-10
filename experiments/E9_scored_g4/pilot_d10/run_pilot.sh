#!/bin/bash
# D10 pre-freeze pilot (P-183 D10, P-185 (1); UNSCORED). Start 1 is killed by the runner right after the first
# record is linked (--stop-after 1 --stop-point after_link: record linked, ledger line not yet written), then the
# same command without the stop resumes (reconciles the ledger, stops the leftover worker) and runs the rest.
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
P=/home/fwdev/.venvs/rubiknetic/bin/python
L=experiments/E9_scored_g4/pilot_d10/logs; mkdir -p $L
ARGS="smoke --trials experiments/E9_scored_g4/pilot_d10/trials.json --smoke-dir experiments/E9_scored_g4/pilot_d10/run"
if [ ! -f experiments/E9_scored_g4/pilot_d10/run/results/MANIFEST.json ]; then
  $P -u experiments/E9_scored_g4/run.py $ARGS --stop-after 1 --stop-point after_link > $L/start1.log 2>&1
  echo "start1 exit $?" >> $L/start1.log
fi
# one automatic resume only (the deliberate kill); any later interruption is left for review, not auto-resumed
k=$(( $(ls $L/start*.log 2>/dev/null | wc -l) + 1 ))
$P -u experiments/E9_scored_g4/run.py $ARGS > $L/start$k.log 2>&1
echo "start$k exit $?" >> $L/start$k.log
echo DONE > $L/PILOT_DONE
