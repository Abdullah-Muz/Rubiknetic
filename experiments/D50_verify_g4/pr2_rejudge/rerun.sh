# Re-run of the PR2 re-judge (rejudge_original.sh, 2026-12-20 06:22 UTC) with verify_g4's stdout kept.
# Records-only: no MuJoCo simulation, compile or render; reads the committed PR2 records in the main working tree.
# Writes only into this folder. Run in WSL Ubuntu-24.04: bash <this file>
set -euo pipefail
P=/home/fwdev/.venvs/rubiknetic/bin/python
D=/mnt/c/dev/Rubiknetic_wt_g7_repro/experiments/D50_verify_g4/pr2_rejudge
cd "$D"
[ "$(pwd)" = "$D" ] || exit 1
export OMP_NUM_THREADS=1
R=/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2
date -u +%Y-%m-%dT%H:%M:%SZ > rerun_utc.txt
git -C /mnt/c/dev/Rubiknetic log -1 --format='main tree HEAD %H' >> rerun_utc.txt
$P -B /mnt/c/dev/Rubiknetic_wt_g7_repro/tools/g4_criteria_dump.py --repo /mnt/c/dev/Rubiknetic --results $R/run/results > pr2_criteria_dump_rerun.json
if cmp -s pr2_criteria_dump.json pr2_criteria_dump_rerun.json; then echo "rerun dump identical to the original dump" >> rerun_utc.txt; else echo "rerun dump DIFFERS from the original dump" >> rerun_utc.txt; fi
set +e
$P -B /mnt/c/dev/Rubiknetic_wt_g7_repro/tools/verify_g4.py --repo /mnt/c/dev/Rubiknetic --results $R/run/results --trials $R/trials.json --compare pr2_criteria_dump.json --skip-git-check > verify_g4_stdout.txt 2>&1
echo "verify_g4 exit $?" >> rerun_utc.txt
cat rerun_utc.txt
