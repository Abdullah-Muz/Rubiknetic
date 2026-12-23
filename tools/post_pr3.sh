#!/bin/bash
# Post-PR3 orchestrator (PROPOSAL; prepared 2026-12-20 for the round-3 pilot PR3 of P-208 (2); NOT RUN for real).
# The round-3 variant of tools/post_pr2.sh (branch g4-postpilot-prep). Differences: it never assumes a pass (the walk
# forks after the verdict: PASS -> merges and freeze; FAIL -> RCA and the user's scope decision, no fourth round;
# INCOMPLETE -> resume or abandonment); the pilot folder, label, trial count and launch commit come from the PR3 kit
# (pilot_r3/trials.json, pilot_r3/logs/HEAD_at_launch.txt), not from constants; there is no merge-1 STOP, because the
# report and re-judge tools are merged BEFORE the PR3 launch (pilot_r3/README.md "Before launch" step 2; merging them
# after launch would change files the runner compares on resume); the freeze uses the regenerated selfcheck patch 03R
# (no hard-coded key) and the PR3 key.
# It never decides, merges, commits, edits docs/DECISION_LOG.md, or starts a simulation: every automated step only
# reads files, git and the process list, or writes NEW report files (never overwrites one).
#
# Steps (--from STEP starts at STEP; a STOP prints the decision and the exact command that continues):
#   verify     read-only: process list, logs, last start-log lines, STARTS/LEDGER counts, launch commit, git status
#   report     D36 report results/<name>.{json,md} (new name only) and tools/post_pilot_check.py (read-only)
#   rejudge    independent second judge: tools/g4_criteria_dump.py (criteria.py, own process) and tools/verify_g4.py
#              (no judging code shared with criteria.py) -> results/<name>_criteria_dump.json, _rejudge.txt,
#              _rejudge.json; STOP on any disagreement, INVALID cause or tool error (never resolved here)
#   reading    the mechanical PR3 reading (post_pr3_lib.py reading, with rulings V1/V3/V4) ->
#              results/<name>_pr3_check.json, then STOP PR3 verdict: U confirms PASS / FAIL / INCOMPLETE / UNDECIDABLE
#   derive     (needs --outcome) PASS/FAIL: min_free_mem_gb on max(PR2, PR3) peak RSS, selfcheck key (lowest-seed PR3
#              trial with a ledger line), fill_rev3_pilot.py (new files); INCOMPLETE: STOP resume or abandonment
#   commit     every outcome (P-193 (e): every pilot is reported): STOP records/logs commit and the PR3 DECISION_LOG
#              row wording (U approves); UNDECIDABLE ends here
#   scope      FAIL, or INCOMPLETE abandoned under a named row (--abandon-row P-<n>): STOP RCA and the user's scope
#              decision; no fourth round (P-209, P-210 (2)); the walk ends
#   merge2     PASS only: STOP merge approval 2 (g4-post-pr3-plan FIRST (review finding 2), then g4-freeze-prep,
#              g4-d45-inject, g4-tour-gif, g4-postpilot-prep, g4-freeze-r3; then T1 R3, T2 R3B, T3 P206, SC1_01
#              (moved here from the freeze, rehearsal 2026-12-22 blocker 4) and the E4A/E7A commit:
#              APPLY_ORDER_VARIANT_B.md, gap G-2; g7-techreport-update last, once its PR3 placeholders are filled)
#   postmerge  PASS only: read-only: freeze_groups.py list; no uncommitted change under the controller paths;
#              controller-path zero-diff against the PR3 launch commit; B01 in force (SCORED_HOLDS == ("c1",))
#   d3         PASS only: STOP D-3 fault smoke tours (P-199 (3) with round 3; already c1; option B, P-201 (1))
#   d45        PASS only: STOP D45 stage 0 (P-201 (2))
#   gif        PASS only: STOP D50 tour GIF (optional media)
#   freeze     PASS only: STOP freeze (the compute-cap decision first; revision 3 with the c1 text written and
#              reviewed on a branch, in its own worktree, that carries series S, then on main: the checks before S,
#              the series with 01R and 03R, SC1_02 (P-217), FC1-FC3, the check of RB's paths and of the staged set,
#              the reviewed PREREG files, FC4 if the cap row is approved, the fill check before the commit, seed search
#              reading 2, freeze tests with the PR3 selfcheck record, then the kept verdict.py re-judge of the PR3
#              records; FREEZE_COMMIT_EDITS.md on g4-freeze-r3)
#
# Refusals (exit 2), at EVERY invocation before any step: a run.py / seq_tour / run_pilot.sh process running, or a
# process list that cannot be read (ps failing or printing nothing); --abandon-row naming no row of
# docs/DECISION_LOG.md; pilot_r3/logs/PILOT_DONE absent (unless --run-ended and a valid declaration, below); unknown step; a step after
# reading without --outcome; --outcome disagreeing with the mechanical reading; a step outside the outcome's path
# (PASS: ... commit merge2 ... freeze; FAIL: ... commit scope; INCOMPLETE: ... commit scope (scope only with
# --abandon-row); UNDECIDABLE: commit only); a step's precondition failing.
# Run ended WITHOUT PILOT_DONE (interrupted by Ctrl-C, a reboot or the reaper, or abandoned; review finding 8): nobody
# writes PILOT_DONE by hand. Once the user has recorded the end in a decision-log row:
#   bash <this script> --declare-ended P-<row>     (no process alive, PILOT_DONE absent; writes the NEW file
#                                                   experiments/D36_pilot_report/results/pr3_run_ended.json, never
#                                                   anything under pilot_r3/; then exits)
# and then add --run-ended to every later call (the declaration is validated each time and printed). The row must be
# in docs/DECISION_LOG.md; the declaration records the launch commit and time and the start state, and lapses when the
# run moves (a later resume; experiments/D58_pr3_rca/tools/run_ended.py; second review, finding 2).
# Rulings (experiments/D58_pr3_rca/PR3_RULINGS_BEFORE_READING.md, f526cb5 and addendum 2 00780704; this text written
# 2026-12-22 after PR3 launched and before any PR3 record was read): V1, V3, V4 make the reading UNDECIDABLE
# (post_pr3_lib.py); V2: after an unplanned interruption a manual resume cannot give PASS (the kill-and-resume check
# fails), printed wherever a resume is offered; V5: a declared run never reads PASS (UNDECIDABLE); V6: a PENDING
# kill-and-resume check is UNDECIDABLE with the missing lines named (a FAIL still fails PR3).
# Exit codes: 0 --list/--help or the end of a read-only step run; 10 stopped at a STOP point; 2 refused; 1 a step failed.
#
# Usage (WSL, after PR3 has ended; review finding 2: run THIS branch's script by its worktree path; it works on the
# main tree and uses its own post_pr3_lib.py):
#   bash /mnt/c/dev/Rubiknetic_wt_post_pr3/tools/post_pr3.sh [--from STEP] [--outcome PASS|FAIL|INCOMPLETE|UNDECIDABLE]
#        [--name REPORT_NAME] [--abandon-row P-<n>] [--run-ended] [--declare-ended P-<n>] [--list]
# Tests: POST_PR3_TEST=1 with PP_REPO (a synthetic repository; the real one is refused), PP_P (python), PP_PS (a ps
# stand-in printing "pid ppid args" lines) replace the fixed values (tools/test_post_pr3.py; pilot_r3/dryrun/).
{
REAL_REPO=/mnt/c/dev/Rubiknetic
SELF=$(readlink -f "$0" 2> /dev/null || echo "$0")
STEPS="verify report rejudge reading derive commit scope merge2 postmerge d3 d45 gif freeze"
PASS_ONLY="merge2 postmerge d3 d45 gif freeze"
TEST=${POST_PR3_TEST:-0}
if [ "$TEST" = 1 ]; then
  REPO=${PP_REPO:?PP_REPO is required in test mode}
  case "${REPO%/}" in "$REAL_REPO") echo "REFUSED: test mode on the real repository" >&2; exit 2;; esac
  [ "$(readlink -f "$REPO")" = "$(readlink -f "$REAL_REPO" 2> /dev/null || echo none)" ] \
    && { echo "REFUSED: test mode on the real repository" >&2; exit 2; }
  P=${PP_P:?PP_P is required in test mode}
  PSCMD=${PP_PS:-ps -eo pid,ppid,args}
  PROCDIR=${PP_PROC:?PP_PROC (a fabricated /proc folder) is required in test mode}
