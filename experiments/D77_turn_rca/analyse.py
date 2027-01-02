"""D77: every hypothesis of HYPOTHESES.md against all recorded one-layer turns; writes results/analysis.json (UNSCORED; reads results/turns.json only; numpy).

Chance of a connection between a quantity and an outcome: both taken from their mean among turns with the same side and kind (half or quarter), multiplied, summed per tour; the signs of the tour sums are drawn 20,000 times. So tours stay whole and a
difference between sides cannot pass for a cause. Every such test is counted in "tests".
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DRAWS = 20000
OLD = ("D10", "PR2")


def turns() -> list:
    T = json.loads((HERE / "results/turns.json").read_bytes())["turns"]
    seen = defaultdict(int)
    for t in T:
        t["dir"] = 1 if t["face"].endswith("'") else -1                      # the turned layer's direction about arm A's approach axis
        t["half"] = t["face"].endswith("2")
        t["lean"] = -t["c0"][2] * t["dir"]                                     # > 0: the cube lies rolled AGAINST the coming turn
        t["rolled"] = (t["c1"][2] - t["c0"][2]) * t["dir"]                     # > 0: the cube moved WITH the turn
        t["phi"] = t["b0"][2]
        t["absphi"], t["moved"], t["across"] = abs(t["phi"]), abs(t["rolled"]), float(np.hypot(*t["c0"][:2]))
        t["first"] = float(t["side"] != "+x" and not seen[t["tour"]])          # arm B's first visit to a side in this tour
        seen[t["tour"]] += t["side"] != "+x"
        t["carry"], t["late"], t["aim"] = float(t["before"] == "carry"), t["n"], float(t["aimed"])
        t["jerk"] = float(np.abs(np.diff(t["tz"])).max()) if "tz" in t else None
    return T


def centred(S: list, key: str) -> np.ndarray:
    v, out = np.array([t[key] for t in S], float), np.zeros(len(S))
    for c in {(t["side"], t["half"]) for t in S}:
        m = np.array([(t["side"], t["half"]) == c for t in S])
        out[m] = v[m] - v[m].mean()
    return out


def chance(S: list, key: str, out: str, rng) -> dict:
    x, y = centred(S, key), centred(S, out)
    if not (x ** 2).sum():
        return {"r": 0.0, "p": 1.0, "n": len(S)}
    r = lambda m: float((x[m] * y[m]).sum() / np.sqrt((x[m] ** 2).sum() * (y[m] ** 2).sum())) if (x[m] ** 2).sum() else 0.0  # noqa: E731
    tours = sorted({t["tour"] for t in S})
    s = np.array([sum(a * b for a, b, t in zip(x, y, S) if t["tour"] == q) for q in tours])
    draws = np.abs(rng.choice([-1.0, 1.0], (DRAWS, len(s))) @ s)
    old = np.array([t["set"] in OLD for t in S])
    return {"r": round(r(np.ones(len(S), bool)), 3), "p": float((1 + (draws >= abs(s.sum()) - 1e-12).sum()) / (1 + DRAWS)), "r_old": round(r(old), 3), "r_new": round(r(~old), 3), "slope": round(float((x * y).sum() / (x ** 2).sum()), 4), "n": len(S)}


QUANTITIES = {"H1 lean against the turn, all sides": ("lean", None), "H1 lean against the turn, side +y": ("lean", "+y"), "H1 lean against the turn, side -y": ("lean", "-y"), "H1 lean against the turn, side +x": ("lean", "+x"), "H1 size of the roll in the turn": ("moved", None),
              "H2 pieces out of line before": ("crooked_before", None), "H2 crookedness across the turn axis": ("across", None), "H3 arm B rolled against arm A (size)": ("absphi", None), "H3 arm B rolled, side -y": ("absphi", "-y"), "H3 arm B rolled, side +y": ("absphi", "+y"),
              "H5 arm A finger force before": ("fA0", None), "H5 arm A smallest finger force": ("fA", None), "H5 arm A opening changed": ("dapA", None), "H5 slip": ("slip", None), "H6 grasp place off": ("grasp_err", None), "H6 side force at arm B's wrist": ("fBxy", None),
              "H6 bending torque at arm B's wrist": ("tB", None), "H6 torque about the tool": ("tauz", None), "H6 pad pressed in": ("pen", None), "H7 after a carry": ("carry", None), "H7 late in the tour": ("late", None), "H7 aimed": ("aim", None), "H8 largest jump of the torque": ("jerk", None)}


def sides(S: list, out: str, rng) -> dict:
    """H9: is +x better? Outcome squared, half and quarter turns apart; the sides are shuffled among the turns of one tour and kind."""
    y = np.array([t[out] ** 2 for t in S])
    x = np.array([t["side"] == "+x" for t in S])
    groups = defaultdict(list)
    for i, t in enumerate(S):
        groups[t["tour"], t["half"]].append(i)
    d = lambda x: y[~x].mean() - y[x].mean()  # noqa: E731
    real, n = d(x), 0
    for _ in range(DRAWS // 4):
        z = x.copy()
        for g in groups.values():
            z[g] = rng.permutation(x[g])
        n += d(z) >= real - 1e-12
    return {"mean square +x": round(float(y[x].mean()), 4), "elsewhere": round(float(y[~x].mean()), 4), "n": [int(x.sum()), int((~x).sum())], "p one-sided": (1 + n) / (1 + DRAWS // 4)}


def told_rest(S: list, out: str, make) -> np.ndarray:
    """What is left of the outcome when every tour is told from the others."""
    X, y = np.array([make(t) for t in S], float), np.array([t[out] for t in S])
    e = np.zeros(len(S))
    who = np.array([t["tour"] for t in S])
    for q in set(who):
        m = who == q
        e[m] = y[m] - X[m] @ np.linalg.lstsq(X[~m], y[~m], rcond=None)[0]
    return e


def told(S: list, out: str, make) -> float:
    """Share of the outcome's scatter explained in tours left out of the fit."""
    y = np.array([t[out] for t in S])
    return round(float(1 - (told_rest(S, out, make) ** 2).sum() / ((y - y.mean()) ** 2).sum()), 3)


