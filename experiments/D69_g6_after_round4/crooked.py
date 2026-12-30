"""How crooked does the cube lie in arm A's hand after every handoff, does a handoff straighten it, and where does that lead in a solve of about 20 turns? (UNSCORED; offline; the simulation's true poses from stored records, no MuJoCo.)

  python -B crooked.py --data FOLDER [--out FILE]       FOLDER holds spec_880020.json, spec_880021.json (as for coverage.py)

After an idea and with the numbers of a reader of 1ed16d77, who used round 3, round 4 and the ten aiming tours. Here only records that lie on main: rounds 3 and 4, and, set apart, the one-layer tours of D10 and round 2. The ten aiming tours are not on main.

Bookkeeping: the crookedness c (three small angles in degrees) is carried from step to step. A handoff pair keeps a part of it (a full 3 x 3 table in the room's axes) and adds something by kind; a carry adds a little; a turn adds the twist, which depends
on c across the approach. What the steps do beyond that is chance with the spread that the records show. ASSUMPTION: the steps after the 10th pair are like the ones before it."""
from __future__ import annotations

import argparse
import itertools
import json
import re
from pathlib import Path

import numpy as np

import coverage as C

AM, E, D28 = C.AM, C.HERE.parent, C.D28
STRAIGHT = [np.array(m) for m in (np.array([[s[i] * (p[i] == j) for j in range(3)] for i in range(3)], float) for p in itertools.permutations(range(3)) for s in itertools.product((1, -1), repeat=3)) if np.linalg.det(m) > 0]
START = np.array(AM.numbers()["start_direction_of_the_hand"])
GROUPS = ((0, 1), (2, 3), (4, 5), (6, 7), (8, 12), (13, 20), (21, 31))


def crooked(R) -> np.ndarray:
    """Turning vector (degrees) from the nearest straight position."""
    R = np.asarray(R, float)
    R = R @ max(STRAIGHT, key=lambda q: np.trace(R @ q.T)).T
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    n = np.linalg.norm(w)
    return np.degrees(np.arctan2(n, (np.trace(R) - 1) / 2)) * w / max(n, 1e-15)


def kinds(ops: list) -> list:
    """Per operation (None for a handoff to B): kind, name, the hand's axes before and after, handoff pairs so far, a carry since the last turn?"""
    out, given, pairs, carried = [], None, 0, False
    for (W, W1), o in zip(AM._hands(ops, START), ops):
        if o["op"] == "b_receive":
            given = AM._grasp(o)
            out.append(None)
        elif o["op"] == "a_receive":
            pairs += 1
            out.append(("pair", f"{given} > {AM._grasp(o)}", W, W1, pairs, carried))
        elif o["op"] == "carry":
            carried = True
            out.append(("carry", "carry", W, W1, pairs, carried))
        else:
            out.append(("turn", ("half " if o["move"].endswith("2") else "quarter ") + o["side"] + ("'" if o["move"].endswith("'") else ""), W, W, pairs, carried))
            carried = False
    return out


def steps(rec: dict, ops: list) -> list:
    """[{"f": kinds(), "c0", "c1": crookedness before and after, "hand": angle asked at this receive, "w": twist vector, "tag"}] as far as the tour came and arm A or B still held the cube."""
    P, out, k, carries, used = rec["phase_end_core_pose"], [], 0, 0, set()
    at = lambda n: crooked(P[n]["A"]["R"])  # noqa: E731
    asked, c = (rec.get("aim") or {}).get("angles_deg") or {}, at("H0")
    c2 = [n for n in P if n.startswith("C2_carry")]
    for f in kinds(ops):
        hand, x = np.zeros(3), {}
        if f is None:
            k += 1
            continue
        if f[0] == "pair":
            k += 1
            name, hand = f"R6_{k}", np.array(asked.get(str(k), [0, 0, 0]), float)
        elif f[0] == "carry":
            name = c2[carries] if carries < len(c2) else None
            carries += 1
        else:
            name = next((n for n in P if re.fullmatch(rf"TURN_t{k}\+*", n) and n not in used), None)
            used.add(name)
            if name:
                x = {"tag": name[5:], "before": at(name.replace("TURN", "TA")), "twist": rec["turn_logs"][name[5:]]["move"]["core_rot_deg"]}
        lost = rec.get("first_unsupported_t")
        if name not in P or "A" not in P[name] or P[name]["A"] is None or lost is not None and P[name]["t"] >= lost:
            break
        out.append({"f": f, "c0": c, "c1": at(name), "hand": hand, **x})
        c = out[-1]["c1"]
    return out


