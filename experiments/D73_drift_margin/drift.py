"""D73: how near the drift of the layers that should stay still comes to its limit, what drives it, and how likely it is to break the scored run (UNSCORED; records only; no MuJoCo).

  python -B drift.py            reads results/turns.json (extract.py), writes results/drift.json

The scored plans are not read. The number of turns in the 20 clean scored tours (32 half, 88 quarter) is the one that the frozen pre-registration states (section 0, item 12).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.special import gammaincc, gammaln, psi

HERE = Path(__file__).resolve().parent
DRIFT, TWIST = 1.0, 2.0                                                # limits, criteria.py: NONTARGET_DRIFT_MAX_DEG, CORE_ROT_MOVE_MAX_DEG
HALF, QUARTER = 32, 88                                                 # turns of the 20 clean scored tours, pre-registration section 0 item 12
ROUNDS, TAIL, DRAWS = ("D10", "PR2", "PR3", "PR4"), 0.70, 2000


def turns() -> list:
    return json.loads((HERE / "results/turns.json").read_bytes())["turns"]


def is_half(r) -> bool:
    return r["face"].endswith("2")


def col(rows, k) -> np.ndarray:
    return np.array([r[k] for r in rows], float)


def flown(rows) -> list:
    """Turns of whole tours as the robot flew them: the four rounds and the ten aiming tours."""
    return [r for r in rows if r["cell"] == "flown" and r["set"] != "DEV"]


# ------------------------------------------------------------------ curves for values above 0: each gives (chance above 1, AIC)
def weibull(x):
    lx, lo, hi = np.log(x), 0.05, 60.0
    top = lx.max()
    for _ in range(60):                                                # the shape: one root, found by halving
        k = (lo + hi) / 2
        w = np.exp(k * (lx - top))
        lo, hi = (lo, k) if (w * lx).sum() / w.sum() - 1 / k - lx.mean() > 0 else (k, hi)
    s = math.exp(top + math.log(np.mean(np.exp(k * (lx - top)))) / k)
    return math.exp(-((1 / s) ** k)), 4 - 2 * float(np.sum(math.log(k / s) + (k - 1) * np.log(x / s) - (x / s) ** k))


def rayleigh(x):
    v = float(np.mean(x ** 2)) / 2
    return math.exp(-1 / (2 * v)), 2 - 2 * float(np.sum(np.log(x / v) - x ** 2 / (2 * v)))


def gamma(x):
    m, s = float(x.mean()), math.log(x.mean()) - float(np.log(x).mean())
    lo, hi = 1e-3, 1e5
    for _ in range(80):
        a = math.sqrt(lo * hi)
        lo, hi = (a, hi) if math.log(a) - psi(a) > s else (lo, a)
    b = m / a
    return float(gammaincc(a, 1 / b)), 4 - 2 * float(np.sum((a - 1) * np.log(x) - x / b) - len(x) * (gammaln(a) + a * math.log(b)))


def lognormal(x):
    lx = np.log(x)
    m, s = float(lx.mean()), float(lx.std())
    return 0.5 * math.erfc(-m / s / math.sqrt(2)), 4 - 2 * float(np.sum(-lx - math.log(s * math.sqrt(2 * math.pi)) - (lx - m) ** 2 / (2 * s * s)))


def tail(x):
    """Only the largest 30 % count; beyond their border the chance falls off exponentially. No AIC: it is no curve for all values."""
    u = float(np.quantile(x, TAIL))
    e = x[x > u] - u
    return float(len(e) / len(x) * math.exp(-(1 - u) / e.mean())), None


CURVES = {"Weibull": weibull, "Rayleigh": rayleigh, "gamma": gamma, "lognormal": lognormal, "exponential tail": tail}


def at_least_one(p_half: float, p_quarter: float) -> float:
    return 1 - (1 - p_half) ** HALF * (1 - p_quarter) ** QUARTER


def exact(k: int, n: int, level=0.95) -> list:
    """Exact (Clopper-Pearson) two-sided range for k of n, by halving on the binomial sum."""
    def below(p):                                                      # chance of k or fewer
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))

    def root(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if f(m) else (lo, m)
        return lo
    a = (1 - level) / 2
    return [0.0 if k == 0 else root(lambda p: 1 - (below(p) - math.comb(n, k) * p ** k * (1 - p) ** (n - k)) < a), 1.0 if k == n else root(lambda p: below(p) > a)]


SHARES = {"drift": lambda r: r["drift"] / DRIFT, "twist": lambda r: r["twist"] / TWIST, "either": lambda r: max(r["drift"] / DRIFT, r["twist"] / TWIST)}


def chances(half: list, quarter: list, draws=DRAWS, seed=73) -> dict:
    """Chance of at least one turn above the limit in the 20 clean scored tours, for the drift, the twist and either; whole tours are drawn again for the ranges."""
    rng, out = np.random.default_rng(seed), {}
    for what, f in SHARES.items():
        H, Q = np.array([f(r) for r in half]), np.array([f(r) for r in quarter])
        names = sorted({(r["set"], r["tour"]) for r in half + quarter})
        ih, iq = ([np.flatnonzero([(r["set"], r["tour"]) == n for r in S]) for n in names] for S in (half, quarter))
        res = {}
        for name, fit in CURVES.items():
            (a, aa), (b, ab) = fit(H), fit(Q)
            res[name] = {"half turn": a, "quarter turn": b, "at least one": at_least_one(a, b), "aic half": aa, "aic quarter": ab}
        drawn, best, rng_ = {n: [] for n in CURVES}, [], rng
        for _ in range(draws):
            pick = rng_.integers(len(names), size=len(names))
            h, q = H[np.concatenate([ih[i] for i in pick])], Q[np.concatenate([iq[i] for i in pick])]
            if len(h) < 8 or len(q) < 8:
                continue
            fits = {n: (fit(h), fit(q)) for n, fit in CURVES.items()}
            for n, (a, b) in fits.items():
                drawn[n].append(at_least_one(a[0], b[0]))
            full = [n for n in CURVES if n != "exponential tail"]
            bh, bq = (min(full, key=lambda n: fits[n][i][1]) for i in (0, 1))
            best.append(at_least_one(fits[bh][0][0], fits[bq][1][0]))
        for n in CURVES:
            res[n]["range 95"] = np.quantile(drawn[n], [0.025, 0.975]).tolist()
        full = [n for n in CURVES if n != "exponential tail"]

        def weighed(key, turn):
            a = np.array([res[n][key] for n in full])
            w = np.exp(-(a - a.min()) / 2)
            return float((w / w.sum() * [res[n][turn] for n in full]).sum())
        over = {"half": int((H > 1).sum()), "quarter": int((Q > 1).sum())}
        ch, cq = exact(over["half"], len(H)), exact(over["quarter"], len(Q))
        out[what] = {"curves": res, "curves weighed by their fit": at_least_one(weighed("aic half", "half turn"), weighed("aic quarter", "quarter turn")),
                     "best curve chosen anew in every draw": dict(zip(("2.5 %", "10 %", "middle", "90 %", "97.5 %"), np.quantile(best, [0.025, 0.1, 0.5, 0.9, 0.975]).tolist())),
                     "counting": {"above the limit": over, "turns": {"half": len(H), "quarter": len(Q)}, "at least one": at_least_one(over["half"] / len(H), over["quarter"] / len(Q)),
                                  "range from the exact limits of the half turns alone": [1 - (1 - p) ** HALF for p in ch], "upper end for a quarter turn": cq[1]}}
    return out


def start_places(limit=3.0, tours=20, draws=DRAWS, seed=73) -> dict:
    """The same reckoning for the place of the cube at the start: one start for each tour; beyond 3.0 mm the start is void and the tour fails (P-183 D5)."""
    S = json.loads((HERE / "results/turns.json").read_bytes())["starts, seed: [mm off, void]"]
    x, rng = np.array([v[0] for v in S.values()]) / limit, np.random.default_rng(seed)
    one = {n: fit(x)[0] for n, fit in CURVES.items()}
    drawn = {n: [1 - (1 - fit(x[rng.integers(len(x), size=len(x))])[0]) ** tours for _ in range(draws)] for n, fit in CURVES.items()}
    return {"starts": len(x), "void": sum(v[1] for v in S.values()), "largest, mm": sorted((v[0] for v in S.values()), reverse=True)[:5], "aic": {n: fit(x)[1] for n, fit in CURVES.items()},
            f"at least one in {tours} tours": {n: 1 - (1 - p) ** tours for n, p in one.items()}, "range 95": {n: np.quantile(v, [0.025, 0.975]).tolist() for n, v in drawn.items()}, "upper end by counting": 1 - (1 - exact(0, len(x))[1]) ** tours}


# ------------------------------------------------------------------ what drives it
def rank(x) -> np.ndarray:
    o = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[o] = np.arange(len(x))
    for v in np.unique(x):
        r[x == v] = r[x == v].mean()
    return r


def link(x, y) -> dict:
    return {"correlation": float(np.corrcoef(x, y)[0, 1]), "by rank": float(np.corrcoef(rank(x), rank(y))[0, 1])}


def drivers(rows: list) -> dict:
    D, T, W = col(rows, "drift"), col(rows, "twist"), np.array([r["w"] for r in rows])
    roll, out = np.abs(W[:, 2]), {"turns": len(rows)}
    small = roll < 1.0
    for name, x in (("twist", T), ("roll (part of the twist about the turn's own axis)", roll), ("tilt (the rest)", np.hypot(W[:, 0], W[:, 1])), ("crooked pieces before the turn", col(rows, "crooked_before"))):
        out[name] = {**link(D, x), "without the turns that rolled more than 1 degree": link(D[small], x[small])}
    top = np.argsort(-D)[: max(1, len(rows) // 10)]
    out["of the tenth with the largest drift, so many are in the tenth with the largest twist"] = [len(set(top) & set(np.argsort(-T)[: len(top)])), len(top)]
    out["turns that rolled more than 1 degree"] = [{"tour": r["tour"], "turn": r["tag"], "roll": abs(r["w"][2]), "drift": r["drift"], "twist": r["twist"], "hold": r["hold"]} for r in rows if abs(r["w"][2]) > 1]
    big = [r for r in rows if r["drift"] > 0.5]
    out["turns with a drift above 0.5, by the side of arm B"] = {s: [sum(r["side"] == s for r in big), sum(r["side"] == s for r in rows)] for s in ("+x", "+y", "-y")}
    return out


def pairs(rows: list, draws=DRAWS, seed=73) -> dict:
    """The same turn with and without the angle: 27 of the ten aiming tours, 13 of PR3."""
    at, out = {(r["tour"], r["tag"]): r for r in rows if r["cell"] == "flown"}, {}
    P = {"ten aiming tours": [(r, at[r["tour"], r["tag"]]) for r in rows if r["cell"] == "without"], "13 turns of PR3": [(at[r["tour"], r["tag"]], r) for r in rows if r["set"] == "AIM12"]}
    P["both"] = P["ten aiming tours"] + P["13 turns of PR3"]
    for name, v in P.items():
        a, b, t = (np.array(x) for x in ([x["drift"] for x, _ in v], [y["drift"] for _, y in v], [x["tour"] for x, _ in v]))
        rng, u = np.random.default_rng(seed), np.unique(t)
        ms = [(b[i] ** 2).sum() / (a[i] ** 2).sum() for i in (np.concatenate([np.flatnonzero(t == z) for z in rng.choice(u, len(u))]) for _ in range(draws))]
        dt = np.array([y["twist"] - x["twist"] for x, y in v])
        out[name] = {"pairs": len(v), "mean square without, with": [float((a ** 2).mean()), float((b ** 2).mean())], "ratio with/without": float((b ** 2).sum() / (a ** 2).sum()), "ratio, range 95": np.quantile(ms, [0.025, 0.975]).tolist(),
                     "smaller with the angle": int((b < a).sum()), "largest without, with": [float(a.max()), float(b.max())], "the two drifts of a turn go together": link(a, b), "change of the drift against change of the twist": link(b - a, dt),
                     "mean square of the twist without, with": [float(np.mean([x["twist"] ** 2 for x, _ in v])), float(np.mean([y["twist"] ** 2 for _, y in v]))]}
    return out


def by_hand(rows: list) -> dict:
    """P-233's copies: the cube was set straight by hand just before the turn (diagnosis only)."""
    H = [r for r in rows if r["set"] == "HAND"]
    get = {(r["tour"], r["tag"], r["cell"]): r for r in H}
    straight = [(get[t, g, "control"], get[t, g, "c5_sq"]) for t, g, c in sorted(get) if c == "control"]
    summary = {k: [float(np.mean([x[k] ** 2 for x, _ in straight])), float(np.mean([y[k] ** 2 for _, y in straight]))] for k in ("drift", "twist")}
    return {"mean square as flown, set straight": summary, "drift smaller when straight": [sum(y["drift"] < x["drift"] for x, y in straight), len(straight)]} | {f"{t} {g}": {c: {"drift": get[t, g, c]["drift"], "twist": get[t, g, c]["twist"]} for c in ("control", "half", "c5_sq", "minus_half", "mirror")} for t, g, c in sorted(get) if c == "control"}


