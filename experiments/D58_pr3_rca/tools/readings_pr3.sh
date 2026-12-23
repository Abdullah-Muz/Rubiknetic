#!/bin/bash
# D58 readings step of runbook F4 (records only; NO simulation): the pre-stated checker check_pr3_readings.py (fixed
# file, b5c5f14, not edited), then apply_rulings.py beside it, with the guards the checker cannot have (second review,
# docs/REVIEW2_AFTER_PR3_TOOLS_2026-12-22.md, finding 3; written 2026-12-22 after PR3 launched and before any PR3
# record was read). Before either tool opens anything it refuses:
#   * a process list that cannot be read (ps failing or printing nothing; finding 8), or a live run.py / seq_tour /
#     run_pilot.sh process (PILOT_DONE stays in place during a manual resume, and so does a declaration);
#   * a marker other than the two named ones: the main tree's pilot_r3/logs/PILOT_DONE (existence only), or with
#     --run-ended the main tree's experiments/D36_pilot_report/results/pr3_run_ended.json, valid for this run
#     (run_ended.py: row in docs/DECISION_LOG.md, launch commit and time, no start since it was declared) and only
#     while PILOT_DONE is absent;
#   * a PILOT_DONE that does not prove the end (ruling V8, added 2026-12-23 after start 2 was killed and before any
#     PR3 record was opened): run_ended.py --pilot-ended also needs the "start<k> exit N" line in the highest start
#     log and no runner process (run_pilot.sh, run.py of pilot_r3, their spawn workers, orphans in the repo) in /proc;
#   * a missing D36 report, or an output that exists (outputs are never overwritten).
# Outputs (per report name, so a second walk such as pr3_pilot_final_2 gets its own; finding 11):
#   experiments/D58_pr3_rca/results/<name>_readings.json        the checker's output, unchanged
#   experiments/D58_pr3_rca/results/<name>_readings_ruled.json  apply_rulings.py's output (both readings side by side)
# Usage (WSL, after PR3 has ended and post_pr3.sh's report step; this worktree's copy, by path):
#   bash /mnt/c/dev/Rubiknetic_wt_post_pr3/experiments/D58_pr3_rca/tools/readings_pr3.sh [--name REPORT_NAME]
#        [--run-ended] [--trials s28163,...]     (--trials only for a record the checker cannot read; state the
#                                                 omitted tours; apply_rulings.py treats them as missing records)
# Exit 0 both written; 2 refused (nothing run); 1 a tool failed (its output, if any, is kept).
# Tests: D58R_TEST=1 with D58R_REPO (a synthetic repository; the real one is refused), D58R_PY, D58R_PS, D58R_OUT,
# D58R_PROC (a fabricated /proc folder)
# (tools/test_readings_pr3.py).
{
REAL_REPO=/mnt/c/dev/Rubiknetic
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
D58=$(dirname "$HERE")
die() { echo "REFUSED: $*" >&2; exit 2; }
if [ "${D58R_TEST:-0}" = 1 ]; then
  REPO=${D58R_REPO:?D58R_REPO is required in test mode}
  [ "$(readlink -f "$REPO")" = "$(readlink -f "$REAL_REPO" 2> /dev/null || echo none)" ] && die "test mode on the real repository"
  PY=${D58R_PY:?}; PSCMD=${D58R_PS:?}; OUTD=${D58R_OUT:?}; PROCDIR=${D58R_PROC:?}
else
  REPO=$REAL_REPO; PY=/home/fwdev/.venvs/rubiknetic/bin/python; PSCMD="ps -eo pid,ppid,args"; OUTD=$D58/results
  PROCDIR=/proc
fi
NAME=pr3_pilot_final; RUN_ENDED=0; TRIALS=
while [ $# -gt 0 ]; do
  case "$1" in
    --name) [ $# -ge 2 ] || die "--name needs a value"; NAME=$2; shift 2;;
    --run-ended) RUN_ENDED=1; shift;;
    --trials) [ $# -ge 2 ] || die "--trials needs a value"; TRIALS=$2; shift 2;;
    -h|--help) sed -n '2,27p' "$0"; exit 0;;
    *) die "unknown argument $1";;
  esac
done
case "$NAME" in *[!A-Za-z0-9_.-]*|"") die "--name may contain only letters, digits, '_', '.', '-'";; esac
case "$TRIALS" in *[!s0-9,]*) die "--trials is a comma list of trial ids";; esac
cd "$REPO" || die "cannot cd to $REPO"
export OMP_NUM_THREADS=1
L=$REPO/experiments/E9_scored_g4/pilot_r3/logs
DONE=$L/PILOT_DONE
ENDED=$REPO/experiments/D36_pilot_report/results/pr3_run_ended.json
PSOUT=$($PSCMD) && [ -n "$PSOUT" ] || die "the process list could not be read ($PSCMD); nothing opened"
RUNNING=$(printf '%s\n' "$PSOUT" | D58R_RE='(^|[ /])run\.py( |$)|seq_tour|run_pilot\.sh' \
  awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["D58R_RE"]')
[ -z "$RUNNING" ] || die "a run.py / seq_tour / run_pilot.sh process is alive (PR3 or a resume); nothing opened:
$RUNNING"
if [ "$RUN_ENDED" = 1 ]; then
  [ -e "$DONE" ] && die "--run-ended given but $DONE exists: the run ended normally; drop --run-ended"
  "$PY" -B "$HERE/run_ended.py" "$ENDED" "$L" >&2 || die "$ENDED is not a valid declaration for this run"
  MARK=$ENDED
else
  [ -e "$DONE" ] || die "$DONE does not exist: PR3 has not ended (a run declared ended: --run-ended)"
  "$PY" -B "$HERE/run_ended.py" --pilot-ended "$L" --proc "$PROCDIR" >&2 \
    || die "PILOT_DONE exists but PR3 has not ended (ruling V8: PILOT_DONE stays from an earlier start); nothing opened"
  MARK=$DONE
fi
REPORT=experiments/D36_pilot_report/results/$NAME.json
[ -f "$REPORT" ] || die "$REPORT is missing (post_pr3.sh report step)"
RD=$OUTD/${NAME}_readings.json
RU=$OUTD/${NAME}_readings_ruled.json
for f in "$RD" "$RU"; do [ -e "$f" ] && die "$f exists (outputs are never overwritten)"; done
mkdir -p "$OUTD" || die "cannot create $OUTD"
echo "readings_pr3: marker $MARK; report $REPORT; outputs $RD, $RU"
"$PY" -B "$D58/check_pr3_readings.py" --pr3-results-exist --pilot-done "$MARK" ${TRIALS:+--trials "$TRIALS"} \
  --out "$RD" || { echo "FAILED: check_pr3_readings.py exit $?" >&2; exit 1; }
"$PY" -B "$D58/apply_rulings.py" --pr3-results-exist --pilot-done "$MARK" --readings "$RD" --report "$REPORT" \
  --out "$RU" || { echo "FAILED: apply_rulings.py exit $?" >&2; exit 1; }
echo "readings_pr3: written $RD and $RU"
exit 0; }
