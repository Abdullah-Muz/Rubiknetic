#!/bin/bash
# P-188 D-3 fault smoke tours (UNSCORED; smoke mode of run.py): 28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5,
# hold c1, one tour at a time. DRAFT: not to be run until README.md "Before launch" is complete (plans compiled and
# gated, trials.json built and reviewed, both committed). P-199 (3): runs AFTER the round-2 pilot, on the code to be
# frozen; the script refuses before pilot_r2/logs/PILOT_DONE exists and when a frozen path differs from the round-2
# launch commit (P-199 (2): a frozen controller change voids the pilot of record). Frozen-path check option B
# (frozen_check.py: controller paths must match; only its listed scoring/report/doc paths may differ); option A, all
# 82 FROZEN_PATHS, is the previous commit's check (README "Frozen-path check: options A and B"; user's decision).
# Modelled on pilot_r2/run_pilot.sh: tee'd start logs with a final "start<k> exit N" line (the format D36 report.py
# parses), HEAD logged, refusals before any simulation. The start runs through run_logged (tools/run_logged.sh, fixed
# 2026-12-19): run.py is no longer piped straight into tee, which hung when an orphaned worker kept the pipe open
# (round-2 start 1); a Ctrl-C ends the script after the "start<k> exit N" line. Differences: no deliberate
# kill-and-resume (P-188 D-3 does not ask for one; the round-2 pilot repeats it); a resume after an interruption
# (exit 3) is allowed, but only when asked explicitly with --resume (runbook step 9 (3): "Exit 3: resume with the same
# command", at most run.py MAX_STARTS = 6 starts); a tracked change anywhere in the tree is refused
# (D3_ALLOW_DIRTY_MD=1 tolerates changed *.md files only).
# Run in the FOREGROUND of the user's own WSL terminal (no setsid/nohup, not from a Claude Code background shell):
#   bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh            # first start
#   bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --resume   # only after a start ended with exit 3
# The body is one { ...; exit; } group: bash reads it whole before running it, so editing or checking out this file
# while it runs cannot change what the running launcher does (merge a change only after the run has ended anyway).
{
cd /mnt/c/dev/Rubiknetic || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
P=/home/fwdev/.venvs/rubiknetic/bin/python
D=experiments/E9_scored_g4/fault_smoke_d3
L=$D/logs
T=$D/trials.json
ARGS="smoke --trials $T --smoke-dir $D/run"
G="git --no-optional-locks"
RESUME=0
[ "$1" = "--resume" ] && RESUME=1
[ $# -le 1 ] && { [ $# = 0 ] || [ "$RESUME" = 1 ]; } || { echo "usage: $0 [--resume]" >&2; exit 2; }

die() { echo "REFUSED: $*" >&2; exit 2; }

# ---- pre-flight ----------------------------------------------------------------------------------------------------
[ -f "$T" ] || die "$T does not exist (README 'Before launch': make_trials.py after the compile)"
[ -f "$L/PILOT_DONE" ] && die "$L/PILOT_DONE exists: these tours have ended; read them with D36 report.py and verdict.py"
$G ls-files --error-unmatch "$T" > /dev/null 2>&1 || die "$T is not committed (runbook step 9 (2): A commits the list and plans)"
PLANS=$($P -B -c "import json,sys; print(' '.join(sorted({t['plan'] for t in json.load(open(sys.argv[1]))['trials']})))" "$T") \
  || die "cannot read the plan list from $T"
for f in $PLANS; do
  $G ls-files --error-unmatch "$f" > /dev/null 2>&1 || die "plan $f is not committed"
done
DIRTY=$($G status --porcelain -- "$T" $PLANS $D/make_trials.py $D/run_smoke.sh $D/frozen_check.py tools/run_logged.sh \
  tools/post_pilot_check.py)
[ -z "$DIRTY" ] || die "trials.json, a plan or a launcher file differs from the commit: $DIRTY"
TRACKED=$($G status --porcelain --untracked-files=no)
if [ -n "$TRACKED" ]; then
  if [ "${D3_ALLOW_DIRTY_MD:-0}" = 1 ] && [ -z "$(echo "$TRACKED" | grep -v '\.md$')" ]; then
    echo "note: tracked *.md files differ from HEAD (tolerated by D3_ALLOW_DIRTY_MD=1):"; echo "$TRACKED"
  else
    die "the work tree has tracked changes (commit or stash them; D3_ALLOW_DIRTY_MD=1 tolerates *.md only):
$TRACKED"
  fi
fi
R2L=experiments/E9_scored_g4/pilot_r2/logs
[ -f "$R2L/PILOT_DONE" ] || die "$R2L/PILOT_DONE is absent: P-199 (3) runs D-3 after the round-2 pilot (close it with D36 first)"
PH=$(awk '$1 == "head" {print $2; exit}' "$R2L/HEAD_at_launch.txt" 2> /dev/null)
[ -n "$PH" ] || die "no head line in $R2L/HEAD_at_launch.txt (the round-2 launch commit)"
# Frozen-path check, option B (PROPOSAL, README "Frozen-path check: options A and B"; user's decision pending): a
# controller path (tools/post_pilot_check.py CONTROLLER_PATHS) or a frozen path not on frozen_check.py
# ALLOWED_TO_DIFFER that differs from the round-2 launch commit refuses; listed scoring/report/doc paths may differ.
$P -B $D/frozen_check.py --base "$PH" || die "frozen_check.py (option B) refused or failed against the round-2 launch commit $PH (P-199 (2); user's decision)"
OTHERS=$(ps -eo pid,args | grep -E 'seq_tour\.py|replay\.py|E9_scored_g4/run\.py|compile_batch\.py|plan_provenance\.py|selfcheck\.py|run_pilot\.sh|compile_plans\.sh|D45_drop_injection' | grep -v grep)
[ -z "$OTHERS" ] || die "another MuJoCo job is running (one job at a time, runbook 'Conventions'):
$OTHERS"
$P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds 28135,28137,28139,28141,28143 \
    --plans experiments/D28_g4_planner/results/compiled/smoke_d3 > /dev/null || die "pilot_r2/check_plans.py fails on the plans"
$P -B -u experiments/E9_scored_g4/run.py $ARGS --dry-run || die "run.py smoke --dry-run refused the trial list"
if [ -f "$D/run/results/MANIFEST.json" ]; then
  [ "$RESUME" = 1 ] || die "$D/run already has a MANIFEST: a start ended or was interrupted; resume only with --resume after reading its log"
else
  [ "$RESUME" = 1 ] && die "--resume given but $D/run has no MANIFEST (nothing to resume)"
fi
. tools/run_logged.sh || die "cannot read tools/run_logged.sh (the start invocation)"
mkdir -p "$L"
k=$(( $(ls "$L"/start*.log 2> /dev/null | wc -l) + 1 ))
free -g
{ echo "launch_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "start $k"; echo "head $($G rev-parse HEAD)"; } | tee -a "$L/HEAD_at_launch.txt"

# ---- one start -----------------------------------------------------------------------------------------------------
RC=0; run_logged "$L/start$k.log" $P -u experiments/E9_scored_g4/run.py $ARGS || RC=$?
echo "start$k exit $RC" | tee -a "$L/start$k.log"                          # 0 complete, 2 refused, 3 interrupted
[ "$RK_INTERRUPTED" = 1 ] && { echo "interrupted (Ctrl-C) during start $k: stopped (exit $RC); resume only with --resume after reading the log"; exit 130; }
if [ "$RC" = 0 ]; then
  echo "DONE (D-3 fault smoke; the file name is the one D36 report.py reads)" > "$L/PILOT_DONE"
  echo "complete. Next: verdict.py --mode smoke and D36 report.py (README 'After the run')."
else
  echo "start$k ended with exit $RC: read $L/start$k.log; exit 3 -> resume with: bash $0 --resume (user's call)."
fi
exit; }
