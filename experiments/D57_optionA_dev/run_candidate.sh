#!/bin/bash
# D57 option-A development launcher (UNSCORED, PROPOSAL; written 2026-12-20; NOT RUN). One candidate on N development
# seeds, paired against the current controller (OFF) on the same seeds, one MuJoCo job at a time. From a WSL terminal:
#   bash /mnt/c/dev/Rubiknetic_wt_optA/experiments/D57_optionA_dev/run_candidate.sh --candidate C [options]
#   ... --list | --dry-run | --help
# Candidates (DECISION_TABLE.md): off (baseline only), A1, A2, A4 (controller hooks, seq_tour_dev.py), A5 (plans:
# --variant y2|ym2|yy2|x2|y2x2|all2), A3p (plans: --variant tie|tienew|max [--set pilot|all], tours with A1 on; A1's parameters
# with --param). Controller parameters: --param key=value, repeated; no defaults (opta_hooks.REQUIRED).
# Options: --block D1|A1S|D2 (default D1; A1S only for A1), --n N (first N seeds of the block), --stop-after K
#   (passed to every tour, ON and OFF alike), --wait-min N, --retry-failed.
# Jobs, in order (a job with <job>.ok is skipped; resumable):
#   identity          flag_off_identity.py (offline): seq_tour.py with OPTA None is the PR2 controller; must PASS
#   coverage_<label>  A3p / A5 only: dev_compile.py coverage (offline planner, no MuJoCo); exit 3 = FAIL stops here
#   compile_base      dev_compile.py compile --candidate off (PR2's compile settings) for the block's seeds
#   compile_<label>   A3p / A5 only: the candidate's plans
#   off_<seed>        seq_tour.py (unchanged command line) on the base plan: the OFF baseline, shared by every candidate
#   on_<label>_<seed> seq_tour_dev.py with the candidate (A5: --candidate off on the A5 plans)
#   eval_<label>      dev_eval.py: the pre-stated rules of DECISION_TABLE.md §4 -> out/<block>/eval_<label>.json
# Guards (as tools/after_pilot_queue.sh). Once at start (exit 2): flock on <out>/.lock; output not under
# experiments/E9_scored_g4/; robot model and magnet table reachable in this worktree (git-ignored; link or copy, as
# AFTER_PILOT_FAIL_PATH.md step 5). Before EVERY job (refusal exit 2; --wait-min re-checks every RC_POLL_S, default 60):
#   1. no PR2 / scored process (run.py, run_pilot.sh) and no other MuJoCo job of this project (seq_tour, replay,
#      replay_pr2, make_tour_gif, compile_batch, dev_compile, seq_tour_dev, mujoco in the arguments; libmujoco in
#      /proc/<pid>/maps), other than this launcher's own;
#   2. `free -g` available >= 5 GB.
# During every job: a watchdog reads `free -m` every RC_WATCH_S (default 30) s; available below 2048 MB stops the job's
# process tree (job failed, reason "memory guard"). After every job: any file under experiments/E9_scored_g4/pilot_r2/
# of the main tree newer than the job's start fails it. Stops at the first failure (exit 1); Ctrl-C / SIGTERM stops the
# running job (exit 3). Never commits, never merges, never writes under pilot_r2/.
# Log: <out>/queue.log, <job>.log, <job>.time (/usr/bin/time -v: peak RSS), <job>.ok / <job>.failed.
# Tests: test_run_candidate.py with RC_TEST=1 and the RC_* stand-ins (fake python, ps, free, /proc); in test mode no
# path under /mnt/c/dev is accepted for outputs.
set -euo pipefail
SELF=$(readlink -f "$0")
D57=$(dirname "$SELF")
WT=$(dirname "$(dirname "$D57")")
MIN_FREE_GB=5
MIN_RUN_MB=2048
TEST=${RC_TEST:-0}
MODEL_REL=third_party_cad/robot/generated/xarm7_g2_1305+.xml
TABLE_REL=experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz
if [ "$TEST" = 1 ]; then
  for v in RC_OUT RC_PY RC_PS RC_FREE RC_FREE_M RC_PROC RC_PR2DIR RC_WT; do
    [ -n "${!v:-}" ] || { echo "REFUSED: $v is required in test mode" >&2; exit 2; }
  done
  for v in RC_OUT RC_PR2DIR RC_WT; do
    case "$(readlink -m "${!v}")" in /mnt/c/dev*) echo "REFUSED: test mode with $v=${!v}" >&2; exit 2;; esac
  done
  OUT_ROOT=$RC_OUT; PY=$RC_PY; PSCMD=$RC_PS; FREECMD=$RC_FREE; FREEM=$RC_FREE_M; PROC=$RC_PROC
  PR2DIR=$RC_PR2DIR; MODEL_WT=$RC_WT; STAMP_SLEEP=0
