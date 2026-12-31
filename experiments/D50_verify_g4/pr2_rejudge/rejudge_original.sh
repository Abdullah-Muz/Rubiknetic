set -euo pipefail
P=/home/fwdev/.venvs/rubiknetic/bin/python
cd /mnt/c/Users/abdul/AppData/Local/Temp/claude/s/680424942973/scratchpad
[ "$(pwd)" = /mnt/c/Users/abdul/AppData/Local/Temp/claude/s/680424942973/scratchpad ] || exit 1
export OMP_NUM_THREADS=1
R=/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2
$P -B /mnt/c/dev/Rubiknetic_wt_g7_repro/tools/g4_criteria_dump.py --repo /mnt/c/dev/Rubiknetic --results $R/run/results > pr2_criteria_dump.json
echo "dump bytes: $(wc -c < pr2_criteria_dump.json)"
set +e
$P -B /mnt/c/dev/Rubiknetic_wt_g7_repro/tools/verify_g4.py --repo /mnt/c/dev/Rubiknetic --results $R/run/results --trials $R/trials.json --compare pr2_criteria_dump.json --skip-git-check 2>&1 | tail -30
echo "verify exit ${PIPESTATUS[0]}"
