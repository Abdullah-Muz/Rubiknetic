#!/bin/bash
# D58 offline analysis (records only; NO simulation): D51's six offline RCA scripts (copies in this folder) on a chosen
# pilot's records (gap G-8). WSL, from anywhere:
#   bash experiments/D58_pr3_rca/tools/run_offline.sh --out DIR [--pilot PR2|PR3] [--results DIR] [TRIALS]
#     --pilot     PR2 (default) or PR3; the label in the tables' `set` column and the summary keys
#     --out       output folder (required; must not exist; never under pilot_r2/ or pilot_r3/); tables/,
#                 results/summary.json and RUN_INFO.txt are written there
#     --results   absolute record folder (default: /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2,
#                 or pilot_r3/run/results/PR3 for PR3)
#     TRIALS      commas and/or spaces (default: PR2 the six finished records s28151-s28156, D51's default;
#                 PR3 the whole block s28163-s28172); sorted, duplicates refused
#   PR2 with D51's six (or ten) records reproduces D51's committed tables and summary byte for byte.
# Refusals (exit 2, before any Python runs; pilot_cfg.py repeats them in every script):
#   * an unknown option or pilot, an empty trial list, a duplicate, an id outside the pilot's range
#     (PR2 s28151-s28199 without the PR3 block, which D51 accepted; PR3 s28163-s28172);
#   * PR3: the PR3 marker does not exist (pilot_r3/logs/PILOT_DONE of the record folder; existence check only, never
#     read), for every trial list, or a PR3 run.py / run_pilot.sh process is alive;
#   * PR2: a trial outside the six finished records while pilot_r2/logs/PILOT_DONE is absent (as D51);
#   * --out missing, existing, or under pilot_r2/ / pilot_r3/; a record folder under the other pilot's folder.
#   A record folder with no pilot_r2/pilot_r3 component (synthetic tests) is guarded by $D58_PILOT_DONE instead.
#   PR3 interrupted or abandoned (no PILOT_DONE; review finding 8, added after PR3 launched and before any PR3 record
#   was read): D58_RUN_ENDED=<declaration written by tools/post_pr3.sh --declare-ended> is accepted in its place.
#   PR3 with PILOT_DONE (ruling V8, added 2026-12-23 after start 2 was killed, before any PR3 record was opened): the
#   highest start log must have its "start<k> exit N" line and no runner may be alive (run_ended.py --pilot-ended;
#   D58_PROC replaces /proc in tests).
#   One missing record or a harness-exception record stops the tables (extract_tables.py raises): run again with
#   an explicit TRIALS list without those tours and a NEW --out, and state the omitted tours (review finding 11).
# Exit codes: 0 done; 2 refused; anything else: an analysis script failed (its name is printed before it runs).
# Tests: experiments/D58_pr3_rca/tools/test_offline_tools.py (D58_PY and D58_PS replace the fixed values).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=${D58_PY:-/home/fwdev/.venvs/rubiknetic/bin/python}
PSCMD=${D58_PS:-ps -eo pid,ppid,args}
E9=/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4
SCRIPTS="extract_tables.py history_scan.py closure_settle.py closure_pose.py turn_pose.py analyse.py"
die() { echo "REFUSED: $*" >&2; exit 2; }

PILOT=PR2; OUT=; RESULTS=; RAW=(); GOT_ARG=0
while [ $# -gt 0 ]; do
  case "$1" in
    --pilot) [ $# -ge 2 ] || die "--pilot needs a value"; PILOT=$2; shift 2;;
    --out) [ $# -ge 2 ] || die "--out needs a value"; OUT=$2; shift 2;;
    --results) [ $# -ge 2 ] || die "--results needs a value"; RESULTS=$2; shift 2;;
    -h|--help) sed -n '2,28p' "$0"; exit 0;;
    -*) die "unknown option $1";;
    *) GOT_ARG=1; for t in ${1//,/ }; do RAW+=("$t"); done; shift;;
  esac
done
case "$PILOT" in
  PR2) PDIR=pilot_r2; RE='^s281(5[1-9]|6[0-2]|7[3-9]|[89][0-9])$'; RANGE="s28151-s28199 without the PR3 block s28163-s28172"
       DEFAULT="s28151 s28152 s28153 s28154 s28155 s28156"; OPEN="$DEFAULT";;
  PR3) PDIR=pilot_r3; RE='^s281(6[3-9]|7[0-2])$'; RANGE=s28163-s28172
       DEFAULT="s28163 s28164 s28165 s28166 s28167 s28168 s28169 s28170 s28171 s28172"; OPEN="";;
  *) die "--pilot must be PR2 or PR3 (got '$PILOT')";;
