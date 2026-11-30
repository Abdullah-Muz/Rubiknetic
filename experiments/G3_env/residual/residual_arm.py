"""G3 building block 1 (UNSCORED; seed blocks per SEED_BLOCKS: development 29900-29999 (P-148 era); G4 keeps 29800-29899): a bounded residual on arm B's setpoints, added to
G2's classical controller by a SUBCLASS of `two_arm.TwoArm`, and a way to run G2's own `trials.run_seq` /
`trials.run_trial` with the subclass bound in at run time. No G2 file is edited (experiments/E8_scored_g2/run.py
FROZEN_PATHS). Spec: experiments/PHASE_3_G3_ENV_SPEC.md (DRAFT) §2.2, §3, §4.1; decisions P-146 (D2, D3).

What it does (spec §3.1-§3.5):
  * action a in [-1, 1]^6, clipped; a non-finite action raises `G3ActionError`;
      a[0:3]  position setpoint offset  Dp_W = 0.003 m * RBt @ a[0:3]   (task frame T = nominal grasp rotation RBt)
      a[3:5]  axis tilt as a rotation vector v = 2 deg * (a[3] e1 + a[4] e2); a_d <- cos|v| a_d + sinc|v| (v x a_d)
      a[5]    J7 roll target offset Dq7 = s * 3 deg * a[5], s = roll_sign * sign(delta) (positive = further in the
              commanded roll direction; from the NOMINAL layout and the commanded move only)
  * the policy is queried only inside the window (P3 close .. P6 hold: from the first step of arm B's closing ramp to
    the open command), at window steps 0, 100, 200, ... (20 Hz), with a zero-order hold between queries;
  * outside the window: 0 before it (P0-P2: the controller path is not touched at all); after the open command the
    last action is held (P7) and ramped to 0 on a cosine over the 1 s roll-back (P8), then 0 (tail="spec"); or 0 from
    the open command on (tail="zero"); or ramped to 0 on a cosine over the P6 hold and 0 from the open command on
    (tail="p6ramp", P-154 diagnostic X3 / pilot-2 candidate: release and roll-back run on B0's setpoints);
  * after a guard stop (G2's F/T or stall freeze: `set_roll(q)` with zero rate and acceleration while rolling) the J7
    offset is latched to 0 for the rest of the move;
  * the impedance and the J7 law see the effective setpoints; every G2 procedure variable (p_d, a_d, j7, roll_cmd(),
    the stall rule's lag, the hold, the roll-back) stays NOMINAL, restored in a `finally` after each call.
  * zero residual leaves every float identical (the arithmetic gives p_d + 0.0 and 1.0*a_d + 0.0).

Information separation (CLAUDE.md; spec C1, C2, D3): the policy object receives ONLY the 57-D actor observation built
by `actor_observation()` (robot joint states, arm B forward kinematics, the controller's own commands and setpoints,
the wrist F/T samples with the environment's own noise stream, the gripper aperture, arm A's servo errors, the
commanded move, the schedule phase, the previous action). It never reads a cube joint, cube body, contact, readout or
accumulator other than the controller flag `rolling` (for the guard latch). Privileged simulator state is available
only from `privileged_observation()`, for a future critic; it is never passed to the policy. `_audit_*` helpers read
the full state for test diagnostics only (state hashes), never for control.

Not implemented here (later, after the user's decisions): Gymnasium wrapper and inversion of control, the critic's
the critic observation, rewards, termination and SB3 live in ../env/g3_env.py (22-D critic). See README.md.

Usage (WSL, one simulation process at a time):
  python residual_arm.py --seed 29900 --moves U --policy g2    --out rec_g2.json          # plain G2 (reference)
  python residual_arm.py --seed 29900 --moves U --policy zero  --out rec_zero.json --trace tr_zero.npz
  python residual_arm.py --seed 29900 --moves U --policy const --const 0.5,0.5,0.5,0.5,0.5,0.5 --out rec_c.json
  python residual_arm.py --seed 29900 --moves U --policy random --bound 1.0 --out rec_b1.json
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import math
import sys
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "experiments" / "E8_scored_g2"))
import trials as TR  # noqa: E402  (imports experiments/D18_two_arm_m7/two_arm.py as module `two_arm`)
sys.path.insert(0, str(HERE))
import g3_magnets as GM  # noqa: E402  (D25's bit-identical NumPy magnet callback, G3 only: P-148 (4))

TA = TR.TA
LY = TA.LY

# ---- constants (spec §3.2: one block, logged in every record) -------------------------------------------------------
POS_BOUND_M = 0.003                       # +-3 mm per axis of T (D2)
TILT_BOUND_RAD = float(np.radians(2.0))   # +-2 deg per rotation-vector component (D2; box, open question Q3)
ROLL_BOUND_RAD = float(np.radians(1.5))   # +-1.5 deg (P-148; D2's 3 deg tripped G2's 2 deg stall rule, Q2)
POLICY_EVERY = 100                        # physics steps per decision: 20 Hz at dt = 0.5 ms (D2)
FT_OBS_EVERY = 10                         # 200 Hz wrist F/T samples for the observation
FT_OBS_N = 10                             # samples per decision interval (mean and peak)
FT_FORCE_NOISE, FT_TORQUE_NOISE = 0.1, TA.FT_NOISE   # N (ASSUMPTION, Q7) and N.m (as G2's tau_z noise)
OBS_CLIP = 10.0
# Magnet force callback of G3TwoArm (P-148 (4)): True = g3_magnets.FastApply (D25 "tuned", bit-identical to
# MagnetSystem.apply), False = the original MagnetSystem.apply. Overridable per run (run_trial(fast_magnets=...),
# RunConfig.fast_magnets); the plain G2 reference run (policy=None) always uses G2's own path, unchanged.
# Default True on branch g3-d25-magnet (bit-identical evidence: magnet_equivalence.py, tests/test_g3_magnets.py);
# whether this default is kept is the user's decision.
FAST_MAGNETS = True
# Seed blocks (G3 pre-registration skeleton §3 proposal; G4's handoff pilot keeps 29800-29899). Scored G2 seeds
# 30000-30999 are never used. Validation/held-out/no-harm blocks are added with the pre-registration.
SEED_BLOCKS = {"dev": (29900, 29999), "pilot": (50000, 50999), "pilot_train": (200000, 209999)}
DEV_SEEDS = SEED_BLOCKS["dev"]
BOUNDS = {"pos_mm": POS_BOUND_M * 1e3, "tilt_deg_per_component": 2.0, "roll_deg": 1.5, "policy_every": POLICY_EVERY}

PHASES = ("idle", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "post")   # idle = P0/P1 (start sequence, approach)
PH = {p: i for i, p in enumerate(PHASES)}
WINDOW = ("P3", "P4", "P5", "P6")
TAILS = ("spec", "zero", "p6ramp")        # what the residual does after the roll (RunConfig.tail)

# Actor observation layout (spec §4.1): name -> dim, in order. 57 in total.
OBS_FIELDS = (("armB_q_rel", 6), ("armB_j7", 1), ("armB_qd", 7), ("armB_tau_cmd", 7), ("pos_err_T", 3),
              ("axis_err_e12", 2), ("j7_follow_err", 1), ("ft_mean_tared", 6), ("ft_peak_tz", 1), ("gripper", 1),
              ("armA_servo_err", 7), ("move_onehot", 3), ("phase_onehot", 4), ("elapsed_frac", 1),
              ("roll_frac", 1), ("prev_action", 6))
OBS_DIM = sum(n for _, n in OBS_FIELDS)
assert OBS_DIM == 57


def circular_mean_deg(ang) -> float:
    """Mean of angles (deg) on the circle, in (-180, 180]. The layer's 8 cubies turn together, so their angles are
    clustered; a plain mean breaks where they straddle +-180 deg (a U2 ends there: one cubie read as +179 among seven at
    -179 moved the plain mean by 45 deg; P-156, found by diagnostic X1)."""
    r = np.radians(np.asarray(ang, float))
    return float(np.degrees(np.arctan2(np.mean(np.sin(r)), np.mean(np.cos(r)))))


class G3ActionError(ValueError):
    """A non-finite action: the episode is void (spec §3.2)."""


# ---- G2's per-move verdict, replicated for the hook (pilot 2, P-154 D2) ----------------------------------------------
def g2_move_verdict(pm_raw: dict, mv, prev, expect):
    """G2's per-move checks for one move, computed EXACTLY as `two_arm.run()` computes them (two_arm.py 868-892, same
    imported functions and thresholds), from the dict that `TwoArm.move` returned, the readout observation `prev` at
    the previous move's end (at TwoArm construction for move 1) and G2's expected cube state `expect` before this move.
    Read-only: `pm_raw` is not changed (run() pops "obs" from the same dict afterwards). Returns (pm, obs, expect'),
    pm with run()'s keys added. two_arm.py is frozen and not edited; tests/test_g3_env.py checks by source scan that
    run() still sets the same ok_* keys, and a slow test checks hook flags == G2's record for every move."""
    pm = dict(pm_raw)
    obs = pm.pop("obs")
    observed = None
    if prev.valid and obs.valid:
        try:
            observed = TA.infer_move(prev.cube, obs.cube)
        except TA.InconsistentTransition as e:
            pm["inference_error"] = str(e)
    if observed is not None:
        expect = expect.apply(observed)
    T = TA.T
    pm["observed_move"] = str(observed) if observed else None
    pm["ok_oracle"] = bool(obs.valid and observed == mv and obs.state == expect)
    pm["ok_turn_error"] = abs(pm["turn_error_deg"]) <= T["turn_error_deg"]
    pm["ok_drift"] = pm["nontarget_drift_deg"] <= T["nontarget_drift_deg"]
    pm["ok_penetration_cubie"] = pm["pen_cubie_mm"] <= T["penetration_mm"]
    pm["ok_no_nonpad_cube_contact"] = pm["robot_cube_nonpad_max"] == 0
    pm["ok_no_arm_arm"] = pm["arm_arm_max"] == 0
    pm["ok_no_table"] = pm["robot_table_max"] == 0
    pm["ok_no_stand_block"] = (pm["robot_stand_max"] == 0 and pm["robot_block_max"] == 0
                               and pm["cube_stand_max"] == 0)
    pm["ok_drive"] = pm["drive_impulse_Nms"] > 0.0 or pm["jam_stop"] is not None
    pm["ok_rollback"] = pm["rollback_rot_deg"] <= T["nontarget_drift_deg"] and pm["rollback_state_unchanged"]
    pm["ok_core_rot"] = pm["core_rot_deg"] <= TA.CORE_ROT_MOVE_DEG
    pm["ok_all"] = all(v for k, v in pm.items() if k.startswith("ok_"))
    return pm, obs, expect


def move_flags(pm: dict) -> dict:
    """The compact per-move verdict forwarded to the environment: every ok_* flag of run(), plus `g2_move_ok`, the
    per-move part of G2's sequence classification (trials._seq_reasons: every ok_* flag, no guard stop, per-move core
    slip <= MOVE_SLIP_MM). A move with g2_move_ok False makes the trial's G2 failure certain."""
    f = {k: bool(v) for k, v in pm.items() if k.startswith("ok_")}
    f.update({"move": pm["move"], "guard_stop": pm.get("jam_stop") is not None,
              "core_slip_mm": float(pm["core_slip_mm"]), "core_rot_deg": float(pm["core_rot_deg"])})
    f["g2_move_ok"] = bool(f["ok_all"] and not f["guard_stop"] and f["core_slip_mm"] <= TR.MOVE_SLIP_MM)
    return f


def _takes_flags(cb) -> bool:
    """True if the callback accepts (arm, flags); older callbacks take (arm) only."""
    try:
        inspect.signature(cb).bind(None, None)
        return True
    except (TypeError, ValueError):
        return False


_CUBE_ROTS = None


def max_lattice_residual_deg(rots) -> float:
    """max over cubies of `two_arm.lattice_residual_deg` (angle to the nearest of the 24 cube rotations), vectorised
    (critic context only; equal to G2's value up to rounding: min over arccos == arccos of the max trace)."""
    global _CUBE_ROTS
    if _CUBE_ROTS is None:
        _CUBE_ROTS = np.asarray(TA.CUBE_ROTS, float)
    tr = np.einsum("qij,cij->cq", _CUBE_ROTS, np.asarray(rots, float))
    return float(np.degrees(np.arccos(np.clip((tr.max(axis=1) - 1.0) / 2.0, -1.0, 1.0))).max())


# ---- policies (the actor side; they see only the observation vector) ------------------------------------------------
class ResidualPolicy:
    """Interface: `__call__(obs) -> a` with obs the float32 actor observation (OBS_DIM,), a array-like of 6 in
    [-1, 1] (clipped by the environment). `reset(move)` is called at each window start with the commanded move string
    only. Policies never receive the arm object, the simulator or any privileged state."""

    def reset(self, move: str) -> None:
        pass

    def __call__(self, obs: np.ndarray) -> np.ndarray:
        raise NotImplementedError


class ZeroResidual(ResidualPolicy):
    """B0 through the G3 path: a = 0 at every decision."""

    def __call__(self, obs):
        return np.zeros(6)


class ConstantResidual(ResidualPolicy):
    def __init__(self, a):
        self.a = np.array(a, float).reshape(6)

    def __call__(self, obs):
        return self.a.copy()


class RandomResidual(ResidualPolicy):
    """B1: a ~ U[-bound, bound]^6 i.i.d. at every decision, from the G3 stream [3, seed, 2] (spec §2.1, §3.6)."""

    def __init__(self, seed: int, bound: float = 1.0):
        self.rng = np.random.default_rng([3, int(seed), 2])
        self.bound = float(bound)

    def __call__(self, obs):
        return self.rng.uniform(-self.bound, self.bound, 6)


@dataclass
class RunConfig:
    policy: ResidualPolicy
    seed: int                     # the start seed: seeds the observation F/T noise stream [3, seed, 1]
    tail: str = "spec"            # "spec": hold in P7, cosine to 0 in P8; "zero": 0 from the open command;
                                  # "p6ramp": cosine to 0 over the P6 hold, 0 from the open command (P-154)
    trace: bool = True            # keep per-step traces (for tests and the npz dump)
    on_move_end: object = None    # optional callable(arm) or callable(arm, flags) at the end of every move (env reward
                                  # bookkeeping); flags = move_flags(G2's per-move verdict), also in arm.g2_move_flags
    fast_magnets: bool | None = None   # None = FAST_MAGNETS; True = g3_magnets.FastApply; False = MagnetSystem.apply


_CONFIG: RunConfig | None = None  # set by run_trial() for the arm that TA.run builds (one environment per process)
_LAST: list = []                  # the G3TwoArm instance built by the last run (for summaries and traces)


# ---- the subclass ------------------------------------------------------------------------------------------------------
class G3TwoArm(TA.TwoArm):
    """`two_arm.TwoArm` with a bounded setpoint residual inside the grasp window. Same constructor signature, so
    `two_arm.run` can build it when `two_arm.TwoArm` is bound to this class (spec §3.7)."""

    def __init__(self, L: float, Hc: float, grip: float, mu: float | None = None, *, config: RunConfig | None = None):
        cfg = config if config is not None else _CONFIG
        if cfg is None:
            raise RuntimeError("G3TwoArm needs a RunConfig (pass config= or use residual_arm.run_trial)")
        self.cfg = cfg
        self._k = 0                                   # control steps taken (== magnet steps)
        self._phase = "idle"
        self._mv = None
        self._a = np.zeros(6)                         # the held, clipped action
        self._prev_a = np.zeros(6)
        self._latched = False
        self._applied = (None, None, 0.0)             # (dp_W, v, dq7) of the current step; None = path untouched
        self._ft_rng = np.random.default_rng([3, int(cfg.seed), 1])
        self._ft = deque(maxlen=FT_OBS_N)
        self._tare = np.zeros(6)
        self.moves_log: list[dict] = []
        self._tr: dict[str, list] = {k: [] for k in ("phase", "dp_T_mm", "v_deg", "tilt_deg", "dq7_deg")}
        self.obs_log, self.act_log = [], []
        self.fast_magnets = FAST_MAGNETS if cfg.fast_magnets is None else bool(cfg.fast_magnets)
        self._fast_apply = None
        # P-148 (4): the fast magnet callback is put in place where TwoArm builds the magnet system
        # (hold.install_magnets, called once in TwoArm.__init__), i.e. before any simulation step and BEFORE TwoArm
        # wraps ms.apply with its P-130 per-step counter, so the counter wraps the fast callback exactly as it
        # wrapped the original. The module attribute is restored in all cases.
        H = TA.H
        install_orig = H.install_magnets

        def _install(m, p):
            ms = install_orig(m, p)
            if self._fast_apply is not None:
                raise RuntimeError("hold.install_magnets called twice while building one G3TwoArm")
            self._fast_apply = GM.patch(ms)
            return ms
        if self.fast_magnets:
            H.install_magnets = _install
        try:
            super().__init__(L, Hc, grip, mu)
        finally:
            H.install_magnets = install_orig
        if self.fast_magnets and (self._fast_apply is None or self._fast_apply.ms is not self.ms):
            raise RuntimeError("the fast magnet callback was not installed on this arm's magnet system")
        # task frame T from the NOMINAL grasp rotation only (spec §1.2); its third column is G2's a_d
        self.RBt = self.RB @ (LY.ROLL180 if self.info["ik"]["B"]["roll180"] else np.eye(3))
        assert np.array_equal(self.RBt[:, 2], self.a_d)
        self.e1, self.e2 = self.RBt[:, 0].copy(), self.RBt[:, 1].copy()
        self.ft_force_adr = int(self.m.sensor_adr[self.m.sensor("B_ft_force").id])
        self.ft_torque_adr = int(self.m.sensor_adr[self.m.sensor("B_ft_torque").id])
        self.q_grip = int(self.m.jnt_qposadr[self.m.joint("B_left_driver_joint").id])
        # G2's per-move verdict in the hook (pilot 2): run() takes `prev` right after building the arm (nothing steps
        # in between), so the same observation is taken here; `expect` starts at SOLVED as in run(). Read-only.
        self._g2_prev, self._g2_expect = self.ro.observe(self.d), TA.SOLVED
        self.g2_move_flags: list[dict] = []
        _LAST[:] = [self]

    # ---- schedule (controller-side only: the commanded move, the gripper command, the integral flag, step counts) --
    def move(self, mv) -> dict:
        n_roll = self.secs(abs(np.pi / 2 * {1: 1, 2: 2, 3: -1}[mv.quarter_turns]) / (np.pi / 2))
        sgn_delta = -1.0 if mv.quarter_turns in (1, 2) else 1.0          # delta = -pi/2 * {U: 1, U2: 2, U': -1}
        self._mv = {"move": str(mv), "qt": mv.quarter_turns, "s": self.roll_sign * sgn_delta, "n_roll": n_roll,
                    "m_step": 0, "w": None, "calls": [], "win_start_k": None, "win_end_k": None, "p8_k": None,
                    "latch_k": None, "clipped": 0}
        self._phase, self._latched, self._a, self._prev_a = "P2", False, np.zeros(6), np.zeros(6)
        self._ft.clear()
        self._priv_move_start()                                           # privileged: critic/diagnostics only
        try:
            out = super().move(mv)
            flags = self._g2_flags(mv, out)
            self.g2_move_flags.append(flags)
            cb = self.cfg.on_move_end
            if cb is not None:                            # after G2's own end-of-move measurements
                if _takes_flags(cb):
                    cb(self, flags)
                else:
                    cb(self)
            return out
        finally:
            self._phase = "idle"
            self.moves_log.append({k: v for k, v in self._mv.items() if k not in ("m_step", "w")})

    def _g2_flags(self, mv, out: dict) -> dict:
        """G2's per-move verdict for the move just ended (as run() will compute it). An error here is recorded, never
        raised: the hook must not change the trial; the environment then sees a flag mismatch at the end."""
        try:
            pm, obs, self._g2_expect = g2_move_verdict(out, mv, self._g2_prev, self._g2_expect)
            self._g2_prev = obs
            return move_flags(pm)
        except Exception as e:  # noqa: BLE001
            return {"move": str(mv), "error": f"{type(e).__name__}: {e}", "ok_all": False, "g2_move_ok": False}

    # ---- critic context (pilot 2, P-154 D1; privileged, critic only, never passed to the policy) --------------------
    def schedule_context(self) -> dict:
        """Schedule numbers for the critic's decisions-left fraction, from the hook's own window schedule: the decision
        count of the current move and of a U / U' / U2 window with the current move's closing and hold lengths
        (ceil(window length / POLICY_EVERY): 65 / 65 / 85 in the P-148 format), the index of the current move and the
        decisions already taken in it (the current decision not counted)."""
        mv = self._mv
        b = mv["bounds"]
        n_close, n_h = b["P3"][1], b["P4"][1] - b["P4"][0]
        per = {name: math.ceil((n_close + 2 * n_h + self.secs(abs(np.pi / 2 * k) / (np.pi / 2))) / POLICY_EVERY)
               for name, k in (("U", 1), ("U'", -1), ("U2", 2))}
        return {"move_index": len(self.moves_log), "decisions_this_move": math.ceil(mv["win_len"] / POLICY_EVERY),
                "decisions_done": len(mv["calls"]), "decisions_per_move": per}

    def trial_context(self) -> dict:
        """Trial-level totals since t0 relative to arm A, computed as G2's rec["trial"] (two_arm.run: r.p_t0, r.R_t0),
        and the largest cubie misalignment from the cube lattice now (G2 checks it after the last move, <= 4 deg)."""
        from scipy.spatial.transform import Rotation
        pT, RT = self.rel()
        rot = Rotation.from_matrix(RT @ self.R_t0.T).as_rotvec()
        return {"core_slip_total_mm": float(np.linalg.norm(pT - self.p_t0) * 1e3),
                "core_rot_total_deg": float(np.degrees(np.linalg.norm(rot))),
                "max_lattice_residual_deg": max_lattice_residual_deg(self.ro.poses(self.d)[1])}

    def ramp_grip(self, target: float) -> None:
        mv = self._mv
        if mv is not None and self._phase == "P2" and target > float(self.d.ctrl[self.gB]):
            start = float(self.d.ctrl[self.gB])
            n_close = self.secs(abs(target - start) / TA.H.CLOSE_RATE)  # exactly TwoArm.ramp_grip's count
            n_h = self.secs(0.3)
            mv["bounds"] = {"P3": (0, n_close), "P4": (n_close, n_close + n_h),
                            "P5": (n_close + n_h, n_close + n_h + mv["n_roll"]),
                            "P6": (n_close + n_h + mv["n_roll"], n_close + 2 * n_h + mv["n_roll"])}
            mv["win_len"] = n_close + 2 * n_h + mv["n_roll"]
            self._phase, mv["w"] = "P3", 0
            self.cfg.policy.reset(mv["move"])
        super().ramp_grip(target)

    def _advance(self) -> None:
        """Called once at the start of every control step, before the controller: updates the phase and samples the
        wrist F/T for the observation; queries the policy at decision boundaries."""
        mv, d = self._mv, self.d
        if mv is None or self._phase in ("idle", "post"):
            return
        if self._phase in WINDOW and float(d.ctrl[self.gB]) == self.th_open:        # the open command (TA:808)
            self._phase = "P7"
            mv["win_end_k"] = self._k
        if self._phase == "P7" and self.integ:                                     # integral back on (TA:810)
            self._phase, mv["p8_k"], mv["p8_j"] = "P8", self._k, 0
        if self._phase == "P8":
            mv["p8_j"] += 1
            if mv["p8_j"] > self.secs(1.0):
                self._phase = "post"
        if mv["m_step"] % FT_OBS_EVERY == 0:                                       # 200 Hz, own noise stream
            s = np.concatenate([d.sensordata[self.ft_force_adr:self.ft_force_adr + 3],
                                d.sensordata[self.ft_torque_adr:self.ft_torque_adr + 3]])
            sig = np.array([FT_FORCE_NOISE] * 3 + [FT_TORQUE_NOISE] * 3)
            self._ft.append(s + self._ft_rng.normal(0.0, sig))
        mv["m_step"] += 1
        if self._phase in WINDOW:
            w = mv["w"]
            if not self._latched:
                for p in WINDOW:                                                    # schedule phase
                    lo, hi = mv["bounds"][p]
                    if lo <= w < hi:
                        self._phase = p
            if w == 0:
                mv["win_start_k"] = self._k
                mv["q_w0"] = d.qpos[self.qB].copy()
                self._tare = np.mean(self._ft, axis=0)
                if self.cfg.trace:
                    mv["state_sha256_at_window_start"] = self._audit_state_hash()
            if w % POLICY_EVERY == 0:
                obs = self.actor_observation()
                a = np.asarray(self.cfg.policy(obs.copy()), dtype=float).reshape(6)
                if not np.all(np.isfinite(a)):
                    raise G3ActionError(f"non-finite action {a.tolist()} at window step {w}")
                ac = np.clip(a, -1.0, 1.0)
                mv["clipped"] += int(np.any(ac != a))
                self._prev_a, self._a = self._a, ac
                mv["calls"].append(w)
                if self.cfg.trace:
                    self.obs_log.append(obs)
                    self.act_log.append(ac.copy())
            mv["w"] = w + 1

    def _residual(self):
        """(dp_W, v, dq7) for this step, or (None, None, 0.0) when the controller path is not touched (outside)."""
        ph = self._phase
        if ph in WINDOW or (ph == "P7" and self.cfg.tail == "spec"):
            f = 1.0
            if ph == "P6" and self.cfg.tail == "p6ramp":
                lo, hi = self._mv["bounds"]["P6"]
                f = 0.5 + 0.5 * np.cos(np.pi * min(max(self._mv["w"] - 1 - lo, 0), hi - lo) / (hi - lo))
        elif ph == "P8" and self.cfg.tail == "spec":
            n = self.secs(1.0)
            f = 0.5 + 0.5 * np.cos(np.pi * min(self._mv["p8_j"], n) / n)
        else:
            return None, None, 0.0
        a = self._a
        dp = (f * POS_BOUND_M) * (self.RBt @ a[0:3])
        v = (f * TILT_BOUND_RAD) * (a[3] * self.e1 + a[4] * self.e2)
        dq7 = 0.0 if self._latched else f * self._mv["s"] * ROLL_BOUND_RAD * float(a[5])
        return dp, v, dq7

    # ---- the three controller overrides (spec §3.3) -------------------------------------------------------------
    def impedance(self) -> None:
        self._advance()
        self._k += 1
        dp, v, dq7 = self._applied = self._residual()
        if dp is None:
            if self.cfg.trace:
                self._log(None, None, None)
            return super().impedance()                 # outside: untouched
        p_nom, a_nom = self.p_d, self.a_d
        th = float(np.linalg.norm(v))
        sinc = 1.0 if th == 0.0 else np.sin(th) / th
        try:
            self.p_d = p_nom + dp
            self.a_d = np.cos(th) * a_nom + sinc * np.cross(v, a_nom)
            if self.cfg.trace:
                self._log(self.p_d - p_nom, v, float(np.arctan2(np.linalg.norm(np.cross(self.a_d, a_nom)),
                                                                 self.a_d @ a_nom)))
            super().impedance()
        finally:
            self.p_d, self.a_d = p_nom, a_nom

    def j7_control(self) -> None:
        dq7 = 0.0 if self._latched else self._applied[2]
        if self._applied[0] is None:
            if self.cfg.trace:
                self._tr["dq7_deg"].append(0.0)
            return super().j7_control()
        nom = self.j7
        try:
            self.j7 = [nom[0] + dq7, nom[1], nom[2]]
            if self.cfg.trace:
                self._tr["dq7_deg"].append(float(np.degrees(self.j7[0] - nom[0])))
            super().j7_control()
        finally:
            self.j7 = nom

    def set_roll(self, q: float, qd: float = 0.0, qdd: float = 0.0) -> None:
        # G2's F/T freeze (TA:794) and stall freeze (TA:802) are the only zero-rate calls while rolling
        if self._mv is not None and not self._latched and self.acc.get("rolling") and qd == 0.0 and qdd == 0.0:
            self._latched = True
            self._mv["latch_k"] = self._k
            if self._phase in WINDOW:
                self._phase = "P6"
        super().set_roll(q, qd, qdd)

    # ---- the actor observation (spec §4.1; robot-side signals only) ----------------------------------------------
    def actor_observation(self) -> np.ndarray:
        """57-D, float32, clipped to [-10, 10]. Reads only: arm B / arm A joint qpos, qvel at their own addresses,
        arm B's gripper-base pose from forward kinematics (xpos/xmat of the robot body), d.ctrl of the robot
        actuators, the controller's setpoints (p_d, a_d, j7, roll0, roll_sign), the F/T samples taken by `_advance`,
        the arm B driver joint, and the schedule (commanded move, phase, window step, previous action)."""
        d, mv = self.d, self._mv
        s = mv["s"]
        q, qd = d.qpos[self.qB], d.qvel[self.vB]
        q_w0 = mv.get("q_w0", q)
        lim = self.m.actuator_ctrlrange[self.aB, 1]
        xb = d.xpos[self.bodyB]
        ab = d.xmat[self.bodyB].reshape(3, 3)[:, 2]
        er = np.cross(ab, self.a_d)
        ft = np.array(self._ft) if len(self._ft) else np.zeros((1, 6))
        ftm = ft.mean(axis=0) - self._tare
        w = mv["w"] or 0
        lo5, hi5 = mv["bounds"]["P5"]
        if w < lo5:
            rf = 0.0
        elif w >= hi5:
            rf = 1.0
        else:
            rf = 0.5 - 0.5 * np.cos(np.pi * (w - lo5 + 1) / mv["n_roll"])
        ph = np.array([self._phase == p for p in WINDOW], float)
        parts = [
            (q[:6] - q_w0[:6]) / 0.05,
            [s * (q[6] - self.roll0) / (np.pi / 2)],
            qd / 1.0,
            d.ctrl[self.aB] / lim,
            self.RBt.T @ (self.p_d - xb) * 1e3 / 3.0,
            np.degrees([er @ self.e1, er @ self.e2]) / 2.0,
            [s * np.degrees(self.roll_cmd() - q[6]) / 2.0],
            np.concatenate([ftm[:3] / 10.0, ftm[3:] / 0.5]),
            [np.max(np.abs(ft[:, 5])) / TR.FT_STOP],
            [d.qpos[self.q_grip] / 0.85],
            (d.ctrl[self.aA] - d.qpos[self.qA]) / 0.01,
            [mv["qt"] == 1, mv["qt"] == 3, mv["qt"] == 2],
            ph,
            [w / mv["win_len"]],
            [rf],
            self._a,                                     # the previous action a_{k-1} (0 at the first decision)
        ]
        obs = np.concatenate([np.asarray(p, float).ravel() for p in parts])
        assert obs.shape == (OBS_DIM,)
        return np.clip(obs, -OBS_CLIP, OBS_CLIP).astype(np.float32)

    # ---- privileged (critic / diagnostics only; NEVER passed to the policy) ---------------------------------------
    def _priv_move_start(self) -> None:
        _, r0 = self.ro.poses(self.d)
        self._priv = {"r0": r0, "members": self.ro.layer_members(self.d, self._mv["move"][0]), "rel0": self.rel()}

    def privileged_observation(self) -> dict:
        """Simulator state for a future critic (spec §4.2; a subset): the U layer angle relative to the core since the
        move start (mean over the members fixed then), and the core's slip and rotation relative to arm A."""
        from scipy.spatial.transform import Rotation
        pv = self._priv
        _, r = self.ro.poses(self.d)
        ang = self.ro.rotation_about_deg(pv["r0"], r, pv["members"], self._mv["move"][0])
        p1, R1 = self.rel()
        p0, R0 = pv["rel0"]
        face = self._mv["move"][0]
        rv = Rotation.from_matrix(R1 @ R0.T).as_rotvec()
        non = [i for i in range(26) if sum(map(abs, TA.scored.HOME_POSITIONS[i])) >= 2 and i not in pv["members"]]
        drift = np.abs(self.ro.rotation_about_deg(pv["r0"], r, non, face))
        a = self.acc
        ax = a.get("axis_world")
        st = self.ms.stats
        return {"layer_angle_deg": circular_mean_deg(ang), "core_slip_mm": float(np.linalg.norm(p1 - p0) * 1e3),
                "core_rot_deg": float(np.degrees(np.linalg.norm(rv))),
                # the fuller critic set (spec §4.2 subset; see experiments/G3_env/env/README.md)
                "drift_deg": float(drift.max()), "core_slip_vec_mm": ((p1 - p0) * 1e3).tolist(),
                "core_rot_vec_deg": np.degrees(rv).tolist(), "tip_force_N": float(self.tips_cubie_force()),
                "tool_torque_Nm": float(self.tool_torque(ax)) if ax is not None else 0.0,
                "pen_cubie_mm": float(a.get("pen_cubie", 0.0)), "pen_pad_mm": float(a.get("pen_pad", 0.0)),
                "contacts": [float(a.get(k, 0) > 0) for k in ("robot_cube_nonpad", "arm_arm", "robot_table",
                                                                "robot_stand", "robot_block", "cube_stand")],
                "t0_offset_mm": float(self.start.get("core_offset_from_nominal_mm", 0.0)),
                "max_near_tilt_deg": float(st.get("max_near_tilt_deg", 0.0)),
                "near_perpendicular": int(st.get("near_perpendicular", 0))}

    def _audit_state_hash(self) -> str:
        d = self.d
        return hashlib.sha256(d.qpos.tobytes() + d.qvel.tobytes() + d.act.tobytes() + d.ctrl.tobytes()).hexdigest()

    # ---- traces and summary -----------------------------------------------------------------------------------
    def _log(self, dp, v, tilt) -> None:
        t = self._tr
        t["phase"].append(PH[self._phase])
        if dp is None:
            t["dp_T_mm"].append((0.0, 0.0, 0.0))
            t["v_deg"].append((0.0, 0.0))
            t["tilt_deg"].append(0.0)
        else:
            t["dp_T_mm"].append(tuple(self.RBt.T @ dp * 1e3))
            t["v_deg"].append((float(np.degrees(v @ self.e1)), float(np.degrees(v @ self.e2))))
            t["tilt_deg"].append(float(np.degrees(tilt)))

    def traces(self) -> dict:
        out = {k: np.array(v) for k, v in self._tr.items()}
        out["obs"] = np.array(self.obs_log, np.float32).reshape(-1, OBS_DIM)
        out["act"] = np.array(self.act_log).reshape(-1, 6)
        return out

    def summary(self) -> dict:
        tr = self.traces() if self.cfg.trace else None
        out = {"bounds": BOUNDS, "tail": self.cfg.tail, "policy": type(self.cfg.policy).__name__,
               "control_steps": self._k, "magnet_callback": GM.NAME if self.fast_magnets else "original",
               "moves": []}
        for mv in self.moves_log:
            e = {k: mv.get(k) for k in ("move", "s", "n_roll", "win_len", "win_start_k", "win_end_k", "p8_k",
                                         "latch_k", "clipped", "state_sha256_at_window_start")}
            e["bounds"] = {k: list(v) for k, v in mv.get("bounds", {}).items()}
            e["n_calls"], e["call_steps"] = len(mv["calls"]), mv["calls"]
            out["moves"].append(e)
        if tr is not None:
            out["max_abs"] = {"dp_T_mm": float(np.abs(tr["dp_T_mm"]).max(initial=0.0)),
                              "v_deg": float(np.abs(tr["v_deg"]).max(initial=0.0)),
                              "tilt_deg": float(tr["tilt_deg"].max(initial=0.0)),
                              "dq7_deg": float(np.abs(tr["dq7_deg"]).max(initial=0.0))}
        return out


# ---- run-time substitution (spec §3.7): G2's own trial code with the subclass bound in -------------------------------
def check_seed(seed: int, block: str = "dev") -> None:
    lo, hi = SEED_BLOCKS[block]
    if not lo <= int(seed) <= hi:
        raise ValueError(f"seed {seed} outside the G3 {block} block {(lo, hi)}")


def run_trial(moves: str, seed: int, policy: ResidualPolicy | None, overrides: dict | None = None,
              tail: str = "spec", trace: bool = True, seed_block: str = "dev",
              on_move_end=None, fast_magnets: bool | None = None) -> tuple[dict, G3TwoArm | None]:
    """Runs G2's `trials.run_trial("seq", ...)` (start draw, configure, two_arm.run, G2's classification). With
    `policy=None` it is the plain G2 run (B0 reference); otherwise `two_arm.TwoArm` is bound to `G3TwoArm` for the
    duration of the call. `fast_magnets` (None = FAST_MAGNETS) selects G3TwoArm's magnet callback; it is ignored for
    the plain G2 run. Returns G2's record (with an added "g3" summary when a policy is used) and the arm."""
    global _CONFIG
    check_seed(seed, seed_block)
    kw = {"seed": int(seed), "moves": moves, "overrides": dict(overrides or {})}
    if policy is None:
        try:
            return TR.run_trial("seq", kw), None
        finally:
            TR.MagnetSystem.uninstall()
    orig = TA.TwoArm
    assert tail in TAILS, f"tail {tail!r} not in {TAILS}"
    _CONFIG, _LAST[:] = RunConfig(policy=policy, seed=int(seed), tail=tail, trace=trace, on_move_end=on_move_end,
                                  fast_magnets=fast_magnets), []
    TA.TwoArm = G3TwoArm
    try:
        rec = TR.run_trial("seq", kw)
    finally:
        TA.TwoArm = orig
        _CONFIG = None
        TR.MagnetSystem.uninstall()            # TA.run skips it if an exception other than its own two escapes
    arm = _LAST[0] if _LAST else None
    if arm is not None:
        rec["g3"] = arm.summary()
    return rec, arm


def make_policy(name: str, seed: int, const: str | None = None, bound: float = 1.0) -> ResidualPolicy | None:
    if name == "g2":
        return None
    if name == "zero":
        return ZeroResidual()
    if name == "const":
        return ConstantResidual([float(x) for x in const.split(",")])
    if name == "random":
        return RandomResidual(seed, bound)
    raise ValueError(name)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--moves", default="U")
    ap.add_argument("--policy", choices=("g2", "zero", "const", "random"), required=True)
    ap.add_argument("--const", default=None, help="6 comma-separated values in [-1, 1] for --policy const")
    ap.add_argument("--bound", type=float, default=1.0, help="B1 action bound (fraction of the full bounds)")
    ap.add_argument("--tail", choices=TAILS, default="spec")
    ap.add_argument("--magnets", choices=("default", "original", "fast"), default="default",
                    help="G3TwoArm magnet callback (default: FAST_MAGNETS); ignored for --policy g2")
    ap.add_argument("--out", required=True)
    ap.add_argument("--trace", default=None, help=".npz path for the per-step residual traces")
    a = ap.parse_args()
    t = time.perf_counter()
    fast = {"default": None, "original": False, "fast": True}[a.magnets]
    rec, arm = run_trial(a.moves, a.seed, make_policy(a.policy, a.seed, a.const, a.bound), tail=a.tail,
                         fast_magnets=fast)
    rec["g3_cli"] = {"policy": a.policy, "const": a.const, "bound": a.bound, "seed": a.seed, "moves": a.moves,
                     "tail": a.tail, "magnets": a.magnets, "process_wall_s": time.perf_counter() - t}
    Path(a.out).write_text(json.dumps(rec, indent=1, default=float))
    if a.trace and arm is not None:
        np.savez_compressed(a.trace, **arm.traces())
    print("G3_DONE", json.dumps({"pass": rec["pass"], "fail_reasons": rec["fail_reasons"],
                                 "final_qpos_sha256": rec.get("final_qpos_sha256"), "wall_s": rec.get("wall_s")}))


if __name__ == "__main__":
    main()
