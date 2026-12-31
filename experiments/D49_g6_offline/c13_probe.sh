#!/bin/bash
# D49 C13 parallel throughput probe launcher (D48 D-1; UNSCORED; PREPARED, NOT RUN).
#
# Runs IDENTICAL unscored development-seed tours of the frozen executor's command line (seq_tour.py: its own seed guard
# SEEDS_OK, no runner, no scored path) at concurrency c = 1, 2, 4 (and 8 only if MemAvailable >= 11 GB at that level's
# start), one level after the other, and samples every PROBE_SAMPLE_S seconds (default 60): each tour process's VmRSS,
# VmHWM and CPU ticks, the load average and MemAvailable. Each tour's stdout/stderr goes through run_logged (copied
# from branch g4-launcher-fix, see run_logged.sh) into its own tour.log, so a tour that dies cannot leave orphans
# holding a pipe. c13_analyze.py turns probe.log + the tour JSONs into the D48 §1.3 table.
#
# WHEN IT MAY RUN (README §12): after the G4 round-2 pilot (PR2) has finished and its report is written, on a day
# the user approves, with no other G4/G6 job running; about one machine-day. It refuses without --confirm-probe.
#
# Usage (WSL, repository root of a clean checkout at the commit to measure):
#   bash experiments/D49_g6_offline/c13_probe.sh --confirm-probe OUTDIR
# Environment (defaults): PROBE_LEVELS ("1 2 4 8"), PROBE_C8_MIN_MB (11264), PROBE_SAMPLE_S (60), PROBE_SEED (28145),
#   PROBE_HOLD (c1), PROBE_PLAN (experiments/D28_g4_planner/results/compiled/pilot_d10/seq_528145.json),
#   PROBE_STOP_AFTER (unset: whole plan), PROBE_PY (/home/fwdev/.venvs/rubiknetic/bin/python),
#   PROBE_PEAK_MB (800: planning peak RSS of one six-move tour), PROBE_FLOOR_MB (2048: P-193 floor).
#   Tests only: PROBE_TOUR_CMD (a fake tour command, called as CMD OUTDIR TAG SEED; no simulation) and
#   PROBE_IGNORE_JOBS=1 (honoured only together with PROBE_TOUR_CMD).
# Clean-tree check (both modes; the working directory is the checkout): `git status --porcelain` of the executor's
#   paths must be empty. WSL git cannot follow a worktree whose .git file holds a Windows path (FACT, 2026-12-19: exit
#   128 "not a git repository"), so git.exe through WSL interop is tried next, as in s1_compile.sh; if neither can
#   read HEAD, or git status fails, the probe REFUSES and shows git's error (it never assumes a clean tree).
# Exit: 0 done, 2 refused.
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/run_logged.sh"

CONFIRM=0
OUT=""
for a in "$@"; do
  case "$a" in
    --confirm-probe) CONFIRM=1 ;;
    -*) echo "c13_probe: unknown option $a" >&2; exit 2 ;;
    *) OUT=$a ;;
  esac
done
LEVELS=${PROBE_LEVELS:-"1 2 4 8"}
C8_MIN_MB=${PROBE_C8_MIN_MB:-11264}
SAMPLE_S=${PROBE_SAMPLE_S:-60}
SEED=${PROBE_SEED:-28145}
HOLD=${PROBE_HOLD:-c1}
PLAN=${PROBE_PLAN:-experiments/D28_g4_planner/results/compiled/pilot_d10/seq_528145.json}
STOP_AFTER=${PROBE_STOP_AFTER:-}
PY=${PROBE_PY:-/home/fwdev/.venvs/rubiknetic/bin/python}
PEAK_MB=${PROBE_PEAK_MB:-800}
FLOOR_MB=${PROBE_FLOOR_MB:-2048}
FAKE=${PROBE_TOUR_CMD:-}

