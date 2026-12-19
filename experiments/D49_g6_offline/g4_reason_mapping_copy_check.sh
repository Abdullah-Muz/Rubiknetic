#!/bin/bash
# D49: run G6 tests against a full temporary copy of this worktree's HEAD with the P-202 (2) G4 reason mapping applied
# (docs/G4_REASON_MAPPING_PROPOSAL.md parts A + B, criteria.py hunks only; g4_p202_2/*.patch). UNSCORED; no MuJoCo.
#
# Nothing in any real worktree is changed: the copy is `git archive HEAD` of the paths the D49 tests read, extracted
# into WORKDIR (must be empty or absent and outside every repository); the patch is applied there with `git apply`
# (outside any repository); pytest then runs ONE Python process in the copy. pilot_r2/run and pilot_r2/logs are
# excluded (not tracked; excluded anyway). Use it right after the G4 freeze on the merged tree, or now on this branch.
#
# Review D4: PARTS=ABD also applies part D (P-204 (3); g4_p202_2/reason_mapping_D.patch = g4-postpilot-prep 3c04385
# patches/09_reason_mapping_D.patch, criteria.py hunks only) and expects mode p204_3; default PARTS=AB expects p202_2.
#
# Usage (WSL):  [PARTS=AB|ABD] bash experiments/D49_g6_offline/g4_reason_mapping_copy_check.sh WORKDIR [targets...]
#   default targets: experiments/D49_g6_offline (the whole D49 suite)
# Exit: pytest's exit code; 2 on a refusal (bad WORKDIR, patch digest, patch does not apply, mode not detected).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
PY=${PY:-/home/fwdev/.venvs/rubiknetic/bin/python}
PARTS=${PARTS:-AB}
case "$PARTS" in AB) WANT_MODE=p202_2; PART_LIST="A B";; ABD) WANT_MODE=p204_3; PART_LIST="A B D";;
  *) echo "refusing: PARTS must be AB or ABD" >&2; exit 2;; esac
[ $# -ge 1 ] || { echo "usage: $0 WORKDIR [pytest targets...]" >&2; exit 2; }
WORK="$1"; shift
TARGETS=("$@"); [ ${#TARGETS[@]} -gt 0 ] || TARGETS=(experiments/D49_g6_offline)
case "$(realpath -m "$WORK")/" in "$ROOT"/*) echo "refusing: WORKDIR is inside the worktree" >&2; exit 2;; esac
if [ -e "$WORK" ] && [ -n "$(ls -A "$WORK")" ]; then echo "refusing: WORKDIR $WORK is not empty" >&2; exit 2; fi
mkdir -p "$WORK"; WORK="$(cd "$WORK" && pwd)"
if git -C "$WORK" rev-parse --git-dir > /dev/null 2>&1; then echo "refusing: WORKDIR is inside a git repository" >&2; exit 2; fi

# WSL git cannot follow a Windows worktree link: fall back to git.exe through WSL interop (as s1_compile.sh)
if git -C "$ROOT" rev-parse --verify HEAD > /dev/null 2>&1; then GIT=(git -C "$ROOT")
elif command -v git.exe > /dev/null 2>&1 && command -v wslpath > /dev/null 2>&1; then GIT=(git.exe -C "$(wslpath -w "$ROOT")")
else echo "refusing: git cannot read $ROOT" >&2; exit 2; fi
HEAD_SHA="$("${GIT[@]}" rev-parse HEAD | tr -d '\r')"
echo "worktree $ROOT HEAD $HEAD_SHA"
echo "copy     $WORK"
PATHS=(src docs pyproject.toml tests/test_freeze_groups.py experiments/E9_scored_g4 experiments/D28_g4_planner
       experiments/D22_face_reach experiments/D30_g6_edge_value experiments/D42_carry_fixes experiments/D46_c2c_check
       experiments/D48_g6_groundwork experiments/D49_g6_offline experiments/PHASE_6_G6_PLAN_DRAFT.md
       experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md)
"${GIT[@]}" archive "$HEAD_SHA" -- "${PATHS[@]}" ':(exclude)experiments/E9_scored_g4/pilot_r2/run' \
    ':(exclude)experiments/E9_scored_g4/pilot_r2/logs' | tar -x -C "$WORK"

cd "$WORK"
CRIT=experiments/E9_scored_g4/criteria.py
for p in "reason_mapping_A.patch 388c7eb3450081a20dd13dc576c44b52e98a73d7e6f5fb241026bf01bf3725c6" \
         "reason_mapping_B.patch 856848aa011224a202acd34d8156a2ec9b5db3118760e8e146537aea6edb5fc0" \
         "reason_mapping_D.patch 7423d6aaa6ab74e7f600a035b5e807a04ce033fd7e8a31cf83bfff39e8fc0e7d"; do
  set -- $p
  got="$(sha256sum "experiments/D49_g6_offline/g4_p202_2/$1" | cut -d' ' -f1)"
  [ "$got" = "$2" ] || { echo "refusing: $1 SHA-256 $got != $2" >&2; exit 2; }
done
echo "criteria.py before: $(sha256sum "$CRIT" | cut -d' ' -f1)"
for part in $PART_LIST; do
  if ! GIT_CEILING_DIRECTORIES="$(dirname "$WORK")" git apply --include="$CRIT" \
        "experiments/D49_g6_offline/g4_p202_2/reason_mapping_$part.patch"; then
    echo "refusing: part $part does not apply to this criteria.py (already applied, or re-validate the proposal)" >&2
    exit 2
  fi
done
echo "criteria.py after:  $(sha256sum "$CRIT" | cut -d' ' -f1)  (parts $PART_LIST applied in the copy)"
MODE="$(cd experiments/D49_g6_offline && PYTHONPATH="$WORK/src" OMP_NUM_THREADS=1 "$PY" -B -c \
        'import g4_reason_mode as G; print(G.in_use())')"
echo "mapping detected in the copy: $MODE"
[ "$MODE" = "$WANT_MODE" ] || { echo "refusing: the copy does not implement mode $WANT_MODE" >&2; exit 2; }
echo "pytest ${TARGETS[*]}"
set +e
PYTHONPATH="$WORK/src" OMP_NUM_THREADS=1 "$PY" -B -m pytest -q -p no:cacheprovider -o addopts="" "${TARGETS[@]}"
rc=$?
echo "exit $rc"
exit $rc
