"""D62: numbers for version 2 of the draft and of the user's page, after the reviews 82866a05 and d68c97f8 (DEVELOPMENT; UNSCORED; on paper; 2026-12-26). No MuJoCo, no simulation. Uses aim_next_numbers.py unchanged.

  python -B aim_next_numbers_v2.py --root ROOT        prints JSON
"""
from __future__ import annotations

import sys

sys.modules.setdefault("mujoco", None)
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import aim_data as D  # noqa: E402
import aim_next_numbers as N  # noqa: E402
import numpy as np  # noqa: E402
from scipy.optimize import brentq  # noqa: E402

LARGE, SHARE = 1.0, 0.25                                          # degrees without the angle; smallest part of the pairs that must be large
AS_ALWAYS = 0.6                                                   # degrees squared: up to here the angle may be said to work as always (0.43 in step 2); above it "too few large turns" is no excuse
PAIRS, CAP = 18, 48.0                                             # fewest pairs for a word; machine-hours
two, sq, r2 = N.two, N.sq, N.r2


# ---- the rule of version 2 --------------------------------------------------------------------------------------------------------------------------------
def few(T: list) -> bool:
    """Too few large turns to say "does not help", while the angle works as always. ``T``: per tour the pairs (square without the angle, square with it)."""
    a, b = np.concatenate(T).T
    return bool((a > LARGE ** 2).mean() < SHARE and b.mean() <= AS_ALWAYS)


def word(T: list, hard_stop=False, complete=True) -> str:
    """``complete``: all ten tours flown (one that the controller ended early is flown) or ended at the look. Not complete: hours used up, stopped after the third tour, or given up; then nobody opens the values and ``T`` is not looked at."""
    if hard_stop:
        return "STOP"
    if not complete:
        return "NOT DECIDED: not complete"
    if sum(len(t) for t in T) < PAIRS:
        return "NOT DECIDED: too few pairs"
    w = N.word(np.array([t.sum(0) for t in T]))
    return "NOT DECIDED: too few large turns" if w == "DOES NOT HELP" and few(T) else w


def look(T: list) -> str:
    """After five tours. It ends only if there is no gain AND there were enough large turns to see one."""
    P = np.concatenate(T)
    return "end" if P[:, 1].sum() >= P[:, 0].sum() and not few(T) else "go on"


def fits(used: float, hours_of_three: float, seconds_of_three: float, seconds_left: float, cap=CAP) -> bool:
    """After the third tour, from times alone. ``used``: all hours so far, plans, trial and lost starts too; ``hours_of_three``: of the three finished flights; ``seconds_left``: what the plans give for the other seven, copies included."""
    return used + hours_of_three / seconds_of_three * seconds_left <= cap


def border(q: list, n: int, runs=4000) -> dict:
    """Mean square with the angle over n tours if the angle works as so far."""
    rng = np.random.default_rng(886071)
    m = [np.concatenate([q[i] for i in rng.integers(0, len(q), n)])[:, 1].mean() for _ in range(runs)]
    return {"mean": round(float(np.mean(m)), 2), "95 of 100 below": round(float(np.percentile(m, 95)), 2), "per cent above the border": round(100 * float(np.mean(np.array(m) > AS_ALWAYS)), 1)}


def play(pool: list, n=10, runs=3000, change=None, seed=886070) -> dict:
    rng, W, one, share = np.random.default_rng(seed), Counter(), 0, []
    big = defaultdict(Counter)
    for _ in range(runs):
        T = [pool[i] if change is None else change(pool[i], rng) for i in rng.integers(0, len(pool), n)]
        w = "ended after five: does not help" if look(T[:5]) == "end" else word(T)
        W[w] += 1
        s = float((np.concatenate(T)[:, 0] > LARGE ** 2).mean())
        share.append(s)
        big[s][w] += 1
        if w.startswith("LESS"):
            M = np.array([t.sum(0) for t in T])
            one += min(1 - np.delete(M, i, 0)[:, 1].sum() / np.delete(M, i, 0)[:, 0].sum() for i in range(n)) <= 0
    cut = np.percentile(share, [33.3, 66.7])
    third = {k: Counter() for k in ("lowest third", "middle third", "highest third")}
    for s, c in big.items():
        third["lowest third" if s <= cut[0] else "middle third" if s <= cut[1] else "highest third"].update(c)
    return {**{k: round(100 * v / runs) for k, v in W.most_common()}, "successes in which G falls to 0 or below without one tour": one, "less twist by share of large turns": {k: round(100 * c["LESS TWIST IN NEW TOURS"] / max(1, sum(c.values()))) for k, c in third.items()},
            "too few large turns, per cent of runs": round(100 * float(np.mean(np.array(share) < SHARE)))}


