"""D62, aiming (P-243, page DESIGN_AIM_V2.md): the angle table, made before any run (DEVELOPMENT; UNSCORED; 2026-12-24). No MuJoCo.

  python -B aim_table.py make --root ROOT        writes aim_table.json and prints its SHA-256
  python -B aim_table.py check --root ROOT       makes it again and compares it byte by byte

Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot;
it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

Read are: the RECORDS of D10 and PR2 (one-layer tours) for the fixed numbers; for the tours of the test only their PLANS, never their records.
Everything is written anew here in room axes (x towards arm B, z up), not taken from the reviewer's scripts; a test compares both. "Crookedness" c: how far the cube is turned from its straight place in arm A's hand, as a
turning vector in the hand's axes (x across the pads, y the pads' normal, z the approach), degrees.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TABLE = HERE / "aim_table.json"
LEARN = {"D10": "pilot_d10", "PR2": "pilot_r2"}                                   # the only records that are opened
TEST = "pilot_r3"
AIMED = {"trial": [("s28171", "t2")], "step1": [("s28164", "t2"), ("s28164", "t6"), ("s28163", "t4"), ("s28163", "t8")]}
LIMIT = 1.0                                                                       # degrees
CUBE_AT_START = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)                # the cube's axes in the room at the start of every tour (D28 planner)
ACROSS = np.diag([1.0, 1.0, 0.0])                                                 # the approach axis is left out
SIDES = ("+x", "+y", "-y")
Q24 = [np.array(m) for m in (np.array([[s[i] * (p[i] == j) for j in range(3)] for i in range(3)], float) for p in itertools.permutations(range(3)) for s in itertools.product((1, -1), repeat=3)) if np.linalg.det(m) > 0]


def vec(R) -> np.ndarray:
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    n = np.linalg.norm(w)
    return np.degrees(np.arctan2(n, (np.trace(R) - 1) / 2)) * w / max(n, 1e-15)


def straight(R) -> np.ndarray:
    return max(Q24, key=lambda q: np.trace(R @ q.T))


def crooked(R) -> np.ndarray:
    return vec(R @ straight(R).T)


def hands(ops: list, start: np.ndarray) -> list:
    """Per operation of a plan: arm A's planned hand axes in the room before and after it. From the plan alone, except for ``start`` (the same in every tour)."""
    W, out = start, []
    for o in ops:
        new = W
        if o["op"] == "a_receive":
            new = np.round(np.array(o["plan"]["chosen"]["R_grasp"], float))
        elif o["op"] == "carry":
            new = np.round(np.array(o["plan"]["Qc"], float)) @ W
        out.append((W, new))
        W = new
    return out


def grasp(o: dict) -> str:
    return o["A_gid"].split(":", 1)[1]


def direction(W) -> str:
    return "".join("+-"[int(v.sum() < 0)] + "xyz"[int(np.argmax(np.abs(v)))] for v in (W[:, 2], W[:, 1]))


def plan_of(root: Path, folder: str, seed: int) -> dict:
    return json.loads((root / f"experiments/D28_g4_planner/results/compiled/{folder}/seq_{500000 + seed}.json").read_bytes())


def learn(root: Path) -> dict:
    """The fixed numbers, from the one-layer tours of D10 and PR2."""
    pairs, turns, carries, starts, files = [], [], [], [], []
    for name, folder in LEARN.items():
        for f in sorted((root / "experiments/E9_scored_g4" / folder / "run/results" / name).glob("s*.json")):
            rec = json.loads(f.read_bytes())
            if rec["hold"] != "c1":
                continue
            files.append([f"{name}/{f.name}", hashlib.sha256(f.read_bytes()).hexdigest()])
            pe, ops = rec["phase_end_core_pose"], plan_of(root, folder, rec["seed"])["ops"]
            A = lambda p: np.array(pe[p]["A"]["R"], float)  # noqa: E731,B023
            starts.append(CUBE_AT_START @ straight(A("H0")).T)
            H = hands(ops, starts[-1])
            k = n_carry = 0
            seen, before = set(), None
            for i, o in enumerate(ops):
                W, W1 = H[i]
                if o["op"] == "b_receive":
                    k += 1
                    if f"H6_{k}" not in pe:
                        break
                    before = (grasp(o), W @ crooked(A(f"Z_{k}")))                       # in the room: the cube does not turn there while it is handed over
                elif o["op"] == "a_receive":
                    k += 1
                    if f"R6_{k}" not in pe:
                        break
                    if before is not None and ops[i - 1]["op"] == "b_receive":
                        pairs.append((f"{before[0]} > {grasp(o)}", before[1], W1 @ crooked(A(f"R6_{k}"))))
                    before = None
                elif o["op"] == "carry":
                    n_carry += 1
                    s = "" if n_carry == 1 else f"#{n_carry}"
                    if f"C2_carry{s}" not in pe or np.linalg.norm(pe[f"C2_carry{s}"]["A"]["p_mm"]) > 500:
                        break
                    carries.append((f"{direction(W)} > {direction(W1)}", crooked(A(f"C2_carry{s}")) - crooked(A(f"C1_park{s}"))))
                else:
                    t = f"t{k}"
                    while t in seen:
                        t += "+"
                    seen.add(t)
                    if f"TURN_{t}" not in pe or t not in rec["turn_logs"]:
                        break
                    turns.append({"side": o["side"], "half": o["move"].endswith("2"), "W": W, "c": crooked(A(f"TA_{t}")), "w": vec(A(f"TURN_{t}") @ A(f"TA_{t}").T)})
    start = starts[0]
    assert all(np.array_equal(s, start) for s in starts), "arm A does not start in the same direction everywhere"
    kinds = sorted({p[0] for p in pairs})
    kept, added = np.zeros(3), {q: np.zeros(3) for q in kinds}
    for a in range(3):                                                                      # after = kept x before + a fixed amount per kind of pair, each room axis for itself
        X = np.array([[p[1][a], *[float(p[0] == q) for q in kinds]] for p in pairs])
        b = np.linalg.lstsq(X, np.array([p[2][a] for p in pairs]), rcond=None)[0]
        kept[a] = b[0]
        for q, v in zip(kinds, b[1:]):
            added[q][a] = v

    def twist(half: bool) -> dict:
        """twist = slope x crookedness + a fixed push per side, only across the approach."""
        X, Y = [], []
        for t in (t for t in turns if t["half"] == half):
            c, w = t["W"] @ ACROSS @ t["c"], t["W"] @ ACROSS @ t["w"]
            for a in range(3):
                if abs(t["W"][a, 2]) < 0.5:
                    X.append([c[a], *[float(t["side"] == s and a == q) for s in SIDES for q in range(3)]])
                    Y.append(w[a])
        b = np.linalg.lstsq(np.array(X), np.array(Y), rcond=None)[0]
        return {"slope": float(b[0]), "push": {s: b[1 + 3 * i:4 + 3 * i].tolist() for i, s in enumerate(SIDES)}, "turns": sum(t["half"] == half for t in turns)}
    g = {}
    for q, v in carries:
        g.setdefault(q, []).append(v)
    return {"start_direction_of_the_hand": start.tolist(), "kept_through_a_pair": kept.tolist(), "added_by_a_pair": {q: v.tolist() for q, v in added.items()}, "added_by_a_carry": {q: np.mean(v, 0).tolist() for q, v in sorted(g.items()) if len(v) >= 3},
            "half_turn": twist(True), "quarter_turn": twist(False), "pairs": len(pairs), "carries": len(carries), "learnt_from": files}


