#!/bin/bash
# D26 step 2 development: full tours (10 handoffs + carry) with B's target re-zero; used reserve seeds; tour_dev2/
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
P=/home/fwdev/.venvs/rubiknetic/bin/python
O=$D/${OUT:-tour_dev2}
cd $D
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p $O $D/logs
for job in "$@"; do
  s=${job%%:*}; hl=${job#*:}
  $P $D/tour.py --seed $s --hold $hl --out $O --tag $hl > $D/logs/tour2_${s}_$hl.log 2>&1 &
done
wait
for job in "$@"; do s=${job%%:*}; hl=${job#*:}; grep -h -A14 TOUR_DONE $D/logs/tour2_${s}_$hl.log | cut -c1-300 || tail -20 $D/logs/tour2_${s}_$hl.log; done
