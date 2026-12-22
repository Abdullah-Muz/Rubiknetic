"""D49: G6 reliability projections on PR2's c1 operations only (0 failures in 141), for G4 narrowed to c1 receives
(P-211) (UNSCORED; offline arithmetic only; no simulation, no record read).

Why (`FACT`, DECISION_LOG on ``main``): P-209..P-212 (2026-12-20) narrow G4 to one-layer (c1) receives and run round 3
(PR3: seeds 28163-28172, 10 tours, 10/10 rule); a G4 pass carries "(c1 one-layer receives only, narrowed after PR2)".
G6 runs on the G4 controller as it will be frozen: c1 receives only, and only if PR3 passes (if PR3 fails no fourth
round follows and the scope returns to the user, P-210 (2), so G6 has nothing to run on). The G6 planning rate is
therefore PR2's c1 exposure: 0 of 141 operations failed (5 tours; a post hoc split, ``RELIABILITY_UPDATE_PR2_FINAL.md``
§2.3). Zero events give no usable point estimate (it would project 100 %), so this script reports ranges only:

- frequentist (`INFERENCE`): per-solve success at the exact one-sided 95 % upper bound of the per-op rate and at the
  two-sided Clopper-Pearson upper end (the pessimistic ends; the optimistic end is 100 %);
- Bayesian (`ASSUMPTION`: one common per-op failure rate with a Beta prior, independent operations, no retries):
  posterior predictive mean and a 90 % central credible interval of the per-solve success, P(S >= 80 %), and the
  chances that matter for planning (S1 pilot, the G-29 m = 1 futility rule, a 14/14 clean run), all as expectations
  over the posterior (solves share one unknown rate, so they are not independent); under two reference priors,
  uniform Beta(1, 1) and Jeffreys Beta(0.5, 0.5). With no events the prior matters; the spread between the two is
  part of the result;
- scenarios: ``now`` (PR2 c1, 0/141); ``pr3_pass_alone`` (PR3 passes 10/10, which needs every operation of every
  tour to pass the G4 per-op criteria, so 0 failing operations; exposure ``ASSUMPTION`` 10 x the mean c1 PR2 tour of
  28.2 operations = 282); ``pr3_pass_pooled`` (PR2 c1 + PR3, descriptive only: P-211 (d) keeps PR2's c1 tours out of
  the G4 test, and the PR2 part is a post hoc selection).

Inputs: committed results only (``results/reliability_update_pr2_final_2026-12-20.json`` for the c1 counts and tours,
``results/cost_aware_solve_study_2026-12-20.json`` for the planner op counts per stage). Output
``results/reliability_c1_2026-12-22.json``; reported in ``PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md`` §6.4.

Run (WSL, worktree root): PYTHONPATH=src OMP_NUM_THREADS=1 python -B experiments/D49_g6_offline/reliability_c1.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reliability_update as RU  # noqa: E402
import reliability_update_final as RF  # noqa: E402

from scipy import integrate  # noqa: E402
from scipy.special import betaln  # noqa: E402
from scipy.stats import beta as BETA  # noqa: E402

from rubiknetic.g6 import stats  # noqa: E402

FINAL_RESULT = HERE / "results" / "reliability_update_pr2_final_2026-12-20.json"
OUT_C1 = HERE / "results" / "reliability_c1_2026-12-22.json"
PR3_TOURS = 10                                  # FACT: P-212 (2), 10 tours, all c1
PRIORS = {"uniform": (1.0, 1.0), "jeffreys": (0.5, 0.5)}
CRED_LEVEL = 0.90
PILOT_SIZES = (3, 5, 10)                        # S1_PILOT_PLAN.md §7.3
STAGE_S_SIZES = (10, 14, 20)                    # S1_PILOT_PLAN.md §7.4 (G-29 m = 1)
CLEAN_RUN = 14                                  # 14/14: the shortest clean-run rule for "S >= 80 %" (one-sided 95 %)
P211_PR3_RANGE = (0.33, 0.38)                   # FACT: P-211 (c), P(PR3 10/10) "about 0.33-0.38" (uniform prior)
SCENARIOS = ("now", "pr3_pass_alone", "pr3_pass_pooled")


# ------------------------------------------------------------------------------------------------------- statistics
def moment(a: float, b: float, m: float) -> float:
    """E[(1 - p)^m] under Beta(a, b), exact: B(a, b + m) / B(a, b)."""
    return math.exp(betaln(a, b + m) - betaln(a, b))


def s_of_p(p: float, ops: list[int]) -> float:
    """Per-solve success at rate p, averaged over the stage's scrambles (as RF.mean_success)."""
    return sum((1.0 - p) ** n for n in ops) / len(ops)


