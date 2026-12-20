#!/bin/bash
# G4 pre-freeze pilot round 3 (PR3; P-208 (2)): compile the ten plans, draws 528163-528172 (= seed + 500000, r = 0),
# with the merged compiler at the launch-candidate commit (P1 continuity 0.2 rad, P-195; 10 mm carry stand gate,
# P-188 G-1 c; allowed set k8 minus ranks 5,6,8), exactly as round 2 (pilot_r2/README.md "Commands"; P-196), then the
# static plan gate. UNSCORED. DRAFT: NOT RUN; run only after README.md "Before launch" steps 1-3 (rows recorded,
# merges and B01 committed). Static kinematics only (MuJoCo model loads and IK), no simulation; but it IS a MuJoCo
# job: never alongside another.
# Machine time (FACT, round 2: experiments/D28_g4_planner/results/compile_pilot_r2.log, 2026-12-18): 12 plans in
# 2872 s with 3 workers, per plan 424-885 s (mean 661 s); D39/D42: about 0.66 GB per compile process.
# INFERENCE: 10 plans with 3 workers take about 40 min (12 -> 10 plans at round 2's rate: about 2390 s; at worst four
# waves of the slowest plan, about 59 min); about 2 GB of memory.
# Run in the FOREGROUND of the user's own WSL terminal (no setsid/nohup, not from a Claude Code background shell):
#   bash experiments/E9_scored_g4/pilot_r3/compile_plans.sh
# compile_batch.py runs through run_logged (tools/run_logged.sh, fixed 2026-12-19): piped straight into tee, a Pool
# worker orphaned by a crash or an out-of-memory kill of the parent would keep the pipe open and hang the script.
# Refuses: another MuJoCo job running; a dirty compiler path; an existing plan folder, summary or compiler_commit.txt
# (plans are never overwritten); less than 4 GB available.
# Tests: PR3_TEST=1 with PR3_REPO, PR3_P, PR3_PS, PR3_FREE_GB (as run_pilot.sh; pilot_r3/test_kit.py).
# The body is one { ...; exit; } group: bash reads it whole before running it.
{
REAL_REPO=/mnt/c/dev/Rubiknetic
if [ "${PR3_TEST:-0}" = 1 ]; then
  REPO=${PR3_REPO:?PR3_REPO is required in test mode}
  [ "$(readlink -f "$REPO")" = "$(readlink -f "$REAL_REPO" 2> /dev/null || echo none)" ] \
    && { echo "REFUSED: test mode on the real repository" >&2; exit 2; }
  P=${PR3_P:?PR3_P is required in test mode}
  PSCMD=${PR3_PS:-ps -eo pid,ppid,args}
  AVAIL=${PR3_FREE_GB:?PR3_FREE_GB is required in test mode}
else
  REPO=$REAL_REPO
  P=/home/fwdev/.venvs/rubiknetic/bin/python
  PSCMD="ps -eo pid,ppid,args"
  AVAIL=$(free -g | awk '/^Mem:/ {print $7}')
fi
cd "$REPO" || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
D=experiments/E9_scored_g4/pilot_r3
C=experiments/D28_g4_planner
KEEP=results/compiled/pilot_r3                 # relative to $C (compile_batch's cwd)
OUT=results/compile_pilot_r3_k8x568.json
LOG=results/compile_pilot_r3.log
SEEDS=28163-28172
DRAWS=528163,528164,528165,528166,528167,528168,528169,528170,528171,528172
WORKERS=${PR3_COMPILE_WORKERS:-3}
G="git --no-optional-locks"
NOTE="G4 pre-freeze pilot round 3 PR3 (P-208 (2), variant B c1 only; plans are hold-independent); allowed = run + greedy ranks 1-4,7; 10 mm carry stand gate (P-188 G-1 c); P1 continuity 0.2 rad (P-195)"

die() { echo "REFUSED: $*" >&2; exit 2; }

OTHERS=$($PSCMD | PR3_RE='seq_tour[.]py|replay[A-Za-z0-9_]*[.]py|after_pilot_queue|E9_scored_g4/run[.]py|compile_batch[.]py|plan_provenance[.]py|selfcheck[.]py|run_pilot[.]sh|run_smoke[.]sh|compile_plans[.]sh|D45_drop_injection|make_tour_gif' \
  awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON["PR3_RE"]')
[ -z "$OTHERS" ] || die "another MuJoCo job is running (one job at a time):
$OTHERS"
[ -e "$C/$KEEP" ] && die "$C/$KEEP exists: plans are never overwritten (move it aside only with the user's decision)"
[ -e "$C/$OUT" ] && die "$C/$OUT exists"
[ -e "$D/compiler_commit.txt" ] && die "$D/compiler_commit.txt exists (an earlier compile attempt; review it first)"
DIRTY=$($G status --porcelain --untracked-files=no -- experiments/D28_g4_planner experiments/D22_face_reach experiments/D26_handoff_pilot experiments/D33_edge_precheck src)
[ -z "$DIRTY" ] || die "uncommitted changes in compiler paths (the compiler commit must describe the code):
$DIRTY"
[ "${AVAIL:-0}" -ge 4 ] 2> /dev/null || die "only ${AVAIL} GB available (< 4 GB for $WORKERS compile workers)"
echo "available memory: ${AVAIL} GB"
. tools/run_logged.sh || die "cannot read tools/run_logged.sh (the start invocation)"

HEAD=$($G rev-parse HEAD)
echo "$HEAD" > "$D/compiler_commit.txt"
{ echo "compile_start_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "compiler_commit $HEAD"; echo "workers $WORKERS"; } | tee -a "$C/$LOG"
cd "$C" || exit 2
RC=0; run_logged "$LOG" $P -B compile_batch.py --seeds "$DRAWS" \
    --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers "$WORKERS" \
    --keep "$KEEP" --out "$OUT" --note "$NOTE" || RC=$?
echo "compile exit $RC" | tee -a "$LOG"
[ "$RK_INTERRUPTED" = 1 ] && { echo "interrupted (Ctrl-C) during the compile: stopped (exit $RC)"; exit 130; }
cd "$REPO" || exit 2
[ "$RC" = 0 ] || exit "$RC"
# static gate (JSON only, seconds): binding, tag, gate, excluded ranks, 2*pi wrap, A-chain continuity <= 0.2 rad
$P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds "$SEEDS" --plans "$C/$KEEP" --out "$D/plan_check.json"
RC=$?
echo "check_plans exit $RC (0 every gate passes; 1 a gate fails: back to the user, not a draw to skip)"
exit $RC; }
