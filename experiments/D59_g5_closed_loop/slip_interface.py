"""D59 W-7: interface between the slip detector and the loop monitor (DEVELOPMENT; UNSCORED; 2026-12-22).

A detector has two methods:

  new_grasp(grasp, holder)   a grasp starts; the detector forgets its reference
  step(point) -> verdict     one call per check point, in order

  SLIP      the cube has moved in the gripper by more than the flag limits (plan section 2.4: 1.5 mm or 3 degrees) since the
            reference of THIS grasp, measured in THIS point's images
  OK        measured, and below both limits
  UNKNOWN   not measured, no valid pose, or this point only set the reference

It judges single steps. Pending flags, confirmation, the handoff ban and the stop belong to ``loop_monitor``. A ``SlipPoint`` holds
nothing from the simulator: the commanded pose of the holding gripper, the cube pose measured in the images, and the image hashes.

``Step18Detector`` adapts ``perception/slip.py`` (D47 step 18). That class has a pending rule of its own; the adapter uses only its
measurement of the single step, so the rule exists once.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

OK, SLIP, UNKNOWN = "OK", "SLIP", "UNKNOWN"
VERDICTS = (OK, SLIP, UNKNOWN)


@dataclass(frozen=True)
class SlipPoint:
    grasp: int                    # 0 at the start of the tour, +1 at every handoff
    holder: str                   # "A" or "B"
    gripper: tuple | None         # (R, t) commanded pose of the holding gripper, robot base frame
    cube: tuple | None            # (R, t) of the cube from the images, same frame; None: no pose
    images: tuple                 # SHA-256 of the images behind ``cube``


class SlipDetector(Protocol):
    def new_grasp(self, grasp: int, holder: str) -> None: ...

    def step(self, point: SlipPoint) -> str: ...


class Step18Detector:
    def __init__(self, config=None):
        from rubiknetic.perception import slip
        self._slip, self._config = slip, config if config is not None else slip.SlipConfig()
        self._m = None

    def new_grasp(self, grasp: int, holder: str) -> None:
        self._m = self._slip.SlipMonitor(self._config)

    def step(self, point: SlipPoint) -> str:
        if self._m is None:
            self.new_grasp(point.grasp, point.holder)
        if point.gripper is None or point.cube is None:
            return UNKNOWN
        d = self._m.update(self._slip.CheckPoint(point.grasp, point.gripper, point.cube, "|".join(point.images)))
        if d.moved_mm is None:
            return UNKNOWN
        return SLIP if d.flagged else OK


class ScriptedDetector:
    """For tests: returns the given verdicts in order, then UNKNOWN."""

    def __init__(self, verdicts=()):
        self.verdicts, self.grasps = list(verdicts), []

    def new_grasp(self, grasp: int, holder: str) -> None:
        self.grasps.append((grasp, holder))

    def step(self, point: SlipPoint) -> str:
        return self.verdicts.pop(0) if self.verdicts else UNKNOWN
