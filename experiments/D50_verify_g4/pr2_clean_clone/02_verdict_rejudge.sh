#!/usr/bin/env bash
# Steps (a) and (b): the PR2 verdict from the clone's records with the clone's own criteria/verdict code, and the
# independent re-judge tools/verify_g4.py (copied from branch g7-repro-guide into a scratch tools folder, NOT into the
# clone). Records only: no MuJoCo simulation, compile or render. One Python process at a time.
set -euo pipefail
S=<SCRATCH>
C=$S/g7_clean
T=$S/g7_tools
L=$S/g7_log
P=/home/fwdev/.venvs/rubiknetic/bin/python
R=$C/experiments/E9_scored_g4/pilot_r2
REJ=/mnt/c/dev/Rubiknetic_wt_g7_repro/experiments/D50_verify_g4/pr2_rejudge/pr2_criteria_dump.json
export OMP_NUM_THREADS=1
cd "$L"
[ "$(pwd)" = "$L" ] || exit 1
avail() { free -g | awk '/^Mem:/{print $7}'; }
need() { while [ "$(avail)" -lt 5 ]; do echo "waiting: $(avail) GB available" >&2; sleep 60; done; }
{
  date -u +"start %Y-%m-%dT%H:%M:%SZ"
  echo "clone HEAD $(git -C "$C" rev-parse HEAD)"
  echo "tools: $(cd "$T" && sha256sum verify_g1.py verify_g4.py g4_criteria_dump.py pr2_verdict_ro.py | tr '\n' ';')"
} > 02_run.txt

need; echo "free before (a1): $(avail) GB available" >> 02_run.txt
set +e
/usr/bin/time -v "$P" -B "$T/pr2_verdict_ro.py" "$C" > 02a_verdict_stdout.txt 2> 02a_verdict_time.txt
echo "(a1) pr2_verdict_ro.py (artifact check ON, the verdict code's default) exit $?" >> 02_run.txt
set -e

need; echo "free before (a1n): $(avail) GB available" >> 02_run.txt
set +e
/usr/bin/time -v "$P" -B "$T/pr2_verdict_ro.py" "$C" --no-artifacts > 02a_verdict_noart_stdout.txt 2> 02a_verdict_noart_time.txt
echo "(a1n) pr2_verdict_ro.py --no-artifacts (check_artifacts=False) exit $?" >> 02_run.txt
set -e

need; echo "free before (a2): $(avail) GB available" >> 02_run.txt
set +e
/usr/bin/time -v "$P" -B "$T/g4_criteria_dump.py" --repo "$C" --results "$R/run/results" > 02a_criteria_dump.json 2> 02a_dump_time.txt
echo "(a2) g4_criteria_dump.py exit $?" >> 02_run.txt
set -e
if cmp -s 02a_criteria_dump.json "$REJ"; then
  echo "(a2) dump byte-identical to the committed re-judge dump (g7-repro-guide 6a0f764 pr2_rejudge/pr2_criteria_dump.json)" >> 02_run.txt
else
  echo "(a2) dump DIFFERS from the committed re-judge dump" >> 02_run.txt
fi

need; echo "free before (b1): $(avail) GB available" >> 02_run.txt
set +e
"$P" -B "$T/verify_g4.py" --repo "$C" --results "$R/run/results" --trials "$R/trials.json" \
    --compare 02a_criteria_dump.json > 02b_verify_g4_stdout.txt 2>&1
echo "(b1) verify_g4.py (git check ON, default artifacts) exit $?" >> 02_run.txt
set -e

need; echo "free before (b2): $(avail) GB available" >> 02_run.txt
set +e
"$P" -B "$T/verify_g4.py" --repo "$C" --results "$R/run/results" --trials "$R/trials.json" \
    --compare 02a_criteria_dump.json --require-artifacts > 02b_verify_g4_require_artifacts_stdout.txt 2>&1
echo "(b2) verify_g4.py --require-artifacts exit $?" >> 02_run.txt
set -e
echo "clone status after: $(git -C "$C" status --porcelain | wc -l) entries" >> 02_run.txt
date -u +"end %Y-%m-%dT%H:%M:%SZ" >> 02_run.txt
cat 02_run.txt
