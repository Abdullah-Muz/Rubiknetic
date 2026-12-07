#!/bin/bash
# D26 step-3 pilot (P-177): 4 fresh tours, two at a time
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot; P=/home/fwdev/.venvs/rubiknetic/bin/python
cd $D; mkdir -p turn_pilot logs
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
run() { $P tour.py --seed $1 --hold $2 --out $D/turn_pilot --tag $2 --turns 0:U,2:L,4:R,6:D,8:B,10:F > logs/turn_pilot_$1_$2.log 2>&1; }
run 28124 c1 & run 28125 straddle & wait
run 28126 c1 & run 28127 straddle & wait
echo PILOT3_DONE > logs/turn_pilot_DONE
