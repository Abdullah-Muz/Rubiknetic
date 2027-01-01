#!/usr/bin/env bash
# Freeze test procedure: "all tests, 0 skipped" as six pytest processes (P-187 #16 a, P-278; P-188 D-5 a and T-split; draft
# rev3 R3-36 with addendum R3-51). Run in WSL from the repository root at the freeze commit:
#
#   bash tools/freeze_tests.sh [--log-dir DIR]     full run (about 3 h or more: real-simulation tests included)
#   bash tools/freeze_tests.sh --dry-run           (or --list) groups, environment, preconditions and collected counts;
#                                                  runs no test: collection only, with MuJoCo model building blocked;
#                                                  exit 1 if a collection fails or a precondition is [MISSING]
#
# Groups (tools/freeze_groups.py): G1 tests/test_scored_m7.py; G2 tests/test_scored_g2.py; G3 every tests/test_g3_*.py
# (needs the `rl` group); REST every other tests/test_*.py; PLANS the D64 gap check's and the fill tool's tests; OFFLINE the files that prove they load no MuJoCo. Every process gets every environment gate
# (G2_REQUIRE_SCENE, G3_SLOW, RUBIKNETIC_SLOW, RUBIKNETIC_VERIFY_G2, G4_SELFCHECK_REAL_SIM = 1). Selfcheck record (patch
# 03R): G4_SELFCHECK_RESULTS, the pilot of record's results folder, is required for a full run (no default; a dry run
# without it reports the selfcheck precondition MISSING); G4_SELFCHECK_KEY, when unset, is derived from its LEDGER.txt
# by the P-200 (3) rule (`freeze_groups.py selfcheck-key`) and exported; when set it must equal the derived key. The
# run FAILS if any process has a
# failed, errored or skipped test, collects nothing, or exits non-zero. Each process's output, JUnit XML, the commit and
# `git status --porcelain` are written to the log folder (default outside the repository: tests scan the tree).
#
# Environment: RUBIKNETIC_PY (default ~/.venvs/rubiknetic/bin/python). OMP_NUM_THREADS=1 is set.
set -u -o pipefail

usage() { sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; }
DRY=0
LOG_DIR=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run|--list) DRY=1 ;;
    --log-dir) shift; LOG_DIR="${1:?--log-dir needs a folder}" ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

REPO="$(cd "$(dirname "$0")/.." && pwd)"
PY="${RUBIKNETIC_PY:-$HOME/.venvs/rubiknetic/bin/python}"
GROUPS_PY="$REPO/tools/freeze_groups.py"
cd "$REPO" || exit 2
export OMP_NUM_THREADS=1
export PYTHONPATH="$REPO/src${PYTHONPATH:+:$PYTHONPATH}"
export G2_REQUIRE_SCENE=1 G3_SLOW=1 RUBIKNETIC_SLOW=1 RUBIKNETIC_VERIFY_G2=1 G4_SELFCHECK_REAL_SIM=1
GATES="G2_REQUIRE_SCENE=1 G3_SLOW=1 RUBIKNETIC_SLOW=1 RUBIKNETIC_VERIFY_G2=1 G4_SELFCHECK_REAL_SIM=1"
GROUP_NAMES="G1 G2 G3 REST PLANS OFFLINE"

[ -x "$PY" ] || { echo "python not found: $PY (set RUBIKNETIC_PY)" >&2; exit 2; }
if [ -n "${G4_SELFCHECK_RESULTS:-}" ]; then          # patch 03R: the selfcheck record from the pilot of record's ledger
  DERIVED=$("$PY" -B "$GROUPS_PY" selfcheck-key "$G4_SELFCHECK_RESULTS") && [ -n "$DERIVED" ] \
    || { echo "no selfcheck key derivable from $G4_SELFCHECK_RESULTS/LEDGER.txt (P-200 (3) rule)" >&2; exit 2; }
  if [ -z "${G4_SELFCHECK_KEY:-}" ]; then
    G4_SELFCHECK_KEY=$DERIVED
  elif [ "$G4_SELFCHECK_KEY" != "$DERIVED" ]; then
    echo "G4_SELFCHECK_KEY=$G4_SELFCHECK_KEY differs from the P-200 (3) key $DERIVED of $G4_SELFCHECK_RESULTS (a user decision)" >&2
    exit 2
  fi
  export G4_SELFCHECK_RESULTS G4_SELFCHECK_KEY
elif [ $DRY = 0 ]; then
  echo "G4_SELFCHECK_RESULTS is not set: pass the pilot of record's results folder (patch 03R; e.g. G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r3/run/results)" >&2
  exit 2
fi
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
[ -n "$LOG_DIR" ] || LOG_DIR="$HOME/rubiknetic_freeze_logs/$STAMP$([ $DRY = 1 ] && echo _dryrun)"
mkdir -p "$LOG_DIR" || exit 2
LOG="$LOG_DIR/freeze_tests.log"
say() { echo "$*" | tee -a "$LOG"; }

