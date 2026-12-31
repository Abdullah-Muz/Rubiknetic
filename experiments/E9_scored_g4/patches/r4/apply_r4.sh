#!/usr/bin/env bash
# Tries the whole freeze of round 4 in a clone of its own. Git only: no Python, no MuJoCo, no test, no push; nothing in the source changes.
#   [MORE='name:commit ...'] [YES='Y2 ...'] [NO='FC4A RW4A RW7'] bash apply_r4.sh SOURCE EMPTY_TARGET [BASE] [THIS_BRANCH]
# SOURCE: a checkout with all remote branches fetched. TARGET must not exist. BASE: the state of main (default origin/main). THIS_BRANCH: where the round 4 files are
# taken from (default origin/g4-freeze-r4). MORE: further branches to merge, to see whether they fit (for example MORE=some-branch:1a2b3c4d). YES: patches of after_yes/. Default: all of them. The user has said
# yes to the rules behind Y2 to Y6 (P-300, 2026-12-30); Y7 to Y11 were written after that, so that the programs do what he read; read twice (REVIEW_R4.md). YES= (empty) applies
# none. NO: leaves out FC4A and RW4A (the cap of 120 hours; both or neither) or RW7 (rules for interruptions); P-300 says yes to all three. Order and reasons: APPLY_ORDER_R4.md. Tests of the result: test_r4.sh (WSL).
# If BASE holds steps 2 and 3 of FREEZE_PROCEDURE_R4.md already, they are left out here. Otherwise two things are STAND-INS and exist in the target only: the log row that names the checksum of the measuring programs, and the release of the four remade
# series patches from "awaiting review". Both are commits of their own there, with STAND-IN in the message.
# Exit codes: 0 every step fits; 1 a merge, checksum or patch does not; 2 wrong call.
set -u
[ $# -ge 2 ] && [ -d "$1" ] && [ ! -e "$2" ] || { sed -n '2,12p' "$0"; exit 2; }
for x in ${NO:-}; do case $x in FC4A|RW4A|RW7) ;; *) echo "NO knows FC4A, RW4A and RW7, not $x" >&2; exit 2;; esac; done
YES=${YES-Y2 Y3a Y3b Y3d Y6 Y7 Y8 Y9 Y10 Y11}
for x in $YES; do case $x in Y2|Y3a|Y3b|Y3d|Y6|Y7|Y8|Y9|Y10|Y11) ;; *) echo "YES knows Y2, Y3a, Y3b, Y3d and Y6 to Y11, not $x" >&2; exit 2;; esac; done
without() { case " ${NO:-} " in *" $1 "*) return 0;; *) return 1;; esac; }
[ "$(without FC4A; echo $?)" = "$(without RW4A; echo $?)" ] || { echo "FC4A (program) and RW4A (text) say the same rule: both or neither" >&2; exit 2; }
SRC=$(cd "$1" && pwd); BASE=${3:-origin/main}; ME=${4:-origin/g4-freeze-r4}; KEY=PR4/s28173; ROW=P-9001
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
git clone -q --shared --no-checkout "$SRC" "$2" 2> /dev/null || exit 2
T=$(cd "$2" && pwd); E9=experiments/E9_scored_g4; P=$E9/patches; D=experiments/D64_scored_plan_checks/patch_drafts; BAD=0
g() { git -C "$T" -c core.autocrlf=false -c user.name=trial -c user.email=trial@invalid "$@"; }
sg() { git -C "$SRC" "$@"; }
g config core.autocrlf false; g config remote.origin.pushurl DISABLED
no() { echo "   FAILS $*"; BAD=1; }

