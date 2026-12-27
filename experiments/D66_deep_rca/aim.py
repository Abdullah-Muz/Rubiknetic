"""D66: why aiming took 0.38 of the mean square away and not more (UNSCORED; records only; every idea here came after the ten tours had been seen).

Reckons the cube's place in arm A's hand along a tour as the aiming table does (aim_table.py, D62; written anew), once with the table's own rule for turns and once with the swinging axis (swing.py), and compares with the records.
Writes results/aim.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

import swing as W
import tables as T

HERE, P, SIDES = Path(__file__).resolve().parent, W.P, W.SIDES
grasp = lambda o: o["A_gid"].split(":", 1)[1]  # noqa: E731
direction = lambda h: "".join("+-"[int(v.sum() < 0)] + "xyz"[int(np.argmax(np.abs(v)))] for v in (h[:, 2], h[:, 1]))  # noqa: E731


def steps(rec: dict, plan: dict, aimed: dict) -> list:
    """Every step of a tour that changes the cube's place in arm A's hand: pairs of handoffs, carries, turns, with the true place before and after."""
    pe = rec["phase_end_core_pose"]
    A = lambda p: np.array(pe[p]["A"]["R"], float)  # noqa: E731
    h = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float) @ T.straight(A("H0")).T
    tags, k, n, before, out = iter(rec["turn_logs"]), 0, 0, None, []
    for o in plan["ops"]:
        if o["op"] == "b_receive":
            k += 1
            before = (grasp(o), h, T.crooked(A(f"Z_{k}"))) if f"H6_{k}" in pe else None
        elif o["op"] == "a_receive":
            k += 1
            new = np.round(np.array(o["plan"]["chosen"]["R_grasp"], float))
            if f"R6_{k}" not in pe or before is None:
                break
            out.append({"kind": "pair", "key": f"{before[0]} > {grasp(o)}", "W0": before[1], "W": new, "c0": before[2], "c1": T.crooked(A(f"R6_{k}")), "k": k, "hand": np.array(aimed.get(k, [0, 0, 0]), float)})
            h, before = new, None
        elif o["op"] == "carry":
            n += 1
            s, new = "" if n == 1 else f"#{n}", np.round(np.array(o["plan"]["Qc"], float)) @ h
            if f"C2_carry{s}" not in pe or np.linalg.norm(pe[f"C2_carry{s}"]["A"]["p_mm"]) > 500:
                break
            out.append({"kind": "carry", "key": f"{direction(h)} > {direction(new)}", "W0": h, "W": new, "c0": T.crooked(A(f"C1_park{s}")), "c1": T.crooked(A(f"C2_carry{s}"))})
            h = new
        else:
            t = next(tags, None)
            if t is None or f"TURN_{t}" not in pe:
                break
            out.append({"kind": "turn", "tag": t, "q": 2 if o["move"].endswith("2") else -1 if o["move"].endswith("'") else 1, "side": o["side"], "W0": h, "W": h, "c0": T.crooked(A(f"TA_{t}")), "c1": T.crooked(A(f"TURN_{t}")), "w": T.vec(A(f"TURN_{t}") @ A(f"TA_{t}").T)})
    return out


def load() -> tuple[dict, dict]:
    X, fixed = {}, json.loads((T.AIM / "aim3_fixed.json").read_bytes())["rows"]
    for s, folder in T.SETS.items():
        for f in sorted((T.E9 / folder / "run/results" / s).glob("s*.json")):
            rec = json.loads(f.read_bytes())
            if rec["hold"] == "c1":
                X[(s, f.stem)] = steps(rec, json.loads((T.ROOT / "experiments" / rec["plan"].split("experiments/")[-1]).read_bytes()), {})
    for d in sorted((T.AIM / "out/aim3").glob("d??????")):
        X[("AIM3", d.name)] = steps(json.loads((d / "SEALED_tour.json").read_bytes()), json.loads((T.AIM / f"aim3_plans/seq_{d.name[1:]}.json").read_bytes()), {r["receive"]: r["hand_deg"] for r in fixed if f"d{r['tour']}" == d.name})
    return X, {(f"d{r['tour']}", r["tag"]): r for r in fixed}


def learn(X: dict, keys: list) -> dict:
    pairs, carries, turns = ([z for k in keys for z in X[k] if z["kind"] == n] for n in ("pair", "carry", "turn"))
    kinds = sorted({z["key"] for z in pairs})
    N = {"kept": np.zeros(3), "added": {q: np.zeros(3) for q in kinds}}
    for a in range(3):
        b = np.linalg.lstsq(np.array([[(z["W0"] @ z["c0"])[a], *[float(z["key"] == q) for q in kinds]] for z in pairs]), np.array([(z["W"] @ (z["c1"] + z["hand"]))[a] for z in pairs]), rcond=None)[0]
        N["kept"][a] = b[0]
        for q, v in zip(kinds, b[1:]):
            N["added"][q][a] = v
    N["carry"] = {q: np.mean([z["c1"] - z["c0"] for z in carries if z["key"] == q], 0) for q in {z["key"] for z in carries}}
    N["push"] = {half: W.push_fit([z for z in turns if (z["q"] == 2) == half]) for half in (True, False)}
    N["axis"] = least_squares(lambda p: np.concatenate([(z["w"] - W.swing(p, z["q"], z["side"], z["W"], z["c0"]))[:2] for z in turns]), W.X0).x
    return N


def after(N: dict, z: dict, c: np.ndarray, rule: str, count_hand=True) -> np.ndarray:
    if z["kind"] == "pair":
        return z["W"].T @ (N["kept"] * (z["W0"] @ c) + N["added"].get(z["key"], np.zeros(3))) - z["hand"] * count_hand
    if z["kind"] == "carry":
        return c + N["carry"].get(z["key"], np.zeros(3))
    if rule == "axis":
        return c + W.swing(N["axis"], z["q"], z["side"], z["W"], c)
    return c + np.r_[W.push_features({**z, "c0": c}) @ N["push"][z["q"] == 2], 0]


def told(N: dict, st: list, cur: dict, rule: str) -> tuple:
    """(reckoned place at an aimed turn if its own aim is left out, the step)."""
    c = np.zeros(3)
    for z in st:
        if z["kind"] == "turn" and z["tag"] == cur["tag"]:
            return c, z
        c = after(N, z, c, rule, z.get("k") != cur["receive"])
    raise KeyError(cur["tag"])


def goal(N: dict, z: dict, rule: str) -> np.ndarray:
    if rule == "axis":
        return P @ z["W"].T @ W.side_axis(N["axis"], z["side"])
    i = SIDES.index(z["side"])
    return -(P @ z["W"].T @ N["push"][True][1 + 3 * i:4 + 3 * i]) / N["push"][True][0]


def main() -> None:
    X, F = load()
    R = json.loads((HERE / "results/turns.json").read_bytes())
    flight = {c: {(r["tour"], r["tag"]): r for r in R if r["cell"] == c and r["set"] == "AIM3"} for c in ("without", "aimed")}
    ten, old = [k for k in X if k[0] == "AIM3"], [k for k in X if k[0] in ("D10", "PR2")]
    N, everything = learn(X, old), W.fit(W.rows())
    ms = lambda v: float(np.mean([np.dot(x[:2], x[:2]) for x in v]))  # noqa: E731
    out = {"mean square of the twist, flown (deg2)": {c: round(float(np.mean([r["rot"] ** 2 for r in flight[c].values()])), 2) for c in flight}}
    # what one step adds to the error of the forecast
    one = {}
    for rule in ("push", "axis"):
        for name, keys in (("learnt on (D10, PR2)", old), ("PR3 and the ten tours", [k for k in X if k not in old])):
            for kind, f in (("pair of handoffs", lambda z: z["kind"] == "pair"), ("carry", lambda z: z["kind"] == "carry"), ("half turn", lambda z: z.get("q") == 2), ("quarter turn", lambda z: z.get("q") in (1, -1))):
                e = [z["c1"] - after(N, z, z["c0"], rule) if z["kind"] != "turn" else z["w"] - (after(N, z, z["c0"], rule) - z["c0"]) for k in keys for z in X[k] if f(z)]
                one.setdefault(rule, {}).setdefault(name, {})[kind] = [len(e), round(ms(e), 3)]
    out["what one step adds to the error of the forecast: number, mean square (deg2)"] = one
    rows, first, later = [], [], []
    for k in ten:
        seen = 0
        for z in X[k]:
            if z["kind"] != "turn" or (k[1], z["tag"]) not in F:
                continue
            cur = F[(k[1], z["tag"])]
            wo, wi = flight["without"][(k[1], z["tag"])], flight["aimed"][(k[1], z["tag"])]
            c0, right = np.array(wo["c0"]), None
            v = {"tour": k[1], "turn": z["tag"], "without": round(wo["rot"], 2), "with": round(wi["rot"], 2)}
            right = (goal(N, z, "axis") - P @ c0)[:2]
            for rule in ("push", "axis"):
                c, _ = told(N, X[k], cur, rule)
                more = (goal(N, z, rule) - P @ c)[:2]
                more = more * min(1.0, 1 / np.linalg.norm(more))
                v[rule] = {"miss": round(float(np.linalg.norm((c - c0)[:2])), 2), "asked": more.round(2).tolist(), "off": round(float(np.linalg.norm(more - right)), 2)}
                lef = sum(np.array(r["w"]) - W.swing(everything, 2, z["side"], z["W"], np.array(r["c0"])) for r in (wo, wi)) / 2
                v[rule]["reckoned twist"] = round(float(np.linalg.norm(W.swing(everything, 2, z["side"], z["W"], P @ c0 + np.r_[more, 0]) + lef)), 2)
            v["flown"] = {"asked": (-np.array(cur["hand_deg"])[:2]).round(2).tolist(), "needed": right.round(2).tolist(), "followed": round(float(np.dot((np.array(wi["c0"]) - c0)[:2], -np.array(cur["hand_deg"])[:2]) / np.dot(cur["hand_deg"][:2], cur["hand_deg"][:2])), 2)}
            rows.append(v)
            (later if seen else first).append(v["push"]["miss"] ** 2)
            seen += 1
    lef = [np.array(r["w"]) - W.swing(everything, 2, r["side"], np.array(r["W"], float), np.array(r["c0"])) for r in flight["aimed"].values()]
    gain = (everything[0] * np.linalg.norm(W.Rz(2, 100 * everything[1])[:2, :2] - np.eye(2), 2)) ** 2
    h, d = (np.array([v["flown"][k] for v in rows]) for k in ("asked", "needed"))
    out["where the rest with the angle comes from (deg2)"] = {"forecast of the cube's place": round(gain * float(np.mean([v["push"]["miss"] ** 2 for v in rows])), 2), "goal of the table beside the axis": round(gain * float(np.mean([np.sum((goal(N, z, "push") - goal(N, z, "axis"))[:2] ** 2) for k in ten for z in X[k] if z["kind"] == "turn" and (k[1], z["tag"]) in F])), 2),
                                                            "left over of the rule": round(ms(lef), 2), "about the turn axis": round(float(np.mean([r["w"][2] ** 2 for r in flight["aimed"].values()])), 2), "factor from place to twist, squared": round(gain, 2)}
    out["forecast miss (deg2)"] = {"first aimed turn of a tour": round(float(np.mean(first)), 2), "later ones": round(float(np.mean(later)), 2), **{f"rule {r}": round(float(np.mean([v[r]["miss"] ** 2 for v in rows])), 2) for r in ("push", "axis")}}
    blind = []
    for k in ten:
        for z in X[k]:
            if z["kind"] == "turn" and (k[1], z["tag"]) in F:
                c, _ = told(N, [{**y, "hand": np.zeros(3)} if y["kind"] == "pair" else y for y in X[k]], F[(k[1], z["tag"])], "push")
                blind.append(np.sum((c - np.array(flight["without"][(k[1], z["tag"])]["c0"]))[:2] ** 2))
    out["forecast miss (deg2)"]["earlier aims of the tour not counted, as the table does"] = round(float(np.mean(blind)), 2)
    out["asked angle cut at 1.0 deg"] = sum(r["without_limit_deg"] > 1 for r in F.values())
    out["POST HOC: with the new rule for turns, numbers from D10 and PR2 only"] = {r: {"mean square reckoned": round(float(np.mean([v[r]["reckoned twist"] ** 2 for v in rows])), 2), "largest": sorted((v[r]["reckoned twist"], v["tour"], v["turn"]) for v in rows)[-3:][::-1]} for r in ("push", "axis")}
    apart = [v for v in rows if np.linalg.norm(np.subtract(v["push"]["asked"], v["axis"]["asked"])) > 0.3]
    out["where both rules differ by more than 0.3 deg"] = {"turns": len(apart), "new rule nearer to what was needed": sum(v["axis"]["off"] < v["push"]["off"] for v in apart)}
    # size: a straight line between the flight without and the one with the angle
    G = [(np.array(flight["without"][k]["w"]), np.array(flight["aimed"][k]["w"])) for k in F] + [(np.array(next(r["w"] for r in R if r["tour"] == a["tour"] and r["tag"] == a["tag"] and r["cell"] == "record")), np.array(a["w"])) for a in R if a["set"] == "AIM12"]
    best = lambda g: -sum(a @ (b - a) for a, b in g) / sum((b - a) @ (b - a) for a, b in g)  # noqa: E731
    out["POST HOC: best size of the angle (1 = as flown)"] = {"ten tours": round(best(G[:len(F)]), 2), "steps 1 and 2": round(best(G[len(F):]), 2), "mean square of the twist at 0.75 and at 1, all 40": [round(float(np.mean([np.sum((a + x * (b - a)) ** 2) for a, b in G])), 2) for x in (0.75, 1.0)]}
    asked = np.array([np.linalg.norm(F[k]["hand_deg"]) for k in F] + [np.linalg.norm(a["hand"]) for a in R if a["set"] == "AIM12"])
    out["POST HOC: aim only from 0.57 deg, mean square (as flown beside it)"] = {n: [round(float(np.mean([np.sum((b if h >= .57 else a) ** 2) for (a, b), h in zip(G[s], asked[s])])), 2), round(float(np.mean([np.sum(b ** 2) for a, b in G[s]])), 2)] for n, s in (("ten tours", slice(0, len(F))), ("steps 1 and 2", slice(len(F), None)))}
    out["turns"] = rows
    (HERE / "results/aim.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "turns"}, indent=1))


if __name__ == "__main__":
    main()
