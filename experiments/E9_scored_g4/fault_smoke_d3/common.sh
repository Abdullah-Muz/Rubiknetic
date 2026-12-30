# Sourced by the programs of the planned-fault tours D-3. Everything not named here is practice round 4's (pilot_r4/common.sh): the clone of its own, git under Linux, clean and pushed commits, one simulation at a time, memory.
. "$(dirname "${BASH_SOURCE[0]}")/../pilot_r4/common.sh"
D=experiments/E9_scored_g4/fault_smoke_d3
R4=experiments/E9_scored_g4/pilot_r4
PLANS=experiments/D28_g4_planner/results/compiled/smoke_d3
BRANCH=g4-d3-run
SEEDS=28135,28137,28139,28141,28143
NEED_GB=4; NEED_DISK_GB=10
free_disk_gb() { if [ "${PR4_TEST:-0}" = 1 ] && [ -n "${D3_DISK_GB:-}" ]; then echo "$D3_DISK_GB"; else df -Pk "$REPO" | awk 'NR == 2 {printf "%.1f", $4 / 1048576}'; fi; }
disk_there() { awk -v a="$(free_disk_gb)" -v n="$NEED_DISK_GB" 'BEGIN {exit !(a >= n)}' || die "only $(free_disk_gb) GB of disk free, $NEED_DISK_GB GB needed"; }
approved() {                                          # sets FREEZE; refuses every row that is not the user's yes to D-3 itself
  FREEZE=$($P -B "$D/approval.py" start "${1:-}") || die "no approval: the call needs --approval P-NNN, a row of docs/DECISION_LOG.md in which the user allows D-3 (RUN_CARD.md, \"The rows\")"
  $P -B "$D/frozen_check.py" --freeze "$FREEZE" || die "the code is not the frozen code that practice round 4 has flown (lines above)"
}
