"""Tests for the D47 step-11 real-pose evaluation harness (``experiments/D47_g5_perception/real_pose_eval.py``;
UNSCORED G5 groundwork, 2026-12-19): the independent facelet-from-pose ground truth, the qpos separation (the cube's
simulated pose never reaches a runtime function), the instant-selection rule and the robot belief tracker.

Synthetic poses only: a small MJCF with the tour model's joint and body names (built here, no scene code), plus one
check on the D47 scene model itself (``two_arm.build``; skipped if that scene cannot be built here). No render, no
physics step."""
from __future__ import annotations

import ast
import inspect
import sys
from pathlib import Path

import mujoco
import numpy as np
import pytest

from rubiknetic.cube_logic import HOME_POSITIONS, GeometricCube, random_scramble
from rubiknetic.cube_logic.notation import FACE_NORMAL
from rubiknetic.perception import facelets as FL

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "D47_g5_perception"))
import real_pose_eval as RPE  # noqa: E402

PITCH = 0.019


def _mini_xml() -> str:
    cubies = []
    for h in HOME_POSITIONS:
        name = RPE.cubie_body_name(h)
        if np.count_nonzero(h) == 1:
            j = f'<joint name="{name}_j" type="hinge" axis="{h[0]} {h[1]} {h[2]}"/>'
        else:
            j = f'<joint name="{name}_j" type="ball"/>'
        p = np.array(h) * PITCH
        cubies.append(f'<body name="{name}">{j}<geom type="box" size="0.009 0.009 0.009" '
                      f'pos="{p[0]} {p[1]} {p[2]}" mass="0.005"/></body>')
    arm = ('<body name="{p}link_base" pos="{x} 0 0"><joint name="{p}joint1" type="hinge" axis="0 0 1"/>'
           '<joint name="{p}joint2" type="hinge" axis="0 1 0"/><geom type="box" size="0.02 0.02 0.02" mass="1"/>'
           '<body name="{p}xarm_gripper_base_link" pos="0.25 0 0.3"><joint name="{p}left_driver_joint" '
           'type="hinge" axis="1 0 0"/><geom type="box" size="0.01 0.01 0.01" mass="0.1"/></body></body>')
    return ('<mujoco><worldbody>' + arm.format(p="", x=0.0) + arm.format(p="B_", x=1.0)
            + '<body name="stand"><joint name="stand_z" type="slide" axis="0 0 1"/>'
              '<geom type="box" size="0.02 0.02 0.02" mass="1"/></body>'
            + '<body name="core" pos="0.5 0 0.3"><freejoint name="core_free"/><geom type="sphere" size="0.004" '
              'mass="0.01"/>' + "".join(cubies) + '</body></worldbody></mujoco>')


@pytest.fixture(scope="module")
def mini():
    return mujoco.MjModel.from_xml_string(_mini_xml())


def _quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(R, float).ravel())
    return q


def _axis_rot(axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    th = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def _pose(m, g: GeometricCube, core_R=np.eye(3), core_t=(0.5, 0, 0.3), extra=None, robot=None):
    """Full qpos: cube posed as ``g`` (cubie rotations about the core, as render_probe.set_cubies), whole cube at
    (core_R, core_t), optional extra per-cubie rotation {home: R} (layer misalignment), robot joints {name: value}."""
    q = m.qpos0.copy()
    adr = m.jnt_qposadr[m.joint("core_free").id]
    q[adr:adr + 3] = core_t
    q[adr + 3:adr + 7] = _quat(core_R)
    for i, h in enumerate(HOME_POSITIONS):
        R = g.rotations[i].astype(float)
        if extra and h in extra:
            R = extra[h] @ R
        a = m.jnt_qposadr[m.joint(RPE.cubie_body_name(h) + "_j").id]
        if np.count_nonzero(h) == 1:
            ax = np.array(h, float)
            q[a] = np.arctan2(0.5 * ax @ [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]],
                              0.5 * (np.trace(R) - 1))
        else:
            q[a:a + 4] = _quat(R)
    for name, v in (robot or {}).items():
        q[m.jnt_qposadr[m.joint(name).id]] = v
    return q


