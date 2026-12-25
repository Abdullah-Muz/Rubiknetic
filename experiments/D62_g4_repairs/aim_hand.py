"""D62, aiming (P-243): what is different in the controller, and nothing else (DEVELOPMENT; UNSCORED; 2026-12-24).

Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot;
it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

``turned`` gets the planned hand pose, the place where the controller believes the cube's centre to be, and the angle out of the table. It reads nothing of the running simulation.
"""
from __future__ import annotations

import numpy as np

LARGEST = 1.0                      # degrees


def small_turn(v) -> np.ndarray:
    a = np.radians(np.asarray(v, float))
    n = np.linalg.norm(a)
    if n == 0.0:
        return np.eye(3)
    k = a / n
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(n) * K + (1 - np.cos(n)) * K @ K


def turned(p, R, centre, hand_deg) -> tuple:
    """The hand pose (p, R) turned by ``hand_deg`` (the hand's own axes) about ``centre``. Angle zero gives back the very same objects, so that not a bit changes."""
    v = np.asarray(hand_deg, float)
    if v.shape != (3,) or not np.isfinite(v).all() or np.linalg.norm(v) > LARGEST + 1e-3 or abs(v[2]) > 1e-9:
        raise ValueError(f"angle {hand_deg}")
    if not v.any():
        return p, R
    T = R @ small_turn(v) @ R.T
    return centre + T @ (p - centre), T @ R
