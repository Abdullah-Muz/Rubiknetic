#!/usr/bin/env bash
# Tests of the finished trial state that apply_r4.sh made. WSL, one process after the other, no simulation step: MuJoCo cannot be imported in groups 1 and 3,
# group 2 has one test that imports it and blocks the building of models itself,
# and the gap check of group 4 makes every step an error. Not the freeze tests themselves (tools/freeze_tests.sh, 3 hours, real simulations).
#   bash test_r4.sh STATE prepare                      first: FROZEN = True and stand-ins for the scored list and the gap result, committed in STATE. The freeze commit has all three, and two tests failed only then
#   bash test_r4.sh STATE GROUP [pytest arguments]      GROUP: 1 judges and runner, 2 freeze tools, 3 reports, kits and texts, 4 gap check and fill program
# The robot's shapes (third_party_cad) and the magnet tables are not in the repository; where they are missing the tests that need them say so.
set -u
[ $# -ge 2 ] && [ -d "$1" ] || { sed -n '2,8p' "$0"; exit 2; }
cd "$1" || exit 2; G=$2; shift 2
PY=${RUBIKNETIC_PY:-$HOME/.venvs/rubiknetic/bin/python}; E9=experiments/E9_scored_g4
if [ "$G" = prepare ]; then
  grep -q '^FROZEN = True' $E9/run.py && { echo "is prepared"; exit 0; }
  sed -i 's/^FROZEN = False/FROZEN = True/' $E9/run.py; mkdir -p experiments/D64_scored_plan_checks/results
  for f in $E9/scored_trials.json experiments/D64_scored_plan_checks/results/scored_g4_gaps.json; do [ -e $f ] || echo '{"STAND-IN": "made by test_r4.sh, not a list and not a result", "trials": []}' > $f; done
  git -c user.name=trial -c user.email=trial@invalid add $E9/run.py $E9/scored_trials.json experiments/D64_scored_plan_checks/results/scored_g4_gaps.json
  git -c user.name=trial -c user.email=trial@invalid commit -q -m "STAND-IN: frozen, with a made-up scored list and gap result"; git log --oneline -1; exit 0
fi
grep -q '^FROZEN = True' $E9/run.py || { echo "first: bash test_r4.sh STATE prepare" >&2; exit 2; }
case $G in
  1) F="tests/test_g4_criteria.py tests/test_g4_scored_list.py tests/test_g4_verdict.py tests/test_g4_check_plans.py tests/test_scored_g4_runner.py tests/test_verify_g4.py tests/test_g4_plan_provenance.py
       tests/test_g4_opened_files.py tests/test_g4_round4.py tests/test_g4_fault_analysis.py tests/test_g4_handoff_pose.py tests/test_g4_judges_agree.py";;
  2) F="tests/test_freeze_groups.py tools/test_apply_freeze_patches.py tools/test_freeze_patch_03r.py tools/test_freeze_tests_dry_run.py tools/test_sim_import_graph.py tools/test_post_pilot_check.py tools/test_post_pr3.py tools/test_post_pr2.py tools/test_check_lost_tour_reruns.py $E9/test_run_scored.py";;
  3) F="experiments/D36_pilot_report/test_report.py experiments/D36_pilot_report/test_pr2_report.py experiments/D36_pilot_report/test_pr2_progress.py $E9/test_fill_rev3_pilot.py $E9/fault_smoke_d3/test_fault_smoke_d3.py
       $E9/patches/freeze_commit/test_fill_check.py $E9/patches/r4/test_prereg_text.py";;
  4) F="experiments/D64_scored_plan_checks/test_d64_plan_checks.py $E9/test_fill_scored_trials.py";;
  *) sed -n '2,8p' "$0"; exit 2;;
esac
export OMP_NUM_THREADS=1 PYTHONPATH=$PWD/src PYTHONDONTWRITEBYTECODE=1
if [ "$G" = 1 ] || [ "$G" = 3 ]; then
  B=$(mktemp -d); trap 'rm -rf "$B"' EXIT
  printf '%s\n' 'import sys' 'class _No:' '    def find_spec(self, name, path=None, target=None):' '        if name.split(".")[0] == "mujoco":' \
    '            raise ImportError("mujoco is blocked in this trial (test_r4.sh)")' 'sys.meta_path.insert(0, _No())' > "$B/sitecustomize.py"
  PYTHONPATH=$PYTHONPATH:$B
fi
# shellcheck disable=SC2086
nice -n 15 timeout "${TEST_R4_SECONDS:-510}" "$PY" -B -m pytest -p no:cacheprovider --disable-warnings $F "$@"