def expect(f, a: float, b: float) -> float:
    """E[f(p)] under Beta(a, b) by adaptive quadrature in t with p = t^2 (smooth at p = 0 for a = 0.5 and a = 1)."""
    lnb = betaln(a, b)
    hi = min(1.0, math.sqrt(float(BETA.ppf(1.0 - 1e-15, a, b))) * 1.5)

    def g(t: float) -> float:
        if t <= 0.0:
            return 2.0 * f(0.0) * math.exp(-lnb) if a == 0.5 else 0.0
        p = t * t
        if p >= 1.0:
            return 0.0
        return f(p) * 2.0 * math.exp((2.0 * a - 1.0) * math.log(t) + (b - 1.0) * math.log1p(-p) - lnb)

    val, _ = integrate.quad(g, 0.0, hi, limit=400, epsabs=1e-14, epsrel=1e-11)
    return val


def posterior(prior: str, k: int, n: int) -> tuple[float, float]:
    a0, b0 = PRIORS[prior]
    return a0 + k, b0 + n - k


# ------------------------------------------------------------------------------------------------------- inputs
def c1_inputs(final: dict) -> dict:
    """c1 counts and tour sizes from the committed final reliability result (FACT, from the PR2 records)."""
    tours = final["tours"]["PR2"]
    c1 = {t: x for t, x in tours.items() if x["hold"] == "c1"}
    tal = final["tallies"]["PR2_c1"]["all"]
    exec_ops = [len(x["ops"]) for x in c1.values()]
    pass_iff_clean = all(x["g4_pass"] == (not any(o["failed"] for o in x["ops"])) for x in tours.values())
    return {"tids": sorted(c1), "k": tal["k_any"], "n": tal["n"], "tours": len(c1),
            "tours_passed": sum(x["g4_pass"] for x in c1.values()), "exec_ops_per_tour": exec_ops,
            "mean_ops_per_tour": sum(exec_ops) / len(exec_ops),
            "pr2_tour_pass_iff_no_failing_op": pass_iff_clean}


def scenarios(c1: dict) -> dict:
    n3 = round(PR3_TOURS * c1["mean_ops_per_tour"])
    return {"now": {"k": c1["k"], "n": c1["n"], "basis": "PR2 c1 tours (5), post hoc split", "conditional": None},
            "pr3_pass_alone": {"k": 0, "n": n3, "basis": f"PR3 only, 0/{n3} (ASSUMPTION: {PR3_TOURS} tours x "
                               f"{c1['mean_ops_per_tour']:.1f} ops)", "conditional": "PR3 passes 10/10"},
            "pr3_pass_pooled": {"k": c1["k"], "n": c1["n"] + n3, "basis": "PR2 c1 + PR3 pooled (descriptive only; "
                                "P-211 (d) does not pool them for the G4 test)", "conditional": "PR3 passes 10/10"}}


# ------------------------------------------------------------------------------------------------------- build
def stage_row(ops: list[int], k: int, n: int, need: float) -> dict:
    ub = stats.upper_bound(k, n, RU.CONF)
    cp = stats.clopper_pearson(k, n, RU.CONF)
    zero_ops = RF.zero_failure_ops(need)
    row = {"n_scrambles": len(ops), "mean_ops": sum(ops) / len(ops), "p_needed_for_80pct": need,
           "frequentist": {"p_one_sided_upper": ub, "p_cp95": list(cp), "S_at_p_zero": s_of_p(0.0, ops),
                           "S_at_one_sided_upper": s_of_p(ub, ops), "S_at_cp95_upper": s_of_p(cp[1], ops),
                           "one_sided_upper_over_need_x": ub / need,
                           "zero_failure_ops_to_bound_at_need": zero_ops,
                           "zero_failure_ops_still_needed": max(0, zero_ops - n) if k == 0 else None},
           "bayes": {}}
    for prior in PRIORS:
        a, b = posterior(prior, k, n)
        q_lo = float(BETA.ppf((1 - CRED_LEVEL) / 2, a, b))
        q_hi = float(BETA.ppf(1 - (1 - CRED_LEVEL) / 2, a, b))
        mean = sum(moment(a, b, m) for m in ops) / len(ops)
        row["bayes"][prior] = {
            "posterior": [a, b], "p_mean": a / (a + b), "p_cred90": [q_lo, q_hi],
            "S_mean": mean, "S_cred90": [s_of_p(q_hi, ops), s_of_p(q_lo, ops)],
            "P_S_ge_80pct": float(BETA.cdf(need, a, b)),
            "pilot": {str(m): {"E_passes": m * mean,
                               "P_all_pass": expect(lambda p, m=m: s_of_p(p, ops) ** m, a, b),
                               "P_ge_1_pass": 1.0 - expect(lambda p, m=m: (1.0 - s_of_p(p, ops)) ** m, a, b)}
                      for m in PILOT_SIZES},
            "P_stage_S_zero_pass": {str(m): expect(lambda p, m=m: (1.0 - s_of_p(p, ops)) ** m, a, b)
                                    for m in STAGE_S_SIZES},
            f"P_clean_{CLEAN_RUN}_of_{CLEAN_RUN}": expect(lambda p: s_of_p(p, ops) ** CLEAN_RUN, a, b)}
    return row


