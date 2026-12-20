"""D56 (UNSCORED; arithmetic only, no simulation): pass probabilities and evidence of a round-3 G4 pilot, for
docs/G4_ROUND3_PROPOSAL_DRAFT.md §(c).

For pilot sizes N in {10, 20} and pass rules "at most k tours fail" (k = 0 for 10; k = 0, 1, 2 for 20), and per-tour
pass rates p (the PR2 numbers below plus round values), it computes:
  * P(pass | p) = P(failures <= k), tours independent at one rate (ASSUMPTION);
  * the evidence a pass gives: the exact one-sided 95 % Clopper-Pearson lower bound of p from the weakest passing
    outcome (N - k of N), and P(30 of 30) in the scored run at that lower bound (the scored run passes only with every
    one of its 30 trials passing: PREREG_REV3_CANDIDATE.md §9);
  * P(30 of 30 | p) for each p.

Per-tour rates used (INFERENCE from FACTs in docs/G4_SCOPE_DECISION_BRIEF_FILLED.md §1.1a/§3.0 and the T10 addendum):
  0.70  PR2 all tours 7/10 (95 % CI 0.35-0.93)
  0.478 c1 5/5 TWO-sided 95 % Clopper-Pearson lower bound, 0.025 ** (1/5) (and the c1 per-op 2.58 % upper bound over
        28.2 ops gives 0.478 too)
  0.549 c1 5/5 ONE-sided 95 % Clopper-Pearson lower bound, 0.05 ** (1/5): the same sidedness as the "a pass shows
        p >=" column (revision 2, review m3)
  0.65  PR2 per-op any-failure rate 1.51 % (4/265) over 28.3 ops
  0.899 PR2 tour-ending-only rate 1/265 = 0.38 % over 28.3 ops (ops including the 10 t0 operations; the D36 report's
        1/255 leaves the t0 operations out and goes with 27.3 ops per tour: 0.898, the same rate)
  0.972 S6 normal-tail sketch, c1 core rotation only: P(10 of 10) = 0.75 -> 0.75 ** 0.1
  0.80, 0.90, 0.95, 0.978 (P(10 of 10) = 0.80), 0.99: round values

Revision 2 (2026-12-20, after REVIEW_ROUND3_INDEPENDENT.md M1 and m3):
  * every probability is rounded once, from the exact value (JSON keeps 6 decimals; the printed table and the
    "p_pass_3dp" / "p30of30_3dp" fields round the exact value to 3 decimals; revision 1 rounded to 4 and then printed
    3, which moved three cells by 0.001);
  * the c1 5/5 lower bound is labelled two-sided, and its one-sided value is added as a rate;
  * c1-data predictive probabilities (INFERENCE, see predictive()): the chance of R3 10 of 10, of a 20 of 20, and of
    R3 10 of 10 followed by a scored 30 of 30, given only PR2's c1 data, under a stated uniform prior.

Usage (WSL, repo root): python -B experiments/D56_g4_round3/pass_probability.py [--out results/pass_probability.json]
"""
from __future__ import annotations

import argparse
import json
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
RATES = {"c1_5of5_lower95_two_sided": 0.478, "c1_5of5_lower95_one_sided": 0.549, "pr2_any_per_op": 0.650, "pr2_all_tours": 0.700, "round_0.80": 0.80,
         "pr2_tour_ending_only": 0.899, "round_0.90": 0.90, "round_0.95": 0.95, "s6_c1_core_rotation": 0.972,
         "p10of10_is_0.8": 0.978, "round_0.99": 0.99}
RULES = [(10, 0), (20, 0), (20, 1), (20, 2)]
SCORED_N = 30
# PR2 c1 data (FACT, T10 addendum §3 table; D36 pr2_pilot_final.json): 5 of 5 c1 tours passed, 0 of 141 c1 operations
# failed; 28.3 operations per tour including t0 (PR2 plans, D56 b_paths_check). Post hoc subset (proposal §0, M1).
C1_TOURS, C1_TOURS_PASSED = 5, 5
C1_OPS, C1_OPS_FAILED = 141, 0
OPS_PER_TOUR = 28.3
R3_N = 10


def p_pass(n: int, k: int, p: float) -> float:
    """P(at most k failures in n independent tours at per-tour pass rate p)."""
    q = 1.0 - p
    return sum(comb(n, j) * q ** j * p ** (n - j) for j in range(k + 1))


def cp_lower(x: int, n: int, conf: float = 0.95) -> float:
    """Exact one-sided Clopper-Pearson lower bound of a binomial rate from x successes of n (bisection on the binomial
    tail, no scipy): the p with P(X >= x | p) = 1 - conf."""
    if x == 0:
        return 0.0
    alpha = 1.0 - conf

    def tail(p):                                   # P(X >= x | n, p)
        return sum(comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(x, n + 1))
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if tail(mid) < alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def beta_all_pass(a: float, b: float, m: float) -> float:
    """E[p ** m] for p ~ Beta(a, b) = B(a + m, b) / B(a, b), here with b = 1 (no failures seen) or a = 1 (fail rate):
    computed through log-gamma so non-integer m (operations per tour times tours) is allowed."""
    from math import lgamma, exp
    return exp(lgamma(a + m) + lgamma(a + b) - lgamma(a) - lgamma(a + b + m))


