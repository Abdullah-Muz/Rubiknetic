#!/bin/bash
# D51 offline analysis (records only; no simulation). WSL, from the repository root:
#   bash experiments/D51_pr2_rca/run_offline.sh
#       the six finished records s28151-s28156 (P-203), in place (tables/, results/summary.json)
#   bash experiments/D51_pr2_rca/run_offline.sh --out-name D51_pr2_rca_t10 s28151,s28152,...,s28160
#       a trial list (commas and/or spaces; sorted, duplicates refused): the analysis scripts are copied to
#       experiments/<name>/ (a sibling of this folder, so their relative paths hold) and run there, so the committed
#       six-tour tables here stay as they are. <name> must start with D51_pr2_rca_ and must not exist yet.
# Refusals (exit 2, before any Python runs):
#   * a trial that is not s28151-s28199 (PR2 seeds and their compile draws), or a duplicate;
#   * a trial outside the six finished records while experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE is absent
#     (existence check only; the file is not read) or while a PR2 run.py / run_pilot.sh process is alive;
#   * a list other than the six without --out-name (the committed tables would be overwritten);
#   * --out-name not of the form D51_pr2_rca_<letters, digits, _>, or an existing destination.
# Exit codes: 0 done; 2 refused; anything else: an analysis script failed (its name is printed before it runs).
# Tests: experiments/D51_pr2_rca/test_run_offline.py (D51_PY, D51_PILOT_DONE and D51_PS replace the fixed values).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
cd "$HERE"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=${D51_PY:-/home/fwdev/.venvs/rubiknetic/bin/python}
PILOT_DONE=${D51_PILOT_DONE:-/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE}
PSCMD=${D51_PS:-ps -eo pid,ppid,args}
SIX="s28151 s28152 s28153 s28154 s28155 s28156"
SCRIPTS="extract_tables.py history_scan.py closure_settle.py closure_pose.py turn_pose.py analyse.py"
die() { echo "REFUSED: $*" >&2; exit 2; }

OUT_NAME=; RAW=(); GOT_ARG=0
while [ $# -gt 0 ]; do
  case "$1" in
    --out-name) [ $# -ge 2 ] || die "--out-name needs a value"; OUT_NAME=$2; shift 2;;
    -h|--help) sed -n '2,17p' "$0"; exit 0;;
    -*) die "unknown option $1";;
    *) GOT_ARG=1; for t in ${1//,/ }; do RAW+=("$t"); done; shift;;
  esac
done
if [ "$GOT_ARG" = 1 ] && [ ${#RAW[@]} -eq 0 ]; then die "an empty trial list was given"; fi
for t in "${RAW[@]}"; do
  [[ "$t" =~ ^s281(5[1-9]|[6-9][0-9])$ ]] || die "trial '$t' is not a PR2 trial id s28151-s28199"
done
if [ ${#RAW[@]} -gt 0 ]; then
  LIST=$(printf '%s\n' "${RAW[@]}" | sort)
  DUP=$(printf '%s\n' "$LIST" | uniq -d | tr '\n' ' ')
  [ -z "$DUP" ] || die "duplicate trial(s): $DUP"
  LIST=$(printf '%s\n' "$LIST" | tr '\n' ' ' | sed 's/ $//')
else
  LIST=$SIX
fi
NEW=
for t in $LIST; do case " $SIX " in *" $t "*) ;; *) NEW="$NEW $t";; esac; done
if [ -n "$NEW" ]; then
  [ -e "$PILOT_DONE" ] || die "trial(s)$NEW are outside the six finished records and $PILOT_DONE does not exist (PR2 has not ended)"
  RUNNING=$($PSCMD | D51_RE='(^|[ /])run\.py( |$)|run_pilot\.sh' awk 'NR > 1 && $0 ~ ENVIRON["D51_RE"]')
  [ -z "$RUNNING" ] || die "a PR2 run.py / run_pilot.sh process is alive:
$RUNNING"
fi
RUN=$HERE
if [ -n "$OUT_NAME" ]; then
  [[ "$OUT_NAME" =~ ^D51_pr2_rca_[A-Za-z0-9_]+$ ]] || die "--out-name must look like D51_pr2_rca_<letters, digits, _>"
  RUN=$(dirname "$HERE")/$OUT_NAME
  [ ! -e "$RUN" ] || die "$RUN exists (outputs are never overwritten; choose another --out-name)"
elif [ "$LIST" != "$SIX" ]; then
  die "the list ($LIST) is not the six finished records: give --out-name so the committed tables stay"
fi
CSV=$(echo "$LIST" | tr ' ' ',')
if [ "$RUN" != "$HERE" ]; then
  mkdir "$RUN"
  for s in $SCRIPTS; do cp "$HERE/$s" "$RUN/$s"; done
  printf 'D51 offline analysis copy (records only; no simulation)\nsource: %s\ntrials: %s\nstarted_utc: %s\n' \
    "$HERE" "$CSV" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$RUN/RUN_INFO.txt"
  cd "$RUN"
fi
echo "trials: $CSV; folder: $RUN"
for s in $SCRIPTS; do
  echo "== $s"; D51_PR2_TRIALS=$CSV $PY -B $s > /dev/null
done
echo "tables/ and results/summary.json written in $RUN"