MINE=experiments/E9_scored_g4/fault_smoke_d3/README.md
echo "1. main and the waiting branches"
cur=$(sg rev-parse --verify -q "$BASE^{commit}") || exit 2; echo "   start: ${cur:0:8} $(sg log -1 --format=%s "$cur" | cut -c1-90)"
while read -r b pin; do
  [ -n "$b" ] || continue
  h=$(sg rev-parse --verify -q "$pin^{commit}") || { no "$b: commit $pin is not in the source"; continue; }
  [ "$b" = - ] || [ "$(sg rev-parse -q --verify "origin/$b")" = "$h" ] || echo "   note: origin/$b has moved on; used is the commit tried here, ${h:0:8}"
  if sg merge-base --is-ancestor "$h" "$cur" 2> /dev/null; then echo "   already in: $b ${h:0:8}"; continue; fi
  tree=; if ! out=$(g merge-tree --write-tree --name-only "$cur" "$h"); then
    what=$(echo "$out" | sed -n '2,/^$/p' | tr -d ' ' | grep .)
    if [ "$what" = "$MINE" ]; then                          # known: D-3's page was written new for round 4; main's version stands
      tree=$(export GIT_INDEX_FILE="$T/.git/merge_index"; g read-tree "$(echo "$out" | head -1)" && g update-index --cacheinfo "100644,$(g rev-parse "$cur:$MINE"),$MINE" && g write-tree); rm -f "$T/.git/merge_index"
      echo "   known conflict with $b, main's version taken: $MINE"
    else no "conflict with $b: $what"; fi
  fi
  cur=$(g commit-tree "${tree:-$(echo "$out" | head -1)}" -p "$cur" -p "$h" -m "trial: merge $b"); echo "   merged $b ${h:0:8}"
done <<LIST
g4-freeze-prep 0f0258a4
g4-tour-gif e67d2a63
g4-postpilot-prep 3c04385f
g4-freeze-r3 acacdb5f
- $(sg rev-parse --verify -q "$ME^{commit}")
$(for m in ${MORE:-}; do echo "${m%%:*} ${m##*:}"; done)
LIST
g checkout -q --detach "$cur" || exit 2

# every patch is taken from the merged state and must have the checksum of SHA256SUMS
sum() { sha256sum "$1" | cut -d' ' -f1; }
fit() { # path of the patch
  local want; want=$(awk -v f="$1" '$2 == f {print $1}' "$T/$P/r4/SHA256SUMS")
  [ -n "$want" ] && [ "$(sum "$T/$1")" = "$want" ] || { no "$1: checksum $(sum "$T/$1" 2> /dev/null) is not the listed ${want:-(none)}"; return; }
  if g apply --index "$T/$1" 2> "$T/.git/why"; then echo "   ok    $1"; else no "$1: $(grep -v '^warning' "$T/.git/why" | head -1)"; fi; }
# a patch that g4-freeze-steps23 has taken forward: not applied a second time
once() { if g apply -R --check "$T/$1" 2> /dev/null; then echo "   already in: $1"; else fit "$1"; fi; }
unless() { if without "$1"; then echo "   left out: $1"; else fit "$2"; fi; }
keep() { g commit -q -m "trial: $1"; }
yes() { case " $YES " in *" $1 "*) fit $P/r4/after_yes/$1_$2.patch;; *) echo "   left out: $1 $2";; esac; }

# steps 2 and 3 of FREEZE_PROCEDURE_R4.md may stand in BASE already, as real commits with the real row: then they are not done again
PIN_OF() { sed -n 's/^GAP_PROGRAMS = {"sha256": "\([0-9a-f]*\)".*/\1/p' "$T/$E9/scored_list.py"; }
if grep -q "^AWAITING_REVIEW_REAL=''" "$T/tools/apply_freeze_patches.sh" 2> /dev/null && grep -q '^GAP_PROGRAMS = .*"row": "P-[0-9]*"' "$T/$E9/scored_list.py"; then
  PIN=$(PIN_OF); echo "2. and 3. are in the start already: tools, release of the four remade patches, plans that touch or are out of reach; $(sed -n 's/^GAP_PROGRAMS = .*"row": "\(P-[0-9]*\)".*/row \1/p' "$T/$E9/scored_list.py")"
else
echo "2. tools and texts, with the merges"
fit $P/R3_apply_freeze_patches.patch; fit $P/R3B_apply_freeze_patches_01R.patch; fit $P/P206_release_09_from_awaiting_review.patch; fit $P/R4_apply_freeze_patches.patch
fit $P/scored_c1/SC1_01_fill_scored_trials_c1.patch; fit $P/E4A_allowed_tag_sg10_runbook_launcherfix.patch; fit $P/E7A_runbook_step14_launcher_launcherfix.patch; keep "step 2"

echo "3. before the scored plans are compiled: the rule for touching plans, with arm A's turned targets"
fit $P/r4/A1R4_scored_list.patch; fit $P/r4/A2R4_fill.patch; fit $P/r4/A3R4_provenance.patch; fit $D/A4_verdict_sentence.patch; yes Y2 target_out_of_reach; keep "step 3"
PIN=$(PIN_OF)
sed -i "s/⟦FILL: gap programs row⟧/$ROW/" "$T/$E9/scored_list.py"
[ -z "$(tail -c1 "$T/docs/DECISION_LOG.md")" ] || echo >> "$T/docs/DECISION_LOG.md"
echo "| $ROW | STAND-IN of the trial, not a row of the log: checksum of the measuring programs $PIN | STAND-IN |" >> "$T/docs/DECISION_LOG.md"
g add -u; keep "STAND-IN: log row $ROW for the measuring programs"; echo "   stand-in: log row $ROW names ${PIN:0:12}..."
fi

