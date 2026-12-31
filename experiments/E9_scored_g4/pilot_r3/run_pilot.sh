#!/bin/bash
# G4 pre-freeze pilot, round 3 (label PR3; P-208 (2) variant B: c1 holds only, PR2's controller unchanged, 10 tours on
# seeds 28163-28172, pass rule 10 of 10; UNSCORED; smoke mode of run.py). DRAFT: not to be run until README.md
# "Before launch" is complete (round-3 rows recorded, B01 and the merges committed, plans compiled, gated and
# committed with trials.json).
# Modelled on pilot_r2/run_pilot.sh as fixed on g4-launcher-fix (2026-12-19), with every change kept:
#  - every start runs through run_logged (tools/run_logged.sh: tee -a, exit code from inside the pipeline; an orphaned
#    spawn worker or resource_tracker left after run.py's os._exit(3) no longer keeps the pipe open, which hung round
#    2's start 1 for 2 h 20 min); a Ctrl-C ends the launcher after the current "start<k> exit N" line (exit 130, no
#    PILOT_DONE);
#  - pre-flight refusals: trials.json and the plans committed and unchanged, no other MuJoCo job, `run.py smoke
#    --dry-run` passes, a pilot that ended or was interrupted after its scripted resume is never restarted here
#    (P-188 O-2: the user chooses a manual resume or abandonment);
#  - HEAD at launch is written to logs/HEAD_at_launch.txt (zero-diff base, P-193 (d) as amended for round 3).
# New for round 3:
#  - the trial list must be the PR3 list: label PR3, hold c1 on every trial, the seeds exactly the whole block
#    28163-28172, once each (P-208 (2): 10 tours; B01 v2's whole-block rule, round-3 review m2);
#  - B01 is checked by its effect (SCORED_HOLDS == ("c1",)), not by a patch hash, so v1 and v2 both satisfy it; v2 is
#    the reviewed revision (docs/G4_ROUND3_CONFIRMATION_SHEET.md);
#  - the variant-B scoring change (patch B01) must be in the launch commit (scored_list.SCORED_HOLDS == ("c1",)),
#    because a frozen-path change after launch would void the pilot (P-199 (2)) and the runner refuses a dirty
#    frozen path; tools/verify_g4.py and the D36 round-2 report (merged before launch, README step 2) must exist;
#  - pilot_r2/logs/PILOT_DONE must exist (PR2 ended) and no after-pilot replay may be running;
#  - low-memory wait at launch: before the first start the launcher waits (re-read every PR3_MEM_POLL_S = 60 s, at
#    most PR3_MEM_WAIT_MAX_S = 6 h) until MemAvailable >= PR3_LAUNCH_MIN_FREE_GB (default 4 GB), then starts; after 6 h
#    it refuses. The runner's own wait before each tour (P-186 (3), run.py wait_for_memory, min_free_mem_gb 2.0 in
#    trials.json) is unchanged.
# Kept from round 2 (README "Kill and resume"): start 1 is stopped by the runner right after the first record is linked
# (--stop-after 1 --stop-point after_link), and start 2 resumes. R3_KILL_RESUME=0 skips it (decision for the user).
# Run in the FOREGROUND of the user's own WSL terminal (no setsid/nohup, not from a Claude Code background shell):
#   bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh
# Tests / dry run: PR3_TEST=1 with PR3_REPO (a repository other than the real one), PR3_P (python or a stand-in),
# PR3_PS (a ps stand-in printing a header and "pid ppid args" lines), PR3_MEMINFO (a meminfo stand-in) replace the fixed values
# (pilot_r3/test_kit.py, pilot_r3/dryrun/dryrun.sh).
# The body is one { ...; exit; } group: bash reads it whole before running it, so editing or checking out this file
# while it runs cannot change what the running launcher does (merge a change only after the run has ended anyway).
{
REAL_REPO=/mnt/c/dev/Rubiknetic
if [ "${PR3_TEST:-0}" = 1 ]; then
  REPO=${PR3_REPO:?PR3_REPO is required in test mode}
  [ "$(readlink -f "$REPO")" = "$(readlink -f "$REAL_REPO" 2> /dev/null || echo none)" ] \
    && { echo "REFUSED: test mode on the real repository" >&2; exit 2; }
  P=${PR3_P:?PR3_P is required in test mode}
  PSCMD=${PR3_PS:-ps -eo pid,ppid,args}
  MEMINFO=${PR3_MEMINFO:-/proc/meminfo}
else
  REPO=$REAL_REPO
  P=/home/fwdev/.venvs/rubiknetic/bin/python
  PSCMD="ps -eo pid,ppid,args"
  MEMINFO=/proc/meminfo
fi
cd "$REPO" || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
D=experiments/E9_scored_g4/pilot_r3
L=$D/logs
T=$D/trials.json
KILL_RESUME=${R3_KILL_RESUME:-1}
MIN_FREE_GB=${PR3_LAUNCH_MIN_FREE_GB:-4}
MEM_POLL_S=${PR3_MEM_POLL_S:-60}
MEM_WAIT_MAX_S=${PR3_MEM_WAIT_MAX_S:-21600}
ARGS="smoke --trials $T --smoke-dir $D/run"
G="git --no-optional-locks"

die() { echo "REFUSED: $*" >&2; exit 2; }
mem_avail_gb() { awk '/^MemAvailable:/ {printf "%.2f", $2 / 1048576}' "$MEMINFO" 2> /dev/null; }

# ---- pre-flight ----------------------------------------------------------------------------------------------------
case "$KILL_RESUME" in 0|1) ;; *) die "R3_KILL_RESUME must be 0 or 1";; esac
[ -f "$T" ] || die "$T does not exist (README 'Before launch')"
[ -f "$L/PILOT_DONE" ] && die "$L/PILOT_DONE exists: this pilot has ended; close it with tools/post_pr3.sh (P-188 O-2), never restart it"
[ -f experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE ] || die "pilot_r2/logs/PILOT_DONE is absent: PR2 has not ended (P-207 records PR2)"
$G ls-files --error-unmatch "$T" > /dev/null 2>&1 || die "$T is not committed (committed before it runs, as P-193 (b))"
PLANS=$($P -B -c "import json,sys; print(' '.join(sorted({t['plan'] for t in json.load(open(sys.argv[1]))['trials']})))" "$T") \
  || die "cannot read the plan list from $T"