# ------------------------------------------------------------------ tables
def line(rows: list) -> dict:
    if not rows:
        return {"turns": 0}
    D, top = col(rows, "drift"), max(rows, key=lambda r: r["drift"])
    return {"turns": len(rows), "mean": float(D.mean()), "mean square": float((D ** 2).mean()), "above 0.5": int((D > 0.5).sum()), "above 1.0": int((D > DRIFT).sum()), "largest": top["drift"], "in": f"{top['tour']} {top['tag']}", "its twist": top["twist"],
            "largest twist": float(col(rows, "twist").max()) if all(r["twist"] is not None for r in rows) else None}


def table(rows: list) -> dict:
    F, out = [r for r in rows if not r["faulted"]], {}
    for s in (*ROUNDS, "AIM3", "DEV"):
        for hold in ("c1", "straddle"):
            S = [r for r in F if r["set"] == s and r["cell"] == "flown" and r["hold"] == hold]
            if S:
                out[f"{s}, {'one layer' if hold == 'c1' else 'two layers'}"] = {"all": line(S), "half": line([r for r in S if is_half(r)]), "quarter": line([r for r in S if not is_half(r)])}
    one = [r for r in flown(F) if r["hold"] == "c1"]
    out["one layer, rounds and aiming tours"] = {
        "half turn, aimed": line([r for r in one if is_half(r) and r["aimed"]]), "half turn, not aimed": line([r for r in one if is_half(r) and not r["aimed"]]), "quarter turn": line([r for r in one if not is_half(r)]),
        **{f"last before the turn: {n}": line([r for r in one if r["before"] == b]) for b, n in (("a_receive", "arm A took the cube"), ("carry", "a carry"), ("start", "nothing, first step of the tour"))},
        **{f"arm B at {s}": line([r for r in one if r["side"] == s]) for s in ("+x", "+y", "-y")}}
    return out


