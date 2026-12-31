#!/bin/bash
# D51 option tests (PROPOSAL; PREPARED 2026-12-19; NONE HAS RUN). One job per call; MuJoCo jobs one at a time. Runs in
# WSL. Meant to be launched through tools/after_pilot_queue.sh --config tools/after_pilot_option_tests.conf (which
# applies the machine gates before every job), or by hand:
#   bash option_test.sh --list                 jobs, commands, what each needs
#   bash option_test.sh --prepare a2|plain     build (or verify) the throwaway checkout only; no Python, no MuJoCo
#   bash option_test.sh --print-cmd JOB        the exact command line, nothing run
#   bash option_test.sh JOB                    run one job (refuses unless the machine is free: see gates below)
# Throwaway checkouts (WSL disk, never under /mnt): $OT_HOME/code_<kind> (default OT_HOME=~/rubiknetic_optiontests).
#   The tree of the PR2 run commit 2276c24 is exported by Windows git (git.exe archive: read only on the main repo; WSL
#   git 2.43 cannot read the main repo's packs: "unable to read tree"), committed in a fresh WSL-git repo, and its tree
#   hash must equal 132804dc923ba2fef31d50b4fd1510566c3a5da6 (byte-identical content and modes). Then:
#     kind a2     git apply --check + git apply patches/A2_receiver_roll_match.patch (seq_tour.py and its static test),
#                 and experiments/D52_receive_squaring/ copied from this worktree (a2_match.py, test_a2_match.py)
#     kind plain  no change (the code PR2 ran), for the Q3 replay
#   Both get third_party_cad -> /mnt/c/dev/Rubiknetic/third_party_cad (git-ignored robot model and meshes; a checkout
#   without it cannot load the robot) and, added 2026-12-20, a COPY of the main tree's
#   experiments/D8_alignment/results/tables (git-ignored magnet near-field tables; tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz
#   is a PR2 manifest artifact that E4's magnet_availability requires). MANIFEST.txt records the patch, D52 and
#   table sha256; a checkout whose manifest no longer matches is rebuilt.
# Jobs (outputs under experiments/D51_pr2_rca/out/optiontests/<job>/ of this worktree; never under pilot_r2/):
#   a2_s28153_ab          PR2 s28153 straddle, compiled PR2 plan, --stop-after 7, --a2-match ab    (A2 test, option A)
#   a2_s28148_off         D10 s28148 straddle, compiled D10 plan, --stop-after 3, --a2-match off   (A2 paired baseline)
#   a2_s28148_ab          the same with --a2-match ab                                              (A2 test)
#   a2_s28153_off_regress PR2 s28153 with the patch and --a2-match off: must reproduce the PR2 record's trace
#                         (patch off-path regression; optional)
#   a2_check              a2_check.py: the pre-stated A2 pass/fail from the outputs above (light, no MuJoCo)
#   replay_Q3             replay_pr2_t2.py run (PR2 s28153 turn t2; option E), from the plain checkout
#   q3_analyse            replay_pr2_t2.py analyse (light, no MuJoCo)
# Gates when run by hand (the queue applies its own, stricter ones first): PILOT_DONE exists (existence only), `free -g`
# available >= 5 GB, no other process naming seq_tour / replay / make_tour_gif / run_pilot / mujoco. Exit codes: the
# job's own; 2 refused (nothing ran). It never commits, never merges, never writes under pilot_r2/.
set -e
SELF=$(readlink -f "$0")
HERE=$(dirname "$SELF")
D51=$(dirname "$HERE")
RCA=$(dirname "$(dirname "$D51")")
MAIN=/mnt/c/dev/Rubiknetic
PILOT_DONE=$MAIN/experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE
COMMIT=2276c247782d8b2cc96298f9b75b7ba79af4352c
TREE=132804dc923ba2fef31d50b4fd1510566c3a5da6
GITEXE=${OT_GITEXE:-"/mnt/c/Program Files/Git/mingw64/bin/git.exe"}
OT_HOME=${OT_HOME:-$HOME/rubiknetic_optiontests}
PY=/home/fwdev/.venvs/rubiknetic/bin/python
PATCH=$D51/patches/A2_receiver_roll_match.patch
TABLE_REL=experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz
D52=$RCA/experiments/D52_receive_squaring
OUT=$D51/out/optiontests
PLAN_PR2=experiments/D28_g4_planner/results/compiled/pilot_r2/seq_528153.json
PLAN_D10=experiments/D28_g4_planner/results/compiled/pilot_d10/seq_528148.json
ENVV="env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1"

die() { echo "REFUSED: $*" >&2; exit 2; }

kind_of() { case "$1" in a2_s28*) echo a2;; replay_Q3) echo plain;; *) echo none;; esac; }

