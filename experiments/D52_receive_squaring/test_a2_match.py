"""Unit tests of a2_match.py (option A2 correction math) with synthetic joint states: a synthetic 7-joint serial chain
(xArm7-like modified-DH offsets; exact link values do not matter) gives both arms' gripper orientations and B's J7
axis from joint angles, as the simulator's FK does. No MuJoCo, no simulation, no cube. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D52_receive_squaring/test_a2_match.py
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a2_match as AM  # noqa: E402

# xArm7-like modified DH (alpha_i-1 [deg], a_i-1 [m], d_i [m]); synthetic: only the structure (7 revolute joints, J7
# about the flange z axis) matters for these tests
DH = [(0, 0, 0.267), (-90, 0, 0), (90, 0, 0.293), (90, 0.0525, 0), (90, 0.0775, 0.3425), (90, 0, 0), (-90, 0.076, 0.097)]


def rx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def fk(q, mount=np.eye(3), tool=np.eye(3)):
    """(R_gripper, j7_axis_world) of the synthetic chain at joints q: mount rotation, 7 modified-DH links, then a
    fixed tool rotation (gripper frame relative to the flange)."""
    R = np.array(mount, float)
    axis7 = None
    for i, ((al, _a, _d), qi) in enumerate(zip(DH, q)):
        R = R @ rx(np.radians(al))
        if i == 6:
            axis7 = R[:, 2].copy()                   # joint 7 rotates about this frame's z
        R = R @ rz(qi)
    return R @ tool, axis7


RNG = np.random.default_rng(52001)


def layout(qB, delta_deg, eps_deg, Q, qA, toolB=np.eye(3)):
    """A synthetic two-arm layout: A's mount is chosen so that, at joints qA, A's gripper orientation is B's gripper
    (at qB with J7 advanced by delta) times a small tilt eps about B's x axis times the grasp-pair relation Q."""
    qBd = np.array(qB, float).copy()
    qBd[6] += np.radians(delta_deg)
    RBd, _ = fk(qBd, tool=toolB)
    target = RBd @ rx(np.radians(eps_deg)) @ Q
    RA_local, _ = fk(qA)
    mountA = target @ RA_local.T
    return mountA


def residual_deg(RA, RB):
    _, e = AM.nearest_axis_rotation(RB.T @ RA)
    return np.degrees(e)


def test_24_axis_rotations_distinct_proper():
    assert len(AM.AXIS_ROTS) == 24
    assert len({tuple(Q.astype(int).ravel()) for Q in AM.AXIS_ROTS}) == 24
    for Q in AM.AXIS_ROTS:
        assert np.allclose(Q @ Q.T, np.eye(3)) and np.isclose(np.linalg.det(Q), 1.0)


@pytest.mark.parametrize("i", range(24))
def test_nearest_axis_rotation_recovers_small_error(i):
    Q = AM.AXIS_ROTS[i]
    w = RNG.normal(size=3)
    w = w / np.linalg.norm(w) * np.radians(RNG.uniform(0.1, 8.0))
    E = rx(w[0]) @ ry(w[1]) @ rz(w[2])
    Qn, e = AM.nearest_axis_rotation(E @ Q)
    assert np.allclose(Qn, Q)
    assert np.allclose(AM.rotvec(E), e, atol=1e-12)


@pytest.mark.parametrize("delta", [-3.0, -1.52, -0.4, 0.4, 1.52, 3.0])
def test_roll_correction_from_joint_states_removes_z_mismatch(delta):
    for _ in range(5):
        qB, qA = RNG.uniform(-2, 2, 7), RNG.uniform(-2, 2, 7)
        Q = AM.AXIS_ROTS[RNG.integers(24)]
        eps = RNG.uniform(-1.0, 1.0)
        mountA = layout(qB, delta, eps, Q, qA)
        RA, _ = fk(qA, mount=mountA)
        RB, ax7 = fk(qB)
        before = residual_deg(RA, RB)
        assert abs(before[2] - delta) < 0.02 and abs(before[0] - eps) < 0.02    # mis_BA_z = delta, x = eps
        c = AM.roll_correction(RA, RB, ax7)
        assert c["act"] and abs(c["dq7_deg"] - delta) < 0.02
        assert [list(r) for r in c["Q"]] == Q.astype(int).tolist()
        q1 = qB.copy()
        q1[6] += c["dq7_rad"]                        # B rolls J7 by dq7 (what the patch commands)
        RB1, _ = fk(q1)
        after = residual_deg(RA, RB1)
        assert abs(after[2]) < 0.01, (before, after)
        # the roll touches z only (up to the second-order cross term delta * eps / 2 on y, <= 0.03 deg here)
        assert abs(after[0] - before[0]) < 0.02 and abs(after[1] - before[1]) < 0.05


def test_tool_tilt_off_j7_two_iterations_converge():
    """B's gripper z 1 deg off the J7 axis (a tool tilt): one step leaves a small coupling; two iterations remove it."""
    toolB = rx(np.radians(1.0)) @ ry(np.radians(-0.7))
    qB, qA = RNG.uniform(-2, 2, 7), RNG.uniform(-2, 2, 7)
    mountA = layout(qB, 2.5, 0.8, AM.AXIS_ROTS[7], qA, toolB=toolB)
    RA, _ = fk(qA, mount=mountA)
    q = qB.copy()
    hist = []
    for _ in range(AM.ITERS):
        RB, ax7 = fk(q, tool=toolB)
        c = AM.roll_correction(RA, RB, ax7)
        hist.append(c["mis_BA_deg"][2])
        q[6] += c["dq7_rad"]
    RB, _ = fk(q, tool=toolB)
    hist.append(residual_deg(RA, RB)[2])
    assert abs(hist[0]) > 2.0 and abs(hist[-1]) < 0.02, hist


