#!/bin/bash
# D-3: the five plans (draws 528135, 528137, 528139, 528141, 528143) with the compiler and settings of rounds 3 and 4, the plan gate, the list of the tours. UNSCORED; no simulation step. Only with the user's row.
#   bash experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh --approval P-NNN       in the clone (RUN_CARD.md, step 2); about 1 hour with one process
# A plan that cannot be made, fails the gate or has no operation for its fault goes back to the user: D-3 has no rule for another draw. Nothing is written over.
# Exit 3: no plan is at fault. Either the compiler was silent for D3_SILENT_S seconds (3600; whole seconds, never less: "2h" or a small number would end a healthy compiler after minutes; the slowest plan so far took 1621, P-307), because the kernel killed its worker and its parent waits for ever; or a plan broke off with an error of our own (compile_batch.py writes that down and ends with 0).
{
. "$(dirname "$0")/common.sh"
[ $# = 2 ] && [ "$1" = --approval ] || { echo "usage: $0 --approval P-NNN" >&2; exit 2; }
SILENT_S=${D3_SILENT_S:-3600}; EVERY_S=60; [ "${PR4_TEST:-0}" != 1 ] || EVERY_S=${D3_SILENT_POLL_S:-60}
case "$SILENT_S" in *[!0-9]*) die "D3_SILENT_S=$SILENT_S: whole seconds only, for example 7200";; esac
[ "${PR4_TEST:-0}" = 1 ] || [ "$SILENT_S" -ge 3600 ] || die "D3_SILENT_S=$SILENT_S: 3600 or more; the slowest plan so far took 1621 seconds without a sign"
right_place; approved "$2"; pushed; model_there; alone; disk_there
C=experiments/D28_g4_planner
OUT=results/compile_smoke_d3_k8x568.json; LOG=results/compile_smoke_d3.log
for f in "$PLANS" "$C/$OUT" "$D/compiler_commit.txt" "$D/trials.json" "$D/plan_check.json" "$D/plan_summary.json" "$D/compile_provenance.json"; do [ ! -e "$f" ] || die "$f exists; nothing is written over"; done
awk -v a="$(free_gb)" 'BEGIN {exit !(a >= 2)}' || die "only $(free_gb) GB free, 2 GB needed"
. tools/run_logged.sh || die "tools/run_logged.sh cannot be read"
$G rev-parse HEAD > "$D/compiler_commit.txt"
cd "$C" || exit 2
SILENT=$(mktemp) || die "no temporary file"; trap 'rm -f "$MAINLOG" "$SILENT"' EXIT
limited() {                                                   # limited CMD...: CMD in the foreground (Ctrl-C reaches it), ended if $LOG does not grow. Looks are counted, not the clock: a laptop that slept is no silence
  local w rc
  ( n=0; was=; every=$EVERY_S; most=$(awk -v s="$SILENT_S" -v e="$every" 'BEGIN {print int(s / e + 0.999)}')
    while kill -0 $$; do
      env -u RUBIKNETIC_LAUNCH_TAG sleep "$every"; now=$(stat -c %s "$LOG")
      [ "$now" = "$was" ] && n=$((n + 1)) || n=0
      was=$now; [ "$n" -lt "$most" ] || { echo silent > "$SILENT"; kill -TERM $(_rk_tagged_pids "$RUBIKNETIC_LAUNCH_TAG"); env -u RUBIKNETIC_LAUNCH_TAG sleep 10; kill -KILL $(_rk_tagged_pids "$RUBIKNETIC_LAUNCH_TAG"); exit; }      # still here after 10 s: it is deaf to TERM
    done ) > /dev/null 2>&1 < /dev/null & w=$!
  "$@"; rc=$?
  kill "$w" 2> /dev/null; wait "$w" 2> /dev/null
  return $rc
}
RC=0; run_logged "$LOG" limited $P -B compile_batch.py --seeds 528135,528137,528139,528141,528143 \
    --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 1 --keep results/compiled/smoke_d3 --out "$OUT" \
    --note "G4 P-188 D-3 fault smoke plans, c1; settings of rounds 3 and 4: run + greedy ranks 1-4,7; 10 mm carry stand gate; continuity 0.2 rad" || RC=$?
echo "compile exit $RC" | tee -a "$LOG"
cd "$REPO" || exit 2
again() { echo "No plan is at fault and no draw is exchanged. To make the five plans again (the same draws give the same plans): rm -rf $PLANS $C/$OUT $D/compiler_commit.txt, then the same command. Tell the user that it happened." >&2; exit 3; }
[ "$RC" = 0 ] || [ ! -s "$SILENT" ] || { echo "STOPPED: no sign of the compiler for $SILENT_S seconds. Probably the kernel killed its worker for want of memory (dmesg | tail)." >&2; again; }
[ "$RC" = 0 ] || { echo "Not all plans were made: back to the user. An interrupted run: remove $PLANS, $C/$OUT and $D/compiler_commit.txt, then the same command." >&2; exit "$RC"; }
OWN=$($P -B -c "import json, sys; print('; '.join(f\"{x['moves']}: {x['fail'].get('why')}\" for x in json.load(open(sys.argv[1], encoding='utf-8'))['records'] if (x['fail'] or {}).get('kind') == 'harness'))" "$C/$OUT") || die "$C/$OUT cannot be read"
[ -z "$OWN" ] || { echo "AN ERROR OF OUR OWN while a plan was made, not a plan that fails the gate: $OWN" >&2; again; }
$P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds "$SEEDS" --plans "$PLANS" --out "$D/plan_check.json" || die "a plan fails the plan gate: back to the user"
$P -B "$D/make_trials.py" || die "the list was not written: back to the user"
echo; echo "Next: commit and push, then measure_gaps.sh (RUN_CARD.md, step 3):"
echo "  git add $PLANS $C/$OUT $D/compiler_commit.txt $D/plan_check.json $D/trials.json $D/compile_provenance.json $D/plan_summary.json && git add -f $C/$LOG"
exit 0; }
