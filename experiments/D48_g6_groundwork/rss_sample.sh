#!/bin/bash
# read-only sampler of the PR2 tour worker's memory from /proc (no signal, no ptrace)
OUT=$1; N=${2:-80}
for i in $(seq 1 $N); do
  for p in $(pgrep -P $(pgrep -f 'E9_scored_g4/run.py smoke' | head -1) -f spawn_main ); do
    if tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null | grep -q rubiknetic; then
      et=$(ps -o etimes= -p $p | tr -d ' ')
      rss=$(awk '/VmRSS/{print $2}' /proc/$p/status 2>/dev/null); hwm=$(awk '/VmHWM/{print $2}' /proc/$p/status 2>/dev/null)
      echo "$(date -u +%FT%TZ) pid $p etimes $et VmRSS_kB $rss VmHWM_kB $hwm load $(cut -d' ' -f1 /proc/loadavg) avail_MB $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)" >> $OUT
    fi
  done
  sleep 30
done