def test_imperfect_j7_servo_two_iterations_meet_prestated_bound():
    """J7 reaches only 70 % of each commanded change (a soft servo / compliance): after ITERS = 2 iterations the
    remaining mismatch is 9 % of the start, inside the pre-stated |mis_BA_z| <= 0.4 deg for the largest PR2/D10
    straddle values (<= 2.5 deg)."""
    qB, qA = RNG.uniform(-2, 2, 7), RNG.uniform(-2, 2, 7)
    mountA = layout(qB, 2.5, -0.5, AM.AXIS_ROTS[3], qA)
    RA, _ = fk(qA, mount=mountA)
    q = qB.copy()
    for _ in range(AM.ITERS):
        RB, ax7 = fk(q)
        q[6] += 0.7 * AM.roll_correction(RA, RB, ax7)["dq7_rad"]
    RB, _ = fk(q)
    z = residual_deg(RA, RB)[2]
    assert abs(z - 0.09 * 2.5) < 0.02 and abs(z) <= 0.4


def test_large_mismatch_not_acted_on():
    qB, qA = RNG.uniform(-2, 2, 7), RNG.uniform(-2, 2, 7)
    mountA = layout(qB, AM.ROLL_MAX_DEG + 0.5, 0.0, AM.AXIS_ROTS[0], qA)
    RA, _ = fk(qA, mount=mountA)
    RB, ax7 = fk(qB)
    c = AM.roll_correction(RA, RB, ax7)
    assert not c["act"] and abs(c["dq7_deg"]) > AM.ROLL_MAX_DEG


def test_axis_sign_follows_measured_j7_axis():
    """The same mismatch with the J7 axis reported reversed gives the opposite joint change (the joint convention comes
    from the measured axis, not from an assumed sign)."""
    qB, qA = RNG.uniform(-2, 2, 7), RNG.uniform(-2, 2, 7)
    mountA = layout(qB, 1.2, 0.3, AM.AXIS_ROTS[11], qA)
    RA, _ = fk(qA, mount=mountA)
    RB, ax7 = fk(qB)
    c1, c2 = AM.roll_correction(RA, RB, ax7), AM.roll_correction(RA, RB, -ax7)
    assert np.isclose(c1["dq7_rad"], -c2["dq7_rad"])


def test_a_target_orientation():
    RB, _ = fk(RNG.uniform(-2, 2, 7))
    Q = AM.AXIS_ROTS[5]
    nominal = RB @ Q
    R_grasp = nominal @ ry(np.radians(1.4)) @ rz(np.radians(-0.6))   # compiled grasp, off B's measured gripper
    r = AM.a_target_orientation(RB, R_grasp)
    assert r["act"] and np.allclose(r["R"], nominal)
    assert abs(r["change_deg"] - np.degrees(np.linalg.norm(AM.rotvec(ry(np.radians(1.4)) @ rz(np.radians(-0.6)))))) < 1e-9
    far = nominal @ rx(np.radians(AM.A_TARGET_MAX_DEG + 1.0))
    r2 = AM.a_target_orientation(RB, far)
    assert not r2["act"] and np.allclose(r2["R"], far)


FORBIDDEN = {"core", "cubie", "cub", "ro", "observe", "poses", "tip_forces", "rel", "lattice_residual_deg", "dpose",
             "mark", "magnet_stats", "mark_stage", "infer_move", "obs", "obs0", "obs1", "expect", "turn_audit"}


def test_helpers_name_no_cube_state_source():
    """Same forbidden set as tests/test_d28_seq_tour_static.py: the helper module never names a cube-state source and
    imports numpy and itertools only."""
    tree = ast.parse((HERE / "a2_match.py").read_text(encoding="utf-8"))
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            names.add(n.id)
        elif isinstance(n, ast.Attribute):
            names.add(n.attr)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            names.add(n.value)
    assert not names & FORBIDDEN
    mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert mods <= {"itertools", "numpy", "__future__"}, mods


def test_rotvec_whole_range_and_half_turns():
    """rotvec is right up to pi (a half turn about any axis, and just below); nearest_axis_rotation never takes a
    candidate 180 deg away (rz(d) rx(pi) is an exact half turn, whose antisymmetric part is zero)."""
    for _ in range(50):
        n = RNG.normal(size=3)
        n /= np.linalg.norm(n)
        for a in (np.pi, np.pi - 1e-4, np.pi - 2e-3, 2.0, 1e-3):
            K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
            R = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
            v = AM.rotvec(R)
            assert np.isclose(np.linalg.norm(v), a, atol=1e-9)
            assert np.allclose(v, n * a, atol=1e-6) or (np.isclose(a, np.pi) and np.allclose(v, -n * a, atol=1e-6))
    for d in (0.4, 4.5, -3.0):
        Qn, e = AM.nearest_axis_rotation(rz(np.radians(d)))
        assert np.allclose(Qn, np.eye(3)) and np.allclose(np.degrees(e), [0, 0, d])
