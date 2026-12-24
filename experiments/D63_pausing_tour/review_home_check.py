"""Reviewer's own check of ``return_home`` (22ee6afb): follows the steps with its own book-keeping of grasps, orientation and arm B's last joint. No MuJoCo. Prints a table.

  PYTHONPATH=src python -B review_home_check.py
"""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import collections  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import return_home as RH  # noqa: E402

from rubiknetic.cube_logic import random_scramble  # noqa: E402

FACE = {"U": (0, 0, 1), "D": (0, 0, -1), "R": (1, 0, 0), "L": (-1, 0, 0), "F": (0, -1, 0), "B": (0, 1, 0)}
PRE = -3.4                                            # arm B's last joint at its pre-grasp, degrees
TURN = {"": 90, "2": 180, "'": -90}


def axis(s: str) -> np.ndarray:
    a = np.zeros(3)
    a["xyz".index(s[1])] = 1 if s[0] == "+" else -1
    return a


def walk(steps, moves, start, R0, allowed):
    """(problems, back at the start?, roll at the end, highest roll, [end of arm B's last joint in each turn])"""
    R, holder, gid, pads, roll, top, bad, done, ends = R0.copy(), "A", start, "y", 0, 0, [], [], []
    for i, s in enumerate(steps):
        e = tuple(s["edge"])
        bad += [] if e in allowed else [f"{i}: not an allowed step"]
        if s["kind"] == "turn":
            if (holder, gid) != ("A", e[1]) or not np.allclose(R @ np.array(FACE[s["move"][0]], float), axis(s["face_dir"])):
                bad.append(f"{i}: this face is not there")
            roll += 90 * (pads != "y")
            ends.append(PRE + roll + TURN[s["move"][1:]])
            top, pads, roll = max(top, roll), "y", 0
            done.append(s["move"])
            continue
        if (holder, gid) != (e[1], e[2]):
            bad.append(f"{i}: the cube is held otherwise")
        if s["kind"] == "handoff":
            holder, gid = e[3], e[4]
            if holder == "B":
                roll += 90 * (pads != gid[-1])
                top, pads = max(top, roll), gid[-1]
        else:
            bad += [] if np.allclose(R, np.array(s["R_before"], float)) else [f"{i}: the cube lies otherwise"]
            R, gid = np.array(s["R_after"], float), e[3]
    bad += [] if done == [str(m) for m in moves] else ["other turns"]
    return bad, holder == "A" and gid == start and np.allclose(R, R0), roll, top, ends


if __name__ == "__main__":
    P = RH.HomePlanner()
    start, R0 = list(P.f.starts)[0], np.array(P.f._B["rots"][P.home[2]], float)
    for name, kw in (("anywhere", {"home": False}), ("start", {}), ("start, unrolled", {"unrolled": True})):
        rows = []
        for seed in range(886000, 886100):
            m, m2 = random_scramble(3, seed), random_scramble(6, seed + 50)
            a = P.plan(m, **kw)["steps"]
            one = walk(a, m, start, R0, P.f.allowed)
            two = walk([*a, *P.f.plan(m2, start)["steps"]], [*m, *m2], start, R0, P.f.allowed) if name != "anywhere" else None
            rows.append((len(a), sum(s["kind"] == "reorient" for s in a), one, two))
        end = [x for r in rows for x in r[2][4]]
        print(name, "| operations", round(np.mean([r[0] for r in rows]), 1), max(r[0] for r in rows), "| carries", np.mean([r[1] for r in rows]), "| with problems", sum(bool(r[2][0]) for r in rows),
              "| back at the start", sum(r[2][1] for r in rows), "| rolled at the end", dict(collections.Counter(r[2][2] for r in rows)), "| largest angle", round(max(map(abs, end)), 1),
              "| turns beyond 350:", sum(abs(x) > 350 for x in end), *(["| both parts: with problems", sum(bool(r[3][0]) for r in rows), "largest angle", round(max(abs(x) for r in rows for x in r[3][4]), 1),
                                                                   "highest roll", max(r[3][3] for r in rows)] if name != "anywhere" else []))
