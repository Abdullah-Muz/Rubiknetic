"""D59 W-7: interface between the slip detector and the loop monitor (DEVELOPMENT; UNSCORED; revision 8, 2026-12-24).

A detector has two methods:

  new_grasp(grasp, holder)   a grasp starts; the detector forgets its reference
  step(point) -> verdict     one call per check point, in order

  SLIP      the whole way since the reference is over the upper line (``expected_slide.WHOLE_MM``), also if the usual slide is not known; or
            the cube has moved in the gripper by more than the flag limits (plan section 2.4: 1.5 mm or 3 degrees) since the
            reference of THIS grasp, measured in THIS point's images, beyond the usual slide of the carries in between
  OK        measured, and below both limits
  UNKNOWN   not measured, no valid pose, or this point only set the reference: the first of a grasp, or the usual slide of a move is not known

It judges single steps. Pending flags, confirmation, the handoff ban and the stop belong to ``loop_monitor``. A ``SlipPoint`` holds nothing
from the simulator: the pose of the holding gripper from the JOINT ENCODERS (not the commanded pose: the arm's tracking error would count as
slip), the cube pose measured in the images, and the image hashes.

``Step18Detector`` measures with the functions of ``perception/slip.py`` (D47 step 18: ``in_gripper``, ``change``, ``SlipConfig``). It does not use
``SlipMonitor``, which has a pending rule of its own: that rule changed the answer for single steps after the first flag. Allowed settings:
any positive ``flag_mm`` and ``flag_deg``; ``clear_on_second_ok`` must stay False (an OK never clears a slip flag).

**The gripper moved since the reference (review C4, C5 / P1; revision 8).** The cube really slides 0.7 to 1.8 mm in the gripper in every carry of G4's tours, always the same for the same kind of
carry. This usual slide is added to the reference (``expected_slide.py``); what lies beyond it is slip, with the plan's own limits. A move whose usual slide is not known gives UNKNOWN from there to the
end of the grasp. A constant error of the cameras still adds up to twice its size across a carry; how small it must be is a line for S1 (``SLIP_ACROSS_CARRIES.md``, section 9).
Fallback, switched off: ``expected_slide.NEW_REFERENCE_AFTER_CARRY``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np

import expected_slide as X
from expected_slide import gripper_moved  # noqa: F401  (also used from here)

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
    def __init__(self, config=None, table: X.Table | None = None, new_reference: bool | None = None):
        from rubiknetic.perception import slip
        self._slip, self.config = slip, config if config is not None else slip.SlipConfig()
        if self.config.clear_on_second_ok:
            raise ValueError("an OK never clears a slip flag: clear_on_second_ok must be False")
        if not (self.config.flag_mm > 0 and self.config.flag_deg > 0):
            raise ValueError("the flag limits must be positive")
        self.table, self.new_reference = table or X.Table.load(), X.NEW_REFERENCE_AFTER_CARRY if new_reference is None else new_reference
        self.reference, self.way, self.last, self.whole = None, [], None, None

    def new_grasp(self, grasp: int, holder: str) -> None:
        self.reference, self.way, self.last, self.whole = None, [], None, None

    def step(self, point: SlipPoint) -> str:
        """``last`` keeps the measured slip beyond the usual slide, ``whole`` the whole way since the reference, both (mm, degrees), for the log."""
        self.last = self.whole = None
        if self.reference is not None:                                   # the way of the gripper is kept, also over looks that do not show the cube; a look without its pose is a gap (None)
            here = point.gripper if valid_pose(point.gripper) else None
            if self.new_reference and here is not None and gripper_moved(next(g for g in reversed(self.way) if g is not None), here):
                self.reference, self.way = None, []
            else:
                self.way.append(here)
        if not valid_pose(point.gripper) or not valid_pose(point.cube):
            return UNKNOWN
        q = self._slip.in_gripper(point.gripper, point.cube)
        if self.reference is None:
            self.reference, self.way = q, [point.gripper]
            return UNKNOWN
        self.whole = self._slip.change(self.reference, q)                 # needs no table
        self.last = self.table.slip(self.reference, q, self.way, self._slip.change)
        if X.over_the_line(self.whole):
            return SLIP
        if self.last is None:
            return UNKNOWN
        return SLIP if self.last[0] > self.config.flag_mm or self.last[1] > self.config.flag_deg else OK


class ScriptedDetector:
    """For tests: returns the given verdicts in order, then UNKNOWN."""

    def __init__(self, verdicts=()):
        self.verdicts, self.grasps = list(verdicts), []

    def new_grasp(self, grasp: int, holder: str) -> None:
        self.grasps.append((grasp, holder))

    def step(self, point: SlipPoint) -> str:
        return self.verdicts.pop(0) if self.verdicts else UNKNOWN
