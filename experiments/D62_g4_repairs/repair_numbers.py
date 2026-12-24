"""D62: numbers behind the repair draft (DEVELOPMENT; UNSCORED; on paper; 2026-12-24).      python -B repair_numbers.py ROOT

1. split: does a half turn made as two quarter turns twist the cube less, over both parts together? By the tilt rule and by the records.
2. straight: what would be left if the cube lay straight in arm A's grip before every turn (upper bound of repair P)?
3. luck: how often would development tours WITHOUT any improvement meet a given rule?
4. dropping one more window: see ``RELEASE_CHECK_RISK`` / ``ONE_MORE_LOOK_CLAIM`` (not worked out again here).
ROOT: a checkout with the records of D10, PR2 and PR3 (only read). No MuJoCo.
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
from joint_kinematics import about, rotvec  # noqa: E402

HALF, QUARTER = 32, 88                       # the 20 clean scored tours, first draws (CORE_ROTATION_RISK, section 3)
Z = np.array([0, 0, 1.0])


def rayleigh(msq_half: float, msq_quarter: float, n_half: float = HALF, n_quarter: float = QUARTER) -> float:
    p, q = np.exp(-C.LIMIT ** 2 / msq_half), np.exp(-C.LIMIT ** 2 / msq_quarter)
    return float(1 - (1 - p) ** n_half * (1 - q) ** n_quarter)


def roll(cube: np.ndarray, angle: float, share, steps: int = 180) -> np.ndarray:
    """The held cube while arm B rolls about z by ``angle`` degrees; ``share`` = how far the grip gives way about its two axes."""
    for _ in range(steps):
        a = np.radians(angle) / steps
        v = rotvec(about(Z, a) @ about(cube @ Z, -a)) * np.array([*share, 1.0])
        n = np.linalg.norm(v)
        cube = about(v / n, n) @ cube if n > 1e-15 else cube
    return cube


def between(a, b) -> float:
    return float(np.degrees(np.linalg.norm(rotvec(b @ a.T))))


def split(c1: list) -> dict:
    rule = {}
    for share in ((1.0, 1.0), (0.6, 0.6), (0.3, 0.6)):
        for name, axis in (("x", [1, 0, 0]), ("pad normal", [0, 1, 0])):
            start = about(axis, np.radians(1))
            one, first = roll(start, -180, share), roll(start, -90, share)
            both = roll(first, -90, share)
            rule[f"gives way {share}, 1 degree about {name}"] = {"half turn": round(between(start, one), 2), "first part": round(between(start, first), 2), "second part": round(between(first, both), 2),
                                                               "both together": round(between(start, both), 2)}
    h, q = (np.array([r["rot"] for r in c1 if (r["q"] == 2) == b]) for b in (True, False))
    mh, mq = float((h ** 2).mean()), float((q ** 2).mean())
    rng = np.random.default_rng(886001)
    tours = sorted({(r["set"], r["tour"]) for r in c1})
    ratio = []
    for _ in range(4000):
        pick = [tours[i] for i in rng.integers(0, len(tours), len(tours))]
        hh = [r["rot"] ** 2 for t in pick for r in c1 if (r["set"], r["tour"]) == t and r["q"] == 2]
        qq = [r["rot"] ** 2 for t in pick for r in c1 if (r["set"], r["tour"]) == t and r["q"] != 2]
        ratio.append(np.mean(hh) / np.mean(qq))
    return {"rule_deg": rule, "records_c1": {"mean_square_half": round(mh, 3), "mean_square_quarter": round(mq, 3), "ratio": round(mh / mq, 2), "ratio_95": np.percentile(ratio, [2.5, 97.5]).round(2).tolist()},
            "chance_20_tours_Rayleigh": {"today": round(rayleigh(mh, mq), 2), "each part judged alone": round(rayleigh(mq, mq, 2 * HALF), 2), "both parts together": round(rayleigh(2 * mq, mq), 2)}}


def straight(rows: list, c1: list) -> dict:
    """Two readings of 'the cube lies straight': (a) the fitted share of crookedness and of the cube's part of the tilt is taken away; (b) D57's reading: everything along 'back to straight' goes."""
    def X(r, ax, on):
        a = np.radians(C.ANGLE[r["q"]])
        z = np.array([0, 0, 1.0])
        arms = r["arm_part"] + z
        f = r["forced"] if on else C.forced(arms / np.linalg.norm(arms), z, a)
        return [f[ax], -r["in_A"][ax] * on, *r["unit"][:, ax]]
    beta = [np.linalg.lstsq(np.array([X(r, ax, 1) for r in rows]), np.array([r["seen"][ax] for r in rows]), rcond=None)[0] for ax in (0, 1)]
    out = {}
    for name, sel in (("half", True), ("quarter", False)):
        R = [r for r in c1 if (r["q"] == 2) == sel]
        a, b = [], []
        for r in R:
            v = r["seen"].copy()
            for ax in (0, 1):
                v[ax] += (np.array(X(r, ax, 0)) - np.array(X(r, ax, 1))) @ beta[ax]
            a.append(v @ v)
            u = -r["in_A"] / max(np.linalg.norm(r["in_A"]), 1e-9)
            along = max(0.0, float(r["seen"] @ u))
            b.append(max(0.0, r["rot"] ** 2 - along ** 2))
        out[name] = {"today": round(float(np.mean([r["rot"] ** 2 for r in R])), 3), "fitted rule": round(float(np.mean(a)), 3), "nothing left along 'back to straight'": round(float(np.mean(b)), 3),
                     "largest": [round(max(r["rot"] for r in R), 2), round(float(np.sqrt(max(a))), 2), round(float(np.sqrt(max(b))), 2)]}
    ch = {k: round(rayleigh(out["half"][k], out["quarter"][k]), 2) for k in ("today", "fitted rule", "nothing left along 'back to straight'")}
    return {"mean_square_deg2": out, "chance_20_tours_Rayleigh": ch}


def luck(c1: list) -> dict:
    """Development tours drawn from today's 18 c1 tours (whole tours): share that meets the rule without any improvement; and the same if every value were smaller by a factor."""
    rng = np.random.default_rng(886002)
    tours = [[(r["q"] == 2, r["rot"]) for r in c1 if (r["set"], r["tour"]) == t] for t in sorted({(r["set"], r["tour"]) for r in c1})]
    rules = {"no turn above 1.5": lambda h, q: max(h + q) <= 1.5, "mean square of half turns at most 0.55": lambda h, q: np.mean(np.square(h)) <= 0.55,
             "mean square of half turns at most 0.45": lambda h, q: np.mean(np.square(h)) <= 0.45,
             "both: 1.5 and 0.55": lambda h, q: max(h + q) <= 1.5 and np.mean(np.square(h)) <= 0.55, "give up: mean square at least 0.80": lambda h, q: np.mean(np.square(h)) >= 0.80}
    out = {}
    for n in (6, 12):
        for f in (1.0, 0.85, 0.7, 0.6):
            c = dict.fromkeys(rules, 0)
            for _ in range(4000):
                x = [v for i in rng.integers(0, len(tours), n) for v in tours[i]]
                h, q = [f * r for b, r in x if b], [f * r for b, r in x if not b]
                for k, g in rules.items():
                    c[k] += bool(h) and bool(g(h, q))
            out[f"{n} tours, values x {f}"] = {k: round(v / 4000, 3) for k, v in c.items()}
    return out


def blocks() -> dict:
    """Half turns (by side) in the draws of the development seeds, first draw each, planned with today's 17 steps. Draw = seed + 500000."""
    P, out = C.L.M.LP.FrozenPlanner(), {}
    for name, lo, hi in (("first six", 29875, 29880), ("settings", 29881, 29886), ("second six", 29887, 29892), ("second attempt", 29893, 29898)):
        n = {"half +x": 0, "half +y": 0, "half -y": 0, "turns": 0, "operations": 0}
        for s in range(lo, hi + 1):
            steps = P.plan(C.L.random_scramble(6, s + 500000), C.L.M.RL.START_GRASP)["steps"]
            n["operations"] += len(steps) + 1
            for x in steps:
                if x["kind"] == "turn":
                    n["turns"] += 1
                    if x["edge"][3] == 2:
                        n["half " + x["face_dir"]] += 1
        out[f"{name}, {lo}-{hi}"] = n
    return out


def main() -> None:
    rows = C.turns(Path(sys.argv[1]))
    c1 = [r for r in rows if r["hold"] == "c1"]
    print(json.dumps({"split": split(c1), "straight": straight(rows, c1), "luck": luck(c1), "development_blocks": blocks()}, indent=1))


if __name__ == "__main__":
    main()
