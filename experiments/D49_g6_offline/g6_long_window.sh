#!/bin/bash
# The two long plans in a window of their own (G6_LONG_PLANS_2026-12-26.md, section 7). Needs the user's yes.  bash g6_long_window.sh P-NNN
cd "$(dirname "$0")/../.." || exit 9
export OMP_NUM_THREADS=1
nice -n 15 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_long.py --sequence --model "${G6_CHECKOUT:-/mnt/c/dev/Rubiknetic}" --d64 "${G6_D64:-/mnt/c/dev/Rubiknetic_wt_gapcheck/experiments/D64_scored_plan_checks}" --approval "$1"
echo "exit $?"