# ------------------------------------------------------------------------------------------------ conventions
def test_facelet_order_and_names_match_the_package_and_oracle():
    assert RPE.facelet_order() == list(FL.SLOTS)
    assert {k: tuple(v) for k, v in RPE.FACE_NORMALS.items()} == {k: tuple(v) for k, v in FACE_NORMAL.items()}
    assert set(RPE.home_positions()) == set(tuple(h) for h in HOME_POSITIONS)
    from rubiknetic.cube_physics.m1_model import cubie_name
    assert all(RPE.cubie_body_name(h) == cubie_name(h) for h in HOME_POSITIONS)


# ------------------------------------------------------------------------------------------------ ground truth
def test_truth_matches_cube_logic_for_scrambles_and_whole_cube_orientations(mini):
    tm = RPE.TruthModel(mini)
    lay = RPE.qpos_layout(mini)
    rng = np.random.default_rng(11)
    for s in range(8):
        g = GeometricCube().apply_all(list(random_scramble(25, 4100 + s)))
        want = "".join(FL.from_geometric(g))
        for core_R in (np.eye(3), _axis_rot((0, 1, 0), 90), _axis_rot((1, 1, 0), 37)):
            noise = {h: _axis_rot(rng.normal(size=3), 3.0) for h in HOME_POSITIONS}      # 3 deg per cubie
            q = _pose(mini, g, core_R, extra=noise)
            _, cube = RPE.split_qpos(lay, q)
            gt = tm.truth_facelets(cube)
            assert gt["problem"] is None and gt["facelets"] == want
            assert 2.0 < gt["max_lattice_dev_deg"] < 3.5
            assert np.allclose(gt["core_R"], core_R, atol=1e-9)


def test_truth_is_undefined_for_a_layer_far_from_the_lattice(mini):
    tm = RPE.TruthModel(mini)
    lay = RPE.qpos_layout(mini)
    g = GeometricCube()
    up = [h for h in HOME_POSITIONS if h[2] == 1]
    for deg, defined in ((5.0, True), (20.0, False)):
        q = _pose(mini, g, extra={h: _axis_rot((0, 0, 1), deg) for h in up})
        gt = tm.truth_facelets(RPE.split_qpos(lay, q)[1])
        assert (gt["facelets"] is not None) == defined
        if defined:
            assert gt["facelets"] == "".join(FL.SOLVED_FACELETS)
        else:
            assert "lattice" in gt["problem"]


def test_truth_on_the_d47_scene_model_agrees_with_the_d47_label_routes():
    try:
        import render_probe as RP
        m, p, info, *_ = RP.TA.build(1.0, 0.30, 0.8)
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"D47 scene not buildable here: {type(e).__name__}")
    from rubiknetic.perception.cube_model import CubeDesign
    design = CubeDesign(float(p.pitch), float(p.gap), float(RP.TA.STICKER_HALF), float(RP.TA.STICKER_T))
    d = mujoco.MjData(m)
    tm, lay = RPE.TruthModel(m), RPE.qpos_layout(m)
    adr = m.jnt_qposadr[m.joint("core_free").id]
    for s, o in zip(range(4), RP.ORIENT.values()):
        g = GeometricCube().apply_all(list(random_scramble(20, 4200 + s)))
        d.qpos[:] = m.qpos0
        mujoco.mj_forward(m, d)
        R0 = d.xmat[m.body("core").id].reshape(3, 3).copy()
        d.qpos[adr + 3:adr + 7] = RP.quat(o @ R0)
        RP.set_cubies(m, d, g)
        mujoco.mj_forward(m, d)
        a, b = RP.labels_from_cubies(m, d, design.pitch), RP.labels_from_stickers(m, d, design)
        gt = tm.truth_facelets(RPE.split_qpos(lay, d.qpos.copy())[1])
        assert gt["facelets"] == "".join(a) == "".join(b) == "".join(FL.from_geometric(g))


