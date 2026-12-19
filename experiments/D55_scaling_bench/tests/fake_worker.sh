#!/bin/bash
# D55 test double for seq_tour.py (no MuJoCo, no Python): burns CPU for BURN_MS milliseconds, then writes the
# executor's record file name (tour_<SEED>_<TAG>.json) with sim_time_s / wall_s and a small trace_*.npz stand-in.
# usage: fake_worker.sh OUT SEED TAG BURN_MS SIM_S EXIT_CODE MODE   (MODE: ok | hang | norecord | harness_error)
set -u
out=$1; seed=$2; tag=$3; burn_ms=$4; sim=$5; code=$6; mode=$7
start_us=${EPOCHREALTIME/./}
if [ "$mode" = "hang" ]; then
  sleep 300 &
  wait $!
  exit 0
fi
end_us=$(( start_us + burn_ms * 1000 ))
while (( ${EPOCHREALTIME/./} < end_us )); do :; done
now_us=${EPOCHREALTIME/./}
wall=$(printf '%d.%06d' $(( (now_us - start_us) / 1000000 )) $(( (now_us - start_us) % 1000000 )))
printf 'x%.0s' {1..100} > "$out/trace_${seed}_${tag}.npz"
if [ "$mode" != "norecord" ]; then
  if [ "$mode" = "harness_error" ]; then he='"boom"'; else he='null'; fi
  printf '{"seed": %s, "sim_time_s": %s, "wall_s": %s, "ops_completed": 4, "handoffs_completed": 2, "safe_stop": null, "harness_error": %s, "stop_after": 2, "void": false}\n' \
    "$seed" "$sim" "$wall" "$he" > "$out/tour_${seed}_${tag}.json"
fi
echo "TOUR_DONE fake"
exit "$code"
