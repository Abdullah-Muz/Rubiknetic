#!/bin/bash
set -euo pipefail
free -g
avail=$(free -g | awk '/^Mem:/{print $7}')
if [ "$avail" -lt 5 ]; then echo "only ${avail} GB available; stop"; exit 9; fi
cd /mnt/c/dev/Rubiknetic_wt_g7_repro
test "$(pwd)" = /mnt/c/dev/Rubiknetic_wt_g7_repro
export OMP_NUM_THREADS=1
PY="/home/fwdev/.venvs/rubiknetic/bin/python -B"
S=<SCRATCH>
echo "== $(date -u +%FT%TZ) branch $(git --git-dir=/mnt/c/dev/Rubiknetic/.git/worktrees/Rubiknetic_wt_g7_repro rev-parse --short HEAD) (+ uncommitted test file)"
echo "== T1 dry run, real PR2 manifest (git main), source = main working tree (read only; nothing copied)"
set +e
/usr/bin/time -f "wall %e s, maxrss %M KB" $PY tools/build_artifact_bundle.py --repo /mnt/c/dev/Rubiknetic \
  --manifest-rev main --tracked-rev main --source-root /mnt/c/dev/Rubiknetic --json $S/plan_2026-12-22.json
echo "exit $?"
set -e
echo "== pytest tools/test_build_artifact_bundle.py (synthetic repositories in pytest tmp_path)"
/usr/bin/time -f "wall %e s, maxrss %M KB" $PY -m pytest -p no:cacheprovider -rA tools/test_build_artifact_bundle.py 2>&1 | grep -E '^(PASSED|FAILED|SKIPPED|ERROR)|passed|failed|wall' 
