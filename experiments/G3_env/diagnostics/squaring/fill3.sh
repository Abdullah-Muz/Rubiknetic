#!/bin/bash
D=/mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring
# stop MY dispatcher chain for the full cage runs (after_screen.sh -> full_cage.sh -> par.sh); running sims continue
for p in $(pgrep -f '[a]fter_screen.sh') $(pgrep -f '[f]ull_cage.sh') $(pgrep -f '[p]ar.sh 3 .*full_cage'); do kill $p; done
sleep 1
ls $D/logs/ | grep full_cage
pgrep -fa '[s]q_run.py' | grep -o 'tag [^ ]*'
bash $D/par.sh 3 "--seed 50016 --cand cage --qcage 0.30 --shift 0.006 --nmoves 3 --tag full_cage_50016" "--seed 50011 --cand cage --qcage 0.30 --shift 0.006 --nmoves 3 --tag full_cage_50011" "--seed 50008 --cand cage --qcage 0.30 --shift 0.006 --nmoves 3 --tag full_cage_50008"
