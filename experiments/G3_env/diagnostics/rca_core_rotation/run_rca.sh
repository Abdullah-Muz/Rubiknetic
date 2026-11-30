#!/bin/bash
# Runs the records-only RCA (no simulation). Usage: wsl -d Ubuntu-24.04 -- bash <this file>
cd /mnt/c/dev/Rubiknetic || exit 1
/home/fwdev/.venvs/rubiknetic/bin/python experiments/G3_env/diagnostics/rca_core_rotation/rca_records.py
