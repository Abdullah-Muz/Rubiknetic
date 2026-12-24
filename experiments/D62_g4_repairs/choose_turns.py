"""D62: turns, predictions and error chances of the straight-cube test, second version (UNSCORED; before any run; 2026-12-24)

  python -B choose_turns.py ROOT        prints JSON. Records only read; no MuJoCo.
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
import straight_cube_rule as Rule  # noqa: E402

FOLDER = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3"}
HALF = ["PR2 s28156 t4", "PR2 s28160 t8", "PR2 s28154 t4", "PR2 s28154 t6"]          # ALL one-layer half turns of PR2 above 1.2 degrees, whatever their crookedness
FAR = ["D10 s28145 t12", "PR3 s28169 t18"]
QUARTER = ["PR2 s28156 t2"]
DRAWS = 1500


def world(T: list, share: float, sigma: float, rng, push_other: float = 0.0) -> dict:
    """One made-up test: the crooked cube makes ``share`` of each recorded twist, a push the rest (``push_other``: a further push at a right angle, in parts of the twist)."""
    fits = []
    for t in T:
        across = np.cross(t, [0, 0, 1.0])
        push = (1 - share) * t + push_other * np.linalg.norm(t) * across / np.linalg.norm(across)
        fits.append(Rule.fit(t, {n: push + x * share * t + sigma * rng.normal(size=3) for n, x in Rule.DOSE.items()}))
    return Rule.together(fits)


def chances(T: list, share: float, sigma: float, seed: int = 62, **k) -> dict:
    rng = np.random.default_rng(seed)
    R = [world(T, share, sigma, rng, **k) for _ in range(DRAWS)]
    got = [r["reading"] for r in R]
    return {"readings_percent": {k: round(100 * got.count(k) / DRAWS, 1) for k in sorted(set(got))}, "half_width_of_the_range": round(float(np.median([(r["range_95"][1] - r["range_95"][0]) / 2 for r in R])), 2),
            "range_holds_the_true_share_percent": round(100 * float(np.mean([r["range_95"][0] <= share <= r["range_95"][1] for r in R])), 1)}


def main() -> None:
    root = Path(sys.argv[1])
    c1 = [r for r in C.turns(root) if r["hold"] == "c1"]
    recs = {}
    for r in c1:
        k = (r["set"], r["tour"])
        if k not in recs:
            recs[k] = json.loads((root / f"experiments/E9_scored_g4/{FOLDER[k[0]]}/run/results/{k[0]}/{k[1]}.json").read_bytes())
        pe = recs[k]["phase_end_core_pose"]
        r["end"], r["name"] = pe[f"TURN_{r['tag']}"]["t"], f"{r['set']} {r['tour']} {r['tag']}"
    by = {r["name"]: r for r in c1}
    v = lambda x: (np.round(x, 2) + 0.0).tolist()  # noqa: E731
    row = lambda r: {"turn": r["name"], "move": r["move"], "side": r["side"], "size": round(r["rot"], 2), "crooked": round(float(np.linalg.norm(r["in_A"])), 2), "simulated_s": round(r["end"]),  # noqa: E731
                     "twist": v(r["seen"]), "straight_if_share_1": [0.0, 0.0, 0.0], "mirrored_if_share_1": v(-r["seen"]), "straight_if_share_half": v(r["seen"] / 2), "mirrored_if_share_half": [0.0, 0.0, 0.0],
                     "straight_and_mirrored_if_share_0": v(r["seen"])}
    scatter = {}
    for half in (True, False):
        R = [r for r in c1 if (r["q"] == 2) == half]
        X, Y = np.array([[1.0, *r["in_A"]] for r in R]), np.array([r["seen"] for r in R])
        e = Y - X @ np.linalg.lstsq(X, Y, rcond=None)[0]
        scatter["half" if half else "quarter"] = float(np.sqrt((e ** 2).sum() / (3 * (len(R) - 4))))
    sets = {"1: s28156 t4": HALF[:1], "2: and s28160 t8": HALF[:2], "3: and s28154 t4": HALF[:3], "4: and s28154 t6 (FINAL)": HALF, "5: and D10 s28145 t12": HALF + FAR[:1], "6: and PR3 s28169 t18": HALF + FAR, "quarter turn s28156 t2 alone": QUARTER}
    out = {"half_turns_above_1.2": [row(r) for r in sorted((r for r in c1 if r["q"] == 2 and r["rot"] > 1.2), key=lambda r: -r["rot"])], "quarter_turn": row(by[QUARTER[0]]),
           "scatter_per_axis_if_every_edit_draws_the_turn_anew": {k: round(x, 2) for k, x in scatter.items()}, "sets": {}, "final": {}}
    for name, keys in sets.items():
        T = [by[k]["seen"] for k in keys]
        out["sets"][name] = {f"scatter {s}": {f"true share {w}": chances(T, w, s) for w in (0.0, 1.0)} for s in (0.1, 0.4)}
    T = [by[k]["seen"] for k in HALF]
    for s in (0.05, 0.1, 0.2, 0.4):
        out["final"][f"scatter {s}"] = {f"true share {w}": chances(T, w, s) for w in (0.0, 0.15, 0.3, 0.4, 0.5, 0.6, 0.7, 0.85, 1.0)}
    out["final"]["share 1 beside an equal push across, scatter 0.1"] = chances(T, 1.0, 0.1, push_other=1.0)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