def build(final: dict, study: dict) -> dict:
    c1 = c1_inputs(final)
    scen = scenarios(c1)
    sops = RF.stage_ops(study)
    out_st = {}
    for name, sc in scen.items():
        out_st[name] = {}
        for st in RF.STAGES:
            out_st[name][st] = {}
            for ch in RF.CHOICES:
                ops = sops[st][ch]["ops"]
                need = final["projections_stages"][st][ch]["p_needed_for_80pct"]
                out_st[name][st][ch] = stage_row(ops, sc["k"], sc["n"], need)
    n3 = scen["pr3_pass_alone"]["n"]
    pr3 = {prior: moment(*posterior(prior, c1["k"], c1["n"]), n3) for prior in PRIORS}
    checks = {
        "p_needed_recomputes": all(math.isclose(RF.p_needed_mean(sops[st][ch]["ops"]),
                                                final["projections_stages"][st][ch]["p_needed_for_80pct"],
                                                rel_tol=1e-9) for st in RF.STAGES for ch in RF.CHOICES),
        "S_at_one_sided_upper_equals_final_report": all(math.isclose(
            out_st["now"][st][ch]["frequentist"]["S_at_one_sided_upper"],
            final["projections_stages"][st][ch]["rates"]["PR2_c1:any"]["S_at_one_sided_upper_p"], rel_tol=1e-9)
            for st in RF.STAGES for ch in RF.CHOICES),
        "c1_tally_0_of_141": (c1["k"], c1["n"]) == (0, 141) and c1["tours_passed"] == c1["tours"] == 5,
        "pr2_tour_pass_iff_no_failing_op": c1["pr2_tour_pass_iff_no_failing_op"],
        "pr3_uniform_prior_within_P211_range": P211_PR3_RANGE[0] <= pr3["uniform"] <= P211_PR3_RANGE[1],
    }
    return {
        "meta": {"unscored": True, "simulation": "none", "records_read": "none (committed result JSON only)",
                 "conf": RU.CONF, "cred_level": CRED_LEVEL, "s_target": RU.S_TARGET, "priors": PRIORS,
                 "independence": "ASSUMPTION: independent operations, one common per-op rate, no retries",
                 "hold_split": "post hoc (PR2 holds alternate by seed parity)",
                 "inputs": {FINAL_RESULT.name: _sha(FINAL_RESULT), RF.COST_STUDY.name: _sha(RF.COST_STUDY)}},
        "c1": c1,
        "scenarios": scen,
        "pr3_predictive_10_of_10": {"exposure_ops": n3, **pr3, "P211_quoted_range": list(P211_PR3_RANGE)},
        "stages": out_st,
        "checks": checks,
    }


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--out", type=Path, default=OUT_C1)
    a = ap.parse_args(argv)
    final = json.loads(FINAL_RESULT.read_text(encoding="utf-8"))
    study = json.loads(RF.COST_STUDY.read_text(encoding="utf-8"))
    out = build(final, study)
    del study
    a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("checks", out["checks"])
    print("PR3 10/10 predictive", {k: round(v, 4) for k, v in out["pr3_predictive_10_of_10"].items()
                                   if isinstance(v, float)})
    for name in SCENARIOS:
        for st in RF.STAGES:
            r = out["stages"][name][st]["first"]
            f, bu, bj = r["frequentist"], r["bayes"]["uniform"], r["bayes"]["jeffreys"]
            print(f"{name:16s} {st:8s} first ops {r['mean_ops']:.1f} | S@ub {100 * f['S_at_one_sided_upper']:.1f}% "
                  f"S@cp {100 * f['S_at_cp95_upper']:.1f}% | U mean {100 * bu['S_mean']:.1f}% "
                  f"[{100 * bu['S_cred90'][0]:.1f}, {100 * bu['S_cred90'][1]:.1f}] P80 {100 * bu['P_S_ge_80pct']:.1f}% | "
                  f"J mean {100 * bj['S_mean']:.1f}% [{100 * bj['S_cred90'][0]:.1f}, {100 * bj['S_cred90'][1]:.1f}] "
                  f"P80 {100 * bj['P_S_ge_80pct']:.1f}%")
    print("written", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
