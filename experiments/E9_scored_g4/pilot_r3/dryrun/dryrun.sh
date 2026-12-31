#!/bin/bash
# PR3 kit dry run on FAKE records (REHEARSAL ONLY; nothing here is a G4 result or a simulation).
# Proves the round-3 kit end to end in a THROWAWAY CLONE: the before-launch merges, patch B01 (applied in the clone
# only, without the two files the kit supersedes), synthetic plans instead of the compile, prepare.sh (plan gate,
# trial list, runner dry run), run_pilot.sh through the deliberate stop and the scripted resume with a stand-in
# executor (run.py's own main(); standin.py builds criteria-format records), then tools/post_pr3.sh on both outcomes
# (PASS: to the freeze STOP, after the merge-2 branches, the R3 apply-script patch and 03R in the clone; FAIL: to the
# scope STOP) and the freeze-series check with 03R. Every Python process runs with the no-model guard (guard/):
# building a MuJoCo model or renderer raises and is logged.
# Run in WSL (one job; nothing else from this kit running):
#   bash experiments/E9_scored_g4/pilot_r3/dryrun/dryrun.sh <new scratch folder> [KIT_REF]
# KIT_REF (default g4-round3-kit) is a branch of /mnt/c/dev/Rubiknetic. The scratch folder must not exist (or be
# empty) and must not be inside the real repository; the clone's push URL is DISABLED; delete the folder afterwards.
# Exit 0: every step gave the expected exit code; 1 otherwise (the summary names the step).
set -uo pipefail
SRC=/mnt/c/dev/Rubiknetic
S=${1:?usage: dryrun.sh <new scratch folder> [KIT_REF]}
KIT=${2:-g4-round3-kit}
PY=/home/fwdev/.venvs/rubiknetic/bin/python
case "$(readlink -f "$S")/" in "$(readlink -f $SRC)"/*) echo "REFUSED: $S is inside the real repository" >&2; exit 2;; esac
[ ! -e "$S" ] || [ -z "$(ls -A "$S")" ] || { echo "REFUSED: $S exists and is not empty" >&2; exit 2; }
mkdir -p "$S" || exit 2
M=$S/mr
LOG=$S/dryrun_summary.txt
: > "$LOG"
G() { git -C "$M" "$@"; }
note() { echo "== $*" | tee -a "$LOG"; }
FAILS=0
expect() {  # expect CODE LABEL CMD...  (runs CMD, output to $S/out_<LABEL>.txt)
  local want=$1 label=$2; shift 2
  "$@" > "$S/out_$label.txt" 2>&1; local rc=$?
  if [ "$rc" = "$want" ]; then echo "OK    $label: exit $rc" | tee -a "$LOG"
  else echo "WRONG $label: exit $rc, expected $want (see $S/out_$label.txt)" | tee -a "$LOG"; FAILS=$((FAILS + 1)); fi
  return 0
}
grepq() {  # grepq LABEL PATTERN: the step's output contains PATTERN
  if grep -q -- "$2" "$S/out_$1.txt"; then echo "OK    $1 says: $2" | tee -a "$LOG"
  else echo "WRONG $1 does not say: $2" | tee -a "$LOG"; FAILS=$((FAILS + 1)); fi
}

note "1. throwaway clone of $SRC (push disabled) and the before-launch merges"
git clone -q -c core.autocrlf=false --no-checkout "$SRC" "$M" || exit 1
G remote set-url --push origin DISABLED
G config core.autocrlf false; G config user.name rehearsal; G config user.email rehearsal@example.invalid
G checkout -q -b pr3dry origin/main || exit 1
echo "main $(G rev-parse --short HEAD)" | tee -a "$LOG"
for b in g4-launcher-fix g4-pr2-report; do G merge -q --no-ff --no-edit origin/$b || exit 1; echo "merged $b $(G rev-parse --short origin/$b)" | tee -a "$LOG"; done
G show origin/g4-postpilot-prep:experiments/E9_scored_g4/patches/p200_4_extra_rest.patch > "$S/p200.patch"
G apply --index "$S/p200.patch" && G commit -q -m "REHEARSAL: P-200 (4) EXTRA_REST" || exit 1
for b in g7-repro-guide g7-verify-fixes "$KIT"; do G merge -q --no-ff --no-edit origin/$b || exit 1; echo "merged $b $(G rev-parse --short origin/$b)" | tee -a "$LOG"; done
B01=$M/experiments/D56_g4_round3/patches/B01_c1_only_scoring_v2.patch      # v2 (review m1/m2) when KIT_REF has it
[ -f "$B01" ] || B01=$M/experiments/D56_g4_round3/patches/B01_c1_only_scoring.patch
echo "B01 $(basename "$B01") sha256 $(sha256sum "$B01" | cut -c1-64)" | tee -a "$LOG"
expect 0 b01_apply G apply --index --exclude=experiments/E9_scored_g4/pilot_r3/make_trials.py \
  --exclude=tests/test_g4_pilot_r3_trials.py "$B01"
G commit -q -m "REHEARSAL: B01 (variant B scoring) without the two files the kit supersedes" || exit 1
mkdir -p "$M/third_party_cad/robot/generated"                      # git-ignored inputs of run.artifacts()
echo '<mujoco model="SYNTHETIC placeholder (PR3 kit dry run)"/>' > "$M/third_party_cad/robot/generated/xarm7_g2_1305+.xml"
echo '{"synthetic": true}' > "$M/third_party_cad/robot/generated/xarm7_g2_1305+_gripper_calibration.json"
DR=$M/experiments/E9_scored_g4/pilot_r3/dryrun
export PR3_GUARD_LOG=$S/guard.log PR3_REAL_PY=$PY
: > "$PR3_GUARD_LOG"
FP=$DR/fakepy.sh FPS=$DR/fakeps.sh
chmod +x "$FP" "$FPS"

note "2. SYNTHETIC plans (stand in for compile_plans.sh, which is not run), prepare.sh, commit"
(cd "$M" && "$FP" -B experiments/E9_scored_g4/pilot_r3/dryrun/make_fake_plans.py experiments/D28_g4_planner/results/compiled/pilot_r3) > "$S/out_fake_plans.txt" 2>&1 || { echo "fake plans failed" | tee -a "$LOG"; exit 1; }
echo "SYNTHETIC" > "$M/experiments/E9_scored_g4/pilot_r3/compiler_commit.txt"
expect 0 prepare env PR3_TEST=1 PR3_REPO="$M" PR3_P="$FP" bash "$M/experiments/E9_scored_g4/pilot_r3/prepare.sh"
grepq prepare "PR3: 10 trials (holds \['c1'\])"
expect 2 prepare_again env PR3_TEST=1 PR3_REPO="$M" PR3_P="$FP" bash "$M/experiments/E9_scored_g4/pilot_r3/prepare.sh"
G add experiments/E9_scored_g4/pilot_r3/trials.json experiments/E9_scored_g4/pilot_r3/plan_check.json \
  experiments/E9_scored_g4/pilot_r3/compiler_commit.txt experiments/D28_g4_planner/results/compiled/pilot_r3
G commit -q -m "REHEARSAL: synthetic PR3 plans and trial list" || exit 1
G update-index -q --refresh
L=(env PR3_TEST=1 PR3_REPO="$M" PR3_P="$FP" PR3_PS="$FPS")
PP=(env POST_PR3_TEST=1 PP_REPO="$M" PP_P="$FP" PP_PS="$FPS")
PILOT=$M/experiments/E9_scored_g4/pilot_r3

note "3. refusals before launch"
expect 2 launch_busy env PR3_TEST=1 PR3_REPO="$M" PR3_P="$FP" PR3_PS="printf %s\n PID 4242 1 /usr/bin/python3 experiments/D51_pr2_rca/replay_pr2.py" bash "$PILOT/run_pilot.sh"
grepq launch_busy "another MuJoCo job is running"
expect 2 launch_lowmem env PR3_TEST=1 PR3_REPO="$M" PR3_P="$FP" PR3_PS="$FPS" PR3_LAUNCH_MIN_FREE_GB=100000 PR3_MEM_POLL_S=1 PR3_MEM_WAIT_MAX_S=2 bash "$PILOT/run_pilot.sh"
grepq launch_lowmem "nothing started"
[ ! -e "$PILOT/logs/HEAD_at_launch.txt" ] && echo "OK    no launch record after the refusals" | tee -a "$LOG" || { echo "WRONG launch record written by a refusal" | tee -a "$LOG"; FAILS=$((FAILS + 1)); }

note "4. PASS variant: run_pilot.sh (start 1 deliberate stop, start 2 resume), stand-in executor"
expect 0 launch_pass "${L[@]}" bash "$PILOT/run_pilot.sh"
grepq launch_pass "start1 exit 3"
grepq launch_pass "start2 exit 0"
grepq launch_pass "PILOT_DONE written"
expect 2 launch_again "${L[@]}" bash "$PILOT/run_pilot.sh"
grepq launch_again "this pilot has ended"

note "5. PASS variant: post_pr3.sh"
expect 10 post_pass_reading "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_pass
grepq post_pass_reading "independent re-judge: AGREE"
grepq post_pass_reading "mechanical PR3 reading: PASS"
expect 2 post_pass_wrong_outcome "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_pass --from derive --outcome FAIL
expect 2 post_pass_scope "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_pass --from scope --outcome PASS
expect 10 post_pass_derive "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_pass --from derive --outcome PASS
grepq post_pass_derive "selfcheck key: PR3/s28163"
grepq post_pass_derive "STOP \[commit\]"
expect 10 post_pass_merge2 "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_pass --from merge2 --outcome PASS
mkdir -p "$S/pass_variant"
mv "$PILOT/run" "$PILOT/logs" "$S/pass_variant/" || exit 1

note "6. FAIL variant: s28167 core rotation 2.263 deg, s28170 SAFE_STOP A2/I1"
expect 0 launch_fail env PR3_STANDIN_FAIL="28167:core_rot,28170:safe_stop" "${L[@]}" bash "$PILOT/run_pilot.sh"
expect 10 post_fail_reading "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_fail
grepq post_fail_reading "mechanical PR3 reading: FAIL"
grepq post_fail_reading "PR3/s28167"
grepq post_fail_reading "PR3/s28170"
expect 2 post_fail_merge2 "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_fail --from merge2 --outcome FAIL
expect 10 post_fail_derive "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_fail --from derive --outcome FAIL
expect 10 post_fail_scope "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_fail --from scope --outcome FAIL
grepq post_fail_scope "no fourth round"
grepq post_fail_scope "The walk ends here"
mkdir -p "$S/fail_variant"
mv "$PILOT/run" "$PILOT/logs" "$S/fail_variant/" && mv "$S/pass_variant/run" "$S/pass_variant/logs" "$PILOT/" || exit 1

note "7. PASS variant after merge 2: postmerge, d3 STOP, freeze STOP, the series with 03R"
for b in g4-freeze-prep g4-d45-inject g4-tour-gif g4-postpilot-prep; do G merge -q --no-ff --no-edit origin/$b || exit 1; echo "merged $b $(G rev-parse --short origin/$b)" | tee -a "$LOG"; done
expect 0 r3_patch G apply --index "$M/experiments/E9_scored_g4/patches/R3_apply_freeze_patches.patch"
G commit -q -m "REHEARSAL: R3 apply-script patch" || exit 1
G update-index -q --refresh
expect 10 post_pass_postmerge "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_pass --from postmerge --outcome PASS
grepq post_pass_postmerge "controller-path zero-diff against the PR3 launch commit"
grepq post_pass_postmerge "STOP \[d3\]"
expect 10 post_pass_freeze "${PP[@]}" bash "$M/tools/post_pr3.sh" --name pr3_dry_pass --from freeze --outcome PASS
grepq post_pass_freeze "apply_freeze_patches.sh --check --selfcheck-key PR3/s28163"
expect 0 series_check bash -c "cd '$M' && bash tools/apply_freeze_patches.sh --check --selfcheck-key PR3/s28163"
expect 2 series_key_form bash -c "cd '$M' && bash tools/apply_freeze_patches.sh --check --selfcheck-key R3/s28163"

note "8. guard log (blocked MuJoCo model builds; expected only from report sections that build a model)"
sort "$PR3_GUARD_LOG" | sed 's/ pid [0-9]*//' | sort | uniq -c | tee -a "$LOG"
note "RESULT: $([ $FAILS = 0 ] && echo "all steps as expected" || echo "$FAILS step(s) not as expected")"
[ $FAILS = 0 ]
