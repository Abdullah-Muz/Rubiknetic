"""D66: the swinging axis. Does the twist of the cube in a turn come from the angle between the cube's own turning axis and arm B's roll axis? (UNSCORED; records only; found after the records had been seen.)

  twist = share x (R(reached swing) - 1) x (crookedness of the cube - axis of the side)        only across the turn axis, degrees, in arm A's hand
Rivals: crookedness alone; the aiming table's rule (a fixed push per side less a slope times the crookedness). Writes results/swing.json.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

import tables as T

HERE = Path(__file__).resolve().parent
P, SIDES, ROOM = np.diag([1.0, 1.0, 0.0]), ("+x", "+y", "-y"), {"+x": (1, 2), "+y": (0, 2), "-y": (0, 2)}
VECTORS = ("c0", "c1", "b0", "b1", "w", "W")
X0 = [0.65, 1.5, 0.8, 0.35, -0.34, 0.1, -0.55, -0.25, 0.25]
STATES = {"half": 0.5, "c5_sq": 0.0, "minus_half": -0.5, "mirror": -1.0}                    # crookedness set by hand in P-233's copies, as a multiple of the recorded one


def rows(hold="c1") -> list:
    R = json.loads((HERE / "results/turns.json").read_bytes())
    return [{**r, **{k: np.array(r[k], float) for k in VECTORS}} for r in R if hold is None or r["hold"] == hold]


def Rz(q: int, half=180.0, quarter=90.0) -> np.ndarray:
    """Turn of the grip about the hand's approach axis: clockwise seen from outside is minus about z."""
    a = -np.sign(q) * np.radians(half if abs(q) == 2 else quarter)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def side_axis(p, side) -> np.ndarray:
    g, i = np.zeros(3), SIDES.index(side)
    g[ROOM[side][0]], g[ROOM[side][1]] = p[3 + 2 * i], p[4 + 2 * i]
    return g


def swing(p, q, side, W, c, free=True) -> np.ndarray:
    return P @ (p[0] * (Rz(q, *((100 * p[1], 100 * p[2]) if free else ())) - np.eye(3)) @ (P @ c - P @ W.T @ side_axis(p, side)))


def fit(R, free=True):
    return least_squares(lambda p: np.concatenate([(r["w"] - swing(p, r["q"], r["side"], r["W"], r["c0"], free))[:2] for r in R]), X0).x


def push_features(r, push=True):
    F = [P @ r["c0"]] + [P @ r["W"].T @ np.eye(3)[a] * (r["side"] == s) for s in SIDES for a in range(3)] * push
    return np.array(F)[:, :2].T


def push_fit(R, push=True):
    return np.linalg.lstsq(np.concatenate([push_features(r, push) for r in R]), np.concatenate([r["w"][:2] for r in R]), rcond=None)[0]


def explained(pairs) -> float:
    e, t = zip(*((((y - p) ** 2).sum(), (y ** 2).sum()) for y, p in pairs))
    return float(1 - sum(e) / sum(t))


def left_out(R, make, tell) -> float:
    """Every tour foretold with numbers from the other tours. Copies of a tour go with the tour."""
    return explained([(r["w"][:2], tell(m, r)[:2]) for t in sorted({r["tour"] for r in R}) for m in [make([r for r in R if r["tour"] != t])] for r in R if r["tour"] == t])


def by_hand(p, R) -> dict:
    """P-233's copies, in which the simulated cube was set by hand before the turn; made before this rule was thought of, and nothing here is fitted on them."""
    raw = subprocess.run(["git", "--no-optional-locks", "-c", "safe.directory=*", "-C", str(T.ROOT), "show", "25e26a93:experiments/D62_g4_repairs/results/straight_cube_reading_2026-12-24.json"], capture_output=True, check=True).stdout
    rec, out, fair, change = {(r["tour"], r["tag"]): r for r in R if r["cell"] == "record"}, {}, {}, {}
    angle = lambda a, b: float(np.degrees(np.arctan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])) % 360)  # noqa: E731
    for n, v in json.loads(raw)["turns"].items():
        r = rec[tuple(n.split("_"))]
        x, y = np.array([1.0, *STATES.values()]), np.array([v["twist"][k][:2] for k in ("control", *STATES)])
        other = [x for x in R if x["tour"] != r["tour"]]
        for name, tell in (("swinging axis", lambda x, m=fit(other): swing(m, x["q"], x["side"], x["W"], x["c0"])[:2]), ("the table's rule", lambda x, m=table_fit(other): push_features(x) @ m[x["q"] == 2]), ("answer in any direction", lambda x, m=linear(turned)(other): turned(x) @ m)):
            q = [(np.array(v["twist"][k][:2]), tell({**r, "c0": a * r["c0"]})) for k, a in {"control": 1.0, **STATES}.items()]
            fair.setdefault(name, []).extend(q[1:])
            change.setdefault(name, []).extend((y - q[0][0], t - q[0][1]) for y, t in q[1:])
        answer = ((x - x.mean())[:, None] * (y - y.mean(0))).sum(0) / ((x - x.mean()) ** 2).sum()
        told = p[0] * ((Rz(r["q"], 100 * p[1], 100 * p[2]) - np.eye(3)) @ P @ r["c0"])
        out[n] = {"turn": r["face"], "answer_per_degree": round(float(np.linalg.norm(answer) / np.linalg.norm((P @ r["c0"]))), 2), "direction_of_the_answer_deg": round(angle(r["c0"][:2], answer)), "swinging_axis_says": round(angle(r["c0"][:2], told)), "fixed_push_says": 180}
    return {"turns": out, "explained of the 20 states, their own tour left out of the fit": {k: round(explained(v), 2) for k, v in fair.items()}, "explained of the change against the unchanged copy": {k: round(explained(v), 2) for k, v in change.items()}}


