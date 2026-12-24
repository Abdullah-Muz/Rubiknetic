"""D61: kinematics of one xArm7 for the question of the joint ranges (DEVELOPMENT; UNSCORED; 2026-12-24). numpy only, no MuJoCo, nothing read from the robot model.

Lengths and joint axes: UFACTORY's published modified DH parameters of the xArm 7 (mm: 267, 293, 52.5, 342.5, 77.5, 76, 97), written down from memory and therefore
CHECKED against poses stored in the repository before use (``joint_range_study.py kinematics``). The hand (flange to gripper base) is one fixed offset, taken from ONE
stored pose per arm; all other stored poses test it. The base stands 120 mm above the table (also seen from the stored poses).

``solve`` follows ``layout.ik`` step for step (damped least squares, half steps, clipped to the ranges after every step), so it can repeat what the compiler did, and do
the same with other ranges.
"""
from __future__ import annotations

import numpy as np

#: (alpha, a, d) of modified DH, metres
DH = ((0, 0, 0.267), (-1, 0, 0), (1, 0, 0.293), (1, 0.0525, 0), (1, 0.0775, 0.3425), (1, 0, 0), (-1, 0.076, 0.097))
BASE_Z = 0.12                                            # the model's arm stands 120 mm above the table; seen from the stored poses, not published
TWO_PI = 6.28319
#: ranges of the model in use (docs/research/PHASE_2_ROBOT_MODEL_FINDINGS.md, line 28) and of the 1305 data sheet (line 89)
URDF = np.array([(-TWO_PI, TWO_PI), (-2.059, 2.0944), (-TWO_PI, TWO_PI), (-0.19198, 3.927), (-TWO_PI, TWO_PI), (-1.69297, 3.14159), (-TWO_PI, TWO_PI)])
SPEC = URDF.copy()
SPEC[1], SPEC[3] = np.radians((-117, 116)), np.radians((-6, 225))
SPEC[5] = np.radians((-97, 180))
IK_POS, IK_ROT = 1e-4, 0.01                              # reach.py: largest error of an accepted solution (m, degrees)


def rotvec(R: np.ndarray) -> np.ndarray:
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    s, c = np.linalg.norm(v), (np.trace(R) - 1) / 2
    ang = np.arctan2(s, c)
    if s > 1e-9:
        return v / s * ang
    if c > 0:
        return v
    w, u = np.linalg.eigh((R + R.T) / 2)                 # half a turn
    return u[:, np.argmax(w)] * np.pi


def about(axis, ang: float) -> np.ndarray:
    n = np.asarray(axis, float)
    k = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    return np.eye(3) + np.sin(ang) * k + (1 - np.cos(ang)) * k @ k


class Arm:
    def __init__(self, tool_p=np.zeros(3), tool_R=np.eye(3)):
        self.tool_p, self.tool_R = np.asarray(tool_p, float), np.asarray(tool_R, float)

    def chain(self, q):
        """Position, orientation of the hand, and origin and axis of every joint, in the arm's own base."""
        R, p, at, ax = np.eye(3), np.array([0, 0, BASE_Z]), [], []
        for (al, a, d), t in zip(DH, q):
            A = np.array([[1, 0, 0], [0, 0, -al], [0, al, 0]], float) if al else np.eye(3)
            p = p + R @ (np.array([a, 0, 0]) + A @ np.array([0, 0, d]))
            c, s = np.cos(t), np.sin(t)
            at.append(p)
            R = R @ A
            ax.append(R[:, 2])
            R = R @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        return p + R @ self.tool_p, R @ self.tool_R, np.array(at), np.array(ax)

    def fk(self, q):
        return self.chain(q)[:2]

    @classmethod
    def from_pose(cls, q, p, R) -> "Arm":
        p0, R0 = cls().fk(q)
        return cls(R0.T @ (np.asarray(p) - p0), R0.T @ np.asarray(R))

    def solve(self, p, R, q0, ranges, iters: int = 400):
        """(joints, position error in m, angle error in degrees), as ``layout.ik`` from one start."""
        q = np.array(q0, float)
        for _ in range(iters):
            pc, Rc, at, ax = self.chain(q)
            ep, er = p - pc, rotvec(R @ Rc.T)
            if np.linalg.norm(ep) < 1e-6 and np.linalg.norm(er) < 1e-6:
                break
            J = np.vstack([np.cross(ax, pc - at).T, ax.T])
            q = np.clip(q + 0.5 * J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), np.concatenate([ep, er])), ranges[:, 0], ranges[:, 1])
        pc, Rc = self.fk(q)
        return q, float(np.linalg.norm(p - pc)), float(np.degrees(np.linalg.norm(rotvec(R @ Rc.T))))

    def carry(self, q0, Q, C, ranges, n: int = 37):
        """The compiler's carry: the hand turns with the cube about C by the rotation vector Q in ``n`` equal steps. (joints of every step or None, why)."""
        p0, R0 = self.fk(q0)
        ang = np.linalg.norm(Q)
        qs = [np.array(q0, float)]
        for s in np.linspace(0, 1, n)[1:]:
            T = about(Q / ang, s * ang)
            q, ep, er = self.solve(C + T @ (p0 - C), T @ R0, qs[-1], ranges)
            if ep > IK_POS or er > IK_ROT:
                return None, f"no solution at {s:.2f} of the way ({ep * 1000:.2f} mm, {er:.2f} degrees off)"
            qs.append(q)
        return np.array(qs), ""


def outside(q, ranges=SPEC, tol: float = 1e-6) -> np.ndarray:
    """For each row: is any joint outside the ranges?"""
    q = np.atleast_2d(q)
    return ((q < ranges[:, 0] - tol) | (q > ranges[:, 1] + tol)).any(axis=1)
