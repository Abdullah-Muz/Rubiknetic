#!/bin/bash
# D57 option-A development launcher (UNSCORED, PROPOSAL; written 2026-12-20, revision 1 the same day; NOT RUN). One
# candidate on N development seeds, paired against the current controller (OFF) on the same seeds, one MuJoCo job at a
# time. From a WSL terminal:
#   bash /mnt/c/dev/Rubiknetic_wt_optA/experiments/D57_optionA_dev/run_candidate.sh --candidate C [options]
#   ... --list | --dry-run | --help
# Candidates (DECISION_TABLE.md): off (baseline only), A1, A2, A4 (controller hooks, seq_tour_dev.py), A5 (plans:
# --variant y2|ym2|yy2|x2|y2x2|all2), A3p (plans: --variant tie|tienew|max [--set pilot|all], tours with A1 on; A1's
# parameters with --param). Controller parameters: --param key=value, repeated; no defaults (opta_hooks.REQUIRED).
# Options: --block D1|A1S|D2 (default D1), --n N (first N seeds of the block), --stop-after K|a4:x_only|a4:all
#   (K passed to every tour, ON and OFF alike; a4:<scope> = the A4 sweep's per-seed stop, block A1S only),
#   --wait-min N, --retry-failed.
# Blocks: A1S is for the A1 and A4 sweeps (and their OFF baselines) only; A4 on A1S needs --stop-after a4:<scope>
#   equal to its scope (DECISION_TABLE.md section 4, review M1). D2 (reused development seeds, not held out) runs a
#   label only after that label's D1 eval is PASS with the same ON and eval code hashes; OFF on D2 only after some D1
#   PASS (section 2, review M5).
# Jobs, in order (a job with <job>.ok is skipped, except identity, which re-runs at every launch; resumable):
#   identity          flag_off_identity.py --manifest <PR2 MANIFEST.json> (offline): seq_tour.py with OPTA None is the
#                     PR2 controller, the 447 other table files have PR2 blobs, the git-ignored artifacts have the
#                     manifest's sha256; must PASS
#   coverage_<label>  A3p / A5 only: dev_compile.py coverage (offline planner, no MuJoCo); exit 3 = FAIL stops here
#   compile_base      dev_compile.py compile --candidate off (PR2's compile settings) for the block's seeds
#   compile_<label>   A3p / A5 only: the candidate's plans
#   stops_a4<scope>   --stop-after a4:<scope> only: sweep.py stops (offline) -> per-seed stop-after; exit 3 = fewer
#                     than 4 seeds with an in-scope turn (A4 not tried)
#   off_<seed>        seq_tour.py (unchanged command line) on the base plan: the OFF baseline, shared by every candidate
#   on_<label>_<seed> seq_tour_dev.py with the candidate (A5: --candidate off on the A5 plans)
#   eval_<label>      dev_eval.py: the pre-stated rules of DECISION_TABLE.md section 4 -> out/<block>/eval_<label>.json
# Guards (as tools/after_pilot_queue.sh, plus revision 1). Once at start (exit 2): flock on <out>/.lock; output not
# under experiments/E9_scored_g4/; the pilot_r2 folder and its run/results/MANIFEST.json exist (read only); robot
# model, gripper calibration and magnet table reachable in this worktree (git-ignored; link or copy, as
# AFTER_PILOT_FAIL_PATH.md step 5); the machine-wide lock file exists (below); every recorded success has the current
# code version of its group (review M7); the D2 rule. Before EVERY heavy job (refusal exit 2; --wait-min re-checks
# every RC_POLL_S, default 60), while holding the machine-wide lock:
#   0. the machine-wide lock (review M4): flock on the D51 queue's own lock file
#      /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/queue/.lock, opened read-only (never created),
#      held from the gate check to the job's end; after_pilot_queue.sh holds it for its whole run;
#   1. no PR2 / scored process (run.py, run_pilot.sh), no queue (after_pilot_queue.sh, option_test.sh, another
#      run_candidate.sh) and no other MuJoCo job (seq_tour, replay*.py, x_t18_variants.py, make_tour_gif,
#      compile_batch, dev_compile, mujoco in the arguments; libmujoco in /proc/<pid>/maps), other than this
#      launcher's own process tree (by ancestry). Every WSL process counts, whichever project; Windows-side processes
#      and the host's memory outside WSL are not seen (review m4);
#   2. `free -g` available >= 5 GB.
# During every heavy job: a watchdog reads `free -m` every RC_WATCH_S (default 30) s; available below 2048 MB stops the
# job's process tree (job failed, reason "memory guard"). After every job: any file under
# experiments/E9_scored_g4/pilot_r2/ of the main tree newer than the job's start fails it. Stops at the first failure
# (exit 1); Ctrl-C / SIGTERM stops the running job (exit 3). Never commits, never merges, never writes under pilot_r2/
# or under the D51 worktree.
# Log: <out>/queue.log, <job>.log, <job>.time (/usr/bin/time -v: peak RSS), <job>.ok / <job>.failed (each with
# code_group, code_sha1 and head), <job>.code (sha1 of every file of the job's code group and of the artifacts).
# Tests: test_run_candidate.py with RC_TEST=1 and the RC_* stand-ins (fake python, ps, free, /proc, lock, code root);
# in test mode no path under /mnt/c/dev is accepted for outputs.
set -euo pipefail
SELF=$(readlink -f "$0")
D57=$(dirname "$SELF")
WT=$(dirname "$(dirname "$D57")")
MIN_FREE_GB=5
MIN_RUN_MB=2048
TEST=${RC_TEST:-0}
MODEL_REL=third_party_cad/robot/generated/xarm7_g2_1305+.xml
CALIB_REL=third_party_cad/robot/generated/xarm7_g2_1305+_gripper_calibration.json
TABLE_REL=experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz
if [ "$TEST" = 1 ]; then
  for v in RC_OUT RC_PY RC_PS RC_FREE RC_FREE_M RC_PROC RC_PR2DIR RC_WT RC_GLOBAL_LOCK RC_CODE_ROOT; do
    [ -n "${!v:-}" ] || { echo "REFUSED: $v is required in test mode" >&2; exit 2; }
  done
  for v in RC_OUT RC_PR2DIR RC_WT RC_GLOBAL_LOCK RC_CODE_ROOT; do
    case "$(readlink -m "${!v}")" in /mnt/c/dev*) echo "REFUSED: test mode with $v=${!v}" >&2; exit 2;; esac
  done
  OUT_ROOT=$RC_OUT; PY=$RC_PY; PSCMD=$RC_PS; FREECMD=$RC_FREE; FREEM=$RC_FREE_M; PROC=$RC_PROC
  PR2DIR=$RC_PR2DIR; MODEL_WT=$RC_WT; STAMP_SLEEP=0; GLOBAL_LOCK=$RC_GLOBAL_LOCK; CODE_ROOT=$RC_CODE_ROOT