def predictive() -> dict:
    """c1-data predictive probabilities (INFERENCE; review M1). Two readings of the same PR2 c1 data:
    * tour level: per-tour pass rate p ~ Beta(1 + 5, 1 + 0) (uniform prior, 5 of 5 c1 tours passed); P(next m tours
      all pass) = E[p ** m] = 6 / (6 + m);
    * op level: per-operation failure rate q ~ Beta(1 + 0, 1 + 141) (uniform prior, 0 of 141 c1 ops failed); a tour
      passes when its 28.3 operations all pass; P(next m tours all pass) = E[(1 - q) ** (28.3 m)] = 142 / (142 + 28.3 m).
    The scored run is 30 trials (20 clean, 10 fault); the fault trials are given the clean-tour rate and op count (an
    ASSUMPTION: fault tours inject one fault and have other pass criteria). The c1 subset was chosen after the data
    (post hoc), so these are optimistic if the hold split is partly chance (Fisher one-sided p = 0.083)."""
    a_t, b_t = 1 + C1_TOURS_PASSED, 1 + (C1_TOURS - C1_TOURS_PASSED)
    a_o, b_o = 1 + (C1_OPS - C1_OPS_FAILED), 1 + C1_OPS_FAILED          # success-rate Beta per operation
    out = {}
    for label, m in (("R3_10of10", R3_N), ("20of20", 20), ("R3_10of10_and_scored_30of30", R3_N + SCORED_N),
                     ("scored_30of30", SCORED_N)):
        out[label] = {"tour_level": beta_all_pass(a_t, b_t, m), "op_level": beta_all_pass(a_o, b_o, OPS_PER_TOUR * m)}
    out["scored_30of30_given_R3_10of10"] = {
        k: out["R3_10of10_and_scored_30of30"][k] / out["R3_10of10"][k] for k in ("tour_level", "op_level")}
    out = {k: {kk: round(vv, 6) for kk, vv in v.items()} for k, v in out.items()}
    out["prior"] = ("uniform: tour level Beta(1, 1) on the per-tour pass rate; op level Beta(1, 1) on the per-op "
                    "failure rate; data PR2 c1 only (5/5 tours, 0/141 ops), post hoc subset, not pooled with R3")
    out["label"] = "INFERENCE"
    return out


def table() -> dict:
    rules = []
    for n, k in RULES:
        lb = cp_lower(n - k, n)
        pp = {name: p_pass(n, k, p) for name, p in RATES.items()}
        rules.append({"n": n, "max_fail": k, "rule": f"at least {n - k} of {n} pass",
                      "lower95_one_sided_at_weakest_pass": round(lb, 6),
                      "p30of30_at_that_lower_bound": round(lb ** SCORED_N, 6),
                      "p_pass": {name: round(v, 6) for name, v in pp.items()},
                      "p_pass_3dp": {name: round(v, 3) for name, v in pp.items()}})
    p30 = {name: p ** SCORED_N for name, p in RATES.items()}
    return {"rates": RATES, "rules": rules,
            "p30of30": {name: round(v, 6) for name, v in p30.items()},
            "p30of30_3dp": {name: round(v, 3) for name, v in p30.items()},
            "c1_predictive": predictive(),
            "sidedness": {"c1_5of5_lower95_two_sided": "two-sided 95 % (0.025 ** (1/5))",
                          "c1_5of5_lower95_one_sided": "one-sided 95 % (0.05 ** (1/5))",
                          "lower95_one_sided_at_weakest_pass": "one-sided 95 % Clopper-Pearson"},
            "rounding": "each value rounded once from the exact value (6 decimals in JSON, 3 in the *_3dp fields)",
            "assumption": ("tours independent at one per-tour pass rate; no learning or drift between tours; "
                           "P(30 of 30) gives the 10 fault trials the same per-tour rate as the 20 clean tours")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "results" / "pass_probability.json"))
    a = ap.parse_args(argv)
    t = table()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(t, indent=1) + "\n", encoding="utf-8")
    hdr = "rule".ljust(24) + "".join(f"{p:>7.3f}" for p in RATES.values())
    print("columns: per-tour pass rate p (0.478 = c1 5/5 two-sided 95 % LB; 0.549 = one-sided)")
    print(hdr)
    for (n, k), r in zip(RULES, t["rules"]):
        lb = cp_lower(n - k, n)
        print(r["rule"].ljust(24) + "".join(f"{p_pass(n, k, p):>7.3f}" for p in RATES.values())
              + f"   LB95 one-sided {lb:.3f}  P30@LB {lb ** SCORED_N:.2g}")
    print("P(30/30)".ljust(24) + "".join(f"{p ** SCORED_N:>7.3f}" for p in RATES.values()))
    pr = t["c1_predictive"]
    print("c1-data predictive (INFERENCE, uniform prior, post hoc subset): tour level / op level")
    for k in ("R3_10of10", "20of20", "R3_10of10_and_scored_30of30", "scored_30of30_given_R3_10of10"):
        print(f"  {k:<32} {pr[k]['tour_level']:.3f} / {pr[k]['op_level']:.3f}")
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