else
  OUT_ROOT=$D57/out
  PY=/home/fwdev/.venvs/rubiknetic/bin/python
  PSCMD="ps -eo pid,ppid,args"; FREECMD="free -g"; FREEM="free -m"; PROC=/proc
  PR2DIR=/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2
  MODEL_WT=$WT; STAMP_SLEEP=1
fi
POLL_S=${RC_POLL_S:-60}; WATCH_S=${RC_WATCH_S:-30}
CAND=; BLOCK=D1; N=; STOP_AFTER=; VARIANT=; SET=pilot; WAIT_MIN=0; RETRY=0; MODE=run
PARAMS=()
usage() { echo "usage: $0 --candidate off|A1|A2|A4|A5|A3p [--param k=v ...] [--variant V] [--set pilot|all] [--block D1|A1S|D2] [--n N] [--stop-after K] [--wait-min N] [--retry-failed] [--list|--dry-run|--help]" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --candidate) [ $# -ge 2 ] || usage; CAND=$2; shift 2;;
    --param) [ $# -ge 2 ] || usage; [[ "$2" =~ ^[a-z_]+=[A-Za-z0-9_.+-]+$ ]] || { echo "REFUSED: --param $2" >&2; exit 2; }
             PARAMS+=("$2"); shift 2;;
    --variant) [ $# -ge 2 ] || usage; VARIANT=$2; shift 2;;
    --set) [ $# -ge 2 ] || usage; SET=$2; shift 2;;
    --block) [ $# -ge 2 ] || usage; BLOCK=$2; shift 2;;
    --n) [ $# -ge 2 ] || usage; N=$2; shift 2;;
    --stop-after) [ $# -ge 2 ] || usage; STOP_AFTER=$2; shift 2;;
    --wait-min) [ $# -ge 2 ] || usage; WAIT_MIN=$2; shift 2;;
    --retry-failed) RETRY=1; shift;;
    --list) MODE=list; shift;;
    --dry-run) MODE=dry; shift;;
    -h|--help) sed -n '2,36p' "$SELF"; exit 0;;
    *) usage;;
  esac
done
for v in N STOP_AFTER WAIT_MIN; do
  [ -z "${!v}" ] || [[ "${!v}" =~ ^[0-9]+$ ]] || { echo "REFUSED: --${v,,} takes a whole number" >&2; exit 2; }
done
case "$CAND" in
  off|A1|A2|A4) [ -z "$VARIANT" ] && [ "$SET" = pilot ] || { echo "REFUSED: --variant/--set are for A5 / A3p" >&2; exit 2; };;
  A5) [[ "$VARIANT" =~ ^(y2|ym2|yy2|x2|y2x2|all2)$ ]] && [ "$SET" = pilot ] || { echo "REFUSED: A5 needs --variant y2|ym2|yy2|x2|y2x2|all2" >&2; exit 2; }
      [ ${#PARAMS[@]} = 0 ] || { echo "REFUSED: A5 takes no --param (tours run the current controller)" >&2; exit 2; };;
  A3p) [[ "$VARIANT" =~ ^(tie|tienew|max)$ ]] && [[ "$SET" =~ ^(pilot|all)$ ]] || { echo "REFUSED: A3p needs --variant tie|tienew|max" >&2; exit 2; };;
  *) usage;;
