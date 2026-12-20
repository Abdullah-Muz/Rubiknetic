#!/bin/bash
# After-pilot job queue (PROPOSAL; written 2026-12-19 while PR2 was running; NOT RUN for real). Launched by the user
# from a WSL terminal after PR2 has ended (experiments/D51_pr2_rca/AFTER_PILOT_FAIL_PATH.md step 6):
#   bash /mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_queue.sh [--wait-min N | --wait-for-mujoco-free N] [--retry-failed]
#        [--pr3-abandoned]
# Order after P-212 (2026-12-20): round 3 (PR3, main's experiments/E9_scored_g4/pilot_r3/run_pilot.sh) runs FIRST; this
# queue only after PR3 has ended (check 1b). Do not start it, not even waiting, while PR3 runs or before PR3 is
# launched: PR3's launcher refuses while an after_pilot_queue process exists.
#   bash /mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_queue.sh --list | --dry-run | --help
# Runs the heavy MuJoCo jobs one at a time, in this fixed order:
#   replay_Q2  replay_Q1  replay_Q2c  replay_Q1c   D51 replays (experiments/D51_pr2_rca/replay_pr2.py, README section 7)
#                                                  from the detached checkout /mnt/c/dev/Rubiknetic_wt_pr2_code (2276c24);
#                                                  output experiments/D51_pr2_rca/out/<preset>/
#   gif_record  gif_frames                         D50 tour GIF (make_tour_gif.py record, then frames) from the worktree
#                                                  /mnt/c/dev/Rubiknetic_wt_g4_tour_gif; poses and frames in
#                                                  ~/rubiknetic_tour_gif (WSL disk, survives a WSL restart); encode is
#                                                  left to the user (light; it writes docs/media/ of that worktree)
# Before EVERY job (refusal = exit 2; nothing of that job has run; --wait-min N re-checks the first four every
# AQ_POLL_S seconds, default 60, for up to N minutes before refusing; --wait-for-mujoco-free N re-checks them every N
# minutes with no deadline, see "Waiting" below):
#   1. experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE exists in the main tree (existence only; not read);
#  1b. PR3 is not under way (added 2026-12-20, P-212): refused while experiments/E9_scored_g4/pilot_r3/logs/ in the main
#      tree shows a launch (HEAD_at_launch.txt or a start<k>.log) and no PILOT_DONE there (existence only; read-only;
#      nothing under pilot_r3/ is ever written). Why: between PR3's start 1 (run.py stops itself with exit 3 after the
#      first record) and start 2, and during the launcher's pre-flight and low-memory wait (up to 6 h), no process has
#      libmujoco mapped; check 2 sees the launcher only while it runs as a process named run_pilot.sh, and not at all
#      when PR3 was interrupted and awaits the user's resume or abandonment (P-188 O-2). No PR3 launch (no logs/ or
#      neither file): passes. --pr3-abandoned skips 1b only (the user's recorded decision that PR3 was abandoned
#      without PILOT_DONE; logged in queue.log); every other check still applies;
#   2. no PR2 (or PR3) process: no run.py, run_pilot.sh or seq_tour process in the process list;
#   3. no other MuJoCo job (of this project or any other): no process whose arguments name replay.py, replay_pr2.py,
#      make_tour_gif.py, dev_compile.py (D57) or mujoco, and no process with libmujoco mapped (/proc/<pid>/maps); WSL
#      processes only. The NOT READY / WAIT / REFUSED text names each such process with its working directory (the
#      project path, /proc/<pid>/cwd), "this project" or "OTHER project" (cwd or command line contains "Rubiknetic"
#      or not) and its command line (/proc/<pid>/cmdline, first 200 characters);
#   4. `free -g` shows at least 5 GB available (column "available" of the Mem line);
#   5. the job's inputs exist: for replays the D41 replay and src/rubiknetic in the checkout, whose HEAD (read from
#      its gitdir, no git call) is 2276c247782d8b2cc96298f9b75b7ba79af4352c, detached; for the GIF the recorder
#      script, and for gif_frames a recorded success of gif_record. Added 2026-12-20 (two FACTs found on
#      2026-12-19): (a) WSL git cannot read the main repository's objects, so the checkout must be made with WINDOWS
#      git (AFTER_PILOT_FAIL_PATH.md step 5); a checkout whose .git names a /mnt/... gitdir was made by WSL git and is
#      refused; (b) third_party_cad/ is git-ignored, so a fresh checkout has no robot model: replays and GIF jobs
#      are refused unless <checkout>/third_party_cad/robot/generated/xarm7_g2_1305+.xml is readable (a link to,
#      or a copy of, the main tree's third_party_cad; never committed). Added 2026-12-20 (FACT, found while checking
#      the runbook): (c) the magnet near-field table experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_
#      q16x48.npz is a PR2 manifest artifact and git-ignored (.gitignore line 76 at 2276c24): replays (D41
#      artifact_check hashes every manifest artifact; E4's magnet_availability accepts validated files only) and GIF
#      jobs are refused unless it is readable in the checkout (a copy of the main tree's tables folder; step 5).
# Order: the fixed order above by default. --review-order (added 2026-12-20; the independent review's suggested order,
# REVIEW_RCA_INDEPENDENT.md / brief section 1.3): replay_Q1 replay_Q2, then the enabled config entries x6_t18_perturb
# x6_analyse x4_t18_squared x4_analyse c5_s28154_squared c5_analyse replay_Q4 q4_analyse c5b_s28157_squared
# c5b_analyse x7_q2_squared (in this order, those enabled), then replay_Q2c replay_Q1c (c5_* = test C5 of cause 5,
# OPTION_DESIGNS.md revision 1; replay_Q4 / c5b_* = s28157 t8, the third PR2 core-rotation excess, added 2026-12-20,
# docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md section 8)
# gif_record gif_frames, then any other enabled config entries in file order. Needs nothing else; with
# --only-config it keeps the same relative order of the config entries.
# Once at start (exit 2): the lock is held (flock on out/queue/.lock; also the machine-wide lock of the D57 option-A
# launcher, g4-optionA-dev run_candidate.sh, which holds it around each of its heavy jobs; with --wait-min N the queue
# waits up to N minutes for it, with --wait-for-mujoco-free N without a deadline, polling as below); an output folder
# (queue log, replay output, GIF folder) resolves under pilot_r2/; a job with a recorded failure and no --retry-failed.
# The lock file is opened for append (never truncated, never deleted or recreated: D57 opens the same inode read-only
# and refuses when it is absent); do not delete out/queue/.lock when cleaning out/.
# Waiting (2026-12-20): --wait-min N (unchanged meaning, now also for the lock) polls every AQ_POLL_S seconds (default
# 60) and refuses after N minutes. --wait-for-mujoco-free N (N >= 1 whole minutes) polls every N minutes and never
# gives up (one WAIT line per poll in queue.log), for when another project's MuJoCo jobs occupy WSL; it waits on the
# lock and on checks 1-4 alike (not on 5: missing inputs refuse at once). The two options exclude each other.
# --dry-run takes no lock (it reports the lock as free / HELD / absent by a non-blocking probe of a few
# milliseconds) and runs nothing.
# Log: experiments/D51_pr2_rca/out/queue/ in this worktree: queue.log (one START line with the command and one END
# line with exit code, start/end UTC, wall seconds and peak RSS per job), <job>.log (the job's output, no tee),
# <job>.time (/usr/bin/time -v), <job>.ok on success or <job>.failed on failure.
# Stops on the first failure (exit 1): a non-zero exit, or any file under pilot_r2/ newer than the job's start
# (find -newer; names only). Resumable: a job with <job>.ok is skipped; --retry-failed reruns a failed job after
# keeping its old log as <job>.log.prev-<UTC>. Ctrl-C or SIGTERM stops the running job's process tree (exit 3; no
# .ok written; the job reruns next time). It never writes under pilot_r2/, never commits, never merges.
# Exit codes: 0 all jobs done (or --list/--help/--dry-run that would run); 1 a job failed; 2 refused; 3 interrupted.
# Optional extra jobs (added 2026-12-19, D51 option tests; without --config nothing above changes):
#   --config FILE     lines "<0|1> <name> <command...>" ('#' comments, blank lines ignored); entries with 1 (or named
#                     in --enable) run AFTER the six jobs above, in file order, with the same per-job gates, logs,
#                     .ok/.failed records and pilot_r2 write check; their command is logged and run as is
#                     (tools/after_pilot_option_tests.conf: every entry 0, i.e. disabled by default)
#   --enable a,b      also enable these config entries (each must exist in FILE)
#   --only-config     run only the enabled config entries (not the six jobs above)
#   A malformed line, a duplicate or clashing name, an unknown --enable name, --enable/--only-config without --config,
#   or --only-config with no enabled entry: refused (exit 2) before anything runs.
#   D57 flag-OFF regression (added 2026-12-20; disabled entries d57_flagoff_pr2, d57_flagoff_dev, d57_flagoff_compare;
#   pass rule and machine time in the conf): d57_flagoff_pr2 gets the replay checkout check; d57_flagoff_dev needs the
#   option-A worktree /mnt/c/dev/Rubiknetic_wt_optA on branch g4-optionA-dev (HEAD read from its gitdir, no git call)
#   with seq_tour.py, D57's flag_off_identity.py, the robot model and the magnet table reachable; both need PR2's
#   MANIFEST.json readable (read only); d57_flagoff_compare needs recorded successes of both runs.
# Tests: tools/test_after_pilot_queue.py with AFTER_PILOT_QUEUE_TEST=1 and the AQ_* stand-ins (fake jobs, fake ps,
# fake free, fake /proc, AQ_DRIVE_ROOT in place of /mnt for drive-letter gitdirs, AQ_DEV in place of the option-A
# worktree, AQ_MIN_S seconds in place of a waiting minute); in test mode no path under
# /mnt/c/dev is accepted.
set -e
SELF=$(readlink -f "$0")
RCA=$(dirname "$(dirname "$SELF")")
D51=$RCA/experiments/D51_pr2_rca
JOBS="replay_Q2 replay_Q1 replay_Q2c replay_Q1c gif_record gif_frames"
CODE_COMMIT=2276c247782d8b2cc96298f9b75b7ba79af4352c
MIN_FREE_GB=5
TEST=${AFTER_PILOT_QUEUE_TEST:-0}
if [ "$TEST" = 1 ]; then
  for v in AQ_LOGDIR AQ_PILOT_DONE AQ_PR2DIR AQ_PR3_LOGDIR AQ_CODE AQ_GIF AQ_GIF_OUT AQ_REPLAY_OUT AQ_JOB_RUNNER AQ_PS AQ_FREE AQ_PROC AQ_DEV; do
    [ -n "${!v:-}" ] || { echo "REFUSED: $v is required in test mode" >&2; exit 2; }
  done
  for v in AQ_LOGDIR AQ_PILOT_DONE AQ_PR2DIR AQ_PR3_LOGDIR AQ_CODE AQ_GIF AQ_GIF_OUT AQ_REPLAY_OUT AQ_PROC AQ_DEV; do   # paths, not commands
    case "$(readlink -m "${!v}")" in /mnt/c/dev*|/proc) echo "REFUSED: test mode with $v=${!v}" >&2; exit 2;; esac
  done
  LOGDIR=$AQ_LOGDIR; PILOT_DONE=$AQ_PILOT_DONE; PR2DIR=$AQ_PR2DIR; CODE=$AQ_CODE; GIF=$AQ_GIF; GIF_OUT=$AQ_GIF_OUT
  PR3_LOGDIR=$AQ_PR3_LOGDIR
  REPLAY_OUT=$AQ_REPLAY_OUT; PSCMD=$AQ_PS; FREECMD=$AQ_FREE; PROC=$AQ_PROC; CODE_COMMIT=${AQ_CODE_COMMIT:-$CODE_COMMIT}
  DEV=$AQ_DEV; MIN_S=${AQ_MIN_S:-60}
  PY=/bin/false; STAMP_SLEEP=${AQ_STAMP_SLEEP:-1}
  DRIVE_ROOT=${AQ_DRIVE_ROOT:-/mnt}
  case "$(readlink -m "$DRIVE_ROOT")" in /mnt*) [ "$DRIVE_ROOT" = /mnt ] || { echo "REFUSED: test mode with AQ_DRIVE_ROOT=$DRIVE_ROOT" >&2; exit 2; };; esac
