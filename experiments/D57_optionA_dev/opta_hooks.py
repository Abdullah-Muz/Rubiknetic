"""D57 option-A development hooks (UNSCORED, PROPOSAL; branch g4-optionA-dev only; never merged, never scored).

seq_tour.py carries `OPTA = None` and nine insertion points of the form `if OPTA is not None: OPTA.<hook>(...)`.
With OPTA None the executor is byte-for-byte the current controller once those insertions are removed
(flag_off_identity.py proves it). seq_tour_dev.py sets `seq_tour.OPTA = Hooks(cfg, env)` for a development run.

Candidates served here (D51 OPTION_DESIGNS.md §1.2; G4_ROUND3_PROPOSAL_DRAFT.md §A(b)):
  A2  receiver orientation matched to the giver from both arms' encoder FK (D52 a2_match.py, unchanged):
      mode "b": B rolls J7 after P1 of every B receive (own phase A2B_k); mode "ab": also A's R1 orientation target
      is B's measured gripper orientation composed with the nominal B->A relation.
  A1  cage receive: the receiver closes to a cage (qcage), the giver's grip is lowered to a holding force by a
      position-target offset from its own encoder (P-168 D-4: no force-setting change), the receiver moves `shift`
      along its own pad normal and back (one pad pushes the cube flush), the receiver closes fully (the existing H2/R2),
      then the giver's target is restored. Phases CG*_k, CGR_k.
  A4  pre-turn squaring grip: before every turn whose A grasp is in scope, B grips at straddle depth with its pads
      orthogonal to A's pad normal (cage), A softens as in A1, B pushes along its pad normal and back, A re-tightens,
      B opens and retreats to its +x pre-grasp; the turn then runs unchanged. Phases SQ*_tag. The squaring step's
      own contacts and core rotation are in the audit (phase_end_core_pose, phases) and judged by DECISION_TABLE.md.
A3p and A5 are planner-only (dev_compile.py); they need no hook.

Force basis for A1/A4 (stated, FACT unless marked): the gripper actuator is a force-limited position servo on the
driver angle (P2 build_model.py: gain kp, force range f_max). At static contact the tendon force is
kp*(ctrl - theta) and the per-pad squeeze force is F = (kp*(ctrl - theta) + spring_tau)/k with k =
calib["tendon_force_per_grip_N"] and spring_tau = calib["spring_tau_at_calib_Nm"] (the same relation set_grip_force
inverts). So a holding force F_hold is commanded as ctrl = theta_meas + (F_hold*k - spring_tau)/kp from the giver's
own encoder; this is how handoff.release's first stage already works (RELEASE_PRE). Lower bound (drop): two pads,
friction mu: 2*mu*F_hold >= m*g*SF. PAD_MU = 0.8 is FACT (two_arm.py, P-97); m about 0.088 kg + core is an
ASSUMPTION (m1_model cubie_mass 3.4 g x 26); SF is a stated parameter. The upper bound (the push must beat the giver's
torsional pad friction 2*mu*F_hold*r_eff) depends on r_eff and on B's impedance, which are not established: that is
what the development sweep measures (DECISION_TABLE.md). No parameter has a default: every run states its values.

Robot state only: every hook reads gripper-body orientations/positions (d.xmat / d.xpos of the two gripper bodies,
from the joint encoders through FK), the grippers' own driver angles, B's J7 axis, and plan / nominal data passed in.
No cube pose is read (test_d57_hooks.py checks the module's names against the static test's forbidden set).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "D52_receive_squaring"))
import a2_match as AM  # noqa: E402  (pure numpy; robot kinematics only)

CANDIDATES = ("A1", "A2", "A4")
A2_MODES = ("b", "ab")
A4_SCOPES = ("x_only", "all")
A1_SIDES = ("B", "A", "AB")
G = 9.81
PAD_MU = 0.8                       # FACT: two_arm.PAD_MU (P-97)
REQUIRED = {"A2": ("mode",),
            "A1": ("sides", "qcage", "excess_mm", "f_hold_n", "mass_kg", "sf"),
            "A4": ("scope", "qcage", "excess_mm", "f_hold_n", "mass_kg", "sf")}
T_MOVE, T_SETTLE, T_GRIP = 1.0, 0.3, 0.2         # s: approach / settle / MINIMUM giver target ramp (never conditioned)
PARALLEL_DOT = 0.7                               # |n_receiver . n_giver| above this: a parallel receive (m13, logged)
T_PUSH, T_HOLD = 0.5, 0.3                        # s: push out and back (cosine), hold at the push


class ConfigError(ValueError):
    pass


# ---- pure helpers (unit-tested without MuJoCo) ------------------------------------------------------------------------
def giver_soft_target(theta_meas: float, f_hold_n: float, calib: dict) -> float:
    """Gripper position target that holds with about f_hold_n per pad at the measured driver angle (force basis in the
    module docstring): theta + (F*k - spring_tau) / kp."""
    k, tau_s, kp = calib["tendon_force_per_grip_N"], calib["spring_tau_at_calib_Nm"], calib["kp"]
    return float(theta_meas + (f_hold_n * k - tau_s) / kp)


def squeeze_force(ctrl: float, theta: float, calib: dict) -> float:
    """Inverse of giver_soft_target (static, unsaturated): per-pad force for a target ctrl at driver angle theta."""
    k, tau_s, kp = calib["tendon_force_per_grip_N"], calib["spring_tau_at_calib_Nm"], calib["kp"]
    return float((kp * (ctrl - theta) + tau_s) / k)


def drop_floor_n(mass_kg: float, sf: float, mu: float = PAD_MU) -> float:
    """Smallest per-pad holding force that keeps the cube from sliding out of two pads: m g SF / (2 mu)."""
    return float(mass_kg * G * sf / (2.0 * mu))


def cage_gap_m(qcage: float, calib: dict, width_m: float | None = None) -> float:
    """Per-side gap between pads and a cube of `width_m` (default the calibration width) at driver angle qcage, from
    the linearised calibration opening(theta) = width + dd*(theta - theta_57) (dd < 0: closing narrows)."""
    w = calib["calib_width_m"] if width_m is None else width_m
    opening = calib["calib_width_m"] + calib["d_opening_d_theta_m_per_rad"] * (qcage - calib["theta_at_calib_width_rad"])
    return float((opening - w) / 2.0)


def b_axis_orthogonal(nA_world: np.ndarray, aB_world: np.ndarray) -> str | None:
    """B's pad axis ('y' or 'z', world) orthogonal to A's pad normal; None if A's pad normal lies along B's approach
    axis (then B's pads would meet A's pads)."""
    n = np.asarray(nA_world, float)
    if abs(n @ np.asarray(aB_world, float)) > 0.99:
        return None
    if abs(n[1]) > 0.99:
        return "z"
    if abs(n[2]) > 0.99:
        return "y"
    return None


def a4_in_scope(scope: str, aA_world: np.ndarray) -> bool:
    """x_only: only turns whose A approach axis lies along world x (B's +x straddle grasp is then the b_receive
    geometry that PR2 compiled and ran); all: every turn."""
    return scope == "all" or abs(float(np.asarray(aA_world, float)[0])) > 0.99


def grip_ramp_s(c0: float, target: float, close_rate: float) -> float:
    """Revision 1 (review m7): the giver's target moves at the gripper's CLOSE_RATE, as a close does, never faster;
    T_GRIP is the minimum. The old fixed 0.2 s dropped the grip from about 50 N to f_hold in about 19 ms."""
    return max(T_GRIP, abs(float(target) - float(c0)) / float(close_rate))


def receive_geometry(n_receiver, n_giver) -> str:
    """'parallel' when the receiver's pad normal lies along the giver's (the push then acts against the giver's
    opposite pad and stiff arm, review m13), else 'orthogonal'. Gripper FK only."""
    return "parallel" if abs(float(np.dot(n_receiver, n_giver))) > PARALLEL_DOT else "orthogonal"


def cosine_steps(n: int):
    """Cosine profile 0 -> 1 over n steps (as seq_tour's p1 / h1)."""
    return [0.5 - 0.5 * np.cos(np.pi * i / n) for i in range(1, n + 1)]


def validate(cfg: dict, calib: dict | None = None) -> dict:
    """Checks a candidate configuration; returns it with derived values. Raises ConfigError."""
    c = dict(cfg)
    cand = c.get("candidate")
    if cand not in CANDIDATES:
        raise ConfigError(f"candidate must be one of {CANDIDATES}: {cand!r}")
    miss = [p for p in REQUIRED[cand] if p not in c]
    if miss:
        raise ConfigError(f"{cand}: required parameters missing (no defaults): {miss}")
    extra = sorted(set(c) - set(REQUIRED[cand]) - {"candidate"})
    if extra:
        raise ConfigError(f"{cand}: unknown parameters {extra}")
    if cand == "A2":
        if c["mode"] not in A2_MODES:
            raise ConfigError(f"A2 mode must be one of {A2_MODES}")
        return c
    if cand == "A1" and c["sides"] not in A1_SIDES:
        raise ConfigError(f"A1 sides must be one of {A1_SIDES}")
    if cand == "A4" and c["scope"] not in A4_SCOPES:
        raise ConfigError(f"A4 scope must be one of {A4_SCOPES}")
    for p in ("qcage", "excess_mm", "f_hold_n", "mass_kg", "sf"):
        c[p] = float(c[p])
    if not 0.0 < c["excess_mm"] <= 2.0:
        raise ConfigError("excess_mm must be in (0, 2] (push beyond flush; G3's 4 mm translated the cube)")
    if c["sf"] < 1.0:
        raise ConfigError("sf must be >= 1")
    floor = drop_floor_n(c["mass_kg"], c["sf"])
    if c["f_hold_n"] < floor:
        raise ConfigError(f"f_hold_n {c['f_hold_n']} N is below the drop floor {floor:.3f} N (m g SF / 2 mu)")
    c["drop_floor_n"] = floor
    if calib is not None:
        gap = cage_gap_m(c["qcage"], calib)
        if not 0.0005 <= gap <= 0.004:
            raise ConfigError(f"qcage {c['qcage']} gives a per-side gap of {gap * 1e3:.2f} mm (allowed 0.5-4 mm)")
        c["gap_mm"] = gap * 1e3
        c["shift_mm"] = gap * 1e3 + c["excess_mm"]
    return c


# ---- the hooks ----------------------------------------------------------------------------------------------------------
class Hooks:
    """One candidate per run. env: {"calib", "close_rate", "drive_max", "approach"} from seq_tour (robot constants)."""

    def __init__(self, cfg: dict, env: dict):
        self.cfg = validate(cfg, env.get("calib"))
        self.env = env
        self.cand = self.cfg["candidate"]
        self.log: dict = {}
        self._giver: dict = {}

    def describe(self) -> dict:
        return {"candidate": self.cand, "cfg": self.cfg, "module": "experiments/D57_optionA_dev/opta_hooks.py",
                "a2_match": {"roll_max_deg": AM.ROLL_MAX_DEG, "roll_tol_deg": AM.ROLL_TOL_DEG, "iters": AM.ITERS,
                             "a_target_max_deg": AM.A_TARGET_MAX_DEG},
                "times_s": {"move": T_MOVE, "settle": T_SETTLE, "grip_min": T_GRIP, "push": T_PUSH, "hold": T_HOLD},
                "grip_ramp": "giver target at CLOSE_RATE, at least grip_min (revision 1, review m7)"}

    def _entry(self, key) -> dict:
        return self.log.setdefault(str(key), {})

    # ---- A2 --------------------------------------------------------------------------------------------------------
    def b_after_p1(self, k, arm, h, run_phase, roll_B):
        if self.cand != "A2":
            return
        d = arm.d
        j7 = arm.m.joint("B_" + self.env["arm_joints"][6]).id

        def a2b():
            lg = {"iters": []}
            for _ in range(AM.ITERS):
                c = AM.roll_correction(d.xmat[arm.baseA].reshape(3, 3).copy(), d.xmat[arm.bodyB].reshape(3, 3).copy(),
                                       d.xaxis[j7].copy())
                lg["iters"].append({"mis_BA_deg": [round(float(x), 4) for x in c["mis_BA_deg"]],
                                    "dq7_deg": round(float(c["dq7_deg"]), 4), "act": bool(c["act"])})
                if not c["act"]:
                    lg["skipped"] = "correction above ROLL_MAX_DEG"
                    break
                if abs(c["dq7_deg"]) < AM.ROLL_TOL_DEG:
                    break
                roll_B(c["dq7_deg"], T_PUSH)
                h.step(arm.secs(T_SETTLE))
            c = AM.roll_correction(d.xmat[arm.baseA].reshape(3, 3).copy(), d.xmat[arm.bodyB].reshape(3, 3).copy(),
                                   d.xaxis[j7].copy())
            lg["final_mis_BA_deg"] = [round(float(x), 4) for x in c["mis_BA_deg"]]
            lg["final_dq7_deg"] = round(float(c["dq7_deg"]), 4)
            return lg

        lg = {}
        run_phase(f"A2B_{k}", lambda: lg.update(a2b()) or {})
        self._entry(f"k{k}")["a2"] = lg

    def a_r1_orientation(self, k, R1, arm):
        if self.cand != "A2" or self.cfg["mode"] != "ab":
            return R1
        d = arm.d
        t_ = AM.a_target_orientation(d.xmat[arm.bodyB].reshape(3, 3).copy(), np.array(R1, float))
        self._entry(f"k{k}")["a2"] = {"change_deg": round(float(t_["change_deg"]), 4), "act": bool(t_["act"]),
                                      "change_rotvec_deg_grasp_axes": [round(float(x), 4) for x in
                                                                       t_["change_rotvec_deg_grasp_axes"]]}
        return t_["R"]

    # ---- shared gripper and push primitives (robot commands only) -----------------------------------------------
    def _ramp_ctrl(self, arm, h, act, target, T):
        d = arm.d
        c0 = float(d.ctrl[act])
        n = arm.secs(T)
        for i in range(1, n + 1):
            d.ctrl[act] = c0 + (target - c0) * i / n
            h.step(1)

    def _close_to(self, arm, h, act, target):
        d = arm.d
        g0 = float(d.ctrl[act])
        self._ramp_ctrl(arm, h, act, target, max(abs(target - g0) / self.env["close_rate"], 0.01))
        h.step(arm.secs(T_SETTLE))

    def _soften(self, key, arm, h, giver):
        """Giver's grip target lowered to f_hold_n from its own encoder (position target, P-168 D-4), at CLOSE_RATE
        (m7). After the settle the static-model pad force at the giver's own encoder is logged (a model reading, not a
        measurement: about 1 N per mrad)."""
        d = arm.d
        act, qadr = (arm.gA, h.qgA) if giver == "A" else (arm.gB, h.qgB)
        theta = float(d.qpos[qadr])
        tgt = giver_soft_target(theta, self.cfg["f_hold_n"], self.env["calib"])
        c0 = float(d.ctrl[act])
        self._giver[key] = (act, c0)
        T = grip_ramp_s(c0, tgt, self.env["close_rate"])
        self._ramp_ctrl(arm, h, act, tgt, T)
        h.step(arm.secs(T_SETTLE))
        theta1 = float(d.qpos[qadr])
        return {"giver": giver, "theta_rad": theta, "soft_target_rad": tgt, "saved_ctrl_rad": c0, "ramp_s": T,
                "theta_after_rad": theta1,
                "realized_f_hold_n": round(squeeze_force(tgt, theta1, self.env["calib"]), 4),
                "target_within_drive_max": bool(tgt <= self.env["drive_max"])}

    def _restore(self, key, arm, h):
        act, c0 = self._giver.pop(key)
        T = grip_ramp_s(float(arm.d.ctrl[act]), c0, self.env["close_rate"])
        self._ramp_ctrl(arm, h, act, c0, T)
        h.step(arm.secs(T_SETTLE))
        return {"restored_ctrl_rad": c0, "restore_ramp_s": T}

    def _push_B(self, arm, h, n_world):
        """B's impedance target out along its pad normal by shift and back (cosine), robot commands only."""
        s = self.cfg["shift_mm"] * 1e-3
        p0 = arm.p_d.copy()
        n = arm.secs(T_PUSH)
        for f in cosine_steps(n):
            arm.p_d = p0 + f * s * n_world
            h.step(1)
        h.step(arm.secs(T_HOLD))
        p1 = arm.p_d.copy()
        for f in cosine_steps(n):
            arm.p_d = p1 + f * (p0 - p1)
            h.step(1)
        h.step(arm.secs(T_SETTLE))

    def _push_A(self, arm, h):
        """A's gripper out along its own pad normal by shift and back, through A's IK (local frame, own encoders)."""
        d = arm.d
        s = self.cfg["shift_mm"] * 1e-3
        pm0, Rm0 = d.xpos[arm.baseA].copy(), d.xmat[arm.baseA].reshape(3, 3).copy()
        for tgt in (pm0 + s * Rm0[:, 1], pm0):
            pm, Rm = d.xpos[arm.baseA].copy(), d.xmat[arm.baseA].reshape(3, 3).copy()
            q = h.a_ik_local(np.array(d.ctrl[arm.aA], float), Rm.T @ (tgt - pm), Rm.T @ Rm0)
            h.move_A(q, T_PUSH)
            h.step(arm.secs(T_HOLD))

    # ---- A1 ----------------------------------------------------------------------------------------------------------
    def b_before_h2(self, k, attempt, arm, h, run_phase):
        if self.cand != "A1" or "B" not in self.cfg["sides"]:
            return
        key = f"k{k}a{attempt}"
        nB = arm.d.xmat[arm.bodyB].reshape(3, 3)[:, 1].copy()
        nA = arm.d.xmat[arm.baseA].reshape(3, 3)[:, 1].copy()
        lg = {"geometry": receive_geometry(nB, nA)}                     # m13: receiver B, giver A
        arm.integ = False
        run_phase(f"CG1_{k}", lambda: (self._close_to(arm, h, arm.gB, self.cfg["qcage"]), {})[1])
        run_phase(f"CG2_{k}", lambda: lg.update(self._soften(key, arm, h, "A")) or {})
        run_phase(f"CG3_{k}", lambda: (self._push_B(arm, h, nB), {})[1])
        lg["pad_normal_B"] = nB.round(4).tolist()
        self._entry(key)["a1"] = lg

    def b_after_h2(self, k, attempt, arm, h, run_phase):
        key = f"k{k}a{attempt}"
        if self.cand != "A1" or key not in self._giver:
            return
        run_phase(f"CGR_{k}", lambda: self._entry(key)["a1"].update(self._restore(key, arm, h)) or {})

    def a_after_r1(self, k, arm, h, run_phase):
        if self.cand != "A1" or "A" not in self.cfg["sides"]:
            return
        key = f"k{k}"
        lg = {"geometry": receive_geometry(arm.d.xmat[arm.baseA].reshape(3, 3)[:, 1],      # m13: receiver A, giver B
                                           arm.d.xmat[arm.bodyB].reshape(3, 3)[:, 1])}
        run_phase(f"CG1_{k}", lambda: (self._close_to(arm, h, arm.gA, self.cfg["qcage"]), {})[1])
        run_phase(f"CG2_{k}", lambda: lg.update(self._soften(key, arm, h, "B")) or {})
        run_phase(f"CG3_{k}", lambda: (self._push_A(arm, h), {})[1])
        self._entry(key)["a1"] = lg

    def a_after_r2(self, k, arm, h, run_phase):
        key = f"k{k}"
        if self.cand != "A1" or key not in self._giver:
            return
        run_phase(f"CGR_{k}", lambda: self._entry(key)["a1"].update(self._restore(key, arm, h)) or {})

    # ---- A4 ----------------------------------------------------------------------------------------------------------
    def pre_turn(self, tag, op, arm, h, run_phase, set_B_pads, pBn, depth_hold, cube_off):
        if self.cand != "A4":
            return
        d = arm.d
        RA_ = d.xmat[arm.baseA].reshape(3, 3)
        nA, aA = RA_[:, 1].copy(), RA_[:, 2].copy()
        ex = np.array([1.0, 0, 0])
        lg = {"move": op.get("move"), "side": op.get("side")}
        self._entry(tag)["a4"] = lg
        if not a4_in_scope(self.cfg["scope"], aA):
            lg["skipped"] = "A approach axis not along world x (scope x_only)"
            return
        axis = b_axis_orthogonal(nA, -ex)
        if axis is None:
            lg["skipped"] = "A pad normal along B's approach axis"
            return
        tgt = pBn + (depth_hold - self.env["straddle_depth"]) * ex + np.asarray(cube_off, float)
        pre = tgt + self.env["approach"] * ex
        key = f"sq{tag}"
        lg.update({"b_pad_axis": axis, "target_offset_mm": ((tgt - pBn) * 1e3).round(3).tolist()})

        def line(p_to, T):
            p0 = arm.p_d.copy()
            for f in cosine_steps(arm.secs(T)):
                arm.p_d = p0 + f * (p_to - p0)
                h.step(1)

        def sq1():
            line(pre, T_MOVE)
            h.step(arm.secs(T_SETTLE))
            return {"pads": set_B_pads(axis)}

        def sq2():
            line(tgt, T_MOVE)
            h.step(arm.secs(T_SETTLE))
            arm.integ = False
            self._close_to(arm, h, arm.gB, self.cfg["qcage"])
            return {}

        def sq4():
            nB = d.xmat[arm.bodyB].reshape(3, 3)[:, 1].copy()
            self._push_B(arm, h, nB)
            return {"pad_normal_B": nB.round(4).tolist()}

        def sq6():
            self._close_to(arm, h, arm.gB, arm.th_open)
            arm.integ = True
            line(pre, T_MOVE)
            h.step(arm.secs(T_SETTLE))
            return {}

        run_phase(f"SQ1_{tag}", sq1)
        run_phase(f"SQ2_{tag}", sq2)
        run_phase(f"SQ3_{tag}", lambda: lg.update(self._soften(key, arm, h, "A")) or {})
        run_phase(f"SQ4_{tag}", sq4)
        run_phase(f"SQ5_{tag}", lambda: lg.update(self._restore(key, arm, h)) or {})
        run_phase(f"SQ6_{tag}", sq6)
