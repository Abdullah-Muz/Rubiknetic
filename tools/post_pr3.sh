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
#   reading    the mechanical PR3 reading (tools/post_pr3_lib.py reading) -> results/<name>_pr3_check.json, then
#              STOP PR3 verdict: U confirms PASS / FAIL / INCOMPLETE
#   derive     (needs --outcome) PASS/FAIL: min_free_mem_gb on max(PR2, PR3) peak RSS, selfcheck key (lowest-seed PR3
#              trial with a ledger line), fill_rev3_pilot.py (new files); INCOMPLETE: STOP resume or abandonment (end)
#   commit     STOP records/logs commit and the PR3 DECISION_LOG row wording (U approves; every pilot is reported)
#   scope      FAIL only: STOP RCA and the user's scope decision; no fourth round (round-3 row P-NEW-R); the walk ends
#   merge2     PASS only: STOP merge approval 2 (g4-freeze-prep, g4-d45-inject, g4-tour-gif, g4-postpilot-prep,
#              g4-freeze-r3; then T1 R3, T2 R3B, T3 P206 and the E4A/E7A commit: APPLY_ORDER_VARIANT_B.md, gap G-2)
#   postmerge  PASS only: read-only: freeze_groups.py list; controller-path zero-diff against the PR3 launch commit;
#              B01 still in force (scored_list.SCORED_HOLDS == ("c1",))
#   d3         PASS only: STOP D-3 fault smoke tours (P-199 (3) with round 3; already c1; option B, P-201 (1))
#   d45        PASS only: STOP D45 stage 0 (P-201 (2))
#   gif        PASS only: STOP D50 tour GIF (optional media)
#   freeze     PASS only: STOP freeze (revision 3 with the c1 text, patch 01 regenerated, the series with 03R, then
#              SC1_01 and SC1_02 (P-217), freeze tests with the PR3 selfcheck record, then the kept verdict.py
#              re-judge of the PR3 records)
#
# Refusals (exit 2), at EVERY invocation before any step: pilot_r3/logs/PILOT_DONE absent; a run.py / seq_tour /
# run_pilot.sh process running; unknown step; a step after reading without --outcome; --outcome disagreeing with the
# mechanical reading or that reading UNDECIDABLE; a PASS-only step with outcome FAIL or a step after derive with
# INCOMPLETE; a step's precondition failing.
# Exit codes: 0 --list/--help or the end of a read-only step run; 10 stopped at a STOP point; 2 refused; 1 a step failed.
#
# Usage (WSL, the main tree, after PR3 has ended):
#   bash tools/post_pr3.sh [--from STEP] [--outcome PASS|FAIL|INCOMPLETE] [--name REPORT_NAME] [--list]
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
else
  REPO=$REAL_REPO
  P=/home/fwdev/.venvs/rubiknetic/bin/python
  PSCMD="ps -eo pid,ppid,args"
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
FROM=verify; OUTCOME=; NAME=pr3_pilot_final; LIST=0
usage() { echo "usage: $0 [--from STEP] [--outcome PASS|FAIL|INCOMPLETE] [--name REPORT_NAME] [--list]" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --from) [ $# -ge 2 ] || usage; FROM=$2; shift 2;;
    --outcome) [ $# -ge 2 ] || usage; OUTCOME=$2; shift 2;;
    --name) [ $# -ge 2 ] || usage; NAME=$2; shift 2;;
    --list) LIST=1; shift;;
    -h|--help) sed -n '2,45p' "$0"; exit 0;;
    *) usage;;
  esac
done
if [ "$LIST" = 1 ]; then echo "$STEPS" | tr ' ' '\n'; exit 0; fi

