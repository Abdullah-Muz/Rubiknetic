"""D62, after aiming step 2 (P-256, P-257): the numbers of AIM_STEP2_EXPLAINED_AND_NEXT.md and of the draft DRAFT_AIM_V3_NEW_TOURS.md (DEVELOPMENT; UNSCORED; on paper; 2026-12-26). No MuJoCo, no simulation.

  python -B aim_next_numbers.py --root ROOT        prints JSON; needs results/aim_data_2026-12-26.json (aim_data.py)

The 13 aimed half turns are seen data. Everything about them explains; nothing here confirms.
Model used throughout, linear and across the approach only: twist = -STRONG x (start - own rest place of this turn). STRONG is the slope measured in step 2. A turn's own rest place is the mean of the two that its record and its aimed branch give.
"""
from __future__ import annotations

import sys

sys.modules.setdefault("mujoco", None)
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import itertools  # noqa: E402
import json  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import aim_data as D  # noqa: E402
import numpy as np  # noqa: E402
from straight_cube_rule import risk  # noqa: E402

HERE = Path(__file__).resolve().parent
STRONG, PLANNED = 1.32, 1.177                                             # degrees of twist per degree of start: measured in step 2; assumed in the table
WORSE = [("s28163", "t4"), ("s28166", "t4"), ("s28169", "t6"), ("s28169", "t16"), ("s28171", "t2")]
SECONDS = {"as in step 1": 13.4, "usual": 15.0, "slow": 22.0}
two = lambda x: np.array(x, float)[:2]  # noqa: E731
sq = lambda x: float(np.dot(x, x))  # noqa: E731
r2 = lambda x: np.round(np.asarray(x, float), 2).tolist()  # noqa: E731


def gone(P) -> float:
    P = np.asarray(P, float)
    return float(1 - P[:, 1].sum() / P[:, 0].sum())


