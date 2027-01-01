#!/bin/bash
# Scored G4 launcher (readiness gap G4; PROPOSAL, not yet approved; DRAFT: not to be run before the freeze row of
# docs/DECISION_LOG.md, runbook step 13, and the user's go). One start of `run.py scored` per invocation, logged; never
# a second start on its own.
# Modelled on fault_smoke_d3/run_smoke.sh and pilot_r2/run_pilot.sh (branch g4-launcher-fix): the start runs through
# run_logged, SOURCED from tools/run_logged.sh (the merged path; one copy of the function, with its tests in
# tools/test_run_logged.py), so an orphaned spawn worker cannot hang the launcher after os._exit, the log gets
# "start<k> exit N" as its last line, and a Ctrl-C ends the launcher after that line (exit 130). tools/run_logged.sh
# arrives on main with the g4-launcher-fix merge (POST_PR2_MERGE_PLAN.md); before it, this script refuses.
#
# Refusals (exit 2, before any simulation; G4_SCORED_RUN_READINESS.md steps 7-10, runbook steps 13-14):
#  1. run.py FROZEN is not True (the pre-registration is not frozen);
#  2. G4_FREEZE_COMMIT (the freeze commit named in the freeze row) is unset, unknown, not an ancestor of HEAD, or any
#     run.py FROZEN_PATHS entry differs between it and HEAD (zero-diff, step 7.4), or is dirty / untracked in the tree
#     (P-188 D-4 a, as run.py itself);
#  3. scored_trials.json or a plan it names is not committed or differs from HEAD; this launcher or tools/run_logged.sh
#     differs from HEAD; any tracked change in the tree;
#  4. another MuJoCo job (or launcher) is running (one job at a time, P-196; runbook "Conventions");
#  5. memory gate (P-200 (2)): the list's config.min_free_mem_gb is missing, below 2.0 or not a multiple of 0.5 GB
#     (the rule max(2.0, 1.5 P) rounded up to 0.5 GB); with G4_MEM_THRESHOLD_JSON (pr2_mem_threshold.py --out) it must
#     equal that file's min_free_mem_gb; MemAvailable below it, or free disk below config.min_free_disk_gb (P-189);
#  6. `run.py scored --dry-run` refuses the registered list (load_trials + scored_list rules; no simulation);
#  7. restart policy: a run that ended (scored_logs/RUN_DONE) is never started again (next: verdict.py); a results
#     folder with a MANIFEST is resumed only with --resume, which the user gives after reading the last start log
#     (P-188 O-2; run.py resumes with the same command, at most MAX_STARTS = 6 starts); --resume without a MANIFEST,
#     after a start that ended with exit 0, or with 6 starts already in STARTS.txt, is refused;
#  7b. §7.3, rule 6 of P-300: before every start that follows another, verdict.py --may-resume reads the start logs, STARTS.txt and
#     scored_logs/INTERRUPTIONS.txt (one function for the launcher and the verdict). It says no after an end by our own program, after a second one
#     without a shown cause, after MAX_STARTS starts, and as long as the cause of an end is not written down; it prints the beginning of the line to write;
#  8. not in the foreground of a terminal (stdin not a TTY; P-186 (5): the user's own terminal, no nohup/setsid).
# Logs: experiments/E9_scored_g4/scored_logs/start<k>.log and HEAD_at_launch.txt (PROPOSAL; the runbook step 14 text
# names scored_run_log.txt for the bare command).
#
# Run (WSL, the user's own terminal, foreground):
#   G4_FREEZE_COMMIT=<sha> [G4_MEM_THRESHOLD_JSON=/tmp/pr2_mem_threshold.json] bash experiments/E9_scored_g4/run_scored.sh
#   G4_FREEZE_COMMIT=<sha> bash experiments/E9_scored_g4/run_scored.sh --resume   # only after reading an exit-3 log
# Tests: RUN_SCORED_TEST=1 with RS_REPO (a synthetic repository; the real one is refused), RS_P (a fake python),
# RS_MEMINFO and RS_PS replace the fixed paths (experiments/E9_scored_g4/test_run_scored.py); HEAD_at_launch.txt
# records test_mode.
# The body is one { ...; exit; } group: bash reads it whole before running it, so editing or checking out this file
# while it runs cannot change what the running launcher does.
{
REAL_REPO=/mnt/c/dev/Rubiknetic
TEST=${RUN_SCORED_TEST:-0}
if [ "$TEST" = 1 ]; then
  REPO=${RS_REPO:?RS_REPO is required in test mode}
  case "${REPO%/}" in "$REAL_REPO"|"$REAL_REPO/") echo "REFUSED: test mode on the real repository" >&2; exit 2;; esac
  [ "$(readlink -f "$REPO")" = "$(readlink -f "$REAL_REPO" 2> /dev/null || echo none)" ] \
    && { echo "REFUSED: test mode on the real repository" >&2; exit 2; }
  P=${RS_P:?RS_P is required in test mode}
  MEMINFO=${RS_MEMINFO:-/proc/meminfo}
  PSCMD=${RS_PS:-ps -eo pid,ppid,args}
  echo "TEST MODE (RUN_SCORED_TEST=1): repo $REPO, python $P"
