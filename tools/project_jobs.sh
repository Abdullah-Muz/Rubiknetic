# tools/project_jobs.sh: sourced (not run) by the launchers whose one-job-at-a-time check reads the process list.
# PROPOSAL 2026-12-22 (docs/PROPOSAL_LAUNCHER_PROJECT_SCOPE.md); used only once the launcher patches in
# tools/launcher_scope/ are applied under their decision-log row (draft in docs/ROWS_AFTER_PR3_DRAFT.md).
# Revised 2026-12-22 after docs/REVIEW_FREEZE_FIXES_2026-12-22.md findings 3 and 4 (written after PR3 launched,
# before any PR3 record was read).
#
# project_only PROC reads "pid rest" lines on stdin (ps output, or a bare pid; a header or any line not starting with
# a pid is skipped) and prints only the lines of this project's processes. A process counts as this project's when
#   1. its working directory (PROC/<pid>/cwd) or its line (or, for a bare pid, PROC/<pid>/cmdline) contains
#      "rubiknetic" in any case (the main tree, every Rubiknetic_wt_* worktree, the venv /home/fwdev/.venvs/rubiknetic
#      named on the command line), or
#   2. its working directory holds src/rubiknetic (a clone of this repository under any name, e.g. a scratch clone), or
#   3. its memory map (PROC/<pid>/maps) contains "rubiknetic" in any case (a module of the project venv or of the
#      tree is loaded), or its environment (PROC/<pid>/environ) has VIRTUAL_ENV naming "rubiknetic" (an activated
#      project venv before any venv module is loaded).
# It fails safe: a live process whose working directory or memory map cannot be read is kept; a process that has
# exited since the list was read is dropped. An unreadable environment alone keeps nothing (same access rule as the
# map). This is P-218 (1)'s rule ("the launcher's other-job refusal applies only to this project's scripts; a polypanda
# argument matching the replay pattern is not this project's job"), there for PR3 only, here for the jobs after PR3.
#
# mujoco_pids PROC [SKIP_PID ...] prints "pid cmdline" for every process whose PROC/<pid>/maps names libmujoco (the
# queue's check 3, review finding 4): it catches what a name pattern misses (replay_pr2.py, pytest, the GIF recorder,
# a spawn worker whose parent has died). Maps it cannot read (another user's processes) are skipped: every job of
# this project runs as the WSL user (INFERENCE from the runbook commands), so they are not this project's.
#
# project_jobs PROC [SKIP_PID ...] reads the launcher's pattern matches on stdin, adds mujoco_pids, keeps this
# project's processes (project_only) and prints one line per pid: the launcher refuses when it prints anything.
project_only() {
  local proc=${1:?project_only needs the proc directory} pid rest cwd cmd rc
  while read -r pid rest; do
    [[ "$pid" =~ ^[0-9]+$ ]] || continue
    [ -e "$proc/$pid" ] || continue                                           # exited since the list was read
    if ! cwd=$(readlink "$proc/$pid/cwd" 2> /dev/null); then
      echo "$pid${rest:+ $rest}"; continue                                    # unreadable working directory: kept
    fi
    cmd=$rest
    [ -n "$cmd" ] || cmd=$(tr '\0' ' ' < "$proc/$pid/cmdline" 2> /dev/null || true)
    case "${cwd,,} ${cmd,,}" in
      *rubiknetic*) echo "$pid${rest:+ $rest}"; continue;;
    esac
    if [ -d "$cwd/src/rubiknetic" ]; then echo "$pid${rest:+ $rest}"; continue; fi
    rc=0; grep -qi rubiknetic "$proc/$pid/maps" 2> /dev/null || rc=$?
    if [ "$rc" != 1 ]; then echo "$pid${rest:+ $rest}"; continue; fi        # 0: project module mapped; 2: unreadable
    if tr '\0' '\n' < "$proc/$pid/environ" 2> /dev/null | grep -qi '^VIRTUAL_ENV=.*rubiknetic'; then
      echo "$pid${rest:+ $rest}"; continue
    fi
  done
  return 0
}

mujoco_pids() {
  local proc=${1:?mujoco_pids needs the proc directory} m pid
  shift
  { grep -ls libmujoco "$proc"/[0-9]*/maps 2> /dev/null || true; } | while read -r m; do
    pid=${m#"$proc"/}; pid=${pid%/maps}
    case " $* " in *" $pid "*) continue;; esac
    echo "$pid $(tr '\0' ' ' < "$proc/$pid/cmdline" 2> /dev/null | cut -c1-200)"
  done
  return 0
}

project_jobs() {
  local proc=${1:?project_jobs needs the proc directory}
  shift
  { cat; mujoco_pids "$proc" "$@"; } | project_only "$proc" | awk '!seen[$1]++'
  return 0
}
