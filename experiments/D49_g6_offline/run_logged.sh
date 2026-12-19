# D49 copy (C13 probe launcher): tools/run_logged.sh from branch g4-launcher-fix at commit a9b09ef (2026-12-19),
# copied unchanged below this header because that branch is not merged into g6-offline-tools. If the original
# changes, re-copy it; a test compares the function bodies with the branch file when the branch is reachable.
#
# Sourced (not executed) by the G4 launchers:  . tools/run_logged.sh
#
#   run_logged LOG CMD [ARG...]   run CMD in the foreground; its stdout and stderr are appended to LOG and shown on
#                                 the terminal (tee -a); returns CMD's exit status
#
# Why (FACT, 2026-12-19, pilot_r2 start 1): `CMD 2>&1 | tee -a LOG` waits for EOF on the pipe, not for CMD. run.py's
# deliberate stop is os._exit(3), which skips the multiprocessing shutdown: an idle spawn worker and the
# resource_tracker survived as orphans holding the pipe's write end, so tee, and the launcher, hung for 2 h 20 min.
# The same happens whenever a runner with worker processes dies without shutting its pool down (os._exit, SIGKILL, an
# out-of-memory kill of the parent).
#
# What run_logged does:
#  - CMD gets RUBIKNETIC_LAUNCH_TAG=<unique tag> in its environment; every process it starts inherits it (spawn and
#    fork workers, the resource_tracker). No other variable changes, and the tag is not one of run.py's ENV_COMPARED.
#  - When CMD has exited, processes still carrying the tag are found in /proc/<pid>/environ. After a 2 s grace (a normal
#    shutdown leaves none, or only a resource_tracker that is about to exit) they get SIGTERM, then SIGKILL 5 s later.
#    A line `launcher: ...` lists them in LOG (no "Warning", "REFUSED" or "INTERRUPTED" in it, so the D36 report and
#    tools/post_pilot_check.py parse the log as before). The pipe then closes and tee ends.
#  - No new process group or session: Ctrl-C at the terminal still reaches CMD and its workers as before. tee runs with
#    -i so the runner's last lines after a Ctrl-C (its INTERRUPTED line) still reach LOG; RK_INTERRUPTED is set to 1 so
#    the caller can stop instead of starting the next run (before this, tee died on Ctrl-C and took the launcher
#    with it).
#  - The exit status is taken inside the pipeline (PIPESTATUS[0] of the wrapper subshell = CMD's status).
#
# Caller pattern (also correct under `set -e`):
#   RC=0; run_logged "$LOG" $P -u script.py ARGS || RC=$?
#   echo "start1 exit $RC" | tee -a "$LOG"
#   [ "$RK_INTERRUPTED" = 1 ] && exit 130
# Tests: tools/test_run_logged.py (no MuJoCo).

RK_INTERRUPTED=0

_rk_tagged_pids() {   # pids whose initial environment holds RUBIKNETIC_LAUNCH_TAG=$1 (grep reads all at once)
  grep -lzxF "RUBIKNETIC_LAUNCH_TAG=$1" /proc/[0-9]*/environ 2> /dev/null | sed -e 's#^/proc/##' -e 's#/environ$##'
}

_rk_reap() {          # stop the processes CMD left behind (see above); report after killing (stdout may be gone)
  local tag=$1 i pids listing="" sent=""
  [ -d /proc ] || return 0
  for i in $(seq 20); do                                   # 2 s grace
    pids=$(_rk_tagged_pids "$tag")
    [ -z "$pids" ] && return 0
    sleep 0.1
  done
  listing=$(ps -o pid=,args= -p "$(echo $pids | tr ' ' ',')" 2> /dev/null | cut -c1-200)
  kill -TERM $pids 2> /dev/null; sent=TERM
  for i in $(seq 50); do                                   # 5 s, then SIGKILL
    pids=$(_rk_tagged_pids "$tag")
    [ -z "$pids" ] && break
    sleep 0.1
  done
  if [ -n "$pids" ]; then kill -KILL $pids 2> /dev/null; sent="TERM, then KILL for $(echo $pids)"; fi
  # (a resource_tracker ignores SIGTERM; it exits by itself once the processes holding its pipe are gone)
  echo "launcher: $(echo "$listing" | grep -c .) process(es) of this run were still alive 2 s after it exited; sent $sent:" >&2
  echo "$listing" | sed 's/^/launcher:   /' >&2
  return 0
}

run_logged() {
  local log=$1 tag rc old_int
  shift
  tag="rk.$$.$(date +%s%N).$RANDOM"
  old_int=$(trap -p INT)
  RK_INTERRUPTED=0
  trap 'RK_INTERRUPTED=1' INT
  (
    trap ':' INT                       # a handler, not SIG_IGN: CMD still gets the default SIGINT; we reap after it
    RUBIKNETIC_LAUNCH_TAG=$tag "$@"
    rc=$?
    _rk_reap "$tag"
    exit $rc
  ) 2>&1 | tee -i -a "$log"
  rc=${PIPESTATUS[0]}
  if [ -n "$old_int" ]; then eval "$old_int"; else trap - INT; fi
  return $rc
}