# ---- 1. the 13 half turns ----------------------------------------------------------------------------------------------------------------------------------
def explain(L: list) -> dict:
    paper = json.loads((HERE / "results/aim_numbers_2026-12-24.json").read_bytes())["paper_twist_deg_record_and_aimed"]
    T, C, W0, W1 = {}, defaultdict(list), [], []
    for r in L:
        c0, c1, w0, w1 = two(r["c"]), two(r["aimed"]["c"]), np.array(r["w"]), np.array(r["aimed"]["w"])
        rest, sent, exp, goal = ((c0 + w0[:2] / STRONG) + (c1 + w1[:2] / STRONG)) / 2, -two(r["hand"]), two(r["expected"]), two(r["goal"])
        e = {"start lay elsewhere than reckoned": c0 - exp, "rest place lay elsewhere than reckoned": goal - rest, "cube did not follow the hand exactly": (c1 - c0) - sent, "angle cut at 1.0": sent - (goal - exp)}
        for k, v in e.items():
            C[k].append(v)
        T[f"{r['tour']} {r['tag']}"] = {"side": r["side"], "record": round(np.linalg.norm(w0), 2), "with the angle": round(np.linalg.norm(w1), 2), "forecast": paper[f"{r['tour']} {r['tag']}"][1], "sent": r2(sent), "went": r2(c1 - c0), "twist_record": r2(w0[:2]), "twist_aimed": r2(w1[:2]),
                                        "part_of_the_angle_that_would_have_been_best": round(-sq_dot(w0, w1 - w0), 2), "errors_deg": {k: r2(v) for k, v in e.items()}}
        W0.append(w0)
        W1.append(w1)
    W0, W1, keys = np.array(W0), np.array(W1), [(r["tour"], r["tag"]) for r in L]
    a, b = (W0 ** 2).sum(1), (W1 ** 2).sum(1)
    fc, had = np.array([v["forecast"] for v in T.values()]), np.sqrt(b)
    sent, went = np.array([-two(r["hand"]) for r in L]), np.array([two(r["aimed"]["c"]) - two(r["c"]) for r in L])
    axis = {n: {"cube followed": round(float(sent[:, i] @ went[:, i] / sq(sent[:, i])), 2), "twist per degree sent": round(float(sent[:, i] @ (W1 - W0)[:, i] / sq(sent[:, i])), 2), "best part of the angle": round(float(-W0[:, i] @ (W1 - W0)[:, i] / sq((W1 - W0)[:, i])), 2)}
            for i, n in enumerate(("across the pads", "about the pads' normal"))}
    small = np.argsort(-a)[3:]
    part = {str(f): {"all": round(gone(np.c_[a, ((W0 + f * (W1 - W0)) ** 2).sum(1)]), 2), "without the three largest": round(gone(np.c_[a, ((W0 + f * (W1 - W0)) ** 2).sum(1)][small]), 2)} for f in (0.25, 0.5, 0.75, 1.0)}
    # what would have come out if one error had been absent
    E, fixed = {k: np.array(v) for k, v in C.items()}, {}
    total = sum(E.values())
    left = lambda e: np.c_[a, STRONG ** 2 * (e ** 2).sum(1)]  # noqa: E731
    for k in (None, *E):
        p = left(total - (E[k] if k else 0))
        fixed["model as it was" if k is None else f"without: {k}"] = {"all": round(gone(p), 2), "without the three largest": round(gone(p[small]), 2)}
    p = np.c_[a, ((W0[:, :2] - PLANNED * sent) ** 2).sum(1)]
    fixed["if the twist had answered as strongly as planned, not more"] = {"all": round(gone(p), 2), "without the three largest": round(gone(p[small]), 2)}
    # how often such an end comes by chance: errors drawn anew for every turn
    rng, G, G3 = np.random.default_rng(7), [], []
    es, eg, ef, ec = E.values()
    base = np.array([two(r["expected"]) - two(r["goal"]) for r in L])
    for _ in range(20000):
        i = rng.integers(0, 13, (3, 13))
        d0 = base + es[i[0]] + eg[i[1]]
        d1 = d0 + sent + ef[i[2]]
        x, y = (d0 ** 2).sum(1), (d1 ** 2).sum(1)
        q = np.argsort(-x)[3:]
        G.append(1 - y.sum() / x.sum())
        G3.append(1 - y[q].sum() / x[q].sum())
    G, G3 = np.array(G), np.array(G3)
    return {"turns": T, "mean_size_of_the_errors_squared_deg2": {k: round(float((v ** 2).sum(1).mean()), 3) for k, v in E.items()}, "common_part_of_the_errors_deg": {k: r2(v.mean(0)) for k, v in E.items()}, "per_axis": axis, "only_a_part_of_the_angle": part, "one_error_taken_away": fixed,
            "size_mean": {"record": round(float(np.sqrt(a).mean()), 2), "aimed": round(float(np.sqrt(b).mean()), 2), "record, the ten others": round(float(np.sqrt(a)[small].mean()), 2), "aimed, the ten others": round(float(np.sqrt(b)[small].mean()), 2)},
            "correlation": {"record and aimed size": round(float(np.corrcoef(np.sqrt(a), had)[0, 1]), 2), "forecast and aimed size": round(float(np.corrcoef(fc, had)[0, 1]), 2), "forecast change and change": round(float(np.corrcoef(fc - np.sqrt(a), had - np.sqrt(a))[0, 1]), 2),
                            "angle wanted and record size": round(float(np.corrcoef([r["without_limit"] for r in L], np.sqrt(a))[0, 1]), 2)},
            "forecast": {"mean absolute miss": round(float(np.abs(fc - had).mean()), 2), "right about better or worse": int(((fc < np.sqrt(a)) == (had < np.sqrt(a))).sum()), "forecast worse": [k for k, v in T.items() if v["forecast"] > v["record"]], "was worse": [k for k, v in T.items() if v["with the angle"] > v["record"]]},
            "gone_without_three_largest_by": {"record": round(gone(np.c_[a, b][np.argsort(-a)[3:]]), 2), "with the angle": round(gone(np.c_[a, b][np.argsort(-b)[3:]]), 2), "both together": round(gone(np.c_[a, b][np.argsort(-(a + b))[3:]]), 2)},
            "redrawn": {"G_5_50_95": r2(np.percentile(G, [5, 50, 95])), "G_without_three_5_50_95": r2(np.percentile(G3, [5, 50, 95])), "chance_that_the_fourth_condition_fails": round(float((G3 <= 0).mean()), 2), "chance_of_-0.11_or_less": round(float((G3 <= -0.11).mean()), 2)}, "keys": [" ".join(k) for k in keys]}


