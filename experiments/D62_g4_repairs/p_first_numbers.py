"""D62: numbers for the second design draft: what pressing (P) can reach, and a paired go-on rule (DEVELOPMENT; UNSCORED; on paper; 2026-12-24).

  python -B p_first_numbers.py ROOT        prints JSON; ROOT: a checkout with the records of D10, PR2 and PR3 (only read). No MuJoCo.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repair_numbers as N  # noqa: E402
from straight_cube_rule import risk  # noqa: E402

C = N.C
ACROSS, NORMAL = 0, 1                        # arm A's axes: x lies across its pads, y is the pads' normal (z, the approach, hardly matters for the tilt)
REACHED = {"+x": (NORMAL,), "+y": (ACROSS, NORMAL), "-y": (ACROSS, NORMAL)}        # which of the two P straightens: B presses along its own pads' direction, and cannot turn the cube about that one
ENOUGH, DRAWS = 0.25, 2000


def reach(rows: list, c1: list) -> dict:
    """Mean square of the twist if the cube is made straight about all axes, or only about those P reaches; by the fitted rule of repair_numbers.straight."""
    def terms(r, axis, gone):
        """[tilt term, crookedness term, constants] about ``axis`` if the crookedness about the axes in ``gone`` is taken away."""
        w = r["in_A"].copy()
        for a in gone:
            w[a] = 0.0
        n = np.radians(np.linalg.norm(w))
        cube = C.about(np.radians(w) / n, n) @ np.array([0, 0, 1.0]) if n > 1e-9 else np.array([0, 0, 1.0])
        arms = r["arm_part"] + np.array([0, 0, 1.0])
        f = r["forced"] if not gone else C.forced(arms / np.linalg.norm(arms), cube, np.radians(C.ANGLE[r["q"]]))
        return np.array([f[axis], -w[axis], *r["unit"][:, axis]])
    beta = [np.linalg.lstsq(np.array([terms(r, ax, ()) for r in rows]), np.array([r["seen"][ax] for r in rows]), rcond=None)[0] for ax in (0, 1)]

    def square(r, gone):
        v = r["seen"].copy()
        for ax in (0, 1):
            v[ax] += (terms(r, ax, gone) - terms(r, ax, ())) @ beta[ax]
        return float(v @ v)
    out = {}
    for name, half in (("half", True), ("quarter", False)):
        R = [r for r in c1 if (r["q"] == 2) == half]
        out[name] = {"turns": len(R), "today": round(float(np.mean([r["rot"] ** 2 for r in R])), 3), "what P reaches": round(float(np.mean([square(r, REACHED[r["side"]]) for r in R])), 3),
                     "all axes": round(float(np.mean([square(r, (0, 1, 2)) for r in R])), 3)}
        for side in REACHED:
            S = [r for r in R if r["side"] == side]
            out[f"{name}, side {side}"] = {"turns": len(S), "today": round(float(np.mean([r["rot"] ** 2 for r in S])), 2), "what P reaches": round(float(np.mean([square(r, REACHED[side]) for r in S])), 2),
                                           "all axes": round(float(np.mean([square(r, (0, 1, 2)) for r in S])), 2)}
    h = out["half"]
    out["part of the straight cube's gain that P reaches"] = round((h["today"] - h["what P reaches"]) / (h["today"] - h["all axes"]), 2)
    out["chance of a turn above 2.0 in 20 clean tours, Rayleigh"] = {k: round(N.rayleigh(h[k], out["quarter"][k]), 2) for k in ("today", "what P reaches", "all axes")}
    return out


def go_on(pairs: list, rng, resamples: int = 400) -> tuple:
    """``pairs``: per tour a list of (without, with) for its half turns. (estimate, lower, upper) of the part of the mean square that goes away, drawing whole tours."""
    A = np.array([[sum(a * a for a, _ in t), sum(b * b for _, b in t)] for t in pairs])
    est = 1 - A[:, 1].sum() / A[:, 0].sum()
    pick = A[rng.integers(0, len(A), (resamples, len(A)))].sum(1)
    x = 1 - pick[:, 1] / np.maximum(pick[:, 0], 1e-9)
    return float(est), *np.percentile(x, [2.5, 97.5]).tolist()


def verdict(est: float, lo: float, hi: float, largest: float) -> str:
    """The proposed rule: hard stop, go on, give up, or not decided."""
    if largest > 2.0:
        return "stop"
    if est >= ENOUGH and lo > 0:
        return "go on"
    return "give up" if hi < ENOUGH or est <= 0 else "not decided"


def paired(tours: list, share: float, same: float, n: int, seed: int = 886003) -> dict:
    """``n`` tours drawn from the recorded one-layer tours. With P each half turn keeps the part ``same`` of its own twist vector (correlation) and draws the rest anew from all half turns; its mean square is
    smaller by ``share``. The old rule of the first draft (no turn above 1.5, mean square at most 0.55) stands beside it."""
    rng, count, old = np.random.default_rng(seed), dict.fromkeys(("go on", "not decided", "give up", "stop"), 0), 0
    pool = np.array([v for t in tours for v in t])
    for _ in range(DRAWS):
        pairs = []
        for i in rng.integers(0, len(tours), n):
            t = []
            for v in tours[i]:
                other = pool[rng.integers(len(pool))] * rng.choice([-1, 1])
                t.append((float(np.linalg.norm(v)), float(np.sqrt(1 - share) * np.linalg.norm(same * v + np.sqrt(1 - same ** 2) * other))))
            pairs.append(t)
        new = [b for t in pairs for _, b in t]
        count[verdict(*go_on(pairs, rng), max(new))] += 1
        old += max(new) <= 1.5 and np.mean(np.square(new)) <= 0.55
    return {**{k: round(100 * v / DRAWS) for k, v in count.items()}, "rule of the first draft": round(100 * old / DRAWS)}


def main() -> None:
    rows = C.turns(Path(sys.argv[1]))
    c1 = [r for r in rows if r["hold"] == "c1"]
    names = sorted({(r["set"], r["tour"]) for r in c1})
    have = {f"{s} {t}": {x: sum(r["q"] == 2 and r["side"] == x for r in c1 if (r["set"], r["tour"]) == (s, t)) for x in REACHED} for s, t in names}
    vectors = [[r["seen"] for r in c1 if (r["set"], r["tour"]) == k and r["q"] == 2] for k in names if k[0] != "D10"]
    out = {"reach": reach(rows, c1), "half_turns_with_a_record_without_P": have, "half_turns_PR2_PR3": sum(map(len, vectors)),
           "scored_risk_if_P_removes": {str(s): risk(s) for s in (0.0, 0.1, 0.2, 0.25, 0.3, 0.5)}, "rule_percent": {}}
    for n in (10, 15):
        for same in (0.0, 0.5, 0.8):
            for share in (0.0, 0.2, 0.3, 0.5):
                out["rule_percent"][f"{n} tours, own part {same}, P removes {share}"] = paired(vectors, share, same, n)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