esac
[ "$CAND" != off ] || [ ${#PARAMS[@]} = 0 ] || { echo "REFUSED: off takes no --param" >&2; exit 2; }
case "$BLOCK" in
  D1) LO=29875; HI=29880;; A1S) LO=29881; HI=29886;; D2) LO=29887; HI=29898;;
  *) echo "REFUSED: --block must be D1, A1S or D2" >&2; exit 2;;
esac
[ "$BLOCK" != A1S ] || [ "$CAND" = A1 ] || [ "$CAND" = off ] || { echo "REFUSED: block A1S is reserved for the A1 sweep" >&2; exit 2; }
SEEDS=$(seq $LO $HI)
[ -z "$N" ] || SEEDS=$(echo "$SEEDS" | head -n "$N")
[ -n "$SEEDS" ] || { echo "REFUSED: no seeds" >&2; exit 2; }
CSV=$(echo $SEEDS | tr ' ' ',')

# label: candidate + variant + params (job and folder names)
LABEL=$CAND
[ -z "$VARIANT" ] || LABEL="${LABEL}_${VARIANT}"
[ "$CAND" != A3p ] || LABEL="${LABEL}_${SET}"
PLABEL=$LABEL                                     # plan label: candidate + variant (+ set), without controller params
for p in "${PARAMS[@]+"${PARAMS[@]}"}"; do LABEL="${LABEL}_$(echo "$p" | tr '=.+-' 'p___')"; done
OUT=$OUT_ROOT/$BLOCK${STOP_AFTER:+_sa$STOP_AFTER}       # a --stop-after run never shares its OFF baseline with a full run
SA=; [ -z "$STOP_AFTER" ] || SA="--stop-after $STOP_AFTER"
ENVP="env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$WT/src"
PARGS=; for p in "${PARAMS[@]+"${PARAMS[@]}"}"; do PARGS="$PARGS --param $p"; done
hold_of() { if [ $(( $1 % 2 )) = 0 ]; then echo c1; else echo straddle; fi; }

JOBS="identity"
case "$CAND" in A5|A3p) JOBS="$JOBS coverage_$PLABEL";; esac
JOBS="$JOBS compile_base"
case "$CAND" in A5|A3p) JOBS="$JOBS compile_$PLABEL";; esac
for s in $SEEDS; do JOBS="$JOBS off_$s"; done
if [ "$CAND" != off ]; then
  for s in $SEEDS; do JOBS="$JOBS on_${LABEL}_$s"; done
  JOBS="$JOBS eval_$LABEL"
fi

job_cmd() {
  local j=$1 s
  case "$j" in
    identity) echo "cd $WT && $ENVP $PY -B $D57/flag_off_identity.py --out $OUT/identity.json";;
    coverage_*) echo "cd $WT && $ENVP $PY -B $D57/dev_compile.py coverage --candidate $CAND --variant $VARIANT --set $SET --out $OUT/coverage_$PLABEL.json";;
    compile_base) echo "cd $WT && $ENVP $PY -B -u $D57/dev_compile.py compile --candidate off --seeds $CSV --keep $OUT/plans/base";;
    compile_*) echo "cd $WT && $ENVP $PY -B -u $D57/dev_compile.py compile --candidate $CAND --variant $VARIANT --set $SET --seeds $CSV --keep $OUT/plans/$PLABEL";;
    off_*) s=${j#off_}
      echo "cd $WT && $ENVP $PY -B -u $WT/experiments/D28_g4_planner/seq_tour.py --seed $s --hold $(hold_of "$s") --plan $OUT/plans/base/seq_$((s + 500000)).json --out $OUT/tours/off --tag off $SA";;
    on_*) s=${j##*_}
      local plan=$OUT/plans/base cand=$CAND
      case "$CAND" in A5) plan=$OUT/plans/$PLABEL; cand=off;; A3p) plan=$OUT/plans/$PLABEL; cand=A1;; esac
      echo "cd $WT && $ENVP $PY -B -u $D57/seq_tour_dev.py --candidate $cand$PARGS -- --seed $s --hold $(hold_of "$s") --plan $plan/seq_$((s + 500000)).json --out $OUT/tours/$LABEL --tag $LABEL $SA";;
    eval_*)
      local extra=
      case "$CAND" in A5) extra="--plans $OUT/plans/$PLABEL --a5-variant $VARIANT";; A3p) extra="--plans $OUT/plans/$PLABEL";; esac
      echo "cd $WT && $ENVP $PY -B $D57/dev_eval.py --candidate $CAND --on $OUT/tours/$LABEL --on-tag $LABEL --off $OUT/tours/off --off-tag off --seeds $CSV $extra --out $OUT/eval_$LABEL.json";;
  esac
}
heavy() { case "$1" in compile_*|off_*|on_*) return 0;; esac; return 1; }
status_of() { if [ -f "$OUT/$1.ok" ]; then echo done; elif [ -f "$OUT/$1.failed" ]; then echo failed; else echo pending; fi; }

