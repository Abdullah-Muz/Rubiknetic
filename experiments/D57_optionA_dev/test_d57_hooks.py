"""D57 hooks with fakes (no MuJoCo): configuration rules, force basis, robot-state-only names, phase sequences."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import opta_hooks as OH  # noqa: E402

CALIB = {"tendon_force_per_grip_N": 0.02, "spring_tau_at_calib_Nm": 0.04, "kp": 20.0, "calib_width_m": 0.057,
         "theta_at_calib_width_rad": 0.338, "d_opening_d_theta_m_per_rad": -0.103}
ENV = {"calib": CALIB, "close_rate": 1.0, "drive_max": 0.85, "approach": 0.03,
       "arm_joints": ["joint1", "joint2", "joint3", "joint4", "joint5", "joint6", "joint7"], "straddle_depth": 0.025}
A1 = {"candidate": "A1", "sides": "AB", "qcage": 0.30, "excess_mm": 1.0, "f_hold_n": 5.0, "mass_kg": 0.1, "sf": 3.0}
A4 = {**{k: v for k, v in A1.items() if k != "sides"}, "candidate": "A4", "scope": "x_only"}


def forbidden() -> set:
    t = ast.parse((REPO / "tests" / "test_d28_seq_tour_static.py").read_text(encoding="utf-8"))
    for n in t.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "FORBIDDEN":
            return set(ast.literal_eval(n.value))
    raise AssertionError("FORBIDDEN not found")


def names(tree) -> set:
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            out.add(n.value)
    return out


def test_hooks_module_names_no_cube_state_source():
    F = forbidden()
    assert "core" in F and "rel" in F
    code = ast.parse((HERE / "opta_hooks.py").read_text(encoding="utf-8"))
    code.body = [n for n in code.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    assert not names(code) & F
    assert not names(ast.parse((REPO / "experiments/D52_receive_squaring/a2_match.py").read_text("utf-8"))) & F


def test_force_basis_round_trip_and_floor():
    t = OH.giver_soft_target(0.34, 5.0, CALIB)
    assert t == pytest.approx(0.34 + (5.0 * 0.02 - 0.04) / 20.0)
    assert OH.squeeze_force(t, 0.34, CALIB) == pytest.approx(5.0)
    assert OH.drop_floor_n(0.088, 1.0) == pytest.approx(0.088 * 9.81 / 1.6)
    assert OH.cage_gap_m(0.338, CALIB) == pytest.approx(0.0)
    assert OH.cage_gap_m(0.30, CALIB) == pytest.approx(0.103 * 0.038 / 2)     # about 1.96 mm per side


@pytest.mark.parametrize("bad, msg", [
    ({"candidate": "A9"}, "candidate"),
    ({"candidate": "A2"}, "required"),
    ({"candidate": "A2", "mode": "x"}, "mode"),
    ({"candidate": "A2", "mode": "b", "extra": 1}, "unknown"),
    ({**A1, "f_hold_n": 0.5}, "drop floor"),
    ({**A1, "excess_mm": 3.0}, "excess_mm"),
    ({**A1, "sf": 0.5}, "sf"),
    ({**A1, "sides": "C"}, "sides"),
    ({**A4, "scope": "y"}, "scope"),
    ({**A1, "qcage": 0.338}, "gap"),
])
def test_validate_refuses(bad, msg):
    with pytest.raises(OH.ConfigError, match=msg):
        OH.validate(bad, CALIB)


def test_validate_derives_shift_and_has_no_defaults():
    c = OH.validate(A1, CALIB)
    assert c["shift_mm"] == pytest.approx(c["gap_mm"] + 1.0) and c["drop_floor_n"] < 5.0
    assert all(p not in OH.validate({"candidate": "A2", "mode": "b"}) for p in ("qcage", "f_hold_n"))
    for cand, req in OH.REQUIRED.items():
        assert req, cand


def test_axis_choice_and_scope():
    ex = np.array([1.0, 0, 0])
    assert OH.b_axis_orthogonal([0, 1, 0], -ex) == "z"
    assert OH.b_axis_orthogonal([0, 0, -1], -ex) == "y"
    assert OH.b_axis_orthogonal([1, 0, 0], -ex) is None
    assert OH.a4_in_scope("x_only", [-1, 0, 0]) and not OH.a4_in_scope("x_only", [0, -1, 0])
    assert OH.a4_in_scope("all", [0, -1, 0])


# ---- fakes ------------------------------------------------------------------------------------------------------------
class FakeD:
    def __init__(self):
        self.xmat = np.tile(np.eye(3).reshape(9), (4, 1))
        self.xpos = np.zeros((4, 3))
        self.xaxis = np.tile([0.0, 0, 1.0], (8, 1))
        self.ctrl = np.zeros(12)
        self.qpos = np.zeros(20)


class FakeArm:
    def __init__(self):
        self.d = FakeD()
        self.baseA, self.bodyB, self.gA, self.gB, self.aA = 1, 2, 7, 8, slice(0, 7)
        self.p_d = np.array([0.5, 0.0, 0.3])
        self.integ, self.th_open = True, 0.0
        self.m = type("M", (), {"joint": staticmethod(lambda n: type("J", (), {"id": 3})())})()
        self.d.ctrl[self.gA] = 0.85
        self.d.qpos[5] = 0.34

    def secs(self, T):
        return max(1, int(round(T * 10)))


class FakeH:
    def __init__(self, arm):
        self.arm, self.steps, self.qgA, self.qgB, self.ik = arm, 0, 5, 6, []

    def step(self, n=1):
        self.steps += n

    def a_ik_local(self, q, e, R):
        self.ik.append((np.array(e), np.array(R)))
        return np.zeros(7)

    def move_A(self, q, T):
        self.steps += 1


def phase_runner(rec):
    def run_phase(name, fn):
        rec.append(name)
        fn()
        return name
    return run_phase


def test_a2_b_after_p1_runs_its_own_phase_and_logs():
    arm, ph, rolls = FakeArm(), [], []
    h = FakeH(arm)
    R = np.eye(3)
    c, s = np.cos(np.radians(1.5)), np.sin(np.radians(1.5))
    arm.d.xmat[arm.baseA] = (R @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])).reshape(9)   # A rotated 1.5 deg about z
    hk = OH.Hooks({"candidate": "A2", "mode": "b"}, ENV)
    hk.b_after_p1(3, arm=arm, h=h, run_phase=phase_runner(ph), roll_B=lambda deg, T: rolls.append(deg))
    assert ph == ["A2B_3"]
    lg = hk.log["k3"]["a2"]
    assert lg["iters"][0]["dq7_deg"] == pytest.approx(1.5, abs=1e-6) and rolls[0] == pytest.approx(1.5, abs=1e-6)
    assert "final_mis_BA_deg" in lg and "final_dq7_deg" in lg


def test_a2_ab_mode_sets_a_target_from_b_gripper():
    arm = FakeArm()
    c, s = np.cos(np.radians(1.0)), np.sin(np.radians(1.0))
    arm.d.xmat[arm.bodyB] = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).reshape(9)
    hk = OH.Hooks({"candidate": "A2", "mode": "ab"}, ENV)
    R = hk.a_r1_orientation(5, np.eye(3), arm=arm)
    assert np.allclose(R, arm.d.xmat[arm.bodyB].reshape(3, 3))
    assert hk.log["k5"]["a2"]["change_deg"] == pytest.approx(1.0, abs=1e-6) and hk.log["k5"]["a2"]["act"]


def test_a2_b_mode_leaves_a_target_unchanged():
    arm = FakeArm()
    hk = OH.Hooks({"candidate": "A2", "mode": "b"}, ENV)
    R = np.eye(3)
    assert hk.a_r1_orientation(1, R, arm=arm) is R


def test_other_candidates_are_no_ops():
    arm, ph = FakeArm(), []
    h = FakeH(arm)
    hk = OH.Hooks({"candidate": "A2", "mode": "ab"}, ENV)
    hk.b_before_h2(1, 1, arm=arm, h=h, run_phase=phase_runner(ph))
    hk.b_after_h2(1, 1, arm=arm, h=h, run_phase=phase_runner(ph))
    hk.a_after_r1(1, arm=arm, h=h, run_phase=phase_runner(ph))
    hk.a_after_r2(1, arm=arm, h=h, run_phase=phase_runner(ph))
    hk.pre_turn("t1", {"move": "R"}, arm=arm, h=h, run_phase=phase_runner(ph), set_B_pads=None, pBn=np.zeros(3),
                depth_hold=0.014, cube_off=np.zeros(3))
    assert ph == [] and h.steps == 0


def test_a1_b_receive_cage_soft_push_restore():
    arm, ph = FakeArm(), []
    h = FakeH(arm)
    hk = OH.Hooks(A1, ENV)
    p0 = arm.p_d.copy()
    hk.b_before_h2(7, 1, arm=arm, h=h, run_phase=phase_runner(ph))
    assert ph == ["CG1_7", "CG2_7", "CG3_7"]
    assert arm.d.ctrl[arm.gB] == pytest.approx(0.30)                       # B at the cage
    assert arm.d.ctrl[arm.gA] == pytest.approx(OH.giver_soft_target(0.34, 5.0, CALIB))   # A softened (own encoder)
    assert np.allclose(arm.p_d, p0) and arm.integ is False                 # pushed and back
    hk.b_after_h2(7, 1, arm=arm, h=h, run_phase=phase_runner(ph))
    assert ph[-1] == "CGR_7" and arm.d.ctrl[arm.gA] == pytest.approx(0.85)
    assert hk.log["k7a1"]["a1"]["restored_ctrl_rad"] == pytest.approx(0.85)


def test_a1_sides_b_only_skips_a_receives():
    arm, ph = FakeArm(), []
    h = FakeH(arm)
    hk = OH.Hooks({**A1, "sides": "B"}, ENV)
    hk.a_after_r1(2, arm=arm, h=h, run_phase=phase_runner(ph))
    hk.a_after_r2(2, arm=arm, h=h, run_phase=phase_runner(ph))
    assert ph == []


def test_a1_a_receive_pushes_through_ik():
    arm, ph = FakeArm(), []
    h = FakeH(arm)
    arm.d.ctrl[arm.gB] = 0.85
    hk = OH.Hooks(A1, ENV)
    hk.a_after_r1(4, arm=arm, h=h, run_phase=phase_runner(ph))
    assert ph == ["CG1_4", "CG2_4", "CG3_4"] and len(h.ik) == 2
    assert h.ik[0][0][1] == pytest.approx(hk.cfg["shift_mm"] * 1e-3)      # along A's pad normal (local y)
    hk.a_after_r2(4, arm=arm, h=h, run_phase=phase_runner(ph))
    assert ph[-1] == "CGR_4" and arm.d.ctrl[arm.gB] == pytest.approx(0.85)


def test_a4_sequence_and_skips():
    arm, ph, pads = FakeArm(), [], []
    h = FakeH(arm)
    RA = np.column_stack([[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0]])         # A: approach +x... along world x, pads y
    arm.d.xmat[arm.baseA] = RA.reshape(9)
    hk = OH.Hooks(A4, ENV)
    kw = dict(arm=arm, h=h, run_phase=phase_runner(ph), set_B_pads=lambda ax: pads.append(ax) or {"ok": True},
              pBn=np.array([0.5, 0, 0.3]), depth_hold=0.025, cube_off=np.zeros(3))
    p0 = arm.p_d.copy()
    hk.pre_turn("t2", {"move": "R'", "side": "+x"}, **kw)
    assert ph == [f"SQ{i}_t2" for i in range(1, 7)] and pads == ["z"]
    assert arm.d.ctrl[arm.gA] == pytest.approx(0.85) and arm.d.ctrl[arm.gB] == pytest.approx(0.0)
    assert arm.integ is True and not np.allclose(arm.p_d, p0)
    assert hk.log["t2"]["a4"]["b_pad_axis"] == "z"
    RA2 = np.column_stack([[0, 0, -1.0], [1.0, 0, 0], [0, -1.0, 0]])       # approach along world -y: out of x_only
    arm.d.xmat[arm.baseA] = RA2.reshape(9)
    ph.clear()
    hk.pre_turn("t3", {"move": "D2", "side": "+y"}, **kw)
    assert ph == [] and "skipped" in hk.log["t3"]["a4"]


def test_describe_records_candidate_and_parameters():
    d = OH.Hooks(A4, ENV).describe()
    assert d["candidate"] == "A4" and d["cfg"]["f_hold_n"] == 5.0 and "times_s" in d


# ---- revision 1 ------------------------------------------------------------------------------------------------------
def test_giver_ramp_at_close_rate_and_realized_force_logged():
    """m7: the giver's target moves at CLOSE_RATE (never faster than a close; T_GRIP is the minimum); the static-model
    pad force at the giver's own encoder is logged after the settle."""
    assert OH.grip_ramp_s(0.85, 0.343, 1.0) == pytest.approx(0.507)
    assert OH.grip_ramp_s(0.40, 0.39, 1.0) == OH.T_GRIP
    arm, ph = FakeArm(), []
    h = FakeH(arm)
    hk = OH.Hooks(A1, ENV)
    hk.b_before_h2(7, 1, arm=arm, h=h, run_phase=phase_runner(ph))
    lg = hk.log["k7a1"]["a1"]
    tgt = OH.giver_soft_target(0.34, 5.0, CALIB)
    assert lg["ramp_s"] == pytest.approx(abs(0.85 - tgt) / ENV["close_rate"])
    assert lg["realized_f_hold_n"] == pytest.approx(5.0, abs=1e-3) and lg["target_within_drive_max"] is True
    s0 = h.steps
    hk.b_after_h2(7, 1, arm=arm, h=h, run_phase=phase_runner(ph))
    assert lg["restore_ramp_s"] == pytest.approx(lg["ramp_s"])
    assert h.steps - s0 == arm.secs(lg["restore_ramp_s"]) + arm.secs(OH.T_SETTLE)


def test_receive_geometry_logged():
    """m13: parallel when the receiver's pad normal lies along the giver's (gripper FK only)."""
    assert OH.receive_geometry([0, 1, 0], [0, -1, 0]) == "parallel"
    assert OH.receive_geometry([0, 1, 0], [0, 0, 1]) == "orthogonal"
    arm, ph = FakeArm(), []
    h = FakeH(arm)
    hk = OH.Hooks(A1, ENV)
    hk.b_before_h2(3, 1, arm=arm, h=h, run_phase=phase_runner(ph))     # fake: both bodies identity -> parallel
    assert hk.log["k3a1"]["a1"]["geometry"] == "parallel"
    arm.d.xmat[arm.bodyB] = np.column_stack([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]]).reshape(9)
    arm.d.ctrl[arm.gB] = 0.85
    hk.a_after_r1(4, arm=arm, h=h, run_phase=phase_runner(ph))
    assert hk.log["k4"]["a1"]["geometry"] == "orthogonal"
