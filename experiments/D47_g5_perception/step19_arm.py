"""D47 step 19 (DEVELOPMENT; UNSCORED): kinematics of arm A read from the robot's model file (names, offsets, joint limits), without
MuJoCo, and the reach of every commanded pose of R1, R2 and R4. numpy only.

The chain must reproduce the two stored grasp solutions (see the tests). Contact is checked only coarsely: links as lines with a
radius against the table, the lowered stand and arm B parked away. ``render_step18.py`` repeats the check with the real shapes.

  python step19_arm.py       writes results_step19_reach.json
"""
from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MODEL = "third_party_cad/robot/generated/xarm7_g2_1305+.xml"
RECORD = REPO / "experiments/E8_scored_g2/results/G2-2/U_s30100.json"
CHAIN = [f"link{i}" for i in range(1, 8)]
BASE = "xarm_gripper_base_link"
HOLD_M = 0.1714995                              # gripper base to cube centre along the gripper axis (stored grasp of arm A)
MIN_MARGIN_DEG = 3.0
B_SHIFT = 0.035                                 # force sensor between arm B and its gripper
# lowered stand (two_arm.py): box in the world, low and high corner
STAND = (np.array([0.474, -0.020, 0.0]), np.array([0.5075, 0.020, 0.2414]))
R_LINK, R_HAND, R_CUBE, GAP = 0.060, 0.045, 0.0495, 0.005


def _quat(q) -> np.ndarray:
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


class Arm:
    def __init__(self, path: Path | None = None):
        if path is None:
            path = next(p for r in (REPO, Path("/mnt/c/dev/Rubiknetic"), Path("C:/dev/Rubiknetic")) if (p := r / MODEL).exists())
        root = ET.parse(path).getroot()
        body = {b.get("name"): b for b in root.iter("body")}
        num = lambda s: np.array([float(x) for x in s.split()])  # noqa: E731
        pose = lambda b: (_quat(num(b.get("quat", "1 0 0 0"))), num(b.get("pos", "0 0 0")))  # noqa: E731
        self.base, self.links, self.lim = pose(body["link_base"]), [pose(body[n]) for n in CHAIN], []
        self.tool = pose(body[BASE])
        for n in CHAIN:
            j = body[n].find("joint")
            assert j.get("axis", "0 0 1") == "0 0 1"
            self.lim.append(num(j.get("range", "-6.28319 6.28319")))
        self.lim = np.array(self.lim)

    def fk(self, q):
        """Gripper base (R, t) and, per joint, (axis, point)."""
        R, t = self.base
        ax = []
        for (Rl, tl), a in zip(self.links, q):
            t = R @ tl + t
            R = R @ Rl
            ax.append((R[:, 2], t))
            c, s = np.cos(a), np.sin(a)
            R = R @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        return (R @ self.tool[0], R @ self.tool[1] + t), ax

    def margin_deg(self, q) -> float:
        return float(np.degrees(np.minimum(q - self.lim[:, 0], self.lim[:, 1] - q).min()))

    def ik(self, R, t, q0, iters: int = 200):
        """(q, position error m, angle error rad) by damped least squares inside the joint limits."""
        q = np.array(q0, float)
        for _ in range(iters):
            (Rc, tc), ax = self.fk(q)
            d = R @ Rc.T
            w = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / 2
            s, c = np.linalg.norm(w), (np.trace(d) - 1) / 2
            er = w * (np.arctan2(s, c) / s) if s > 1e-12 else w
            ep = t - tc
            if np.linalg.norm(ep) < 1e-7 and np.linalg.norm(er) < 1e-7:
                break
            J = np.array([np.r_[np.cross(a, tc - p), a] for a, p in ax]).T
            q = np.clip(q + J.T @ np.linalg.solve(J @ J.T + 1e-5 * np.eye(6), np.r_[ep, er]), self.lim[:, 0], self.lim[:, 1])
        return q, float(np.linalg.norm(ep)), float(np.linalg.norm(er))


def _seg(p, q, n=9):
    return p + np.linspace(0, 1, n)[:, None] * (q - p)


def _to_box(x, box) -> np.ndarray:
    return np.linalg.norm(np.maximum(np.maximum(box[0] - x, x - box[1]), 0), axis=1)


def clearance(arm: Arm, q, b_points: np.ndarray) -> dict:
    """Smallest gap (m) between the coarse shapes; negative means overlap."""
    (R, t), ax = arm.fk(q)
    joints = [np.array([0, 0, arm.base[1][2]])] + [p for _, p in ax]
    links = np.concatenate([_seg(a, b) for a, b in zip(joints[2:-1], joints[3:])])
    cube = t + HOLD_M * R[:, 2]
    hand = _seg(ax[-1][1], cube - 0.03 * R[:, 2], 12)
    out = {}
    out["table"] = float(min(links[:, 2].min() - R_LINK, hand[:, 2].min() - R_HAND, cube[2] - R_CUBE))
    out["stand"] = float(min(_to_box(links, STAND).min() - R_LINK, _to_box(hand, STAND).min() - R_HAND,
                             _to_box(cube[None], STAND)[0] - R_CUBE))
    far = lambda x, r: float(np.linalg.norm(x[:, None] - b_points[None], axis=2).min() - r - R_LINK)  # noqa: E731
    out["arm_B"] = min(far(links, R_LINK), far(hand, R_HAND), far(cube[None], R_CUBE))
    return out


