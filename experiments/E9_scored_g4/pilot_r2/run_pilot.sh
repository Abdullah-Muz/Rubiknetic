#!/bin/bash
# G4 pre-freeze pilot, round 2 of at most 2 (P-193 (b)-(e); UNSCORED; smoke mode of run.py). DRAFT: not to be run
# until README.md "Before launch" is complete (seed list approved and committed with trials.json and the plans).
# Modelled on pilot_d10/run_pilot.sh, with three changes:
#  - every start is logged through run_logged (tools/run_logged.sh: tee -a, exit code from inside the pipeline;
#    runbook "Conventions": the plain `> FILE 2>&1` of D10 let a late resource-tracker warning overwrite the
#    "start1 exit N" line, finding F1). Fixed 2026-12-19: the first version piped run.py straight into tee, and start 1
#    hung 2 h 20 min after its deliberate os._exit(3) because an orphaned spawn worker and the resource_tracker kept the
#    pipe open; run_logged stops what the runner left behind once it has exited. A Ctrl-C now ends the launcher after
#    the current start's "start<k> exit N" line (exit 130, no PILOT_DONE);
#  - pre-flight refusals: trials.json and the plans must be committed and unchanged (P-193 (b): committed before it
#    runs), no other MuJoCo job may be running, the trial list must pass `run.py smoke --dry-run`, and a pilot that
#    already ended or was interrupted after its scripted resume is never restarted by this script (P-188 O-2: the user
#    chooses a manual resume or abandonment);
#  - HEAD at launch is written to logs/HEAD_at_launch.txt (the zero-diff base moves to this commit, P-193 (d)).
# Kept from D10 (README "Kill and resume"): start 1 is stopped by the runner right after the first record is linked
# (--stop-after 1 --stop-point after_link), and start 2 resumes. Set R2_KILL_RESUME=0 to skip it (decision for the user).
# Run in the FOREGROUND of the user's own WSL terminal (no setsid/nohup, not from a Claude Code background shell):
#   bash experiments/E9_scored_g4/pilot_r2/run_pilot.sh
# The body is one { ...; exit; } group: bash reads it whole before running it, so editing or checking out this file
# while it runs cannot change what the running launcher does (merge a change only after the run has ended anyway).
{
cd /mnt/c/dev/Rubiknetic || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
P=/home/fwdev/.venvs/rubiknetic/bin/python
D=experiments/E9_scored_g4/pilot_r2
L=$D/logs
T=$D/trials.json
KILL_RESUME=${R2_KILL_RESUME:-1}
ARGS="smoke --trials $T --smoke-dir $D/run"
G="git --no-optional-locks"

die() { echo "REFUSED: $*" >&2; exit 2; }

# ---- pre-flight ----------------------------------------------------------------------------------------------------
[ -f "$T" ] || die "$T does not exist (README 'Before launch')"
[ -f "$L/PILOT_DONE" ] && die "$L/PILOT_DONE exists: this pilot has ended; close it with the D36 report (P-188 O-2), never restart it"
$G ls-files --error-unmatch "$T" > /dev/null 2>&1 || die "$T is not committed (P-193 (b))"
PLANS=$($P -B -c "import json,sys; print(' '.join(sorted({t['plan'] for t in json.load(open(sys.argv[1]))['trials']})))" "$T") \
  || die "cannot read the plan list from $T"
for f in $PLANS; do
  $G ls-files --error-unmatch "$f" > /dev/null 2>&1 || die "plan $f is not committed (P-193 (b))"
done
DIRTY=$($G status --porcelain -- "$T" $PLANS)
[ -z "$DIRTY" ] || die "trials.json or a plan differs from the commit: $DIRTY"
OTHERS=$(ps -eo pid,args | grep -E 'seq_tour\.py|D41_rca_replay/replay\.py|E9_scored_g4/run\.py|compile_batch\.py|plan_provenance\.py' | grep -v grep)
[ -z "$OTHERS" ] || die "another MuJoCo job is running (one job at a time, runbook 'Conventions'):
$OTHERS"
$P -B -u experiments/E9_scored_g4/run.py $ARGS --dry-run || die "run.py smoke --dry-run refused the trial list"
. tools/run_logged.sh || die "cannot read tools/run_logged.sh (the start invocation)"
mkdir -p "$L"
if [ -f "$D/run/results/MANIFEST.json" ]; then
  # the only automatic continuation is the scripted resume after the deliberate stop of start 1
  [ "$KILL_RESUME" = 1 ] && [ -f "$L/start1.log" ] && [ ! -f "$L/start2.log" ] \
    || die "$D/run already has a MANIFEST: an earlier start ended or was interrupted; the user chooses a manual resume or abandonment (P-188 O-2, README 'Close')"
fi
free -g
{ echo "launch_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "head $($G rev-parse HEAD)"; echo "kill_resume $KILL_RESUME"; } | tee -a "$L/HEAD_at_launch.txt"

# ---- starts --------------------------------------------------------------------------------------------------------
if [ "$KILL_RESUME" = 1 ]; then
  if [ ! -f "$D/run/results/MANIFEST.json" ]; then
    RC=0; run_logged "$L/start1.log" $P -u experiments/E9_scored_g4/run.py $ARGS --stop-after 1 --stop-point after_link || RC=$?
    echo "start1 exit $RC" | tee -a "$L/start1.log"                     # 3 expected (deliberate stop, run.py os._exit(3))
    [ "$RK_INTERRUPTED" = 1 ] && { echo "interrupted (Ctrl-C) during start 1: stopped; no PILOT_DONE written"; exit 130; }
  fi
  k=2
else
  k=1
fi
# one start (or the one scripted resume); any later interruption is left for review, not auto-resumed
RC=0; run_logged "$L/start$k.log" $P -u experiments/E9_scored_g4/run.py $ARGS || RC=$?
echo "start$k exit $RC" | tee -a "$L/start$k.log"                         # 0 complete, 2 refused, 3 interrupted
[ "$RK_INTERRUPTED" = 1 ] && { echo "interrupted (Ctrl-C) during start $k: stopped; no PILOT_DONE written"; exit 130; }
echo DONE > "$L/PILOT_DONE"                                               # written whatever the exit code (as D10)
echo "PILOT_DONE written. PILOT_DONE alone does not close the pilot: run the D36 report (README 'Close')."
exit; }
