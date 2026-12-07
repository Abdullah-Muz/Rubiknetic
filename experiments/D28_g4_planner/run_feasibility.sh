cd /mnt/c/dev/Rubiknetic/experiments/D28_g4_planner
mkdir -p logs results
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
setsid nohup /home/fwdev/.venvs/rubiknetic/bin/python -u planner.py --n 1000 > logs/feasibility.log 2>&1 < /dev/null &
sleep 3; echo launched