cell = lambda t: [float(t["side"] == s and t["half"] == h) for s in ("+x", "+y", "-y") for h in (False, True)]  # noqa: E731


def swing(S: list) -> dict:
    """Round 4's log: the cube's crookedness across the turn axis at every logged moment, as a complex number. If the grip fixes the angle between the cube's axis and arm B's and the rolling hand swings it round, the change since the grip is
    k x (cube - arm B's axis) with k = share x (exp(i angle) - 1): at 90 degrees it points 135 degrees away, at 180 degrees 180. k is fitted freely here, so its direction is a test."""
    out = {}
    for deg in (22.5, 45, 67.5, 90, 112.5, 135, 157.5, 180):
        a, b = [], []
        for t in S:
            p = {m[0]: m for m in t["path"]}
            name = f"rolled {deg:g}"
            if name not in p or "gripped" not in p:
                continue
            g, c, ax = p["gripped"], p[name], t["axis"]
            a.append(complex(g[2] - ax[0], g[3] - ax[1]))
            b.append(complex(c[2] - g[2], c[3] - g[3]))
        # all clockwise and half turns go about -z: mirror the others
        a, b = np.array(a), np.array(b)
        sg = np.array([t["dir"] for t in S if any(m[0] == f"rolled {deg:g}" for m in t["path"]) and any(m[0] == "gripped" for m in t["path"])])
        a, b = np.where(sg > 0, a, a.conj()), np.where(sg > 0, b, b.conj())
        k = (a.conj() @ b) / (a.conj() @ a).real
        ideal = np.exp(1j * np.radians(deg)) - 1
        s = ((ideal * a).conj() @ b).real / (abs(ideal * a) ** 2).sum()
        out[f"{deg:g}"] = {"turns": len(a), "direction": round(float(np.degrees(np.angle(k))) % 360, 1), "swing says": round(float(np.degrees(np.angle(ideal))) % 360, 1), "share followed": round(float(s), 2),
                           "explained, free": round(float(1 - (abs(b - k * a) ** 2).sum() / (abs(b) ** 2).sum()), 2), "explained, swing": round(float(1 - (abs(b - s * ideal * a) ** 2).sum() / (abs(b) ** 2).sum()), 2)}
    return out


