cd /mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring/offset_fix; mkdir -p logs
PY=/home/fwdev/.venvs/rubiknetic/bin/python
for s in 50300 50301 50302 50303; do for c in base cage; do
  extra=""; [ $c = cage ] && extra="--qcage 0.30 --shift 0.006"
  OMP_NUM_THREADS=1 $PY of_run.py --seed $s --cand $c --t0only --tag t0_${c}_$s $extra > logs/t0_${c}_$s.log 2>&1 &
done; done; wait; grep -h SQ_DONE logs/t0_*.log | cut -c1-200
