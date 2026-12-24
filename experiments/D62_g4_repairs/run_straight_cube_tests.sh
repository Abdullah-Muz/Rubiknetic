#!/bin/bash
# D62: how much of a large twist goes away with a straight cube? One replay after another, in the foreground (UNSCORED, DIAGNOSTIC state edits; one start on 2026-12-24 failed while saving, page section 10).
#   bash run_straight_cube_tests.sh --dry-run                      checks machine and inputs; starts nothing
#   bash run_straight_cube_tests.sh --straight --approval P-NNN    the test: first the quarter turn s28156 t2 (shortest, does not count) as a trial of the whole way, then the half turns
#                                                                  s28156 t4, s28160 t8, s28154 t4 and t6. The reading is printed once, at the very end.
#                                                                  P-NNN: the row in the MAIN tree's docs/DECISION_LOG.md with the user's yes; its text is in C5_X4_READINGS_BEFORE_RUN.md
#   bash run_straight_cube_tests.sh --x4                           D51's X4 as prepared (P-208 (1), after PR3 by P-209)
# Before every job it refuses (exit 2) while another run of THIS project is active; other projects are named and ignored. It needs 5 GB available memory.
# Stop: Ctrl-C. Start the same command again: finished jobs are skipped, an interrupted job begins from its start; what it left is renamed "__interrupted_<time>", unread.
# A copy whose simulation crashes costs only that copy. A copy that cannot be SAVED stops everything at once (exit 7). After each turn its files are checked, without printing a value.
# Outputs: experiments/D51_pr2_rca/out/ of the worktree g4-pr2-rca (not committed); logs in out/straight_cube/.
set -u
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
CODE=/mnt/c/dev/Rubiknetic_wt_pr2_code
MAIN=/mnt/c/dev/Rubiknetic
LOGS=${SC_LOGS:-/mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/straight_cube}
PY=${SC_PY:-/home/fwdev/.venvs/rubiknetic/bin/python}
PROC=${SC_PROC:-/proc}
FREE=${SC_FREE:-free -m}
MIN_MB=5000
USED="P-219"          # rows for one run whose start has been made (2026-12-24, no reading)
DECISIONS=${SC_DECISIONS:-$MAIN/docs/DECISION_LOG.md}
usage() { sed -n '2,13p' "$0"; exit 2; }
DRY=0; A=; C=; ROW=
while [ $# -gt 0 ]; do case "$1" in --dry-run) DRY=1;; --straight) A="s28156_t2 s28156_t4 s28160_t8 s28154_t4 s28154_t6";; --x4) C=x4;; --approval) ROW=${2:-}; shift;; *) usage;; esac; shift; done
JOBS=$(echo $A $C)
if [ -z "$JOBS" ]; then [ "$DRY" = 1 ] && JOBS="s28156_t2 s28156_t4 s28160_t8 s28154_t4 s28154_t6 x4" || usage; fi
approved() {  # exactly one row of that number, naming the test, with the status cell APPROVED (USER DECISION date), no "not approved" and no unfilled <...>
  local r
  [[ "$ROW" =~ ^P-[0-9]+$ ]] || { echo "REFUSED: --straight needs --approval P-NNN"; return 1; }
  case " $USED " in *" $ROW "*) echo "REFUSED: $ROW was for one run, and that start has been made"; return 1;; esac
  r=$(grep -E "^\| $ROW \|" "$DECISIONS" 2> /dev/null | tr -d '\r')
  [ -n "$r" ] && [ "$(echo "$r" | wc -l)" = 1 ] || { echo "REFUSED: $DECISIONS does not have exactly one row $ROW"; return 1; }
  echo "$r" | grep -q "straight-cube test" || { echo "REFUSED: $ROW does not name the straight-cube test"; return 1; }
  echo "$r" | grep -qE '\| \*\*APPROVED \(USER DECISION 20[0-9]{2}-[0-9]{2}-[0-9]{2}\)\*\* \|[[:space:]]*$' || { echo "REFUSED: the status of $ROW is not **APPROVED (USER DECISION yyyy-mm-dd)**"; return 1; }
  ! echo "$r" | grep -qiE "not approved|<[^>]*>" || { echo "REFUSED: $ROW says \"not approved\" or still has an unfilled <...>"; return 1; }
}
if [ -n "$A" ] && { [ "$DRY" = 0 ] || [ -n "$ROW" ]; }; then approved || exit 2; echo "approval row $ROW: found"
elif [ "$DRY" = 1 ]; then echo "approval row: NOT CHECKED (give --straight --approval P-NNN); without it --straight will not start"; fi

