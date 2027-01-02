"""D77: why arm B's hand stands rolled when it grips at a side (UNSCORED; offline geometry of the joints only, no simulation).

  python -B hand_roll.py --model xarm7_g2_1305+.xml      writes results/hand_roll.json

seq_tour's turn_y stops at the plan's approach place, then drives the hand 40 mm straight in (b_line). b_line moves the hand's place only: the last joint keeps the angle of the approach place, although the plan has another one for the grasp. The
force control of the other six joints holds place and axis, not the rolling about the axis. Here: by how much the hand is then rolled against the plan if those six joints move as little as they can.
The model file is read for the links' places only; it is not in the repository.
"""
from __future__ import annotations

import argparse
import glob
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent


def chain(model: str) -> list:
    out: list = []

    def walk(b, path):
        path = [*path, b]
        if b.get("name") == "xarm_gripper_base_link":
            out.extend(path)
            return True
        return any(walk(c, path) for c in b.findall("body"))

    num = lambda s, d: np.array([float(a) for a in (s or d).split()])  # noqa: E731
    assert any(walk(b, []) for b in ET.parse(model).getroot().find("worldbody").findall("body"))
    return [(num(b.get("pos"), "0 0 0"), Rotation.from_quat(np.roll(num(b.get("quat"), "1 0 0 0"), -1)).as_matrix(), b.find("joint") is not None) for b in out]


def hand(links: list, q) -> tuple:
    R, p, i = np.eye(3), np.zeros(3), 0
    for pos, turn, joint in links:
        p, R = p + R @ pos, R @ turn
        if joint:
            R, i = R @ Rotation.from_rotvec([0, 0, q[i]]).as_matrix(), i + 1
    return p, R


def rolled(links: list, q_app, q_grasp) -> float:
    q, (pg, Rg) = np.array(q_app, float), hand(links, q_grasp)
    for _ in range(60):
        p, R = hand(links, q)
        J = np.zeros((6, 6))
        for i in range(6):
            h = q.copy()
            h[i] += 1e-6
            p2, R2 = hand(links, h)
            J[:, i] = np.r_[p2 - p, 0.3 * Rotation.from_matrix(R2 @ R.T).as_rotvec()] / 1e-6
        P = np.eye(6)
        P[3:, 3:] -= np.outer(R[:, 2], R[:, 2])
        q[:6] += np.linalg.pinv(P @ J, rcond=1e-4) @ P @ np.r_[pg - p, 0.3 * np.cross(R[:, 2], Rg[:, 2])]
    p, R = hand(links, q)
    assert np.linalg.norm(p - pg) < 1e-6
    S = R.T @ Rg
    return float(-np.degrees(np.arctan2(S[1, 0], S[0, 0])))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--model", required=True)
    links, out = chain(a.parse_args().model), {}
    for f in sorted(glob.glob(str(HERE.parent / "D28_g4_planner/results/compiled/pilot_r4/seq_*.json"))):
        for o in json.loads(Path(f).read_bytes())["ops"]:
            if o["op"] == "turn" and o["side"] != "+x":
                c = o["plan"]["chosen"]
                out.setdefault(o["side"], set()).add((round(float(np.degrees(c["q_grasp"][6] - c["q_app"][6])), 2), round(rolled(links, c["q_app"], c["q_grasp"]), 2)))
    R = {"what": "per side: [last joint, grasp minus approach place in the plan, degrees; hand rolled about its own axis against the plan if the last joint is left behind, degrees]; all plans of round 4", **{s: sorted(v) for s, v in out.items()}}
    (HERE / "results/hand_roll.json").write_bytes((json.dumps(R, indent=1) + "\n").encode())
    print(R)


if __name__ == "__main__":
    main()