def freer(r) -> np.ndarray:
    """A rival with 20 numbers: a push for every side and every direction of turning, one slope for half and one for quarter turns."""
    F = [P @ r["c0"] * (r["q"] == 2), P @ r["c0"] * (r["q"] != 2)] + [P @ r["W"].T @ np.eye(3)[a] * (r["side"] == s and r["q"] == q) for s in SIDES for q in (2, 1, -1) for a in range(3)]
    return np.array(F)[:, :2].T


def turned(r) -> np.ndarray:
    """The second reader's rival (REVIEW_RCA_G4_2026-12-27.md), written anew: the answer to the crookedness may point in any direction (two numbers for half, two for quarter turns, mirrored by the direction), a push for every side and direction."""
    c, d = P @ r["c0"], np.array([[0, -1, 0], [1, 0, 0], [0, 0, 0]]) @ r["c0"] * np.sign(r["q"])
    F = [c * (r["q"] == 2), d * (r["q"] == 2), c * (r["q"] != 2), d * (r["q"] != 2)] + [P @ r["W"].T @ np.eye(3)[a] * (r["side"] == s and r["q"] == q) for s in SIDES for q in (2, 1, -1) for a in range(3)]
    return np.array(F)[:, :2].T


def table_fit(R) -> dict:
    """The aiming table's real rule: one set of numbers for half turns, one for quarter turns."""
    return {half: push_fit([r for r in R if (r["q"] == 2) == half]) for half in (True, False) if any((r["q"] == 2) == half for r in R)}


def linear(feat):
    return lambda x: np.linalg.lstsq(np.concatenate([feat(r) for r in x]), np.concatenate([r["w"][:2] for r in x]), rcond=None)[0]


def measured(R) -> float:
    """Arm B's axis taken as measured after the turn; fitted are only the share and both swings."""
    f = lambda p, r: P @ (p[0] * (Rz(r["q"], 100 * p[1], 100 * p[2]) - np.eye(3)) @ (P @ (r["c0"] - r["b1"])))  # noqa: E731
    m = least_squares(lambda p: np.concatenate([(r["w"] - f(p, r))[:2] for r in R]), X0[:3]).x
    return round(explained([(r["w"][:2], f(m, r)[:2]) for r in R]), 2)


def swapped(R, seed: int) -> list:
    """The places of the cube swapped (in room axes) among turns of the same side and kind."""
    g, Q = np.random.default_rng(seed), [dict(r) for r in R]
    for s in SIDES:
        for q in (2, 1, -1):
            i = [k for k, r in enumerate(R) if r["side"] == s and r["q"] == q]
            for a, b in zip(i, g.permutation(i)):
                Q[a]["c0"] = R[a]["W"].T @ (R[b]["W"] @ R[b]["c0"])
    return Q


def parts(p, R) -> dict:
    """Mean square of the twist, and what would be left of it (deg2)."""
    zero, level = np.zeros(3), np.r_[p[:3], np.zeros(6)]
    now = lambda r: swing(p, r["q"], r["side"], r["W"], r["c0"])  # noqa: E731
    ms = lambda f: round(float(np.mean([np.sum((r["w"] - now(r) + f(r)) ** 2) for r in R])), 2)  # noqa: E731
    return {"as recorded": ms(now), "cube straight": ms(lambda r: swing(p, r["q"], r["side"], r["W"], zero)), "hands parallel": ms(lambda r: swing(level, r["q"], r["side"], r["W"], r["c0"])), "both": ms(lambda r: 0)}


