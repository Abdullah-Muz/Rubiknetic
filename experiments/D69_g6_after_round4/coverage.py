"""Which receives of arm A does the angle table cover, and where does it say nothing? Six-turn plans and the two long made-up plans (UNSCORED; offline; reads plans only, no MuJoCo, planner or compiler).

  python -B coverage.py --long FOLDER    FOLDER holds spec_880020.json and spec_880021.json (branch g6-offline-tools, experiments/D49_g6_offline/s0_dryrun/specs)

The robot's own rule is used as it is (experiments/D28_g4_planner/aim.py). The long plans are not compiled: their operations are rebuilt from the planner's steps. The name of a grasp gives the hand's direction in the room but for a half turn about its approach; that choice is the compiler's and is
taken from what it did most often before the same carry. How right this is, is counted on every compiled plan: which receives are aimed, and by how much."""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
D28 = HERE.parent / "D28_g4_planner"
sys.path.insert(0, str(D28))
import aim as AM  # noqa: E402


def next_carry(items: list, i: int, is_receive, carry_to) -> str | None:
    """Where arm A carries the cube before it receives again: the compiler turns its hand accordingly."""
    for q in items[i + 1:]:
        if is_receive(q):
            return None
        if carry_to(q):
            return carry_to(q)
    return None


def learnt(plans: list) -> tuple[dict, dict]:
    """({(A's grasp, next carry): hand axes}, {(hand direction, target grasp): turn of the carry}), each as chosen most often."""
    hand, carry = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for p in plans:
        W = np.array(AM.numbers()["start_direction_of_the_hand"])
        for i, ((W, _), o) in enumerate(zip(AM._hands(p["ops"], W), p["ops"])):
            if o["op"] == "a_receive":
                to = next_carry(p["ops"], i, lambda q: q["op"] == "a_receive", lambda q: q["op"] == "carry" and q["A_gid"])
                hand[(o["A_gid"], to)][json.dumps((np.round(np.array(o["plan"]["chosen"]["R_grasp"], float)) + 0.0).tolist())] += 1
            elif o["op"] == "carry":
                carry[(AM._direction(W), o["A_gid"])][json.dumps((np.round(np.array(o["plan"]["Qc"], float)) + 0.0).tolist())] += 1
    best = lambda d: {k: json.loads(c.most_common(1)[0][0]) for k, c in d.items()}  # noqa: E731
    return best(hand), best(carry)


def rebuilt(steps: list, know: tuple) -> list:
    """The planner's steps as operations with the fields that ``aim.angles`` reads."""
    hand, carry = know
    ops, W = [], np.array(AM.numbers()["start_direction_of_the_hand"])
    to_A = lambda s: s["kind"] == "handoff" and s["edge"][1] == "B"  # noqa: E731
    for i, s in enumerate(steps):
        e = s["edge"]
        if to_A(s):
            to = next_carry(steps, i, to_A, lambda q: q["kind"] == "reorient" and q["edge"][3])
            W = np.array(hand[(e[4], to)] if (e[4], to) in hand else next(v for (g, _), v in hand.items() if g == e[4]))
            ops.append({"op": "a_receive", "A_gid": e[4], "B_gid": e[2], "plan": {"chosen": {"R_grasp": W.tolist()}}})
        elif s["kind"] == "handoff":
            ops.append({"op": "b_receive", "A_gid": e[2], "B_gid": e[4], "plan": {}})
        elif s["kind"] == "reorient":
            Q = np.array(carry[(AM._direction(W), e[3])])
            W = Q @ W
            ops.append({"op": "carry", "A_gid": e[3], "plan": {"Qc": Q.tolist()}})
        else:
            ops.append({"op": "turn", "move": s["move"], "side": s["face_dir"], "plan": {}})
    return ops