def sq_dot(w0, d) -> float:
    return float(w0 @ d / (d @ d))


def layers(rows: list) -> dict:
    """Found late, by looking: on side +x the rest place seems to depend on which layer is turned. One pattern among many that were looked at; used nowhere."""
    out = {}
    for n, which in (("D, F or U", "DFU"), ("L or R", "LR")):
        q = [two(r["c"]) + two(r["w"]) / STRONG - two(r["goal"]) for r in rows if r["side"] == "+x" and r["hand"] is not None and r["move"][0] in which]
        out[n] = {"turns": len(q), "rest place minus table, about the pads' normal": round(float(np.mean([v[1] for v in q])), 2), "scatter": round(float(np.std([v[1] for v in q], ddof=1)), 2)}
    return out


def by_the_drafts_rule(L: list) -> dict:
    """What the draft's rule would have said about step 2. Said openly, because the rule was written after step 2; it is no new result."""
    M = np.array([np.sum([(sq(r["w"]), sq(r["aimed"]["w"])) for r in L if r["tour"] == t], 0) for t in sorted({r["tour"] for r in L})])
    return {"word": word(M), "chance_test": round(chance_test(M[:, 0] - M[:, 1]), 3), "tours": len(M)}


def new_tours(first=887101, need=2, n=10) -> dict:
    """The first ``n`` numbers from ``first`` on whose six moves hold at least ``need`` half turns. Only the moves are looked at."""
    sys.path.insert(0, str(HERE.parents[1] / "src"))
    from rubiknetic.cube_logic.scramble import random_scramble
    out, k = {}, first
    while len(out) < n:
        m = [str(x) for x in random_scramble(6, seed=k)]
        if sum(x.endswith("2") for x in m) >= need:
            out[str(k)] = " ".join(m)
        k += 1
    return {"tours": out, "half_turns": sum(v.count("2") for v in out.values()), "numbers_looked_at": [first, k - 1]}


# ---- 2. the options, on half turns whose tours did not make the numbers ---------------------------------------------------------------------------------------
def changed(rows: list, answer: np.ndarray, part=1.0, gate=0.0, cap=1.0) -> dict:
    out = {}
    for r in rows:
        if r["hand"] is None:
            continue
        x = (r["goal"] - r["expected"])[:2] * np.asarray(part) if r["without_limit"] >= gate else np.zeros(2)
        x = x * min(1.0, cap / max(np.linalg.norm(x), 1e-9))
        w = r["w"] + np.r_[answer * x, 0]
        out[(r["tour"], r["tag"])] = (sq(r["w"]), sq(w), bool(np.any(x)))
    return out


def summary(P: dict, ref: dict, rng) -> dict:
    keys = list(ref)
    tours = sorted({k[0] for k in keys})
    M = np.array([[sum(Q[k][i] for k in keys if k[0] == t) for Q, i in ((P, 0), (P, 1), (ref, 1))] for t in tours])
    S = M[rng.integers(0, len(tours), (5000, len(tours)))].sum(1)
    x = np.array([P[k][:2] for k in keys])
    return {"G": round(gone(x), 2), "range_95": r2(np.percentile(1 - S[:, 1] / S[:, 0], [2.5, 97.5])), "G_better_than_same_numbers_by": round(float((M[:, 2] - M[:, 1]).sum() / M[:, 0].sum()), 2), "range_95_of_that": r2(np.percentile((S[:, 2] - S[:, 1]) / S[:, 0], [2.5, 97.5])),
            "largest_deg": round(float(np.sqrt(x[:, 1].max())), 2), "turns": len(keys), "aimed": sum(P[k][2] for k in keys)}


