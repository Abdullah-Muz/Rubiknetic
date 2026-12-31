"""D62, after aiming step 2 (P-256, P-257): every one-layer half turn of D10, PR2 and PR3 and the 13 aimed branches in one small table (DEVELOPMENT; UNSCORED; 2026-12-26). No MuJoCo, no simulation.

  python -B aim_data.py --root ROOT --out FOLDER_OF_THE_BRANCHES --write FILE

``gather`` walks through the records exactly as ``aim_table.learn`` does, but keeps the tour of every number, so that a tour can be left out; ``fit`` makes the fixed numbers from any part of them. A test compares both with aim_table.json.
All vectors: degrees, in arm A's hand (across the pads, pads' normal, approach). The aimed branches are seen data since P-256; they cannot confirm a changed version.
"""
from __future__ import annotations

import sys

sys.modules.setdefault("mujoco", None)
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import aim_table as T  # noqa: E402
import numpy as np  # noqa: E402

SETS = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3"}


def gather(root: Path) -> list:
    """One entry per one-layer tour: its operations and what its record gives for the fixed numbers."""
    out = []
    for name, folder in SETS.items():
        for f in sorted((root / "experiments/E9_scored_g4" / folder / "run/results" / name).glob("s*.json")):
            rec = json.loads(f.read_bytes())
            if rec["hold"] != "c1":
                continue
            pe, ops = rec["phase_end_core_pose"], T.plan_of(root, folder, rec["seed"])["ops"]
            A = lambda p: np.array(pe[p]["A"]["R"], float)  # noqa: E731,B023
            start = T.CUBE_AT_START @ T.straight(A("H0")).T
            e = {"set": name, "tour": f.stem, "ops": ops, "start": start, "pairs": [], "carries": [], "turns": [], "t_end": max(v["t"] for v in pe.values()), "wall_s": rec.get("wall_s") or rec.get("wall_time_s"), "stop": rec.get("safe_stop")}
            H = T.hands(ops, start)
            k = n_carry = 0
            seen, before = set(), None
            for i, o in enumerate(ops):
                W, W1 = H[i]
                if o["op"] == "b_receive":
                    k += 1
                    if f"H6_{k}" not in pe:
                        break
                    before = (T.grasp(o), W @ T.crooked(A(f"Z_{k}")))
                elif o["op"] == "a_receive":
                    k += 1
                    if f"R6_{k}" not in pe:
                        break
                    if before is not None and ops[i - 1]["op"] == "b_receive":
                        e["pairs"].append((f"{before[0]} > {T.grasp(o)}", before[1], W1 @ T.crooked(A(f"R6_{k}"))))
                    before = None
                elif o["op"] == "carry":
                    n_carry += 1
                    s = "" if n_carry == 1 else f"#{n_carry}"
                    if f"C2_carry{s}" not in pe or np.linalg.norm(pe[f"C2_carry{s}"]["A"]["p_mm"]) > 500:
                        break
                    e["carries"].append((f"{T.direction(W)} > {T.direction(W1)}", T.crooked(A(f"C2_carry{s}")) - T.crooked(A(f"C1_park{s}"))))
                else:
                    t = f"t{k}"
                    while t in seen:
                        t += "+"
                    seen.add(t)
                    if f"TURN_{t}" not in pe or t not in rec["turn_logs"]:
                        break
                    P = lambda x: pe[x]["t"] if x in pe else None  # noqa: E731,B023
                    e["turns"].append({"tag": t, "side": o["side"], "move": o["move"], "half": o["move"].endswith("2"), "W": W, "c": T.crooked(A(f"TA_{t}")), "w": T.vec(A(f"TURN_{t}") @ A(f"TA_{t}").T), "k": k,
                                       "t_receive": P(f"T1_{k}"), "t_turn_end": P(f"TR_{t}"), "t_next": P(f"H6_{k + 1}")})
            out.append(e)
    return out


