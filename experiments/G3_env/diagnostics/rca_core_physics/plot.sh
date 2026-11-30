#!/bin/bash
# plotting only (the rubiknetic venv has no matplotlib; the drake venv's matplotlib 3.11.2 reads the npz logs)
cd /mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/rca_core_physics
/home/fwdev/.venvs/drake/bin/python rca_plot.py "$@"