def options(tours: list, answer: np.ndarray) -> dict:
    rng, old, new = np.random.default_rng(5), [e for e in tours if e["set"] != "PR3"], [e for e in tours if e["set"] == "PR3"]
    without = lambda pool, some: [x for e in some for x in D.rows([e], D.fit([f for f in pool if f is not e]))]  # noqa: E731
    sets = {"round 3, numbers from D10 and PR2": D.rows(new, D.fit(old)), "all 18 tours, numbers from the 17 others": without(tours, tours)}
    ways = {"same numbers": {}, "three quarters of the angle": {"part": 0.75}, "half the angle": {"part": 0.5}, "less about the pads' normal only, by the measured answer": {"part": (1.0, 0.75)}, "only if the plan asks for 0.4 or more": {"gate": 0.4}, "only if 0.6 or more": {"gate": 0.6}, "only if 0.8 or more": {"gate": 0.8}}
    out = {}
    for n, R in sets.items():
        ref = changed(R, answer)
        out[n] = {w: summary(changed(R, answer, **k), ref, rng) for w, k in ways.items()}
    ref = changed(sets["round 3, numbers from D10 and PR2"], answer)
    out["round 3, numbers from D10 and PR2"]["numbers from all other tours, round 3 too"] = summary(changed(without(tours, new), answer), ref, rng)
    return out


# ---- 3. the test on new tours ---------------------------------------------------------------------------------------------------------------------------------
def lengths(tours: list, N: dict) -> list:
    """Per tour: how many half turns can be aimed, simulated seconds with one branch each; the tour ends with the handoff after its last such turn."""
    out = []
    for e in tours:
        ok = {r["tag"] for r in D.rows([e], N) if r["hand"] is not None}
        h = [t for t in e["turns"] if t["tag"] in ok]
        if h:
            end = lambda t: t["t_next"] or t["t_turn_end"]  # noqa: E731
            out.append({"tour": e["tour"], "turns": len(h), "seconds": end(h[-1]) + sum(end(t) - t["t_receive"] for t in h)})
    return out


FLIPS = {n: np.array(list(itertools.product((1, -1), repeat=n)), float) for n in (4, 5, 6, 8, 10, 12)}


def chance_test(x: np.ndarray) -> float:
    """One-sided exact test over whole tours: how often would a sum this large come if record and branch of a tour could be swapped?"""
    n = len(x)
    if n in FLIPS:
        F = FLIPS[n]
    else:
        F = np.where(np.random.default_rng(11).random((4096, n)) < 0.5, 1.0, -1.0)
        F[0] = 1
    return float((F @ x >= x.sum() - 1e-12).mean())


def word(M: np.ndarray) -> str:
    """The draft's rule. ``M``: per tour (sum of squares in the record, with the angle)."""
    g = 1 - M[:, 1].sum() / M[:, 0].sum()
    if g <= 0.10:
        return "DOES NOT HELP"
    return "LESS TWIST IN NEW TOURS" if g >= 0.25 and chance_test(M[:, 0] - M[:, 1]) <= 0.05 else "NOT DECIDED"


