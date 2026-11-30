#!/bin/bash
# start the full cage episodes once the cage move-1 screen has finished (keeps <= 6 sims with the regrip screen)
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring
until [ $(grep -l SQ_DONE $D/logs/m1_cage_*.txt 2>/dev/null | wc -l) -ge 15 ]; do sleep 15; done
echo "full start $(date)"
bash $D/full_cage.sh 3