def pools(tours: list, L: list, answer: np.ndarray, part=1.0, measured=True) -> dict:
    old, new, seen = [e for e in tours if e["set"] != "PR3"], [e for e in tours if e["set"] == "PR3"], {(r["tour"], r["tag"]): (sq(r["w"]), sq(r["aimed"]["w"])) for r in L}
    out = {}
    for name, R in (("round 3", D.rows(new, D.fit(old))), ("all 18 tours", [x for e in tours for x in D.rows([e], D.fit([f for f in tours if f is not e]))])):
        T = defaultdict(list)
        for k, v in N.changed(R, answer * part).items():
            T[k[0]].append(seen.get(k, v[:2]) if measured and part == 1.0 else v[:2])
        out[name] = [np.array(v) for v in T.values() if len(v) >= 2]
    return out


# ---- finding 5 --------------------------------------------------------------------------------------------------------------------------------------------
def finding5(tours: list, L: list) -> dict:
    size = lambda r: float(np.linalg.norm(r["w"]))  # noqa: E731
    old, new = [e for e in tours if e["set"] != "PR3"], [e for e in tours if e["set"] == "PR3"]
    ok = lambda R: [r for r in R if r["hand"] is not None]  # noqa: E731
    other = lambda pool: ok([x for e in pool for x in D.rows([e], D.fit([f for f in pool if f is not e]))])  # noqa: E731
    sets = {"the 13": L, "round 3, numbers from D10 and PR2": ok(D.rows(new, D.fit(old))), "all 18 tours, numbers from the others": other(tours), "D10 and PR2 only, numbers from the others": other(old)}
    out = {"correlation of wanted angle and recorded twist": {k: round(float(np.corrcoef([r["without_limit"] for r in R], [size(r) for r in R])[0, 1]), 2) for k, R in sets.items()}}
    R = sets["all 18 tours, numbers from the others"]
    out["mean recorded twist, wanted below / from 0.6"] = [round(float(np.mean([size(r) for r in R if (r["without_limit"] >= 0.6) == b])), 2) for b in (False, True)]
    out["largest recorded twist, wanted below 0.6"] = round(max(size(r) for r in R if r["without_limit"] < 0.6), 2)
    # a border that uses neither round 3 nor an aimed turn: the usual miss of the table on the tours that made it, each with numbers from the others
    miss = [np.linalg.norm((two(r["goal"]) - two(r["expected"])) - two(r["w"]) / N.PLANNED) for r in sets["D10 and PR2 only, numbers from the others"]]
    x = float(np.sqrt(np.mean(np.square(miss))))
    out["border from D10 and PR2 alone: the table's usual miss"] = round(x, 2)
    a, b, w = np.array([sq(r["w"]) for r in L]), np.array([sq(r["aimed"]["w"]) for r in L]), np.array([r["without_limit"] for r in L])
    for g in (round(x, 2), 0.6):
        c = np.where(w >= g, b, a)
        out[f"the 13 (seen), aimed only from {g}"] = {"G": round(1 - c.sum() / a.sum(), 2), "aimed": int((w >= g).sum()), "worse": int((c > a).sum()), "mean square of the turns below the border, without and with the angle": r2([a[w < g].mean(), b[w < g].mean()])}
    # axes
    C, dc, dw = np.array([-two(r["hand"]) for r in L]), np.array([two(r["aimed"]["c"]) - two(r["c"]) for r in L]), np.array([two(r["aimed"]["w"]) - two(r["w"]) for r in L])
    out["per axis (across the pads, about the normal)"] = {"cube moved per degree sent": r2([(C[:, i] @ dc[:, i]) / (C[:, i] @ C[:, i]) for i in (0, 1)]), "twist per degree the cube moved": r2([(dc[:, i] @ dw[:, i]) / (dc[:, i] @ dc[:, i]) for i in (0, 1)])}
    p = np.array([(two(r["c"]) + two(r["w"]) / N.STRONG) - (two(r["aimed"]["c"]) + two(r["aimed"]["w"]) / N.STRONG) for r in L])
    out["the two rest places of a turn lie apart by (rms)"] = round(float(np.sqrt((p ** 2).sum(1).mean())), 2)
    return out