def afterwards(T: list, S: list, P: list, rng) -> dict:
    """Looked at after the first results were seen; each counts as a further test (the number is at the end)."""
    A: dict = {}
    two = [t for t in T if t["hold"] != "c1"]
    Y, M, X = ([t for t in S if t["side"] == s] for s in ("+y", "-y", "+x"))
    A["+y: lean and drift without s28173 t14"] = chance([t for t in Y if (t["tour"], t["tag"]) != ("s28173", "t14")], "lean", "drift", rng)
    A["two-layer turns, +y: lean and drift"] = chance([t for t in two if t["side"] == "+y"], "lean", "drift", rng)
    A["two-layer turns, -y: first visit and drift"] = chance([t for t in two if t["side"] == "-y"], "first", "drift", rng)
    A["-y: first visit and drift"] = chance(M, "first", "drift", rng)
    A["-y: arm B's roll and drift among first visits only"] = chance([t for t in M if t["first"]], "absphi", "drift", rng)
    A["+y: first visit and drift"] = chance(Y, "first", "drift", rng)
    A["+x: after a carry and drift"] = chance(X, "carry", "drift", rng)
    A["+x: after a carry and pieces out of line before"] = chance(X, "carry", "crooked_before", rng)
    A["+x: after a carry and twist"] = chance(X, "carry", "twist", rng)
    for n, U in (("old", [t for t in S if t["set"] in OLD]), ("new", [t for t in S if t["set"] not in OLD])):
        A[f"side +x better, drift, half turns, {n} tours"] = sides([t for t in U if t["half"]], "drift", rng)
    A["side +x better, drift, half turns, without first visits to -y"] = sides([t for t in S if t["half"] and not (t["side"] == "-y" and t["first"])], "drift", rng)
    A["side +x better, drift, half turns, without the two causes"] = sides([t for t in S if t["half"] and not (t["side"] == "-y" and t["first"]) and not (t["side"] == "+y" and t["lean"] > 0.3)], "drift", rng)
    G = [t for t in S if t["left"] and t["before"] == "a_receive"]
    for t in G:
        t["left_lean"] = -t["left"]["c"][2] * t["dir"]
        t["left_across"] = float(np.hypot(*t["left"]["c"][:2]))
    for s in ("+x", "+y", "-y"):
        U = [t for t in G if t["side"] == s]
        if len(U) > 10:
            A[f"H10, {s}: lean left by the turn before and lean now"] = chance(U, "left_lean", "lean", rng)
    n_tests = len(A)
    grip = lambda t: [float(t["side"] == s) * t["dir"] for s in ("+x", "+y", "-y")]  # noqa: E731
    U = [t for t in G if t["side"] != "+x"]
    A["lean told in tours left out, +y and -y: fixed per side / and the lean left by the turn before"] = [told(U, "lean", grip), told(U, "lean", lambda t: grip(t) + [t["left_lean"]])]
    e = told_rest(U, "lean", lambda t: grip(t) + [t["left_lean"]])
    A["lean against the turn, +y and -y, degrees rms: now, if the told part were taken away"] = [round(float(np.sqrt(np.mean([t["lean"] ** 2 for t in U]))), 2), round(float(np.sqrt(np.mean(e ** 2))), 2)]
    kind = lambda t: [1.0, float(t["half"])]  # noqa: E731
    A["told in tours left out, +y, kind of turn"] = told(Y, "drift", kind)
    A["told in tours left out, +y, with the lean (half and quarter turns apart)"] = told(Y, "drift", lambda t: kind(t) + [t["lean"] * t["half"], t["lean"] * (not t["half"])])
    A["told in tours left out, +y, lean only where it is against the turn"] = told(Y, "drift", lambda t: kind(t) + [max(t["lean"], 0) * t["half"], max(t["lean"], 0) * (not t["half"])])
    A["told in tours left out, -y, kind of turn"] = told(M, "drift", kind)
    A["told in tours left out, -y, with the first visit"] = told(M, "drift", lambda t: kind(t) + [t["first"] * t["half"], t["first"] * (not t["half"])])
    a = [complex(t["path"][1][2] - t["axis"][0], t["path"][1][3] - t["axis"][1]) for t in P]
    shuffled = []
    for _ in range(200):
        Q, order = [dict(t) for t in P], np.arange(len(P))
        for c in {(t["side"], t["half"]) for t in P}:
            g = [i for i, t in enumerate(P) if (t["side"], t["half"]) == c]
            order[g] = rng.permutation(g)
        for t, i in zip(Q, order):                                             # the angle between the axes of another turn of the same side and kind
            g = t["path"][1]
            t["axis"] = [g[2] - a[i].real, g[3] - a[i].imag]
        r = swing(Q)
        shuffled.append([r["90"]["explained, swing"], r["180"]["explained, swing"]])
    A["swinging axis with the angles swapped among like turns, explained at 90 and 180 degrees (mean, largest of 200)"] = [[round(float(v), 2) for v in np.mean(shuffled, 0)], [round(float(v), 2) for v in np.max(shuffled, 0)]]
    by = {(t["tour"], t["tag"]): t for t in S}
    sort = lambda t: (t["side"], t["half"], t["dir"])  # noqa: E731
    e, y = [], []
    for q in sorted({t["tour"] for t in U}):                                  # known from the plan alone: what a turn of the same sort leaves on average (in arm A's hand), carried over into the new grip
        train = [t for t in U if t["tour"] != q]
        mean = {c: np.mean([t["c1"] for t in S if t["tour"] != q and sort(t) == c], 0) for c in {sort(t) for t in S}}
        f = lambda t: grip(t) + [-float(np.array(t["left"]["axes"])[2] @ mean[sort(by[t["tour"], t["left"]["turn"]])]) * t["dir"]]  # noqa: B023, E731
        m = np.linalg.lstsq(np.array([f(t) for t in train]), np.array([t["lean"] for t in train]), rcond=None)[0]
        for t in U:
            if t["tour"] == q:
                y.append(t["lean"])
                e.append(t["lean"] - np.array(f(t)) @ m)
    A["lean told in tours left out from the plan alone (share of the mean square; rms left)"] = [round(1 - float(np.sum(np.square(e)) / np.sum(np.square(y))), 2), round(float(np.sqrt(np.mean(np.square(e)))), 2)]
    A["further tests"] = n_tests
    return A


