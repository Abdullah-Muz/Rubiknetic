#!/bin/bash
# D26 step 2 pilot (P-173/P-174; UNSCORED): full FIXED-coax tours without turns, fresh seeds
#   T1 one-layer 28120-28121, T2 straddle 28122-28123 (first batch). Outputs in pilot_tour/. Skips existing records.
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
P=/home/fwdev/.venvs/rubiknetic/bin/python
O=$D/pilot_tour
cd $D
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p $O $D/logs
for job in 28120:c1:T1 28121:c1:T1 28122:straddle:T2 28123:straddle:T2; do
  IFS=: read s hl b <<< "$job"
  [ -n "$ONLY" ] && ! echo " $ONLY " | grep -q " $s " && continue
  ls $O/tour_${s}_$b.json > /dev/null 2>&1 && { echo "$s skipped"; continue; }
  $P $D/tour.py --seed $s --hold $hl --out $O --tag $b > $D/logs/ptour_${s}_$b.log 2>&1 &
done
wait
grep -h TOUR_DONE $D/logs/ptour_*.log | cut -c1-300
echo PILOT_TOUR_FINISHED
