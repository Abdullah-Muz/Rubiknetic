#!/bin/bash
# D49 S1 pilot plan: FAKE-MODE dry run of every planned command (UNSCORED; DRAFT; no MuJoCo, no compile, no simulation).
#
# Runs, one process at a time, each command of S1_PILOT_PLAN.md in the mode that is safe today and writes a
# transcript (command, exit code, last lines of output) to OUTDIR/transcript.txt:
#   1  s1_compile.sh in this checkout without --confirm-compile        -> refusal R1 (nothing written)
#   2  s1_compile.sh --approval P-999 --confirm-compile                -> refusal R2 (no such decision-log row)
#   3  s1_compile.sh in a FAKE checkout (copies of the 10 S0 specs, a fake G6 approval row P-901, a /proc stand-in,
#      a fake G4 sign-off row and a fake compile command: the test-only path of test_d49_s1_compile.py) -> exit 0
#   4  g6_compile.py --dry-run on the 10 S0 specs (planner only; the stub compiler raises if constructed)
#   5  g6_pipeline.py verify on one S0 spec (re-derives draw, scramble, solution, plan turn steps; no compile)
#   6  g6_runner.py dry-run on s0_dryrun/trials_uncompiled.json
#   7  g6_exec.py smoke --dry-run on the same list (refuses: plans uncompiled)
#   9  g6_rerun.py select on the same list (the R10 subset, outcome-blind)
#  10  d10_dry_verdict.py --work OUTDIR/d10 (FAKE executor replaying the six D10 records through the runner's
#      bookkeeping, then verdict, re-scorer, combined verdict; SYNTHETIC; no report file written)
#  11  g6_exec.py verdict and g6_combined.py on that synthetic folder (the CLI forms of the verdict commands;
#      INVALID expected: the synthetic manifest commit is not a git commit)
#  12  g6_exec.py smoke --dry-run on the synthetic list (compiled fixture plans: the runner's dry-run report)
#  13  g6_rerun.py select on the synthetic list
#   8  g6_exec.py smoke (a real start) on the synthetic list        -> refusal (REAL_EXECUTION_ENABLED = False)
#  14  g6_rerun.py run (a real re-run)                             -> refusal (REAL_EXECUTION_ENABLED = False)
#  15  g6_rerun.py compare with no re-run folder                   -> not REPRODUCED
# Never touches experiments/E9_scored_g4/pilot_r2 (step 2 stops at R2, before the G4 sign-off check).
# Usage (WSL): bash experiments/D49_g6_offline/s1_pilot_dryrun.sh OUTDIR     (OUTDIR must not exist)
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
PY=${S1_PY:-/home/fwdev/.venvs/rubiknetic/bin/python}
OUT=${1:?usage: s1_pilot_dryrun.sh OUTDIR}
[ ! -e "$OUT" ] || { echo "refused: $OUT exists" >&2; exit 2; }
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
T="$OUT/transcript.txt"
export PYTHONPATH="$ROOT/src" OMP_NUM_THREADS=1
cd "$ROOT"

step() {   # step N "what" cmd...
  local n=$1 what=$2; shift 2
  { echo "### STEP $n: $what"; echo "\$ $*"; } >> "$T"
  local log="$OUT/step$n.log"
  "$@" > "$log" 2>&1
  local rc=$?
  { echo "exit $rc"; tail -n 25 "$log"; echo; } >> "$T"
}

S0="experiments/D49_g6_offline/s0_dryrun"
SPECS=$(ls "$S0"/specs/spec_9380*.json | paste -sd, -)
C=$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || git.exe -C "$(wslpath -w "$ROOT" 2>/dev/null)" rev-parse --short HEAD 2>/dev/null | tr -d '\r')
{ echo "D49 S1 pilot fake-mode dry run (UNSCORED; no MuJoCo)"; echo "commit ${C:-unknown} (uncommitted changes, if any, not shown)"; echo; } > "$T"

step 1 "S1 launcher, no --confirm-compile (refusal R1)" bash "$HERE/s1_compile.sh" "$OUT/s1_r1"
step 2 "S1 launcher, unknown approval (refusal R2)" bash "$HERE/s1_compile.sh" --approval P-999 --confirm-compile "$OUT/s1_r2"

# step 3: the fake checkout of test_d49_s1_compile.py's fixture
F="$OUT/fake"; mkdir -p "$F/repo/$S0/specs" "$F/repo/docs" "$F/proc/4242"
cp "$S0"/specs/spec_9380*.json "$F/repo/$S0/specs/"
printf '# log\n\n| ID | Decision |\n|---|---|\n| P-901 | **G6: S1 compile of the 10 S0 stage-S plans approved (UNSCORED)** (fake row) | ... |\n' \
  > "$F/repo/docs/DECISION_LOG.md"
git -C "$F/repo" init -q -b work && git -C "$F/repo" add -A \
  && git -C "$F/repo" -c user.name=t -c user.email=t@t commit -q -m "fake checkout"
