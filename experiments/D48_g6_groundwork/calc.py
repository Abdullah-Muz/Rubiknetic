"""D48 (UNSCORED; pure arithmetic, no simulation): reliability budget, evidence sizes, throughput and calendar
estimates for G6 groundwork. Every output is INFERENCE from the inputs below; the inputs are FACT (with source) or
ASSUMPTION (marked). Writes calc_out.json next to this file and prints a summary.

Run (WSL): /home/fwdev/.venvs/rubiknetic/bin/python -B experiments/D48_g6_groundwork/calc.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from scipy.stats import beta, binom

HERE = Path(__file__).resolve().parent

# ---- inputs ---------------------------------------------------------------------------------------------------------
# FACT: D35 gate_cost.json via docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md §1.1 (current G4 set, rank 8 excluded, t20)
MIX = {"handoff": 58.9, "carry": 18.5, "turn": 20.0, "t0": 1.0}
N_OPS = sum(MIX.values())                                # 98.4
OPS_PER_MOVE = (MIX["handoff"] + MIX["carry"] + MIX["turn"]) / MIX["turn"]   # 4.87 (INFERENCE: linear in moves)
G4_TOUR_OPS = 29.5                                       # G6 brief §1.2 (six-move tour, current set)
# FACT: D10 per-op counts (D31 ledger via the G6 brief §1.3)
D10 = {"A_all": (6, 116), "B_no_A7d": (3, 116), "C_opt": (1, 113), "D_pooled": (6, 542), "E_pooled_no_A7d": (3, 542)}
# FACT: simulated time per solve (G6 brief §2.2) and RTFs (D10 records; D28 3c; G2 E8 records)
SIM_S_SOLVE = 1930.0
RTF_QUIET, RTF_BUSY = 0.0837, 0.057
# FACT: compile CPU seconds per compiled op, single process per plan (D28 compile summaries: batch k8 L6 32.2,
# pilot_d10 31.3, pilot_r2 24.2 s/op)
COMPILE_S_PER_OP = (24.2, 32.2)
# ASSUMPTION scenarios for aggregate throughput (multiple of one tour alone on a quiet host) at c processes
SCALING = {
    "pessimistic (D28 3c pair: 1.2x at c=2, saturating)": {1: 1.0, 2: 1.2, 4: 1.4, 8: 1.5},
    "middle (no direct evidence: between the two)": {1: 1.0, 2: 1.5, 4: 2.4, 8: 2.8},
    "optimistic (G2 model: 8 workers at RTF 0.043 each vs 0.084 alone)": {1: 1.0, 2: 1.9, 4: 3.5, 8: 4.1},
}
# FACT: D44 / P-194 RSS model (MiB): intercept 513; slope 1.161 MiB/sim-s before F1/F2, about 0.27 after (INFERENCE D44)
RSS_I, RSS_S_OLD, RSS_S_NEW = 513.0, 1.161, 0.27
FLOOR_GB = 2.0                                           # P-193 min_free_mem_gb floor
TARGETS = (0.50, 0.80, 0.95)
CONF = 0.95


def p_needed(S: float, n: float) -> float:
    return 1.0 - S ** (1.0 / n)


def zero_fail_n(p_star: float, conf: float = CONF) -> int:
    """Smallest n with 0 failures whose one-sided upper bound (exact) is <= p_star."""
    return math.ceil(math.log(1 - conf) / math.log(1 - p_star))


def cp_upper(k: int, n: int, conf: float = CONF) -> float:
    return 1.0 if k >= n else float(beta.ppf(conf, k + 1, n - k))


def cp_lower(k: int, n: int, conf: float = CONF) -> float:
    return 0.0 if k <= 0 else float(beta.ppf(1 - conf, k, n - k + 1))


def n_for_power(p_star: float, p_true: float, power: float = 0.8, conf: float = CONF, n_max: int = 200000) -> int | None:
    """Smallest n (coarse search, step 1 % of n) such that P(CP upper bound <= p_star | p_true) >= power."""
    n = max(10, zero_fail_n(p_star, conf))
    while n <= n_max:
        # largest k with upper(k, n) <= p_star
        k = -1
        lo, hi = 0, n
        while lo <= hi:
            mid = (lo + hi) // 2
            if cp_upper(mid, n, conf) <= p_star:
                k, lo = mid, mid + 1
            else:
                hi = mid - 1
        if k >= 0 and binom.cdf(k, n, p_true) >= power:
            return n
        n = int(n * 1.01) + 1
    return None


def solves_zero_fail(S: float, conf: float = CONF) -> int:
    """Solves with 0 failures needed so that the exact one-sided lower bound on S is >= S."""
    return math.ceil(math.log(1 - conf) / math.log(S))


def recovery_success(p: float, n: float, f_rec: float, budget: int | None) -> float:
    """Solve success when a fraction f_rec of op failures is caught and recovered (Poisson approximation; the
    recovered ones cost a retry from a bounded per-solve budget). ASSUMPTION: independence, recovery always works."""
    lam_u = n * p * (1 - f_rec)
    lam_r = n * p * f_rec
    p_no_unrec = math.exp(-lam_u)
    if budget is None:
        return p_no_unrec
    cdf = sum(math.exp(-lam_r) * lam_r ** j / math.factorial(j) for j in range(budget + 1))
    return p_no_unrec * cdf


def main() -> None:
    out: dict = {"inputs": {"mix": MIX, "n_ops": N_OPS, "ops_per_move": OPS_PER_MOVE, "g4_tour_ops": G4_TOUR_OPS,
                            "sim_s_solve": SIM_S_SOLVE, "rtf_quiet": RTF_QUIET, "rtf_busy": RTF_BUSY,
                            "compile_s_per_op": COMPILE_S_PER_OP, "scaling": SCALING}}
    # 1. required per-op rate and evidence
    rel = []
    for n in (N_OPS, 100.0):
        for S in TARGETS:
            p = p_needed(S, n)
            nz = zero_fail_n(p)
            npow = n_for_power(p, p / 2)
            rel.append({"n_ops": n, "S": S, "p_max": p, "ops_zero_fail": nz, "g4_tours_zero_fail": nz / G4_TOUR_OPS,
                        "solves_worth_zero_fail": nz / N_OPS, "ops_power80_if_true_half": npow,
                        "solves_zero_fail_direct": solves_zero_fail(S)})
    out["required"] = rel
    # 2. implied S from D10 cases at 98.4 ops
    out["d10_implied"] = {k: {"p": a / b, "S_98": (1 - a / b) ** N_OPS, "p_upper95": cp_upper(a, b)}
                          for k, (a, b) in D10.items()}
    # 3. scope reductions: scramble/solution length in moves
    lens = []
    for m in (3, 6, 10, 14, 20):
        n = OPS_PER_MOVE * m + 1
        row = {"moves": m, "ops": n}
        for S in TARGETS:
            row[f"p_max_S{int(S*100)}"] = p_needed(S, n)
        for k, (a, b) in D10.items():
            row[f"S_{k}"] = (1 - a / b) ** n
        lens.append(row)
    out["by_length"] = lens
    # 4. recovery
    rec = []
    for case, (a, b) in (("B_no_A7d", D10["B_no_A7d"]), ("E_pooled_no_A7d", D10["E_pooled_no_A7d"]),
                         ("C_opt", D10["C_opt"])):
        p = a / b
        for f in (0.0, 0.5, 0.8, 0.9):
            for K in (3, 10, None):
                rec.append({"case": case, "p": p, "f_rec": f, "budget": K,
                            "S": recovery_success(p, N_OPS, f, K)})
    out["recovery"] = rec
    # 5. throughput and calendar
    h_alone_quiet = SIM_S_SOLVE / RTF_QUIET / 3600
    h_alone_busy = SIM_S_SOLVE / RTF_BUSY / 3600
    cal = []
    for name, sc in SCALING.items():
        for c in (1, 4, 8):
            per_solve_eff = h_alone_quiet / sc[c]
            for N in (30, 100):
                cal.append({"scenario": name, "c": c, "N": N, "h_per_solve_effective": per_solve_eff,
                            "machine_h": N * per_solve_eff, "days": N * per_solve_eff / 24})
    out["calendar"] = {"h_solve_alone_quiet": h_alone_quiet, "h_solve_alone_busy": h_alone_busy, "rows": cal}
    comp = {"cpu_s_per_plan": [N_OPS * s for s in COMPILE_S_PER_OP]}
    comp["cpu_h_30"] = [30 * x / 3600 for x in comp["cpu_s_per_plan"]]
    comp["cpu_h_100"] = [100 * x / 3600 for x in comp["cpu_s_per_plan"]]
    out["compile"] = comp
    # 6. memory
    mem = {}
    for tag, s in (("before_F1F2", RSS_S_OLD), ("after_F1F2_D44_estimate", RSS_S_NEW),
                   ("after_F1F2_live_PR2_low", 0.32), ("after_F1F2_live_PR2_high", 0.50)):
        P = (RSS_I + s * SIM_S_SOLVE) / 1024
        mem[tag] = {"peak_gb": P, "need_gb": {c: c * P + FLOOR_GB for c in (1, 2, 4, 8)}}
    out["memory"] = mem
    (HERE / "calc_out.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    # summary
    for r in rel:
        print("n %.1f S %.2f p<=%.4f%% zero-fail ops %d (%.1f G4 tours, %.1f solves) power80@p/2 ops %s; direct solves %d"
              % (r["n_ops"], r["S"], 100 * r["p_max"], r["ops_zero_fail"], r["g4_tours_zero_fail"],
                 r["solves_worth_zero_fail"], r["ops_power80_if_true_half"], r["solves_zero_fail_direct"]))
    for k, v in out["d10_implied"].items():
        print("D10 %s p %.3f%% S98 %.2f%% upper95 p %.2f%%" % (k, 100 * v["p"], 100 * v["S_98"], 100 * v["p_upper95"]))
    for r in lens:
        print(r)
    for r in rec:
        print(r)
    print("solve h alone quiet %.2f busy %.2f" % (h_alone_quiet, h_alone_busy))
    for r in cal:
        print("%-70s c %d N %3d eff %.2f h  %.0f h  %.1f d" % (r["scenario"][:70], r["c"], r["N"],
                                                              r["h_per_solve_effective"], r["machine_h"], r["days"]))
    print("compile", comp)
    print("memory", mem)


if __name__ == "__main__":
    main()