else
  REPO=$REAL_REPO
  P=/home/fwdev/.venvs/rubiknetic/bin/python
  PSCMD="ps -eo pid,ppid,args"
  PROCDIR=/proc
fi
export OMP_NUM_THREADS=1
G="git --no-optional-locks"
PILOT=experiments/E9_scored_g4/pilot_r3
LABEL=PR3
RESULTS=$PILOT/run/results
LOGS=$PILOT/logs
TRIALS=$PILOT/trials.json
D36=experiments/D36_pilot_report
PR2_REPORT=$D36/results/pr2_pilot_final.json            # P-207 (peak RSS 727 MB), for the max(PR2, PR3) memory rule
ENDED_FILE=$D36/results/pr3_run_ended.json            # review finding 8: the declaration of an end without PILOT_DONE
FROM=verify; OUTCOME=; NAME=pr3_pilot_final; LIST=0; ABANDON_ROW=; RUN_ENDED=0; DECLARE_ROW=
usage() { echo "usage: $0 [--from STEP] [--outcome PASS|FAIL|INCOMPLETE|UNDECIDABLE] [--name REPORT_NAME] [--abandon-row P-<n>] [--run-ended] [--declare-ended P-<n>] [--list]" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --from) [ $# -ge 2 ] || usage; FROM=$2; shift 2;;
    --outcome) [ $# -ge 2 ] || usage; OUTCOME=$2; shift 2;;
    --name) [ $# -ge 2 ] || usage; NAME=$2; shift 2;;
    --abandon-row) [ $# -ge 2 ] || usage; ABANDON_ROW=$2; shift 2;;
    --run-ended) RUN_ENDED=1; shift;;
    --declare-ended) [ $# -ge 2 ] || usage; DECLARE_ROW=$2; shift 2;;
    --list) LIST=1; shift;;
    -h|--help) sed -n '2,69p' "$0"; exit 0;;
    *) usage;;
  esac
done
if [ "$LIST" = 1 ]; then echo "$STEPS" | tr ' ' '\n'; exit 0; fi

die() { echo "REFUSED: $*" >&2; exit 2; }
fail() { echo "FAILED: $*" >&2; exit 1; }
idx() { local i=0 s; for s in $STEPS; do [ "$s" = "$1" ] && { echo $i; return 0; }; i=$((i + 1)); done; return 1; }
FROM_I=$(idx "$FROM") || die "unknown step '$FROM' (steps: $STEPS)"
case "$OUTCOME" in ""|PASS|FAIL|INCOMPLETE|UNDECIDABLE) ;; *) die "--outcome must be PASS, FAIL, INCOMPLETE or UNDECIDABLE";; esac
case "$NAME" in *[!A-Za-z0-9_.-]*|"") die "--name may contain only letters, digits, '_', '.', '-'";; esac
for r in "$ABANDON_ROW" "$DECLARE_ROW"; do
  [ -z "$r" ] || [[ "$r" =~ ^P-[0-9]{3,}$ ]] || die "a decision-log row looks like P-219, got '$r'"
done
pass_only() { case " $PASS_ONLY " in *" $1 "*) return 0;; esac; return 1; }
path_of() {  # the steps of the walk for an outcome (review finding 8: commit for every outcome)
  case "$1" in
    PASS) echo "verify report rejudge reading derive commit merge2 postmerge d3 d45 gif freeze";;
    FAIL|INCOMPLETE) echo "verify report rejudge reading derive commit scope";;
    UNDECIDABLE) echo "verify report rejudge reading commit";;
    *) echo "verify report rejudge reading";;
  esac
}
in_path() { case " $(path_of "$OUTCOME") " in *" $1 "*) return 0;; esac; return 1; }
next_of() {  # the next step of the walk for this outcome
  local s found=0
  for s in $(path_of "$OUTCOME"); do
    [ $found = 1 ] && { echo "$s"; return 0; }
    [ "$s" = "$1" ] && found=1
  done
}
cont() {
  local nx; nx=$(next_of "$1")
  [ -n "$nx" ] || { echo "(end of the walk: no further step)"; return 0; }
  printf 'bash %s --from %s --name %s' "$SELF_CMD" "$nx" "$NAME"
  [ -n "$OUTCOME" ] && printf ' --outcome %s' "$OUTCOME"
  [ "$RUN_ENDED" = 1 ] && printf ' --run-ended'
  [ "$OUTCOME" = INCOMPLETE ] && [ "$nx" = scope ] && printf ' --abandon-row P-<row recording the abandonment>'
  printf '\n'
  [ "$OUTCOME" = INCOMPLETE ] && [ "$nx" = commit ] \
    && echo "  (commit only after the user chose abandonment; after a manual resume do not commit: start again with a new --name)"
  return 0
}
stop() {  # stop STEP TITLE [end] (body on stdin)
  echo; echo "======== STOP [$1]: $2 (user decision required) ========"
  cat
  [ -n "${V8_NOTE:-}" ] && { echo; echo "$V8_NOTE"; }
  echo
  if [ "${3:-}" = end ]; then echo "Nothing below this point has run. The walk ends here (no continue command)."
  else echo "Nothing below this point has run. After the user's decision (and any merge/commit it implies), continue:"
       echo "  $(cont "$1")"
  fi
  exit 10
}

