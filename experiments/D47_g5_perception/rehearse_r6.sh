#!/bin/bash
# D47 step 24: the rehearsal of R6 in one go, in WSL, in the foreground; no render, MuJoCo is blocked. STEP24_R6_PROTOCOL.md section 7. About 15 minutes, 0.6 GB.
#   bash rehearse_r6.sh            start (with the cut), go on, check. After a stop: the same command; it goes on
# Needs committed programs. Do not commit while it runs.
set -uo pipefail
cd /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff || exit 2
export OMP_NUM_THREADS=1 LP_NUM_THREADS=1 PYTHONPATH=src
R="nice -n 15 /home/fwdev/.venvs/rubiknetic/bin/python -B experiments/D47_g5_perception/step24_rehearsal.py"
H=/tmp/g5_r6_rehearsal
if [ ! -d "$H" ]; then $R start "$H" || exit 1; fi
$R go "$H" || exit 1
$R check "$H"
