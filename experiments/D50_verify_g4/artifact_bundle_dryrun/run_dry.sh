#!/bin/bash
set -euo pipefail
free -g
avail=$(free -g | awk '/^Mem:/{print $7}')
if [ "$avail" -lt 5 ]; then echo "only ${avail} GB available; stop"; exit 9; fi
cd /mnt/c/dev/Rubiknetic_wt_g7_repro
test "$(pwd)" = /mnt/c/dev/Rubiknetic_wt_g7_repro
T=<SCRATCH>/g7bundle_test
PY="/home/fwdev/.venvs/rubiknetic/bin/python -B"
export OMP_NUM_THREADS=1
echo "== syntax check of patched copies"
$PY -c "import ast,sys; [ast.parse(open(p,encoding='utf-8').read()) for p in sys.argv[1:]]; print('ast ok')" \
  <SCRATCH>/patchwork/b/experiments/E9_scored_g4/verdict.py \
  <SCRATCH>/patchwork/b/experiments/D36_pilot_report/report.py
echo "== T1 dry run, real PR2 manifest (git main), source = main working tree (read only)"
set +e
/usr/bin/time -f "wall %e s, maxrss %M KB" $PY tools/build_artifact_bundle.py --repo /mnt/c/dev/Rubiknetic \
  --manifest-rev main --tracked-rev main --source-root /mnt/c/dev/Rubiknetic --list --json $T/t1_plan.json
echo "exit $?"
echo "== T2 dry run with a manifest that lists a denied STEP-derived file and an unclassified file"
cat > $T/fake_manifest.json <<'J'
{"commit": "test", "artifacts": {
 "third_party_cad/robot/g2_step_derived/step_measurements.json": "00",
 "third_party_cad/Assembled_Rubiks_Cube.glb": "00",
 "third_party_cad/other/thing.stl": "00",
 "experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz": "c2ff0fcc4443419c8fa06b43cbbae24f5d541843ac9500a1b75bb378ffd2481f"}}
J
$PY tools/build_artifact_bundle.py --repo /mnt/c/dev/Rubiknetic --tracked-rev main --manifest $T/fake_manifest.json \
  --source-root /mnt/c/dev/Rubiknetic --list
echo "exit $?"
echo "== T3 --write into a git working tree is refused before any work"
$PY tools/build_artifact_bundle.py --repo /mnt/c/dev/Rubiknetic --tracked-rev main --source-root /mnt/c/dev/Rubiknetic \
  --write --out /mnt/c/dev/Rubiknetic_wt_g7_repro/should_not_exist
echo "exit $?"
test ! -e /mnt/c/dev/Rubiknetic_wt_g7_repro/should_not_exist && echo "no folder created"
echo "== T4 --write without --out"
$PY tools/build_artifact_bundle.py --repo /mnt/c/dev/Rubiknetic --write
echo "exit $?"
