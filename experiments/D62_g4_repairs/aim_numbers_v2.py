"""D62, further numbers for DESIGN_AIM_V2.md after the review e043fcd7: the slope test, the two added conditions, the scored risk with aiming, the cube before and after the turn (PROPOSAL; UNSCORED; on paper; 2026-12-24).

  python -B aim_numbers_v2.py FOLDER        prints JSON; FOLDER as in aim_numbers.py, which this file uses unchanged
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

import aim_numbers as A
import numpy as np
from straight_cube_rule import risk

WEAKEST = -0.4                                    # the slope of the twist on the start must lie below this with its whole range (review, A)
BIG = [("s28169", "t18"), ("s28164", "t6"), ("s28169", "t2")]          # the three largest recorded twists among the 13


def slope(X: dict, resamples: int = 300, rng=None) -> tuple:
    """Change of the twist against measured change of the start, both axes across the approach, through zero; 95 % range from drawing whole tours."""
    T = defaultdict(lambda: np.zeros(2))
    for k, (dc, dw) in X.items():
        T[k[0]] += [dc @ dw, dc @ dc]
    M = np.array(list(T.values()))
    pick = M[(rng or np.random.default_rng(3)).integers(0, len(M), (resamples, len(M)))].sum(1)
    return float(M[:, 0].sum() / M[:, 1].sum()), *np.percentile(pick[:, 0] / pick[:, 1], [2.5, 97.5]).tolist()


def words(P: dict, X: dict, rng) -> tuple:
    old = A.word(P)
    if old != "helps enough":
        return old, old
    b, lo, hi = slope(X, rng=rng)
    rest = A.gone([v for k, v in P.items() if k not in BIG])
    return old, "helps enough" if hi < WEAKEST and rest > 0 else "not decided"


def play(case, n=2000, seed=886040) -> dict:
    rng, old, new, met = np.random.default_rng(seed), Counter(), Counter(), Counter()
    for _ in range(n):
        q, P, X = case(rng)
        if q < 0.5:
            old["hand does not carry"] += 1
            new["hand does not carry"] += 1
            continue
        a, b = words(P, X, rng)
        old[a] += 1
        new[b] += 1
        met["slope"] += slope(X, rng=rng)[2] < WEAKEST
        met["without the three above 0"] += A.gone([v for k, v in P.items() if k not in BIG]) > 0
    pc = lambda c: {k: round(100 * v / n) for k, v in c.most_common()}  # noqa: E731
    return {"version 1": pc(old), "version 2": pc(new), "conditions met": pc(met)}


def aimed(beta, normal, across, scatter, shrink=0.0):
    def one(rng):
        b, a, c, s = (f(rng) if callable(f) else f for f in (beta, normal, across, scatter))
        q = n = 0.0
        P, X = {}, {}
        for k in A.CHOSEN:
            w, d = A.D[k]["r"]["w"], A.cut(A.D[k]["d"])
            dc = np.array([c * d[0], a * d[1]])
            if k in A.STEP1:
                q, n = q + dc @ d[:2], n + d[:2] @ d[:2]
            dw = -b * dc - shrink * w[:2] + rng.normal(0, s, 2)
            P[k] = (float(np.linalg.norm(w)), float(np.linalg.norm(w + np.r_[dw, 0])))
            X[k] = (dc, dw)
        return q / n, P, X
    return one


# ---- all one-layer half turns of the three rounds, each with numbers from the other part --------------------------------------------------------------------
def all_turns() -> list:
    """(tour, twist vector, change of the start by the aim, start, end) for all 37; a half turn without a receive before it is not aimed."""
    out = []
    for te, tr in ((A.NEW, A.OLD), (A.OLD, A.NEW)):
        A.F, A.Fq = A.fitw(A.half(tr), "ck"), A.fitw(A.half(tr, False), "ck")
        A.KEEP, A.PAIR, A.CARRY = A.model(tr, False)
        A.NEW, keep = te, A.NEW
        D = A.wanted()
        A.NEW = keep
        for v in D.values():
            d = A.as_kept(v["r"], A.cut(v["d"])) if v["receive_before"] else np.zeros(3)
            out.append({"tour": (v["r"]["set"], v["r"]["tour"]), "w": v["r"]["w"], "d": np.r_[d[:2], 0], "slope": -A.F[0]})
    return out


def g_of(R, part) -> float:
    s = sum(r["w"] @ r["w"] for r in R)
    return float(1 - sum(((v := r["w"] - part * r["slope"] * r["d"]) @ v) for r in R) / s)


def scored(R, part, draws=3000) -> dict:
    """Part that goes away over ALL 37 half turns, and the chance of a turn above 2.0 degrees in the 20 clean scored tours by the two curves used before (32 half turns, 88 quarter turns; quarter turns as today)."""
    rng = np.random.default_rng(5)
    T = defaultdict(list)
    for r in R:
        T[r["tour"]].append(r)
    keys = list(T)
    G = [g_of([r for i in rng.integers(0, len(keys), len(keys)) for r in T[keys[i]]], part) for _ in range(draws)]
    g, (lo, hi) = g_of(R, part), np.percentile(G, [2.5, 97.5])
    return at(g, lo, hi)


def at(g, lo=None, hi=None) -> dict:
    neg = lambda x: risk_(x)  # noqa: E731
    out = {"gone": round(float(g), 2), "risk_percent": neg(g)}
    if lo is not None:
        out.update(range_95=[round(float(lo), 2), round(float(hi), 2)], risk_percent_at_the_ends=[neg(lo), neg(hi)])
    return out


def risk_(g) -> list:
    """[Rayleigh, Weibull] in per cent; for g below 0 the mean square grows (``risk`` itself stops at 0)."""
    if g >= 0:
        r = risk(float(g))
        return [round(100 * r["Rayleigh"]), round(100 * r["Weibull"])]
    from straight_cube_rule import LIMIT, MEAN_SQUARE, TURNS, WEIBULL
    f = {"half": 1 - g, "quarter": 1.0}
    ray = np.prod([(1 - np.exp(-LIMIT ** 2 / (MEAN_SQUARE[k] * f[k]))) ** TURNS[k] for k in TURNS])
    wei = np.prod([(1 - np.exp(-(LIMIT / (WEIBULL[k][1] * np.sqrt(f[k]))) ** WEIBULL[k][0])) ** TURNS[k] for k in TURNS])
    return [round(100 * float(1 - ray)), round(100 * float(1 - wei))]


def refit(x: list) -> list:
    """The same chance with a Rayleigh and a Weibull curve fitted to these sizes themselves, instead of shrinking today's curve. Quarter turns as today."""
    from scipy.stats import weibull_min
    from straight_cube_rule import LIMIT, MEAN_SQUARE, TURNS, WEIBULL
    k, _, lam = weibull_min.fit(x, floc=0)
    ray = 1 - (1 - np.exp(-LIMIT ** 2 / np.mean(np.square(x)))) ** TURNS["half"] * (1 - np.exp(-LIMIT ** 2 / MEAN_SQUARE["quarter"])) ** TURNS["quarter"]
    wei = 1 - (1 - np.exp(-(LIMIT / lam) ** k)) ** TURNS["half"] * (1 - np.exp(-(LIMIT / WEIBULL["quarter"][1]) ** WEIBULL["quarter"][0])) ** TURNS["quarter"]
    return [round(100 * float(ray)), round(100 * float(wei))]