LIBPY=$(dirname "$SELF")/post_pr3_lib.py                # review finding 2: this script's own library, not the tree's
[ -f "$LIBPY" ] || die "$LIBPY is absent"
# ruling V8: the cause file of this script's own tree (committed on g4-post-pr3-plan before start 3 ends; V8 review M4);
# its commit time is read from the main repository's ref of that branch (v8.py git_commit_utc)
if [ "$TEST" = 1 ]; then V8_CAUSE=${PP_V8_CAUSE:?PP_V8_CAUSE is required in test mode}
else V8_CAUSE=$(cd "$(dirname "$LIBPY")/.." && pwd)/experiments/D58_pr3_rca/PR3_V8_CAUSE.json; fi
cd "$REPO" || die "cannot cd to $REPO"
if [ "$SELF" = "$(readlink -f tools/post_pr3.sh 2> /dev/null)" ]; then SELF_CMD=tools/post_pr3.sh; else SELF_CMD=$SELF; fi
LIB="$P -B $LIBPY"
# ---- refusals at every invocation ----------------------------------------------------------------------------------
PSOUT=$($PSCMD) && [ -n "$PSOUT" ] || die "the process list could not be read ($PSCMD): nothing is assumed (second review, finding 8)"
RUNNING=$(printf '%s\n' "$PSOUT" | PP_RE='(^|[ /])run\.py( |$)|seq_tour|run_pilot\.sh' awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["PP_RE"]')
[ -z "$RUNNING" ] || die "a run.py / seq_tour / run_pilot.sh process is running (PR3 or another MuJoCo job):
$RUNNING"
if [ -n "$ABANDON_ROW" ]; then                           # second review, finding 2: the row must exist in the log
  $LIB row-exists "$ABANDON_ROW" "$LOGS" || die "--abandon-row $ABANDON_ROW: no such row in docs/DECISION_LOG.md (the user records the abandonment first)"
fi
if [ -n "$DECLARE_ROW" ]; then                           # review finding 8 (and V8 review H2: a dead start): then exit
  $LIB declare-ended "$LOGS" "$DECLARE_ROW" "$ENDED_FILE" "$PROCDIR" || die "the declaration was refused (see above)"
  echo "PR3 declared ended under $DECLARE_ROW (without PILOT_DONE, or a start that died without its exit line). Next: bash $SELF_CMD --run-ended"
  [ -e "$LOGS/PILOT_DONE" ] && echo "A dead start: V8 does not cover this (a second event); never PASS; the records are still reported; back to the user."
  echo "V2: after an unplanned interruption PR3 cannot PASS (the kill-and-resume check fails, P-212 (2))."
  echo "V5: a declared run never reads PASS (UNDECIDABLE instead). The declaration lapses if the run moves (a resume)."
  exit 0
fi
ENDED_BY="$LOGS/PILOT_DONE"
if [ "$RUN_ENDED" = 1 ]; then          # a declaration: no PILOT_DONE, or a dead start (run_ended.check decides which)
  ENDED_MSG=$($LIB check-ended "$ENDED_FILE" "$LOGS") || die "--run-ended: $ENDED_FILE is not a valid declaration for this run (see above)"
  ENDED_BY="$ENDED_FILE ($ENDED_MSG)"
elif [ ! -e "$LOGS/PILOT_DONE" ]; then
  die "$LOGS/PILOT_DONE does not exist: PR3 has not ended (run_pilot.sh writes it last). If the run was
interrupted or abandoned, the user records that in a decision-log row; then: bash $SELF_CMD --declare-ended P-<row>, and
add --run-ended to every later call. Never write PILOT_DONE by hand."
else       # ruling V8: run_pilot.sh writes PILOT_DONE after every start, so after a manual resume it is no proof
  ENDED_MSG=$($LIB pilot-ended "$LOGS" "$PROCDIR") || die "PILOT_DONE exists but PR3 has not ended (see above). PILOT_DONE stays
from start 2 while the manual resume runs. A start still running: wait for its 'start<k> exit N' line. A start that
died without that line (terminal killed, reboot, WSL shutdown) with no runner alive: runbook list F step 1b (the user
records it in a decision-log row; bash $SELF_CMD --declare-ended P-<row>; then --run-ended on every call; V8 does not
cover it, never PASS, the records are still reported). Never write an exit line or PILOT_DONE by hand."
  ENDED_BY="$LOGS/PILOT_DONE ($ENDED_MSG)"
fi
[ -f "$TRIALS" ] || die "$TRIALS is missing"
LAUNCH_COMMIT=$($LIB launch-commit "$LOGS") || die "cannot read the PR3 launch commit from $LOGS/HEAD_at_launch.txt"
KILL_RESUME=$(awk '$1 == "kill_resume" {v = $2} END {print v}' "$LOGS/HEAD_at_launch.txt")
REPORT=$D36/results/$NAME.json
CHECK=$D36/results/${NAME}_pr3_check.json
MEMOUT=$D36/results/${NAME}_mem_threshold.json
FILLED=experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_${NAME}_filled
REJ_DUMP=$D36/results/${NAME}_criteria_dump.json
REJ_TXT=$D36/results/${NAME}_rejudge.txt
REJ_JSON=$D36/results/${NAME}_rejudge.json
VERDICT_RUNS=$PILOT/run/verdict_runs
KR_ARG=; [ "$KILL_RESUME" = 1 ] || KR_ARG=--no-kill-resume       # second review, finding 9: UNDECIDABLE
ENDED_ARG=; [ "$RUN_ENDED" = 1 ] && ENDED_ARG="--run-ended $ENDED_FILE"   # ruling V5
READ_OPTS="$KR_ARG $ENDED_ARG --v8-cause $V8_CAUSE --logs $LOGS --git-repo $REPO"   # ruling V8 (paths without spaces)
recheck() {  # V8 review H1: a kept check file is used only while it equals what its inputs give now
  $LIB recheck "$REPORT" "$TRIALS" "$REJ_JSON" "$CHECK" --launch-commit "$LAUNCH_COMMIT" $READ_OPTS \
    || die "the kept $CHECK no longer matches its inputs (see above): the walk stops here; tell the user"
}
v8_note() {  # every later STOP carries the V8 exception when the reading rests on it (V8 item 8; review M6)
  V8_NOTE=$($P -B -c "import json, sys; d = json.load(open(sys.argv[1], encoding='utf-8')); v = d.get('v8') or {}
if v.get('decision') == 'WAIVED':
    print('RULING V8: this PASS rests on an exception decided after launch: the D36 report kill-and-resume check reads FAIL '
          '(unchanged); exactly two items are waived after the unplanned stop of start 2 (2026-12-23T00:57:19Z), with the '
          'cause confirmed external from the kernel log. Every statement of the PASS (rows, README, report, paper) says so; '
          'the brief carries the full disclosure (PR3_CRASH_EXCEPTION_BEFORE_READING.md).')
elif v:
    print('RULING V8: decision ' + str(v.get('decision')) + '; the D36 report kill-and-resume check reads FAIL (unchanged).')" "$CHECK") \
    || die "cannot read the V8 decision from $CHECK"
}
if [ "$FROM_I" -gt "$(idx reading)" ]; then
  [ -n "$OUTCOME" ] || die "step '$FROM' comes after the PR3 verdict: give --outcome PASS|FAIL|INCOMPLETE|UNDECIDABLE (the user's reading)"
  [ -f "$CHECK" ] || die "$CHECK is missing: run the reading step first"
  recheck
  v8_note
  MECH=$($P -B -c "import json, sys; print(json.load(open(sys.argv[1], encoding='utf-8'))['mechanical_outcome'])" "$CHECK") \
    || die "cannot read mechanical_outcome from $CHECK"
  [ "$MECH" = "$OUTCOME" ] || die "--outcome $OUTCOME disagrees with the mechanical PR3 reading $MECH in $CHECK"
  if ! in_path "$FROM"; then
    case "$OUTCOME" in
      FAIL) die "step '$FROM' follows a PR3 PASS only; outcome FAIL ends at the scope STOP";;
      PASS) die "step '$FROM' follows a PR3 FAIL only (or an abandoned INCOMPLETE)";;
      INCOMPLETE) die "outcome INCOMPLETE: step '$FROM' follows a PR3 PASS only (resume or abandonment, P-210 (2))";;
      UNDECIDABLE) die "the PR3 reading in $CHECK is UNDECIDABLE: the only step this script continues with is commit (P-193 (e)); the user decides the rest outside this script";;
    esac
  fi
  [ "$OUTCOME" = INCOMPLETE ] && [ "$FROM" = scope ] && [ -z "$ABANDON_ROW" ] \
    && die "outcome INCOMPLETE: the scope step needs --abandon-row P-<row> (the decision-log row recording the abandonment, P-210 (2))"
