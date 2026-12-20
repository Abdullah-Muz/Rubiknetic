#!/usr/bin/env bash
# Step 1: fresh clone of the public repository (main) into a scratch folder. No simulation.
set -euo pipefail
S=<SCRATCH>
cd "$S"
[ "$(pwd)" = "$S" ] || exit 1
test ! -e "$S/g7_clean"
L="$S/g7_log"
date -u +%Y-%m-%dT%H:%M:%SZ > "$L/01_clone_utc.txt"
{ time GIT_TERMINAL_PROMPT=0 git -c credential.helper= -c core.autocrlf=false clone \
    https://github.com/Abdullah-Muz/Rubiknetic.git "$S/g7_clean" ; } > "$L/01_clone.log" 2>&1
date -u +%Y-%m-%dT%H:%M:%SZ >> "$L/01_clone_utc.txt"
cd "$S/g7_clean"
[ "$(pwd)" = "$S/g7_clean" ] || exit 1
{
  echo "HEAD $(git rev-parse HEAD) ($(git rev-parse --abbrev-ref HEAD))"
  echo "origin/main $(git rev-parse origin/main)"
  echo "status: $(git status --porcelain | wc -l) changed/untracked entries"
  echo "tracked files: $(git ls-files | wc -l)"
  echo "pack size: $(du -sh .git | cut -f1)"
  echo "PR2 results files tracked: $(git ls-files experiments/E9_scored_g4/pilot_r2/run/results | wc -l)"
  echo "third_party_cad present: $(test -e third_party_cad && echo yes || echo no)"
  echo "robot MJCF present: $(test -e third_party_cad/robot/generated/xarm7_g2_1305+.xml && echo yes || echo no)"
  echo "D8 tables dir present: $(test -e experiments/D8_alignment/results/tables && echo yes || echo no)"
} >> "$L/01_clone_utc.txt"
cat "$L/01_clone_utc.txt"
