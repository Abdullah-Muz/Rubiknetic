#!/bin/bash
# Freeze-time patch series of P-202 (2) (PROPOSAL tooling; prepared 2026-12-19 while PR2 ran; NOT RUN for real).
# Applies the approved freeze-time diffs, committed as experiments/E9_scored_g4/patches/NN_*.patch, in the order of
# patches/APPLY_ORDER.md (= SERIES_REAL below), at the G4 freeze: after the PR2 verdict (PASS), merge 1 (launcher-fix,
# pr2-report, the P-200 (4) EXTRA_REST commit, g7-repro-guide) and merge 2 (freeze-prep, d45-inject, tour-gif,
# postpilot-prep), before the freeze tests. It never commits, never runs a test and never starts a simulation.
#
# Usage (repository root; WSL or Git Bash):
#   bash tools/apply_freeze_patches.sh --check --selfcheck-key PR2/s<N>   checks the whole series in order; changes nothing
#   bash tools/apply_freeze_patches.sh --selfcheck-key PR2/s<N>           the same check, then git apply --index, in order
# --selfcheck-key: the P-200 (3) key printed by post_pr2.sh (derive A6 and the freeze STOP). It must equal the key the
# E3A patch writes (PR2/s28151); another key is a user decision (the E3A patch is then changed and re-reviewed, or E3
# option B: G4_SELFCHECK_KEY passed by hand), so the script refuses.
#
# Refusals (exit 2; nothing changed): unknown argument; key missing, malformed or not the E3A key; a merge missing
# (g7-repro-guide: tools/verify_g4.py; g4-pr2-report: D36 test_pr2_report.py; the EXTRA_REST commit; g4-freeze-prep:
# verdict.py --run-stopped); a patch file missing, not in the series, or with another SHA-256 than recorded; a file the
# series touches differs from HEAD (work tree or index); any patch failing `git apply --cached --check` after the ones
# before it (checked in a temporary index built from HEAD, so the work tree and the real index are untouched).
# Awaiting review: a patch named in AWAITING_REVIEW_REAL (below) is checked with the others and --check reports it, but
# applying for real is refused (exit 2, nothing changed) while any name is listed. P-204 (3) adopts reason-mapping part
# D (patch 09) only after review: record the review and remove the name in a reviewed commit, or drop the patch from
# the series, SERIES_REAL and patches/APPLY_ORDER.md.
# Exit 1: a patch failed while applying for real after the check passed (not expected); the applied ones are named
# with the command that reverts them. Exit 0: --check passed, or every patch applied (staged, not committed).
# Tests: AFP_TEST=1 with AFP_REPO (synthetic repository; the real one is refused), AFP_SERIES (lines "NAME SHA256"),
# AFP_PATCH_DIR and AFP_AWAITING (names, default none) replace the fixed values (tools/test_apply_freeze_patches.py).
set -u -o pipefail

SERIES_REAL='
01_appendix_B_recommended_set.patch 82e77234d0faf52a036e203ea4bed2934d60651d166019ab6b646868caa8c725
02_appendix_C_tests.patch 6dc1b96cfbb8ade17dc18db02c657e3ac76102fb022e8c75ec77e8be3ce3c206
03_E3A_selfcheck_defaults_pr2.patch 24501a1ca1889378bdb28e992d6818395b1fdb54e68930ea54c650cd68efbe86
04_reason_mapping_A_criteria.patch 388c7eb3450081a20dd13dc576c44b52e98a73d7e6f5fb241026bf01bf3725c6
05_reason_mapping_B_section_order.patch 856848aa011224a202acd34d8156a2ec9b5db3118760e8e146537aea6edb5fc0
06_reason_mapping_C_verify_g4.patch 881dfe520960efd3872a4f8456ce5b855f1c27500cbc2e3fd81ba2e4b3a7810a
07_SR5_carry_crosscheck.patch 90ca362197885d57b81c0c113f991c3b33afe69fc021b4a5a5fb8f246a90a5f5
08_F2b_snapshot_live_pr2_test.patch dc408184943e0421dc90c1b98e1f5d3dd9223b485812ac76a226495bd30e2847
09_reason_mapping_D.patch 7423d6aaa6ab74e7f600a035b5e807a04ce033fd7e8a31cf83bfff39e8fc0e7d
'
AWAITING_REVIEW_REAL='09_reason_mapping_D.patch'   # P-204 (3): review before applying
REAL_REPO_WSL=/mnt/c/dev/Rubiknetic
REAL_REPO_GB=/c/dev/Rubiknetic