die() { echo "REFUSED: $*" >&2; exit 2; }
fail() { echo "FAILED: $*" >&2; exit 1; }
idx() { local i=0 s; for s in $STEPS; do [ "$s" = "$1" ] && { echo $i; return 0; }; i=$((i + 1)); done; return 1; }
FROM_I=$(idx "$FROM") || die "unknown step '$FROM' (steps: $STEPS)"
case "$OUTCOME" in ""|PASS|FAIL|INCOMPLETE) ;; *) die "--outcome must be PASS, FAIL or INCOMPLETE";; esac
case "$NAME" in *[!A-Za-z0-9_.-]*|"") die "--name may contain only letters, digits, '_', '.', '-'";; esac
pass_only() { case " $PASS_ONLY " in *" $1 "*) return 0;; esac; return 1; }
next_of() {  # the next step of the walk for this outcome
  local n s found=0
  for s in $STEPS; do
    if [ $found = 1 ]; then
      if [ "$OUTCOME" = FAIL ] && pass_only "$s"; then continue; fi
      if [ "$OUTCOME" = PASS ] && [ "$s" = scope ]; then continue; fi
      echo "$s"; return 0
    fi
    [ "$s" = "$1" ] && found=1
  done
}
cont() {
  local nx; nx=$(next_of "$1")
  [ -n "$nx" ] || { echo "(end of the walk: no further step)"; return 0; }
  printf 'bash %s --from %s --name %s' "$SELF_CMD" "$nx" "$NAME"
  [ -n "$OUTCOME" ] && printf ' --outcome %s' "$OUTCOME"
  printf '\n'
}
stop() {  # stop STEP TITLE [end] (body on stdin)
  echo; echo "======== STOP [$1]: $2 (user decision required) ========"
  cat
  echo
  if [ "${3:-}" = end ]; then echo "Nothing below this point has run. The walk ends here (no continue command)."
  else echo "Nothing below this point has run. After the user's decision (and any merge/commit it implies), continue:"
       echo "  $(cont "$1")"
  fi
  exit 10
}

cd "$REPO" || die "cannot cd to $REPO"
if [ "$SELF" = "$(readlink -f tools/post_pr3.sh 2> /dev/null)" ]; then SELF_CMD=tools/post_pr3.sh; else SELF_CMD=$SELF; fi
LIB="$P -B tools/post_pr3_lib.py"
[ -f tools/post_pr3_lib.py ] || die "tools/post_pr3_lib.py is absent (g4-round3-kit is not merged)"
# ---- refusals at every invocation ----------------------------------------------------------------------------------
[ -e "$LOGS/PILOT_DONE" ] || die "$LOGS/PILOT_DONE does not exist: PR3 has not ended (run_pilot.sh writes it last)"
RUNNING=$($PSCMD | PP_RE='(^|[ /])run\.py( |$)|seq_tour|run_pilot\.sh' awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["PP_RE"]')
[ -z "$RUNNING" ] || die "a run.py / seq_tour / run_pilot.sh process is running (PR3 or another MuJoCo job):
$RUNNING"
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
if [ "$FROM_I" -gt "$(idx reading)" ]; then
  [ -n "$OUTCOME" ] || die "step '$FROM' comes after the PR3 verdict: give --outcome PASS|FAIL|INCOMPLETE (the user's reading)"
  [ -f "$CHECK" ] || die "$CHECK is missing: run the reading step first"
  MECH=$($P -B -c "import json, sys; print(json.load(open(sys.argv[1], encoding='utf-8'))['mechanical_outcome'])" "$CHECK") \
    || die "cannot read mechanical_outcome from $CHECK"
  [ "$MECH" = UNDECIDABLE ] && die "the PR3 reading in $CHECK is UNDECIDABLE ('undecidable_why'); the user decides outside this script"
  [ "$MECH" = "$OUTCOME" ] || die "--outcome $OUTCOME disagrees with the mechanical PR3 reading $MECH in $CHECK"
  [ "$OUTCOME" = INCOMPLETE ] && [ "$FROM_I" -gt "$(idx derive)" ] \
    && die "outcome INCOMPLETE: the walk ends at derive (resume or abandonment, P-188 O-2); after a resume start again with a new --name"
  [ "$OUTCOME" = FAIL ] && pass_only "$FROM" && die "step '$FROM' follows a PR3 PASS only; outcome FAIL ends at the scope STOP"
  [ "$OUTCOME" = PASS ] && [ "$FROM" = scope ] && die "step 'scope' follows a PR3 FAIL only"
fi
echo "post_pr3: repo $REPO, label $LABEL, launch commit $LAUNCH_COMMIT, report name $NAME, from step $FROM${OUTCOME:+, outcome $OUTCOME}, test_mode $TEST"
run_from() {  # run the step if the walk has reached it and it belongs to this outcome's path
  [ "$FROM_I" -le "$(idx "$1")" ] || return 1
  if pass_only "$1"; then [ "$OUTCOME" = PASS ] || return 1; fi
  if [ "$1" = scope ]; then [ "$OUTCOME" = FAIL ] || return 1; fi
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
  if [ "$KILL_RESUME" = 1 ]; then echo "expected: start1 exit 3, start2 exit 0, STARTS 2 lines, LEDGER $NT lines"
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
PR3 DECISION_LOG row).
EOF
  fi
  echo "independent re-judge agrees with criteria.py and the D36 report on every tour; run-level checks OK"
fi

# ---- reading then STOP ---------------------------------------------------------------------------------------------
if run_from reading; then
  echo "== [reading] the PR3 reading of $REPORT"
  [ -f "$REPORT" ] || die "$REPORT is missing (report step)"
  if [ -f "$CHECK" ]; then
    echo "$CHECK exists: kept (never overwritten)"
  else
    KR_ARG=; [ "$KILL_RESUME" = 0 ] && KR_ARG=--no-kill-resume
    $LIB reading "$REPORT" "$TRIALS" "$REJ_JSON" "$CHECK" $KR_ARG || fail "the PR3 reading failed"
  fi
  $P -B -c "import json, sys; d = json.load(open(sys.argv[1], encoding='utf-8'))
for k, v in d['fields'].items(): print(f'  {k:24s} {v}')
print('mechanical PR3 reading:', d['mechanical_outcome'], d['undecidable_why'] or '')
print('failing trials:', d['failing_trials'] or 'none')
print('independent re-judge:', d.get('independent_rejudge'))" "$CHECK" || fail "cannot print $CHECK"
  MECH=$($P -B -c "import json, sys; print(json.load(open(sys.argv[1], encoding='utf-8'))['mechanical_outcome'])" "$CHECK")
  UNKNOWN=$($P -B -c "import json, sys; print(' '.join(json.load(open(sys.argv[1], encoding='utf-8')).get('findings_unknown', [])))" "$CHECK")
  UNKNOWN_TEXT=
  case " $UNKNOWN " in *" 7_n_rca_required "*)
    UNKNOWN_TEXT="FINDING UNKNOWN: row 7 (carry RCA trigger, e_carry_slip) is UNREADABLE (e.g. the git-ignored robot MJCF is
