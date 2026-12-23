"""D59 W-7: interface between the slip detector and the loop monitor (DEVELOPMENT; UNSCORED; revision 2, 2026-12-23).

A detector has two methods:

  new_grasp(grasp, holder)   a grasp starts; the detector forgets its reference
  step(point) -> verdict     one call per check point, in order

  SLIP      the cube has moved in the gripper by more than the flag limits (plan section 2.4: 1.5 mm or 3 degrees) since the
            reference of THIS grasp, measured in THIS point's images
  OK        measured, and below both limits
  UNKNOWN   not measured, no valid pose, or this point only set the reference

It judges single steps. Pending flags, confirmation, the handoff ban and the stop belong to ``loop_monitor``. A ``SlipPoint`` holds nothing
from the simulator: the pose of the holding gripper from the JOINT ENCODERS (not the commanded pose: the arm's tracking error would count as
slip), the cube pose measured in the images, and the image hashes.

``Step18Detector`` measures with the functions of ``perception/slip.py`` (D47 step 18: ``in_gripper``, ``change``, ``SlipConfig``). It does not use
``SlipMonitor``, which has a pending rule of its own: that rule changed the answer for single steps after the first flag. Allowed settings:
any positive ``flag_mm`` and ``flag_deg``; ``clear_on_second_ok`` must stay False (an OK never clears a slip flag).

Known limit (review P1, not solved here): the measure is wrong by up to twice the calibration error when the gripper turned since the
reference. See ``SLIP_ACROSS_CARRIES.md``.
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


class Step18Detector:
    def __init__(self, config=None):
        from rubiknetic.perception import slip
        self._slip, self.config = slip, config if config is not None else slip.SlipConfig()
        if self.config.clear_on_second_ok:
            raise ValueError("an OK never clears a slip flag: clear_on_second_ok must be False")
        if not (self.config.flag_mm > 0 and self.config.flag_deg > 0):
            raise ValueError("the flag limits must be positive")
        self.reference, self.last = None, None

    def new_grasp(self, grasp: int, holder: str) -> None:
        self.reference, self.last = None, None

    def step(self, point: SlipPoint) -> str:
        """``last`` keeps the measured (mm, degrees) for the log."""
        self.last = None
        if not valid_pose(point.gripper) or not valid_pose(point.cube):
            return UNKNOWN
        q = self._slip.in_gripper(point.gripper, point.cube)
        if self.reference is None:
            self.reference = q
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
