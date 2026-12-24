"""D62: turns, predictions and error chances of the straight-cube test, third version (UNSCORED; before any run; 2026-12-24)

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
DRAWS = 1000


def world(T: list, share: float, sigma: float, rng, size_only: float = 0.0, luck: float = 0.0, across: float = 0.0) -> dict:
    """One made-up test. Of each recorded twist the crooked cube makes ``share`` by its direction and ``size_only`` by its size alone, ``luck`` is chance of the pick that no copy keeps, a push makes the rest.
    ``across``: a further push at a right angle (in parts of the twist)."""
    fits = []
    for t in T:
        side = np.cross(t, [0, 0, 1.0])
        push = (1 - share - size_only - luck) * t + across * np.linalg.norm(t) * side / np.linalg.norm(side)
        fits.append(Rule.fit(t, {n: push + (x * share + abs(x) * size_only) * t + sigma * rng.normal(size=3) for n, x in Rule.DOSE.items()}))
    return Rule.together(fits, with_risk=False)


def chances(T: list, sigma: float, share: float = 0.0, seed: int = 62, **k) -> dict:
    rng = np.random.default_rng(seed)
    R = [world(T, share, sigma, rng, **k) for _ in range(DRAWS)]
    got = [r["reading"] for r in R]
    return {**{x: round(100 * got.count(x) / DRAWS, 1) for x in "ABC"}, "disagree": round(100 * sum("disagree" in r["in_words"] for r in R) / DRAWS, 1),
            "half_width": round(float(np.median([(r["range_95"][1] - r["range_95"][0]) / 2 for r in R])), 2)}


def weibull(x: np.ndarray) -> tuple:
    from scipy import optimize
    c = optimize.brentq(lambda c: (x ** c * np.log(x)).sum() / (x ** c).sum() - 1 / c - np.log(x).mean(), 0.2, 20)
    return round(float(c), 3), round(float((x ** c).mean() ** (1 / c)), 3)


def constants(c1: list) -> dict:
    """What ``straight_cube_rule.risk`` uses, from the records and D61's count of the scored turns."""
    x = {k: np.array([r["rot"] for r in c1 if (r["q"] == 2) == (k == "half")]) for k in ("half", "quarter")}
    study = json.loads((Path(__file__).resolve().parents[1] / "D61_g6_long_plans/results/core_rotation_study_2026-12-24.json").read_bytes())
    planned = next(v["20 clean scored tours"]["turns"] for v in (study, *[w for w in study.values() if isinstance(w, dict)]) if "20 clean scored tours" in v)
    return {"TURNS": {k: round(sum(n for name, n in planned.items() if name.startswith(k))) for k in x}, "MEAN_SQUARE": {k: round(float((v ** 2).mean()), 3) for k, v in x.items()}, "WEIBULL": {k: weibull(v) for k, v in x.items()}}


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
           "scatter_per_axis_if_every_edit_draws_the_turn_anew": {k: round(x, 2) for k, x in scatter.items()}, "constants": constants(c1),
           "scored_risk_by_share": {str(x): Rule.risk(x) for x in (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.50, 0.70, 1.0)}, "sets": {}, "final": {}}
    for name, keys in sets.items():
        T = [by[k]["seen"] for k in keys]
        out["sets"][name] = {f"scatter {s}": {f"share {w}": chances(T, s, w) for w in (0.0, 0.3, 0.5)} for s in (0.1, 0.4)}
    T = [by[k]["seen"] for k in HALF]
    for s in (0.05, 0.1, 0.2, 0.4):
        f = {f"share {w}": chances(T, s, w) for w in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.50, 1.0)}
        f |= {f"by size only {m}": chances(T, s, size_only=m) for m in (0.15, 0.3, 1.0)}
        f |= {"share 0, 0.4 chance of the pick": chances(T, s, luck=0.4), "share 0.3, 0.4 chance of the pick": chances(T, s, 0.3, luck=0.4), "share 1 beside an equal push across": chances(T, s, 1.0, across=1.0)}
        out["final"][f"scatter {s}"] = f
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
