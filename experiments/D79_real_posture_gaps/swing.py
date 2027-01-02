"""D79: the one free motion of arm B, and where it stood, from what the records hold (UNSCORED; numpy; no MuJoCo).

Arm B's program holds the place of its hand and the direction of its axis, five things; the last joint is told its angle. So of the arm's posture one thing is left open: the swing of the elbow, which also rolls the hand about its axis.
The records hold the cube's place in both hands at the end of every phase, from which the hand of B against the hand of A follows, the cube dropping out. With arm A's hand where the plan has it, arm B's roll is known, and with it the swing: six equations, six joints.
Nothing of the force law or of friction is used here.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path[:0] = [str(E / "D78_square_hand"), str(E / "D77_turn_rca")]
import moves as M  # noqa: E402

STEP = np.radians(2.0)


def free(arm, q) -> tuple:
    """(the motion of joints 1 to 6 that moves neither place nor axis, length 1, its sign so that the hand rolls forward about its own axis; degrees of roll per degree of it)."""
    _, R, Jp, Jr = arm(q)
    P = np.eye(3) - np.outer(R[:, 2], R[:, 2])
    n = np.linalg.svd(np.r_[Jp, 0.3 * P @ Jr])[2][-1]
    roll = float(R[:, 2] @ Jr @ n)
    return (n, roll) if roll >= 0 else (-n, -roll)


def put(arm, q, p0, axis, rounds=4):
    q = q.copy()
    for _ in range(rounds):
        p, R, Jp, Jr = arm(q)
        P = np.eye(3) - np.outer(R[:, 2], R[:, 2])
        q[:6] += np.linalg.pinv(np.r_[Jp, 0.3 * P @ Jr], rcond=1e-4) @ np.r_[p0 - p, 0.3 * np.cross(R[:, 2], axis)]
    return q


def swung(arm, q, s: float, sign_from=None):
    """Posture ``q`` with the elbow swung by ``s`` radians (length in joints 1 to 6); hand's place and axis and the last joint as they were. ``sign_from``: a motion whose direction counts as forward."""
    q = np.array(q, float)
    p, R, *_ = arm(q)
    n = free(arm, q)[0] if sign_from is None else sign_from
    left = s
    while abs(left) > 1e-12:
        d = float(np.clip(left, -STEP, STEP))
        m = free(arm, q)[0]
        n = m if m @ n > 0 else -m
        q[:6] += d * n
        q = put(arm, q, p, R[:, 2], 2)
        left -= d
    return put(arm, q, p, R[:, 2], 3)


def roll(R, square) -> float:
    """Roll of a hand about its own axis against the square hand, degrees, nearest quarter turn taken out."""
    return float((-M.angle(R, square)[0] + 45) % 90 - 45)


def find(arm, q, square, roll_deg: float, most=1.6):
    """(swing in radians from posture q, posture) at which the hand stands rolled by ``roll_deg`` against the square hand, place, axis and last joint as at q; None if there is none within ``most``."""
    x, now, k, n = np.array(q, float), roll(arm(q)[1], square), 0.0, free(arm, np.array(q, float))[0]
    way = 1.0 if roll_deg >= now else -1.0
    while k < most:
        y = swung(arm, x, way * STEP, n)
        then = roll(arm(y)[1], square)
        if (then - roll_deg) * way >= 0:
            f = (roll_deg - now) / (then - now)
            return way * (k + f * STEP), swung(arm, x, way * f * STEP, n)
        x, now, k = y, then, k + STEP
    return None


def roll_of_B(pose: dict) -> float:
    """Roll of arm B's hand about its own axis against a hand square to arm A's, degrees, from one recorded phase end."""
    A, B = np.asarray(pose["A"]["R"], float), np.asarray(pose["B"]["R"], float)          # the cube in each hand
    S = B @ A.T                                                                           # arm A's hand in arm B's
    return -float(np.degrees(M.rotvec(S @ np.round(S).T))[2])


def points(arm, q) -> np.ndarray:
    """Places of the arm's links in the room, mm."""
    from posture_from_torque import points as P
    return (P(arm, q) * [-1, -1, 1] + [1.0, 0, 0]) * 1e3
