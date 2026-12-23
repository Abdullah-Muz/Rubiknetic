#!/bin/bash
# P-188 D-3 fault smoke tours: compile the five plans (draws 528135, 528137, 528139, 528141, 528143 = seed + 500000,
# r = 0) with the merged compiler (P1 continuity 0.2 rad, P-195; 10 mm carry stand gate, P-188 G-1 c; allowed set
# k8 minus ranks 5,6,8). UNSCORED. DRAFT: run only after README.md "Before the compile" is complete.
# Static kinematics only (MuJoCo model loads and IK), no simulation; but it IS a MuJoCo job: never alongside another.
# Run in the FOREGROUND of the user's own WSL terminal (no setsid/nohup, not from a Claude Code background shell):
#   bash experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh
# compile_batch.py runs through run_logged (tools/run_logged.sh, fixed 2026-12-19): piped straight into tee, a Pool
# worker orphaned by a crash or an out-of-memory kill of the parent would keep the pipe open and hang the script.
# Refuses: another MuJoCo job running (the round-2 compile, a pilot, a tour, a replay, a provenance recompile); a
# dirty compiler path (experiments/D28_g4_planner/*.py, D22/D26 planner modules, src/); an existing plan folder or
# summary (plans are never overwritten); less than 4 GB available (D39: ~0.66 GB per compile process, 3 workers).
# The body is one { ...; exit; } group: bash reads it whole before running it, so editing or checking out this file
# while it runs cannot change what the running launcher does (merge a change only after the run has ended anyway).
{
cd /mnt/c/dev/Rubiknetic || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
P=/home/fwdev/.venvs/rubiknetic/bin/python
D=experiments/E9_scored_g4/fault_smoke_d3
C=experiments/D28_g4_planner
KEEP=results/compiled/smoke_d3                 # relative to $C (compile_batch's cwd)
OUT=results/compile_smoke_d3_k8x568.json
LOG=results/compile_smoke_d3.log
WORKERS=${D3_COMPILE_WORKERS:-3}
G="git --no-optional-locks"
NOTE="G4 P-188 D-3 fault smoke plans; allowed = run + greedy ranks 1-4,7; 10 mm carry stand gate (P-188 G-1 c); P1 continuity 0.2 rad (P-195)"

die() { echo "REFUSED: $*" >&2; exit 2; }

OTHERS=$(ps -eo pid,args | grep -E 'seq_tour\.py|replay\.py|E9_scored_g4/run\.py|compile_batch\.py|plan_provenance\.py|selfcheck\.py|run_pilot\.sh|run_smoke\.sh|D45_drop_injection' | grep -v grep)
[ -z "$OTHERS" ] || die "another MuJoCo job is running (one job at a time; the round-2 compile must finish first):
$OTHERS"
[ -e "$C/$KEEP" ] && die "$C/$KEEP exists: plans are never overwritten (move it aside only with the user's decision)"
[ -e "$C/$OUT" ] && die "$C/$OUT exists"
[ -e "$D/compiler_commit.txt" ] && die "$D/compiler_commit.txt exists (an earlier compile attempt; review it first)"
DIRTY=$($G status --porcelain --untracked-files=no -- experiments/D28_g4_planner experiments/D22_face_reach experiments/D26_handoff_pilot experiments/D33_edge_precheck src)
[ -z "$DIRTY" ] || die "uncommitted changes in compiler paths (the compiler commit must describe the code):
$DIRTY"
AVAIL=$(free -g | awk '/^Mem:/ {print $7}')
free -g
[ "${AVAIL:-0}" -ge 4 ] || die "only ${AVAIL} GB available (< 4 GB for $WORKERS compile workers)"
. tools/run_logged.sh || die "cannot read tools/run_logged.sh (the start invocation)"

HEAD=$($G rev-parse HEAD)
echo "$HEAD" > "$D/compiler_commit.txt"
{ echo "compile_start_utc $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "compiler_commit $HEAD"; echo "workers $WORKERS"; } | tee -a "$C/$LOG"
cd "$C" || exit 2
RC=0; run_logged "$LOG" $P -B compile_batch.py --seeds 528135,528137,528139,528141,528143 \
    --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers "$WORKERS" \
    --keep "$KEEP" --out "$OUT" --note "$NOTE" || RC=$?
echo "compile exit $RC" | tee -a "$LOG"
[ "$RK_INTERRUPTED" = 1 ] && { echo "interrupted (Ctrl-C) during the compile: stopped (exit $RC)"; exit 130; }
cd /mnt/c/dev/Rubiknetic || exit 2
[ "$RC" = 0 ] || exit "$RC"
# static gate (JSON only, seconds): binding, tag, gate, excluded ranks, 2*pi wrap, A-chain continuity <= 0.2 rad
$P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds 28135,28137,28139,28141,28143 \
    --plans "$C/$KEEP" --out "$D/plan_check.json"
echo "check_plans exit $?"
exit; }
