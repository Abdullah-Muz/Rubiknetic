#!/usr/bin/env bash
# Tries the whole order in a clone of its own; changes nothing in the source repository. Git only, no Python, no MuJoCo.
#   bash try_order.sh SOURCE EMPTY_TARGET [ROUND4_BRANCH]
# SOURCE: a checkout with the remote branches fetched. TARGET must not exist. The drafts are taken from the folder of this script.
# With ROUND4_BRANCH that branch is merged too: this shows which patches have to be made again then (README, "Round 4").
# Exit codes: 0 every step fits; 1 a merge or patch does not; 2 wrong call.
set -u
[ $# -ge 2 ] && [ -d "$1" ] && [ ! -e "$2" ] || { sed -n '2,7p' "$0"; exit 2; }
SRC=$(cd "$1" && pwd); T=$2; R4=${3:-}; DRAFTS=$(cd "$(dirname "$0")" && pwd); P=experiments/E9_scored_g4/patches; BAD=0
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
git clone -q --shared --no-checkout "$SRC" "$T" 2>/dev/null || exit 2
g() { git -C "$T" -c core.autocrlf=false -c user.name=trial -c user.email=trial@invalid "$@"; }
g config core.autocrlf false
echo "1. main and the waiting branches"
cur=$(git -C "$SRC" rev-parse origin/main); echo "   start: main ${cur:0:8}"
for b in g4-freeze-prep g4-d45-inject g4-tour-gif g4-postpilot-prep g4-freeze-r3 g4-plan-gap-check $R4; do
  h=$(git -C "$SRC" rev-parse "origin/$b") || exit 2
  if ! out=$(g merge-tree --write-tree --name-only "$cur" "$h"); then echo "   CONFLICT $b: $(echo "$out" | sed -n '2,/^$/p' | tr '\n' ' ')"; BAD=1; fi
  cur=$(g commit-tree "$(echo "$out" | head -1)" -p "$cur" -p "$h" -m "trial: $b"); echo "   merged $b ${h:0:8}"
done
g sparse-checkout set --no-cone '/experiments/E9_scored_g4/*' '!/experiments/E9_scored_g4/pilot_*/run/' '!/experiments/E9_scored_g4/pilot_*/dryrun/' '/experiments/D36_pilot_report/*.py' '/tests/*' '/tools/*' '/docs/*.md'
g checkout -q --detach "$cur"
fit() { if g apply --index "$1" 2> "$T/.git/why"; then echo "   ok    $(basename "$1")"; else echo "   FAILS $(basename "$1"): $(sed -n 1p "$T/.git/why")"; BAD=1; fi; }
own() { for p in "$@"; do fit "$DRAFTS/$p.patch"; done; }
reg() { for p in "$@"; do g show "HEAD:$P/$p.patch" > "$T/.git/${p##*/}.patch"; fit "$T/.git/${p##*/}.patch"; done; }
echo "2. with these merges"; own A0_env_name_with_d64
reg R3_apply_freeze_patches R3B_apply_freeze_patches_01R P206_release_09_from_awaiting_review scored_c1/SC1_01_fill_scored_trials_c1 E4A_allowed_tag_sg10_runbook_launcherfix E7A_runbook_step14_launcher_launcherfix
echo "3. after the D-3 fault tours and D45, before the scored plans are compiled"
own A1_scored_list A2_fill A3_provenance A4_verdict_sentence
echo "4. freeze commit: the registered series"
reg 01R_appendix_B_recommended_set_variant_b 02_appendix_C_tests 03R_selfcheck_defaults_ledger 04_reason_mapping_A_criteria 05_reason_mapping_B_section_order 06_reason_mapping_C_verify_g4 07_SR5_carry_crosscheck 08_F2b_snapshot_live_pr2_test 09_reason_mapping_D
reg scored_c1/SC1_02_verify_g4_hold_scope freeze_commit/FC1_test_g4_verdict_frozen_flag freeze_commit/FC4A_cap_report_and_continue_120
echo "5. freeze commit: in place of FC2, FC3 and the text edit P16"
own B1_frozen_paths B2_FC2_new B3_FC3_new B4_d3_pin_new B5_freeze_tests_plans_group
echo "6. pre-registration text (review branch)"
reg freeze_commit/RW4A_prereg_cap_report_and_continue_120 freeze_commit/RW7_prereg_crash_rules_1_to_4 freeze_commit/RW8_prereg_limitation_18_stored_state
L=$(sed -n '/^FROZEN_PATHS = \[/,/^\]/p' "$T/experiments/E9_scored_g4/run.py" | sed 's/ #.*//; s/^    #.*//' | grep -o '"[^"]*"' | tr -d '"')
echo "frozen paths: $(echo "$L" | wc -l), checksum $(printf '%s' "$L" | sha256sum | cut -c1-64)"
g commit -q -m "trial: finished state"; echo "$([ $BAD = 0 ] && echo 'EVERY STEP FITS' || echo 'SOME STEPS DO NOT FIT'); state in $(g rev-parse --short HEAD) of the trial clone"
exit $BAD