else
  DRIVE_ROOT=/mnt
  STAMP_SLEEP=1
  MAIN=/mnt/c/dev/Rubiknetic
  LOGDIR=$D51/out/queue
  PR2DIR=$MAIN/experiments/E9_scored_g4/pilot_r2
  PILOT_DONE=$PR2DIR/logs/PILOT_DONE
  PR3_LOGDIR=$MAIN/experiments/E9_scored_g4/pilot_r3/logs                         # read-only existence checks (1b)
  CODE=/mnt/c/dev/Rubiknetic_wt_pr2_code
  GIF=/mnt/c/dev/Rubiknetic_wt_g4_tour_gif
  GIF_OUT=$HOME/rubiknetic_tour_gif
  REPLAY_OUT=$D51/out
  PSCMD="ps -eo pid,ppid,args"; FREECMD="free -g"; PROC=/proc
  PY=/home/fwdev/.venvs/rubiknetic/bin/python
  DEV=/mnt/c/dev/Rubiknetic_wt_optA                                              # D57 option-A worktree
  MIN_S=60
fi
MANIFEST=$PR2DIR/run/results/MANIFEST.json      # PR2's manifest (read only; the D57 jobs' artifact check)
PR3DIR=$(dirname "$PR3_LOGDIR")                 # pilot_r3/ (never written; output folders under it are refused)
DEV_BRANCH=g4-optionA-dev
POLL_S=${AQ_POLL_S:-60}
WAIT_MIN=0; WAIT_FREE=; RETRY=0; MODE=run; PR3_ABANDONED=0
CONFIG=; ENABLE=; ONLY_CONFIG=0; REVIEW_ORDER=0
REVIEW_MID="x6_t18_perturb x6_analyse x4_t18_squared x4_analyse c5_s28154_squared c5_analyse replay_Q4 q4_analyse c5b_s28157_squared c5b_analyse x7_q2_squared"   # --review-order: after Q1, Q2
MODEL_REL=third_party_cad/robot/generated/xarm7_g2_1305+.xml                       # the robot model (git-ignored)
TABLE_REL=experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz   # magnet table (git-ignored)
usage() { echo "usage: $0 [--wait-min N | --wait-for-mujoco-free N] [--retry-failed] [--pr3-abandoned] [--review-order] [--config FILE [--enable a,b] [--only-config]] | --list | --dry-run | --help" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --wait-min) [ $# -ge 2 ] || usage; WAIT_MIN=$2; shift 2
                [[ "$WAIT_MIN" =~ ^[0-9]+$ ]] || { echo "REFUSED: --wait-min takes whole minutes" >&2; exit 2; };;
    --wait-for-mujoco-free) [ $# -ge 2 ] || usage; WAIT_FREE=$2; shift 2
                [[ "$WAIT_FREE" =~ ^[1-9][0-9]*$ ]] || { echo "REFUSED: --wait-for-mujoco-free takes whole minutes >= 1 (the poll interval)" >&2; exit 2; };;
    --retry-failed) RETRY=1; shift;;
    --pr3-abandoned) PR3_ABANDONED=1; shift;;
    --list) MODE=list; shift;;
    --dry-run) MODE=dry; shift;;
    --config) [ $# -ge 2 ] || usage; CONFIG=$2; shift 2;;
    --enable) [ $# -ge 2 ] || usage; ENABLE=$2; shift 2;;
    --only-config) ONLY_CONFIG=1; shift;;
    --review-order) REVIEW_ORDER=1; shift;;
    -h|--help) awk 'NR > 1 && !/^#/ {exit} NR > 1' "$SELF"; exit 0;;
    *) usage;;
  esac
