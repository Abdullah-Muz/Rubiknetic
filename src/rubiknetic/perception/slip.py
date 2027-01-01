"""Slip monitor for the cube in the holding gripper (DEVELOPMENT, UNSCORED; D47 step 18, 2026-12-22; protocol
experiments/D47_g5_perception/STEP18_PROTOCOL.md; rules from PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md sections 2.3 and 2.4).
numpy only; nothing in the package imports this module.

Input per check point: grasp number, cube pose estimated from images (or None), pose of the holding gripper, and an
identity of the images used. No simulator value is an input.

The pose of the gripper is the one worked out from the JOINT ANGLES at that check point, at every check point. Until 2026-12-31 this
text said "commanded". Since arm A aims (P-289) its hand stands up to 1 deg beside the plan and the cube goes with it, so the planned
pose at one check point and the real one at another would look like a turn of the cube that is none. The code is unchanged.

Measure: the cube pose in the gripper frame, compared with the first valid check point of the same grasp (the reference).
Flag: the cube centre moved by more than ``flag_mm`` or the cube turned by more than ``flag_deg``.

Rules:
 1. First valid check point of a grasp: reference only, UNKNOWN (nothing to compare with yet).
 2. Below both limits and no warning pending: OK.
 3. First flag: a warning is pending, verdict UNKNOWN. A handoff or regrasp is forbidden.
 4. Second flag in the same grasp, from other images: SLIP, SAFE_STOP (recovery is tier 1, stop only).
 5. A missing or invalid pose is UNKNOWN. It never clears a warning.
 6. A new grasp while a warning is pending: SAFE_STOP for good. The warning is kept; no later check can turn it into OK.
 7. A check below the limits while a warning is pending: the plan reads "confirmed within the same grasp or ends in SAFE_STOP", so
    the warning stays. ``clear_on_second_ok=True`` clears it instead (from other images only); off by default.
 8. Images already used for the warning are no second observation.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

OK, SLIP, UNKNOWN = "OK", "SLIP", "UNKNOWN"


@dataclass(frozen=True)
class SlipConfig:
    flag_mm: float = 1.5                 # plan section 2.4
    flag_deg: float = 3.0
    clear_on_second_ok: bool = False     # rule 7


@dataclass(frozen=True)
class CheckPoint:
    grasp: int
    gripper: tuple                       # (R, t) gripper pose from the joint angles, robot base frame
    cube: tuple | None                   # (R, t) from images in the same frame; None: no pose
    images: str                          # identity of the images behind ``cube``


@dataclass(frozen=True)
class SlipDecision:
    verdict: str
    flagged: bool                        # this check point is over a limit
    pending: bool                        # an unconfirmed warning exists
    handoff_allowed: bool
    safe_stop: bool
    moved_mm: float | None = None
    turned_deg: float | None = None
    why: str = ""


def _valid(p) -> bool:
    if p is None:
        return False
    R, t = np.asarray(p[0], float), np.asarray(p[1], float)
    return bool(R.shape == (3, 3) and t.shape == (3,) and np.isfinite(R).all() and np.isfinite(t).all()
                and np.abs(R @ R.T - np.eye(3)).max() < 1e-3 and np.linalg.det(R) > 0)


def in_gripper(gripper, cube) -> tuple[np.ndarray, np.ndarray]:
    Rg, tg = np.asarray(gripper[0], float), np.asarray(gripper[1], float)
    return Rg.T @ np.asarray(cube[0], float), Rg.T @ (np.asarray(cube[1], float) - tg)


def change(a, b) -> tuple[float, float]:
    """(movement of the cube centre [mm], rotation [deg]) between two poses."""
    d = np.asarray(b[0]) @ np.asarray(a[0]).T
    s = np.linalg.norm([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / 2
    return float(1e3 * np.linalg.norm(np.asarray(b[1]) - np.asarray(a[1]))), float(np.degrees(np.arctan2(s, (np.trace(d) - 1) / 2)))


class SlipMonitor:
    def __init__(self, cfg: SlipConfig = SlipConfig()):
        self.cfg = cfg
        self.grasp: int | None = None
        self.reference = None
        self.pending = False
        self.stopped = False
        self.slip = False
        self._pending_images: str | None = None

    def _out(self, verdict: str, why: str, flagged: bool = False, moved=None, turned=None) -> SlipDecision:
        return SlipDecision(verdict, flagged, self.pending, not (self.pending or self.stopped), self.stopped, moved, turned, why)

    def request_handoff(self) -> SlipDecision:
        """To be asked before every handoff or regrasp. With a pending warning the answer is SAFE_STOP."""
        if self.pending:
            self.stopped = True
            return self._out(UNKNOWN, "handoff asked while a slip warning is pending: SAFE_STOP")
        if self.stopped:
            return self._out(SLIP if self.slip else UNKNOWN, "stopped")
        return self._out(UNKNOWN, "no warning pending")

    def update(self, c: CheckPoint) -> SlipDecision:
        if self.grasp is None:
            self.grasp = c.grasp
        if c.grasp != self.grasp:                                        # rule 6
            if self.pending:
                self.stopped = True
            self.grasp, self.reference = c.grasp, None
        if self.stopped:
            return self._out(SLIP if self.slip else UNKNOWN,
                             "slip confirmed" if self.slip else "new grasp or handoff with a pending slip warning: SAFE_STOP")
        if not _valid(c.gripper) or not _valid(c.cube):                  # rule 5
            return self._out(UNKNOWN, "no valid pose")
        q = in_gripper(c.gripper, c.cube)
        if self.reference is None:                                       # rule 1
            self.reference = q
            return self._out(UNKNOWN, "reference of this grasp")
        moved, turned = change(self.reference, q)
        flagged = moved > self.cfg.flag_mm or turned > self.cfg.flag_deg
        if self.pending and c.images == self._pending_images:            # rule 8
            return self._out(UNKNOWN, "same images as the warning", flagged, moved, turned)
        if flagged and self.pending:                                     # rule 4
            self.slip, self.pending, self.stopped = True, False, True
            return self._out(SLIP, "slip confirmed", True, moved, turned)
        if flagged:                                                      # rule 3
            self.pending, self._pending_images = True, c.images
            return self._out(UNKNOWN, "slip warning, not confirmed yet", True, moved, turned)
        if self.pending:                                                 # rule 7
            if not self.cfg.clear_on_second_ok:
                return self._out(UNKNOWN, "below the limits, but the warning is not confirmed", False, moved, turned)
            self.pending, self._pending_images = False, None
        return self._out(OK, "", False, moved, turned)