job_cmd() {
  local j=$1 C="$OT_HOME/code_a2"
  case "$j" in
    a2_s28153_ab)          echo "cd $C && $ENVV PYTHONPATH=$C/src $PY -B -u experiments/D28_g4_planner/seq_tour.py --seed 28153 --hold straddle --plan $C/$PLAN_PR2 --stop-after 7 --a2-match ab --out $OUT/$j --tag $j";;
    a2_s28148_off)         echo "cd $C && $ENVV PYTHONPATH=$C/src $PY -B -u experiments/D28_g4_planner/seq_tour.py --seed 28148 --hold straddle --plan $C/$PLAN_D10 --stop-after 3 --a2-match off --out $OUT/$j --tag $j";;
    a2_s28148_ab)          echo "cd $C && $ENVV PYTHONPATH=$C/src $PY -B -u experiments/D28_g4_planner/seq_tour.py --seed 28148 --hold straddle --plan $C/$PLAN_D10 --stop-after 3 --a2-match ab --out $OUT/$j --tag $j";;
    a2_s28153_off_regress) echo "cd $C && $ENVV PYTHONPATH=$C/src $PY -B -u experiments/D28_g4_planner/seq_tour.py --seed 28153 --hold straddle --plan $C/$PLAN_PR2 --stop-after 7 --a2-match off --out $OUT/$j --tag $j";;
    a2_check)              echo "cd $D51 && { $ENVV $PY -B option_tests/a2_check.py --out $OUT || [ \$? -eq 1 ]; }";;   # 1 = pre-stated FAIL (a result): job ok
    replay_Q3)             C="$OT_HOME/code_plain"; echo "cd $C && $ENVV PYTHONPATH=$C/src $PY -B -u $D51/replay_pr2_t2.py run --code $C --out $D51/out";;
    q3_analyse)            echo "cd $D51 && $ENVV $PY -B replay_pr2_t2.py analyse --folder $D51/out/Q3";;
    *) return 1;;
  esac
}
JOBS="a2_s28153_ab a2_s28148_off a2_s28148_ab a2_s28153_off_regress a2_check replay_Q3 q3_analyse"

manifest() {  # what the checkout of a kind must contain besides the tree of COMMIT
  echo "commit $COMMIT"; echo "tree $TREE"; echo "kind $1"
  sha256sum "$MAIN/$TABLE_REL" | sed "s#  .*#  $TABLE_REL#"
  if [ "$1" = a2 ]; then
    sha256sum "$PATCH" | sed "s#  .*#  patches/A2_receiver_roll_match.patch#"
    for f in a2_match.py test_a2_match.py; do sha256sum "$D52/$f" | sed "s#  .*#  D52/$f#"; done
  fi
}

prepare() {  # build or verify $OT_HOME/code_<kind>
  local kind=$1 C="$OT_HOME/code_$1"
  case "$C" in /mnt/*) die "checkout path $C is under /mnt";; esac
  [ -x "$GITEXE" ] || die "Windows git not found at $GITEXE (set OT_GITEXE)"
  [ "$kind" = plain ] || [ -f "$PATCH" ] || die "$PATCH missing"
  if [ -f "$C/MANIFEST.txt" ] && [ "$(cat "$C/MANIFEST.txt")" = "$(manifest "$kind")" ]; then
    echo "checkout $C up to date"; return 0
  fi
  echo "building $C"
  rm -rf "$C"; mkdir -p "$C"
  "$GITEXE" -c core.autocrlf=false -C C:/dev/Rubiknetic archive --format=tar "$COMMIT" | tar -x -C "$C"
  ( cd "$C" || exit 3
    git init -q
    git add -A -f
    t=$(git write-tree)
    [ "$t" = "$TREE" ] || { echo "TREE MISMATCH: $t != $TREE" >&2; exit 4; }
    git -c user.name=throwaway -c user.email=throwaway@localhost commit -qm "throwaway: tree of $COMMIT"
    if [ "$kind" = a2 ]; then
      git apply --check "$PATCH"
      git apply "$PATCH"
      mkdir -p experiments/D52_receive_squaring
      cp "$D52/a2_match.py" "$D52/test_a2_match.py" experiments/D52_receive_squaring/
    fi
    ln -s "$MAIN/third_party_cad" third_party_cad
    mkdir -p experiments/D8_alignment/results
    cp -a "$MAIN/experiments/D8_alignment/results/tables" experiments/D8_alignment/results/
  ) || die "checkout $C could not be built"
  [ -f "$C/third_party_cad/robot/generated/xarm7_g2_1305+.xml" ] || die "robot model not reachable through $C/third_party_cad"
  [ -f "$C/$TABLE_REL" ] || die "magnet table $TABLE_REL not in $C"
  manifest "$kind" > "$C/MANIFEST.txt"
  echo "checkout $C ready"
}

gates() {
  [ "${OT_SKIP_GATES:-0}" = 1 ] && return 0          # set by the queue, which has applied its own gates
  [ -e "$PILOT_DONE" ] || die "PILOT_DONE absent ($PILOT_DONE): PR2 has not ended"
  local av; av=$(free -g | awk '/^Mem:/ {print $7}')
  [[ "$av" =~ ^[0-9]+$ ]] && [ "$av" -ge 5 ] || die "only '$av' GB available (free -g), need 5"
  local other; other=$(ps -eo pid,args | awk -v me=$$ -v pp=$PPID 'NR > 1 && $1 != me && $1 != pp' \
    | grep -E 'seq_tour|replay(_pr2)?(_t2)?\.py|make_tour_gif\.py|run_pilot\.sh|mujoco' | grep -v option_test.sh || true)
  [ -z "$other" ] || die "another MuJoCo job runs: $(echo "$other" | tr '\n' ';')"
}

case "${1:-}" in
  --list)
    for j in $JOBS; do printf '%-22s %-6s %s\n' "$j" "$(kind_of "$j")" "$(job_cmd "$j")"; done; exit 0;;
  --print-cmd)
    job_cmd "${2:-}" || die "unknown job '${2:-}'"; exit 0;;
  --prepare)
    case "${2:-}" in a2|plain) prepare "$2"; exit 0;; *) die "--prepare a2|plain";; esac;;
  -h|--help|"")
    sed -n '2,32p' "$SELF"; exit 0;;
esac
J=$1
cmd=$(job_cmd "$J") || die "unknown job '$J' (--list)"
gates
k=$(kind_of "$J")
[ "$k" = none ] || prepare "$k"
case "$J" in a2_s28*) mkdir -p "$OUT/$J";; esac
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) option_test $J: $cmd"
exec bash -c "$cmd"
