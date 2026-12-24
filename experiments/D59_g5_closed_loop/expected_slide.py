"""D59 revision 8: the slide of the cube that every carry makes, as part of the slip reference (PROPOSAL; DEVELOPMENT; UNSCORED; 2026-12-24). numpy only, no simulator.

FACT (D32; ``slip_in_records.py``; ``carry_slide_study.py``): in G4's tours the cube slides 0.7 to 1.8 mm in arm A's gripper in every carry. The slide is the same from tour to tour for the same
kind of carry. A kind = how the gripper points before and after, and how it is rolled: approach axis and pad axis in the room, each time the nearest of the 24 directions. Both come from the joint
encoders, so nothing from the simulator is needed at run time.

``Table`` holds for each kind the mean slide (mm, gripper frame) and the mean turn (rotation vector in degrees, gripper frame) from development records. ``moved_reference`` adds the slides of all
carries since the reference to the reference; the slip is then measured against that, with the plan's own limits (1.5 mm, 3 degrees). A kind that is not in the table, or seen too seldom, gives
None: slip cannot be measured there, and that is said.

The table belongs to one model, one grip force and one duration of the carry (6 s). If any of them changes it must be made again.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

TABLE = Path(__file__).resolve().parent / "results/expected_slide.json"
SAME_POSE_MM, SAME_POSE_DEG = 5.0, 2.0       # PROPOSAL. Re-centring moved arm A's gripper by at most 2.7 mm in 20 tours (PR2, PR3); carries turn it by 90 degrees and more
SNAP_DEG = 10.0                              # a gripper that points further than this from the 24 directions is at no known place
AT_PLACE_MM = 25.0                           # a carry turns the cube about its own centre; a gripper that moves the held cube further than this makes no known carry
NEW_REFERENCE_AFTER_CARRY = False            # the fallback of revision 7: a carry begins a new reference and nothing is compared across it. OFF. The re-scorer has a switch of its own
MIN_CARRIES, MIN_TOURS = 5, 3                # PROPOSAL: a kind seen less often is not used


def angle_deg(R) -> float:
    s = np.linalg.norm([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    return float(np.degrees(np.arctan2(s, (np.trace(R) - 1) / 2)))


def rotation(v_deg) -> np.ndarray:
    v = np.radians(np.asarray(v_deg, float))
    a = float(np.linalg.norm(v))
    if a < 1e-12:
        return np.eye(3)
    x, y, z = v / a
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def gripper_moved(before, now) -> bool:
    """Has the gripper moved so far that its hold on the cube may have changed, or that a constant error of the cameras could look like slip? Poses (R, t) from the joint encoders."""
    (Ra, ta), (Rb, tb) = (tuple(np.asarray(x, float) for x in p) for p in (before, now))
    return bool(1e3 * np.linalg.norm(tb - ta) > SAME_POSE_MM or angle_deg(Rb @ Ra.T) > SAME_POSE_DEG)


def direction(R) -> str | None:
    """Approach axis and pad axis in the room, for example "+x+y"; None if the gripper does not stand along the axes."""
    R = np.asarray(R, float)
    N = np.zeros((3, 3))
    for j in range(3):
        i = int(np.argmax(np.abs(R[:, j])))
        N[i, j] = np.sign(R[i, j])
    if abs(np.linalg.det(N) - 1) > 1e-9 or angle_deg(R @ N.T) > SNAP_DEG:
        return None
    name = lambda v: ("+" if v.sum() > 0 else "-") + "xyz"[int(np.argmax(np.abs(v)))]  # noqa: E731
    return name(N[:, 2]) + name(N[:, 1])


class Table:
    def __init__(self, rows: dict):
        self.rows = {k: (np.array(v["slide_mm"], float), np.array(v["turn_deg"], float)) for k, v in rows.items() if v["carries"] >= MIN_CARRIES and v["tours"] >= MIN_TOURS}

    @classmethod
    def load(cls, path: Path = TABLE) -> "Table":
        return cls(json.loads(Path(path).read_text())["kinds"])

    @staticmethod
    def kind(before, now) -> str | None:
        a, b = direction(before[0]), direction(now[0])
        return None if a is None or b is None or a == b else f"{a}>{b}"

    def slide(self, before, now, hold_mm: float = 0.0):
        """(slide in mm, turn in degrees) of the carry between two poses of the gripper; None: not a known kind. ``hold_mm``: distance from the gripper to the cube along the approach axis; if
        given, the held cube must have stayed at its place."""
        k = self.kind(before, now)
        if k not in self.rows:
            return None
        if hold_mm:
            at = [np.asarray(p[1], float) + np.asarray(p[0], float)[:, 2] * hold_mm * 1e-3 for p in (before, now)]
            if 1e3 * np.linalg.norm(at[1] - at[0]) > AT_PLACE_MM:
                return None
        return self.rows[k]

    def moved_reference(self, reference, grippers: list):
        """The pose of the cube in the gripper that is expected now: ``reference`` (R, t in m) plus the usual slide of every carry on the way. ``grippers``: the poses of the gripper at the reference,
        at every look since, and now. None: a move that is not known."""
        R, t = np.asarray(reference[0], float), np.asarray(reference[1], float)
        hold = 1e3 * float(t[2])
        for a, b in zip(grippers[:-1], grippers[1:]):
            if not gripper_moved(a, b):
                continue
            s = self.slide(a, b, hold)
            if s is None:
                return None
            R, t = rotation(s[1]) @ R, t + s[0] * 1e-3
        return R, t
