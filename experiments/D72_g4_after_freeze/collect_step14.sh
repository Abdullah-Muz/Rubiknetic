#!/usr/bin/env bash
# Step 14 of FREEZE_PROCEDURE_R4.md: copies the evidence of the G4 freeze into the repository. Run in WSL, by hand, after step 13 has ended:
#
#   bash collect_step14.sh [--failed] SOURCE TARGET WORDS
#
# SOURCE  the work folder ($HOME/g4_scored_prep); only read
# TARGET  a folder that does not exist yet (experiments/D72_g4_after_freeze/evidence)
# WORDS   a file OUTSIDE the repository, one private word per line (names, other projects); none of them may occur in the copies
# --failed  for a step 13 that has ended and not passed: copies the same files, and FAILED.txt says what is wrong. Without it such a step is refused.
#
# Exit 0: copied. Exit 1: refused, nothing left behind. It starts nothing, runs no git and reads no result of a scored tour.
set -u -o pipefail
export LC_ALL=C
FREEZE=caa08d32bbc847d142f4116644d160e6597dde91
SKELETON=91630a1803e7610eb1759a566d01a4653299f21a844639df5f7fe1d4c9405122

no() { echo "REFUSED: $*" >&2; exit 1; }
sha() { sha256sum < "$1" | cut -d' ' -f1; }
FAILED=0; [ "${1:-}" = --failed ] && { FAILED=1; shift; }
[ $# = 3 ] || { sed -n '2,12p' "$0" >&2; exit 1; }
S=$1; T=$2; WORDS=$3; W=$S/step13; L=$W/step13.log
[ -f "$L" ] || no "no $L"
[ ! -e "$T" ] || no "$T is there already"
[ -d "$(dirname "$T")" ] || no "no folder $(dirname "$T")"
grep -q '[^[:space:]]' "$WORDS" 2>/dev/null || no "the file of private words $WORDS is missing or empty"
[ "$(tr -d '\000' < "$WORDS" | wc -c)" = "$(wc -c < "$WORDS")" ] || no "the file of private words is not plain text (UTF-16?): none of its words would be found"

# 1. never copied without these three, not even with --failed: the step has ended, at the freeze commit, and the skeleton is the one of the text
case "$(grep -v '^[[:space:]]*$' "$L" | tail -n 1)" in "STEP 13 END "*) ;; *) no "the last line of step13.log is not STEP 13 END: still running, or broken off" ;; esac
[ "$(grep -c '^STEP 13 START ' "$L")" = 1 ] || no "step13.log does not have exactly one STEP 13 START"
[ "$(grep '^HEAD ' "$L")" = "HEAD $FREEZE" ] || no "step13.log was not made at the freeze commit $FREEZE"
[ "$(sha "$S/skeleton.json")" = "$SKELETON" ] || no "skeleton.json does not have the sha256 $SKELETON"

# 2. all three checks have passed (STEP13_READING_RULES.md)
BAD=()
for j in indep_clean indep_poison indep_compare regress regress_compare "freeze tests"; do
  x=$(grep "^== $j exit " "$L" | sed "s/^== $j exit //; s/ .*//")
  [ "$x" = 0 ] || BAD+=("$j: exit '$(echo $x)' instead of one exit 0")
done
n=$(grep -cE '^== .* exit ' "$L"); [ "$n" = 6 ] || BAD+=("$n exit lines instead of 6")
grep -q '^REFUSED' "$L" && BAD+=("step13.log has a line with REFUSED")
has() { grep -qE -- "$2" "$1" 2>/dev/null || BAD+=("${1#"$S"/}: $3"); }
has "$W/indep_compare.log" '^INDEP_COMPARE .*"first_diff_step": null.*"pass": true\}' "independence not passed"
for m in clean poison; do
  has "$W/indep/indep_$m.json" '"harness_error": null' "harness_error"
  has "$W/indep/indep_$m.json" '"handoffs_completed": 2,' "ended before handoff 2"