def b_away_points(arm: Arm) -> np.ndarray:
    """Arm B in its parked posture (all joints zero), base at (1, 0, 0) turned by 180 deg."""
    (R, t), ax = arm.fk(np.zeros(7))
    p = [np.array([0, 0, 0.0])] + [x for _, x in ax] + [t + (B_SHIFT + 0.17) * R[:, 2]]
    x = np.concatenate([_seg(a, b) for a, b in zip(p[:-1], p[1:])])
    return x * [-1, -1, 1] + [1.0, 0, 0]


def stored():
    return json.loads(RECORD.read_text())["scene"]["ik"]


def solve(arm: Arm, R, t, seeds, b_points, gap: float = GAP):
    """First acceptable solution over the seeds, or (None, why)."""
    why = "out of reach"
    for q0 in seeds:
        q, ep, er = arm.ik(R, t, q0)
        if ep > 1e-5 or er > 2e-5:
            continue
        if arm.margin_deg(q) < MIN_MARGIN_DEG:
            why = "joint limit"
            continue
        c = clearance(arm, q, b_points)
        k = min(c, key=c.get)
        if c[k] < gap:
            why = f"close to {k}"
            continue
        return (q, c), ""
    return None, why


def main() -> None:
    sys.path.insert(0, str(HERE))
    import step18_render_plan as P
    arm = Arm()
    ik = stored()
    qA = np.array(ik["A"]["q"])
    (R0, t0), _ = arm.fk(qA)
    C0 = t0 + HOLD_M * R0[:, 2]
    bp = b_away_points(arm)
    rng = np.random.default_rng([47, 19, 1])
    seeds = [qA] + [np.clip(rng.uniform(-2.5, 2.5, 7), arm.lim[:, 0] + 0.1, arm.lim[:, 1] - 0.1) for _ in range(40)]
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 19); kinematics without MuJoCo, contact coarse", "poses": {}, "carries": {}, "sets": {}}
    for r, rigs in (("R1", P.R1_SEEDS), ("R2", P.SEEDS[1:4]), ("T", (P.TRIAL_SEED,))):
        for seed in rigs:
            rows, dropped, dc_, w_, last = [], {}, [], [], qA
            for k in range(1 if r == "T" else P.N_POSES):
                for a in range(P.CANDIDATES):
                    dc, dR = P.arm_target(seed, "R1" if r == "T" else r, k, a)
                    s, why = solve(arm, dR @ R0, C0 + dc + dR @ (t0 - C0), [last, *seeds[:6]], bp)
                    if s:
                        break
                    dropped[why] = dropped.get(why, 0) + 1
                else:
                    raise SystemExit(f"{r} seed {seed} pose {k}: no reachable draw in {P.CANDIDATES}")
                rows.append({"attempt": a, "q": s[0].round(7).tolist(), "margin_deg": round(arm.margin_deg(s[0]), 1),
                             "clearance_mm": {n: round(1e3 * v, 1) for n, v in s[1].items()}})
                dc_.append(dc)
                a_ = np.arccos(np.clip((np.trace(dR) - 1) / 2, -1, 1))
                w_.append(np.array([dR[2, 1] - dR[1, 2], dR[0, 2] - dR[2, 0], dR[1, 0] - dR[0, 1]]) / (2 * np.sin(a_)) * a_)
            dc_, w_ = np.array(dc_), np.degrees(np.array(w_))
            sv = lambda x: (np.linalg.svd(x - x.mean(0))[1] / np.sqrt(len(x))).round(1).tolist()  # noqa: E731
            out["poses"][f"{r}/{seed}"] = rows
            out["sets"][f"{r}/{seed}"] = {
                "poses": len(rows), "draws_dropped": dropped, "centre_mm_min": (1e3 * dc_.min(0)).round(0).tolist(),
                "centre_mm_max": (1e3 * dc_.max(0)).round(0).tolist(), "position_sd_mm": sv(1e3 * dc_), "tilt_sd_deg": sv(w_),
                "largest_tilt_deg": round(float(np.linalg.norm(w_, axis=1).max()), 1), "smallest_margin_deg": min(x["margin_deg"] for x in rows)}
            print(r, seed, out["sets"][f"{r}/{seed}"], flush=True)
    for name in P.GRASPS:
        R, t = P.grasp_pose(name, C0, HOLD_M)
        s, why = solve(arm, R, t, seeds, bp)
        out["carries"][name] = {"reached": bool(s), "why": why, **({"q": s[0].round(7).tolist(), "margin_deg": round(arm.margin_deg(s[0]), 1),
                                "clearance_mm": {n: round(1e3 * v, 1) for n, v in s[1].items()}} if s else {})}
        print(name, out["carries"][name])
    (HERE / "results_step19_reach.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