mine() {  # is process $1 this script or a child of it?
  local q=$1
  while [ "${q:-0}" -gt 1 ] 2> /dev/null; do [ "$q" = $$ ] && return 0; q=$(awk '/^PPid:/ {print $2}' "$PROC/$q/status" 2> /dev/null || echo 0); done
  return 1
}
ours() {  # running programs of this project, except this script and its parents: Python, the launchers, the queue
  local own=" $$ " p=$$ d c w
  while [ "$p" -gt 1 ] 2> /dev/null; do p=$(awk '/^PPid:/ {print $2}' "$PROC/$p/status" 2> /dev/null || echo 0); own="$own$p "; done
  for d in "$PROC"/[0-9]*; do
    p=${d##*/}; case "$own" in *" $p "*) continue;; esac
    c=$(tr '\0' ' ' < "$d/cmdline" 2> /dev/null) || continue
    [ -n "$c" ] || continue
    case "$c" in *python*|*run_pilot.sh*|*after_pilot_queue.sh*|*run_candidate.sh*|*run_stage0.sh*|*run_smoke.sh*|*run_straight_cube_tests.sh*) ;; *) continue;; esac
    w=$(readlink "$d/cwd" 2> /dev/null || true)
    mine "$p" && continue
    if echo "$c $w" | grep -qi rubiknetic; then      # a run: MuJoCo loaded, or a name that is about to load it; unit tests and reports without MuJoCo do not count
      if grep -qs libmujoco "$d/maps" || echo "$c" | grep -qE '(^|[ /])(run|seq_tour|replay[a-z0-9_]*|x_t18_variants|straight_cube_tests|make_tour_gif|calib[a-z_]*)\.py|run_pilot\.sh|after_pilot_queue\.sh|run_candidate\.sh|run_stage0\.sh|run_smoke\.sh|run_straight_cube_tests\.sh'; then
        echo "OURS $p $w $(echo "$c" | cut -c1-110)"
      fi
    elif grep -qs libmujoco "$d/maps"; then echo "OTHER $p $w $(echo "$c" | cut -c1-80)"; fi
  done
}
ready() {
  local l why=0 n av
  l=$(ours)
  echo "$l" | grep '^OTHER' | sed 's/^OTHER/  other project, ignored:/' || true
  if echo "$l" | grep -q '^OURS'; then echo "REFUSED: another run of this project is active:"; echo "$l" | grep '^OURS'; why=1; fi
  n=$(ls "$MAIN"/experiments/E9_scored_g4/pilot_r3/run/results/PR3/s*.json 2> /dev/null | wc -l)      # ten finished records, not the file PILOT_DONE, which was written too early
  [ "$n" -ge 10 ] || { echo "REFUSED: round 3 has only $n of 10 records"; why=1; }
  av=$($FREE | awk '/^Mem:/ {print $7}')
  [ "${av:-0}" -ge "$MIN_MB" ] || { echo "REFUSED: only ${av:-?} MB available, $MIN_MB needed"; why=1; }
  return $why
}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$CODE/src
if [ "$DRY" = 1 ]; then
  ready; r=$?
  "$PY" -B "$HERE/straight_cube_tests.py" dry; d=$?
  for j in $JOBS; do [ -f "$LOGS/$j.ok" ] && echo "job $j: done" || echo "job $j: would run"; done
  [ "$r" = 0 ] && [ "$d" = 0 ] && { echo "READY"; exit 0; }
  echo "NOT READY"; exit 2
fi
mkdir -p "$LOGS"
exec 9> "$LOGS/.lock"; flock -n 9 || { echo "REFUSED: this script is already running"; exit 2; }
CHILD=; AGAIN=
stop() { trap - INT TERM; [ -n "$CHILD" ] && { pkill -TERM -P "$CHILD" 2> /dev/null; kill -TERM "$CHILD" 2> /dev/null; wait "$CHILD" 2> /dev/null; }; echo "INTERRUPTED; start the same command again"; exit 3; }
trap stop INT TERM
for j in $JOBS; do
  [ -f "$LOGS/$j.ok" ] && { echo "$(date -u +%FT%TZ) $j: done already"; continue; }
  ready || exit 2
  "$PY" -B "$HERE/straight_cube_tests.py" dry --turn "$j" || exit 2
  if [ -e "$LOGS/$j.log" ]; then old="$j.log__interrupted_$(date -u +%Y%m%dT%H%M%SZ)"; mv -n "$LOGS/$j.log" "$LOGS/$old" && echo "moved aside unread: $old"; fi
  echo "$(date -u +%FT%TZ) $j: START (log: $LOGS/$j.log)"
  cd "$CODE" || exit 2
  nice -n 10 "$PY" -B -u "$HERE/straight_cube_tests.py" run --turn "$j" >> "$LOGS/$j.log" 2>&1 9>&- < /dev/null &
  CHILD=$!; wait "$CHILD"; rc=$?; CHILD=
  echo "$(date -u +%FT%TZ) $j: END exit $rc"
  if [ "$rc" = 4 ] && [ ! -f "$LOGS/$j.killed" ]; then      # a copy was killed from outside; one more try at the next start, the other jobs go on
    date -u +%FT%TZ > "$LOGS/$j.killed"; AGAIN="$AGAIN $j"; continue
  fi
  [ "$rc" = 7 ] && { echo "STOPPED: $j: a copy could not be saved, see the lines NOT SAVED in $LOGS/$j.log; nothing further was started"; exit 7; }
  if [ "$rc" = 0 ]; then "$PY" -B "$HERE/straight_cube_tests.py" check --turn "$j" || { echo "STOPPED: $j: its files are not complete; nothing further was started"; exit 7; }; fi
  case "$rc" in 0|4) date -u +%FT%TZ > "$LOGS/$j.ok";; *) echo "STOPPED: $j: the unchanged turn failed, see $LOGS/$j.log; nothing further was started"; exit 1;; esac
done
[ -z "$AGAIN" ] || { echo "ONE MORE TRY: a copy was killed from outside in:$AGAIN. Start the same command again. No reading before that."; exit 4; }
[ -n "$C" ] && "$PY" -B /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/x_t18_variants.py analyse --variant x4      # D51's own reading of X4
"$PY" -B "$HERE/straight_cube_tests.py" analyse | tee "$LOGS/reading.json"
[ "${PIPESTATUS[0]}" = 0 ] || { echo "THE READING FAILED; all turns are done and saved. Give the same command again: only the reading is made"; exit 1; }
