#!/bin/bash
# Run B in a window of its own (G6_RUN_B_CARD_2026-12-26.md). Needs the user's yes.  bash g6_run_b_window.sh P-NNN 528163,528165
cd "$(dirname "$0")/../.." || exit 9
export OMP_NUM_THREADS=1
nice -n 15 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/replay_g6_compile.py run_b --plans "$2" --model "${G6_CHECKOUT:-/mnt/c/dev/Rubiknetic}" --approval "$1"
echo "exit $?"