def records(sets=("PR3", "PR4")) -> dict:
    folder = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3", "PR4": "pilot_r4"}
    out = {}
    for s in sets:
        for g in sorted((E / "E9_scored_g4" / folder[s] / "run/results" / s).glob("s?????.json")):
            rec = json.loads(g.read_text(encoding="utf-8"))
            if rec["hold"] == "c1":
                out[(s, g.stem)] = steps(rec, json.loads((E / rec["plan"].split("experiments/")[-1]).read_text(encoding="utf-8"))["ops"])
    return out


def fit(S: list) -> dict:
    """The bookkeeping's numbers by least squares."""
    P = [z for z in S if z["f"][0] == "pair"]
    names = sorted({z["f"][1] for z in P})
    X = np.array([np.r_[z["f"][2] @ z["c0"], [z["f"][1] == n for n in names]] for z in P], float)
    Y = np.array([z["f"][3] @ (z["c1"] + z["hand"]) for z in P])                    # the hand was turned by the angle, so the cube lies turned back by it
    B = np.linalg.lstsq(X, Y, rcond=None)[0]
    R = Y - X @ B
    T = {"keep": B[:3].T, "add": {n: B[3 + i] for i, n in enumerate(names)}, "chance, pair": R.T @ R / max(len(R) - len(names) - 3, 1), "turn": {}}
    # share kept axis by axis (room), each axis for itself
    T["kept per axis"] = [float(np.linalg.lstsq(np.c_[X[:, i], X[:, 3:]], Y[:, i], rcond=None)[0][0]) for i in range(3)]
    G = np.array([z["c1"] - z["c0"] for z in S if z["f"][0] == "carry"])
    T["carry"], T["chance, carry"] = G.mean(0), np.cov(G.T)
    for h in ("half", "quarter"):
        t = [z for z in S if z["f"][0] == "turn" and z["f"][1].startswith(h)]
        names = sorted({z["f"][1] for z in t})
        X = np.array([np.r_[z["c0"][:2], [z["f"][1] == n for n in names]] for z in t], float)
        Y = np.array([z["c1"] - z["c0"] for z in t])
        B = np.linalg.lstsq(X, Y, rcond=None)[0]
        R = Y - X @ B
        slope = np.zeros((3, 3))
        slope[:, :2] = B[:2].T
        for i, n in enumerate(names):
            T["turn"][n] = (slope, B[2 + i], R.T @ R / max(len(R) - len(names) - 2, 1))
    return T


def carried_on(T: dict, ops: list, aim: bool = True) -> list:
    """Expected square of the crookedness before every turn, and of the twist: [(pairs, half?, crooked2, of it about the approach, twist2, carry since the last turn?, side)]; and after every pair: [(pairs, crooked2)]."""
    m, V, turns, pairs, k = np.zeros(3), np.zeros((3, 3)), [], [], 0
    asked = AM.angles(ops)[0] if aim else {}
    for o, f in zip(ops, kinds(ops)):
        k += o["op"].endswith("receive")
        if f is None:
            continue
        kind, name, W, W1, n, carried = f
        if kind == "pair":
            K = W1.T @ T["keep"] @ W
            m, V = K @ m + W1.T @ T["add"].get(name, np.zeros(3)) - np.array(asked.get(k, np.zeros(3)), float), K @ V @ K.T + W1.T @ T["chance, pair"] @ W1
            pairs.append((n, float(m @ m + np.trace(V))))
        elif kind == "carry":
            m, V = m + T["carry"], V + T["chance, carry"]
        else:
            slope, push, chance = T["turn"][name]
            w, J = slope @ m + push, np.eye(3) + slope
            turns.append((n, name.startswith("half"), float(m @ m + np.trace(V)), float(m[2] ** 2 + V[2, 2]), float(w @ w + np.trace(slope @ V @ slope.T + chance)), carried, o["side"]))
            m, V = m + w, J @ V @ J.T + chance
    return turns, pairs


LAST, LIMITS, RISE = 10, (1.6, 2.2), 0.5                                      # of LONG_FLIGHT_PROTOCOL_DRAFT.md: the last ten pairs; at most / at least this mean square (deg2); a rise against the ten pairs before that is called one


