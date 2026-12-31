#!/usr/bin/env bash
# The six test processes of tools/freeze_tests.sh on the trial state, with every environment gate on, but without a simulation step (nosim_plugin.py): each test that would simulate is counted by itself. WSL.
#   bash groups_r4.sh STATE LOGS list | GROUP [first-last]       GROUP: G1 G2 G3 REST PLANS OFFLINE; first-last: only these files of the group (1-20), if a whole group takes too long
#   bash groups_r4.sh STATE LOGS sum                             the counts of all groups run so far
# STATE must have been prepared (test_r4.sh STATE prepare): FROZEN = True and stand-ins for the scored list and the gap result.
set -u
[ $# -ge 3 ] && [ -d "$1" ] || { sed -n '2,6p' "$0"; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd); mkdir -p "$2"; L=$(cd "$2" && pwd); cd "$1" || exit 2; G=$3; R=${4:-}
PY=${RUBIKNETIC_PY:-$HOME/.venvs/rubiknetic/bin/python}
grep -q '^FROZEN = True' experiments/E9_scored_g4/run.py || { echo "not prepared: test_r4.sh STATE prepare"; exit 2; }
export OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 G2_REQUIRE_SCENE=1 G3_SLOW=1 RUBIKNETIC_SLOW=1 RUBIKNETIC_VERIFY_G2=1 G4_SELFCHECK_REAL_SIM=1
export G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r4/run/results
G4_SELFCHECK_KEY=$("$PY" -B tools/freeze_groups.py selfcheck-key $G4_SELFCHECK_RESULTS) || exit 2; export G4_SELFCHECK_KEY
if [ "$G" = list ]; then "$PY" -B tools/freeze_groups.py list; exit $?; fi
if [ "$G" = sum ]; then "$PY" -B "$HERE/groups_sum.py" "$L"; exit $?; fi
mapfile -t F < <("$PY" -B -c 'import json,sys; sys.path.insert(0,"tools"); import freeze_groups as g; print("\n".join(g.groups()[sys.argv[1]]))' "$G")
[ -n "$R" ] && F=("${F[@]:$((${R%-*} - 1)):$((${R#*-} - ${R%-*} + 1))}")
B=$(mktemp -d); trap 'rm -rf "$B"' EXIT; cp "$HERE/nosim_plugin.py" "$B/sitecustomize.py"; cp "$HERE/nosim_plugin.py" "$B/nosim_plugin.py"
export NOSIM_MARK=$B/mark PYTHONPATH=$PWD/src:$B; : > "$NOSIM_MARK"
echo "group $G${R:+ files $R}: ${#F[@]} files"
nice -n 15 timeout "${GROUPS_R4_SECONDS:-530}" "$PY" -B -m pytest -p no:cacheprovider -p nosim_plugin -o addopts="" -q -rsfE --junitxml="$L/junit_$G${R:+_$R}.xml" "${F[@]}" > "$L/pytest_$G${R:+_$R}.txt" 2>&1
echo "exit $?"; tail -n 1 "$L/pytest_$G${R:+_$R}.txt"