if [ "$MODE" = list ]; then
  for j in $JOBS; do printf '%-28s %-8s %s\n' "$j" "$(status_of "$j")" "$(job_cmd "$j")"; done
  exit 0
fi

now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
log() { echo "$(now) $*" | tee -a "$OUT/queue.log"; }
die() { echo "REFUSED: $*" >&2; [ -d "$OUT" ] && echo "$(now) REFUSED $*" >> "$OUT/queue.log"; exit 2; }
gates() {
  local ps; ps=$($PSCMD)
  local me=$$ mine; mine=$(echo "$ps" | awk -v me=$me 'NR > 1 && ($1 == me || $2 == me) {print $1}' | tr '\n' ' ')
  local busy; busy=$(echo "$ps" | RC_RE='(^|[ /])run\.py( |$)|run_pilot\.sh|seq_tour|replay(_pr2)?\.py|make_tour_gif\.py|compile_batch\.py|dev_compile\.py|mujoco' \
    awk -v me=$me 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["RC_RE"]')
  [ -z "$busy" ] || echo "another PR2 / MuJoCo job is running: $(echo "$busy" | tr '\n' ';')"
  local maps; maps=$(grep -l libmujoco "$PROC"/[0-9]*/maps 2> /dev/null | sed "s#^$PROC/##; s#/maps\$##" | grep -vxF -e "$me" $(for p in $mine; do echo "-e $p"; done) | tr '\n' ' ' || true)
  [ -z "$maps" ] || echo "process(es) with libmujoco loaded: $maps"
  local av; av=$($FREECMD | awk '/^Mem:/ {print $7}')
  if ! [[ "$av" =~ ^[0-9]+$ ]]; then echo "cannot read 'available' from $FREECMD"
  elif [ "$av" -lt "$MIN_FREE_GB" ]; then echo "only $av GB available (free -g), need $MIN_FREE_GB"; fi
}
wait_gates() {
  local t0 why; t0=$(date +%s)
  while :; do
    why=$(gates)
    [ -z "$why" ] && return 0
    [ $(( $(date +%s) - t0 )) -ge $(( WAIT_MIN * 60 )) ] && die "$1 not started: $(echo "$why" | tr '\n' ' ')"
    log "WAIT $1: $(echo "$why" | tr '\n' ' ')"
    sleep "$POLL_S"
  done
}

if [ "$MODE" = dry ]; then
  why=$(gates); [ -z "$why" ] && echo "machine ready" || echo "NOT READY: $why"
  for j in $JOBS; do printf '%-28s %-8s %s\n' "$j" "$(status_of "$j")" "$(job_cmd "$j")"; done
  exit 0
fi

# ---- once at start ------------------------------------------------------------------------------------------------
E9=$(dirname "$PR2DIR")
case "$(readlink -m "$OUT")/" in "$(readlink -m "$E9")"/*) die "output $OUT is under $E9";; esac
[ -r "$MODEL_WT/$MODEL_REL" ] || die "robot model not reachable: $MODEL_WT/$MODEL_REL (git-ignored: link the main tree's third_party_cad)"
[ -r "$MODEL_WT/$TABLE_REL" ] || die "magnet table not reachable: $MODEL_WT/$TABLE_REL (git-ignored: copy the main tree's tables folder)"
mkdir -p "$OUT"
exec 9> "$OUT/.lock"
flock -n 9 || die "another run_candidate.sh holds $OUT/.lock"
if [ "$RETRY" = 0 ]; then
  for j in $JOBS; do [ ! -f "$OUT/$j.failed" ] || die "$j failed before ($OUT/$j.failed): look first; rerun with --retry-failed"; done
fi

CHILD=; WATCH=
kill_tree() { local c; for c in $(pgrep -P "$1" 2> /dev/null); do kill_tree "$c"; done; kill -TERM "$1" 2> /dev/null || true; }
on_signal() {
  trap - INT TERM
  [ -z "$WATCH" ] || kill "$WATCH" 2> /dev/null || true
  [ -z "$CHILD" ] || kill_tree "$CHILD"
  log "INTERRUPTED ${CUR:-} (signal; no .ok written)"
  exit 3
}
trap on_signal INT TERM
watchdog() {  # $1 = job pid: stop its tree when available memory drops below MIN_RUN_MB
  while kill -0 "$1" 2> /dev/null; do
    local m; m=$($FREEM | awk '/^Mem:/ {print $7}')
    if [[ "$m" =~ ^[0-9]+$ ]] && [ "$m" -lt "$MIN_RUN_MB" ]; then
      echo "memory guard: $m MB available < $MIN_RUN_MB" > "$OUT/$CUR.memguard"
      kill_tree "$1"; return 0
    fi
    sleep "$WATCH_S"
  done
}
log "START candidate=$CAND label=$LABEL block=$BLOCK seeds=$CSV stop_after=${STOP_AFTER:-none} jobs: $JOBS; pid $$; test_mode $TEST"
for j in $JOBS; do
  CUR=$j
  if [ -f "$OUT/$j.ok" ]; then log "SKIP $j (recorded success)"; continue; fi
  if [ -f "$OUT/$j.failed" ]; then
    ts=$(date -u +%Y%m%dT%H%M%SZ)
    mv "$OUT/$j.failed" "$OUT/$j.failed.prev-$ts"; [ ! -f "$OUT/$j.log" ] || mv "$OUT/$j.log" "$OUT/$j.log.prev-$ts"
    log "RETRY $j"
  fi
  if heavy "$j"; then wait_gates "$j"; fi
  cmd=$(job_cmd "$j")
  rm -f "$OUT/$j.memguard"
  touch "$OUT/$j.start"; sleep "$STAMP_SLEEP"
  t_start=$(now); s0=$(date +%s)
  log "BEGIN $j cmd: $cmd"
  set +e
  /usr/bin/time -v -o "$OUT/$j.time" bash -c "$cmd" > "$OUT/$j.log" 2>&1 < /dev/null &
  CHILD=$!
  if heavy "$j"; then watchdog "$CHILD" & WATCH=$!; fi
  wait "$CHILD"; rc=$?
  [ -z "$WATCH" ] || { kill "$WATCH" 2> /dev/null; wait "$WATCH" 2> /dev/null; }
  set -e
  CHILD=; WATCH=
  wall=$(( $(date +%s) - s0 ))
  peak=$(sed -n 's/^[[:space:]]*Maximum resident set size (kbytes): //p' "$OUT/$j.time" 2> /dev/null | head -1)
  wrote=$(find "$PR2DIR" -newer "$OUT/$j.start" -print 2> /dev/null | head -5 | tr '\n' ' ' || true)
  line="job=$j exit=$rc start=$t_start wall_s=$wall peak_rss_kb=${peak:-unknown} cmd=$cmd"
  if [ "$rc" = 0 ] && [ -z "$wrote" ] && [ ! -f "$OUT/$j.memguard" ]; then
    echo "$line" > "$OUT/$j.ok"
    log "END $j exit=0 wall_s=$wall peak_rss_kb=${peak:-unknown}"
  else
    why="exit $rc"
    [ -z "$wrote" ] || why="$why; files under $PR2DIR newer than the start: $wrote"
    [ ! -f "$OUT/$j.memguard" ] || why="$why; $(cat "$OUT/$j.memguard")"
    echo "$line reason=$why" > "$OUT/$j.failed"
    log "END $j FAILED ($why); later jobs not started"
    exit 1
  fi
done
log "DONE candidate=$CAND label=$LABEL: every job has a recorded success"
exit 0