else
  OUT_ROOT=$D57/out
  PY=/home/fwdev/.venvs/rubiknetic/bin/python
  PSCMD="ps -eo pid,ppid,args"; FREECMD="free -g"; FREEM="free -m"; PROC=/proc
  PR2DIR=/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2
  MODEL_WT=$WT; STAMP_SLEEP=1; CODE_ROOT=$WT
  GLOBAL_LOCK=/mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/queue/.lock
fi
MANIFEST=$PR2DIR/run/results/MANIFEST.json
POLL_S=${RC_POLL_S:-60}; WATCH_S=${RC_WATCH_S:-30}
CAND=; BLOCK=D1; N=; STOP_AFTER=; VARIANT=; SET=pilot; WAIT_MIN=0; RETRY=0; MODE=run
PARAMS=()
usage() { echo "usage: $0 --candidate off|A1|A2|A4|A5|A3p [--param k=v ...] [--variant V] [--set pilot|all] [--block D1|A1S|D2] [--n N] [--stop-after K|a4:x_only|a4:all] [--wait-min N] [--retry-failed] [--list|--dry-run|--help]" >&2; exit 2; }
refuse() { echo "REFUSED: $*" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --candidate) [ $# -ge 2 ] || usage; CAND=$2; shift 2;;
    --param) [ $# -ge 2 ] || usage; [[ "$2" =~ ^[a-z_]+=[A-Za-z0-9_.+-]+$ ]] || refuse "--param $2"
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
    -h|--help) sed -n '2,52p' "$SELF"; exit 0;;
    *) usage;;
  esac
done
for v in N WAIT_MIN; do
  [ -z "${!v}" ] || [[ "${!v}" =~ ^[0-9]+$ ]] || refuse "--${v,,} takes a whole number"