def four(T: list) -> dict:
    out = {}
    for tour, tag in (("s28173", "t14"), ("s28151", "t18"), ("d887114", "t16"), ("s28181", "t18")):
        t = next(t for t in T if (t["tour"], t["tag"]) == (tour, tag))
        d = np.subtract(t["c1"], t["c0"])
        same = [u for u in T if u["side"] == t["side"] and u["half"] == t["half"]]
        out[f"{tour} {tag}"] = {"face, side, layers, before": [t["face"], t["side"], 1 if t["hold"] == "c1" else 2, t["before"]], "drift, twist": [round(t["drift"], 3), round(t["twist"], 3)], "cube before": t["c0"], "cube after": t["c1"], "moved across, about the turn axis": [round(float(np.hypot(*d[:2])), 2), round(float(d[2]), 2)],
                                "lean": round(t["lean"], 2), "rank of the lean among like turns": [1 + sum(u["lean"] > t["lean"] for u in same), len(same)], "arm B against arm A before": t["b0"], "torque about the tool": round(t["tauz"], 3), "arm A force before, smallest": [round(t["fA0"], 1), round(t["fA"], 1)],
                                "where the lean came from": [w for w in t["was"] if w[0].split("_")[0] in ("TURN", "H4", "H6", "C2", "R4", "R6", "TA")]}
    return out