def fit(tours: list) -> dict:
    """The fixed numbers of aim_table.learn from these tours only."""
    pairs, carries, turns = ([x for e in tours for x in e[n]] for n in ("pairs", "carries", "turns"))
    kinds = sorted({p[0] for p in pairs})
    kept, added = np.zeros(3), {q: np.zeros(3) for q in kinds}
    for a in range(3):
        X = np.array([[p[1][a], *[float(p[0] == q) for q in kinds]] for p in pairs])
        b = np.linalg.lstsq(X, np.array([p[2][a] for p in pairs]), rcond=None)[0]
        kept[a] = b[0]
        for q, v in zip(kinds, b[1:]):
            added[q][a] = v

    def twist(half: bool) -> dict:
        X, Y = [], []
        for t in (t for t in turns if t["half"] == half):
            c, w = t["W"] @ T.ACROSS @ t["c"], t["W"] @ T.ACROSS @ t["w"]
            for a in range(3):
                if abs(t["W"][a, 2]) < 0.5:
                    X.append([c[a], *[float(t["side"] == s and a == q) for s in T.SIDES for q in range(3)]])
                    Y.append(w[a])
        b = np.linalg.lstsq(np.array(X), np.array(Y), rcond=None)[0]
        return {"slope": float(b[0]), "push": {s: b[1 + 3 * i:4 + 3 * i].tolist() for i, s in enumerate(T.SIDES)}, "turns": sum(t["half"] == half for t in turns)}
    g = {}
    for q, v in carries:
        g.setdefault(q, []).append(v)
    return {"start_direction_of_the_hand": tours[0]["start"].tolist(), "kept_through_a_pair": kept.tolist(), "added_by_a_pair": {q: v.tolist() for q, v in added.items()}, "added_by_a_carry": {q: np.mean(v, 0).tolist() for q, v in sorted(g.items()) if len(v) >= 3},
            "half_turn": twist(True), "quarter_turn": twist(False)}


def goal(N: dict, t: dict) -> np.ndarray:
    """Where the cube should lie before the turn so that it does not twist, by the fixed numbers."""
    F = N["half_turn"]
    return -(T.ACROSS @ t["W"].T @ np.array(F["push"][t["side"]])) / F["slope"]


def rows(tours: list, N: dict) -> list:
    """All half turns with what the fixed numbers ask for."""
    out = []
    for e in tours:
        r = T.reckon(e["ops"], N)
        for t in (t for t in e["turns"] if t["half"]):
            q = r.get(t["tag"])
            out.append({**{k: t[k] for k in ("tag", "side", "move", "c", "w", "k", "t_receive", "t_turn_end", "t_next")}, "set": e["set"], "tour": e["tour"], "W": t["W"], "goal": goal(N, t), "expected": q and q["expected_before"], "hand": q and q["hand"],
                        "without_limit": q and q["without_limit"], "carry_after": bool(q and q.get("carry_after"))})
    return out


def branches(root: Path, out: Path) -> dict:
    """(tour, half turn) -> start and twist with the angle, from the saved branches, through the reading program's own functions."""
    import aim_read as R
    p, got = R.A.plan(), {}
    for n in p["steps"]["step1"] + p["steps"]["step2"]:
        _, old, _, raws, _ = R.inputs(root, out, n)
        for r, _ in raws:
            v = R.turn_values(old, r)
            got[(r["tour"], r["tag"])] = {k: {a: None if b is None else np.asarray(b, float) for a, b in x.items()} for k, x in v.items()}
    return got


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for x in ("--root", "--out", "--write"):
        ap.add_argument(x, type=Path, required=True)
    a = ap.parse_args()
    tours = gather(a.root)
    N, B, L = fit([e for e in tours if e["set"] != "PR3"]), branches(a.root, a.out), []
    for r in rows(tours, N):
        b = B.get((r["tour"], r["tag"]))
        r["aimed"] = b and {"c": b["aimed"]["before"], "w": b["aimed"]["twist"], "next_record": b["record"]["next"], "next": b["aimed"]["next"]}
        L.append(r)
    plain = lambda x: x.round(6).tolist() if isinstance(x, np.ndarray) else {k: plain(v) for k, v in x.items()} if isinstance(x, dict) else [plain(v) for v in x] if isinstance(x, list) else x  # noqa: E731
    a.write.write_text(json.dumps({"what": "half turns of the one-layer tours of D10, PR2, PR3; degrees, arm A's hand axes; expected, goal, hand: by the fixed numbers from D10 and PR2; aimed: the 13 branches of P-243 and P-246 (seen data)",
                                   "tours": [{k: plain(e[k]) for k in ("set", "tour", "t_end", "wall_s")} | {"half": sum(t["half"] for t in e["turns"]), "quarter": sum(not t["half"] for t in e["turns"])} for e in tours], "rows": plain(L)}, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