def play(pool: list, n: int, case: str, runs=2000, look=0) -> dict:
    rng, W, G = np.random.default_rng(886050 + n), Counter(), []
    for _ in range(runs):
        M = []
        for i in rng.integers(0, len(pool), n):
            t = pool[i]
            if case == "nothing changes on the whole":                                   # record and branch swapped by lot, turn by turn
                s = rng.random(len(t)) < 0.5
                t = np.where(s[:, None], t, t[:, ::-1])
            elif case == "half the gain":
                t = np.where((rng.random(len(t)) < 0.5)[:, None], t, np.c_[t[:, 0], t[:, 0]])
            M.append(t.sum(0))
        M = np.array(M)
        if look and 1 - M[:look, 1].sum() / M[:look, 0].sum() <= 0:
            W["stopped after the first half"] += 1
            continue
        W[word(M)] += 1
        G.append(1 - M[:, 1].sum() / M[:, 0].sum())
    return {k: round(100 * v / runs) for k, v in W.most_common()} | {"G_5_50_95": r2(np.percentile(G, [5, 50, 95]))}


def next_test(tours: list, L: list, answer: np.ndarray) -> dict:
    old, new = [e for e in tours if e["set"] != "PR3"], [e for e in tours if e["set"] == "PR3"]
    N, measured = D.fit(old), {(r["tour"], r["tag"]): (sq(r["w"]), sq(r["aimed"]["w"])) for r in L}

    def pool(P):
        T = defaultdict(list)
        for k, v in P.items():
            T[k[0]].append(measured.get(k, v[:2]))
        return [np.array(v) for v in T.values()]
    three = pool(changed(D.rows(new, N), answer))
    every = pool(changed([x for e in tours for x in D.rows([e], D.fit([f for f in tours if f is not e]))], answer))
    cost = {}
    for need in (1, 2):
        S = [x for x in lengths(tours, N) if x["turns"] >= need]
        cost[f"tours with at least {need}"] = {"of_18": len(S), "turns_per_tour": round(np.mean([x["turns"] for x in S]), 2), "seconds_per_tour": round(np.mean([x["seconds"] for x in S])), "longest": round(max(x["seconds"] for x in S)), "hours_per_tour": {k: round(np.mean([x["seconds"] for x in S]) * v / 3600, 2) for k, v in SECONDS.items()}}
    out = {"cost": cost, "chances": {}}
    for need in (1, 2):
        for n in (6, 8, 10, 12, 15):
            for name, q in (("as in round 3", three), ("as in all 18 tours", every)):
                q = [t for t in q if len(t) >= need]
                for case in ("full gain", "half the gain", "nothing changes on the whole"):
                    out["chances"][f"{n} tours with {need}+ | {name} | {case}"] = play(q, n, case)
    out["with a stop after 5 of 10 if G is 0 or less"] = {f"{name} | {c}": play([t for t in q if len(t) >= 2], 10, c, look=5) for name, q in (("as in round 3", three), ("as in all 18 tours", every)) for c in ("full gain", "half the gain", "nothing changes on the whole")}
    # the rest of twist that stays with the angle, and what it means for the 20 scored tours
    m = lambda P: float(np.concatenate(P)[:, 1].mean())  # noqa: E731
    out["mean_square_with_the_angle"] = {"the 13, measured": round(float(np.mean([v[1] for v in measured.values()])), 2), "as in round 3": round(m(three), 2), "as in all 18 tours": round(m(every), 2)}
    out["scored_risk_percent_Rayleigh_Weibull_for_G"] = {str(g): [round(100 * v) for v in risk(g).values()] for g in (0.1, 0.2, 0.25, 0.4, 0.5)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, required=True)
    a = ap.parse_args()
    L = [r for r in json.loads((HERE / "results/aim_data_2026-12-26.json").read_bytes())["rows"] if r["aimed"]]
    one = explain(L)
    answer = np.array([one["per_axis"][n]["twist per degree sent"] for n in ("across the pads", "about the pads' normal")])
    tours = D.gather(a.root)
    print(json.dumps({"explain": one, "options": options(tours, answer), "next": next_test(tours, L, answer), "layers_on_side_+x": layers(json.loads((HERE / "results/aim_data_2026-12-26.json").read_bytes())["rows"]), "step_2_by_the_drafts_rule": by_the_drafts_rule(L), "new_tours": new_tours()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
