#!/bin/bash
# D55 parallel-throughput benchmark (UNSCORED; PROTOCOL.md). Run in the WSL terminal, inside tmux (or nohup):
#   bash experiments/D55_scaling_bench/run_bench.sh --dry-run        # plan, estimate, checks; starts nothing
#   bash experiments/D55_scaling_bench/run_bench.sh                  # run (re-run the same command to resume)
# Extra arguments go to bench.py (--run-id, --retry-skipped, --keep-arrays; --levels/--reps/--max-hours are recorded
# deviations from the design). After the run, analyse.py writes results/<run-id>/analysis.json.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
PY="${D55_PYTHON:-/home/fwdev/.venvs/rubiknetic/bin/python}"
[ -x "$PY" ] || { echo "python not found: $PY (set D55_PYTHON)" >&2; exit 2; }
[ -f "$REPO/experiments/D28_g4_planner/seq_tour.py" ] || { echo "not a Rubiknetic tree: $REPO" >&2; exit 2; }
cd "$REPO"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$REPO/src"
RUN_ID=run1
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  [ "${args[$i]}" = "--run-id" ] && RUN_ID="${args[$((i + 1))]}"
done
echo "== D55 bench: repo $REPO, python $PY, $(date -u +%FT%TZ)"
free -g | sed -n '1,2p'
set +e
"$PY" -B "$HERE/bench.py" "$@"
rc=$?
set -e
case " $* " in *" --dry-run "*) exit $rc ;; esac
if [ $rc -eq 0 ] && [ -d "$HERE/results/$RUN_ID/runs" ]; then
  "$PY" -B "$HERE/analyse.py" "$HERE/results/$RUN_ID"
fi
exit $rc