# ------------------------------------------------------------------------------------------------ separation
def test_split_qpos_cuts_robot_and_cube_columns(mini):
    lay = RPE.qpos_layout(mini)
    q = np.arange(mini.nq, dtype=float)
    robot, cube = RPE.split_qpos(lay, q)
    assert not any(k.startswith(("core_free", "cubie_")) for k in robot)
    assert set(robot) == {"joint1", "joint2", "left_driver_joint", "B_joint1", "B_joint2", "B_left_driver_joint",
                          "stand_z"}
    assert len(cube) == 7 + 6 * 1 + 20 * 4
    assert sorted(list(lay.cube_cols) + [a for _, a in lay.robot]) == list(range(mini.nq))
    with pytest.raises(ValueError):
        RPE.split_qpos(lay, q[:-1])


def test_poison_cube_columns_change_no_runtime_input(mini):
    """Replacing the cube's columns by garbage leaves every runtime input (robot joint states, gripper FK, beliefs)
    bit-identical; changing a robot joint (positive control) changes the belief."""
    lay = RPE.qpos_layout(mini)
    rng = np.random.default_rng(5)
    phases = ["pre", "H0", "H0", "C2_carry", "C2_carry", "H3_1", "H3_1", "H6_1", "H6_1"]
    g = GeometricCube().apply_all(list(random_scramble(20, 77)))
    traj = [_pose(mini, g, robot={"joint1": 0.1 * k, "B_joint2": -0.05 * k, "stand_z": -0.01}) for k in range(9)]
    poisoned = [q.copy() for q in traj]
    for q in poisoned:
        q[list(lay.cube_cols)] = rng.normal(size=len(lay.cube_cols))
    fk = RPE.GripperFK(mini)
    prior = RPE.setup_prior(mini)

    def runtime(poses):
        js = [RPE.split_qpos(lay, q)[0] for q in poses]
        gp = [fk.poses(j) for j in js]
        return js, gp, RPE.track_beliefs(gp, phases, *prior)

    js0, gp0, b0 = runtime(traj)
    js1, gp1, b1 = runtime(poisoned)
    assert js0 == js1
    for a, b in zip(gp0, gp1):
        for k in ("A", "B"):
            assert np.array_equal(a[k][0], b[k][0]) and np.array_equal(a[k][1], b[k][1])
    for a, b in zip(b0, b1):
        assert (a is None and b is None) or (np.array_equal(a.R, b.R) and np.array_equal(a.t, b.t))
    moved = [q.copy() for q in traj]
    moved[4][mini.jnt_qposadr[mini.joint("joint1").id]] += 0.2
    assert not np.allclose(runtime(moved)[2][4].t, b0[4].t)


def _names_in(fn) -> set:
    tree = ast.parse(inspect.getsource(fn).lstrip())
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            out.add(node.id)
        elif isinstance(node, ast.arg):
            out.add(node.arg)
        elif isinstance(node, ast.Attribute):
            out.add(node.attr)
    return out


def test_runtime_functions_reference_no_cube_state_names():
    for name in RPE.RUNTIME_FUNCTIONS:
        bad = _names_in(getattr(RPE, name)) & set(RPE.FORBIDDEN_RUNTIME_NAMES)
        assert not bad, f"{name} references {bad}"
    sig = inspect.signature(RPE.RuntimeInputs)
    assert set(sig.parameters) == {"images", "exposures", "robot_joint_state", "belief", "info"}
    # positive control: the static check does see a forbidden name
    assert "cube_q" in _names_in(RPE.TruthModel.truth_facelets)


def test_harness_never_calls_the_physics_step():
    tree = ast.parse(Path(RPE.__file__).read_text())
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert "mj_step" not in attrs and "mj_step1" not in attrs and "mj_step2" not in attrs
    assert "mj_forward" in attrs and "mj_kinematics" in attrs