done
[ -z "$STOP_AFTER" ] || [[ "$STOP_AFTER" =~ ^([0-9]+|a4:(x_only|all))$ ]] || refuse "--stop-after takes a whole number or a4:x_only|a4:all"
case "$CAND" in
  off|A1|A2|A4) [ -z "$VARIANT" ] && [ "$SET" = pilot ] || refuse "--variant/--set are for A5 / A3p";;
  A5) [[ "$VARIANT" =~ ^(y2|ym2|yy2|x2|y2x2|all2)$ ]] && [ "$SET" = pilot ] || refuse "A5 needs --variant y2|ym2|yy2|x2|y2x2|all2"
      [ ${#PARAMS[@]} = 0 ] || refuse "A5 takes no --param (tours run the current controller)";;
  A3p) [[ "$VARIANT" =~ ^(tie|tienew|max)$ ]] && [[ "$SET" =~ ^(pilot|all)$ ]] || refuse "A3p needs --variant tie|tienew|max";;
  *) usage;;
esac
[ "$CAND" != off ] || [ ${#PARAMS[@]} = 0 ] || refuse "off takes no --param"
case "$BLOCK" in
  D1) LO=29875; HI=29880;; A1S) LO=29881; HI=29886;; D2) LO=29887; HI=29898;;
  *) refuse "--block must be D1, A1S or D2";;
esac
A4STOP=; SFX=
case "$STOP_AFTER" in
  a4:*) A4STOP=${STOP_AFTER#a4:}; SFX=_a4$A4STOP;;
  "") ;;
  *) SFX=_sa$STOP_AFTER;;
esac
# A1S: the A1 and A4 sweeps only (review M1); A4 there runs the pre-stated per-seed stop
[ "$BLOCK" != A1S ] || [[ "$CAND" =~ ^(off|A1|A4)$ ]] || refuse "block A1S is reserved for the A1 and A4 sweeps"
if [ -n "$A4STOP" ]; then
  [ "$BLOCK" = A1S ] || refuse "--stop-after a4:<scope> is the A4 sweep's stop (block A1S only)"
  [[ "$CAND" =~ ^(off|A4)$ ]] || refuse "--stop-after a4:<scope> is for A4 and its OFF baseline"
  [ "$CAND" = off ] || printf '%s\n' "${PARAMS[@]}" | grep -qx "scope=$A4STOP" || refuse "--stop-after a4:$A4STOP needs --param scope=$A4STOP"
fi
[ "$BLOCK" != A1S ] || [ "$CAND" != A4 ] || [ -n "$A4STOP" ] || refuse "A4 on A1S runs the pre-stated sweep: --stop-after a4:<scope>"
SEEDS=$(seq $LO $HI)
[ -z "$N" ] || SEEDS=$(echo "$SEEDS" | head -n "$N")
[ -n "$SEEDS" ] || refuse "no seeds"
CSV=$(echo $SEEDS | tr ' ' ',')

# label: candidate + variant + params (job and folder names)
LABEL=$CAND
[ -z "$VARIANT" ] || LABEL="${LABEL}_${VARIANT}"
[ "$CAND" != A3p ] || LABEL="${LABEL}_${SET}"
PLABEL=$LABEL                                     # plan label: candidate + variant (+ set), without controller params
for p in "${PARAMS[@]+"${PARAMS[@]}"}"; do LABEL="${LABEL}_$(echo "$p" | tr '=.+-' 'p___')"; done
OUT=$OUT_ROOT/$BLOCK$SFX                          # a --stop-after run never shares its OFF baseline with a full run
SA=; [ -z "$STOP_AFTER" ] || [ -n "$A4STOP" ] || SA="--stop-after $STOP_AFTER"
ENVP="env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$WT/src"
PARGS=; for p in "${PARAMS[@]+"${PARAMS[@]}"}"; do PARGS="$PARGS --param $p"; done
hold_of() { if [ $(( $1 % 2 )) = 0 ]; then echo c1; else echo straddle; fi; }

JOBS="identity"
case "$CAND" in A5|A3p) JOBS="$JOBS coverage_$PLABEL";; esac
JOBS="$JOBS compile_base"
case "$CAND" in A5|A3p) JOBS="$JOBS compile_$PLABEL";; esac
[ -z "$A4STOP" ] || JOBS="$JOBS stops_a4$A4STOP"
for s in $SEEDS; do JOBS="$JOBS off_$s"; done
if [ "$CAND" != off ]; then
  for s in $SEEDS; do JOBS="$JOBS on_${LABEL}_$s"; done
  JOBS="$JOBS eval_$LABEL"
