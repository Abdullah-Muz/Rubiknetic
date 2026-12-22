# tools/project_jobs.sh: sourced (not run) by the launchers whose one-job-at-a-time check reads the process list.
# PROPOSAL 2026-12-22 (docs/PROPOSAL_LAUNCHER_PROJECT_SCOPE.md); used only once the launcher patches in
# tools/launcher_scope/ are applied under their decision-log row (draft in docs/ROWS_AFTER_PR3_DRAFT.md).
#
# project_only PROC reads "pid rest" lines on stdin (ps output; a header or any line not starting with a pid is
# skipped) and prints only the lines of this project's processes: those whose working directory (PROC/<pid>/cwd) or
# line contains "rubiknetic" in any case (the main tree /mnt/c/dev/Rubiknetic, every Rubiknetic_wt_* worktree, the
# venv /home/fwdev/.venvs/rubiknetic). It fails safe: a live process whose working directory cannot be read is kept;
# a process that has exited since the list was read is dropped. This is P-218 (1)'s rule ("the launcher's other-job
# refusal applies only to this project's scripts; a polypanda argument matching the replay pattern is not this
# project's job"), there for PR3 only, here for the jobs after PR3.
project_only() {
  local proc=${1:?project_only needs the proc directory} pid rest cwd
  while read -r pid rest; do
    [[ "$pid" =~ ^[0-9]+$ ]] || continue
    if cwd=$(readlink "$proc/$pid/cwd" 2> /dev/null); then
      case "${cwd,,} ${rest,,}" in *rubiknetic*) ;; *) continue;; esac
    elif [ ! -e "$proc/$pid" ]; then
      continue
    fi
    echo "$pid $rest"
  done
}