usage() { sed -n '8,13p' "$0" | sed 's/^# \{0,1\}//'; }
die() { echo "REFUSED: $*" >&2; [ -n "${TMPIDX:-}" ] && rm -f "$TMPIDX"; exit 2; }
CHECK_ONLY=0; KEY=
while [ $# -gt 0 ]; do
  case "$1" in
    --check) CHECK_ONLY=1; shift;;
    --selfcheck-key) [ $# -ge 2 ] || { usage >&2; exit 2; }; KEY=$2; shift 2;;
    -h|--help) usage; exit 0;;
    *) echo "unknown argument: $1" >&2; usage >&2; exit 2;;
  esac
done

if [ "${AFP_TEST:-0}" = 1 ]; then
  REPO=${AFP_REPO:?AFP_REPO is required in test mode}
  for r in "$REAL_REPO_WSL" "$REAL_REPO_GB"; do
    [ "${REPO%/}" = "$r" ] && die "test mode on the real repository"
    [ -e "$r" ] && [ "$(cd "$REPO" 2> /dev/null && pwd -P)" = "$(cd "$r" && pwd -P)" ] && die "test mode on the real repository"
  done
  SERIES=$(cat "${AFP_SERIES:?AFP_SERIES is required in test mode}") || die "cannot read $AFP_SERIES"
  PDIR=${AFP_PATCH_DIR:?AFP_PATCH_DIR is required in test mode}
  AWAITING=${AFP_AWAITING:-}
else
  REPO=$(cd "$(dirname "$0")/.." && pwd) || die "cannot find the repository root"
  SERIES=$SERIES_REAL
  PDIR=$REPO/experiments/E9_scored_g4/patches
  AWAITING=$AWAITING_REVIEW_REAL
fi
cd "$REPO" || die "cannot cd to $REPO"
{ [ -d .git ] || [ -f .git ]; } && git rev-parse --verify -q HEAD > /dev/null || die "$REPO is not the root of a git work tree with a HEAD"
G="git --no-optional-locks"

# ---- the key ---------------------------------------------------------------------------------------------------------
[ -n "$KEY" ] || die "--selfcheck-key PR2/s<N> is required (the P-200 (3) key printed by post_pr2.sh derive A6 / the freeze STOP)"
case "$KEY" in PR2/s[0-9]*) case "${KEY#PR2/s}" in *[!0-9]*) die "--selfcheck-key must look like PR2/s28151 (got '$KEY')";; esac;;
  *) die "--selfcheck-key must look like PR2/s28151 (got '$KEY')";; esac

# ---- the merges this series is written against --------------------------------------------------------------------
[ -f tools/verify_g4.py ] || die "tools/verify_g4.py absent: g7-repro-guide is not merged (merge 1); patch 06 changes it"
[ -f experiments/D36_pilot_report/test_pr2_report.py ] || die "experiments/D36_pilot_report/test_pr2_report.py absent: g4-pr2-report is not merged (merge 1)"
grep -q "test_pr2_report.py" tools/freeze_groups.py 2> /dev/null || die "tools/freeze_groups.py lacks the PR2 tests in EXTRA_REST: the P-200 (4) EXTRA_REST commit is missing (merge 1)"
grep -q -- "--run-stopped" experiments/E9_scored_g4/verdict.py 2> /dev/null || die "experiments/E9_scored_g4/verdict.py has no --run-stopped: g4-freeze-prep is not merged (merge 2)"

# ---- the series files ----------------------------------------------------------------------------------------------
NAMES=$(echo "$SERIES" | awk 'NF {print $1}')
[ -n "$NAMES" ] || die "the series is empty"
for f in "$PDIR"/[0-9][0-9]_*.patch; do
  [ -e "$f" ] || continue
  echo "$NAMES" | grep -qx "$(basename "$f")" || die "$(basename "$f") is in $PDIR but not in the series (APPLY_ORDER.md): a patch nobody listed is not applied"
done
sha() { if command -v sha256sum > /dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }
while read -r n h; do
  [ -n "$n" ] || continue
  [ -f "$PDIR/$n" ] || die "$PDIR/$n is missing"
  [ "$(sha "$PDIR/$n")" = "$h" ] || die "$n: SHA-256 $(sha "$PDIR/$n") is not the recorded $h (the patch changed after review)"
done <<< "$SERIES"
for a in $AWAITING; do
  echo "$NAMES" | grep -qx "$a" || die "$a is listed as awaiting review but is not in the series"
done

