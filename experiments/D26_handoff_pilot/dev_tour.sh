#!/bin/bash
# D26 step 2 development: the tour (first half: --stop-after 5) on used reserve seeds; outputs in tour_dev/
D=/mnt/c/dev/Rubiknetic/experiments/D26_handoff_pilot
P=/home/fwdev/.venvs/rubiknetic/bin/python
O=$D/${OUT:-tour_dev}
cd $D
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p $O $D/logs
SA=${STOP:-5}
$P $D/tour.py --seed 29899 --stop-after $SA --out $O --tag c1 > $D/logs/tour_29899_c1.log 2>&1 &
$P $D/tour.py --seed 29889 --hold straddle --stop-after $SA --out $O --tag st > $D/logs/tour_29889_st.log 2>&1 &
wait
grep -h -A14 TOUR_DONE $D/logs/tour_2989[9]_c1.log $D/logs/tour_29889_st.log | cut -c1-400
for f in $D/logs/tour_29899_c1.log $D/logs/tour_29889_st.log; do grep -q TOUR_DONE $f || tail -20 $f; done