def failures(rows: list) -> dict:
    """Every turn of a tour above one of the two limits; faulted turns (planned fault or guard stop) apart."""
    R = [r for r in rows if r["cell"] == "flown" and (r["drift"] > DRIFT or (r["twist"] or 0) > TWIST)]
    return {k: [{"set": r["set"], "tour": r["tour"], "turn": r["tag"], "face": r["face"], "hold": r["hold"], "drift": r["drift"], "twist": r["twist"], "by": " and ".join(n for n, b in (("drift", r["drift"] > DRIFT), ("twist", (r["twist"] or 0) > TWIST)) if b)}
                for r in R if r["faulted"] is f] for k, f in (("turns", False), ("turns stopped by a guard or a planned fault", True))}


def rounded(x):
    return {k: rounded(v) for k, v in x.items()} if isinstance(x, dict) else [rounded(v) for v in x] if isinstance(x, (list, tuple)) else float(f"{x:.4g}") if isinstance(x, float) else x


def main() -> None:
    R = turns()
    one = [r for r in flown(R) if r["hold"] == "c1" and not r["faulted"]]
    aimed, old, quarter = [r for r in one if is_half(r) and r["aimed"]], [r for r in one if is_half(r) and not r["aimed"]], [r for r in one if not is_half(r)]
    out = {"what": "D73; UNSCORED; fields and method: drift.py, README.md", "table": table(R), "failures": failures(R),
           "drivers, one layer": drivers(one), "drivers, two layers": drivers([r for r in flown(R) if r["hold"] != "c1"]), "angle": pairs(R), "cube set by hand": by_hand(R),
           "place of the cube at the start": start_places(),
           "turns reckoned with": {"half": HALF, "quarter": QUARTER, "source": "pre-registration section 0 item 12"},
           "chance, today's robot (aimed half turns; all quarter turns with one layer)": chances(aimed, quarter),
           "chance, all half turns with one layer": chances(aimed + old, quarter),
           "chance, without the turn s28173 t14": chances([r for r in aimed if (r["tour"], r["tag"]) != ("s28173", "t14")], quarter)}
    with open(HERE / "results/drift.json", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rounded(out), indent=1) + "\n")
    print("written")


if __name__ == "__main__":
    main()