# ------------------------------------------------------------------------------------------------ instants, belief
def test_select_handoffs_rule():
    ph = (["pre"] * 3 + ["H0"] * 2 + ["P1_1"] * 4 + ["H1_1"] * 3 + ["H2_1", "H3_1", "H4_1", "H5_1"] + ["H6_1"] * 14
          + ["T1_2"] * 3 + ["R1_2", "R2_2", "R3_2", "R4_2", "R5_2"] + ["R6_2"] * 5 + ["TP_t3"] * 2 + ["H1_3"] * 2)
    t = [0.07 * i for i in range(len(ph))]
    hs = RPE.select_handoffs(ph, t)
    by = {(h["family"], h["handoff"]): h for h in hs}
    h1 = by[("H", "1")]
    assert h1["used"] and ph[h1["i1"]] == "P1_1" and ph[h1["i1"] + 1] == "H1_1"
    assert ph[h1["i2"]] == "H6_1" and (h1["i2"] + 1 == len(ph) or ph[h1["i2"] + 1] != "H6_1")
    assert h1["giver"] == "A" and h1["receiver"] == "B"
    assert not by[("R", "2")]["used"] and "settle" in by[("R", "2")]["why_not"]
    assert not by[("H", "3")]["used"] and "incomplete" in by[("H", "3")]["why_not"]
    assert [h["handoff"] for h in hs if "i1" in h] == ["1", "2"]


def test_track_beliefs_follows_the_holder_and_transfers_custody():
    I3 = np.eye(3)
    Rz = _axis_rot((0, 0, 1), 90)
    pA, pB = np.array([0.3, 0, 0.3]), np.array([0.7, 0, 0.3])
    prior_R, prior_t = I3, np.array([0.5, 0, 0.3])
    phases = ["pre", "H0", "C2_carry", "H3_1", "H3_1", "H6_1", "H6_1"]
    gp = [{"A": (pA, I3), "B": (pB, I3)},
          {"A": (pA, I3), "B": (pB, I3)},                         # custody starts: cube 0.2 m along A's x
          {"A": (pA, Rz), "B": (pB, I3)},                         # A rotates 90 deg about z: cube follows
          {"A": (pA, Rz), "B": (pB, I3)},
          {"A": (pA, Rz), "B": (pB, I3)},                         # last H3 pose: custody passes to B
          {"A": (pA + 1, I3), "B": (pB + [0, 0, 0.1], I3)},       # A moves away (ignored), B lifts the cube
          {"A": (pA + 1, I3), "B": (pB + [0, 0, 0.1], Rz)}]       # B rotates about its own origin
    b = RPE.track_beliefs(gp, phases, prior_R, prior_t)
    assert b[0] is None
    assert np.allclose(b[1].t, prior_t) and b[1].holder == "A"
    assert np.allclose(b[2].t, pA + Rz @ [0.2, 0, 0]) and np.allclose(b[2].R, Rz)
    assert b[4].holder == "A" and b[5].holder == "B"
    c = pA + Rz @ [0.2, 0, 0]
    assert np.allclose(b[5].t, c + [0, 0, 0.1]) and np.allclose(b[5].R, Rz)
    assert np.allclose(b[6].t, pB + [0, 0, 0.1] + Rz @ (c - pB)) and np.allclose(b[6].R, Rz @ Rz)


def test_setup_prior_is_model_data_snapped_to_the_lattice(mini):
    R, t = RPE.setup_prior(mini)
    assert np.allclose(t, [0.5, 0, 0.3]) and np.allclose(R, np.eye(3))
    assert np.allclose(RPE.snap_rotation(_axis_rot((0, 1, 0), 90) @ _axis_rot((1, 0, 0), 4)),
                       np.round(_axis_rot((0, 1, 0), 90)))


def test_outcome_scoring():
    assert RPE.outcome("KNOWN", "X", "X") == "identified"
    assert RPE.outcome("KNOWN", "X", "Y") == "confident_wrong"
    assert RPE.outcome("UNKNOWN", None, "Y") == "unknown"
    assert RPE.outcome("KNOWN", "X", None) == "no_truth"