for f in $PLANS; do
  $G ls-files --error-unmatch "$f" > /dev/null 2>&1 || die "plan $f is not committed (P-193 (b))"
done
DIRTY=$($G status --porcelain -- "$T" $PLANS $D/run_pilot.sh $D/make_trials.py tools/run_logged.sh)
[ -z "$DIRTY" ] || die "trials.json, a plan or a launcher file differs from the commit: $DIRTY"
# the PR3 list (P-208 (2)): label PR3, hold c1 on every trial, exactly the seeds 28163-28172, no fault, unscored
$P -B - "$T" <<'PY' || die "$T is not the PR3 list (P-208 (2))"
import json, sys
doc = json.load(open(sys.argv[1], encoding="utf-8"))
ts = doc["trials"]
bad = [t.get("tid") for t in ts if t.get("exp") != "PR3" or t.get("hold") != "c1" or t.get("fault") is not None
       or t.get("scored") is not False or not (isinstance(t.get("seed"), int) and 28163 <= t["seed"] <= 28172)]
whole = sorted(t.get("seed") for t in ts if isinstance(t.get("seed"), int)) == list(range(28163, 28173))
if doc.get("mode") != "smoke" or not ts or bad or len({t["seed"] for t in ts}) != len(ts) or not whole:
    print(f"not a PR3 list: mode {doc.get('mode')!r}, {len(ts)} trials, offending {bad}, whole block 28163-28172 {whole}",
          file=sys.stderr)
    sys.exit(1)
print(f"PR3 list: {len(ts)} trials, seeds {ts[0]['seed']}-{ts[-1]['seed']}, holds {sorted({t['hold'] for t in ts})}")
PY
$P -B - <<'PY' || die "the variant-B scoring change (patch B01) is not in this commit: scored_list.SCORED_HOLDS != ('c1',) (README 'Before launch' step 3)"
import ast, sys
src = open("experiments/E9_scored_g4/scored_list.py", encoding="utf-8").read()
for n in ast.parse(src).body:
    if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "SCORED_HOLDS" for t in n.targets):
        sys.exit(0 if ast.literal_eval(n.value) == ("c1",) else 1)
sys.exit(1)
PY
for f in tools/run_logged.sh tools/verify_g4.py tools/g4_criteria_dump.py experiments/D36_pilot_report/round2.py; do
  [ -f "$f" ] || die "$f is absent: the before-launch merges are missing (README 'Before launch' step 2)"
done
# the pattern goes through the environment so that this check never matches itself; lines of this launcher and of
# its own subshells (pid or ppid = $$) are skipped
OTHERS=$($PSCMD | PR3_RE='seq_tour[.]py|replay[A-Za-z0-9_]*[.]py|after_pilot_queue|E9_scored_g4/run[.]py|compile_batch[.]py|plan_provenance[.]py|selfcheck[.]py|run_pilot[.]sh|run_smoke[.]sh|compile_plans[.]sh|D45_drop_injection|make_tour_gif' \
  awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["PR3_RE"]')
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
# ---- low-memory wait at launch -------------------------------------------------------------------------------------
W0=$(date +%s)
while :; do
  AV=$(mem_avail_gb)
  [ -n "$AV" ] || die "cannot read MemAvailable from $MEMINFO"
  awk -v a="$AV" -v m="$MIN_FREE_GB" 'BEGIN {exit !(a >= m)}' && break
  WAITED=$(( $(date +%s) - W0 ))
  [ "$WAITED" -ge "$MEM_WAIT_MAX_S" ] && die "MemAvailable $AV GB < $MIN_FREE_GB GB for $WAITED s (limit $MEM_WAIT_MAX_S s): nothing started"
  echo "launcher: MemAvailable $AV GB < $MIN_FREE_GB GB; waiting $MEM_POLL_S s (waited $WAITED s of at most $MEM_WAIT_MAX_S s)"
  sleep "$MEM_POLL_S"
done
echo "launcher: MemAvailable $AV GB >= $MIN_FREE_GB GB"
{ echo "launch_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "head $($G rev-parse HEAD)"; echo "kill_resume $KILL_RESUME"; echo "label PR3"; } | tee -a "$L/HEAD_at_launch.txt"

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
echo DONE > "$L/PILOT_DONE"                                               # written whatever the exit code (as D10, PR2)
echo "PILOT_DONE written. PILOT_DONE alone does not close the pilot: run tools/post_pr3.sh (README 'Close')."
exit; }
