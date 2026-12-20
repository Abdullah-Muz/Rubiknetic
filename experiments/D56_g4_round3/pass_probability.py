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
  0.478 c1 5/5 two-sided 95 % lower bound (and the c1 per-op 2.58 % upper bound over 28.2 ops gives 0.478 too)
  0.65  PR2 per-op any-failure rate 1.51 % over 28.3 ops
  0.899 PR2 tour-ending-only rate 0.38 % over 28.3 ops
  0.972 S6 normal-tail sketch, c1 core rotation only: P(10 of 10) = 0.75 -> 0.75 ** 0.1
  0.80, 0.90, 0.95, 0.978 (P(10 of 10) = 0.80), 0.99: round values

Usage (WSL, repo root): python -B experiments/D56_g4_round3/pass_probability.py [--out results/pass_probability.json]
"""
from __future__ import annotations

import argparse
import json
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
RATES = {"c1_5of5_lower95": 0.478, "pr2_any_per_op": 0.650, "pr2_all_tours": 0.700, "round_0.80": 0.80,
         "pr2_tour_ending_only": 0.899, "round_0.90": 0.90, "round_0.95": 0.95, "s6_c1_core_rotation": 0.972,
         "p10of10_is_0.8": 0.978, "round_0.99": 0.99}
RULES = [(10, 0), (20, 0), (20, 1), (20, 2)]
SCORED_N = 30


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


def table() -> dict:
    rules = []
    for n, k in RULES:
        lb = cp_lower(n - k, n)
        rules.append({"n": n, "max_fail": k, "rule": f"at least {n - k} of {n} pass",
                      "lower95_one_sided_at_weakest_pass": round(lb, 4),
                      "p30of30_at_that_lower_bound": round(lb ** SCORED_N, 6),
                      "p_pass": {name: round(p_pass(n, k, p), 4) for name, p in RATES.items()}})
    return {"rates": RATES, "rules": rules,
            "p30of30": {name: float(f"{p ** SCORED_N:.3g}") for name, p in RATES.items()},
            "assumption": "tours independent at one per-tour pass rate; no learning or drift between tours"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "results" / "pass_probability.json"))
    a = ap.parse_args(argv)
    t = table()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(t, indent=1) + "\n", encoding="utf-8")
    hdr = "rule".ljust(24) + "".join(f"{p:>7.3f}" for p in RATES.values())
    print(hdr)
    for r in t["rules"]:
        print(r["rule"].ljust(24) + "".join(f"{v:>7.3f}" for v in r["p_pass"].values())
              + f"   LB95 {r['lower95_one_sided_at_weakest_pass']:.3f}  P30@LB {r['p30of30_at_that_lower_bound']:.4f}")
    print("P(30/30)".ljust(24) + "".join(f"{v:>7.3f}" for v in t["p30of30"].values()))
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