refuse() { echo "c13_probe REFUSED: $*" >&2; exit 2; }
[ -n "$OUT" ] || refuse "usage: c13_probe.sh --confirm-probe OUTDIR"
[ "$CONFIRM" = 1 ] || refuse "prepared only: the probe runs on a user-approved day after PR2 and its report (README §12); pass --confirm-probe"
if [ -e "$OUT" ] && { [ ! -d "$OUT" ] || [ ! -r "$OUT" ] || [ -n "$(ls -A "$OUT")" ]; }; then
  refuse "$OUT exists and is not empty (or is not a readable folder)"
fi
[ -r /proc/meminfo ] || refuse "no readable /proc (the job check and the sampler need Linux / WSL)"
memavail_mb() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
if [ -z "$FAKE" ] || [ "${PROBE_IGNORE_JOBS:-0}" != 1 ]; then
  busy=$(for p in /proc/[0-9]*; do tr '\0' ' ' < "$p/cmdline" 2> /dev/null; echo; done \
         | grep -E 'seq_tour\.py|E9_scored_g4/run\.py|compile_batch|run_pilot\.sh|g6_compile\.py|g6_exec\.py' \
         | grep -v -E 'grep|c13_probe' | head -3)
  [ -z "$busy" ] || refuse "another G4/G6 job is running: $busy"
fi
if [ -z "$FAKE" ]; then
  [ -f experiments/D28_g4_planner/seq_tour.py ] || refuse "run from the repository root"
  [ -f "$PLAN" ] || refuse "plan $PLAN not found"
fi
# ---- clean tree (never hidden: an unreadable git state is a refusal, not a clean tree) ---------------------------------
ROOT=$PWD
GIT=()
if GIT_ERR=$(git --no-optional-locks -C "$ROOT" rev-parse --verify HEAD 2>&1 > /dev/null); then
  GIT=(git --no-optional-locks -C "$ROOT")
elif command -v git.exe > /dev/null 2>&1 && command -v wslpath > /dev/null 2>&1; then
  WROOT=$(wslpath -w "$ROOT" 2>&1) || WROOT=""
  if [ -z "$WROOT" ]; then
    GIT_ERR="git: ${GIT_ERR:-no output}; wslpath gave no Windows path for $ROOT"
  elif EXE_ERR=$(git.exe --no-optional-locks -C "$WROOT" rev-parse --verify HEAD 2>&1 > /dev/null); then
    GIT=(git.exe --no-optional-locks -C "$WROOT")
  else
    GIT_ERR="git: ${GIT_ERR:-no output}; git.exe: ${EXE_ERR:-no output}"
  fi
else
  GIT_ERR="git: ${GIT_ERR:-no output}; git.exe or wslpath not available"