def main() -> None:
    R, two = rows(), rows("straddle")
    out = {"turns": len(R), "left_out_tours_explained": {}}
    groups = {"half turns": [r for r in R if r["q"] == 2], "quarter turns": [r for r in R if r["q"] != 2], "all": R}
    for n, G in groups.items():
        out["left_out_tours_explained"][n] = {"crookedness alone": round(left_out(G, lambda x: push_fit(x, False), lambda m, r: push_features(r, False) @ m), 2), "fixed push per side": round(left_out(G, push_fit, lambda m, r: push_features(r) @ m), 2),
                                              "swinging axis, full swing": round(left_out(G, lambda x: fit(x, False), lambda m, r: swing(m, r["q"], r["side"], r["W"], r["c0"], False)), 2)}
    out["left_out_tours_explained"]["all"]["swinging axis, reached swing free"] = round(left_out(R, fit, lambda m, r: swing(m, r["q"], r["side"], r["W"], r["c0"])), 2)
    lsq = lambda x: np.linalg.lstsq(np.concatenate([freer(r) for r in x]), np.concatenate([r["w"][:2] for r in x]), rcond=None)[0]  # noqa: E731
    for n in ("quarter turns", "all"):
        out["left_out_tours_explained"][n]["push per side and direction, 20 numbers"] = round(left_out(groups[n], lsq, lambda m, r: freer(r) @ m), 2)
    out["left_out_tours_explained"]["all"]["the table's real rule, half and quarter turns apart"] = round(left_out(R, table_fit, lambda m, r: push_features(r) @ m[r["q"] == 2]), 2)
    for n in groups:
        out["left_out_tours_explained"][n]["answer in any direction, push per side and direction, 20 numbers"] = round(left_out(groups[n], linear(turned), lambda m, r: turned(r) @ m), 2)
    out["arm B's axis as measured after the turn, only share and swings fitted"] = measured(R)
    p = fit(R)
    out["explained in sample, true and with the places swapped among like turns"] = [round(explained([(r["w"][:2], swing(m, r["q"], r["side"], r["W"], r["c0"])[:2]) for r in Q]), 2) for Q, m in ((R, p), *((Q, fit(Q)) for Q in (swapped(R, 1), swapped(R, 2), swapped(R, 3))))]
    out["mean square of the twist and what would be left"] = {"half turns without the angle": parts(p, [r for r in R if r["q"] == 2 and r["cell"] != "aimed"]), "quarter turns": parts(p, groups["quarter turns"])}
    out["numbers"] = {"share": round(p[0], 2), "reached swing, half and quarter turn (deg)": [round(100 * p[1]), round(100 * p[2])], "axis per side in the room (deg)": {s: side_axis(p, s).round(2).tolist() for s in SIDES},
                      "arm B's axis measured after the turn, mean": {s: np.mean([r["W"] @ P @ r["b1"] for r in R if r["side"] == s], 0).round(2).tolist() for s in SIDES}}
    left = np.array([r["w"][:2] - swing(p, r["q"], r["side"], r["W"], r["c0"])[:2] for r in R])
    out["left over, mean square (deg2)"] = {"half": round(float((left[[r["q"] == 2 for r in R]] ** 2).sum(1).mean()), 3), "quarter": round(float((left[[r["q"] != 2 for r in R]] ** 2).sum(1).mean()), 3), "about the turn axis": round(float(np.mean([r["w"][2] ** 2 for r in R])), 3)}
    old = fit([r for r in R if r["set"] in ("D10", "PR2")])
    first, later = [r for r in R if r["set"] in ("D10", "PR2")], [r for r in R if r["set"] not in ("D10", "PR2")]
    out["numbers from D10 and PR2 only, tested on PR3 and the aiming flights"] = {"swinging axis": round(explained([(r["w"][:2], swing(old, r["q"], r["side"], r["W"], r["c0"])[:2]) for r in later]), 2), "the table's real rule": round(explained([(r["w"][:2], push_features(r) @ table_fit(first)[r["q"] == 2]) for r in later]), 2), "answer in any direction": round(explained([(r["w"][:2], turned(r) @ linear(turned)(first)) for r in later]), 2)}
    out["two-layer tours, nothing fitted on them"] = round(explained([(r["w"][:2], swing(p, r["q"], r["side"], r["W"], r["c0"])[:2]) for r in two]), 2)
    out["cube set by hand (P-233)"] = by_hand(p, R)
    size = np.array([np.linalg.norm(swing(p, r["q"], r["side"], r["W"], r["c0"])) for r in R])
    share = np.array([(r["w"] @ swing(p, r["q"], r["side"], r["W"], r["c0"])) for r in R]) / size ** 2
    big = size > 0.6
    out["does the share follow anything (correlation, swings above 0.6 deg)"] = {k: round(float(np.corrcoef(share[big], [r[k] for r, b in zip(R, big) if b])[0, 1]), 2) for k in ("torque", "tau_z", "slip", "pen_pad", "pen_cubie", "impulse", "drift", "track", "grasp_err")}
    out["over 1.7 deg"] = [{"tour": r["tour"], "turn": f"{r['tag']} {r['face']}", "flight": r["cell"], "hold": r["hold"], "twist": round(r["rot"], 2), "foretold": round(float(np.linalg.norm(swing(p, r["q"], r["side"], r["W"], r["c0"]))), 2), "about the turn axis": round(float(r["w"][2]), 2)} for r in sorted(R + two, key=lambda r: -r["rot"]) if r["rot"] > 1.7]
    (HERE / "results/swing.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