printf 'python\0-u\0train_policy.py\0' > "$F/proc/4242/cmdline"
FZ=$(git -C "$F/repo" rev-parse HEAD)
printf '| P-903 | **G4 signed off; freeze commit %s.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), with the limitations of the G4 report | **APPROVED (USER DECISION 2027-01-01)** |\n' "$FZ" >> "$F/repo/docs/DECISION_LOG.md"
git -C "$F/repo" -c user.name=t -c user.email=t commit -q -am "fake sign-off"
cat > "$F/fake_compile.py" <<'PYEOF'
import json, sys
from pathlib import Path
a = sys.argv[1:]
if "--dry-run" in a:
    print("[dry-run] would compile 10 plans, 480 ops (FAKE compile command)")
    sys.exit(0)
out = Path(a[a.index("--out") + 1])
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({"compiled_ok": 10, "fake": True}))
print("COMPILED_OK 10 / 10 (FAKE compile command; nothing compiled)")
PYEOF
step 3 "S1 launcher, FAKE checkout + fake compile command (happy path)" \
  env S1_COMPILE_CMD="$PY $F/fake_compile.py" S1_REPO="$F/repo" S1_PROC="$F/proc" \
  bash "$HERE/s1_compile.sh" --approval P-901 --confirm-compile "$OUT/s1_fake_out"

step 4 "compile driver --dry-run on the 10 S0 specs (planner only)" \
  "$PY" -B "$HERE/g6_compile.py" --dry-run --specs "$SPECS" --keep "$OUT/keep_unused" --out "$OUT/compile_dry.json" --workers 3
step 5 "plan-spec re-verification (one S0 spec)" "$PY" -B "$HERE/g6_pipeline.py" verify "$S0/specs/spec_938000.json"
step 6 "runner skeleton dry run (uncompiled list)" "$PY" -B "$HERE/g6_runner.py" dry-run --trials "$S0/trials_uncompiled.json"
step 7 "G6 runner --dry-run (uncompiled list)" "$PY" -B "$HERE/g6_exec.py" smoke --trials "$S0/trials_uncompiled.json" --out "$OUT/run_dry" --dry-run
step 9 "R10 subset selection (outcome-blind)" "$PY" -B "$HERE/g6_rerun.py" select --trials "$S0/trials_uncompiled.json"
step 10 "FAKE-executor end-to-end (D10 replay: runner, verdict, re-scorer, combined)" "$PY" -B "$HERE/d10_dry_verdict.py" --work "$OUT/d10"
RUN="$OUT/d10/run"; TR="$OUT/d10/trials.json"; PL="$OUT/d10/plans"
# D53 F-4: the CLIs use the repository's attempt registry unless told otherwise; the synthetic run of step 10
# declared its attempt in the registry under its plan root, so the fake steps name that registry explicitly
REG="$PL/experiments/D49_g6_offline/results/G6_RUN_ATTEMPTS.jsonl"
if [ -d "$RUN" ] && [ -f "$TR" ]; then
  # expected INVALID here: the synthetic manifest commit is not a git commit (the in-process dry verdict of step 10
  # stubs that frozen-path check); the step shows the command-line form of the verdict commands is wired
  step 11a "verdict CLI on the synthetic folder" "$PY" -B "$HERE/g6_exec.py" verdict --out "$RUN" --trials "$TR" --base "$PL" --attempt-registry "$REG"
  step 11b "combined verdict CLI on the synthetic folder" "$PY" -B "$HERE/g6_combined.py" --out "$RUN" --trials "$TR" --base "$PL" --attempt-registry "$REG"
  step 12 "G6 runner --dry-run on the synthetic list (compiled FIXTURE plans)" "$PY" -B "$HERE/g6_exec.py" smoke --trials "$TR" --base "$PL" --out "$OUT/run_dry_d10" --dry-run --attempt-registry "$REG"
  step 13 "R10 subset selection on the synthetic list" "$PY" -B "$HERE/g6_rerun.py" select --trials "$TR"
  step 8 "G6 runner real start on the synthetic list (refused today)" "$PY" -B "$HERE/g6_exec.py" smoke --trials "$TR" --base "$PL" --out "$OUT/run_real" --attempt-registry "$REG"
  step 14 "R10 re-run start (refused today)" "$PY" -B "$HERE/g6_rerun.py" run --out "$RUN" --rerun-out "$OUT/r10" --trials "$TR" --base "$PL" --attempt-registry "$REG"
  step 15 "R10 compare before any re-run" "$PY" -B "$HERE/g6_rerun.py" compare --out "$RUN" --rerun-out "$OUT/r10" --trials "$TR" --base "$PL" --attempt-registry "$REG"
else
  echo "### STEP 11: skipped (no synthetic folder / trials file under $OUT/d10)" >> "$T"
fi
echo "done: $T"
