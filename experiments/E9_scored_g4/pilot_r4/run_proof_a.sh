#!/bin/bash
# Practice round 4 (PR4): starts proof run A in the clone, in a window of its own (RUN_CARD.md, step 2). About 2.4 hours. NOT BEFORE the user's yes.
{
. "$(dirname "$0")/common.sh"
right_place; pushed; model_there; alone
S=${PR4_STEP3:-/mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs/out/aim3/d887114}
awk -v a="$(free_gb)" 'BEGIN {exit !(a >= 4)}' || die "only $(free_gb) GB free, 4 GB needed"
$P -B "$D/proof_run_a.py" dry --step3 "$S" || exit 2
[ "${1:-}" = --check ] && exit 0
. tools/run_logged.sh || die "tools/run_logged.sh cannot be read"
mkdir -p "$D/logs"; O=$D/proof_a/run_$(date -u +%Y%m%dT%H%M%SZ)
RC=0; run_logged "$D/logs/proof_a.log" $P -u -B "$D/proof_run_a.py" run --step3 "$S" --out "$O" || RC=$?
echo "proof run A exit $RC (0 equal; 1 different: no round, back to the coordinator and the user)" | tee -a "$D/logs/proof_a.log"
exit $RC; }
