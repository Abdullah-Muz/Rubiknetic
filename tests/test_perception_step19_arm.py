"""D47 step 19 (DEVELOPMENT, UNSCORED): arm A's kinematics without MuJoCo against the stored grasp solutions."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "D47_g5_perception"))
import step19_arm as A  # noqa: E402

try:
    ARM = A.Arm()
except StopIteration:
    pytest.skip("robot model file not present (third_party_cad is not in git)", allow_module_level=True)
IK = A.stored()


def _ang(R, S):
    d = R @ S.T
    return np.degrees(np.linalg.norm([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / 2) + (0 if np.trace(d) > 1 else 180)


def test_stored_grasp_of_arm_a():
    (R, t), _ = ARM.fk(np.array(IK["A"]["q"]))
    assert np.linalg.norm(t - IK["A"]["gripper_base"]) < 1e-5
    assert _ang(R, np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])) < 1e-3
    assert abs(ARM.margin_deg(np.array(IK["A"]["q"])) - IK["A"]["limit_margin_deg"]) < 0.01


def test_stored_grasp_of_arm_b():
    (R, t), _ = ARM.fk(np.array(IK["B"]["q"]))
    Z = np.diag([-1.0, -1, 1])
    t = Z @ (t + A.B_SHIFT * R[:, 2]) + [1.0, 0, 0]
    assert np.linalg.norm(t - IK["B"]["gripper_base"]) < 1e-5
    assert _ang(Z @ R @ Z, np.array([[0, 0, -1.0], [0, 1, 0], [1, 0, 0]])) < 1e-3          # rolled by 180 deg, as recorded


def test_inverse_finds_a_pose_and_respects_limits():
    q = np.array(IK["A"]["q"]) + [0.2, 0.1, -0.1, 0.2, 0.1, -0.2, 0.3]
    (R, t), _ = ARM.fk(q)
    s, ep, er = ARM.ik(R, t, IK["A"]["q"])
    (R2, t2), _ = ARM.fk(s)
    assert ep < 1e-6 and er < 1e-6 and np.linalg.norm(t2 - t) < 1e-6 and ARM.margin_deg(s) >= 0
    assert ARM.ik(R, t + [2.0, 0, 0], q)[1] > 0.5                          # far away: not reached, and it says so


def test_coarse_clearance_sees_the_stand_and_the_table():
    b = A.b_away_points(ARM)
    q = np.array(IK["A"]["q"])
    (R, t), _ = ARM.fk(q)
    assert min(A.clearance(ARM, q, b).values()) > 0
    low, ep, _ = ARM.ik(R, t - [0, 0, 0.06], q)
    assert ep < 1e-6 and A.clearance(ARM, low, b)["stand"] < 0