done
if [ -n "$WAIT_FREE" ]; then
  [ "$WAIT_MIN" = 0 ] || { echo "REFUSED: --wait-min and --wait-for-mujoco-free exclude each other" >&2; exit 2; }
  POLL_S=$(( WAIT_FREE * MIN_S ))               # poll every N minutes, no deadline
fi

# ---- optional config jobs (--config) ---------------------------------------------------------------------------------
declare -A CFG_CMD=()
CFG_DISABLED=
if [ -z "$CONFIG" ]; then
  [ -z "$ENABLE" ] && [ "$ONLY_CONFIG" = 0 ] || { echo "REFUSED: --enable / --only-config need --config" >&2; exit 2; }
else
  if [ "$TEST" = 1 ]; then
    case "$(readlink -m "$CONFIG")" in /mnt/c/dev*) echo "REFUSED: test mode with --config $CONFIG" >&2; exit 2;; esac
  fi
  [ -f "$CONFIG" ] || { echo "REFUSED: config $CONFIG not found" >&2; exit 2; }
  declare -A CFG_SEEN=() WANT=()
  for e in ${ENABLE//,/ }; do WANT[$e]=1; done
  CFG_JOBS=
  n=0
  while IFS= read -r line || [ -n "$line" ]; do
    n=$((n + 1))
    line=${line%$'\r'}
    [[ "$line" =~ ^[[:space:]]*(#|$) ]] && continue
    if ! [[ "$line" =~ ^[[:space:]]*([01])[[:space:]]+([A-Za-z0-9_]+)[[:space:]]+(.*[^[:space:]])[[:space:]]*$ ]]; then
      echo "REFUSED: config $CONFIG line $n is not '<0|1> <name> <command>': $line" >&2; exit 2
    fi
    en=${BASH_REMATCH[1]}; name=${BASH_REMATCH[2]}; cmd=${BASH_REMATCH[3]}
    for d in $JOBS; do [ "$d" = "$name" ] && { echo "REFUSED: config job $name clashes with a built-in job" >&2; exit 2; }; done
    [ -z "${CFG_SEEN[$name]:-}" ] || { echo "REFUSED: config job $name appears twice" >&2; exit 2; }
    CFG_SEEN[$name]=1
    if [ "$en" = 1 ] || [ -n "${WANT[$name]:-}" ]; then
      CFG_CMD[$name]=$cmd; CFG_JOBS="$CFG_JOBS $name"
    else
      CFG_DISABLED="$CFG_DISABLED $name"
    fi
  done < "$CONFIG"
  for e in "${!WANT[@]}"; do
    [ -n "${CFG_SEEN[$e]:-}" ] || { echo "REFUSED: --enable $e: no such entry in $CONFIG" >&2; exit 2; }
  done
  if [ "$ONLY_CONFIG" = 1 ]; then
    [ -n "$CFG_JOBS" ] || { echo "REFUSED: --only-config but no enabled entry in $CONFIG" >&2; exit 2; }
  fi
fi
CFG_JOBS=${CFG_JOBS:-}
if [ "$REVIEW_ORDER" = 1 ]; then          # the review's order: Q1, Q2, X6, X4, X7 (those enabled), Q2c, Q1c, GIF, rest
  MID=; REST=
  for r in $REVIEW_MID; do [ -n "${CFG_CMD[$r]:-}" ] && MID="$MID $r"; done
  for j in $CFG_JOBS; do case " $REVIEW_MID " in *" $j "*) ;; *) REST="$REST $j";; esac; done
  if [ "$ONLY_CONFIG" = 1 ]; then JOBS="$MID$REST"
  else JOBS="replay_Q1 replay_Q2$MID replay_Q2c replay_Q1c gif_record gif_frames$REST"; fi
elif [ "$ONLY_CONFIG" = 1 ]; then JOBS=$CFG_JOBS
else JOBS="$JOBS$CFG_JOBS"; fi
JOBS=$(echo $JOBS)

now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
log() { echo "$(now) $*" | tee -a "$LOGDIR/queue.log"; }
die() { echo "REFUSED: $*" >&2; [ -d "$LOGDIR" ] && echo "$(now) REFUSED $*" >> "$LOGDIR/queue.log"; exit 2; }

job_cmd() {  # the command line of a job (logged as is)
  local j=$1
  if [ -n "${CFG_CMD[$j]:-}" ]; then echo "${CFG_CMD[$j]}"; return 0; fi    # --config entry: its command as is
  if [ "$TEST" = 1 ]; then echo "$AQ_JOB_RUNNER $j"; return 0; fi
  case "$j" in
    replay_*) echo "cd $CODE && env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$CODE/src $PY -B -u $D51/replay_pr2.py --code $CODE --preset ${j#replay_} --out $REPLAY_OUT";;
    gif_record) echo "cd $GIF && env OMP_NUM_THREADS=1 MUJOCO_GL=egl $PY -B -u experiments/D50_tour_gif/make_tour_gif.py record --out $GIF_OUT";;
    gif_frames) echo "cd $GIF && env OMP_NUM_THREADS=1 MUJOCO_GL=egl $PY -B -u experiments/D50_tour_gif/make_tour_gif.py frames --out $GIF_OUT";;
  esac
}
status_of() { if [ -f "$LOGDIR/$1.ok" ]; then echo done; elif [ -f "$LOGDIR/$1.failed" ]; then echo failed; else echo pending; fi; }

