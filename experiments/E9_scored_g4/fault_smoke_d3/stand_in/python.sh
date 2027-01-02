#!/bin/bash
# STAND-IN for python in the dry run: a start of run.py goes to driver.py, the check of the model files says yes, the compiler is compile_here.py, the comparison of the measured scene with the one here gets a made-up one (gaps_here.py), everything else is the real python with a guard that forbids building a MuJoCo model.
H=$(cd "$(dirname "$0")" && pwd); PY=/home/fwdev/.venvs/rubiknetic/bin/python
export PYTHONPATH="$H/../../pilot_r3/dryrun/guard:$PYTHONPATH" PR3_GUARD_LOG=/dev/null
case " $* " in
  *" tools/install_artifact_bundle.py --check "*) exit 0;;
  *" compile_batch.py "*) while [ $# -gt 0 ]; do case "$1" in compile_batch.py) shift; break;; esac; shift; done; exec "$PY" -u -B "$H/compile_here.py" "$@";;
  *"gaps_aimed.py together "*) while [ $# -gt 0 ]; do case "$1" in *gaps_aimed.py) shift; break;; esac; shift; done; exec "$PY" -B "$H/gaps_here.py" "$@";;
  *"E9_scored_g4/run.py "*--dry-run*) exec "$PY" "$@";;
  *"E9_scored_g4/run.py "*) while [ $# -gt 0 ]; do case "$1" in *run.py) shift; break;; esac; shift; done; exec "$PY" -u -B "$H/driver.py" "$@";;
esac
exec "$PY" "$@"