fi

# per-seed stop for the A4 sweep: "" = left out, "--stop-after ?" = not known before the stops job ran
sa_of() {
  if [ -z "$A4STOP" ]; then echo "$SA"; return; fi
  if [ ! -f "$OUT/stops.txt" ]; then echo "--stop-after ?"; return; fi
  local k; k=$(awk -v s="$1" '$1 == s {print $2}' "$OUT/stops.txt")
  [ -z "$k" ] || echo "--stop-after $k"
}
eval_seeds() {
  if [ -n "$A4STOP" ] && [ -f "$OUT/stops.txt" ]; then awk '{print $1}' "$OUT/stops.txt" | paste -sd, -; else echo "$CSV"; fi
}
job_cmd() {
  local j=$1 s sa
  case "$j" in
    identity) echo "cd $WT && $ENVP $PY -B $D57/flag_off_identity.py --manifest $MANIFEST --out $OUT/identity.json";;
    coverage_*) echo "cd $WT && $ENVP $PY -B $D57/dev_compile.py coverage --candidate $CAND --variant $VARIANT --set $SET --out $OUT/coverage_$PLABEL.json";;
    compile_base) echo "cd $WT && $ENVP $PY -B -u $D57/dev_compile.py compile --candidate off --seeds $CSV --keep $OUT/plans/base";;
    compile_*) echo "cd $WT && $ENVP $PY -B -u $D57/dev_compile.py compile --candidate $CAND --variant $VARIANT --set $SET --seeds $CSV --keep $OUT/plans/$PLABEL";;
    stops_*) echo "cd $WT && $ENVP $PY -B $D57/sweep.py stops --plans $OUT/plans/base --scope $A4STOP --seeds $CSV --out $OUT/stops.json --txt $OUT/stops.txt";;
    off_*) s=${j#off_}; sa=$(sa_of "$s")
      if [ -n "$A4STOP" ] && [ -z "$sa" ]; then echo "echo seed $s left out of the A4 sweep: no in-scope turn in its base plan"; return; fi
      echo "cd $WT && $ENVP $PY -B -u $WT/experiments/D28_g4_planner/seq_tour.py --seed $s --hold $(hold_of "$s") --plan $OUT/plans/base/seq_$((s + 500000)).json --out $OUT/tours/off --tag off $sa";;
    on_*) s=${j##*_}; sa=$(sa_of "$s")
      if [ -n "$A4STOP" ] && [ -z "$sa" ]; then echo "echo seed $s left out of the A4 sweep: no in-scope turn in its base plan"; return; fi
      local plan=$OUT/plans/base cand=$CAND
      case "$CAND" in A5) plan=$OUT/plans/$PLABEL; cand=off;; A3p) plan=$OUT/plans/$PLABEL; cand=A1;; esac
      echo "cd $WT && $ENVP $PY -B -u $D57/seq_tour_dev.py --candidate $cand$PARGS -- --seed $s --hold $(hold_of "$s") --plan $plan/seq_$((s + 500000)).json --out $OUT/tours/$LABEL --tag $LABEL $sa";;
    eval_*)
      local extra=
      case "$CAND" in A5) extra="--plans $OUT/plans/$PLABEL --a5-variant $VARIANT";; A3p) extra="--plans $OUT/plans/$PLABEL";; esac
      echo "cd $WT && $ENVP $PY -B $D57/dev_eval.py --candidate $CAND --on $OUT/tours/$LABEL --on-tag $LABEL --off $OUT/tours/off --off-tag off --seeds $(eval_seeds) $extra --out $OUT/eval_$LABEL.json";;
  esac
}
heavy() { case "$1" in compile_*|off_*|on_*) return 0;; esac; return 1; }
group_of() { case "$1" in identity|coverage_*|stops_*) echo offline;; compile_*|off_*) echo off;; on_*) echo on;; eval_*) echo eval;; esac; }
status_of() { if [ -f "$OUT/$1.ok" ]; then echo done; elif [ -f "$OUT/$1.failed" ]; then echo failed; else echo pending; fi; }

