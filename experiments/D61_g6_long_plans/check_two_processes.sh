#!/bin/bash
# D61: the same made-up readings planned in two processes, one after the other, with different PYTHONHASHSEED; the results must be the same bytes.
# usage (WSL): bash check_two_processes.sh PYTHON WORKDIR      WORKDIR: an empty folder for three temporary files
set -eu
here=$(cd "$(dirname "$0")" && pwd); py=$1; work=$2
export PYTHONPATH="$here/../../src" OMP_NUM_THREADS=1
cd "$here"
"$py" -B - > "$work/jobs.jsonl" <<'P'
import sys
sys.modules["mujoco"] = None
sys.path.insert(0, ".")
import json
import made_up as M
for n in range(1, 21):
    for how in ("view1", "fused", "unknown"):
        s, sol = M.case(n, 886000 + n % 20)
        print(json.dumps({"reading": M.raw(M.state_of(s), how).decode(), "solution": sol}))
P
PYTHONHASHSEED=1 "$py" -B long_planner.py < "$work/jobs.jsonl" > "$work/one.jsonl"
PYTHONHASHSEED=4242 "$py" -B long_planner.py < "$work/jobs.jsonl" > "$work/two.jsonl"
cmp "$work/one.jsonl" "$work/two.jsonl"
echo "SAME: $(wc -l < "$work/one.jsonl") results, $(grep -c '"action":"PLAN"' "$work/one.jsonl") plans, sha256 $(sha256sum < "$work/one.jsonl" | cut -c1-16)"
