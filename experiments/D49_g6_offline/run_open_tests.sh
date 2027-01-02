#!/bin/bash
# Runs G6's tests one file after the other, with a log and the exit code of each. UNSCORED. MuJoCo and the real planner are blocked: no simulation, no plan.
#   bash experiments/D49_g6_offline/run_open_tests.sh              all files, the affected ones first (WSL, any folder)
#   bash experiments/D49_g6_offline/run_open_tests.sh rescore go   only files whose name holds one of these words
# Log: ~/g6_open_tests/<commit>/ ; summary.txt has one line for each file. Started again on the same commit it goes on: files that ended with 0 are not repeated. With changed files, or without a commit, nothing is taken over: each call begins anew.
# Ends with 0 if every file of this call ended with 0 and no file that git knows is missing, else 1. A file in which no test ran, because all were skipped, does not count as good: "exit 0, BUT NO TEST RAN", and 1, unless it is one of the two in BLOCKED_WHOLE (the last lines name the files of this commit that have not: words after the command leave files out); 9: too little free memory (start it again later). A file is given up after an hour (exit 124).
# Never run here: the tests that start real camera processes and the review of the v3.1 code. The one-window test was cleared by its reader (6ea2e0b8, docs/REVIEW_G6_WINDOW_AND_MEMORY_HALT.md).
set -u
cd "$(dirname "$(readlink -f "$0")")/../.." || exit 2
PY=${G6_PYTHON:-$HOME/.venvs/rubiknetic/bin/python}
NEVER="test_d49_camera_processes test_d49_review_v31_code"
BLOCKED_WHOLE="test_d49_compiler_guard_data test_d49_compiler_guard_handover"      # every test in them asks the real planner, which is blocked here: they are named, and do not make the end a 1
FIRST="aim_angles rescore verdict dry_verdict exec integrity camera_run planned_code go interruptions futility rerun rerun_no_record_b record_order planner_data pose_log adapter_contract
 camera_end review_planned_code review_go review_go2 review2_changes review2_g24_ivb review_g24_ivb v31_rules runner reasons recolour g4_reason_mapping docs_consistency prereg_draft_v31 d53_findings seeing"
C=$(git.exe -C "$(wslpath -w .)" rev-parse --short=12 HEAD 2>/dev/null | tr -d '\r\n'); C=${C:-unknown}
[ -z "$(git.exe -C "$(wslpath -w .)" status --porcelain 2>/dev/null)" ] || C="$C-changed"
LOG=$HOME/g6_open_tests/$C; mkdir -p "$LOG" || exit 2
case "$C" in unknown|*-changed) [ ! -f "$LOG/summary.txt" ] || mv "$LOG/summary.txt" "$LOG/summary_before_$(date +%s%N).txt";; esac      # its "exit 0" may be of other files
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$PWD/src:$PWD/experiments/D49_g6_offline:$PWD/experiments/D53_g6_s1_tools
ulimit -v 6000000
cat > "$LOG/blocked.py" <<'P'
"""Runs pytest with MuJoCo and the real planner blocked, in this process and in guarded ones; a test that would load them is skipped with the word BLOCKED."""
import sys
sys.modules["mujoco"] = None
import pytest
NOT = "test_the_list_program_from_the_load_to_the_list_with_a_made_up_compiler"      # starts a child of its own that loads the planner


def hook(event, args):
    if event == "exec" and getattr(args[0], "co_name", "") == "<module>" and args[0].co_filename.replace("\\", "/").endswith(("D28_g4_planner/planner.py", "D28_g4_planner/compile.py")):
        pytest.skip("BLOCKED: would load the real planner", allow_module_level=True)


sys.addaudithook(hook)
import g6_guard as G
call = G.call


def guarded(part, inputs, program, *a, **k):
    if program is not None and "experiments/D28_g4_planner/planner.py" in program.files and program.module not in ("compare", "only_read", "g6_compiler_rehearsal"):
        pytest.skip("BLOCKED: the guarded process would load the real planner")
    return call(part, inputs, program, *a, **k)