# ---- code version per job (review M7; git does not work in WSL for this worktree: file hashes) ---------------------
D57REL=experiments/D57_optionA_dev
files_of() {
  case "$1" in
    offline) echo "$D57REL/flag_off_identity.py $D57REL/dev_compile.py $D57REL/dev_seeds.py $D57REL/sweep.py experiments/D51_pr2_rca/py_blobs_2276c24.tsv";;
    off) echo "experiments/D28_g4_planner/seq_tour.py $D57REL/dev_compile.py $D57REL/dev_seeds.py experiments/D51_pr2_rca/py_blobs_2276c24.tsv";;
    on) echo "$(files_of off) $D57REL/opta_hooks.py experiments/D52_receive_squaring/a2_match.py $D57REL/seq_tour_dev.py";;
    eval) echo "$D57REL/dev_eval.py experiments/D52_receive_squaring/a2_match.py $D57REL/dev_compile.py $D57REL/dev_seeds.py $D57REL/sweep.py";;
  esac
}
manifest_of() {   # "sha1  path" per file of the group (code under CODE_ROOT), then the git-ignored artifacts (MODEL_WT)
  local f
  for f in $(files_of "$1"); do
    if [ -r "$CODE_ROOT/$f" ]; then echo "$(sha1sum < "$CODE_ROOT/$f" | cut -c1-40)  $f"; else echo "MISSING  $f"; fi
  done
  for f in $MODEL_REL $CALIB_REL $TABLE_REL; do
    if [ -r "$MODEL_WT/$f" ]; then echo "$(sha1sum < "$MODEL_WT/$f" | cut -c1-40)  artifact:$f"; else echo "MISSING  artifact:$f"; fi
  done
}
git_head() {      # the worktree's HEAD from its gitdir, no git call; "unknown" if it cannot be read
  local g=$CODE_ROOT/.git d h r c
  [ -f "$g" ] || { echo unknown; return 0; }
  d=$(sed -n 's/^gitdir: //p' "$g" | tr -d '\r')
  case "$d" in [A-Za-z]:/*) d="/mnt/$(echo "${d:0:1}" | tr 'A-Z' 'a-z')${d:2}";; esac
  [ -r "$d/HEAD" ] || { echo unknown; return 0; }
  h=$(tr -d '\r' < "$d/HEAD")
  case "$h" in
    ref:*) r=${h#ref: }; c=$d
      [ ! -f "$d/commondir" ] || c="$d/$(tr -d '\r' < "$d/commondir")"
      if [ -f "$c/$r" ]; then h=$(tr -d '\r' < "$c/$r"); else h=$(awk -v r="$r" '$2 == r {print $1}' "$c/packed-refs" 2> /dev/null || true); fi
      echo "${h:-unknown}@${r}";;
    *) echo "$h";;
  esac
}
declare -A MAN SHA
code_versions() {
  local g
  for g in offline off on eval; do
    MAN[$g]=$(manifest_of "$g")
    SHA[$g]=$(printf '%s\n' "${MAN[$g]}" | sha1sum | cut -c1-40)
  done
}
recorded_sha() { sed -n 's/.* code_sha1=\([0-9a-f]\{40\}\).*/\1/p' "$1" 2> /dev/null | head -1; }

if [ "$MODE" = list ]; then
  for j in $JOBS; do printf '%-28s %-8s %s\n' "$j" "$(status_of "$j")" "$(job_cmd "$j")"; done
  exit 0
fi

now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
log() { echo "$(now) $*" | tee -a "$OUT/queue.log"; }
die() { echo "REFUSED: $*" >&2; [ -d "$OUT" ] && echo "$(now) REFUSED $*" >> "$OUT/queue.log"; exit 2; }
RC_RE='(^|[ /])run\.py( |$)|run_pilot\.sh|seq_tour|replay[A-Za-z0-9_]*\.py|x_t18_variants\.py|make_tour_gif\.py|compile_batch\.py|dev_compile\.py|after_pilot_queue\.sh|option_test\.sh|run_candidate\.sh|mujoco'
gates() {
  local ps; ps=$($PSCMD)
  local me=$$ mine
  # this launcher's own process tree, by ancestry (command substitutions and the watchdog are subshells with the
  # launcher's arguments)
  mine=" $(echo "$ps" | awk -v me="$me" 'NR > 1 {pp[$1] = $2} END {for (p in pp) {q = p; n = 0; while (q != "" && q != me && n < 64) {q = pp[q]; n++} if (q == me) print p}}' | tr '\n' ' ') $me "
  local busy; busy=$(echo "$ps" | RC_RE="$RC_RE" RC_MINE="$mine" awk 'NR > 1 && index(ENVIRON["RC_MINE"], " " $1 " ") == 0 && $0 ~ ENVIRON["RC_RE"]')
  [ -z "$busy" ] || echo "another PR2 / queue / MuJoCo job is running: $(echo "$busy" | tr '\n' ';')"
  local maps p out=
  maps=$(grep -l libmujoco "$PROC"/[0-9]*/maps 2> /dev/null | sed "s#^$PROC/##; s#/maps\$##" || true)
  for p in $maps; do case "$mine" in *" $p "*) ;; *) out="$out $p";; esac; done
  [ -z "$out" ] || echo "process(es) with libmujoco loaded:$out"
  local av; av=$($FREECMD | awk '/^Mem:/ {print $7}')
  if ! [[ "$av" =~ ^[0-9]+$ ]]; then echo "cannot read 'available' from $FREECMD"
  elif [ "$av" -lt "$MIN_FREE_GB" ]; then echo "only $av GB available (free -g), need $MIN_FREE_GB"; fi
}
lock_state() {
  if [ ! -f "$GLOBAL_LOCK" ]; then echo "absent"; elif ( exec 7< "$GLOBAL_LOCK" && flock -n 7 ) 2> /dev/null; then echo "free"; else echo "held"; fi
}
wait_gates() {    # returns holding the machine-wide lock (fd 8)
  local t0 why; t0=$(date +%s)
  while :; do
    if flock -n 8; then
      why=$(gates)
      [ -z "$why" ] && return 0
      flock -u 8
    else
      why="machine-wide lock $GLOBAL_LOCK is held (after_pilot_queue.sh or another run_candidate.sh)"
    fi
    [ $(( $(date +%s) - t0 )) -ge $(( WAIT_MIN * 60 )) ] && die "$1 not started: $(echo "$why" | tr '\n' ' ')"
    log "WAIT $1: $(echo "$why" | tr '\n' ' ')"
    sleep "$POLL_S"
  done
}