absent). The reading does not depend on it, but the finding must be seen: re-report under a new --name first.";;
  esac
  [ -z "$OUTCOME" ] && OUTCOME=$MECH
  [ "$MECH" = UNDECIDABLE ] && OUTCOME=
  stop reading "PR3 verdict (P-208 (2): 10 of 10, as P-200 (1))" <<EOF
Mechanical reading: $MECH (file $CHECK). The user confirms it.
  PASS        every registered PR3 tour passes, COMPLETE, kill-and-resume PASS, D8 PASS -> --outcome PASS
              (merges and freeze in the P-201 (3) order with PR2 read as PR3; G4's claim is "for c1 receives")
  FAIL        COMPLETE and a rule row fails -> --outcome FAIL (RCA; no fourth round, round-3 row P-NEW-R; the
              scope decision returns to the user)
  INCOMPLETE  run state not COMPLETE -> --outcome INCOMPLETE (resume or abandonment, P-188 O-2)
  UNDECIDABLE outside the rule: the user decides; this script refuses to continue
Every PR3 report states: the c1 restriction was chosen after all 10 PR2 records and the D51 RCA were read, and after
the interim view at 6 of 10 (P-203); PR2's c1 tours are not pooled with PR3.
$UNKNOWN_TEXT
EOF
fi

# ---- derive --------------------------------------------------------------------------------------------------------
if run_from derive; then
  echo "== [derive] outcome $OUTCOME"
  if [ "$OUTCOME" = INCOMPLETE ]; then
    stop derive "resume or abandonment (P-188 O-2)" end <<EOF
PR3 is neither passed nor failed. The user chooses:
  * manual resume: the run.py smoke command of pilot_r3/run_pilot.sh, by hand, foreground, through run_logged, only
    while no frozen path differs from $LAUNCH_COMMIT; afterwards start again with a NEW report name:
      bash $SELF_CMD --name ${NAME}_2
  * abandonment: whether it counts as a failed round 3 is not decided by any row (ask the user to record it).
EOF
  fi
  echo "-- memory threshold (P-186 (2) on max(PR2, PR3) peak RSS; round-3 row P-NEW-P)"
  if [ -f "$MEMOUT" ]; then echo "$MEMOUT exists: kept"
  elif [ ! -f "$PR2_REPORT" ]; then echo "$PR2_REPORT absent: memory threshold not derived (report it, do not guess)"
  else $LIB mem-threshold "$REPORT" "$PR2_REPORT" "$MEMOUT" || echo "mem-threshold refused: report it, do not guess a value"
  fi
  [ -f "$MEMOUT" ] && $P -B -c "import json, sys; m = json.load(open(sys.argv[1], encoding='utf-8'))
print('peak RSS MB', m['peak_rss_mb'], '-> min_free_mem_gb', m['min_free_mem_gb'],
      '| scored_list SKELETON_CONFIG change needed:', 'yes (scoring config change + DECISION_LOG row)' if m['change_from_2_0'] else 'no (2.0 stands)')" "$MEMOUT"
  echo "-- selfcheck key (P-200 (3) rule on the PR3 ledger; round-3 row P-NEW-P)"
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
run_from commit && stop commit "commit the PR3 records/logs/report and approve the PR3 DECISION_LOG row" <<EOF
One commit, explicit git add list, logs force-added, "UNSCORED smoke", counts from the reading: $RESULTS, $LOGS
(force-add), $D36/results/$NAME.{json,md}, and this walk's outputs:
  $REJ_DUMP
  $REJ_TXT
  $REJ_JSON
  $CHECK
  $MEMOUT
The filled candidate ($FILLED.md / .json) goes in a separate commit. The PR3 DECISION_LOG row (every pilot is
reported, P-193 (e)) is worded by A and approved by U: outcome $OUTCOME, the failing tours with causes if any, the MEM
value, the selfcheck key, the post hoc choice of c1 and P-203. This script does not commit and never edits
docs/DECISION_LOG.md.
EOF

# ---- scope (FAIL only, STOP end) -----------------------------------------------------------------------------------
run_from scope && stop scope "PR3 FAILED: RCA, then the user's scope decision (no fourth round)" end <<EOF
Round 3 was the last pre-freeze round (round-3 row P-NEW-R, amending P-193 (e) and P-199 (2)): no fourth round follows.
PR3 stays a recorded negative result with PR2 and D10. Next, for the user: approve an RCA scope (records only, no
re-judging to a different outcome, no subset re-reading by hold, edge or turn type: round-3 pre-registration text),
then choose among stopping G4 with a negative result, option C (a statistical scored bar) or another re-scope. D-3,
D45 stage 0, merge 2 and the freeze do not follow from a failed PR3.
EOF

# ---- merge2 (PASS, STOP) -------------------------------------------------------------------------------------------
run_from merge2 && stop merge2 "merge approval 2 (POST_PR2_MERGE_PLAN.md section 9.6 steps 3-7, PR2 read as PR3)" <<EOF
Approve (U) and run in the main tree, one at a time, with the pure tests of merge plan section 9.6 after each
(order: experiments/E9_scored_g4/patches/APPLY_ORDER_VARIANT_B.md rows M2, T1-T3, E; gap G-2 of
docs/G4_AFTER_PR3_RUNBOOK.md):
  git -C /c/dev/Rubiknetic merge --no-ff g4-freeze-prep
  git -C /c/dev/Rubiknetic merge --no-ff g4-d45-inject
  git -C /c/dev/Rubiknetic merge --no-ff g4-tour-gif
  git -C /c/dev/Rubiknetic merge --no-ff g4-postpilot-prep
  git -C /c/dev/Rubiknetic merge --no-ff g4-freeze-r3        (M2: the variant-B patch files 01R, R3B, P206, E4A, E7A)
Then, in this order, each with git apply --check, then git apply --index, in its own reviewed commit:
  T1 experiments/E9_scored_g4/patches/R3_apply_freeze_patches.patch        (round-3 key, 03R; APPLY_ORDER_R3.md)
  T2 experiments/E9_scored_g4/patches/R3B_apply_freeze_patches_01R.patch   (SERIES_REAL 01 -> 01R)
  T3 experiments/E9_scored_g4/patches/P206_release_09_from_awaiting_review.patch   (releases 09, P-206)
Without T2, SERIES_REAL still names 01, not 01R. Then E4A and E7A (docs/G4_POST_PILOT_RUNBOOK.md only) as one commit:
  experiments/E9_scored_g4/patches/E4A_allowed_tag_sg10_runbook_launcherfix.patch, then
  experiments/E9_scored_g4/patches/E7A_runbook_step14_launcher_launcherfix.patch   (before the scored compile; P-212 (6))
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
  CP=$($P -B -c "import ast, sys
for n in ast.parse(open('tools/post_pilot_check.py', encoding='utf-8').read()).body:
    if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'CONTROLLER_PATHS' for t in n.targets):
        print(' '.join(ast.literal_eval(n.value))); break
else:
    sys.exit(1)") || die "cannot read CONTROLLER_PATHS from tools/post_pilot_check.py"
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
D-3 runs after PR3 on the code to be frozen, before D45 stage 0 (P-201 (3)); its tours are already c1. Its launcher
takes the pilot of record explicitly (gap G-1; pilot_r3/PRELAUNCH_CHANGES.md item C3; P-212 (6)):
  bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --pilot-of-record PR3
which reads pilot_r3/logs/PILOT_DONE and the PR3 launch commit ($LAUNCH_COMMIT) as the frozen-path base. Its test
pins len(FROZEN_PATHS) == 82; the variant-B series makes 85 (gap G-6, fixed in the freeze edit list on g4-freeze-r3).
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
Revision 3 with the c1 text (pilot_r3/PRELAUNCH_CHANGES.md B1-B8, P-211 (e)), review rounds, the freeze row in
docs/DECISION_LOG.md (U), then, in this order:
  0. patch 01 regenerated for variant B (independent review M4 (b)): done as 01R on g4-freeze-r3 and put in
     SERIES_REAL by T2 (merge2); check that SERIES_REAL names 01R and 03R, then the series (APPLY_ORDER_VARIANT_B.md
     series S; review REVIEW_01R_INDEPENDENT.md F1/F2/F3/F5 go into the freeze commit):
       bash tools/apply_freeze_patches.sh --check --selfcheck-key $SKEY && \\
       bash tools/apply_freeze_patches.sh --selfcheck-key $SKEY
     then the two scored-run fixes after series S, staged with it (P-217 (1), (2); APPLY_ORDER_VARIANT_B.md row SC1;
     not in SERIES_REAL), SC1_01 before SC1_02 (SC1_02 needs the post-S verify_g4.py):
       git apply --check experiments/E9_scored_g4/patches/scored_c1/SC1_01_fill_scored_trials_c1.patch && \\
       git apply --index experiments/E9_scored_g4/patches/scored_c1/SC1_01_fill_scored_trials_c1.patch
       git apply --check experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch && \\
       git apply --index experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch
     and in the same freeze commit, P-217 (3): if derive's mem-threshold JSON says change_from_2_0, scored_list.py
     SKELETON_CONFIG min_free_mem_gb takes its value (FREEZE_COMMIT_EDITS.md 2.2 P14, 2.5 M1)
  1. freeze tests at the freeze commit; with 03R the selfcheck record is derived from the PR3 ledger:
       G4_SELFCHECK_RESULTS=$RESULTS bash tools/freeze_tests.sh --dry-run && \\
       G4_SELFCHECK_RESULTS=$RESULTS bash tools/freeze_tests.sh        (expected key $SKEY; ~3 h real simulation)
  2. only AFTER the freeze tests: the kept re-judge of the PR3 records (writes $VERDICT_RUNS/):
       \$P -B experiments/E9_scored_g4/verdict.py $RESULTS --mode smoke --trials $TRIALS
Then the scored list (all c1, B01) and run_scored.sh. This is the last step of this walk.
EOF
fi
exit 0; }