fi
echo "post_pr3: repo $REPO, label $LABEL, launch commit $LAUNCH_COMMIT, report name $NAME, from step $FROM${OUTCOME:+, outcome $OUTCOME}, test_mode $TEST"
echo "post_pr3: run ended by $ENDED_BY; library $LIBPY"
run_from() {  # run the step if the walk has reached it and it belongs to this outcome's path
  [ "$FROM_I" -le "$(idx "$1")" ] || return 1
  in_path "$1" || return 1
  return 0
}

# ---- verify (read-only) --------------------------------------------------------------------------------------------
if run_from verify; then
  echo "== [verify] PR3 has ended (read-only)"
  echo "processes matching run.py / seq_tour / run_pilot.sh: none"
  LEFT=$($PSCMD | PP_RE='multiprocessing[.]spawn|resource_tracker' awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["PP_RE"]')
  if [ -n "$LEFT" ]; then
    echo "WARNING: spawn worker / resource_tracker processes are running; if they belong to the ended PR3 run, note"
    echo "them and stop them (kill <pid>) before the report; if they belong to another job, wait for it:"
    echo "$LEFT"
  else
    echo "spawn worker / resource_tracker processes: none"
  fi
  echo "-- $LOGS:"; ls "$LOGS"
  for f in "$LOGS"/start*.log; do [ -f "$f" ] && { echo "-- tail $f"; tail -n 3 "$f"; }; done
  for f in STARTS.txt LEDGER.txt; do
    [ -f "$RESULTS/$f" ] && echo "$f lines: $(grep -c . "$RESULTS/$f")" || echo "$f: absent"
  done
  NT=$($P -B -c "import json, sys; print(len(json.load(open(sys.argv[1], encoding='utf-8'))['trials']))" "$TRIALS")
  if [ "$KILL_RESUME" = 1 ] && [ -f "$LOGS/start3.log" ]; then
    echo "expected after the 2026-12-23 stop of start 2 (ruling V8, list F): start1 exit 3, start2 exit 3 (one"
    echo "BrokenProcessPool line), start3 exit 0, STARTS 3 lines, LEDGER $NT lines; anything else: V8 does not apply"
  elif [ "$KILL_RESUME" = 1 ]; then echo "expected: start1 exit 3, start2 exit 0, STARTS 2 lines, LEDGER $NT lines"
  else echo "expected: start1 exit 0, STARTS 1 line, LEDGER $NT lines (kill_resume $KILL_RESUME)"; fi
  echo "launch commit (zero-diff base): $LAUNCH_COMMIT; HEAD now: $($G rev-parse HEAD)"
  echo "-- git status, tracked files only (must be none; pilot_r3 run/ and logs/ are untracked):"
  TRACKED=$($G status --short --untracked-files=no); RC=$?
  if [ -n "$TRACKED" ]; then echo "WARNING: tracked changes in the main tree (tell the user):"; echo "$TRACKED"
  elif [ "$RC" = 0 ]; then echo "tracked changes: none"; fi
fi

# ---- report --------------------------------------------------------------------------------------------------------
if run_from report; then
  echo "== [report] D36 report $NAME"
  [ -f tools/run_logged.sh ] || die "tools/run_logged.sh absent: g4-launcher-fix is not merged (before-launch merges)"
  [ -f $D36/round2.py ] || die "$D36/round2.py absent: g4-pr2-report is not merged (before-launch merges)"
  if [ -f "$REPORT" ]; then
    echo "$REPORT exists: reused, not regenerated (reports are never overwritten; use --name for a new one)"
  else
    $P -B $D36/report.py $RESULTS --logs $LOGS --trials $TRIALS --name "$NAME" || fail "report.py exit $?"
    [ -f "$REPORT" ] || fail "report.py did not write $REPORT"
  fi
  $P -B tools/post_pilot_check.py $PILOT --report "$REPORT"; echo "post_pilot_check exit $? (0 ready, 1 waiting, 2 look)"
fi

# ---- rejudge -------------------------------------------------------------------------------------------------------
if run_from rejudge; then
  echo "== [rejudge] independent re-judge of the PR3 records (tools/verify_g4.py) against criteria.py"
  [ -f "$REPORT" ] || die "$REPORT is missing (report step)"
  for t in tools/verify_g4.py tools/g4_criteria_dump.py tools/verify_g1.py; do
    [ -f "$t" ] || die "$t absent: g7-repro-guide / g7-verify-fixes are not merged (before-launch merges)"
  done
  if [ -f "$REJ_JSON" ]; then
    echo "$REJ_JSON exists: kept (never overwritten; a new re-judge needs a new --name)"
  else
    for f in "$REJ_DUMP" "$REJ_TXT"; do
      [ -e "$f" ] && die "$f exists without $REJ_JSON (partial output of an interrupted rejudge): not overwritten; tell the user"
    done
    TMPD=$(mktemp -d) || fail "mktemp -d"
    $P -B tools/g4_criteria_dump.py --results "$RESULTS" > "$TMPD/dump.json" 2> "$TMPD/dump.err"; RC_D=$?
    echo "g4_criteria_dump.py exit $RC_D (criteria.py per tour, its own process)"
    if [ "$RC_D" = 0 ]; then
      $P -B tools/verify_g4.py --results "$RESULTS" --trials "$TRIALS" --compare "$TMPD/dump.json" \
        --skip-git-check --full > "$TMPD/verify.txt" 2>&1; RC_V=$?
      echo "verify_g4.py exit $RC_V (0 agrees, run level OK; 1 an INVALID cause or a disagreement; 2 an input missing)"
    else
      RC_V=-1
      { echo "verify_g4.py not run: g4_criteria_dump.py exit $RC_D"; cat "$TMPD/dump.err"; } > "$TMPD/verify.txt"
    fi
    $LIB rejudge-compare "$TMPD/verify.txt" "$RC_V" "$TMPD/dump.json" "$RC_D" "$REPORT" "$TMPD/rejudge.json" \
      || fail "rejudge comparison failed"
    for f in "$REJ_DUMP:dump.json" "$REJ_TXT:verify.txt" "$REJ_JSON:rejudge.json"; do
      cp "$TMPD/${f##*:}" "${f%%:*}" || fail "cannot write ${f%%:*}"
    done
    rm -rf "$TMPD"
  fi
  REJ_STATUS=$($P -B -c "import json, sys; d = json.load(open(sys.argv[1], encoding='utf-8'))
print('comparison:', d.get('comparison_line'), file=sys.stderr); print('verify_g4.py:', d.get('final_line'), file=sys.stderr)
print(d['status'])" "$REJ_JSON") || fail "cannot read $REJ_JSON"
  echo "independent re-judge: $REJ_STATUS"
  if [ "$REJ_STATUS" != AGREE ]; then
    WHY=$($P -B -c "import json, sys; [print('  -', w) for w in json.load(open(sys.argv[1], encoding='utf-8'))['why']]" "$REJ_JSON")
    stop rejudge "independent re-judge does not confirm criteria.py's result ($REJ_STATUS)" <<EOF
tools/verify_g4.py and criteria.py (tools/g4_criteria_dump.py; the D36 report's per-trial pass_) disagree on the PR3
records, or could not be compared:
$WHY
Files: $REJ_TXT, $REJ_DUMP, $REJ_JSON. This script never resolves a disagreement and does not adjust the reading.
The user decides (a tool fix and a re-report under a new --name, or going on with the disagreement stated in the
PR3 DECISION_LOG row). Ruling V1: with any status other than AGREE the reading is UNDECIDABLE, so the walk then
continues only to the commit step (--outcome UNDECIDABLE).
EOF
  fi
  echo "independent re-judge agrees with criteria.py and the D36 report on every tour; run-level checks OK"
fi

# ---- reading then STOP ---------------------------------------------------------------------------------------------
if run_from reading; then
  echo "== [reading] the PR3 reading of $REPORT"
  [ -f "$REPORT" ] || die "$REPORT is missing (report step)"
  if [ -f "$CHECK" ]; then
    echo "$CHECK exists: kept (never overwritten); checked against its inputs now"
    recheck
  else
    $LIB reading "$REPORT" "$TRIALS" "$REJ_JSON" "$CHECK" --launch-commit "$LAUNCH_COMMIT" $READ_OPTS \
      || fail "the PR3 reading failed"
  fi
  v8_note
  $P -B -c "import json, sys; d = json.load(open(sys.argv[1], encoding='utf-8'))
for k, v in d['fields'].items(): print(f'  {k:24s} {v}')
print('mechanical PR3 reading:', d['mechanical_outcome'], d['undecidable_why'] or '')
print('failing trials:', d['failing_trials'] or 'none')
print('registered trials without a record:', d.get('missing_trials') or 'none')
print('independent re-judge:', d.get('independent_rejudge'))
print('kill-and-resume checks not decided (V6/V7):', d.get('kill_resume_pending') or 'none')
print('notes:', d.get('reading_notes') or 'none')
print('tours failing under both scorers:', d.get('failing_under_both_scorers') or 'none')
print('run ended by:', d['fields'].get('15_run_ended_by'))
v8 = d.get('v8')
if v8:
    print('D36 kill-and-resume check:', v8.get('d36_kill_resume_overall'), '(the D36 report, unchanged)')
    print('V8 decision:', v8.get('decision'), '-', v8.get('text'))" "$CHECK" || fail "cannot print $CHECK"
  MECH=$($P -B -c "import json, sys; print(json.load(open(sys.argv[1], encoding='utf-8'))['mechanical_outcome'])" "$CHECK")
  UNKNOWN=$($P -B -c "import json, sys; print(' '.join(json.load(open(sys.argv[1], encoding='utf-8')).get('findings_unknown', [])))" "$CHECK")
  UNKNOWN_TEXT=
  case " $UNKNOWN " in *" 7_n_rca_required "*)
    UNKNOWN_TEXT="FINDING UNKNOWN: row 7 (carry RCA trigger, e_carry_slip) is UNREADABLE (e.g. the git-ignored robot MJCF is
absent). The reading does not depend on it, but the finding must be seen: re-report under a new --name first.";;
  esac
  [ -z "$OUTCOME" ] && OUTCOME=$MECH
  stop reading "PR3 verdict (P-208 (2): 10 of 10, as P-200 (1))" <<EOF
Mechanical reading: $MECH (file $CHECK). The user confirms it.
  PASS        every registered PR3 tour passes, COMPLETE, kill-and-resume PASS (or, ruling V8 only: the D36 check
              FAIL with exactly its two named items waived, shown above), D8 PASS -> --outcome PASS
              (merges and freeze in the P-201 (3) order with PR2 read as PR3; G4's claim is "for c1 receives")
  FAIL        COMPLETE and a rule row fails -> --outcome FAIL (RCA; no fourth round, P-209 and P-210 (2); the
              scope decision returns to the user)
  INCOMPLETE  run state not COMPLETE -> --outcome INCOMPLETE (resume or abandonment, P-188 O-2, P-210 (2)).
              V2: after an unplanned interruption a manual resume cannot give PASS (the kill-and-resume check
              fails, and that fails PR3, P-212 (2)); the user is told this before choosing. The one exception is
              ruling V8, for the 2026-12-23 stop of start 2 only (runbook list F); it covers no other event
  UNDECIDABLE outside the rule, or rulings V1 (re-judge not AGREE), V3 (not exactly s28163-s28172, c1, once each),
              V4 (manifest commit is not exactly <launch commit>+smoke), V5 (a run declared ended without
              PILOT_DONE would read PASS), V6 (a kill-and-resume check PENDING, e.g. a start log without its
              'start<k> exit N' line: the missing lines are named above; a check that reads FAIL still fails
              PR3; V7: with a failing tour a PENDING check reads FAIL), or kill_resume 0 at launch: the user decides; this script continues only with the commit
              step (--outcome UNDECIDABLE; every pilot is reported, P-193 (e))
Every PR3 report states: the c1 restriction was chosen after all 10 PR2 records and the D51 RCA were read, and after
the interim view at 6 of 10 (P-203); PR2's c1 tours are not pooled with PR3.
$UNKNOWN_TEXT
EOF
fi

# ---- derive --------------------------------------------------------------------------------------------------------
if run_from derive; then
  echo "== [derive] outcome $OUTCOME"
  if [ "$OUTCOME" = INCOMPLETE ]; then
    stop derive "resume or abandonment (P-188 O-2; P-210 (2))" <<EOF
PR3 is neither passed nor failed. The user chooses:
  * manual resume: the run.py smoke command of pilot_r3/run_pilot.sh, by hand, foreground, through run_logged, only
    while no frozen path differs from $LAUNCH_COMMIT, in U's own WSL terminal, K = the next unused start number
    (one more than the highest start<k>.log in $LOGS; review 2, finding 11):
      cd $REPO && export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 && . tools/run_logged.sh && K=<k> \\
        && RC=0 && { run_logged $LOGS/start\$K.log $P -u experiments/E9_scored_g4/run.py smoke --trials $TRIALS \\
        --smoke-dir $PILOT/run || RC=\$?; }; echo "start\$K exit \$RC" | tee -a $LOGS/start\$K.log
    It writes no PILOT_DONE. Afterwards start again with a NEW report name (and do not commit this walk's outputs):
      bash $SELF_CMD --name ${NAME}_2$( [ "$RUN_ENDED" = 1 ] && echo " --run-ended" )
    (with --run-ended: the old declaration has lapsed with the new start; the user records a new row and runs
    bash $SELF_CMD --declare-ended P-<new row> first; ruling V5: a declared run never reads PASS)
    V2 (PR3_RULINGS_BEFORE_READING.md): PR3 CANNOT PASS after an unplanned interruption and a manual resume. The
    kill-and-resume check fails (a start k >= 3, or start 2 not exiting 0), and that fails PR3 (P-212 (2)); it is
    not loosened. A resume can only complete the records for the report and the RCA.
  * abandonment: it takes the FAIL path (P-210 (2): "if PR3 fails or ends INCOMPLETE ... no fourth round follows, a
    root-cause analysis is done and the next step returns to the user"). The user records it in a decision-log row;
    then commit and scope (scope needs --abandon-row P-<row>).
EOF
  fi
  echo "-- memory threshold (P-186 (2) on max(PR2, PR3) peak RSS; P-212 (5))"
  if [ -f "$MEMOUT" ]; then echo "$MEMOUT exists: kept"
  elif [ ! -f "$PR2_REPORT" ]; then echo "$PR2_REPORT absent: memory threshold not derived (report it, do not guess)"
  else $LIB mem-threshold "$REPORT" "$PR2_REPORT" "$MEMOUT" || echo "mem-threshold refused: report it, do not guess a value"
  fi
  [ -f "$MEMOUT" ] && $P -B -c "import json, sys; m = json.load(open(sys.argv[1], encoding='utf-8'))
print('peak RSS MB', m['peak_rss_mb'], '-> min_free_mem_gb', m['min_free_mem_gb'],
      '| scored_list SKELETON_CONFIG change needed:', 'yes (scoring config change + DECISION_LOG row)' if m['change_from_2_0'] else 'no (2.0 stands)')" "$MEMOUT"
  echo "-- selfcheck key (P-200 (3) rule on the PR3 ledger; P-212 (5))"
  $LIB selfcheck-key "$RESULTS/LEDGER.txt" || echo "cannot read $RESULTS/LEDGER.txt"
  echo "-- fill the rev-3 candidate (new files only)"
  if [ -f "$FILLED.md" ]; then echo "$FILLED.md exists: kept"
  elif [ -f experiments/E9_scored_g4/fill_rev3_pilot.py ]; then
    $P -B experiments/E9_scored_g4/fill_rev3_pilot.py "$REPORT" --out "$FILLED.md" --list-json "$FILLED.json"
    echo "fill_rev3_pilot.py exit $? (it refuses unless COMPLETE; written for PR2: read its PILOT values as PR3's by hand)"
  else echo "fill_rev3_pilot.py absent: skipped"
  fi
fi

# ---- commit (STOP) -------------------------------------------------------------------------------------------------
if run_from commit; then
  case "$OUTCOME" in
    INCOMPLETE) COMMIT_NOTE="Outcome INCOMPLETE: commit only after the user chose abandonment (recorded in the row). After a
manual resume do not commit these outputs: start the walk again under a new --name.";;
    UNDECIDABLE) COMMIT_NOTE="Outcome UNDECIDABLE: the records and this walk's outputs are committed as they are (P-193 (e)); the
row states the undecidable_why of $CHECK and the user's decision. The walk ends after this STOP.";;
    *) COMMIT_NOTE=;;
  esac
  [ "$RUN_ENDED" = 1 ] && COMMIT_NOTE="$COMMIT_NOTE
The run ended without PILOT_DONE: also commit $ENDED_FILE and cite its row."
  [ -n "${V8_NOTE:-}" ] && COMMIT_NOTE="$COMMIT_NOTE
Ruling V8: the cause file is already committed on g4-post-pr3-plan ($V8_CAUSE); cite its commit. Put the V8 row
(docs/ROWS_AFTER_PR3_DRAFT.md section 2) into docs/DECISION_LOG.md after the rulings row and before the PR3 result row,
with the V8 disclosure row (section 6)."
  stop commit "commit the PR3 records/logs/report and approve the PR3 DECISION_LOG row" <<EOF
One commit, explicit git add list, logs force-added, "UNSCORED smoke", counts from the reading: $RESULTS, $LOGS
(force-add), $D36/results/$NAME.{json,md}, and this walk's outputs:
  $REJ_DUMP
  $REJ_TXT
  $REJ_JSON
  $CHECK
  $MEMOUT
The filled candidate ($FILLED.md / .json) goes in a separate commit. The PR3 DECISION_LOG row (every pilot is
reported, P-193 (e)) is worded by A and approved by U: outcome $OUTCOME, the failing tours with causes if any, the MEM
value, the selfcheck key, the post hoc choice of c1 and P-203, and the rulings V1-V7, R1-R7 and A1-A5 (made after launch,
before any record was read). This script does not commit and never edits docs/DECISION_LOG.md.
$COMMIT_NOTE
EOF
fi

# ---- scope (FAIL only, STOP end) -----------------------------------------------------------------------------------
run_from scope && stop scope "PR3 ${OUTCOME/INCOMPLETE/ABANDONED (INCOMPLETE, $ABANDON_ROW)}: RCA, then the user's scope decision (no fourth round)" end <<EOF
Round 3 was the last pre-freeze round (P-209; P-210 (2), which covers a failed or INCOMPLETE PR3): no fourth round follows.
PR3 stays a recorded negative result with PR2 and D10. Next, for the user: approve an RCA scope (records only, no
re-judging to a different outcome, no subset re-reading by hold, edge or turn type: round-3 pre-registration text),
then choose among stopping G4 with a negative result, option C (a statistical scored bar) or another re-scope. D-3,
D45 stage 0, merge 2 and the freeze do not follow from a failed PR3.
EOF

# ---- merge2 (PASS, STOP) -------------------------------------------------------------------------------------------
run_from merge2 && stop merge2 "merge approval 2 (POST_PR2_MERGE_PLAN.md section 9.6 steps 3-7, PR2 read as PR3)" <<EOF
Approve (U) and run in the main tree, one at a time (order: experiments/E9_scored_g4/patches/APPLY_ORDER_VARIANT_B.md
rows M2, T1-T3, SC1a, E; text edits: experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md section 4 (R4, with T3)
and section 3 (E1-E3, with E4A/E7A); gap G-2 of docs/G4_AFTER_PR3_RUNBOOK.md). After each merge, run the pure tests of
POST_PR2_MERGE_PLAN.md section 9.6 that exist at that point (the plan and some of its tests arrive only with later
merges); read its zero-diff base 2276c24 as the PR3 launch commit $LAUNCH_COMMIT (P-212 (5)):
  git -C /c/dev/Rubiknetic merge --no-ff g4-post-pr3-plan    (FIRST: this walk, run_smoke.sh --pilot-of-record, D58; finding 2)
  git -C /c/dev/Rubiknetic merge --no-ff g4-freeze-prep
  git -C /c/dev/Rubiknetic merge --no-ff g4-d45-inject
  git -C /c/dev/Rubiknetic merge --no-ff g4-tour-gif
  git -C /c/dev/Rubiknetic merge --no-ff g4-postpilot-prep
  git -C /c/dev/Rubiknetic merge --no-ff g4-freeze-r3        (M2: the variant-B patch files 01R, R3B, P206, E4A, E7A)
Then, in this order, each with git apply --check, then git apply --index, in its own reviewed commit:
  T1 experiments/E9_scored_g4/patches/R3_apply_freeze_patches.patch        (round-3 key, 03R; APPLY_ORDER_R3.md)
  T2 experiments/E9_scored_g4/patches/R3B_apply_freeze_patches_01R.patch   (SERIES_REAL 01 -> 01R)
  T3 experiments/E9_scored_g4/patches/P206_release_09_from_awaiting_review.patch   (releases 09, P-206)
Without T2, SERIES_REAL still names 01, not 01R. Then SC1a, its own commit (moved from the freeze commit so the fill
tool's tests are green for these tests and for the scored list; amends P-217's wording, row drafted in
docs/ROWS_AFTER_PR3_DRAFT.md; series S does not touch its two files):
  experiments/E9_scored_g4/patches/scored_c1/SC1_01_fill_scored_trials_c1.patch
Then E4A and E7A (docs/G4_POST_PILOT_RUNBOOK.md only) as one commit, with edits E1-E3 (E2: the memory JSON path):
  experiments/E9_scored_g4/patches/E4A_allowed_tag_sg10_runbook_launcherfix.patch, then
  experiments/E9_scored_g4/patches/E7A_runbook_step14_launcher_launcherfix.patch   (before the scored compile; P-212 (6))
Last, docs only, and only once its PR3 placeholders are filled on its own branch:
  git -C /c/dev/Rubiknetic merge --no-ff g7-techreport-update
Check each file's SHA-256 against APPLY_ORDER_VARIANT_B.md first. Not now: g6-offline-tools and g5-perception-kickoff
(after the G4 freeze, P-201 (3)).
EOF

# ---- postmerge (PASS, read-only) -----------------------------------------------------------------------------------
if run_from postmerge; then
  echo "== [postmerge] read-only checks after merge2"
  grep -q -- "--run-stopped" experiments/E9_scored_g4/verdict.py || die "verdict.py has no --run-stopped: g4-freeze-prep is not merged (merge2)"
  TMPF=$(mktemp)
  $P -B tools/freeze_groups.py list > "$TMPF"; RC=$?
  echo "freeze_groups.py list exit $RC (0 expected)"
  rm -f "$TMPF"
  [ "$RC" = 0 ] || fail "tools/freeze_groups.py list exit $RC: the freeze-test groups cannot be listed after merge2; stop and tell the user"
  CP=$($P -B -c "import ast, sys
for n in ast.parse(open('tools/post_pilot_check.py', encoding='utf-8').read()).body:
    if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'CONTROLLER_PATHS' for t in n.targets):
        print(' '.join(ast.literal_eval(n.value))); break
else:
    sys.exit(1)") || die "cannot read CONTROLLER_PATHS from tools/post_pilot_check.py"
  DIRTY=$($G status --porcelain -- $CP) || fail "git status over the controller paths failed"
  [ -z "$DIRTY" ] || die "uncommitted changes under the controller paths (review finding 7; a controller change voids PR3,
P-210 (2)); stop and tell the user:
$DIRTY"
  echo "uncommitted changes under the controller paths: none"
  ZD=$($G diff --name-only "$LAUNCH_COMMIT" HEAD -- $CP) || fail "git diff against $LAUNCH_COMMIT failed"
  B01=$($P -B -c "import ast
for n in ast.parse(open('experiments/E9_scored_g4/scored_list.py', encoding='utf-8').read()).body:
    if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'SCORED_HOLDS' for t in n.targets):
        print(ast.literal_eval(n.value) == ('c1',)); break
