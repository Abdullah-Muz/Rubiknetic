#!/usr/bin/env bash
# Step (c): the D36 report on the clone's PR2 records, compared with the committed report
# (experiments/D36_pilot_report/results/pr2_pilot_final.{json,md}, main c1a0584).
# The committed report was made by the PR2-aware report.py of branch g4-pr2-report (section h, round2.py); main's
# report.py has no section h. Both are run here, one after the other: (c1) main's report.py from the clone, (c2) the
# g4-pr2-report report.py from a detached worktree of the clone at origin/g4-pr2-report (outside the clone's tree).
# Records only; nothing imports MuJoCo; no simulation, compile or render.
set -euo pipefail
S=<SCRATCH>
C=$S/g7_clean
W=$S/g7_d36wt
T=$S/g7_tools
L=$S/g7_log
P=/home/fwdev/.venvs/rubiknetic/bin/python
R=$C/experiments/E9_scored_g4/pilot_r2
COM=$C/experiments/D36_pilot_report/results
export OMP_NUM_THREADS=1
cd "$L"
[ "$(pwd)" = "$L" ] || exit 1
avail() { free -g | awk '/^Mem:/{print $7}'; }
need() { while [ "$(avail)" -lt 5 ]; do echo "waiting: $(avail) GB available" >&2; sleep 60; done; }
date -u +"start %Y-%m-%dT%H:%M:%SZ" > 03_run.txt

# (c1) main's report.py, in the clone (outputs: the clone's untracked results/g7_clean_main.*; copied here)
need; echo "free before (c1): $(avail) GB available" >> 03_run.txt
cd "$C"
[ "$(pwd)" = "$C" ] || exit 1
set +e
/usr/bin/time -v "$P" -B experiments/D36_pilot_report/report.py "$R/run/results" --logs "$R/logs" \
    --trials "$R/trials.json" --name g7_clean_main > "$L/03c1_main_stdout.md" 2> "$L/03c1_main_time.txt"
echo "(c1) main report.py exit $? (clone HEAD $(git -C "$C" rev-parse --short HEAD))" >> "$L/03_run.txt"
set -e
cp experiments/D36_pilot_report/results/g7_clean_main.json "$L/03c1_g7_clean_main.json"

# (c2) g4-pr2-report's report.py from a detached worktree of the clone
cd "$L"
[ "$(pwd)" = "$L" ] || exit 1
test ! -e "$W"
git -C "$C" worktree add --detach "$W" origin/g4-pr2-report > 03_worktree.txt 2>&1
echo "(c2) worktree $(git -C "$W" rev-parse HEAD) (origin/g4-pr2-report)" >> 03_run.txt
for f in experiments/E9_scored_g4/criteria.py experiments/E9_scored_g4/verdict.py experiments/E9_scored_g4/integrity.py \
         experiments/E9_scored_g4/handoff_pose.py experiments/D31_rl_qualification/ledger.py experiments/D32_carry_slip/carry_slip.py; do
  if cmp -s "$C/$f" "$W/$f"; then echo "  same as main: $f" >> 03_run.txt; else echo "  DIFFERS from main: $f" >> 03_run.txt; fi
done
need; echo "free before (c2): $(avail) GB available" >> 03_run.txt
cd "$W"
[ "$(pwd)" = "$W" ] || exit 1
set +e
/usr/bin/time -v "$P" -B experiments/D36_pilot_report/report.py "$R/run/results" --logs "$R/logs" \
    --trials "$R/trials.json" --name pr2_pilot_final --out-dir experiments/D36_pilot_report/out_g7_clean \
    > "$L/03c2_branch_stdout.md" 2> "$L/03c2_branch_time.txt"
echo "(c2) g4-pr2-report report.py exit $?" >> "$L/03_run.txt"
set -e
O=$W/experiments/D36_pilot_report/out_g7_clean
cp "$O/pr2_pilot_final.json" "$L/03c2_pr2_pilot_final.json"
cp "$O/pr2_pilot_final.md" "$L/03c2_pr2_pilot_final.md"
cp "$O/pr2_pilot_final_d31_ledger.json" "$L/03c2_pr2_pilot_final_d31_ledger.json"

# comparisons (read-only)
cd "$L"
[ "$(pwd)" = "$L" ] || exit 1
ROOTS="/mnt/c/dev/Rubiknetic_wt_g4_pr2_report /mnt/c/dev/Rubiknetic $W $C"
need
"$P" -B "$T/d36_compare.py" "$COM/pr2_pilot_final.json" 03c2_pr2_pilot_final.json $ROOTS > 03c2_compare.txt
"$P" -B "$T/d36_compare.py" "$COM/pr2_pilot_final.json" 03c1_g7_clean_main.json $ROOTS > 03c1_compare.txt
"$P" -B "$T/d36_compare.py" "$COM/pr2_pilot_final_d31_ledger.json" 03c2_pr2_pilot_final_d31_ledger.json $ROOTS > 03c2_ledger_compare.txt
{
  echo "(c2) markdown, differing lines after replacing roots (diff of normalised text):"
  diff <(sed -e "s#/mnt/c/dev/Rubiknetic_wt_g4_pr2_report#<REPO>#g; s#$W#<REPO>#g; s#$C#<REPO>#g; s#/mnt/c/dev/Rubiknetic#<REPO>#g" "$COM/pr2_pilot_final.md") \
       <(sed -e "s#/mnt/c/dev/Rubiknetic_wt_g4_pr2_report#<REPO>#g; s#$W#<REPO>#g; s#$C#<REPO>#g; s#/mnt/c/dev/Rubiknetic#<REPO>#g" 03c2_pr2_pilot_final.md) | grep -c '^[<>]' || true
} >> 03_run.txt
date -u +"end %Y-%m-%dT%H:%M:%SZ" >> 03_run.txt
cat 03_run.txt
