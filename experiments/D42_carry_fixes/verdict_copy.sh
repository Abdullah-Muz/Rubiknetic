#!/bin/bash
# usage: verdict_copy.sh WORKTREE_NAME LABEL   (re-judge a private copy of the D10 pilot results with that worktree's verdict.py)
N=$1; L=$2; WT=/mnt/c/dev/$N
D=$HOME/d42_verdict/$L
rm -rf $D; mkdir -p $D
cp -r /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run $D/run
rm -rf $D/run/verdict_runs
cp /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/trials.json $D/trials.json
cd $WT
export OMP_NUM_THREADS=1 PYTHONPATH=$WT/src PYTHONDONTWRITEBYTECODE=1
export GIT_DIR=/mnt/c/dev/Rubiknetic/.git/worktrees/$N GIT_WORK_TREE=$WT
/home/fwdev/.venvs/rubiknetic/bin/python -B experiments/E9_scored_g4/verdict.py $D/run/results --mode smoke --trials $D/trials.json > $D/stdout.txt 2>&1
echo "exit $?"
ls $D/run/verdict_runs
tail -5 $D/stdout.txt