def made_up(T: dict, ops: list, n: int, rng, aim: bool = True, start=None) -> np.ndarray:
    """n made-up flights of a plan by the bookkeeping, chance normally spread: crookedness squared after every pair, shape (pairs, n)."""
    m, asked, k, seen = np.zeros((n, 3)) if start is None else np.tile(start, (n, 1)), AM.angles(ops)[0] if aim else {}, 0, []
    more = lambda V: rng.multivariate_normal(np.zeros(3), V, n)  # noqa: E731
    for o, f in zip(ops, kinds(ops)):
        k += o["op"].endswith("receive")
        if f is None:
            continue
        kind, name, W, W1, *_ = f
        if kind == "pair":
            m = (m @ W.T @ T["keep"].T + T["add"].get(name, np.zeros(3)) + more(T["chance, pair"])) @ W1 - np.array(asked.get(k, np.zeros(3)), float)
            seen.append(np.sum(m ** 2, 1))
        elif kind == "carry":
            m = m + T["carry"] + more(T["chance, carry"])
        else:
            slope, push, chance = T["turn"][name]
            m = m + m @ slope.T + push + more(chance)
    return np.array(seen)


def plan_ops(key: tuple) -> list:
    folder = {"D10": "d10", "PR2": "r2", "PR3": "r3", "PR4": "r4"}[key[0]]
    return json.loads((D28 / f"results/compiled/pilot_{folder}/seq_{500000 + int(key[1][1:])}.json").read_text(encoding="utf-8"))["ops"]


def fits_itself(X: dict, n: int = 3000, seed: int = 20261230) -> dict:
    """Can the bookkeeping make the records it was fitted on? It makes up the same tours n times; how often do they grow as steeply as the records? (Asked by the second reading, REVIEW_2_2026-12-30.md, section 2.)"""
    rng = np.random.default_rng(seed)
    T = fit([z for t in X.values() for z in t])
    seen = np.array([(z["f"][4], z["c1"] @ z["c1"]) for t in X.values() for z in t if z["f"][0] == "pair"])
    p, V = [], []
    for k, t in X.items():
        far = made_up(T, plan_ops(k), n, rng, k[0] == "PR4", t[0]["c0"])[:sum(z["f"][0] == "pair" for z in t)]
        p, V = [*p, *range(1, len(far) + 1)], [*V, *far]
    p, V = np.array(p), np.array(V)
    slope = lambda P, W, lo: ((P[P >= lo] - P[P >= lo].mean()) @ W[P >= lo]) / np.sum((P[P >= lo] - P[P >= lo].mean()) ** 2)  # noqa: E731
    groups = ((1, 1), (2, 3), (4, 5), (6, 7), (8, 12))
    r = lambda v: round(float(v), 2)  # noqa: E731
    return {"tours": len(X), "records at pairs 1; 2-3; 4-5; 6-7; 8 and more": [r(seen[(seen[:, 0] >= a) & (seen[:, 0] <= b), 1].mean()) for a, b in groups], "bookkeeping": [r(V[(p >= a) & (p <= b)].mean()) for a, b in groups],
            "made-up sets at least as steep": round(float(np.mean(slope(p, V, 0) >= slope(seen[:, 0], seen[:, 1], 0))), 3), "the same from the 4th pair on": round(float(np.mean(slope(p, V, 4) >= slope(seen[:, 0], seen[:, 1], 4))), 3)}


LOW, RISING, BETWEEN, HIGH, EARLY, MISSING = "STAYS LOW", "LOW, BUT STILL RISING", "IN BETWEEN", "HIGH", "ENDED EARLY", "VALUES MISSING"
ENDS = ("flown to the end", "stopped by the robot", "ended from outside", "ended by an error of ours")


def word_of_flight(values: list, planned: int = 29, end: str = ENDS[0]) -> dict:
    """The reading of ONE long flight, fixed beforehand (LONG_FLIGHT_PROTOCOL_DRAFT.md, section 3). ``values``: crookedness squared (deg2) after every handoff pair that was flown, None where the record has none. Every possible flight gets a word, and a
    high value is never hidden behind an early end or a missing value."""
    if end not in ENDS:
        raise ValueError(end)
    lost = [i + 1 for i, v in enumerate(values) if v is None or not np.isfinite(v)]
    have = [float(v) for v in values if v is not None and np.isfinite(v)]
    mean = float(np.mean(have[-LAST:])) if len(have) >= 3 else None
    rise = float(np.mean(have[-LAST:]) - np.mean(have[-2 * LAST:-LAST])) if len(have) >= 2 * LAST - 1 else None
    if mean is not None and mean >= LIMITS[1]:
        word = HIGH
    elif end != ENDS[0] or len(values) < planned:
        word = EARLY
    elif lost:
        word = MISSING
    else:
        word = BETWEEN if mean > LIMITS[0] else RISING if rise is None or rise > RISE else LOW
    return {"word": word, "end": end, "pairs flown": len(values), "of": planned, "pairs without a value": lost, "mean of the last ten (deg2)": None if mean is None else round(mean, 2), "rise against the ten before": None if rise is None else round(rise, 2)}