esac
[ -n "$RESULTS" ] || RESULTS=$E9/$PDIR/run/results/$PILOT
case "$RESULTS" in /*) ;; *) die "--results must be an absolute path (got '$RESULTS')";; esac
RESULTS=${RESULTS%/}
[ -n "$OUT" ] || die "--out DIR is required"
case "/$OUT/" in */pilot_r2/*|*/pilot_r3/*) die "--out $OUT lies under pilot_r2/ or pilot_r3/";; esac
[ ! -e "$OUT" ] || die "$OUT exists (outputs are never overwritten)"
for other in pilot_r2 pilot_r3; do
  [ "$other" = "$PDIR" ] && continue
  case "/$RESULTS/" in */$other/*) die "$PILOT mode with a record folder under $other/: $RESULTS";; esac
done
if [ "$GOT_ARG" = 1 ] && [ ${#RAW[@]} -eq 0 ]; then die "an empty trial list was given"; fi
for t in "${RAW[@]+"${RAW[@]}"}"; do
  [[ "$t" =~ $RE ]] || die "trial '$t' is not a $PILOT trial id $RANGE"
done
if [ ${#RAW[@]} -gt 0 ]; then
  LIST=$(printf '%s\n' "${RAW[@]}" | sort)
  DUP=$(printf '%s\n' "$LIST" | uniq -d | tr '\n' ' ')
  [ -z "$DUP" ] || die "duplicate trial(s): $DUP"
  LIST=$(printf '%s\n' "$LIST" | tr '\n' ' ' | sed 's/ $//')
else
  LIST=$DEFAULT
fi
# the marker that guards the record folder (pilot_cfg.marker_for): <...>/pilot_rN/logs/PILOT_DONE, else $D58_PILOT_DONE
case "$RESULTS/" in
  */$PDIR/*) R2="$RESULTS/"; MARKER="${R2%/$PDIR/*}/$PDIR/logs/PILOT_DONE";;   # the last pilot_rN component
  *) MARKER=${D58_PILOT_DONE:-};;
esac
NEED=
for t in $LIST; do case " $OPEN " in *" $t "*) ;; *) NEED="$NEED $t";; esac; done
if [ -n "$NEED" ]; then
  [ -n "$MARKER" ] || die "trial(s)$NEED need a PILOT_DONE marker and none applies to $RESULTS"
  if [ "$PILOT" = PR3 ] && [ -n "${D58_RUN_ENDED:-}" ]; then    # no PILOT_DONE, or a dead start (V8 review H2)
    "$PY" -B "$HERE/run_ended.py" "$D58_RUN_ENDED" "$(dirname "$MARKER")" >&2 || die "trial(s)$NEED: D58_RUN_ENDED is not a valid declaration for this run"
  elif [ ! -e "$MARKER" ]; then
    die "trial(s)$NEED: $MARKER does not exist ($PILOT has not ended)"
  elif [ "$PILOT" = PR3 ]; then     # ruling V8 (2026-12-23): PILOT_DONE stays after a manual resume; no proof alone
    "$PY" -B "$HERE/run_ended.py" --pilot-ended "$(dirname "$MARKER")" --proc "${D58_PROC:-/proc}" >&2 \
      || die "trial(s)$NEED: $MARKER exists but PR3 has not ended (ruling V8; see above)"
  fi
  PSOUT=$($PSCMD) && [ -n "$PSOUT" ] || die "the process list could not be read ($PSCMD); nothing opened"   # review 2, finding 8
  RUNNING=$(printf '%s\n' "$PSOUT" | D58_RE='(^|[ /])run\.py( |$)|run_pilot\.sh' awk 'NR > 1 && $0 ~ ENVIRON["D58_RE"]')
  [ -z "$RUNNING" ] || die "a run.py / run_pilot.sh process is alive:
$RUNNING"
fi
CSV=$(echo "$LIST" | tr ' ' ',')
mkdir -p "$(dirname "$OUT")"
mkdir "$OUT"
OUT=$(cd "$OUT" && pwd)
printf 'D58 offline analysis (D51 methods; records only; no simulation)\ntools: %s\npilot: %s\nrecords: %s\ntrials: %s\nstarted_utc: %s\n' \
  "$HERE" "$PILOT" "$RESULTS" "$CSV" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$OUT/RUN_INFO.txt"
cd "$HERE"
echo "pilot: $PILOT; trials: $CSV; records: $RESULTS; out: $OUT"
for s in $SCRIPTS; do
  echo "== $s"
  D58_PILOT=$PILOT D58_TRIALS=$CSV D58_RESULTS=$RESULTS D58_OUT=$OUT "$PY" -B "$s" > /dev/null
done
echo "tables/ and results/summary.json written in $OUT"
