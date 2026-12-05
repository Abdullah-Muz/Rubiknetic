#!/bin/bash
# D26 step 3 development (P-176; HD §6.6 (3); UNSCORED): full tours with turns (tour.py --turns), used reserve seeds.
# Usage: OUT=turn_dev1 TURNS=6:D bash turn_dev.sh 29899:c1 29889:straddle ...
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
P=/home/fwdev/.venvs/rubiknetic/bin/python
O=$D/${OUT:-turn_dev1}
cd $D
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p $O $D/logs
for job in "$@"; do
  s=${job%%:*}; hl=${job#*:}
  $P $D/tour.py --seed $s --hold $hl --out $O --tag $hl --turns ${TURNS:-6:D} > $D/logs/turn_$(basename $O)_${s}_$hl.log 2>&1 &
done
wait
for job in "$@"; do s=${job%%:*}; hl=${job#*:}; grep -h -A3 TOUR_DONE $D/logs/turn_$(basename $O)_${s}_$hl.log | cut -c1-300; done