def values_of(rec: dict, ops: list) -> list:
    """Crookedness squared (deg2) after every receive of arm A that was flown, None where the record has no place of the cube. Unlike ``steps`` it does not stop at the first gap."""
    P, out, k, done = rec["phase_end_core_pose"], [], 0, rec.get("ops_completed", 0)
    for i, o in enumerate(ops):
        k += o["op"].endswith("receive")
        if o["op"] == "a_receive" and i < done:
            at = (P.get(f"R6_{k}") or {}).get("A") or {}
            out.append(None if at.get("R") is None else float(crooked(at["R"]) @ crooked(at["R"])))
    return out


def tell_apart(X: dict, ops: list, n: int = 4000, seed: int = 20261230) -> dict:
    """How surely can one long flight tell "low" from "keeps growing"? Growing: the straight line through the records of these tours, carried on (ASSUMPTION: the same relative spread)."""
    S = [z for t in X.values() for z in t if z["f"][0] == "pair"]
    b, a = np.polyfit([z["f"][4] for z in S], [z["c1"] @ z["c1"] for z in S], 1)
    V = made_up(fit([z for t in X.values() for z in t]), ops, n, np.random.default_rng(seed))
    line = a + b * np.arange(1, len(V) + 1)
    grow = V * (line / V.mean(1))[:, None]
    r = lambda v: round(float(v), 2)  # noqa: E731

    def said(W):
        words = [word_of_flight(list(W[:, i]), len(W))["word"] for i in range(W.shape[1])]
        return {w: r(np.mean([v == w for v in words])) for w in (LOW, RISING, BETWEEN, HIGH)}
    level = V[-LAST:].mean(0)
    early = {f"{q} pairs": r(np.mean(V[max(0, q - LAST):q].mean(0) >= LIMITS[1])) for q in (5, 10, 15, 24)}
    return {"line through the records (deg2 per pair)": r(b), "expected at the last ten pairs": {"bookkeeping": r(level.mean()), "line": r(line[-LAST:].mean())}, "one flight says, if the bookkeeping is right": said(V), "one flight says, if it grows along the line": said(grow),
            "says HIGH after an early end although the bookkeeping is right": early}


def by_pairs(rows: list) -> dict:
    """rows: (pairs, value)."""
    return {f"{lo} to {hi}": [len(v), round(float(np.mean(v)), 2)] for lo, hi in GROUPS if (v := [x for n, x in rows if lo <= n <= hi])}


def tells(X: dict, long: dict) -> dict:
    """Everything that is printed."""
    S = [z for t in X.values() for z in t]
    after = [(z["f"][4], float(z["c1"] @ z["c1"])) for z in S if z["f"][0] == "pair"]
    halves = [(z["f"][4], z["twist"] ** 2) for z in S if z["f"][1].startswith("half")]
    T = fit(S)
    ops = {k: plan_ops(k) for k in X}
    same = [carried_on(T, ops[k], k[0] == "PR4") for k in X]
    far = {n: carried_on(T, o) for n, o in long.items()}
    G = [x for n in far for x in far[n][1] if x[0] >= 13]
    ends = [np.mean([v for n in far for q, v in far[n][1] if lo <= q <= hi]) for lo, hi in ((8, 12), (24, 31))]
    H = [t[4] for n in far for t in far[n][0] if t[1] and t[0] >= 13]
    # again with whole tours drawn by lot
    rng, tours, draws = np.random.default_rng(20261230), list(X.values()), []
    for _ in range(400):
        try:
            U = fit([z for i in rng.integers(0, len(tours), len(tours)) for z in tours[i]])
            f = [carried_on(U, o) for o in long.values()]
        except (KeyError, np.linalg.LinAlgError):
            continue                                 # a kind of step was not drawn
        draws.append([np.mean([t[4] for g in f for t in g[0] if t[1] and t[0] >= 13]), np.mean([v for g in f for n, v in g[1] if n >= 13]), max(abs(np.linalg.eigvals(U["keep"])))])
    q = np.quantile(np.array(draws), [0.025, 0.975], axis=0)
    r = lambda v: round(float(v), 2)  # noqa: E731
    first = [v for n, v in after if n == 1]
    return {"tours": len(X), "crooked2 after the first pair": [len(first), r(np.mean(first))], "crooked2 after the pairs, records": by_pairs(after), "the same by the bookkeeping": by_pairs([p for s in same for p in s[1]]),
            "kept by a pair, room axes x y z": [r(v) for v in T["kept per axis"]], "largest share that a pair keeps in any direction": [r(max(abs(np.linalg.eigvals(T["keep"])))), [r(q[0][2]), r(q[1][2])]],
            "twist2 of half turns, records": by_pairs(halves), "the same by the bookkeeping, half turns": by_pairs([(t[0], t[4]) for s in same for t in s[0] if t[1]]),
            "long plans, crooked2 after pairs 13 and later": [r(np.mean([v for _, v in G])), [r(q[0][1]), r(q[1][1])]], "long plans, crooked2 after pairs 8 to 12 and after 24 to 31": [r(v) for v in ends], "long plans, crooked2 by pairs": by_pairs([p for n in far for p in far[n][1]]),
            "long plans, twist2 of half turns after 13 and more pairs": [r(np.mean(H)), [r(q[0][0]), r(q[1][0])]], "draws": len(draws)}


