"""D62: which recorded one-layer turns can tell "the crooked cube is the main cause" from "the turn itself is"? (UNSCORED; before any run; 2026-12-24)

  python -B choose_turns.py ROOT        prints JSON: candidates, predictions, wrong-answer chances, grip force before the turn. Records only read; no MuJoCo.

Predictions for a cube set straight:  crooked cube = main cause -> what the line "size against crookedness" gives at zero crookedness (half turns 0.59, quarter turns 0.27);
the turn itself -> either the recorded value stays, or (the value was picked for being large) it falls back to the mean of its kind. For the mirrored cube, equally crooked:
crooked cube = main cause -> the recorded value stays; the turn itself -> the same as for the straight cube.
Scatter of one result (``ASSUMPTION``): that of the records around the line, 0.50 for half and 0.29 for quarter turns. Two copies of one moment share much, so this is cautious.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "D61_g6_long_plans"))
import core_rotation_study as C  # noqa: E402
from straight_cube_rule import reading  # noqa: E402

FOLDER = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3"}
T = lambda *k: [tuple(x.split()) for x in k]  # noqa: E731
SETS = {"C5's own turn alone": T("PR2 s28154 t4"), "one: s28156 t4": T("PR2 s28156 t4"), "one: s28156 t2": T("PR2 s28156 t2"), "two: s28156 t2 t4": T("PR2 s28156 t2", "PR2 s28156 t4"),
        "two: s28156 t2, s28152 t8": T("PR2 s28156 t2", "PR2 s28152 t8"), "CHOSEN three: s28156 t2 t4, s28152 t8": T("PR2 s28156 t2", "PR2 s28156 t4", "PR2 s28152 t8"),
        "three: s28156 t2 t4 t10": T("PR2 s28156 t2", "PR2 s28156 t4", "PR2 s28156 t10"), "reserve in for t4": T("PR2 s28156 t2", "PR2 s28156 t10", "PR2 s28152 t8"),
        "four: all of these": T("PR2 s28156 t2", "PR2 s28156 t4", "PR2 s28156 t10", "PR2 s28152 t8"), "three half turns, three rounds": T("PR2 s28156 t4", "D10 s28145 t12", "PR3 s28169 t18")}


def main() -> None:
    root = Path(sys.argv[1])
    c1 = [r for r in C.turns(root) if r["hold"] == "c1"]
    line = {}
    for half in (True, False):
        R = [r for r in c1 if (r["q"] == 2) == half]
        X, y = np.array([[1.0, np.linalg.norm(r["in_A"])] for r in R]), np.array([r["rot"] for r in R])
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        line[half] = {"at zero": float(b[0]), "per degree": float(b[1]), "scatter": float(np.std(y - X @ b, ddof=2)), "mean": float(y.mean())}
    recs = {}
    for r in c1:
        k = (r["set"], r["tour"])
        if k not in recs:
            base = root / f"experiments/E9_scored_g4/{FOLDER[k[0]]}/run/results/{k[0]}/{k[1]}"
            with np.load(f"{base}.trace.npz") as z:
                recs[k] = json.loads(Path(f"{base}.json").read_bytes()), z["tr"][:, [0, 3, 4]]
        rec, tr = recs[k]
        pe = rec["phase_end_core_pose"]
        names = list(pe)
        r["from"], r["to"] = pe[names[names.index(f"TA_{r['tag']}") - 1]]["t"], pe[f"TURN_{r['tag']}"]["t"]
        t1 = pe[f"TA_{r['tag']}"]["t"]
        r["wait"] = t1 - r["from"]
        w = tr[(tr[:, 0] > t1 - 0.2) & (tr[:, 0] <= t1), 1:]
        r["grip"], r["crooked"] = w.mean(0), float(np.linalg.norm(r["in_A"]))
        r["pen"] = rec["phases"][f"TA_{r['tag']}"]["pen_pad"]
    row = lambda r: {"turn": f"{r['set']} {r['tour']} {r['tag']}", "move": r["move"], "side": r["side"], "twist": round(r["rot"], 2), "crooked": round(r["crooked"], 2), "about_pad_normal": round(float(r["in_A"][1]), 2),  # noqa: E731
                     "straight_if_crooked_is_the_cause": round(line[r["q"] == 2]["at zero"], 2), "line_says_straightening_removes": round(line[r["q"] == 2]["per degree"] * r["crooked"], 2),
                     "straight_if_the_turn_is": [round(line[r["q"] == 2]["mean"], 2), round(r["rot"], 2)],
                     "simulated_s": round(r["to"]), "edit_to_turn_s": round(r["wait"], 1), "pad_force_N": r["grip"].round(1).tolist(), "pads_pressed_in_mm": round(r["pen"], 2)}
    big = sorted([r for r in c1 if r["rot"] > 1.2 and r["crooked"] > 0.7], key=lambda r: -r["rot"])
    small = sorted([r for r in c1 if r["rot"] < 0.45 and r["crooked"] > 0.8], key=lambda r: r["to"])
    rng, power = np.random.default_rng(62), {}
    by = {(r["set"], r["tour"], r["tag"]): r for r in c1}
    for name, keys in SETS.items():
        R3 = [by[k] for k in keys]
        s = np.array([line[r["q"] == 2]["scatter"] for r in R3])
        cases = {"crooked cube is the main cause": ([line[r["q"] == 2]["at zero"] for r in R3], [r["rot"] for r in R3]),
                 "the turn itself, value stays": ([r["rot"] for r in R3],) * 2, "the turn itself, value falls back to its mean": ([line[r["q"] == 2]["mean"] for r in R3],) * 2,
                 "crookedness only as strong as on average": ([line[r["q"] == 2]["at zero"] for r in R3], [line[r["q"] == 2]["at zero"] + line[r["q"] == 2]["per degree"] * r["crooked"] for r in R3])}
        power[name] = {}
        for c, (a, m) in cases.items():
            x = np.maximum(0, np.array(a) + s * rng.normal(size=(20000, len(R3)))).mean(1)
            y = np.maximum(0, np.array(m) + s * rng.normal(size=(20000, len(R3)))).mean(1)
            got = [reading(u, v) for u, v in zip(x, y)]
            power[name][c] = {k: round(got.count(k) / len(got), 3) for k in "ABC"}
    G = np.array([r["grip"].sum() for r in c1])
    print(json.dumps({"line_c1": {("half" if k else "quarter"): {a: round(b, 2) for a, b in v.items()} for k, v in line.items()}, "C5_own_turn": row(by[("PR2", "s28154", "t4")]), "large_and_crooked": [row(r) for r in big], "small_and_crooked": [row(r) for r in small],
                      "readings_A_B_C": power, "force_of_both_pads_before_the_turn_N": {"mean": round(float(G.mean()), 2), "sd": round(float(G.std(ddof=1)), 2), "min": round(float(G.min()), 2), "max": round(float(G.max()), 2)},
                      "pads_pressed_in_before_the_turn_mm": {"min": round(min(r["pen"] for r in c1), 2), "max": round(max(r["pen"] for r in c1), 2)}}, indent=1))


if __name__ == "__main__":
    main()