done
has "$W/regress_compare.log" '^CMP_PREFIX .*"pass": true\}' "regression not passed"
has "$W/regress.log" '^TOUR_DONE .*"harness_error": null' "harness_error"
F=$W/freeze_tests/freeze_tests.log
has "$F" '^FREEZE TESTS RESULT: PASS;' "freeze tests not passed"
has "$F" "^commit: $FREEZE\$" "freeze tests at another commit"
n=$(grep -cE '^=== group [A-Z0-9]+: pytest exit 0, end ' "$F" 2>/dev/null); [ "$n" = 6 ] || BAD+=("$n of 6 test processes with exit 0")
if [ ${#BAD[@]} -gt 0 ]; then
  [ $FAILED = 1 ] || no "step 13 has not passed: $(printf '%s; ' "${BAD[@]}")"
elif [ $FAILED = 1 ]; then no "--failed, but everything has passed"; fi

# 3. the copies. TMP lies beside TARGET and becomes TARGET at the very end
TMP=$(mktemp -d "$(dirname "$T")/.collect14.XXXXXX") || no "cannot write beside $T"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/step13/indep" "$TMP/step13/regress" "$TMP/step13/freeze_tests"
: > "$TMP/ORIGINALS.sha256"
orig() { echo "$(sha "$S/$1")  $1" >> "$TMP/ORIGINALS.sha256"; }
gone() { [ $FAILED = 1 ] || no "missing: $1"; echo "missing: $1" >> "$TMP/FAILED.txt"; }
plain() { [ -f "$S/$1" ] || { gone "$1"; return 0; }; orig "$1"; cp "$S/$1" "$TMP/$1" || no "copy of $1"; }
# packed, because a later seed search reads plain JSON as tours that have been flown, and reads nothing that ends in .gz
packed() { [ -f "$S/$1" ] || { gone "$1"; return 0; }; orig "$1"; sed -E 's#"third_party_cad/[^"]*"#"third_party_cad/(name left out)"#' "$S/$1" | gzip -n -9 > "$TMP/$1.gz" || no "packing of $1"; }
# the checksum alone: the arrays (git has the same bytes, README.md), and the XML of the tests, which names the computer
named() { [ -f "$S/$1" ] || { gone "$1"; return 0; }; orig "$1"; }
for f in seed_search.json seed_search.log provenance_report.json skeleton.json; do packed "$f"; done
for f in provenance.log step13/STEP13_READING_RULES.md step13/step13.log step13/{indep_clean,indep_poison,indep_compare,regress,regress_compare}.log \
         step13/indep/indep_{clean,poison}.json step13/regress/tour_29899_c1.json step13/freeze_tests/{freeze_tests.log,groups.json}; do plain "$f"; done
for g in G1 G2 G3 REST PLANS OFFLINE; do plain "step13/freeze_tests/pytest_$g.txt"; named "step13/freeze_tests/junit_$g.xml"; done
for f in step13/indep/indep_{clean,poison}.npz step13/regress/{trace,signals}_29899_c1.npz; do named "$f"; done
[ ${#BAD[@]} = 0 ] || printf '%s\n' "${BAD[@]}" >> "$TMP/FAILED.txt"

# 4. nothing private in the copies, the packed ones included
PRIVATE=$(mktemp) || no "no temporary file"; trap 'rm -rf "$TMP" "$PRIVATE"' EXIT
words() { sed $'1s/^\xef\xbb\xbf//; s/^[[:space:]]*//; s/[[:space:]]*$//' "$WORDS" | grep .; hostname | grep .; echo OneDrive; }      # without what an editor of Windows adds: a mark at the beginning, CR, blanks
words > "$PRIVATE" && [ "$(wc -l < "$PRIVATE")" = "$(words | wc -l)" ] && [ "$(wc -l < "$PRIVATE")" -ge 3 ] || no "the list of private words could not be made"
HOME_W='([A-Za-z]:|/mnt/[A-Za-z]|/[A-Za-z])[\\/]+(Users|Documents and Settings)[\\/]'      # C:\Users\, C:\\Users\\ as JSON writes it, C:/Users/, /mnt/c/Users/, /c/Users/
MAIL='[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}'
while IFS= read -r f; do
  case "$f" in *.gz) t=$(mktemp) && gzip -dc "$f" > "$t" || no "cannot look into ${f#"$TMP"/}" ;; *) t=$f ;; esac
  hit=$( { grep -aniF -f "$PRIVATE" "$t"; grep -aniE "$HOME_W" "$t"; grep -anE "$MAIL" "$t"; } | head -n 1 | cut -d: -f1)
  [ "$t" = "$f" ] || [ -n "$hit" ] || hit=$(grep -an 'third_party_cad/' "$t" | grep -v 'third_party_cad/(name left out)' | head -n 1 | cut -d: -f1)
  [ "$t" = "$f" ] || rm -f "$t"
  [ -z "$hit" ] || no "something private in ${f#"$TMP"/}, line $hit"
done < <(find "$TMP" -type f)

# 5. the checksums of the copies as they lie here, then the folder gets its name
(cd "$TMP" && find . -type f ! -name SHA256SUMS | sed 's#^\./##' | sort | xargs -d '\n' sha256sum > SHA256SUMS && sha256sum --quiet -c SHA256SUMS) || no "checksums"
chmod 755 "$TMP"; mv "$TMP" "$T" || no "cannot make $T"
echo "COPIED: $(wc -l < "$T/SHA256SUMS") files into $T; outcome of step 13: $([ $FAILED = 1 ] && echo 'NOT PASSED, see FAILED.txt' || echo 'all three passed')"