else
  REPO=$REAL_REPO
  P=/home/fwdev/.venvs/rubiknetic/bin/python
  MEMINFO=/proc/meminfo
  PSCMD="ps -eo pid,ppid,args"
fi
cd "$REPO" || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
D=experiments/E9_scored_g4
L=$D/scored_logs
T=$D/scored_trials.json
RUNPY=$D/run.py
RES=$D/results
G="git --no-optional-locks"
MAX_STARTS=6
RESUME=0
[ "$1" = "--resume" ] && RESUME=1
[ $# -le 1 ] && { [ $# = 0 ] || [ "$RESUME" = 1 ]; } || { echo "usage: $0 [--resume]" >&2; exit 2; }

die() { echo "REFUSED: $*" >&2; exit 2; }
pyast() {  # pyast NAME FILE: the literal value of a top-level assignment NAME in FILE (list joined by spaces)
  $P -B -c "import ast, sys
for n in ast.parse(open(sys.argv[2], encoding='utf-8').read()).body:
    if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == sys.argv[1] for t in n.targets):
        v = ast.literal_eval(n.value)
        print(' '.join(v) if isinstance(v, list) else v)
        break
else:
    sys.exit(1)" "$1" "$2"
}
cfg() {    # cfg KEY: config[KEY] of the registered list ("None" if missing)
  $P -B -c "import json, sys; print(json.load(open(sys.argv[1], encoding='utf-8'))['config'].get(sys.argv[2]))" "$T" "$1"
}

# ---- pre-flight (nothing below starts a simulation until the start section) ----------------------------------------
[ "$TEST" = 1 ] || [ -t 0 ] || die "stdin is not a terminal: run in the foreground of your own WSL terminal (P-186 (5))"
[ -f "$L/RUN_DONE" ] && die "$L/RUN_DONE exists: the scored run has ended; next is verdict.py (runbook step 14), never a restart"
# 1 frozen
[ "$(pyast FROZEN "$RUNPY")" = True ] || die "run.py FROZEN is not True: the G4 pre-registration is not frozen"
# 2 freeze commit, zero-diff and clean frozen paths
FC=${G4_FREEZE_COMMIT:-}
[ -n "$FC" ] || die "G4_FREEZE_COMMIT is not set (the freeze commit named in the DECISION_LOG freeze row)"
FC=$($G rev-parse --verify -q "$FC^{commit}") || die "G4_FREEZE_COMMIT ${G4_FREEZE_COMMIT} is not a commit"
$G merge-base --is-ancestor "$FC" HEAD || die "the freeze commit $FC is not an ancestor of HEAD"
FP=$(pyast FROZEN_PATHS "$RUNPY") || die "cannot read run.py FROZEN_PATHS"
[ -n "$FP" ] || die "run.py FROZEN_PATHS is empty"
CH=$($G diff --name-only "$FC" HEAD -- $FP) || die "git diff against the freeze commit failed"
[ -z "$CH" ] || die "frozen paths differ between the freeze commit $FC and HEAD (zero-diff, readiness step 7.4):
$CH"
DIRTY=$($G status --porcelain -- $FP)
[ -z "$DIRTY" ] || die "uncommitted or untracked changes under frozen paths (P-188 D-4 a):
$DIRTY"
# 3 registered list, plans and launcher files committed and unchanged; no tracked change anywhere
[ -f "$T" ] || die "$T does not exist (written in the freeze commit)"
$G ls-files --error-unmatch "$T" > /dev/null 2>&1 || die "$T is not committed"
PLANS=$($P -B -c "import json, sys; print(' '.join(sorted({t['plan'] for t in json.load(open(sys.argv[1], encoding='utf-8'))['trials']})))" "$T") \
  || die "cannot read the plan list from $T"