if [ "$MODE" = dry ]; then
  why=$(gates); [ -z "$why" ] && echo "machine ready" || echo "NOT READY: $why"
  echo "machine-wide lock $GLOBAL_LOCK: $(lock_state)"
  for j in $JOBS; do printf '%-28s %-8s %s\n' "$j" "$(status_of "$j")" "$(job_cmd "$j")"; done
  exit 0
fi

# ---- once at start ------------------------------------------------------------------------------------------------
E9=$(dirname "$PR2DIR")
case "$(readlink -m "$OUT")/" in "$(readlink -m "$E9")"/*) die "output $OUT is under $E9";; esac
[ -d "$PR2DIR" ] || die "pilot_r2 folder not found: $PR2DIR (the after-job write check would see nothing)"
[ -r "$MANIFEST" ] || die "PR2 manifest not readable: $MANIFEST (identity's artifact check)"
[ -r "$MODEL_WT/$MODEL_REL" ] || die "robot model not reachable: $MODEL_WT/$MODEL_REL (git-ignored: link the main tree's third_party_cad)"
[ -r "$MODEL_WT/$CALIB_REL" ] || die "gripper calibration not reachable: $MODEL_WT/$CALIB_REL (git-ignored: link the main tree's third_party_cad)"
[ -r "$MODEL_WT/$TABLE_REL" ] || die "magnet table not reachable: $MODEL_WT/$TABLE_REL (git-ignored: copy the main tree's tables folder)"
[ -f "$GLOBAL_LOCK" ] || die "machine-wide lock file absent: $GLOBAL_LOCK (the D51 queue's lock; this launcher never creates it: NOTE_FOR_QUEUE_BRANCH.md)"
mkdir -p "$OUT"
exec 9> "$OUT/.lock"
flock -n 9 || die "another run_candidate.sh holds $OUT/.lock"
exec 8< "$GLOBAL_LOCK"
if [ "$RETRY" = 0 ]; then
  for j in $JOBS; do [ ! -f "$OUT/$j.failed" ] || die "$j failed before ($OUT/$j.failed): look first; rerun with --retry-failed"; done
fi
code_versions
for g in offline off on eval; do
  ! printf '%s\n' "${MAN[$g]}" | grep -q '^MISSING' || die "code group $g has missing files: $(printf '%s\n' "${MAN[$g]}" | grep '^MISSING' | tr '\n' ' ')"
done
HEAD_NOW=$(git_head)
for j in $JOBS; do                                # review M7: never resume across a code or artifact change
  [ -f "$OUT/$j.ok" ] && [ "$j" != identity ] || continue
  g=$(group_of "$j"); rec=$(recorded_sha "$OUT/$j.ok")
  [ -n "$rec" ] || die "$j.ok has no code version (recorded before revision 1): move $OUT aside"
  if [ "$rec" != "${SHA[$g]}" ]; then
    chg=$(diff <(cat "$OUT/$j.code" 2> /dev/null) <(printf '%s\n' "${MAN[$g]}") | sed -n 's/^> [0-9a-zA-Z]*  //p' | tr '\n' ' ' || true)
    die "code or artifacts changed since $j ran (group $g): ${chg:-see $OUT/$j.code}; refusing to mix versions (restore the files or move $OUT aside)"
  fi
done
if [ "$BLOCK" = D2 ]; then                        # review M5: the D2 rule
  D1OUT=$OUT_ROOT/D1$SFX
  if [ "$CAND" = off ]; then
    grep -ls '"verdict": "PASS"' "$D1OUT"/eval_*.json > /dev/null 2>&1 || die "D2 rule: OFF on D2 runs only after some candidate passed on D1 ($D1OUT/eval_*.json)"
  else
    grep -qs '"verdict": "PASS"' "$D1OUT/eval_$LABEL.json" || die "D2 rule: $LABEL has no D1 PASS ($D1OUT/eval_$LABEL.json)"
    n_on=0
    for f in "$D1OUT"/on_"$LABEL"_*.ok; do
      [[ "$(basename "$f")" =~ ^on_${LABEL}_[0-9]{5}\.ok$ ]] || continue
      n_on=$((n_on + 1))
      [ "$(recorded_sha "$f")" = "${SHA[on]}" ] || die "D2 rule: ON code differs from the D1 run of $LABEL ($f): the candidate is not frozen"
    done
    [ "$n_on" -gt 0 ] || die "D2 rule: no D1 ON record of $LABEL in $D1OUT"
    [ "$(recorded_sha "$D1OUT/eval_$LABEL.ok")" = "${SHA[eval]}" ] || die "D2 rule: eval code differs from the D1 evaluation of $LABEL"
  fi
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
log "START candidate=$CAND label=$LABEL block=$BLOCK seeds=$CSV stop_after=${STOP_AFTER:-none} jobs: $JOBS; pid $$; test_mode $TEST; head $HEAD_NOW; code offline=${SHA[offline]} off=${SHA[off]} on=${SHA[on]} eval=${SHA[eval]}"
for j in $JOBS; do
  CUR=$j
  if [ -f "$OUT/$j.ok" ] && [ "$j" != identity ]; then log "SKIP $j (recorded success, same code version)"; continue; fi
  rm -f "$OUT/$j.ok"                              # identity re-runs at every launch
  if [ -f "$OUT/$j.failed" ]; then
    ts=$(date -u +%Y%m%dT%H%M%SZ)
    mv "$OUT/$j.failed" "$OUT/$j.failed.prev-$ts"; [ ! -f "$OUT/$j.log" ] || mv "$OUT/$j.log" "$OUT/$j.log.prev-$ts"
    log "RETRY $j"
  fi
  if heavy "$j"; then wait_gates "$j"; fi
  cmd=$(job_cmd "$j")
  g=$(group_of "$j")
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
  if heavy "$j"; then flock -u 8; fi
  set -e
  CHILD=; WATCH=
  wall=$(( $(date +%s) - s0 ))
  peak=$(sed -n 's/^[[:space:]]*Maximum resident set size (kbytes): //p' "$OUT/$j.time" 2> /dev/null | head -1)
  wrote=$(find "$PR2DIR" -newer "$OUT/$j.start" -print 2> /dev/null | head -5 | tr '\n' ' ' || true)
  printf '%s\n' "${MAN[$g]}" > "$OUT/$j.code"
  line="job=$j exit=$rc start=$t_start wall_s=$wall peak_rss_kb=${peak:-unknown} code_group=$g code_sha1=${SHA[$g]} head=$HEAD_NOW cmd=$cmd"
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