def main() -> None:
    F0 = -A.F[0]
    # the cube before, during and after the turn, on paper, the 13 (mean squares across the approach, degrees squared; the aim is taken to change the start only, the end follows from start and twist)
    S = {k: [] for k in ("before", "twist", "after")}
    for k in A.CHOSEN:
        r = A.D[k]["r"]
        d = A.as_kept(r, A.cut(A.D[k]["d"]))[:2]
        c, w = r["c"][:2], r["w"][:2]
        c1, w1 = c + d, w - F0 * d
        for n, x, y in (("before", c, c1), ("twist", w, w1), ("after", c + w, c1 + w1)):
            S[n].append((x @ x, y @ y))
    table = {n: [round(float(np.mean([v[i] for v in L])), 2) for i in (0, 1)] for n, L in S.items()}
    cases = {"as on paper, unknowns drawn as in version 1": aimed(lambda g: g.uniform(.8, 1.5), lambda g: np.clip(g.normal(.85, .15), .2, 1.1), lambda g: np.clip(g.normal(.5, .25), 0, 1.1), .15),
             "half the slope": aimed(.6, .85, .5, .15), "a quarter of the slope": aimed(.3, .85, .5, .15), "no answer to the aim, scatter 0.3": aimed(0.0, .85, .5, .3),
             "the angle does nothing, every twist 20 % smaller": aimed(0.0, .85, .5, .05, .2), "the angle does nothing, every twist 20 % smaller, scatter 0.15": aimed(0.0, .85, .5, .15, .2),
             "the angle does nothing, every twist 40 % smaller": aimed(0.0, .85, .5, .05, .4)}
    chances = {k: play(f) for k, f in cases.items()}
    R = all_turns()
    big = sorted(R, key=lambda r: -np.linalg.norm(r["w"]))[:3]
    rest = [r for r in R if not any(r is b for b in big)]
    pr3 = [r for r in R if r["tour"][0] == "PR3"]
    top = sorted(pr3, key=lambda r: -np.linalg.norm(r["w"]))[:3]
    small = [r for r in pr3 if not any(r is b for b in top)]
    scored_risk = {"today": at(0.0), "as on paper, all 37 half turns": scored(R, 1.0), "half as strong": scored(R, 0.5), "all 37 without their three largest": scored(rest, 1.0), "as on paper, PR3 only (numbers from the tours before it), 20 half turns": scored(pr3, 1.0), "half as strong, PR3 only": scored(pr3, 0.5), "PR3 without its three largest": scored(small, 1.0),
                   "my own forecast for new tours": at(0.20, -0.10, 0.45), "exactly what is asked for": at(0.25),
                   "the 13 of the experiment without their three largest (0.19)": at(0.19)}
    print(json.dumps({"before_during_after_record_and_aimed": table, "chances": chances, "scored_risk_Rayleigh_and_Weibull": scored_risk,
                      "three_largest_of_the_37": [[r["tour"][1], round(float(np.linalg.norm(r["w"])), 2)] for r in big],
                      "risk_percent_with_curves_fitted_anew_to_the_37": {n: refit([float(np.linalg.norm(r["w"] - p * r["slope"] * r["d"])) for r in R]) for n, p in (("today", 0.0), ("as on paper", 1.0), ("half as strong", 0.5))}}, indent=1))


if __name__ == "__main__":
    main()
