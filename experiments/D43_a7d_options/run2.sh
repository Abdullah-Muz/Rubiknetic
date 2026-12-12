cd /mnt/c/dev/Rubiknetic/experiments/D43_a7d_options
export OMP_NUM_THREADS=1
P=/home/fwdev/.venvs/rubiknetic/bin/python
$P -B evaluate.py > evaluate_out.txt 2>&1
$P -B evaluate.py 0.1 > evaluate_out_noise0.1.txt 2>&1
$P -B evaluate.py 0.3 > evaluate_out_noise0.3.txt 2>&1