[ -n "$PLANS" ] || die "$T names no plan"
for f in $PLANS; do
  $G ls-files --error-unmatch "$f" > /dev/null 2>&1 || die "plan $f is not committed"
done
[ -f tools/run_logged.sh ] || die "tools/run_logged.sh is absent (merge g4-launcher-fix first, POST_PR2_MERGE_PLAN.md)"
DIRTY=$($G status --porcelain -- "$T" $PLANS "$D/run_scored.sh" tools/run_logged.sh)
[ -z "$DIRTY" ] || die "the registered list, a plan or a launcher file differs from HEAD:
$DIRTY"
TRACKED=$($G status --porcelain --untracked-files=no)
[ -z "$TRACKED" ] || die "the work tree has tracked changes (commit or stash them first):
$TRACKED"
# 4 one MuJoCo job at a time (pattern passed through the environment, so this check does not match itself)
OTHERS=$($PSCMD | RS_RE='seq_tour\.py|replay\.py|E9_scored_g4/run\.py|compile_batch\.py|plan_provenance\.py|selfcheck\.py|run_pilot\.sh|run_smoke\.sh|run_scored\.sh|compile_plans\.sh|freeze_tests\.sh|D45_drop_injection' \
  awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["RS_RE"]')
[ -z "$OTHERS" ] || die "another MuJoCo job or launcher is running (one job at a time, P-196):
$OTHERS"
# 4b the recorder: without its file an end from outside cannot be shown (§7.3), and a restart of the machine ends the recorder too
$PSCMD | RS_RE='scored_run_recorder\.py' awk 'NR > 1 && $0 ~ ENVIRON["RS_RE"] { f = 1 } END { exit !f }' \
  || die "the recorder is not running: start tools/scored_run_recorder.py in a second window first, before every start and resume (§7.3)"
# 5 memory gate (P-200 (2)) and disk (P-189)
MIN=$(cfg min_free_mem_gb) || die "cannot read config.min_free_mem_gb"
awk -v m="$MIN" 'BEGIN { if (m !~ /^[0-9]+(\.[0-9]+)?$/) exit 1; if (m + 0 < 2.0) exit 1; if (m * 2 != int(m * 2)) exit 1 }' \
  || die "config.min_free_mem_gb = $MIN is not max(2.0, 1.5 P) rounded up to 0.5 GB (P-200 (2))"
if [ -n "${G4_MEM_THRESHOLD_JSON:-}" ]; then
  WANT=$($P -B -c "import json, sys; print(json.load(open(sys.argv[1], encoding='utf-8'))['min_free_mem_gb'])" "$G4_MEM_THRESHOLD_JSON") \
    || die "cannot read min_free_mem_gb from $G4_MEM_THRESHOLD_JSON"
  awk -v a="$MIN" -v b="$WANT" 'BEGIN { exit !(a + 0 == b + 0) }' \
    || die "config.min_free_mem_gb $MIN != $WANT from $G4_MEM_THRESHOLD_JSON (pr2_mem_threshold.py, P-200 (2))"
fi
AVAIL_KB=$(awk '/^MemAvailable:/ { print $2 }' "$MEMINFO")
[ -n "$AVAIL_KB" ] || die "MemAvailable cannot be read from $MEMINFO"
AVAIL=$(awk -v k="$AVAIL_KB" 'BEGIN { printf "%.2f", k / 1048576 }')
awk -v k="$AVAIL_KB" -v m="$MIN" 'BEGIN { exit !(k / 1048576 >= m + 0) }' \
  || die "$AVAIL GB memory available < min_free_mem_gb $MIN GB (P-200 (2)); free memory first (other WSL jobs, P-185 (3))"
DISK_MIN=$(cfg min_free_disk_gb) || die "cannot read config.min_free_disk_gb"
DISK_KB=$(df -Pk . | awk 'NR == 2 { print $4 }')
awk -v k="$DISK_KB" -v m="$DISK_MIN" 'BEGIN { exit !(m != "None" && k / 1e6 >= m + 0) }' \
  || die "free disk $(awk -v k="$DISK_KB" 'BEGIN { printf "%.1f", k / 1e6 }') GB < min_free_disk_gb $DISK_MIN (P-189)"
# 6 dry run first
$P -B -u "$RUNPY" scored --dry-run || die "run.py scored --dry-run refused the registered list"
# 7 restart policy (the user decides every resume)
NSTARTS=0
[ -f "$RES/STARTS.txt" ] && NSTARTS=$(grep -c . "$RES/STARTS.txt")
if [ -f "$RES/MANIFEST.json" ]; then
  [ "$RESUME" = 1 ] || die "$RES has a MANIFEST: an earlier start ended or was interrupted; read its log, then the user decides: --resume, or stop and verdict.py --run-stopped"
  LAST=$(ls "$L"/start*.log 2> /dev/null | sed 's/.*start\([0-9]*\)\.log/\1/' | sort -n | tail -1)
  [ -n "$LAST" ] && tail -1 "$L/start$LAST.log" | grep -qx "start$LAST exit 0" \
    && die "start $LAST ended with exit 0 (complete): nothing to resume"
else
  [ "$RESUME" = 1 ] && die "--resume given but $RES has no MANIFEST (nothing to resume)"
fi
if ls "$L"/start*.log > /dev/null 2>&1 || [ -f "$RES/STARTS.txt" ]; then
  WHY=$($P -B "$D/verdict.py" "$RES" --may-resume 2>&1) || die "§7.3, rule 6 of P-300 ($L/INTERRUPTIONS.txt):
$WHY"
fi
. tools/run_logged.sh || die "cannot read tools/run_logged.sh (the start invocation)"
mkdir -p "$L"
k=$(( $({ echo 0; ls "$L"/start*.log 2> /dev/null | sed 's/.*start\([0-9]*\)\.log/\1/'; sed -n 's/^start \([0-9]*\)$/\1/p' "$L/HEAD_at_launch.txt" 2> /dev/null; } | sort -n | tail -1) + 1 ))   # never a number twice
AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
free -g 2> /dev/null
{ echo "launch_utc $AT"; echo "start $k"; echo "head $($G rev-parse HEAD)"; echo "freeze_commit $FC"
  echo "resume $RESUME"; echo "min_free_mem_gb $MIN"; echo "mem_available_gb $AVAIL"; echo "starts_before $NSTARTS"
  echo "test_mode $TEST"; } | tee -a "$L/HEAD_at_launch.txt"

# ---- one start -----------------------------------------------------------------------------------------------------
echo "launch $k $AT boot $(cat /proc/sys/kernel/random/boot_id 2> /dev/null || echo unknown)" > "$L/start$k.log"      # number and time name this start for good
sync "$L/start$k.log" "$L/HEAD_at_launch.txt" "$L"                        # on the disk before anything can break off
export G4_LAUNCH="$k $AT"                                                  # run.py writes it into its line of STARTS.txt
RC=0; run_logged "$L/start$k.log" $P -u "$RUNPY" scored || RC=$?
echo "start$k exit $RC" | tee -a "$L/start$k.log"                          # 0 complete, 2 refused, 3 interrupted
[ "$RK_INTERRUPTED" = 1 ] && { echo "interrupted (Ctrl-C) during start $k (exit $RC): stopped; read $L/start$k.log; any resume is the user's decision (--resume)"; exit 130; }
if [ "$RC" = 0 ]; then
  echo "DONE (scored G4 run complete)" > "$L/RUN_DONE"
  echo "complete. Next (runbook step 14): verdict.py experiments/E9_scored_g4/results --mode scored, the §7.6 re-runs (selfcheck.py rerun), commit the records and logs."
else
  # exit 128 + N: run.py was killed by signal N (e.g. 137 = SIGKILL, an out-of-memory kill), not refused or interrupted
  [ "$RC" -gt 128 ] 2> /dev/null && echo "start$k: run.py was killed by signal $((RC - 128)) ($(kill -l $((RC - 128)) 2> /dev/null | sed 's/^/SIG/')); check memory (dmesg, free -g) before any resume"
  echo "start$k ended with exit $RC: read $L/start$k.log. This launcher never restarts on its own: exit 3 or a signal -> the user decides (resume: G4_FREEZE_COMMIT=$FC bash $0 --resume; or stop: verdict.py --run-stopped)."
fi
exit $RC; }