else:
    print(False)")
  [ "$B01" = True ] || { echo "scored_list.SCORED_HOLDS is not ('c1',): the variant-B scoring change is missing (stop; tell the user)"; exit 1; }
  echo "variant-B scoring (B01) in force: scored_list.SCORED_HOLDS == ('c1',)"
  if [ -z "$ZD" ]; then echo "controller-path zero-diff against the PR3 launch commit $LAUNCH_COMMIT: empty (P-199 (2) holds)"
  else echo "controller paths differ from $LAUNCH_COMMIT (P-199 (2): this voids PR3; stop and tell the user):"; echo "$ZD"; exit 1
  fi
fi

# ---- d3, d45, gif, freeze (PASS, STOP) -----------------------------------------------------------------------------
run_from d3 && stop d3 "D-3 fault smoke tours (P-199 (3) with round 3; option B, P-201 (1))" <<EOF
If the launcher-scope row is approved (docs/ROWS_AFTER_PR3_DRAFT.md section 4), apply LS1-LS3 first, after that row and
before D-3 starts (runbook P4b: tools/launcher_scope/SHA256SUMS, git apply --check, --index, test_run_scored.py, commit).
D-3 runs after PR3 on the code to be frozen, before D45 stage 0 (P-201 (3)); its tours are already c1. Its launcher
takes the pilot of record explicitly (gap G-1; pilot_r3/PRELAUNCH_CHANGES.md item C3; P-212 (6)):
  bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --pilot-of-record PR3
