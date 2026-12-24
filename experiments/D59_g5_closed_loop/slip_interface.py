"""D59 W-7: interface between the slip detector and the loop monitor (DEVELOPMENT; UNSCORED; revision 7, 2026-12-24).

A detector has two methods:

  new_grasp(grasp, holder)   a grasp starts; the detector forgets its reference
  step(point) -> verdict     one call per check point, in order

  SLIP      the cube has moved in the gripper by more than the flag limits (plan section 2.4: 1.5 mm or 3 degrees) since the
            reference, measured in THIS point's images. The reference is the first check of this grasp AT THIS POSE of the gripper
  OK        measured, and below both limits
  UNKNOWN   not measured, no valid pose, or this point only set the reference: the first of a grasp, and the first after the gripper has moved

It judges single steps. Pending flags, confirmation, the handoff ban and the stop belong to ``loop_monitor``. A ``SlipPoint`` holds nothing
from the simulator: the pose of the holding gripper from the JOINT ENCODERS (not the commanded pose: the arm's tracking error would count as
slip), the cube pose measured in the images, and the image hashes.

``Step18Detector`` measures with the functions of ``perception/slip.py`` (D47 step 18: ``in_gripper``, ``change``, ``SlipConfig``). It does not use
``SlipMonitor``, which has a pending rule of its own: that rule changed the answer for single steps after the first flag. Allowed settings:
any positive ``flag_mm`` and ``flag_deg``; ``clear_on_second_ok`` must stay False (an OK never clears a slip flag).

**The gripper moved since the reference (revision 7; review C4, C5 / P1): no comparison, a new reference.** After a carry the measure is wrong by up to twice the
calibration error, and the cube really slides 0.7 to 1.8 mm in the gripper in every carry of G4's clean tours (``slip_in_records.py``). What is lost: a slip DURING a carry is
not judged by the cameras. See ``SLIP_ACROSS_CARRIES.md``, sections 5 to 8.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np

OK, SLIP, UNKNOWN = "OK", "SLIP", "UNKNOWN"
VERDICTS = (OK, SLIP, UNKNOWN)


@dataclass(frozen=True)
class SlipPoint:
    grasp: int                    # 0 at the start of the tour, +1 at every handoff
    holder: str                   # "A" or "B"
    gripper: tuple | None         # (R, t) of the holding gripper from the joint encoders, robot base frame
    cube: tuple | None            # (R, t) of the cube from the images, same frame; None: no pose
    images: tuple                 # SHA-256 of the images behind ``cube``


class SlipDetector(Protocol):
    def new_grasp(self, grasp: int, holder: str) -> None: ...

    def step(self, point: SlipPoint) -> str: ...


def valid_pose(p) -> bool:
    if p is None:
        return False
    R, t = np.asarray(p[0], float), np.asarray(p[1], float)
    return bool(R.shape == (3, 3) and t.shape == (3,) and np.isfinite(R).all() and np.isfinite(t).all()
                and np.abs(R @ R.T - np.eye(3)).max() < 1e-3 and np.linalg.det(R) > 0)


SAME_POSE_MM, SAME_POSE_DEG = 5.0, 2.0       # PROPOSAL. Re-centring moved arm A's gripper by at most 2.7 mm in 20 tours (PR2, PR3); carries turn it by 90 degrees and more


def gripper_moved(before, now) -> bool:
    """Has the gripper moved so far that a constant error of the cameras, or gravity on the held cube, could look like slip? From the joint encoders."""
    Ra, ta, Rb, tb = (np.asarray(x, float) for x in (*before, *now))
    d = Rb @ Ra.T
    s = np.linalg.norm([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / 2
    return bool(1e3 * np.linalg.norm(tb - ta) > SAME_POSE_MM or np.degrees(np.arctan2(s, (np.trace(d) - 1) / 2)) > SAME_POSE_DEG)


class Step18Detector:
    def __init__(self, config=None):
        from rubiknetic.perception import slip
        self._slip, self.config = slip, config if config is not None else slip.SlipConfig()
        if self.config.clear_on_second_ok:
            raise ValueError("an OK never clears a slip flag: clear_on_second_ok must be False")
        if not (self.config.flag_mm > 0 and self.config.flag_deg > 0):
            raise ValueError("the flag limits must be positive")
        self.reference, self.gripper, self.last = None, None, None

    def new_grasp(self, grasp: int, holder: str) -> None:
        self.reference, self.gripper, self.last = None, None, None

    def step(self, point: SlipPoint) -> str:
        """``last`` keeps the measured (mm, degrees) for the log."""
        self.last = None
        if self.gripper is not None and valid_pose(point.gripper) and gripper_moved(self.gripper, point.gripper):
            self.reference, self.gripper = None, None                    # also if this point has no cube pose: the old reference is of no use any more
        if not valid_pose(point.gripper) or not valid_pose(point.cube):
            return UNKNOWN
        q = self._slip.in_gripper(point.gripper, point.cube)
        if self.reference is None:
            self.reference, self.gripper = q, point.gripper
            return UNKNOWN
        self.last = self._slip.change(self.reference, q)
        return SLIP if self.last[0] > self.config.flag_mm or self.last[1] > self.config.flag_deg else OK


class ScriptedDetector:
    """For tests: returns the given verdicts in order, then UNKNOWN."""

    def __init__(self, verdicts=()):
        self.verdicts, self.grasps = list(verdicts), []

    def new_grasp(self, grasp: int, holder: str) -> None:
        self.grasps.append((grasp, holder))

    def step(self, point: SlipPoint) -> str:
        return self.verdicts.pop(0) if self.verdicts else UNKNOWN