def main() -> None:
    rng = np.random.default_rng(77)
    T = turns()
    S = [t for t in T if t["hold"] == "c1"]
    R: dict = {"turns": {"all": len(T), "one layer": len(S), "tours": len({t["tour"] for t in S})}, "tests": {}}
    for name, (key, side) in QUANTITIES.items():
        U = [t for t in S if side in (None, t["side"]) and t.get(key) is not None]
        R["tests"][name] = {o: chance(U, key, o, rng) for o in ("drift", "twist")}
    R["H9"] = {f"{o}, {k}": sides([t for t in S if t["half"] == (k == "half")], o, rng) for o in ("drift", "twist") for k in ("half", "quarter")}
    R["number of tests"] = 2 * len(QUANTITIES) + len(R["H9"])
    R["roll in the turn"] = {}
    for s in ("+x", "+y", "-y"):
        for h in (False, True):
            U = [t for t in S if t["side"] == s and t["half"] == h]
            x, y, d = (np.array([t[k] for t in U]) for k in ("lean", "rolled", "drift"))
            b, a = np.polyfit(x, y, 1)
            R["roll in the turn"][f"{s} {'half' if h else 'quarter'}"] = {"turns": len(U), "with the turn": int((y > 0).sum()), "mean": round(float(y.mean()), 3), "slope on the lean": round(float(b), 3), "at no lean": round(float(a), 3), "drift leaning > 0.3 against": round(float(d[x > 0.3].mean()), 3) if (x > 0.3).any() else None,
                "drift leaning > 0.3 with": round(float(d[x < -0.3].mean()), 3) if (x < -0.3).any() else None, "drift rms": round(float(np.sqrt((d ** 2).mean())), 3), "twist rms": round(float(np.sqrt(np.mean([t["twist"] ** 2 for t in U]))), 3),
                "arm B rolled": [round(float(f([t["phi"] for t in U])), 2) for f in (np.mean, np.min, np.max)], "torque about the tool": round(float(np.mean([t["tauz"] for t in U])), 3), "arm B opening in the roll": round(float(np.mean([t["apB"] for t in U])), 2)}
    Y = [t for t in S if t["side"] == "-y" and t["half"]]
    R["-y half turns, first visit and later"] = {n: {"turns": len(U), "arm B rolled": round(float(np.mean([t["phi"] for t in U])), 2), "drift": round(float(np.mean([t["drift"] for t in U])), 3), "largest": round(max(t["drift"] for t in U), 3), "above 0.5": sum(t["drift"] > 0.5 for t in U),
                                                  "twist": round(float(np.mean([t["twist"] for t in U])), 3), "lean against": round(float(np.mean([t["lean"] for t in U])), 3), "number in the tour": round(float(np.mean([t["n"] for t in U])), 1)} for n, U in (("first", [t for t in Y if t["first"]]), ("later", [t for t in Y if not t["first"]]))}
    q = np.array([[1, t["first"], t["lean"]] for t in Y]), np.array([t["drift"] for t in Y])
    c, *_ = np.linalg.lstsq(*q, rcond=None)
    e = q[1] - q[0] @ c
    V = np.linalg.inv(q[0].T @ q[0]) * (e @ e) / (len(Y) - 3)
    R["-y half turns, both at once"] = {"first visit": [round(float(c[1]), 3), round(float(np.sqrt(V[1, 1])), 3)], "lean against, per degree": [round(float(c[2]), 3), round(float(np.sqrt(V[2, 2])), 3)]}
    R["arm B rolled, by visit"] = {f"{s} {n}": [len(v), round(float(np.mean(v)), 2), round(min(v), 2), round(max(v), 2)] for s in ("+y", "-y") for n in ("first", "later") for v in [[t["phi"] for t in T if t["side"] == s and bool(t["first"]) == (n == "first")]]}
    R["arm B rolled, added in the last 40 mm"] = {s: [round(float(f([t["phi"] - t["phiTP"] for t in T if t["side"] == s and t.get("phiTP") is not None])), 2) for f in (np.mean, np.min, np.max)] for s in ("+x", "+y", "-y")}
    lean_y = lambda t: [t["lean"] * (t["side"] == s) for s in ("+x", "+y", "-y")]  # noqa: E731
    first = lambda t: [t["first"] * (t["side"] == s) for s in ("+y", "-y")]  # noqa: E731
    R["drift told in tours left out"] = {"side and kind": told(S, "drift", cell), "+ lean per side": told(S, "drift", lambda t: cell(t) + lean_y(t)), "+ first visit per side": told(S, "drift", lambda t: cell(t) + lean_y(t) + first(t)),
                                         "+ pieces out of line before": told(S, "drift", lambda t: cell(t) + lean_y(t) + first(t) + [t["crooked_before"]]), "the roll itself (known only afterwards)": told(S, "drift", lambda t: cell(t) + [t["moved"], t["moved"] * (t["side"] == "+y")])}
    P = [t for t in S if t["path"]]
    R["when, round 4 (share of the whole roll about the turn axis and of the whole tilt across it, mean over turns)"] = {
        f"{s} half": {m: [round(float(np.mean([(pp[2] - c0[2]) * t["dir"] for t, pp, c0 in v])), 3), round(float(np.mean([np.hypot(pp[0] - c0[0], pp[1] - c0[1]) for t, pp, c0 in v])), 3)] for m in ("gripped", "rolled 22.5", "rolled 45", "rolled 90", "rolled 135", "rolled 180", "before opening")
                      for v in [[(t, next(x[2:] for x in t["path"] if x[0] == m), t["path"][0][2:]) for t in P if t["side"] == s and t["half"]]]} for s in ("+x", "+y", "-y")}
    R["swinging axis, round 4's log"] = swing(P)
    R["leaning more than 0.75 against the turn"] = [[t["set"], t["tour"], t["hold"], t["tag"], t["face"], t["side"], round(t["lean"], 2), round(t["rolled"], 2), round(t["drift"], 2), round(t["twist"], 2)] for t in sorted(T, key=lambda t: -t["lean"]) if t["lean"] > 0.75]
    R["afterwards"] = afterwards(T, S, P, rng)
    R["number of tests"] += R["afterwards"]["further tests"]
    for h in R["tests"].values():
        for v in h.values():
            v["p x tests"] = min(1.0, round(v["p"] * R["number of tests"], 4))
    R["the four turns"] = four(T)
    R["largest twists, one layer"] = [[t["tour"], t["tag"], t["side"], t["face"], round(t["twist"], 2)] for t in sorted(S, key=lambda t: -t["twist"])[:12]]
    R["drift above 0.5, one layer"] = [[t["tour"], t["tag"], t["side"], t["face"], round(t["drift"], 2), "first visit" if t["first"] else "", round(t["lean"], 2), t["before"]] for t in sorted(S, key=lambda t: -t["drift"]) if t["drift"] > 0.5]
    R["before"] = dict(Counter(t["before"] for t in S))
    with open(HERE / "results/analysis.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(R, f, indent=1)
        f.write("\n")
    print(json.dumps(R, indent=1))


if __name__ == "__main__":
    main()