which reads pilot_r3/logs/PILOT_DONE and the PR3 launch commit ($LAUNCH_COMMIT) as the frozen-path base. D-3 (resumes
included) must end before series S: its frozen_check.py refuses after S. Its test (test_fault_smoke_d3.py line 298)
pins len(FROZEN_PATHS) == 82, true until S; edit P16 makes it 85 in the freeze commit (gap G-6). That test is in no
freeze-test group, so it does not block the freeze tests.
The user starts D-3; this script never starts it.
EOF
run_from d45 && stop d45 "D45 stage 0 (approved by P-201 (2); the user starts it)" <<EOF
experiments/D45_drop_injection/STAGE0_READINESS.md, then run_stage0.sh --approval P-201, in the user's own terminal,
one MuJoCo job at a time, before the freeze. This script never starts it.
EOF
run_from gif && stop gif "D50 tour GIF recording (optional UNSCORED media)" <<EOF
experiments/D50_tour_gif/README.md; user's go and machine time.
EOF
if run_from freeze; then
  [ -e "$VERDICT_RUNS" ] && die "$VERDICT_RUNS exists: a verdict.py re-judge already wrote into the PR3 pilot folder, so the
freeze tests would fail; the freeze tests run BEFORE the kept re-judge. Tell the user (do not delete records)."
  SKEY=$($LIB selfcheck-key "$RESULTS/LEDGER.txt" 2> /dev/null | sed -n 's/^selfcheck key: //p')
  case "$SKEY" in ""|NONE*) SKEY="<key: no ledger line in $RESULTS/LEDGER.txt; see derive>";; esac
  stop freeze "G4 freeze with PR3 as the pilot of record" <<EOF
