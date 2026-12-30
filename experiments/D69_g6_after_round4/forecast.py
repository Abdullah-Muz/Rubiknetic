"""Does the forecast of the cube's place get worse the longer a tour lasts, and what does that mean for a solve of about 20 turns? (UNSCORED; offline; stored records and plans only)

  python -B forecast.py --data FOLDER [--out FILE]
FOLDER holds copies from other branches: d66_turns.json (g4-deep-rca, experiments/D66_deep_rca/results/turns.json: PR3 and aiming step 3), aim3/seq_*.json (g4-repair-design, aim3_plans), spec_880020.json, spec_880021.json (g6-offline-tools).
Round 4 comes from experiments/D36_pilot_report/results/pr4_pilot_final_turns.json.

Miss: distance in degrees, across arm A's approach, between where the cube lay before arm B gripped and where the fixed numbers of the aiming table expected it (as in pilot_r4/turn_reading.py). The numbers were learnt from
D10 and PR2; those tours are left out here. Every turn is looked at, also quarter turns, which the robot does not aim."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

import coverage as C

AM, HERE = C.AM, C.HERE
E = HERE.parent
# What one step adds to the forecast's error, mean square in deg2 (experiments/D66_deep_rca/results/aim.json, "PR3 and the ten tours", rule of the table)
ADDED = {"pair": 0.069, "carry": 0.006, True: 0.216, False: 0.287}


def expected(ops: list) -> list:
    """Per turn: place expected by the table before it (hand axes), number of handoff pairs, of turns and of half turns before it, half turn or not. Same steps as ``aim.angles``."""
    N = AM.numbers()
    kept, c, before, pairs, halves, out = np.array(N["kept_through_a_pair"]), np.zeros(3), None, 0, 0, []
    for (W, W1), o in zip(AM._hands(ops, np.array(N["start_direction_of_the_hand"])), ops):
        if o["op"] == "b_receive":
            before = (AM._grasp(o), W @ c)
        elif o["op"] == "a_receive":
            pairs += 1
            c = W1.T @ (kept * before[1] + np.array(N["added_by_a_pair"].get(f"{before[0]} > {AM._grasp(o)}", [0, 0, 0])))
        elif o["op"] == "carry":
            c = c + np.array(N["added_by_a_carry"].get(f"{AM._direction(W)} > {AM._direction(W1)}", [0, 0, 0]))
        else:
            half = o["move"].endswith("2")
            out.append({"c": c.copy(), "pairs": pairs, "turns": len(out), "halves": halves, "half": half})
            slope, push = AM._turn(N["half_turn" if half else "quarter_turn"], o, W)
            c, halves = c + slope @ c + push, halves + half
    return out


def spread(ops: list, scale: float = 1.0) -> list:
    """How the error of the forecast should grow by its own numbers: mean square of the miss before each turn. A pair keeps a part of the error and adds some, a turn takes most of it away and adds some."""
    N = AM.numbers()
    K, V, out = np.diag(N["kept_through_a_pair"]), np.zeros((3, 3)), []                                    # V: spread in the room's axes
    for (W, W1), o in zip(AM._hands(ops, np.array(N["start_direction_of_the_hand"])), ops):
        across = W @ AM.ACROSS @ W.T
        if o["op"] == "a_receive":
            V = K @ V @ K + ADDED["pair"] / 3 * np.eye(3)
        elif o["op"] == "carry":
            Q = W1 @ W.T
            V = Q @ V @ Q.T + ADDED["carry"] / 3 * np.eye(3)
        elif o["op"] == "turn":
            half = o["move"].endswith("2")
            out.append({"half": half, "miss2": float(np.trace(across @ V @ across)) * scale})
            S = np.eye(3) + W @ AM._turn(N["half_turn" if half else "quarter_turn"], o, W)[0] @ W.T
            V = S @ V @ S.T + ADDED[half] / 2 * across
    return out


def rows(data: Path) -> list:
    out = []
    D28 = E / "D28_g4_planner/results/compiled"
    d66 = json.loads((data / "d66_turns.json").read_text(encoding="utf-8"))
    for kind, plan in (("PR3", lambda t: D28 / f"pilot_r3/seq_{500000 + int(t[1:])}.json"), ("AIM3", lambda t: data / f"aim3/seq_{t.lstrip('d')}.json")):
        by: dict = {}
        for r in d66:
            if r["set"] == kind and (r["cell"] == "record" or r["cell"] == "aimed"):
                by.setdefault(r["tour"], []).append(r)
        for tour, turns in by.items():
            ops = json.loads(plan(tour).read_text(encoding="utf-8"))["ops"]
            asked, exp, model = AM.angles(ops)[0], expected(ops), spread(ops)
            order = {f"t{k}": k for k in range(200)}
            turns = sorted(turns, key=lambda r: r["t"])
            assert len(turns) == len(exp), (tour, len(turns), len(exp))
            for r, x, m in zip(turns, exp, model):
                turn_k = order.get(r["tag"].rstrip("+"))
                told = x["c"] - np.array(asked[turn_k]) if kind == "AIM3" and x["half"] and turn_k in asked else x["c"]
                out.append({"set": kind, "tour": tour, "tag": r["tag"], "miss": float(np.linalg.norm((np.array(r["c0"]) - told)[:2])), "twist": r["rot"], "place": r["c0"], "side": r["side"], "model": m["miss2"], **{k: x[k] for k in ("pairs", "turns", "halves", "half")}})
    pr4 = json.loads((E / "D36_pilot_report/results/pr4_pilot_final_turns.json").read_text(encoding="utf-8"))
    for tour, v in pr4["tours"].items():
        ops = json.loads((D28 / f"pilot_r4/seq_{500000 + int(tour[1:])}.json").read_text(encoding="utf-8"))["ops"]
        for r, x, m in zip(v["turns"], expected(ops), spread(ops), strict=True):
            told = x["c"] - np.array(r.get("asked_deg", [0, 0, 0]))
            miss = float(np.linalg.norm((np.array(r["place"]) - told)[:2]))
            assert "miss_deg" not in r or abs(miss - r["miss_deg"]) < 0.003, (tour, r["turn"], miss, r["miss_deg"])      # the same number as the round's own reading
            out.append({"set": "PR4", "tour": tour, "tag": r["turn"], "miss": miss, "twist": r["twist_deg"], "place": r["place"], "side": None, "model": m["miss2"], **{k: x[k] for k in ("pairs", "turns", "halves", "half")}})
    return out


def table(name: str, R: list, key, groups) -> dict:
    out = {}
    print(f"\n{name}\n  {'group':<12}{'turns':>6}{'miss2 seen':>12}{'by its own numbers':>20}{'twist2 half':>13}")
    for lo, hi in groups:
        g = [r for r in R if lo <= r[key] <= hi]
        h = [r["twist"] ** 2 for r in g if r["half"]]
        if g:
            out[f"{lo} to {hi}"] = v = {"turns": len(g), "miss2": round(float(np.mean([r["miss"] ** 2 for r in g])), 3), "model": round(float(np.mean([r["model"] for r in g])), 3), "half_turns": len(h), "twist2_half": round(float(np.mean(h)), 3) if h else None}
            print(f"  {f'{lo} to {hi}':<12}{v['turns']:>6}{v['miss2']:>12}{v['model']:>20}{str(v['twist2_half']):>13}")
    return out


def lot(R: list, key: str, n: int = 4000, what=lambda r: r["miss"] ** 2) -> dict:
    """Slope of ``what`` (the squared miss) against ``key`` (deg2 per one more), and its range if whole tours are drawn again by lot."""
    tours = sorted({r["tour"] for r in R})
    rng = np.random.default_rng(20261230)
    fit = lambda S: float(np.polyfit([r[key] for r in S], [what(r) for r in S], 1)[0])  # noqa: E731
    by = {t: [r for r in R if r["tour"] == t] for t in tours}
    draws = []
    for _ in range(n):
        S = [r for t in rng.choice(tours, len(tours)) for r in by[t]]
        if len({r[key] for r in S}) > 1:
            draws.append(fit(S))
    return {"slope": round(fit(R), 4), "95 %": [round(float(q), 4) for q in np.quantile(draws, [0.025, 0.975])]}


def late(R: list) -> dict:
    """Is the twist of half turns itself larger late in a tour? Asked after the numbers had been seen."""
    out = {}
    print("\nhalf turns: twist and place of the cube, by handoff pairs before the turn (post hoc)")
    for name, pick in (("aimed (step 3 and round 4)", ("AIM3", "PR4")), ("not aimed (round 3)", ("PR3",)), ("all", ("PR3", "AIM3", "PR4"))):
        S = [r for r in R if r["set"] in pick and r["half"]]
        got = {}
        for lo, hi in ((0, 5), (6, 12)):
            g = [r for r in S if lo <= r["pairs"] <= hi]
            got[f"{lo} to {hi} pairs"] = {"half_turns": len(g), "twist2": round(float(np.mean([r["twist"] ** 2 for r in g])), 3), "above_1.5": sum(r["twist"] > 1.5 for r in g), "above_2.0": sum(r["twist"] > 2.0 for r in g), "largest": round(max(r["twist"] for r in g), 2),
                                           "place2_across": round(float(np.mean([np.sum(np.square(r["place"][:2])) for r in g])), 3), "place2_about": round(float(np.mean([r["place"][2] ** 2 for r in g])), 3)}
        got["twist2 per one more pair"] = lot(S, "pairs", what=lambda r: r["twist"] ** 2)
        got["shuffled within each tour: share of draws with at least this slope"] = shuffled(S)
        out[name] = got
        print(f"  {name}")
        for k, v in got.items():
            print(f"    {k}: {v}")
    return out


def shuffled(S: list, n: int = 20000) -> float:
    """Chance test that keeps every tour's own level: the twists of a tour's half turns are dealt out again among its own half turns."""
    rng = np.random.default_rng(20261231)
    by = [[r for r in S if r["tour"] == t] for t in sorted({r["tour"] for r in S})]
    p = [np.array([r["pairs"] for r in g], float) - np.mean([r["pairs"] for r in g]) for g in by]
    w = [np.array([r["twist"] ** 2 for r in g]) for g in by]
    seen = sum(float(a @ b) for a, b in zip(p, w))
    return round((1 + sum(sum(float(a @ rng.permutation(b)) for a, b in zip(p, w)) >= seen for _ in range(n))) / (n + 1), 4)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    R = rows(a.data)
    out = {"sources": {f.name: hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in sorted(a.data.glob("*.json"))}, "turns": len(R)}
    for name, pick in (("all three sets", ("PR3", "AIM3", "PR4")), ("aimed tours only", ("AIM3", "PR4"))):
        S = [r for r in R if r["set"] in pick]
        out[name] = {"by pairs": table(f"{name}, by handoff pairs before the turn", S, "pairs", ((0, 1), (2, 3), (4, 5), (6, 7), (8, 12))), "by turns": table(f"{name}, by turns before the turn", S, "turns", tuple((i, i) for i in range(6))),
                     "slope by pairs": lot(S, "pairs"), "slope by turns, without the first": lot([r for r in S if r["turns"] > 0], "turns")}
        print("  slope by pairs:", out[name]["slope by pairs"], "| by turns, without the first turn:", out[name]["slope by turns, without the first"])
    out["late half turns"] = late(R)
    comp = [json.loads(f.read_text(encoding="utf-8")) for d in ("batch", "dev", "pilot_r2", "pilot_r3", "pilot_r4", "pilot_d10") for f in (E / "D28_g4_planner/results/compiled" / d).glob("seq_*.json")]
    know = C.learnt([p for p in comp if p.get("fail") is None and p.get("ops")])
    scale = float(np.mean([r["miss"] ** 2 for r in R if r["half"]]) / np.mean([r["model"] for r in R if r["half"]]))
    print(f"\nseen against its own numbers, half turns: factor {scale:.2f}")
    out["factor, half turns"] = round(scale, 3)
    for n in (880020, 880021):
        s = spread(C.rebuilt(json.loads((a.data / f"spec_{n}.json").read_text(encoding="utf-8"))["steps"], know), scale)
        h = [round(x["miss2"], 2) for x in s if x["half"]]
        out[f"long plan {n}, expected miss2 at its half turns"] = h
        print(f"long plan {n}: expected mean square miss before its half turns, in order: {h}")
    if a.out:
        a.out.write_text(json.dumps({**out, "rows": R}, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
