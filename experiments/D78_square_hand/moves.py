"""D78: what is different in the copies, as plain reckoning (numpy only; nothing here knows the simulation).

Squaring is the robot's own: arm B's joint angles give its hand (forward kinematics), the plan gives how the hand should stand, the last joint turns by the difference. Taking away the cube's lean is NOT the robot's: it sets the state of the
simulated cube by hand, a diagnosis only, as in P-233.
"""
from __future__ import annotations

import numpy as np

SQUARE_S, REST_S = 1.0, 0.3                 # seconds for the motion, and of rest after it; the copy without squaring waits as long
LARGEST_DEG = 10.0                          # more than this is not a small correction: nothing is turned, the copy says so
AXIS_DEG = 3.0                              # so far may the hand's axis stand off the plan's; otherwise the angle about it means little
LIMITS_DEG, MARGIN_DEG = (-360.0, 360.0), 5.0  # the last joint of the xArm7 (model file: 6.28319 rad), and what must be left of it during the whole turn


def angle(R_hand, R_plan) -> tuple[float, float]:
    """(degrees by which the last joint must turn so that the hand stands as planned, degrees between the two axes). The hand's axis is the last joint's axis."""
    S = np.asarray(R_hand, float).T @ np.asarray(R_plan, float)
    return float(np.degrees(np.arctan2(S[1, 0] - S[0, 1], S[0, 0] + S[1, 1]))), float(np.degrees(np.arccos(np.clip(S[2, 2], -1, 1))))


def refused(turn_deg: float, axis_deg: float, q7_deg: float, roll_deg: float) -> str | None:
    """Why the last joint is not turned. ``roll_deg``: the roll of the turn that follows, with its sign at the joint."""
    if not np.isfinite([turn_deg, axis_deg, q7_deg, roll_deg]).all():
        return "a number is missing"
    if abs(turn_deg) > LARGEST_DEG:
        return "the angle is too large"
    if axis_deg > AXIS_DEG:
        return "the hand's axis is not the plan's"
    way = (q7_deg, q7_deg + turn_deg, q7_deg + turn_deg + roll_deg)
    if min(way) < LIMITS_DEG[0] + MARGIN_DEG or max(way) > LIMITS_DEG[1] - MARGIN_DEG:
        return "the last joint would come too close to its limit"
    return None


def profile(start: float, by: float, n: int, T: float):
    """Angle, speed and acceleration of the last joint at every step: one half of a cosine, as every other motion of the program."""
    for k in range(1, n + 1):
        ph = np.pi * k / n
        yield start + by * (0.5 - 0.5 * np.cos(ph)), by * np.pi / (2 * T) * np.sin(ph), by * np.pi ** 2 / (2 * T ** 2) * np.cos(ph)


def rotvec(R) -> np.ndarray:
    """Rotation vector (radians) of a turn well below 180 degrees."""
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    s = np.linalg.norm(v)
    return v if s < 1e-12 else v / s * np.arctan2(s, (np.trace(R) - 1) / 2)


def turn(v) -> np.ndarray:
    a = float(np.linalg.norm(v))
    if a < 1e-15:
        return np.eye(3)
    k = np.asarray(v, float) / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def crooked(R_A, R_cube) -> np.ndarray:
    """The cube's crookedness in arm A's hand, degrees; third number: the lean about the turn's axis."""
    S = np.asarray(R_A, float).T @ np.asarray(R_cube, float)
    return np.degrees(rotvec(S @ np.round(S).T))


def without_lean(R_A, R_cube) -> np.ndarray:
    """The cube's new orientation: the same tilt across the axis of arm A's hand, no lean about it. Turned about the cube's own centre."""
    R_A = np.asarray(R_A, float)
    S = R_A.T @ np.asarray(R_cube, float)
    w = rotvec(S @ np.round(S).T)
    return R_A @ turn(np.array([w[0], w[1], 0.0])) @ turn(-w) @ S


def to_quat(R) -> np.ndarray:
    """w, x, y, z with w not negative."""
    K = np.array([[R[0, 0] - R[1, 1] - R[2, 2], 0, 0, 0], [R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0, 0], [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1], 0],
                  [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], R[0, 0] + R[1, 1] + R[2, 2]]]) / 3
    x = np.linalg.eigh(K)[1][:, -1]
    q = np.array([x[3], x[0], x[1], x[2]])
    return -q if q[0] < 0 else q


def from_quat(q) -> np.ndarray:
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