Revision 3 with the c1 text (pilot_r3/PRELAUNCH_CHANGES.md B1-B8, P-211 (e)) is written and reviewed on a review
branch that already carries series S (experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md section 2.0: branch
g4-rev3-rewrite in its own worktree, made with Windows git in Git Bash by
  git -C /c/dev/Rubiknetic worktree add /c/dev/Rubiknetic_wt_rev3_rewrite -b g4-rev3-rewrite main
never by a branch switch in the main checkout, which stays on main from P5 to P13 because D-3 and D45 run from it;
base commit RB = series S + SC1_02 + FC1 + FC2 + FC3 on main's tree of that day, RB^), never on main before S: a
PREREG edit before S makes S refuse. Its last round copies the candidate over the frozen
experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md (section 2.8). Compute cap (row 4b, FREEZE_COMMIT_EDITS.md section
2.9), decided BEFORE the branch's first round: after PILOT_DONE, \$P -B tools/compute_cap_projection.py --pilot PR3;
U answers the cap rule ("report and continue", which changes P-187 #18 a even if 120 h stays) and F2 separately; if
approved, the branch's first round is RW4A (120 h) or RW4B (new value) and FC4A or FC4B goes into the freeze commit.
Then the P9, cap and freeze rows in docs/DECISION_LOG.md (U), committed, then, on main, in this order:
  0. in one shell, first the checks before S (section 2.0 step 3a; review closure check N3, N4):
       RB=<the review branch's base commit>
       CAND=experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md; DRAFT=experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md
       FREEZE_ADD="\$DRAFT experiments/E9_scored_g4/scored_trials.json experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py experiments/D28_g4_planner/results/compiled/scored_g4 experiments/D28_g4_planner/results/compile_scored_g4_k8x568sg10.json"
       RBP=\$(git diff --name-only "\$RB^" "\$RB") && [ -n "\$RBP" ] &&
       git diff --quiet && git diff --cached --quiet &&
       git diff --quiet "\$RB^" HEAD -- \$RBP \$DRAFT &&
       git diff --quiet "\$RB" g4-rev3-rewrite -- . ":(exclude)\$CAND" ":(exclude)\$DRAFT" &&
       echo "before S: OK"
     then patch 01 regenerated for variant B (independent review M4 (b)): done as 01R on g4-freeze-r3 and put in
     SERIES_REAL by T2 (merge2); check that SERIES_REAL names 01R and 03R, then the series (APPLY_ORDER_VARIANT_B.md
     series S; review REVIEW_01R_INDEPENDENT.md F1/F2/F3/F5 go into the freeze commit):
       bash tools/apply_freeze_patches.sh --check --selfcheck-key $SKEY && \\
       bash tools/apply_freeze_patches.sh --selfcheck-key $SKEY
     then, staged with it, SC1_02 (P-217 (2); SC1_01 was applied at merge2, row SC1a) and the three test fixes
     FC1, FC2, FC3 (rows SC1b and FC; not in SERIES_REAL; each SHA-256 first):
       git apply --check experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch && \\
       git apply --index experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch
       git apply --check experiments/E9_scored_g4/patches/freeze_commit/FC1_test_g4_verdict_frozen_flag.patch && \\
       git apply --index experiments/E9_scored_g4/patches/freeze_commit/FC1_test_g4_verdict_frozen_flag.patch
       git apply --check experiments/E9_scored_g4/patches/freeze_commit/FC2_test_post_pr2_frozen_count.patch && \\
       git apply --index experiments/E9_scored_g4/patches/freeze_commit/FC2_test_post_pr2_frozen_count.patch
       git apply --check experiments/E9_scored_g4/patches/freeze_commit/FC3_test_scored_g4_runner_frozen_paths.patch && \\
       git apply --index experiments/E9_scored_g4/patches/freeze_commit/FC3_test_scored_g4_runner_frozen_paths.patch
     then step 3b: nothing staged outside RB's paths and FREEZE_ADD, nothing unstaged, RB's paths staged exactly as in
     RB (main has moved since RB^, so the whole tree is not compared), and only then the reviewed text from the branch:
       EXTRA=\$(git diff --cached --name-only -- . \$(printf ' :(exclude)%s' \$RBP \$FREEZE_ADD)) && [ -z "\$EXTRA" ] &&
       git diff --quiet &&
       git diff --cached --quiet "\$RB" -- \$RBP &&
       git checkout g4-rev3-rewrite -- \$CAND \$DRAFT &&
       echo "RB check: OK"
     a failing step stops its chain (3a before anything is staged, 3b before the checkout); after S, undo with
       git reset --hard HEAD
     (HEAD does not move; untracked records are not touched; never git clean), then rebase the review branch on main
     and re-read its last round. If row 4b is approved: FC4A, or FC4B filled with the value (section 2.9), each
     SHA-256 first, --check, --index.
     P-217 (3): if derive's mem-threshold JSON says change_from_2_0, scored_list.py SKELETON_CONFIG min_free_mem_gb
     takes its value (FREEZE_COMMIT_EDITS.md 2.2 P14, 2.5 M1); the value cannot change before S (01R refuses), so
     the skeleton, the fill and the rules check of P10-P11 are re-run here, after S and M1 are staged
     then, staged in the same freeze commit: FROZEN = True; edits P2-P16 and F1/F2/F3/F5 (FREEZE_COMMIT_EDITS.md
     section 2); every fill marker left in code (section 2.6: run.py line 228, verdict.py lines 19, 104, 426, 495,
     and seed_search_ack.json, each with P-202 (2) (E2A / R33A / E9A) and the freeze row; L8, the cap row);
     scored_trials.json and the scored plans; then, BEFORE the commit, the staged set again and the fill check:
       EXTRA=\$(git diff --cached --name-only -- . \$(printf ' :(exclude)%s' \$RBP \$FREEZE_ADD)) && [ -z "\$EXTRA" ] &&
       git diff --quiet && echo "staged set: OK"
       \$P -B experiments/E9_scored_g4/patches/freeze_commit/fill_check.py           (exit 0 required)
     and only then the freeze commit
  0b. after the freeze commit: plan_provenance.py, then seed search reading 2 (recorded), with the acknowledged entry
     U approved before reading 1 and every own artifact of the block:
       \$P -B experiments/E9_scored_g4/seed_search.py --seeds 33000-33999 --rmax <U> \\
           --ack experiments/E9_scored_g4/seed_search_ack.json \\
           --own experiments/E9_scored_g4/scored_trials.json \\
           --own 'experiments/D28_g4_planner/results/compiled/scored_g4/*' \\
           --own experiments/D28_g4_planner/results/compile_scored_g4_k8x568sg10.json \\
           --git '/mnt/c/Program Files/Git/cmd/git.exe' --out <freeze log dir outside the repository>/seed_search.json
  1. freeze tests at the freeze commit; with 03R the selfcheck record is derived from the PR3 ledger:
       G4_SELFCHECK_RESULTS=$RESULTS bash tools/freeze_tests.sh --dry-run && \\
       G4_SELFCHECK_RESULTS=$RESULTS bash tools/freeze_tests.sh        (expected key $SKEY; ~3 h real simulation)
  2. only AFTER the freeze tests: the kept re-judge of the PR3 records (writes $VERDICT_RUNS/):
       \$P -B experiments/E9_scored_g4/verdict.py $RESULTS --mode smoke --trials $TRIALS
Then the scored list (all c1, B01) and run_scored.sh. This is the last step of this walk.
EOF
fi
exit 0; }