# ---- finding 2: what an aim leaves behind for the next one ---------------------------------------------------------------------------------------------------
def left_behind(tours: list, L: list) -> dict:
    d = np.array([two(r["aimed"]["next"]) - two(r["aimed"]["next_record"]) for r in L if r["aimed"]["next"] is not None])
    end = np.array([(two(r["aimed"]["c"]) + two(r["aimed"]["w"])) - (two(r["c"]) + two(r["w"])) for r in L])
    kept = np.array(D.fit([e for e in tours if e["set"] != "PR3"])["kept_through_a_pair"])
    rms = lambda x: float(np.sqrt((x ** 2).sum(1).mean()))  # noqa: E731
    gaps = []
    for e in tours:
        h = [t["k"] for t in e["turns"] if t["half"]]
        gaps += [b - a for a, b in zip(h, h[1:])]
    whole = [(e["t_end"] + sum((t["t_next"] or t["t_turn_end"]) - t["t_receive"] for t in e["turns"] if t["half"] and t["k"] > 0)) for e in tours if sum(t["half"] and t["k"] > 0 for t in e["turns"]) >= 2]
    return {"change of the start by the angle (rms)": round(rms(np.array([two(r["aimed"]["c"]) - two(r["c"]) for r in L])), 2), "change left after the turn (rms)": round(rms(end), 2), "after the next handoff, in arm B's hand (rms, 12)": round(rms(d), 2), "largest there": round(float(np.sqrt((d ** 2).sum(1)).max()), 2),
            "kept through the next pair of handoffs (room x, y, z)": r2(kept), "usual miss of the start (rms)": 0.33, "receives between two half turns": dict(sorted(Counter(map(int, gaps)).items())),
            "whole tours with a copy at every half turn, simulated seconds": {"mean": round(np.mean(whole)), "longest": round(max(whole)), "tours": len(whole)}}


# ---- finding 3: the whole way ---------------------------------------------------------------------------------------------------------------------------------
QUARTER = 0.03                                                    # part of today's twist risk in 20 tours that comes from quarter turns; aiming does not touch it (ASSUMPTION)


def twist_ok(today: float, g: float, turns: float, shape: float) -> float:
    """Chance that no turn exceeds 2.0 degrees in ``turns``/32 of the scored run, if today's risk in the whole scored run is ``today`` and the angle takes ``g`` off the mean square."""
    half = 1 - (1 - today) / (1 - QUARTER)
    s = brentq(lambda s: 1 - (1 - np.exp(-(2 / s) ** shape)) ** 32 - half, 0.2, 5)
    return float((1 - np.exp(-(2 / (s * np.sqrt(1 - g))) ** shape)) ** turns * (1 - QUARTER) ** (turns / 32))


def way(today=0.5, alarm=0.23, repaired=0.05, allowed=0.03, less=0.55, g=0.45, shape=1.85) -> dict:
    """Chance that neither of the two known dangers strikes the 20 clean scored tours, for whole ways. A practice round is ten tours. If a way fails, today's robot flies the scored run (round 3 stays valid for it)."""
    no, half_no = (lambda a: 1 - a), (lambda a: (1 - a) ** 0.5)
    t0, t0r, t1, t1r = twist_ok(today, 0, 32, shape), twist_ok(today, 0, 16, shape), twist_ok(today, g, 32, shape), twist_ok(today, g, 16, shape)
    now = t0 * no(alarm)
    def after(tr, t, a):  # noqa: E306
        r = tr * half_no(a)
        return r, r * t * no(a) + (1 - r) * now
    ra, a = after(t1r, t1, alarm)
    rc, c = after(t0r, t0, repaired)
    rb, b = after(t1r, t1, repaired)
    one = t0 * no(allowed)                                        # choice C of docs/G4_DROP_CHECK_DECISION.md: one false alarm allowed in the scored run; no practice round needed for it
    ro = t1r * half_no(alarm)
    o = ro * t1 * no(allowed) + (1 - ro) * one
    return {"today's robot": now, "aiming": less * a + (1 - less) * now, "drop check repaired, no aiming": c, "today's robot, one false alarm allowed": one, "aiming, one false alarm allowed": less * o + (1 - less) * one, "aiming and drop check in one practice round": less * b + (1 - less) * now, "the same, and only the drop check if aiming fails": less * b + (1 - less) * c,
            "if everything before the scored run works": {"aiming": t1 * no(alarm), "drop check": t0 * no(repaired), "both": t1 * no(repaired)}, "the practice round itself passes": {"aiming": ra, "drop check": rc, "both": rb}}