fi
[ ${#GIT[@]} -gt 0 ] || refuse "cannot read the git state of $ROOT ($(echo "$GIT_ERR" | tr -d '\r' | head -3 | tr '\n' ' ')); refusing rather than assuming a clean tree"
DIRTY=$("${GIT[@]}" status --porcelain -- experiments/D28_g4_planner experiments/D26_handoff_pilot src 2>&1) \
  || refuse "git status failed: $DIRTY"
[ -z "$DIRTY" ] || refuse "uncommitted changes under the executor's paths: $DIRTY"
COMMIT=$("${GIT[@]}" rev-parse --verify HEAD 2>&1) || refuse "git rev-parse HEAD failed: $COMMIT"
COMMIT=${COMMIT//$'\r'/}
GIT_VIA=${GIT[0]}

mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
LOG="$OUT/probe.log"
RUNID="c13.$$.$(date +%s)"
now_iso() { date -u +%FT%TZ; }
now_ts() { date +%s.%N | cut -c1-14; }
log() { echo "$*" >> "$LOG"; }
log "HOST t=$(now_iso) ts=$(now_ts) run=$RUNID clk_tck=$(getconf CLK_TCK) nproc=$(nproc) memtotal_mb=$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo) commit=$COMMIT git=$GIT_VIA seed=$SEED hold=$HOLD plan=$PLAN stop_after=${STOP_AFTER:-none} fake=$([ -n "$FAKE" ] && echo 1 || echo 0) sample_s=$SAMPLE_S peak_mb=$PEAK_MB floor_mb=$FLOOR_MB"

tagged_pids() { grep -lzx "PROBE_RUN=$RUNID" /proc/[0-9]*/environ 2> /dev/null | sed -e 's#^/proc/##' -e 's#/environ$##'; }

sample() {   # one SAMPLE line per live tour process (or a single HOSTSAMPLE line when none is alive)
  local c=$1 t0=$2 p worker rss hwm ticks load mem el any=0
  load=$(cut -d' ' -f1 /proc/loadavg); mem=$(memavail_mb)
  el=$(awk -v a="$(now_ts)" -v b="$t0" 'BEGIN{printf "%.1f", a-b}')
  for p in $(tagged_pids); do
    worker=$(tr '\0' '\n' < "/proc/$p/environ" 2> /dev/null | sed -n 's/^PROBE_WORKER=//p')
    rss=$(awk '/^VmRSS/{print $2}' "/proc/$p/status" 2> /dev/null)
    hwm=$(awk '/^VmHWM/{print $2}' "/proc/$p/status" 2> /dev/null)
    ticks=$(sed 's/^.*) //' "/proc/$p/stat" 2> /dev/null | awk '{print $12 + $13}')
    [ -n "$rss" ] && [ -n "$worker" ] || continue
    any=1
    log "SAMPLE t=$(now_iso) ts=$(now_ts) c=$c elapsed_s=$el pid=$p worker=$worker rss_kb=$rss hwm_kb=$hwm cpu_ticks=$ticks load1=$load memavail_mb=$mem"
  done
  [ "$any" = 1 ] || log "HOSTSAMPLE t=$(now_iso) ts=$(now_ts) c=$c elapsed_s=$el load1=$load memavail_mb=$mem"
}

for c in $LEVELS; do
  mem=$(memavail_mb)
  need=$(( c * PEAK_MB + FLOOR_MB ))
  if [ "$c" -ge 8 ] && [ "$mem" -lt "$C8_MIN_MB" ]; then
    log "LEVEL_SKIP t=$(now_iso) c=$c reason=memavail_mb_${mem}_below_${C8_MIN_MB}"; continue
  fi
  if [ "$mem" -lt "$need" ]; then
    log "LEVEL_SKIP t=$(now_iso) c=$c reason=memavail_mb_${mem}_below_need_${need}"; continue
  fi
  t0=$(now_ts)
  log "LEVEL_START t=$(now_iso) ts=$t0 c=$c memavail_mb=$mem load1=$(cut -d' ' -f1 /proc/loadavg)"
  for i in $(seq 1 "$c"); do
    tag="c${c}w${i}"
    d="$OUT/c$c/w$i"
    mkdir -p "$d"
    if [ -n "$FAKE" ]; then
      set -- $FAKE "$d" "$tag" "$SEED"
    else
      set -- "$PY" -B -u experiments/D28_g4_planner/seq_tour.py --seed "$SEED" --hold "$HOLD" --plan "$PLAN" \
             --out "$d" --tag "$tag" ${STOP_AFTER:+--stop-after "$STOP_AFTER"}
    fi
    log "TOUR_START t=$(now_iso) ts=$(now_ts) c=$c worker=$i tag=$tag"
    (
      RC=0
      run_logged "$d/tour.log" env PROBE_RUN="$RUNID" PROBE_WORKER="$tag" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
        MKL_NUM_THREADS=1 PYTHONPATH="$PWD/src" "$@" > /dev/null || RC=$?
      echo "TOUR_END t=$(now_iso) ts=$(now_ts) c=$c worker=$i tag=$tag rc=$RC json=$d/tour_${SEED}_${tag}.json" >> "$LOG"
    ) &
  done
  while [ -n "$(jobs -rp)" ]; do
    sample "$c" "$t0"
    sleep "$SAMPLE_S"
  done
  wait
  log "LEVEL_END t=$(now_iso) ts=$(now_ts) c=$c memavail_mb=$(memavail_mb)"
done
log "DONE t=$(now_iso) ts=$(now_ts)"
echo "c13_probe: done; analyse with: python experiments/D49_g6_offline/c13_analyze.py $OUT"