def walk(ops: list) -> list:
    """One row for each turn: number of handoff pairs before it, kind, side, whether it is aimed, and what the table did not know on the way of the cube since the start."""
    N = AM.numbers()
    aimed, _ = AM.angles(ops)
    W, rows, k, pairs, before, unknown_now, unknown_ever = np.array(N["start_direction_of_the_hand"]), [], 0, 0, None, [], 0
    for i, ((W, W1), o) in enumerate(zip(AM._hands(ops, W), ops)):
        if o["op"] == "b_receive":
            k, before = k + 1, AM._grasp(o)
        elif o["op"] == "a_receive":
            k, pairs = k + 1, pairs + 1
            name = f"{before} > {AM._grasp(o)}"
            unknown_now = [] if name in N["added_by_a_pair"] else [name]                     # what came before is kept only in part (kept_through_a_pair)
        elif o["op"] == "carry":
            name = f"{AM._direction(W)} > {AM._direction(W1)}"
            if name not in N["added_by_a_carry"]:
                unknown_now = [*unknown_now, "carry " + name]
        else:
            half = o["move"].endswith("2")
            push = o["side"] in N["half_turn" if half else "quarter_turn"]["push"]
            rows.append({"op": i, "k": k, "pairs": pairs, "half": half, "side": o["side"], "move": o["move"], "aimed": k in aimed and ops[i - 1]["op"] == "a_receive", "angle": aimed.get(k) if half else None,
                         "side_known": push, "unknown": list(unknown_now)})
            unknown_ever += bool(unknown_now)
    return rows


def summary(name: str, plans: dict) -> dict:
    turns = [r for ops in plans.values() for r in walk(ops)]
    halves = [r for r in turns if r["half"]]
    kinds = collections.Counter(o["op"] for ops in plans.values() for o in ops)
    size = [float(np.linalg.norm(r["angle"])) for r in halves if r["aimed"]]
    silent = collections.Counter(u for r in halves for u in r["unknown"])
    out = {"plans": len(plans), "operations": dict(kinds), "turns": len(turns), "half_turns": len(halves), "half_turns_aimed": sum(r["aimed"] for r in halves), "half_turns_not_aimed": [f"{r['move']} after a carry or turn" for r in halves if not r["aimed"]][:12],
           "half_turn_sides": dict(collections.Counter(r["side"] for r in halves)), "sides_without_a_number": sum(not r["side_known"] for r in turns), "half_turns_with_an_unknown_pair_or_carry_just_before": sum(bool(r["unknown"]) for r in halves),
           "unknown": dict(silent), "angle_deg_mean_and_largest": [round(float(np.mean(size)), 2), round(max(size), 2)] if size else None, "angles_at_the_limit_of_1_deg": sum(s > 0.999 for s in size),
           "largest_number_of_pairs_before_a_turn": max(r["pairs"] for r in turns)}
    print(f"\n{name}\n" + "\n".join(f"  {k}: {v}" for k, v in out.items()))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--long", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    comp = {}
    for f in sorted((D28 / "results/compiled").glob("*/seq_*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        if p.get("fail") is None and p.get("ops") and all(o.get("side") in (None, "+x", "+y", "-y") for o in p["ops"]):
            comp[f"{f.parent.name}/{f.stem}"] = p
    know = learnt(list(comp.values()))
    seen = collections.Counter()
    for p in comp.values():
        x, y = AM.angles(p["ops"])[0], AM.angles(rebuilt(p["steps"], know))[0]
        seen["same receives"] += set(x) == set(y)
        seen["same receives and angles"] += x == y
        seen["same receives and sizes of the angles"] += set(x) == set(y) and all(abs(np.linalg.norm(x[k]) - np.linalg.norm(y[k])) < 0.002 for k in x)
    print(f"{len(comp)} compiled plans, rebuilt from the planner's steps: {dict(seen)}")
    long = {n: rebuilt(json.loads((a.long / f"spec_{n}.json").read_text(encoding="utf-8"))["steps"], know) for n in (880020, 880021)}
    out = {"compiled_plans": len(comp), "rebuilding": dict(seen)}
    for name, pick in (("PR2, PR3, PR4 (six turns)", ("pilot_r2/", "pilot_r3/", "pilot_r4/")), ("PR4 alone", ("pilot_r4/",)), ("all compiled plans", ("",))):
        out[name] = summary(name, {k: p["ops"] for k, p in comp.items() if k.startswith(pick)})
    for n, ops in long.items():
        out[f"long plan {n}"] = summary(f"long plan {n}", {n: ops})
        out[f"long plan {n}"]["rows"] = walk(ops)
    if a.out:
        a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
