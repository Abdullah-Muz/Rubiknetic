#!/bin/bash
# usage: bash run.sh script.py args...   (WSL; worktree code on PYTHONPATH; numpy-only scripts unless stated)
WT=/mnt/c/dev/Rubiknetic_wt_carryfix
cd $WT/experiments/D42_carry_fixes
export OMP_NUM_THREADS=1 PYTHONPATH=$WT/src
export GIT_DIR=/mnt/c/dev/Rubiknetic/.git/worktrees/Rubiknetic_wt_carryfix GIT_WORK_TREE=$WT
/home/fwdev/.venvs/rubiknetic/bin/python -B "$@"
