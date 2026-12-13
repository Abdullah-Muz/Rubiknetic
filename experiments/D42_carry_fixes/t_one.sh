#!/bin/bash
WT=/mnt/c/dev/Rubiknetic_wt_carryfix
cd $WT
export OMP_NUM_THREADS=1 PYTHONPATH=$WT/src PYTHONDONTWRITEBYTECODE=1
export GIT_DIR=/mnt/c/dev/Rubiknetic/.git/worktrees/Rubiknetic_wt_carryfix GIT_WORK_TREE=$WT
/home/fwdev/.venvs/rubiknetic/bin/python -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf "$@" 2>&1 | tail -30
