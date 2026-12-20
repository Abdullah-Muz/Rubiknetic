"""G5 zero-confident-wrong rule: sample sizes and machine cost (arithmetic only; no render, no MuJoCo).

DRAFT / PROPOSAL support for G5_OPEN_DECISIONS.md item R2 (per-condition vs pooled H1). Reads nothing; every input
is a constant copied from committed D47 results (source in the comment next to it). Writes results_zero_cw_n.json.

Statistics (as step9_tools.py, draft §6.1): one-sided exact (Clopper-Pearson) 95 % upper bound; for k = 0 it is
1 - alpha^(1/n) (the "rule of three" 3/n is its large-n approximation).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from scipy.stats import beta, binom

ALPHA = 0.05
HERE = Path(__file__).resolve().parent

# ---- inputs (FACT, committed D47 results; DEV, kinematic posed states) ---------------------------------------------
RENDER_S = (0.94, 1.21)        # S2_BUDGET.md §1: median render time per 640x480 image, one core, across runs
EST_COLD_S = 13.0              # S2_BUDGET.md §1: estimate per view, cold occlusion cache (12.6-13.3 s)
SENSOR_S = 0.25                # S2_BUDGET.md §1: sensor_noise.apply per frame (0.18-0.26 s)
RENDERS_SV = {"non_bright": 6.94, "bright": 7.5}   # S2_BUDGET.md §1 (step 9 n = 17; steps 8 + 9 n = 8)
RENDERS_VIEW2 = 7.0            # S2_BUDGET.md §2 cell D (view 2 metered)
# identification rates (point estimates; reported = KNOWN)
P_ID = {
    "sv_noiseless_non_bright": (14, 17),   # step 9 battery, README step 9 / brief E2-1
    "sv_noiseless_bright": (2, 5),         # step 9 battery
    "sv_noiseless_all": (16, 22),          # step 9 battery
    "sv_bayer_nominal_AE": (25, 78),       # step 13 = step 14, AE single view, 26 states x 3 seeds (README step 14)
    "fused_noiseless": (22, 22),           # step 10 fused (README step 10 item 2)
    "fused_bayer_nominal": (63, 66),       # step 13 = step 14 fused, 22 states x 3 seeds
}


def ub0(n: int) -> float:
    """One-sided exact 95 % upper bound with 0 events in n."""
    return 1.0 - ALPHA ** (1.0 / n)


def ub(k: int, n: int) -> float:
    return 1.0 if k >= n else float(beta.ppf(1 - ALPHA, k + 1, n - k))


def n_for_bound(p: float, k: int = 0) -> int:
    n = k + 1
    while ub(k, n) > p:
        n += 1
    return n


def states_for(n_rep: int, p: float, assurance: float = 0.9) -> tuple[int, int]:
    """(expected states n_rep / p, states needed for P(reported >= n_rep) >= assurance)."""
    exp = math.ceil(n_rep / p)
    s = exp
    while binom.sf(n_rep - 1, s, p) < assurance:
        s += 1
    return exp, s


def sec_per_state(kind: str, cell: str = "non_bright", noise: bool = False, n3: bool = True) -> tuple[float, float]:
    r = RENDERS_SV[cell] + (RENDERS_VIEW2 if kind == "fused" else 0.0)
    est = EST_COLD_S * (1 + ((2 if n3 else 1) if kind == "fused" else 0))
    extra = SENSOR_S * r if noise else 0.0
    return tuple(r * t + est + extra for t in RENDER_S)


def hours(states: int, sps: tuple[float, float]) -> tuple[float, float]:
    return tuple(round(states * s / 3600.0, 2) for s in sps)


def main() -> None:
    out: dict = {"status": "ARITHMETIC ONLY (PROPOSAL support); no render, no MuJoCo; inputs copied from committed D47 "
                           "results (see constants in the script)", "alpha_one_sided": ALPHA}
    bounds = [0.05, 0.03, 0.02, 0.01, 0.005, 0.001, 5e-4]
    out["n_for_bound"] = [{"bound": p, "n_k0": n_for_bound(p, 0), "rule_of_three": math.ceil(3 / p),
                           "n_k1": n_for_bound(p, 1)} for p in bounds]
    out["bound_at_n"] = [{"n": n, "ub_k0": round(ub0(n), 5)} for n in (22, 66, 95, 100, 130, 300, 400, 1200)]
    out["p_pass_k0"] = [{"n": n, "true_rate": r, "p_pass": round((1 - r) ** n, 4)}
                        for n in (100, 300, 1200) for r in (1e-4, 5e-4, 1e-3, 3e-3, 1e-2, 3e-2)]
    # pooled test's power against one bad condition (share s of the pool, rate q there, 0 elsewhere)
    out["pooled_power_one_bad_condition"] = [
        {"n_pooled": N, "share": s, "rate_in_condition": q, "p_pass": round((1 - s * q) ** N, 4)}
        for N in (300,) for s in (0.25, 30 / 130) for q in (0.01, 0.03, 0.05, 0.10)]
    rates = {k: a / b for k, (a, b) in P_ID.items()}
    # planning variant: exact two-sided 95 % lower bound of each identification rate (pessimistic sizing)
    for k, (a, b) in P_ID.items():
        rates[k + "_lb95"] = float(beta.ppf(ALPHA / 2, a, b - a + 1)) if a > 0 else 0.0
    out["p_id"] = {k: {"k": a, "n": b, "rate": round(a / b, 4)} for k, (a, b) in P_ID.items()}

    def cost(label, n_rep, p_key, kind, cell="non_bright", noise=False, n3=True):
        p = rates[p_key]
        if p <= 0:
            return {"option": label, "p_id": p_key, "note": "not sizeable (rate 0)"}
        exp, s90 = states_for(n_rep, p)
        sps = sec_per_state(kind, cell, noise, n3)
        r = RENDERS_SV[cell] + (RENDERS_VIEW2 if kind == "fused" else 0.0)
        return {"option": label, "n_reported": n_rep, "p_id": p_key, "rate": round(p, 3), "states_expected": exp,
                "states_90pct": s90, "renders_90pct": round(s90 * r), "s_per_state": [round(x, 1) for x in sps],
                "hours_90pct": hours(s90, sps)}

    rows = []
    for noise, sv, fu in ((False, "sv_noiseless_non_bright", "fused_noiseless"),
                          (True, "sv_bayer_nominal_AE", "fused_bayer_nominal")):
        tag = "bayer_nominal" if noise else "noiseless"
        # O1 per condition, 4 conditions (clean, light_shade, pose_jitter, bright), 300 reported each, single view
        if not noise:
            per = [cost(f"O1 per-condition {c} 300 sv", 300, sv, "sv", "non_bright", noise)
                   for c in ("clean", "light_shade", "pose_jitter")]
            per.append(cost("O1 per-condition bright 300 sv", 300, "sv_noiseless_bright", "sv", "bright", noise))
            rows.append({"camera": tag, "option": "O1 per-condition x4, 300 reported each, single view", "parts": per,
                         "states_90pct": sum(p["states_90pct"] for p in per),
                         "hours_90pct": [round(sum(p["hours_90pct"][i] for p in per), 2) for i in (0, 1)]})
        else:
            per = [cost(f"O1 per-condition {c} 300 sv", 300, sv, "sv", "non_bright", noise)
                   for c in ("clean", "light_shade", "pose_jitter")]
            rows.append({"camera": tag, "option": "O1 per-condition x4, single view (non-bright part only; bright at "
                         "nominal 0/12, not sizeable)", "parts": per,
                         "states_90pct": sum(p["states_90pct"] for p in per),
                         "hours_90pct": [round(sum(p["hours_90pct"][i] for p in per), 2) for i in (0, 1)]})
        per_f = [cost(f"O1f per-condition {c} 300 fused", 300, fu, "fused", "non_bright", noise)
                 for c in ("clean", "light_shade", "pose_jitter", "bright")]
        rows.append({"camera": tag, "option": "O1f per-condition x4, 300 reported each, fused unit "
                     "(bright assumed at the fused rate: ASSUMPTION)", "parts": per_f,
                     "states_90pct": sum(p["states_90pct"] for p in per_f),
                     "hours_90pct": [round(sum(p["hours_90pct"][i] for p in per_f), 2) for i in (0, 1)]})
        rows.append({"camera": tag, **cost("O2 pooled S2, 300 reported, single view only", 300,
                                           sv if noise else "sv_noiseless_all", "sv", "non_bright", noise)})
        rows.append({"camera": tag, **cost("O3 pooled S2, 300 states with the fused unit (PROPOSAL)", 300, fu,
                                           "fused", "non_bright", noise)})
        rows.append({"camera": tag, **cost("O3' same without the N3 control estimate", 300, fu, "fused",
                                           "non_bright", noise, n3=False)})
        rows.append({"camera": tag, **cost("O3 planned at the exact 95 % lower bound of the fused rate", 300,
                                           fu + "_lb95", "fused", "non_bright", noise)})
        rows.append({"camera": tag, **cost("O2 planned at the exact 95 % lower bound of the single-view rate", 300,
                                           (sv if noise else "sv_noiseless_all") + "_lb95", "sv", "non_bright",
                                           noise)})
    # reference: S2 as drafted (100 non-bright + 30 bright, single view): expected reported states
    out["s2_as_drafted_expected_reported"] = {
        "noiseless": round(100 * rates["sv_noiseless_non_bright"] + 30 * rates["sv_noiseless_bright"], 1),
        "bayer_nominal_non_bright_only": round(100 * rates["sv_bayer_nominal_AE"], 1)}
    out["cost"] = rows
    (HERE / "results_zero_cw_n.json").write_text(json.dumps(out, indent=1) + "\n")
    for r in out["n_for_bound"]:
        print(r)
    for r in out["bound_at_n"]:
        print(r)
    for r in rows:
        print({k: v for k, v in r.items() if k != "parts"})


if __name__ == "__main__":
    main()