def reckon(ops: list, N: dict) -> dict:
    """tag -> what a plan's half turn asks for: {"receive": number of A's last receive, "hand": turn of A's hand there, in the hand's own axes, "without_limit"}. Nothing but the plan and the fixed numbers."""
    kept, c, k, last, out, seen, before = np.array(N["kept_through_a_pair"]), np.zeros(3), 0, None, {}, set(), None
    for (W, W1), o in zip(hands(ops, np.array(N["start_direction_of_the_hand"])), ops):
        if o["op"] == "b_receive":
            k, before = k + 1, (grasp(o), W @ c)
        elif o["op"] == "a_receive":
            k += 1
            c = W1.T @ (kept * before[1] + np.array(N["added_by_a_pair"].get(f"{before[0]} > {grasp(o)}", [0, 0, 0])))
            last = {"receive": k, "op": ops.index(o)}
        elif o["op"] == "carry":
            c = c + np.array(N["added_by_a_carry"].get(f"{direction(W)} > {direction(W1)}", [0, 0, 0]))
            last = None if last is None else {**last, "carry_after": True}
        else:
            t = f"t{k}"
            while t in seen:
                t += "+"
            seen.add(t)
            F = N["half_turn" if o["move"].endswith("2") else "quarter_turn"]
            push = ACROSS @ W.T @ np.array(F["push"][o["side"]])
            if o["move"].endswith("2") and last is not None:
                more = -push / F["slope"] - ACROSS @ c                                    # by how much the cube should lie more crooked, so that slope x c + push = 0
                size = np.linalg.norm(more)
                out[t] = {**last, "move": o["move"], "side": o["side"], "hand": -more * min(1.0, LIMIT / max(size, 1e-12)), "without_limit": float(size), "expected_before": c.copy()}
            c = c + F["slope"] * (ACROSS @ c) + push
    return out


def make(root: Path) -> dict:
    N, rows = learn(root), []
    for step, L in AIMED.items():
        for tour, tag in L:
            P = plan_of(root, TEST, int(tour[1:]))
            r = reckon(P["ops"], N)[tag]
            if r.get("carry_after"):
                raise ValueError(f"{tour} {tag}: a carry lies between the receive and the turn; the page does not cover that")
            rows.append({"step": step, "tour": tour, "tag": tag, "move": r["move"], "side": r["side"], "receive": r["receive"], "hand_deg": [round(float(x), 4) for x in r["hand"]], "without_limit_deg": round(r["without_limit"], 4),
                         "plan_sha256": hashlib.sha256((root / f"experiments/D28_g4_planner/results/compiled/{TEST}/seq_{500000 + int(tour[1:])}.json").read_bytes()).hexdigest()})
    return {"what": "Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to "
                    "make the twist during a half turn smaller, it does not make the cube lie straighter.",
            "row": "P-243", "page": "DESIGN_AIM_V2.md", "axes": "hand_deg: turn of arm A's hand at the receive, in the hand's own axes: across the pads, pads' normal, approach", "limit_deg": LIMIT, "rows": rows, "fixed_numbers": N}


def as_bytes(table: dict) -> bytes:
    def tidy(x):
        return round(x, 9) + 0.0 if isinstance(x, float) else {k: tidy(v) for k, v in x.items()} if isinstance(x, dict) else [tidy(v) for v in x] if isinstance(x, list) else x
    return (json.dumps(tidy(table), indent=1) + "\n").encode()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["make", "check"])
    ap.add_argument("--root", type=Path, required=True)
    a = ap.parse_args()
    data = as_bytes(make(a.root))
    if a.what == "make":
        TABLE.write_bytes(data)
    elif TABLE.read_bytes() != data:
        print("NOT THE SAME")
        return 1
    print(hashlib.sha256(data).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