say "freeze tests $([ $DRY = 1 ] && echo '(DRY RUN: collection only)') $STAMP"
say "repository: $REPO"
say "commit: $(git --no-optional-locks -C "$REPO" rev-parse HEAD 2>&1)"
if [ $DRY = 1 ]; then
  # read-only status never refreshes the index, so on /mnt/c a whole-tree status can take many minutes: full run only
  say "git status --porcelain (whole tree): not read in a dry run"
else
  say "git status --porcelain (whole tree; read-only, may take minutes on /mnt/c):"
  git --no-optional-locks -C "$REPO" status --porcelain 2>&1 | sed 's/^/  | /' | tee -a "$LOG"
fi
say "python: $PY ($("$PY" -c 'import sys; print(sys.version.split()[0])'))"
say "environment gates (every process): $GATES"
say "G4_SELFCHECK_RESULTS=${G4_SELFCHECK_RESULTS:-<not set>} G4_SELFCHECK_KEY=${G4_SELFCHECK_KEY:-<not set>} (patch 03R: key from the ledger, P-200 (3))"
say "free memory: $(awk '/MemAvailable/ {printf "%.1f GB", $2/1048576}' /proc/meminfo 2>/dev/null)"

"$PY" -B "$GROUPS_PY" list > "$LOG_DIR/groups.json"
LIST_RC=$?
"$PY" -B - "$LOG_DIR/groups.json" <<'EOF' | tee -a "$LOG"
import json, sys
d = json.load(open(sys.argv[1]))
for g, fs in d["groups"].items():
    print(f"group {g}: {len(fs)} files")
    for f in fs:
        print(f"    {f}")
print("env reads found in test files:", ", ".join(sorted(d["env_reads"])))
for k, v in d["unknown_env"].items():
    print(f"UNKNOWN env variable {k} (add it to freeze_groups.GATE_ENV or NON_GATE_ENV): {v}")
for p in d["partition_problems"]:
    print(f"PARTITION PROBLEM: {p}")
print("test files outside testpaths, not part of 'all tests' (P-190; listed, not run):")
for f in d["outside_testpaths"]:
    print(f"    {f}")
print("preconditions (a missing one makes tests skip or fail):")
for k, v in d["preconditions"].items():
    print(f"    [{'ok' if v else 'MISSING'}] {k}")
EOF
[ $LIST_RC = 0 ] || { say "FREEZE TESTS: FAIL (unknown environment gate or broken grouping; see above)"; exit 1; }

if [ $DRY = 1 ]; then
  RC=0
  for g in $GROUP_NAMES; do
    "$PY" -B "$GROUPS_PY" collect "$g" > "$LOG_DIR/collect_$g.txt" 2>&1 || RC=1
    if grep -q '^FREEZE_SUMMARY ' "$LOG_DIR/collect_$g.txt"; then
      grep '^FREEZE_SUMMARY ' "$LOG_DIR/collect_$g.txt" | sed 's/^FREEZE_SUMMARY //' | tee -a "$LOG"
    else
      say "collect $g: no result (see $LOG_DIR/collect_$g.txt)"; RC=1
    fi
  done
  # a missing precondition makes tests skip or fail in the full run, so the dry run fails on it (freeze rehearsal W9)
  MISSING=$("$PY" -B -c 'import json,sys; print("; ".join(k for k, v in json.load(open(sys.argv[1]))["preconditions"].items() if not v))' "$LOG_DIR/groups.json")
  if [ -n "$MISSING" ]; then say "DRY RUN: FAIL (PRECONDITION MISSING: $MISSING)"; RC=1; fi
  say "DRY RUN done (no test executed); log: $LOG"
  exit $RC
fi

RC=0
XMLS=()
for g in $GROUP_NAMES; do
  mapfile -t FILES < <("$PY" -B -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["groups"][sys.argv[2]]))' "$LOG_DIR/groups.json" "$g")
  say "=== group $g: ${#FILES[@]} files, start $(date -u +%FT%TZ)"
  "$PY" -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE --junitxml="$LOG_DIR/junit_$g.xml" "${FILES[@]}" \
    > "$LOG_DIR/pytest_$g.txt" 2>&1
  code=$?
  tail -n 5 "$LOG_DIR/pytest_$g.txt" | sed 's/^/  | /' | tee -a "$LOG"
  say "=== group $g: pytest exit $code, end $(date -u +%FT%TZ)"
  [ $code = 0 ] || RC=1
  XMLS+=("$LOG_DIR/junit_$g.xml")
done
"$PY" -B "$GROUPS_PY" summarize "${XMLS[@]}" 2>&1 | tee -a "$LOG"
[ "${PIPESTATUS[0]}" = 0 ] || RC=1
say "FREEZE TESTS RESULT: $([ $RC = 0 ] && echo PASS || echo FAIL); log folder: $LOG_DIR"
exit $RC