def side_and_carry(X: dict) -> dict:
    """POST HOC: do the records show why half turns on side +y without a carry since the last turn twist more late in a tour?"""
    S = [z for t in X.values() for z in t if z["f"][1].startswith("half")]
    T = fit([z for t in X.values() for z in t])
    out = {}
    for name, f in (("+y, no carry", lambda z: z["f"][1] == "half +y" and not z["f"][5]), ("+y, after a carry", lambda z: z["f"][1] == "half +y" and z["f"][5]), ("other sides", lambda z: z["f"][1] != "half +y")):
        for when, g in (("early", lambda z: z["f"][4] < 6), ("late", lambda z: z["f"][4] >= 6)):
            v = [z for z in S if f(z) and g(z)]
            if v:
                told = [T["turn"][z["f"][1]][0] @ z["before"] + T["turn"][z["f"][1]][1] for z in v]
                out[f"{name}, {when}"] = {"half turns": len(v), "twist2": round(float(np.mean([z["twist"] ** 2 for z in v])), 2), "crooked2 before": round(float(np.mean([z["before"] @ z["before"] for z in v])), 2), "of it across the approach": round(float(np.mean([z["before"][:2] @ z["before"][:2] for z in v])), 2), "twist2 that the crookedness explains": round(float(np.mean([w @ w for w in told])), 2),
                                          "mean place (across the pads, normal, approach)": np.mean([z["before"] for z in v], 0).round(2).tolist(), "hand faces": sorted({AM._direction(z["f"][2]) for z in v})}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    comp = [json.loads(f.read_text(encoding="utf-8")) for f in (D28 / "results/compiled").glob("*/seq_*.json")]
    know = C.learnt([p for p in comp if p.get("fail") is None and p.get("ops")])
    long = {n: C.rebuilt(json.loads((a.data / f"spec_{n}.json").read_text(encoding="utf-8"))["steps"], know) for n in (880020, 880021)}
    out = {}
    for name, sets in (("rounds 3 and 4", ("PR3", "PR4")), ("all one-layer tours on main (D10, rounds 2, 3, 4)", ("D10", "PR2", "PR3", "PR4"))):
        X = records(sets)
        out[name] = {**tells(X, long), "post hoc, by side and carry": side_and_carry(X)}
        print(f"\n{name}")
        for k, v in out[name].items():
            print(f"  {k}:" + (f" {v}" if not isinstance(v, dict) or "post" not in k else "".join(f"\n    {q}: {w}" for q, w in v.items())))
    out["robot by robot"] = {}
    print("\nrobot by robot")
    for name, sets in (("round 3, without aiming", ("PR3",)), ("round 4, with aiming", ("PR4",)), ("rounds 3 and 4 together", ("PR3", "PR4"))):
        X = records(sets)
        out["robot by robot"][name] = {"does the bookkeeping fit its own records?": fits_itself(X), "one long flight of 880021": tell_apart(X, long[880021])}
        print(f"  {name}")
        for k, v in out["robot by robot"][name].items():
            print(f"    {k}: {v}")
    if a.out:
        a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