E3A=$(echo "$NAMES" | grep E3A | head -n 1)
[ -n "$E3A" ] || die "no E3A patch in the series"
E3A_KEY=$(sed -n 's/^+export G4_SELFCHECK_KEY="\${G4_SELFCHECK_KEY:-\(PR2\/s[0-9]*\)}".*/\1/p' "$PDIR/$E3A" | head -n 1)
[ -n "$E3A_KEY" ] || die "$E3A does not set G4_SELFCHECK_KEY"
[ "$KEY" = "$E3A_KEY" ] || die "--selfcheck-key $KEY differs from the key $E3A_KEY that $E3A writes (P-200 (3)): a user decision
(change and re-review the E3A patch, or E3 option B: G4_SELFCHECK_KEY passed by hand); nothing applied"

# ---- touched files must equal HEAD (work tree and index) -----------------------------------------------------------
PATHS=$(while read -r n h; do [ -n "$n" ] && git apply --numstat "$PDIR/$n" | cut -f3-; done <<< "$SERIES" | sort -u)
[ -n "$PATHS" ] || die "the series touches no file"
DIRTY=$(echo "$PATHS" | tr '\n' '\0' | xargs -0 $G diff --name-only HEAD -- 2> /dev/null; \
        echo "$PATHS" | tr '\n' '\0' | xargs -0 $G diff --cached --name-only HEAD -- 2> /dev/null)
[ -z "$DIRTY" ] || die "a file the series touches differs from HEAD (work tree or index); commit or restore it first:
$(echo "$DIRTY" | sort -u)"

# ---- sequential check in a temporary index built from HEAD ---------------------------------------------------------
HEAD_SHA=$(git rev-parse HEAD) || die "no HEAD"
TMPIDX=$(mktemp) || die "mktemp"
GIT_INDEX_FILE=$TMPIDX git read-tree HEAD || die "git read-tree HEAD into a temporary index failed"
i=0
while read -r n h; do
  [ -n "$n" ] || continue
  i=$((i + 1))
  if ! ERR=$(GIT_INDEX_FILE=$TMPIDX git apply --cached --check "$PDIR/$n" 2>&1); then
    if [ "$i" = 1 ] && GIT_INDEX_FILE=$TMPIDX git apply --cached --check -R "$PDIR/$n" > /dev/null 2>&1; then
      die "$n does not apply on HEAD $HEAD_SHA, but applies in reverse: the series looks already applied; nothing was changed"
    fi
    die "$n does not apply after the patches before it (HEAD $HEAD_SHA); nothing was changed:
$ERR"
  fi
  GIT_INDEX_FILE=$TMPIDX git apply --cached "$PDIR/$n" 2> /dev/null || die "$n: git apply --cached failed in the temporary index; nothing was changed"
  # every new file must not exist untracked in the work tree (git apply --cached cannot see it)
  for f in $(git apply --summary "$PDIR/$n" | sed -n 's/^ create mode [0-7]* //p'); do
    [ -e "$f" ] && die "$n creates $f, which already exists in the work tree; nothing was changed"
  done
  echo "check OK   $n"
done <<< "$SERIES"
rm -f "$TMPIDX"; TMPIDX=
N=$i
for a in $AWAITING; do echo "NOTE: $a is AWAITING REVIEW (P-204 (3)): applying the series is refused until the review is recorded"; done
if [ "$CHECK_ONLY" = 1 ]; then
  echo "$N patch(es) apply in order on HEAD $HEAD_SHA (key $KEY); --check: nothing was changed"
  exit 0
fi

# ---- apply for real (index and work tree) --------------------------------------------------------------------------
[ -z "$AWAITING" ] || die "awaiting review: $(echo $AWAITING). Record the review and remove the name from AWAITING_REVIEW_REAL in a reviewed
commit, or drop the patch from the series (SERIES_REAL, patches/APPLY_ORDER.md); nothing was changed"
DONE=
while read -r n h; do
  [ -n "$n" ] || continue
  if ! ERR=$(git apply --index --check "$PDIR/$n" 2>&1) || ! ERR=$(git apply --index "$PDIR/$n" 2>&1); then
    echo "FAILED: $n did not apply for real after the check passed:" >&2
    echo "$ERR" >&2
    if [ -n "$DONE" ]; then
      echo "Applied before it (staged, not committed), revert in reverse order only on the user's decision:" >&2
      for d in $(echo "$DONE" | tac 2> /dev/null || echo "$DONE" | tail -r); do echo "  git apply -R --index $PDIR/$d" >&2; done
    fi
    exit 1
  fi
  DONE="$DONE$n"$'\n'
  echo "applied $n"
done <<< "$SERIES"
echo "$N patch(es) applied in order on HEAD $HEAD_SHA (git apply --index: staged, not committed):"
$G diff --cached --stat HEAD | tail -n 40
echo "Next (experiments/E9_scored_g4/patches/APPLY_ORDER.md): the per-patch tests listed there, then the freeze commit"
echo "(the user approves it). This script does not commit."
exit 0