G.call = guarded
if __name__ == "__main__":
    sys.exit(pytest.main([*sys.argv[1:], "--deselect", f"experiments/D49_g6_offline/test_d49_compiler_start.py::{NOT}"]))
P
{ echo experiments/D53_g6_s1_tools/test_d53_whole_path.py                      # the walk through all commands first: it was broken from 2026-12-31 to 2027-01-01 and nobody had run it (D69, WHOLE_PATH_2027-01-01.md)
  for x in $FIRST; do echo "experiments/D49_g6_offline/test_d49_$x.py"; done
  ls experiments/D53_g6_s1_tools/test_d53_*.py experiments/D49_g6_offline/probes/test_*.py experiments/D53_g6_s1_tools/probes/test_*.py experiments/D49_g6_offline/review_tests/test_*.py experiments/D49_g6_offline/test_d49_*.py; } | awk '!seen[$0]++' > "$LOG/files.txt"
BAD=0
KNOWN=$(git.exe -C "$(wslpath -w .)" ls-files experiments/D49_g6_offline experiments/D53_g6_s1_tools 2>/dev/null | tr -d '\r' | grep -E '/test_(d49|d53)_[^/]*\.py$|/(probes|review_tests)/test_[^/]*\.py$')
GONE=$(for f in $KNOWN; do [ -f "$f" ] || echo "$f"; done)
[ -z "$GONE" ] || { echo "MISSING: git knows these test files, and they are not here: $(echo $GONE)" | tee -a "$LOG/summary.txt"; BAD=1; }
[ -n "$KNOWN" ] || echo "git was not asked: a test file that is missing would not be noticed" | tee -a "$LOG/summary.txt"
while read -r f; do
  n=$(basename "$f" .py)
  case " $NEVER " in *" $n "*) continue;; esac
  if [ $# -gt 0 ]; then hit=; for w in "$@"; do case "$n" in *"$w"*) hit=1;; esac; done; [ -n "$hit" ] || continue; fi
  if grep -q "^$n exit 0 " "$LOG/summary.txt" 2>/dev/null; then continue; fi
  if [ "$(free -m | awk 'NR==2{print $7}')" -lt 5000 ]; then echo "stopped before $n: less than 5000 MB of memory free; start again later" | tee -a "$LOG/summary.txt"; exit 9; fi
  t=$SECONDS
  timeout -k 10 3600 nice -n 10 "$PY" -B "$LOG/blocked.py" -p no:cacheprovider -o addopts= -q --tb=short -rfEs "$f" > "$LOG/$n.log" 2>&1 < /dev/null; r=$?
  LAST=$(grep -aE '(passed|failed|skipped|error)' "$LOG/$n.log" | tail -1 | cut -c1-120)
  [ $r -ne 0 ] || echo "$LAST" | grep -qE '[0-9]+ (passed|xfailed|xpassed)' || r="0, BUT NO TEST RAN"
  case "$r $BLOCKED_WHOLE " in "0 "*) ;; "0, BUT"*" $n "*) LAST="$LAST, as expected: the planner is blocked";; *) BAD=1;; esac
  echo "$n exit $r | $LAST | $((SECONDS - t)) s" | tee -a "$LOG/summary.txt"
done < "$LOG/files.txt"
OPEN=$(while read -r f; do n=$(basename "$f" .py); case " $NEVER " in *" $n "*) continue;; esac; grep -q "^$n exit 0 " "$LOG/summary.txt" 2>/dev/null || echo "$n"; done < "$LOG/files.txt")
[ -z "$OPEN" ] || echo "NOT ALL OF IT: on this commit $(echo "$OPEN" | wc -l) files have not ended with 0 (not run, or failed): $(echo $OPEN)" | tee -a "$LOG/summary.txt"
echo "done; log: $LOG"
exit $BAD
