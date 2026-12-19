#!/bin/bash
# Post-PR2 orchestrator (PROPOSAL; prepared 2026-12-19 while the round-2 pilot PR2 was running; NOT RUN for real).
# Walks the post-PR2 steps of docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md Part A (A1-A11), with the merge order of
# experiments/E9_scored_g4/POST_PR2_MERGE_PLAN.md section 9.6 (which supersedes section 7), and STOPS (exit 10)
# wherever a user decision is required.
# It never decides, merges, commits, edits docs/DECISION_LOG.md, or starts a simulation: every automated step only
# reads files, git and the process list, or writes NEW report files (it never overwrites one).
#
# Steps, in order (--from STEP starts at STEP; a STOP prints the decision and the exact command that continues):
#   verify     A1   read-only: process list, logs listing, last start-log lines, STARTS/LEDGER line counts, git status
#   merge1     STOP merge approval 1: g4-launcher-fix + g4-pr2-report + the P-200 (4) EXTRA_REST commit (U approves)
#   report     A3   D36 report results/<name>.{json,md} (new name only) and tools/post_pilot_check.py (read-only)
#   p200       A4   P-200 (1) fields from the report -> results/<name>_p200_check.json (new file), then
#              STOP PR2 verdict (P-200 (1)): U confirms PASS / FAIL / INCOMPLETE
#   derive     A5, A6, A8 (needs --outcome): PASS/FAIL -> pr2_mem_threshold.py (P-200 (2)), selfcheck key (P-200 (3)),
#              fill_rev3_pilot.py (new file); INCOMPLETE -> STOP resume or abandonment (P-188 O-2), the walk ends
#   commit     STOP records/logs commit and the PR2 DECISION_LOG row wording (A7; U approves; P-193 (e))
#   d3         STOP D-3 (option B decided by P-201 (1); the user starts D-3); on FAIL: the scope decision after the
#              RCA first (P-199 (2), O-8 (8) a)
#   merge2     STOP merge approval 2: g4-freeze-prep, g4-d45-inject, g4-tour-gif, g4-postpilot-prep, g7-repro-guide;
#              g6/g5 only after the G4 freeze (P-201 (3); merge plan 9.6, R2-2, R2-3)
#   postmerge  read-only: freeze_groups.py list, controller-path zero-diff against 2276c24 (runbook step 7)
#   d45        STOP D45 stage 0 (approved by P-201 (2), items 1, 2, 6, 7; the user starts it; machine time)
#   gif        STOP D50 GIF recording (UNSCORED media; machine time; publish only if the re-run passes)
#   freeze     STOP freeze (runbook step 13: revision 3, review rounds, DECISION_LOG freeze row, freeze_tests.sh, and
#              only AFTER the freeze tests the kept verdict.py --mode smoke re-judge of the PR2 records; refused if
#              pilot_r2/run/verdict_runs/ already exists: freeze rehearsal 2026-12-19 finding F2)
#
# Refusals (exit 2), checked at EVERY invocation before any step (also with --from):
#   * experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE does not exist (existence check only; the file is not read);
#   * a run.py or seq_tour process is running (pattern passed through the environment, so this check does not match
#     itself); also run_pilot.sh, PR2's launcher;
#   * --from names an unknown step; a step after p200 without --outcome; --outcome disagreeing with the mechanical
#     P-200 (1) reading in <name>_p200_check.json, or that reading being UNDECIDABLE (outside the rule: U decides);
#     a step after derive with --outcome INCOMPLETE (the walk ends at derive: resume or abandonment);
#   * a step's precondition fails (report: launcher-fix, pr2-report and EXTRA_REST merged; postmerge: freeze-prep
#     merged; freeze: pilot_r2/run/verdict_runs/ absent, existence check only).
# Exit codes: 0 --list/--help; 10 stopped at a STOP point (user decision needed); 2 refused; 1 a step failed.
#
# Usage (WSL, the main tree, after PR2 has ended):
#   bash tools/post_pr2.sh [--from STEP] [--outcome PASS|FAIL|INCOMPLETE] [--name REPORT_NAME] [--list]
# Tests: POST_PR2_TEST=1 with PP_REPO (a synthetic repository; the real one is refused), PP_P (python), PP_PS (a ps
# stand-in printing "pid ppid args" lines) and PP_LAUNCH_COMMIT replace the fixed values (tools/test_post_pr2.py).
{
REAL_REPO=/mnt/c/dev/Rubiknetic
STEPS="verify merge1 report p200 derive commit d3 merge2 postmerge d45 gif freeze"
TEST=${POST_PR2_TEST:-0}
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
PR2=experiments/E9_scored_g4/pilot_r2
RESULTS=$PR2/run/results
LOGS=$PR2/logs
D36=experiments/D36_pilot_report
LAUNCH_COMMIT=2276c24                                    # PR2 launch commit (P-193 (d) zero-diff base)
[ "$TEST" = 1 ] && LAUNCH_COMMIT=${PP_LAUNCH_COMMIT:-$LAUNCH_COMMIT}
FROM=verify; OUTCOME=; NAME=pr2_pilot_final; LIST=0
usage() { echo "usage: $0 [--from STEP] [--outcome PASS|FAIL|INCOMPLETE] [--name REPORT_NAME] [--list]" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --from) [ $# -ge 2 ] || usage; FROM=$2; shift 2;;
    --outcome) [ $# -ge 2 ] || usage; OUTCOME=$2; shift 2;;
    --name) [ $# -ge 2 ] || usage; NAME=$2; shift 2;;
    --list) LIST=1; shift;;
    -h|--help) sed -n '2,40p' "$0"; exit 0;;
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
next_of() { local n; n=$(( $(idx "$1") + 1 )); echo "$STEPS" | tr ' ' '\n' | sed -n "$((n + 1))p"; }
cont() {  # the command that continues after a STOP at step $1
  local nx; nx=$(next_of "$1")
  [ -n "$nx" ] || { echo "(end of the walk: no further step)"; return 0; }
  printf 'bash tools/post_pr2.sh --from %s --name %s' "$nx" "$NAME"
  [ -n "$OUTCOME" ] && printf ' --outcome %s' "$OUTCOME"
  printf '\n'
}
stop() {  # stop STEP TITLE [end] (body on stdin); "end": no continue command (the walk ends here)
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
# ---- refusals at every invocation ----------------------------------------------------------------------------------
[ -e "$LOGS/PILOT_DONE" ] || die "$LOGS/PILOT_DONE does not exist: PR2 has not ended (run_pilot.sh writes it last)"
RUNNING=$($PSCMD | PP_RE='(^|[ /])run\.py( |$)|seq_tour|run_pilot\.sh' awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["PP_RE"]')
[ -z "$RUNNING" ] || die "a run.py / seq_tour / run_pilot.sh process is running (PR2 or another MuJoCo job):
$RUNNING"
REPORT=$D36/results/$NAME.json
CHECK=$D36/results/${NAME}_p200_check.json
MEMOUT=$D36/results/${NAME}_mem_threshold.json
FILLED=experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_${NAME}_filled
VERDICT_RUNS=$PR2/run/verdict_runs                       # written by the kept verdict.py --mode smoke re-judge (F2)
PATCH200=experiments/E9_scored_g4/patches/p200_4_extra_rest.patch   # P-200 (4) EXTRA_REST edit (on g4-postpilot-prep)
MAIN_GB=/c/dev/Rubiknetic                                # the main tree as Git Bash sees it (printed commands only)
selfcheck_key() {  # P-200 (3): the lowest-seed PR2 trial with a ledger line; prints the key list, then the key
  $P -B -c "import json, re, sys
keys = []
for ln in open(sys.argv[1], encoding='utf-8'):
    if ln.strip():
        x = json.loads(ln); keys.append(f\"{x['exp']}/{x['tid']}\")
seed = lambda k: int(re.sub(r'\D', '', k.split('/')[-1]) or 10**9)
keys = sorted(set(keys), key=seed)
print('ledgered keys:', keys)
print('selfcheck key:', keys[0] if keys else 'NONE (no ledger line)')" "$RESULTS/LEDGER.txt"
}
if [ "$FROM_I" -gt "$(idx p200)" ]; then
  [ -n "$OUTCOME" ] || die "step '$FROM' comes after the PR2 verdict: give --outcome PASS|FAIL|INCOMPLETE (the user's P-200 (1) reading)"
  [ -f "$CHECK" ] || die "$CHECK is missing: run the p200 step first"
  MECH=$($P -B -c "import json, sys; print(json.load(open(sys.argv[1], encoding='utf-8'))['mechanical_outcome'])" "$CHECK") \
    || die "cannot read mechanical_outcome from $CHECK"
  [ "$MECH" = UNDECIDABLE ] && die "the P-200 (1) reading in $CHECK is UNDECIDABLE (a case outside the rule: $CHECK 'undecidable_why'); the user decides outside this script"
  [ "$MECH" = "$OUTCOME" ] || die "--outcome $OUTCOME disagrees with the mechanical P-200 (1) reading $MECH in $CHECK"
  [ "$OUTCOME" = INCOMPLETE ] && [ "$FROM_I" -gt "$(idx derive)" ] \
    && die "outcome INCOMPLETE: the walk ends at derive (resume or abandonment, P-188 O-2); after a resume start again with a new --name"
fi
echo "post_pr2: repo $REPO, report name $NAME, from step $FROM${OUTCOME:+, outcome $OUTCOME}, test_mode $TEST"
run_from() { [ "$FROM_I" -le "$(idx "$1")" ]; }

# ---- verify (A1; read-only) ----------------------------------------------------------------------------------------
if run_from verify; then
  echo "== [verify] A1: PR2 has ended (read-only)"
  echo "processes matching run.py / seq_tour / run_pilot.sh: none"
  # template A1 also checks spawn workers and the resource_tracker (the 2026-12-19 hang: they outlived run.py); listed,
  # not refused, because another job's pool matches the same pattern (freeze rehearsal 2026-12-19 finding)
  LEFT=$($PSCMD | PP_RE='multiprocessing[.]spawn|resource_tracker' awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["PP_RE"]')
  if [ -n "$LEFT" ]; then
    echo "WARNING (template A1): spawn worker / resource_tracker processes are running; if they belong to the ended PR2"
    echo "run, note them and stop them (kill <pid>) before the report; if they belong to another job, wait for it:"
    echo "$LEFT"
  else
    echo "spawn worker / resource_tracker processes: none"
  fi
  echo "-- $LOGS:"; ls "$LOGS"
  for f in "$LOGS"/start*.log; do [ -f "$f" ] && { echo "-- tail $f"; tail -n 3 "$f"; }; done
  for f in STARTS.txt LEDGER.txt; do
    [ -f "$RESULTS/$f" ] && echo "$f lines: $(grep -c . "$RESULTS/$f")" || echo "$f: absent"
  done
  echo "expected (template A1): start1 exit 3, start2 exit 0, STARTS 2 lines, LEDGER 10 lines"
  echo "-- git status, tracked files only (tracked changes must be none; pilot_r2 run/ and logs/ are untracked):"
  echo "   (read-only: on /mnt/c with an index written by Windows git this can take ~6 min; once PR2 has ended, one"
  echo "    'git update-index -q --refresh' in WSL rewrites .git/index and later calls take seconds; freeze rehearsal W1)"
  T0=$(date +%s)
  TRACKED=$($G status --short --untracked-files=no); RC=$?
  echo "git status exit $RC ($(( $(date +%s) - T0 )) s)"
  if [ -n "$TRACKED" ]; then
    echo "WARNING (template A1): tracked changes in the main tree (must be none before merge1; tell the user):"
    echo "$TRACKED"
  elif [ "$RC" = 0 ]; then
    echo "tracked changes: none"
  fi
fi

# ---- merge1 (STOP) -------------------------------------------------------------------------------------------------
run_from merge1 && stop merge1 "merge approval 1 (P-200 (4): report tools are merged only after PR2 ends)" <<EOF
The D36 PR2 report needs g4-pr2-report; tools/run_logged.sh comes with g4-launcher-fix.
Approve (U) and run (Git Bash, main tree), POST_PR2_MERGE_PLAN.md section 9.6 steps 1-2:
  git -C $MAIN_GB merge --no-ff g4-launcher-fix
  git -C $MAIN_GB merge --no-ff g4-pr2-report
then the EXTRA_REST commit (merge plan section 4: tools/freeze_groups.py + tests/test_freeze_groups.py), from the
committed patch (validated with git apply --check against main + these two merges):
  git -C $MAIN_GB show g4-postpilot-prep:$PATCH200 | git -C $MAIN_GB apply --check
  git -C $MAIN_GB show g4-postpilot-prep:$PATCH200 | git -C $MAIN_GB apply --index
  git -C $MAIN_GB commit -m "P-200 (4): EXTRA_REST adds the PR2 report, PR2 progress and fill_rev3 tests"
and the pure tests of merge plan section 9.6 (freeze_groups.py list exit 0; test_freeze_groups.py; the D36 tests).
Note: g4-launcher-fix carries D-3 option B (fault_smoke_d3/frozen_check.py). The D-3 option is decided at the d3 STOP;
option A then reverts that commit on main and runs D-3 before g4-freeze-prep is merged.
Do NOT merge g4-freeze-prep now (a manual resume would compare frozen files with $LAUNCH_COMMIT).
EOF

# ---- report (A3) ---------------------------------------------------------------------------------------------------
if run_from report; then
  echo "== [report] A3: D36 report $NAME"
  [ -f tools/run_logged.sh ] || die "tools/run_logged.sh absent: g4-launcher-fix is not merged (merge1)"
  [ -f $D36/round2.py ] && [ -f $D36/test_pr2_report.py ] || die "$D36/round2.py absent: g4-pr2-report is not merged (merge1)"
  grep -q "test_pr2_report.py" tools/freeze_groups.py || die "tools/freeze_groups.py EXTRA_REST lacks the PR2 tests: the P-200 (4) EXTRA_REST commit is missing (merge1)"
  if [ -f "$REPORT" ]; then
    echo "$REPORT exists: reused, not regenerated (reports are never overwritten; use --name for a new one)"
  else
    $P -B $D36/report.py $RESULTS --logs $LOGS --trials $PR2/trials.json --name "$NAME" || fail "report.py exit $?"
    [ -f "$REPORT" ] || fail "report.py did not write $REPORT"
  fi
  $P -B tools/post_pilot_check.py $PR2 --report "$REPORT"; echo "post_pilot_check exit $? (0 ready, 1 waiting, 2 look)"
fi

# ---- p200 (A4) then STOP -------------------------------------------------------------------------------------------
if run_from p200; then
  echo "== [p200] A4: P-200 (1) fields of $REPORT"
  [ -f "$REPORT" ] || die "$REPORT is missing (report step)"
  if [ -f "$CHECK" ]; then
    echo "$CHECK exists: kept (never overwritten)"
  else
    $P -B - "$REPORT" "$CHECK" <<'PY' || fail "P-200 field reading failed"
import json, sys
src, dst = sys.argv[1], sys.argv[2]
r = json.load(open(src, encoding="utf-8"))
errs = sorted(k for k, v in r.items() if isinstance(v, dict) and "error" in v)
def get(f):
    try:
        return f()
    except Exception as e:  # noqa: BLE001
        return f"UNREADABLE: {type(e).__name__}: {e}"
a, h = r.get("a_verdict_criteria", {}), r.get("h_round2", {})
rows = get(lambda: [x for x in a["per_trial"] if isinstance(x, dict)])
f = {
    "1_run_state": get(lambda: r["status"]["run_state"]["state"]),
    "2_smoke_verdict_status": get(lambda: (a.get("verdict") or {}).get("status")),
    "3_per_trial_pass": get(lambda: [[x.get("id"), x.get("pass_")] for x in rows]),
    "4_counting_all": get(lambda: {k: h["counting"]["all"][k] for k in ("n_tours", "n_pass", "n_fail", "n_not_evaluated")}),
    "5_kill_resume_check": get(lambda: h["kill_resume_check"]["overall"]),
    "6_d8_gate": get(lambda: a["d8_judged_summary"]["gate"]),
    "7_n_rca_required": get(lambda: r["e_carry_slip"]["summary"]["n_rca_required"]),
    "8_counting_core": get(lambda: h["counting"].get("core")),
    "9_peak_rss_mb_max": get(lambda: r["c_resources"]["peak_rss_mb_max"]),
    "9_memory_rule_a_gb": get(lambda: r["c_resources"]["memory_rule_candidates_gb"]["a"]),
    "10_section_errors": errs,
}
why = []
if [e for e in errs if e[:2] in ("a_", "b_", "h_")]:
    why.append("section error in a, b or h")
if any(isinstance(v, str) and v.startswith("UNREADABLE") for k, v in f.items() if k[0] in "123456"):
    why.append("a rule field is unreadable")
st = f["2_smoke_verdict_status"]
if st in ("INVALID", "RERUN_REQUIRED"):
    why.append(f"smoke verdict {st} (integrity; outside the rule)")
if f["6_d8_gate"] in ("NO_HANDOFF", "NO_RECORDS"):
    why.append(f"D8 gate {f['6_d8_gate']} (outside the rule)")
if why:
    out = "UNDECIDABLE"
elif f["1_run_state"] != "COMPLETE":
    out = "INCOMPLETE"
else:
    c = f["4_counting_all"]
    ok = (st == "PASS" and rows and all(x.get("pass_") is True for x in rows)
          and c["n_pass"] == c["n_tours"] == 10 and c["n_fail"] == 0 and c["n_not_evaluated"] == 0
          and f["5_kill_resume_check"] == "PASS" and f["6_d8_gate"] == "PASS")
    out = "PASS" if ok else "FAIL"
# rows 7-9 do not decide the outcome (P-200 (1)); an unreadable row 7 means the RCA-trigger finding is unknown
# (freeze rehearsal 2026-12-19 W3): named here and in the STOP, the outcome is unchanged
unknown = [k for k in ("7_n_rca_required",) if isinstance(f[k], str) and f[k].startswith("UNREADABLE")]
res = {"source_report": src, "rule": "P-200 (1): PASS iff rows 1-6 hold (template A4); row 7 is a finding, not a failure",
       "fields": f, "mechanical_outcome": out, "undecidable_why": why, "findings_unknown": unknown,
       "status": "mechanical reading for the user's confirmation; not a decision"}
with open(dst, "x", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1)
PY
  fi
  $P -B -c "import json, sys; d = json.load(open(sys.argv[1], encoding='utf-8'))
for k, v in d['fields'].items(): print(f'  {k:24s} {v}')
print('mechanical P-200 (1) reading:', d['mechanical_outcome'], d['undecidable_why'] or '')" "$CHECK" || fail "cannot print $CHECK"
  MECH=$($P -B -c "import json, sys; print(json.load(open(sys.argv[1], encoding='utf-8'))['mechanical_outcome'])" "$CHECK")
  UNKNOWN=$($P -B -c "import json, sys; print(' '.join(json.load(open(sys.argv[1], encoding='utf-8')).get('findings_unknown', [])))" "$CHECK")
  UNKNOWN_TEXT=
  case " $UNKNOWN " in *" 7_n_rca_required "*)
    UNKNOWN_TEXT="FINDING UNKNOWN: row 7 (RCA-trigger carries, e_carry_slip) is UNREADABLE (section e error; e.g. the
git-ignored robot MJCF is absent). The P-200 (1) reading above does not depend on row 7, but the finding the user
must see (P-187 N-R3-2 A) is unknown: re-report under a new --name with the robot MJCF present before confirming.";;
  esac
  [ -z "$OUTCOME" ] && OUTCOME=$MECH
  [ "$MECH" = UNDECIDABLE ] && OUTCOME=
  stop p200 "PR2 verdict per P-200 (1)" <<EOF
Mechanical reading: $MECH (file $CHECK). The user confirms it (template A4 rows 1-8; B0 header).
  PASS        rows 1-6 hold          -> continue with --outcome PASS (B1)
  FAIL        COMPLETE, a row 2-6 fails -> continue with --outcome FAIL (B2: RCA; no third round, P-199 (2))
  INCOMPLETE  run state not COMPLETE -> continue with --outcome INCOMPLETE (B3: resume or abandonment, P-188 O-2)
  UNDECIDABLE outside the rule (integrity status, D8 NO_HANDOFF/NO_RECORDS, a section error): the user decides; this
              script refuses to continue (fix the tool and re-report under a new --name, or proceed by hand)
$UNKNOWN_TEXT
EOF
fi

# ---- derive (A5, A6, A8) -------------------------------------------------------------------------------------------
if run_from derive; then
  echo "== [derive] outcome $OUTCOME"
  if [ "$OUTCOME" = INCOMPLETE ]; then
    stop derive "resume or abandonment (P-188 O-2; template B3)" end <<EOF
PR2 is neither passed nor failed. The user chooses:
  * manual resume: PR2_RUNBOOK.md step 3 (run.py smoke through run_logged, only while no frozen path differs from
    $LAUNCH_COMMIT); afterwards start again from the top with a NEW report name: bash tools/post_pr2.sh --name ${NAME}_2
  * abandonment: whether it counts as a failed round 2 for P-199 (2) is not decided anywhere (template A4 ASSUMPTION).
EOF
  fi
  echo "-- A5 memory threshold (P-200 (2))"
  if [ -f "$MEMOUT" ]; then echo "$MEMOUT exists: kept"
  else $P -B experiments/E9_scored_g4/pr2_mem_threshold.py $RESULTS --logs $LOGS --out "$MEMOUT"; RC=$?
       [ "$RC" = 0 ] || echo "pr2_mem_threshold.py exit $RC (2 refused: e.g. not COMPLETE; 3 tool error): report it, do not guess a value"
  fi
  [ -f "$MEMOUT" ] && $P -B -c "import json, sys
m = json.load(open(sys.argv[1], encoding='utf-8'))['min_free_mem_gb']
a = json.load(open(sys.argv[2], encoding='utf-8'))['c_resources']['memory_rule_candidates_gb']['a']
print('min_free_mem_gb', m, '| D36 c_resources.memory_rule_candidates_gb.a', a, '| agree' if float(m) == float(a) else '| DISAGREE: look before going on')
print('scored_list SKELETON_CONFIG change needed:', 'no (2.0 stands; only the P-199 comment changes)' if float(m) == 2.0 else 'yes (scoring config change + DECISION_LOG row)')" "$MEMOUT" "$REPORT"
  echo "-- A6 selfcheck key (P-200 (3)): lowest-seed PR2 trial with a ledger line"
  selfcheck_key || echo "cannot read $RESULTS/LEDGER.txt"
  echo "-- A8 fill the rev-3 candidate (new files only)"
  if [ -f "$FILLED.md" ]; then echo "$FILLED.md exists: kept"
  else $P -B experiments/E9_scored_g4/fill_rev3_pilot.py "$REPORT" --out "$FILLED.md" --list-json "$FILLED.json"
       echo "fill_rev3_pilot.py exit $? (it refuses unless COMPLETE); FILL markers by hand (PR2_RUNBOOK.md step 5)"
  fi
fi

# ---- commit (STOP) -------------------------------------------------------------------------------------------------
run_from commit && stop commit "commit the PR2 records/logs/report and approve the PR2 DECISION_LOG row (A7)" <<EOF
PR2_RUNBOOK.md step 6: one commit, explicit git add list, logs force-added, "UNSCORED smoke", counts from A4.
With the report files, add this walk's two outputs (they are the record of the A4 reading and of A5):
  $CHECK
  $MEMOUT
The filled candidate ($FILLED.md / .json, A8) goes in a separate commit (PR2_RUNBOOK.md step 6).
The PR2 DECISION_LOG row (P-193 (e): every pilot reported) is worded by A and approved by U: outcome $OUTCOME,
the MEM value (A5, $MEMOUT), the selfcheck key (A6), RCA items, the launcher hang as a disclosed operational event.
This script does not commit and never edits docs/DECISION_LOG.md.
EOF

# ---- d3 (STOP) -----------------------------------------------------------------------------------------------------
if run_from d3; then
  if [ "$OUTCOME" = FAIL ]; then
    stop d3 "scope decision after the RCA (P-199 (2)); D-3 waits (O-8 (8) a)" <<EOF
PR2 FAILED: no third pilot round follows automatically (P-193 (e), P-199 (2)). The user approves the RCA scope
(template B2 #1) and, after the RCA, decides: stop G4 with a negative result / a new revision with a controller change
under the user's own exception / re-scope G4 (B2 #2). D-3 waits for that decision. The A9 merges are independent of
the outcome (B2 #3); D-3 (option B, P-201 (1): controller paths + allowed list, as committed) matters only if G4
continues.
EOF
  fi
  stop d3 "D-3 fault smoke tours (option B decided by P-201 (1); the user starts D-3)" <<EOF
Decided by P-201 (1): Option B, controller paths ($LAUNCH_COMMIT, the 41-entry tools/post_pilot_check.py
CONTROLLER_PATHS from tools/sim_import_graph.py) + the allowed list, as committed on g4-launcher-fix; D-3 runs AFTER
merge2 on the code to be frozen (P-199 (3)), before D45 stage 0 (P-201 (3)). Option A (all 82 frozen paths equal to
$LAUNCH_COMMIT, D-3 BEFORE merge2) is not used. Commands: runbook step 9 (compile_plans.sh then run_smoke.sh, one
MuJoCo job at a time). The user confirms the timing; D-3 is a machine job the user starts; this script never starts it.
EOF
fi

# ---- merge2 (STOP) -------------------------------------------------------------------------------------------------
run_from merge2 && stop merge2 "merge approval 2 (A9; POST_PR2_MERGE_PLAN.md section 9.6 steps 3-7)" <<EOF
Approve (U) and run in the main tree, one at a time, with the pure tests of merge plan section 9.6 after each:
  git -C $MAIN_GB merge --no-ff g4-freeze-prep     # 7 G4 frozen files: scoring/runner-docstring/tests
  git -C $MAIN_GB merge --no-ff g4-d45-inject
  git -C $MAIN_GB merge --no-ff g4-tour-gif
  git -C $MAIN_GB merge --no-ff g4-postpilot-prep
  git -C $MAIN_GB merge --no-ff g7-repro-guide
Not now: g6-offline-tools and g5-perception-kickoff are merged only after the G4 freeze (P-201 (3)), each after
asking its worker (they change the G4 freeze test grouping; merge plan 9.5 R2-2, R2-3).
Only after the run state is COMPLETE or PR2 is abandoned (A4).
EOF

# ---- postmerge (read-only checks) ----------------------------------------------------------------------------------
if run_from postmerge; then
  echo "== [postmerge] read-only checks after merge2"
  grep -q -- "--run-stopped" experiments/E9_scored_g4/verdict.py || die "verdict.py has no --run-stopped: g4-freeze-prep is not merged (merge2)"
  TMPF=$(mktemp)
  $P -B tools/freeze_groups.py list > "$TMPF"; RC=$?
  echo "freeze_groups.py list exit $RC (0 expected: no partition problem, no unknown env)"
  $P -B -c "import json, sys; d = json.load(open(sys.argv[1]))
print('groups:', {k: len(v) for k, v in d.get('groups', {}).items()}, '| unknown_env:', d.get('unknown_env'), '| partition_problems:', d.get('partition_problems'))" "$TMPF" 2> /dev/null
  rm -f "$TMPF"
  CP=$($P -B -c "import ast, sys
for n in ast.parse(open('tools/post_pilot_check.py', encoding='utf-8').read()).body:
    if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'CONTROLLER_PATHS' for t in n.targets):
        print(' '.join(ast.literal_eval(n.value))); break
else:
    sys.exit(1)") || die "cannot read CONTROLLER_PATHS from tools/post_pilot_check.py"
  ZD=$($G diff --name-only $LAUNCH_COMMIT HEAD -- $CP) || fail "git diff against $LAUNCH_COMMIT failed"
  echo "kept verdict.py --mode smoke re-judge of the PR2 records (runbook step 7 / 13): not here: after the freeze tests"
  echo "  (it writes $VERDICT_RUNS/, which the freeze REST test test_live_pr2_partial_read_only refuses; finding F2)"
  if [ -z "$ZD" ]; then echo "controller-path zero-diff against $LAUNCH_COMMIT: empty (runbook step 7; P-199 (2) holds)"
  else echo "controller paths differ from $LAUNCH_COMMIT (P-199 (2): this voids PR2; stop and tell the user):"; echo "$ZD"; exit 1
  fi
fi

# ---- d45, gif, freeze (STOP) ---------------------------------------------------------------------------------------
run_from d45 && stop d45 "D45 stage 0 (approved by P-201 (2); the user starts it; template A10, B1 #15)" <<EOF
Approved by P-201 (2): DESIGN section 9 items 1 (stage-0 machine time, ~5.5-6 h quiet / 13-14 h loaded incl. the
prefix check), 2 (inject.py wrapper), 6 (ground truth and falsifiers), 7 (the 20 stage-0 trials); items 3, 4, 5 are
NOT approved. After D-3 (P-201 (3)), with g4-d45-inject and g4-launcher-fix merged:
  experiments/D45_drop_injection/STAGE0_READINESS.md, then run_stage0.sh --approval P-201
in the user's own terminal, one MuJoCo job at a time, before the freeze (P-198). Still open for the user: what a
missed or late injected drop changes (P-198 states no consequence). This script never starts it.
EOF
run_from gif && stop gif "D50 tour GIF recording (template A10, B1 #16)" <<EOF
UNSCORED media, no new seed (D10 seed s28146): make_tour_gif.py record (~2.5-3 h, simulation), frames, encode
(experiments/D50_tour_gif/README.md). Publish to docs/media/ only if the re-run passes. User's go and machine time.
EOF
if run_from freeze; then
  # F2 (freeze rehearsal 2026-12-19): the freeze REST test test_live_pr2_partial_read_only asserts that the pilot folder
  # has no verdict_runs/; the kept re-judge writes it, so it must come after the freeze tests (existence check only)
  [ -e "$VERDICT_RUNS" ] && die "$VERDICT_RUNS exists: a verdict.py re-judge already wrote into the PR2 pilot folder, so
the freeze tests would fail (test_live_pr2_partial_read_only). The freeze tests run BEFORE the kept re-judge
(runbook step 13). Do not delete records: tell the user (move-aside or the snapshot-based test is a user decision)."
  SKEY=$(selfcheck_key 2> /dev/null | sed -n 's/^selfcheck key: //p')
  case "$SKEY" in ""|NONE*) SKEY="<key: no ledger line in $RESULTS/LEDGER.txt; see derive A6>";; esac
  stop freeze "G4 freeze (runbook step 13)" <<EOF
Revision 3 applied (fill from derive, FILL markers by hand), review rounds (step 12), O-1..O-9 and F1-F3 decided,
the freeze row in docs/DECISION_LOG.md (U), then, in this order, all at the freeze commit:
  1. freeze tests (dry run first: it must exit 0 with no [MISSING] precondition), selfcheck key from LEDGER.txt
     (P-200 (3); also exported by freeze_tests.sh once E3A is applied):
       bash tools/freeze_tests.sh --dry-run && \\
       G4_SELFCHECK_RESULTS=$RESULTS G4_SELFCHECK_KEY=$SKEY bash tools/freeze_tests.sh   (~3 h real simulation)
  2. only AFTER the freeze tests: the kept re-judge of the PR2 records (P-187 N-R3-6 a; it writes $VERDICT_RUNS/):
       \$P -B experiments/E9_scored_g4/verdict.py $RESULTS --mode smoke --trials $PR2/trials.json
Then the scored list and run_scored.sh (G4_SCORED_RUN_READINESS.md). This is the last step of this walk.
EOF
fi
exit 0; }
