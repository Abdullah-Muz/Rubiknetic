cd /mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring/offset_fix; mkdir -p logs
PY=/home/fwdev/.venvs/rubiknetic/bin/python
for s2 in 0.0025 0.0035 0.0045; do for s in 50300 50301 50302 50303; do
  SHIFT2=$s2 OMP_NUM_THREADS=1 $PY of_run.py --seed $s --cand cage --qcage 0.30 --shift 0.006 --t0only --tag t0_cage2_${s2}_$s > logs/t0_cage2_${s2}_$s.log 2>&1 &
done; done; wait; grep -h SQ_DONE logs/t0_cage2_*.log | cut -c1-150
