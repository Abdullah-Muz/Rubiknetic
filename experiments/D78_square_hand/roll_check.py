"""D78, before anything is flown: is arm B's hand really rolled when it grips at a side, or is the roll in the plan, or in the way it is measured? (UNSCORED; reckoning only: no MuJoCo, no simulation of the cube.)

  python -B roll_check.py --model xarm7_g2_1305+.xml      writes results/roll_check.json

1. Plan: the hand's axes from the planned joint angles of every turn at a side (own forward kinematics, with the 35 mm of the force sensor) against the planned grasp, and the planned grasp against a square cube.
2. Measurement: the records hold no joint angles of arm B. They hold the cube's place in both hands; from it the roll of B against A. It is compared with two other readings that do not use the cube: arm B's axis in A's hand (log of round 4) and the opening of its fingers.
3. Law: the motion of arm B's first six joints on its way, reckoned from the program's own force law (seq_tour.turn_y, two_arm.impedance), the model's friction (1 Nm) and damping. Links without mass, no cube. Nothing is fitted.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "D77_turn_rca"))
from hand_roll import chain  # noqa: E402

FT_T, APPROACH, B_RATE = 0.035, 0.040, 0.6                                       # two_arm.py, seq_tour.py
K_P, D_P, K_R, D_R, K_Q, D_Q, KI_P, KI_R, I_P, I_R = 4000.0, 60.0, 50.0, 2.0, 2.0, 1.0, 8000.0, 200.0, 25.0, 3.0      # two_arm.py
DAMP, FRICTION, ARMATURE = np.array([10.0, 10, 5, 5, 5, 2]), 1.0, 0.1            # the model file
DT = 0.005


class Arm:
    def __init__(self, model: str):
        self.links = chain(model)
        self.links[-1] = (self.links[-1][0] + self.links[-1][1] @ np.array([0, 0, FT_T]), *self.links[-1][1:])

    def __call__(self, q):
        R, p, i, ax, at = np.eye(3), np.zeros(3), 0, [], []
        for pos, turn, joint in self.links:
            p, R = p + R @ pos, R @ turn
            if joint:
                ax.append(R[:, 2].copy())
                at.append(p.copy())
                c, s = np.cos(q[i]), np.sin(q[i])
                R, i = R @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), i + 1
        return p, R, np.array([np.cross(a, p - b) for a, b in zip(ax[:6], at[:6])]).T, np.array(ax[:6]).T


def roll(R, want) -> float:
    """Rolling of the hand about its own axis against the wanted axes, degrees, nearest quarter turn taken out."""
    S = want.T @ R
    return float((np.degrees(np.arctan2(S[1, 0], S[0, 0])) + 45) % 90 - 45)


class Follow:
    """Arm B's first six joints under the program's force law; the last joint is where the program puts it."""

    def __init__(self, arm: Arm, q):
        self.arm, self.q, self.q0, self.v = arm, np.array(q, float), np.array(q, float), np.zeros(6)
        p, R, *_ = arm(q)
        self.p_d, self.a_d, self.Ip, self.Ir = p, R[:, 2], np.zeros(3), np.zeros(3)

    def step(self) -> None:
        p, R, Jp, Jr = self.arm(self.q)
        a = R[:, 2]
        ep, er = self.p_d - p, np.cross(a, self.a_d)
        self.Ip = np.clip(self.Ip + KI_P * ep * DT, -I_P, I_P)
        self.Ir = np.clip(self.Ir + KI_R * er * DT, -I_R, I_R)
        P = np.eye(3) - np.outer(a, a)
        H = Jp.T @ Jp * (D_P + K_P * DT) + Jr.T @ P @ Jr * (D_R + K_R * DT) + np.diag(DAMP + D_Q + K_Q * DT + ARMATURE / DT)
        g = Jp.T @ (K_P * ep + self.Ip) + Jr.T @ (K_R * er + self.Ir) + K_Q * (self.q0[:6] - self.q[:6]) + ARMATURE / DT * self.v
        v = self.v.copy()
        for _ in range(200):                                                     # friction: least of v'Hv/2 - g'v + friction |v|, one joint after the other
            old = v.copy()
            for i in range(6):
                r = g[i] - H[i] @ v + H[i, i] * v[i]
                v[i] = np.sign(r) * max(abs(r) - FRICTION, 0) / H[i, i]
            if abs(v - old).max() < 1e-8:
                break
        self.v = v
        self.q[:6] += v * DT

    def rest(self, s: float) -> None:
        for _ in range(round(s / DT)):
            self.step()

    def path(self, way) -> None:                                                 # b_follow
        for a, b in zip(way[:-1], way[1:]):
            n = round(max(0.3, float(np.max(np.abs(b - a))) / B_RATE) / DT)
            for i in range(1, n + 1):
                q = a + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (b - a)
                p, R, *_ = self.arm(q)
                self.p_d, self.a_d, self.q0 = p, R[:, 2], q.copy()
                self.q[6] = q[6]
                self.step()

    def line(self, to, s: float) -> None:                                        # b_line: the hand's place only
        a, n = self.p_d.copy(), round(s / DT)
        for i in range(1, n + 1):
            self.p_d = a + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (to - a)
            self.step()


def side(way: list, pg, Rg) -> dict:
    return {"way": way, "pg": pg, "Rg": Rg}


def visit(F: Follow, s: dict) -> tuple:
    """Arm B to the side, grip, and back (turn_y: tp, ta, tr_). Rolled against the plan at the end of TP and at the grip; the joints at the grip."""
    saved, app = (F.q0.copy(), F.a_d.copy()), s["pg"] - APPROACH * s["Rg"][:, 2]
    F.path([F.q.copy(), s["way"][0]])
    F.path(s["way"])
    F.rest(0.5)
    F.Ip[:], F.Ir[:] = 0, 0
    tp = roll(F.arm(F.q)[1], s["Rg"])
    F.line(app, 0.5)
    F.line(s["pg"], 1.0)
    F.rest(1.0)
    ta, q = roll(F.arm(F.q)[1], s["Rg"]), F.q.copy()
    F.rest(5.0)
    F.line(app, 1.0)
    F.line(app, 0.5)
    F.path([F.q.copy(), *s["way"][::-1]])
    F.q0, F.a_d = saved
    F.rest(0.5)
    return tp, ta, q


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--model", required=True)
    arm, out = Arm(a.parse_args().model), {"what": "D78 roll_check.py; degrees; rolled about the hand's own axis (arm A's axis points the other way, so the sign is the opposite of D77's b0)"}
    T = json.loads((E / "D77_turn_rca/results/turns.json").read_bytes())["turns"]
    Y = np.diag([-1.0, -1.0, 1.0])
    plan, sides, seen, grasps = [], {}, {}, {}
    for t in T:
        if t["side"] == "+x" or t["set"] == "AIM3":                              # the plans of the ten aiming tours lie on another branch
            continue
        if t["tour"] not in seen:
            d = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3", "PR4": "pilot_r4"}[t["set"]]
            r = json.loads((E / f"E9_scored_g4/{d}/run/results/{t['set']}/{t['tour']}.json").read_bytes())
            seen[t["tour"]] = [o for o in json.loads((E / r["plan"].split("experiments/")[-1]).read_bytes())["ops"] if o["op"] == "turn"]
        c = seen[t["tour"]][t["n"] - 1]["plan"]["chosen"]
        Rg = np.array(c["R_grasp"], float)
        pg = Y @ (np.array(c["p_grasp"]) - [1.0, 0, 0])
        for key in ("q_app", "q_grasp"):
            p, R, *_ = arm(np.array(c[key]))
            plan.append([key, roll(R, Y @ Rg), float(np.degrees(np.arccos(min(1, R[:, 2] @ (Y @ Rg)[:, 2])))), float(np.linalg.norm(p - pg + (APPROACH * (Y @ Rg)[:, 2] if key == "q_app" else 0))) * 1e3, float(abs(Rg - np.round(Rg)).max())])
        grasps.setdefault((t["side"], 0), np.array(c["q_grasp"]))
        sides.setdefault((t["side"], json.dumps(c["waypoints"])), side([np.array(q) for q in c["waypoints"]], pg, Y @ Rg))
    out["1 plan"] = {"turns": len(plan) // 2, "largest roll of the planned hand against the planned grasp, approach place and grasp": [max(abs(x[1]) for x in plan if x[0] == k) for k in ("q_app", "q_grasp")], "largest tilt of its axis": max(x[2] for x in plan), "largest miss of its place, mm": max(x[3] for x in plan),
                     "planned grasp away from square (largest entry)": max(x[4] for x in plan)}
    out["ways"] = {f"{k[0]} {i}": len(v["way"]) for i, (k, v) in enumerate(sides.items())}
    rows = []
    for number, ((s, _), v) in enumerate(sides.items()):
        for before in (None, "+y", "-y"):
            U = [t for t in T if t["side"] == s and ([u["side"] for u in T if u["tour"] == t["tour"] and u["n"] < t["n"] and u["side"] != "+x"] or [None])[-1] == before]
            F = Follow(arm, v["way"][0])
            if before:
                visit(F, next(w for (q, _), w in sides.items() if q == before))
            tp, ta, q = visit(F, v)
            m = lambda f: round(-float(np.mean([f(t) for t in U])), 2)  # noqa: E731
            rows.append({"side": s, "side visited last": before, "turns": len(U), "40 mm before the grasp, measured": m(lambda t: t["phiTP"]), "reckoned": round(tp, 2), "at the grip, measured": m(lambda t: t["b0"][2]), "reckoned at the grip": round(ta, 2),
                         "fingers in the roll, mm": round(float(np.mean([t["apB"] for t in U if "apB" in t])), 2), "joints at the grip, reckoned": np.degrees(q).round(1).tolist(), "joints at the grip, plan": next(np.degrees(c).round(1).tolist() for (k, _), c in grasps.items() if k == s)})
    out["3 law against records"] = rows
    (HERE / "results/roll_check.json").write_bytes((json.dumps(out, indent=1) + "\n").encode())
    print(json.dumps(out))


if __name__ == "__main__":
    main()
