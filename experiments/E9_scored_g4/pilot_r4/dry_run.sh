#!/bin/bash
# Practice round 4 (PR4): the whole way with stand-ins, in a throwaway folder. Simulates nothing, loads no MuJoCo, touches no real record.
#   bash experiments/E9_scored_g4/pilot_r4/dry_run.sh
{
. "$(dirname "$0")/common.sh"
cd "$REPO" && exec timeout 900 nice -n 15 $P -B -m pytest -q -p no:cacheprovider experiments/E9_scored_g4/pilot_r4/test_kit.py -k whole_way -s
}
