#!/bin/bash
# Python stand-in for the PR3 kit dry run (REHEARSAL ONLY): every call goes to the real venv python with the
# no-model guard first on PYTHONPATH, except a `run.py smoke` START (not --dry-run), which goes to driver.py (run.py's
# main() with the stand-in executor). Used as PR3_P (run_pilot.sh) and PP_P (post_pr3.sh).
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${PR3_REAL_PY:-/home/fwdev/.venvs/rubiknetic/bin/python}
REPO=$(cd "$HERE/../../../.." && pwd)
export PYTHONPATH="$HERE/guard:$REPO/src${PYTHONPATH:+:$PYTHONPATH}"
export PR3_GUARD_LOG=${PR3_GUARD_LOG:-$HERE/guard.log}
is_run=0; is_dry=0
for a in "$@"; do
  case "$a" in experiments/E9_scored_g4/run.py|*/E9_scored_g4/run.py) is_run=1;; --dry-run) is_dry=1;; esac
done
if [ $is_run = 1 ] && [ $is_dry = 0 ]; then
  args=(); skip=1
  for a in "$@"; do
    if [ $skip = 1 ]; then case "$a" in *run.py) skip=0;; esac; continue; fi
    args+=("$a")
  done
  exec "$PY" -u "$HERE/driver.py" "${args[@]}"
fi
exec "$PY" "$@"
