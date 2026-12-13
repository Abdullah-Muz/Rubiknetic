#!/bin/bash
# usage: bash tests.sh [WORKTREE_NAME]   (runs the G4 / D28 / D42 test files of /mnt/c/dev/WORKTREE_NAME)
N=${1:-Rubiknetic_wt_carryfix}
WT=/mnt/c/dev/$N
cd $WT
export OMP_NUM_THREADS=1 PYTHONPATH=$WT/src PYTHONDONTWRITEBYTECODE=1
export GIT_DIR=/mnt/c/dev/Rubiknetic/.git/worktrees/$N GIT_WORK_TREE=$WT
/home/fwdev/.venvs/rubiknetic/bin/python -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf \
  tests/test_g4_*.py tests/test_scored_g4_runner.py tests/test_d28_*.py $(ls tests/test_d42_*.py 2>/dev/null) 2>&1 | tail -30
