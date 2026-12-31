#!/bin/bash
# Run A or B in a window of its own (G6_COMPILE_ONE_PLAN_2026-12-26.md, section 7). Needs the user's yes.  bash g6_run_a_window.sh P-NNN [528165]
cd "$(dirname "$0")/../.." || exit 9
export OMP_NUM_THREADS=1
nice -n 15 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_one.py --model "${G6_CHECKOUT:-/mnt/c/dev/Rubiknetic}" --run --approval "$1" --plan "${2:-528164}"
echo "exit $?"