if [ "$MODE" = list ]; then
  for j in $JOBS; do printf '%-11s %-8s %s\n' "$j" "$(status_of "$j")" "$(job_cmd "$j")"; done
  [ -z "$CFG_DISABLED" ] || echo "config entries disabled (not run):$CFG_DISABLED"
  exit 0
fi

# ---- once at start ---------------------------------------------------------------------------------------------------
under_pr2() { case "$(readlink -m "$1")/" in "$(readlink -m "$PR2DIR")"/*) return 0;; esac; return 1; }
under_pr3() { case "$(readlink -m "$1")/" in "$(readlink -m "$PR3DIR")"/*) return 0;; esac; return 1; }
for d in "$LOGDIR" "$REPLAY_OUT" "$GIF_OUT"; do
  under_pr2 "$d" && die "output folder $d is under $PR2DIR"
  under_pr3 "$d" && die "output folder $d is under $PR3DIR"
done
if [ "$RETRY" = 0 ]; then
  for j in $JOBS; do
    [ -f "$LOGDIR/$j.failed" ] && die "$j failed before ($LOGDIR/$j.failed, $LOGDIR/$j.log): look first; rerun with --retry-failed"
  done
fi

# ---- per-job checks --------------------------------------------------------------------------------------------------
pinfo() {  # who owns a process: its working directory (project path), this/OTHER project, its command line
  local p=$1 cwd cmd who
  cwd=$(readlink "$PROC/$p/cwd" 2> /dev/null || true); cwd=${cwd:-?}
  cmd=$(tr '\0' ' ' < "$PROC/$p/cmdline" 2> /dev/null | cut -c1-200 || true); cmd=${cmd% }
  case "$cwd $cmd" in *Rubiknetic*) who="this project";; *) who="OTHER project";; esac
  echo "pid $p [project path $cwd; $who] ${cmd:-?}"
}
annotate() {  # "pid ppid args" lines from ps -> the same with the owner's project path and this/OTHER project
  local pid rest cwd who
  while read -r pid rest; do
    [ -n "$pid" ] || continue
    cwd=$(readlink "$PROC/$pid/cwd" 2> /dev/null || true); cwd=${cwd:-?}
    case "$cwd $rest" in *Rubiknetic*) who="this project";; *) who="OTHER project";; esac
    printf '%s %s [project path %s; %s]; ' "$pid" "$rest" "$cwd" "$who"
  done
}
pr3_state() {  # 1b: prints why PR3 counts as under way (empty: not launched, or ended with PILOT_DONE); read-only
  [ -e "$PR3_LOGDIR/PILOT_DONE" ] && return 0
  local f launch=
  for f in "$PR3_LOGDIR/HEAD_at_launch.txt" "$PR3_LOGDIR"/start[0-9]*.log; do
    [ -e "$f" ] && launch="$launch $(basename "$f")"
  done
  [ -z "$launch" ] || echo "PR3 launched ($PR3_LOGDIR:$launch) and no PILOT_DONE: PR3 is running, between its starts, or interrupted (resume or abandonment is the user's decision, P-188 O-2); the queue runs after PR3 (P-212); --pr3-abandoned only after the user has abandoned PR3"
}
gates() {  # prints the reasons the machine is not ready (empty: ready)
  [ -e "$PILOT_DONE" ] || echo "PILOT_DONE absent ($PILOT_DONE): PR2 has not ended"
  [ "$PR3_ABANDONED" = 1 ] || pr3_state
  local ps; ps=$($PSCMD)
  local pr2; pr2=$(echo "$ps" | AQ_RE='(^|[ /])run\.py( |$)|run_pilot\.sh|seq_tour' awk -v me=$$ 'NR > 1 && $1 != me && $0 ~ ENVIRON["AQ_RE"]')
  [ -z "$pr2" ] || echo "a PR2 run.py / run_pilot.sh / seq_tour process is alive (PR2 or PR3): $(echo "$pr2" | annotate)"
  local mj; mj=$(echo "$ps" | AQ_RE='replay(_pr2)?\.py|make_tour_gif\.py|dev_compile\.py|mujoco' awk -v me=$$ 'NR > 1 && $1 != me && $0 ~ ENVIRON["AQ_RE"]')
  [ -z "$mj" ] || echo "another MuJoCo job is running: $(echo "$mj" | annotate)"
  local pids p n=0 more=0 txt=
  pids=$(grep -l libmujoco "$PROC"/[0-9]*/maps 2> /dev/null | sed "s#^$PROC/##; s#/maps\$##" | grep -vx "$$" | sort -n || true)
  for p in $pids; do
    n=$((n + 1)); if [ "$n" -le 6 ]; then txt="$txt$(pinfo "$p"); "; else more=$((more + 1)); fi
  done
  [ "$more" = 0 ] || txt="$txt(+$more more)"
  [ -z "$pids" ] || echo "process(es) with libmujoco loaded: $(echo $pids): $txt"
  local av; av=$($FREECMD | awk '/^Mem:/ {print $7}')
  if ! [[ "$av" =~ ^[0-9]+$ ]]; then echo "cannot read 'available' from $FREECMD"
  elif [ "$av" -lt "$MIN_FREE_GB" ]; then echo "only $av GB available (free -g), need $MIN_FREE_GB"; fi
}
expired() {  # $1 = epoch start: true when --wait-min's deadline has passed (never with --wait-for-mujoco-free)
  [ -z "$WAIT_FREE" ] && [ $(( $(date +%s) - $1 )) -ge $(( WAIT_MIN * MIN_S )) ]
}
wait_gates() {  # gates, re-checked every POLL_S for up to WAIT_MIN minutes (--wait-for-mujoco-free: no deadline)
  local t0 why; t0=$(date +%s)
  while :; do
    why=$(gates)
    [ -z "$why" ] && return 0
    expired "$t0" && die "$1 not started: $(echo "$why" | tr '\n' ' ')"
    log "WAIT $1: $(echo "$why" | tr '\n' ' ')"
    sleep "$POLL_S"
  done
}
git_head() {  # HEAD of a worktree ($1), read from its gitdir (WSL git cannot read Windows-created worktrees)
  local g
  if [ -f "$1/.git" ]; then
    g=$(sed -n 's/^gitdir: //p' "$1/.git" | tr -d '\r')
    if [[ "$g" =~ ^([A-Za-z]):[/\\](.*)$ ]]; then g="$DRIVE_ROOT/$(echo "${BASH_REMATCH[1]}" | tr 'A-Z' 'a-z')/${BASH_REMATCH[2]//\\//}"
    elif [[ "$g" == "$DRIVE_ROOT"/* ]]; then echo "made by WSL git (gitdir $g)"; return 0; fi
  elif [ -d "$1/.git" ]; then g=$1/.git
  else echo "no .git"; return 0; fi
  [ -r "$g/HEAD" ] || { echo "unreadable $g/HEAD"; return 0; }
  head -c 200 "$g/HEAD" | tr -d '\r\n'
}
code_head() { git_head "$CODE"; }
model_check() {  # (b), (c): the git-ignored robot model and magnet table must be reachable in a checkout ($1)
  [ -r "$1/$MODEL_REL" ] || echo "robot model not reachable: $1/$MODEL_REL (third_party_cad is git-ignored; link or copy the main tree's: AFTER_PILOT_FAIL_PATH.md step 5)"
  [ -r "$1/$TABLE_REL" ] || echo "magnet table not reachable: $1/$TABLE_REL (git-ignored; copy the main tree's experiments/D8_alignment/results/tables: AFTER_PILOT_FAIL_PATH.md step 5)"
}
checkout_check() {  # (a) + (b) for the detached replay checkout of 2276c24
  [ -f "$CODE/experiments/D41_rca_replay/replay.py" ] && [ -d "$CODE/src/rubiknetic" ] || \
    echo "replay checkout $CODE missing or incomplete (create it with WINDOWS git, AFTER_PILOT_FAIL_PATH.md step 5; WSL git cannot read the main repository's objects)"
  local h; h=$(code_head)
  case "$h" in
    "made by WSL git"*) echo "replay checkout $CODE was $h; WSL git cannot read the main repository's objects: remove it and re-create it with WINDOWS git (step 5)";;
    "$CODE_COMMIT") ;;
    *) echo "replay checkout $CODE HEAD is '$h', expected detached $CODE_COMMIT";;
  esac
  model_check "$CODE"
}
dev_check() {  # the D57 option-A worktree for d57_flagoff_dev (flag OFF = plain seq_tour.py on that branch)
  [ -f "$DEV/experiments/D28_g4_planner/seq_tour.py" ] && [ -f "$DEV/experiments/D57_optionA_dev/flag_off_identity.py" ] && \
    [ -d "$DEV/src/rubiknetic" ] || echo "option-A worktree $DEV missing or incomplete (seq_tour.py, D57 flag_off_identity.py, src/rubiknetic)"
  local h; h=$(git_head "$DEV")
  [ "$h" = "ref: refs/heads/$DEV_BRANCH" ] || echo "option-A worktree $DEV HEAD is '$h', expected 'ref: refs/heads/$DEV_BRANCH'"
  model_check "$DEV"
}
manifest_check() { [ -r "$MANIFEST" ] || echo "PR2 manifest not readable: $MANIFEST (the D57 jobs' artifact sha256 check; read only)"; }
CHECKOUT_CFG_JOBS="x6_t18_perturb x4_t18_squared c5_s28154_squared replay_Q4 c5b_s28157_squared d57_flagoff_pr2"   # config entries that replay from the checkout: same checkout check
D57_RUNS="d57_flagoff_pr2 d57_flagoff_dev"         # d57_flagoff_compare needs both recorded successes
needs_ok() {  # jobs whose inputs include another job's recorded success
  case "$1" in gif_frames) echo gif_record;; d57_flagoff_compare) [ -n "${CFG_CMD[$1]:-}" ] && echo "$D57_RUNS";; esac
}
inputs() {  # prints why the job's inputs are not ready (empty: ready)
  if [ -n "${CFG_CMD[$1]:-}" ]; then                     # --config entry: its own command checks its inputs, except
    case " $CHECKOUT_CFG_JOBS " in *" $1 "*) checkout_check;; esac   # the D51 X replays also get the checkout check
    case "$1" in
      d57_flagoff_pr2) manifest_check;;
      d57_flagoff_dev) dev_check; manifest_check;;
      d57_flagoff_compare) local r; for r in $D57_RUNS; do [ -f "$LOGDIR/$r.ok" ] || echo "$r has no recorded success"; done;;
    esac
    return 0
  fi
  case "$1" in
    replay_*)
      [ -f "$D51/replay_pr2.py" ] || echo "$D51/replay_pr2.py missing"
      checkout_check;;
    gif_record) [ -f "$GIF/experiments/D50_tour_gif/make_tour_gif.py" ] || echo "$GIF/experiments/D50_tour_gif/make_tour_gif.py missing"
                model_check "$GIF";;
    gif_frames) [ -f "$GIF/experiments/D50_tour_gif/make_tour_gif.py" ] || echo "$GIF/experiments/D50_tour_gif/make_tour_gif.py missing"
                model_check "$GIF"
                [ -f "$LOGDIR/gif_record.ok" ] || echo "gif_record has no recorded success";;
  esac
}

lock_state() {  # dry run only: a non-blocking probe on a separate descriptor, released at once (no lock kept)
  if [ ! -e "$LOGDIR/.lock" ]; then echo "absent (created by the first real run)"
  elif ( exec 7< "$LOGDIR/.lock" && flock -n 7 ) 2> /dev/null; then echo "free"
  else echo "HELD (another after_pilot_queue.sh, or a D57 run_candidate.sh heavy job)"; fi
}

if [ "$MODE" = dry ]; then
  why=$(gates); [ -z "$why" ] && echo "machine ready" || echo "NOT READY: $why"
  [ "$PR3_ABANDONED" = 0 ] || echo "check 1b (PR3 under way) skipped: --pr3-abandoned"
  echo "lock $LOGDIR/.lock: $(lock_state)"
  for j in $JOBS; do
    st=$(status_of "$j"); w=$(inputs "$j")
    for d in $(needs_ok "$j"); do [ "$(status_of "$d")" = done ] || w=; done   # judged once its predecessor has run
    printf '%-11s %-8s %s\n' "$j" "$st" "${w:+INPUTS NOT READY: $w | }$(job_cmd "$j")"
  done
  exit 0
fi

# ---- once at start: the lock (shared with D57's run_candidate.sh) ------------------------------------------------------
mkdir -p "$LOGDIR"
exec 9>> "$LOGDIR/.lock"                  # append: the inode D57 holds open is never truncated or replaced
lock_t0=$(date +%s)
until flock -n 9; do
  expired "$lock_t0" && die "another after_pilot_queue.sh or a D57 run_candidate.sh heavy job holds $LOGDIR/.lock"
  log "WAIT lock: $LOGDIR/.lock is held (another after_pilot_queue.sh, or a D57 run_candidate.sh heavy job)"
  sleep "$POLL_S"
done

# ---- run --------------------------------------------------------------------------------------------------------------
CHILD=
kill_tree() { local c; for c in $(pgrep -P "$1" 2> /dev/null); do kill_tree "$c"; done; kill -TERM "$1" 2> /dev/null || true; }
on_signal() {
  trap - INT TERM
  [ -n "$CHILD" ] && kill_tree "$CHILD"
  [ -n "$CHILD" ] && wait "$CHILD" 2> /dev/null || true
  log "INTERRUPTED ${CUR:-} (signal; no .ok written; the job reruns next time)"
  exit 3
}
trap on_signal INT TERM
log "QUEUE start: jobs $JOBS; pid $$; wait-min $WAIT_MIN; wait-for-mujoco-free ${WAIT_FREE:-off}; poll_s $POLL_S; retry-failed $RETRY; pr3-abandoned $PR3_ABANDONED; test_mode $TEST"
[ "$PR3_ABANDONED" = 0 ] || log "PR3 check 1b skipped by --pr3-abandoned (the user's decision that PR3 was abandoned without PILOT_DONE): $(pr3_state)"
for j in $JOBS; do
  CUR=$j
  if [ -f "$LOGDIR/$j.ok" ]; then log "SKIP $j (recorded success: $LOGDIR/$j.ok)"; continue; fi
  if [ -f "$LOGDIR/$j.failed" ]; then
    ts=$(date -u +%Y%m%dT%H%M%SZ)
    mv "$LOGDIR/$j.failed" "$LOGDIR/$j.failed.prev-$ts"
    [ -f "$LOGDIR/$j.log" ] && mv "$LOGDIR/$j.log" "$LOGDIR/$j.log.prev-$ts"
    log "RETRY $j (previous failure kept as $j.failed.prev-$ts)"
  fi
  wait_gates "$j"
  w=$(inputs "$j"); [ -z "$w" ] || die "$j not started: $(echo "$w" | tr '\n' ' ')"
  cmd=$(job_cmd "$j")
  touch "$LOGDIR/$j.start"; sleep "$STAMP_SLEEP"   # find -newer: whole-second resolution on some file systems
  t_start=$(now); s0=$(date +%s)
  log "START $j cmd: $cmd"
  set +e
  /usr/bin/time -v -o "$LOGDIR/$j.time" bash -c "$cmd" > "$LOGDIR/$j.log" 2>&1 < /dev/null &
  CHILD=$!
  wait "$CHILD"; rc=$?
  set -e
  CHILD=
  t_end=$(now); wall=$(( $(date +%s) - s0 ))
  peak=$(sed -n 's/^[[:space:]]*Maximum resident set size (kbytes): //p' "$LOGDIR/$j.time" 2> /dev/null | head -1)
  wrote=$(find "$PR2DIR" -newer "$LOGDIR/$j.start" -print 2> /dev/null | head -5 | tr '\n' ' ' || true)
  line="job=$j exit=$rc start=$t_start end=$t_end wall_s=$wall peak_rss_kb=${peak:-unknown} cmd=$cmd"
  if [ "$rc" = 0 ] && [ -z "$wrote" ]; then
    echo "$line" > "$LOGDIR/$j.ok"
    log "END $j exit=0 start=$t_start end=$t_end wall_s=$wall peak_rss_kb=${peak:-unknown}"
  else
    why="exit $rc"; [ -n "$wrote" ] && why="$why; files under $PR2DIR newer than the start: $wrote"
    echo "$line reason=$why" > "$LOGDIR/$j.failed"
    log "END $j exit=$rc start=$t_start end=$t_end wall_s=$wall peak_rss_kb=${peak:-unknown} FAILED ($why)"
    log "QUEUE stopped at the first failure: $j (see $LOGDIR/$j.log); later jobs not started"
    exit 1
  fi
done
log "QUEUE done: every job has a recorded success"
exit 0