def hours() -> dict:
    """Test of version 2: ten whole tours of 668 simulated seconds with their copies; plans as measured in round 3 (compile_pilot_r3.log, sum of the ten); a trial of 132 s."""
    plans = {"as in step 1": 12347 / 3600, "usual": 12347 / 3600, "slow": 1.3 * 12347 / 3600}
    return {k: {"plans": round(plans[k], 1), "trial": round(132 * v / 3600, 1), "tours": round(6680 * v / 3600, 1), "together": round(plans[k] + (132 + 6680) * v / 3600, 1), "longest tour": round(765 * v / 3600, 1)} for k, v in N.SECONDS.items()}


def tidy(x):
    return {k: tidy(v) for k, v in x.items()} if isinstance(x, dict) else round(float(x), 2) if isinstance(x, (float, np.floating)) else int(x) if isinstance(x, np.integer) else x


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, required=True)
    a = ap.parse_args()
    L = [r for r in json.loads((N.HERE / "results/aim_data_2026-12-26.json").read_bytes())["rows"] if r["aimed"]]
    per = N.explain(L)["per_axis"]
    answer = np.array([per[n]["twist per degree sent"] for n in ("across the pads", "about the pads' normal")])
    tours = D.gather(a.root)
    P = pools(tours, L, answer)
    lot = lambda t, rng: np.where((rng.random(len(t)) < 0.5)[:, None], t, t[:, ::-1])  # noqa: E731
    half = lambda t, rng: np.where((rng.random(len(t)) < 0.5)[:, None], t, np.c_[t[:, 0], t[:, 0]])  # noqa: E731
    harm = lambda t, rng: np.c_[t[:, 0], t[:, 0] * 1.3]  # noqa: E731
    double = lambda t, rng: np.c_[t[:, 0], t[:, 0] * 2]  # noqa: E731
    chances = {}
    for n, q in P.items():
        chances[n] = {"full gain": play(q), "only half of the turns answer": play(q, change=half), "swapped by lot": play(q, change=lot), "every twist 14 % larger": play(q, change=harm), "every square doubled": play(q, change=double)}
    for part, label in ((0.5, "every turn answers half as strongly"), (1.25, "every turn answers a quarter more strongly")):
        for n, q in pools(tours, L, answer, part).items():
            chances[n][label] = play(q)
    base = way()
    spread = {"today's twist risk 0.15": way(today=0.15), "today's twist risk 0.80": way(today=0.80), "false alarm 0.05 instead of 0.23": way(alarm=0.05, repaired=0.02, allowed=0.01), "false alarm 0.50 instead of 0.23": way(alarm=0.50, repaired=0.10, allowed=0.15), "forecast for less twist 0.40": way(less=0.40), "forecast 0.75": way(less=0.75), "G 0.25 instead of 0.45": way(g=0.25)}
    print(json.dumps(tidy({"finding 2: what an aim leaves behind": left_behind(tours, L), "finding 5": finding5(tours, L), "chances of the words, ten tours, look after five": chances, "mean square with the angle if it works as so far": {n: {f"{k} tours": border(q, k) for k in (5, 10)} for n, q in P.items()}, "hours": hours(), "whole way": {"inputs": {"today's twist risk": 0.5, "false alarm in 20 tours": 0.23, "after a repair (assumed)": 0.05, "with one allowed (drop page)": 0.03, "less twist": 0.55, "G then": 0.45}, "chances": base, "if an input is different": spread}}), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