echo "4. freeze commit: the registered series, by its own tool"
if (cd "$T" && bash tools/apply_freeze_patches.sh --check --selfcheck-key $KEY) > "$T/.git/series" 2>&1; then grep -E 'check OK|AWAITING' "$T/.git/series" | sed 's/^/   /'; else no "series: $(grep -A3 REFUSED "$T/.git/series" | tr '\n' ' ' | cut -c1-300)"; fi
if ! grep -q "^AWAITING_REVIEW_REAL=''" "$T/tools/apply_freeze_patches.sh"; then
if (cd "$T" && bash tools/apply_freeze_patches.sh --selfcheck-key $KEY) > /dev/null 2>&1; then no "the tool applied patches that wait for review"; else echo "   the tool refuses to apply before the review, as it should"; fi
sed -i "s/^AWAITING_REVIEW_REAL='[^']*'/AWAITING_REVIEW_REAL=''/" "$T/tools/apply_freeze_patches.sh"; g add -u; keep "STAND-IN: the four remade patches taken as reviewed"
fi
if (cd "$T" && bash tools/apply_freeze_patches.sh --selfcheck-key $KEY) > "$T/.git/series" 2>&1; then echo "   $(grep -c '^applied' "$T/.git/series") patches applied"; else no "series, for real: $(grep -A3 -E 'REFUSED|FAILED' "$T/.git/series" | tr '\n' ' ' | cut -c1-300)"; fi
fit $P/r4/S1R4_round4_test_reason.patch; fit $P/scored_c1/SC1_02_verify_g4_hold_scope.patch; fit $P/freeze_commit/FC1_test_g4_verdict_frozen_flag.patch; unless FC4A $P/freeze_commit/FC4A_cap_report_and_continue_120.patch

echo "5. freeze commit: frozen list, its tests, the fifth test process"
fit $D/B1_frozen_paths.patch; once $P/r4/B2R4_FC2.patch; fit $P/r4/B3R4_FC3.patch; fit $P/r4/B5R4_freeze_tests_plans_group.patch; fit $P/r4/C1R4_fill_check.patch; fit $P/r4/E1R4_same_environment.patch
yes Y3a program_error_not_passed; yes Y3b parting_never_seen_fails; yes Y3d second_judge_frozen; yes Y6 failed_by_rule
yes Y7 verdict_rule_6; yes Y8 launcher_rule_6; yes Y9 cut_last_line; yes Y10 no_exception_at_120_hours; yes Y11 reruns_mended; keep "steps 4 and 5"

echo "6. pre-registration text (review branch)"
unless RW4A $P/freeze_commit/RW4A_prereg_cap_report_and_continue_120.patch; unless RW7 $P/freeze_commit/RW7_prereg_crash_rules_1_to_4.patch; fit $P/freeze_commit/RW8_prereg_limitation_18_stored_state.patch; yes Y10 candidate_120_hours; keep "step 6"

L=$(sed -n '/^FROZEN_PATHS = \[/,/^\]/p' "$T/$E9/run.py" | sed 's/ #.*//; s/^    #.*//' | grep -o '"[^"]*"' | tr -d '"')
echo "frozen paths: $(echo "$L" | wc -l | tr -d ' '), checksum $(printf '%s' "$L" | sha256sum | cut -c1-64)"
echo "measuring programs: $PIN"
echo "places still to fill in code: $(cd "$T" && git grep -c '⟦' -- $E9/run.py $E9/verdict.py $E9/criteria.py $E9/scored_list.py $E9/plan_provenance.py | tr '\n' ' ')"
echo "checksums of the applied patches ($(wc -l < "$T/$P/r4/SHA256SUMS" | tr -d ' ')): $P/r4/SHA256SUMS, $(sum "$T/$P/r4/SHA256SUMS")"
echo "tree of the finished state: $(g rev-parse 'HEAD^{tree}')"
[ $BAD = 0 ] && echo "EVERY STEP FITS" || echo "SOME STEPS DO NOT FIT"
exit $BAD
