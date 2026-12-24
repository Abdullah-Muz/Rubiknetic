"""D63: where the cube is after a row of planned steps (PROPOSAL; UNSCORED; 2026-12-24). No MuJoCo.

Book-keeping over the steps of plans (layout of D28 ``planner.py``): who holds the cube, in which grasp, how it is turned, how arm B's pads stand and how far its last joint is rolled. The pause uses
it to see whether a plan that comes in begins where the steps already carried out have left the tour. It says nothing about reach; that is the planner's and the compiler's business.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

START_GRASP = "COAX-p97:n-x:y+y"
START_R = ((0, 0, 1), (1, 0, 0), (0, 1, 0))                  # cube -> world at the start: U to +x, B to +z
FACE = {"U": (0, 0, 1), "D": (0, 0, -1), "R": (1, 0, 0), "L": (-1, 0, 0), "F": (0, -1, 0), "B": (0, 1, 0)}
MAX_ROLL = 180                                               # degrees; D61's rule for arm B's last joint (it rolls 90 per change of its pads, only a turn undoes it)


def _axis(s: str) -> np.ndarray:
    return np.eye(3, dtype=int)["xyz".index(s[1])] * (1 if s[0] == "+" else -1)


@dataclass(frozen=True)
class Where:
    holder: str = "A"
    grasp: str = START_GRASP
    R: tuple = START_R
    pads: str = "y"
    roll: int = 0

    def after(self, s: dict) -> tuple["Where", str | None]:
        """(where the cube is after step ``s``, why ``s`` does not fit here, or None)."""
        e = tuple(s["edge"])
        if s["kind"] == "turn":
            if (self.holder, self.grasp) != ("A", e[1]):
                return self, f"the turn needs the cube in arm A's grasp {e[1]}, but arm {self.holder} holds it in {self.grasp}"
            if not np.array_equal(np.array(self.R) @ np.array(FACE[s["move"][0]]), _axis(s["face_dir"])):
                return self, f"face {s['move'][0]} does not lie on side {s['face_dir']}"
            return self._rolled("y", Where("A", self.grasp, self.R, "y", 0))
        if (self.holder, self.grasp) != (e[1], e[2]):
            return self, f"the step begins in arm {e[1]}'s grasp {e[2]}, but arm {self.holder} holds the cube in {self.grasp}"
        if s["kind"] == "handoff":
            if e[3] == "A":
                return Where("A", e[4], self.R, self.pads, self.roll), None
            pads = e[4][-1]
            return self._rolled(pads, Where("B", e[4], self.R, pads, self.roll + 90 * (pads != self.pads)))
        if s["kind"] == "reorient":
            if not np.array_equal(np.array(s["R_before"], float), np.array(self.R, float)):
                return self, "the cube is turned otherwise than the carry expects"
            return Where("A", e[3], tuple(tuple(int(x) for x in row) for row in s["R_after"]), self.pads, self.roll), None
        return self, f"unknown step {s['kind']!r}"

    def _rolled(self, pads: str, new: "Where") -> tuple["Where", str | None]:
        roll = self.roll + 90 * (pads != self.pads)
        return (self, f"arm B's last joint would be rolled by {roll} degrees") if roll > MAX_ROLL else (new, None)

    def follow(self, steps: list) -> tuple["Where", str | None]:
        w = self
        for i, s in enumerate(steps):
            w, why = w.after(s)
            if why:
                return w, f"step {i}: {why}"
        return w, None


def operations_differ(steps: list, ops: list) -> str | None:
    """None if the compiled operations are those of the steps: same number, kinds, turns and grasps (as D61 ``arm_moves.moves``)."""
    if len(steps) != len(ops):
        return f"{len(ops)} operations for {len(steps)} steps"
    for i, (s, o) in enumerate(zip(steps, ops)):
        e = tuple(s["edge"])
        kind = {"turn": "turn", "reorient": "carry"}.get(s["kind"]) or ("b_receive" if e[1] == "A" else "a_receive")
        want = {"turn": (s.get("move"), s.get("face_dir"), e[1]), "carry": (e[-1],), "b_receive": (e[2], e[-1]), "a_receive": (e[2], e[-1])}[kind]
        have = {"turn": (o.get("move"), o.get("side"), o.get("A_gid")), "carry": (o.get("A_gid"),), "b_receive": (o.get("A_gid"), o.get("B_gid")),
                "a_receive": (o.get("B_gid"), o.get("A_gid"))}[kind]
        if o.get("op") != kind or want != have:
            return f"operation {i} is not that of its step"
    return None
