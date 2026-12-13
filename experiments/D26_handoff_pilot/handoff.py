"""D26 handoff pilot, development slices 1-3 (UNSCORED; P-168; G4 preparation; no gate).

One A->B handoff after B1c's start (P-163), then B's solo hold, following PHASE_4_G4_HANDOFF_DESIGN.md (HD) §2.2:
  t0  B1c start (G3 fresh_run.FreshArm, settings "b1c"), G2 start draw for the seed
  H1  arm B approaches the G2 C1 one-layer grasp (two_arm.approach: 1 s cosine + 1 s settle, integral on)
  H2  arm B closes (G2: integral off, gripper ramp at the G2 rate, 0.3 s)
  H3  both-grip dwell 0.5 s (internal-force nulling: not in this slice; the internal force is logged)
  H4  arm A's ramped release: its gripper target goes to (measured gripper angle + RELEASE_PRE) then down at
      RELEASE_RATE rad/s for RELEASE_SPAN rad, then opens at the G2 rate; 0.3 s
  H5  arm A retreats RETREAT m along minus its own approach axis (joint targets from IK on an arm-A-only model,
      cosine in joint space over 1 s), 0.3 s
  H6  settle 1 s
  HOLD  arm B holds the whole cube alone for HOLD_S s
Controllers read robot state only (joint angles, commanded targets, the nominal layout). Cube state is read only by
the audit (metrics), as in G2. Nothing frozen is edited; the G2/G3 modules are imported.

Metrics (audit channel): support per step (a gripper supports when both of its fingertips have > SUPPORT_N normal force
on cubies), core pose relative to each gripper frame per phase, core height, oracle state before/after, per-cubie
lattice residual at t0 and end, G2 contact classes, magnet stats; robot-side signals logged next to them: B's wrist
F/T force (world frame, no noise), both gripper angles.
Slice 3: the A2 aperture check and the I1 interlock act online in the A->B direction (signals.py): a failed A2/I1
sends the receiver back (opens, returns to its pre-grasp) for one retry from H1; a second failure is SAFE_STOP (arm A
keeps the cube, nothing else runs). Fault injections (HD §6.3, --fault), all on controller targets or parameters:
  F1  receiver miss: B's gripper target stops at the 70 mm aperture angle (gripper calibration)
  F2  B's axial grasp target 8 mm short (along B's approach axis, toward its pre-grasp)
  F3  B's grip force set to 10 N (G2 minimum; TU.set_grip, a parameter set after t0, logged)
  F4  B's grasp and pre-grasp targets offset 3 mm along B's closing direction (from B's fingertip positions at t0,
      robot kinematics). HD writes "cube offset"; arm A's centring grasp at the start would remove a cube setup offset
      along this direction (A and B close along the same world axis), so the same relative offset is put on B.
  F5  deliberate unsupported release: A's ramped release runs after H1, before B closes (I1 bypassed by design)
Pilot blocks (HD §6.3, P-169):
  --hold straddle    B's C1 grasp at the G2-7 two_layer depth (insertion_u 0.025: across the U/E boundary by 6 mm)
  --start extended   setup (before t0, logged, as G2's start draw): cube offset +-EXT_OFF per axis and whole-cube
                     rotation +-EXT_ROT_DEG about each world axis (core free joint; cubies follow on their ball joints),
                     drawn from RNG [seed, 2602]; the G2 per-face misalignment draw is kept
  --delta D          contact-made inter-layer offset: after the H3 dwell, B rolls J7 so U turns by D deg about its
                     outward normal (G2 roll profile and controller), holds 0.5 s, then the handoff continues; no return
                     stage (A's re-grasp would meet a cube rotated by D about its axis)
Usage (WSL): python handoff.py --seed 29875 --out runs/ [--fault F1] [--hold straddle] [--start extended] [--delta 4]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "G3_env" / "diagnostics" / "squaring" / "fresh_check_b1c"))
import fresh_run as FR  # noqa: E402  (imports sq_run, of_run, residual_arm, two_arm, trials; edits none)
sys.path.insert(0, str(HERE))
import signals as SG  # noqa: E402

SQR, RA, TA, TR = FR.SQR, FR.RA, FR.TA, FR.TR
H, LY, bm = TA.H, TA.LY, TA.bm

SUPPORT_N = 0.5
RELEASE_PRE, RELEASE_RATE, RELEASE_SPAN = 0.02, 0.02, 0.06     # rad, rad/s, rad (HD §2.3)
RETREAT = 0.040
HOLD_S = 5.0
TRACE_EVERY = 10                                               # steps (5 ms)
SEEDS_OK = (29810, 29899)                                      # P-168 D-9


TRACE_BLOCK_ROWS = 4096                                        # P-194 F2: trace rows per preallocated block


class TraceBlocks:
    """P-194 F2 (D44): the audit trace stored in preallocated float64 blocks of TRACE_BLOCK_ROWS rows instead of a list
    of Python lists (about 1.1 kB per row as objects, 224 B as float64). append(row) takes the same row list as before;
    np.array(trace) gives exactly the array np.array(list_of_rows) gave (float64, (n, ncols); np.array([]) when empty):
    every element is converted to float64 once, as np.array does. Rows must all have the same length. Nothing reads the
    trace during a tour; only the end-of-tour np.array(h.trace)."""

    def __init__(self, block_rows: int = TRACE_BLOCK_ROWS):
        self._rows = int(block_rows)
        self._blocks: list[np.ndarray] = []
        self._fill = 0                                 # rows used in the last block
        self._ncol = None

    def append(self, row) -> None:
        r = np.asarray(row, dtype=np.float64)
        if r.ndim != 1 or (self._ncol is not None and r.shape[0] != self._ncol):
            raise ValueError(f"trace row of shape {r.shape}; expected ({self._ncol},)")
        if self._ncol is None:
            self._ncol = r.shape[0]
        if not self._blocks or self._fill == self._rows:
            self._blocks.append(np.empty((self._rows, self._ncol), dtype=np.float64))
            self._fill = 0
        self._blocks[-1][self._fill] = r
        self._fill += 1

    def __len__(self) -> int:
        return 0 if not self._blocks else (len(self._blocks) - 1) * self._rows + self._fill

    def __bool__(self) -> bool:
        return len(self) > 0

    def to_array(self) -> np.ndarray:
        if not self._blocks:
            return np.array([])
        return np.concatenate(self._blocks[:-1] + [self._blocks[-1][:self._fill]], axis=0)

    def __array__(self, dtype=None, copy=None):
        a = self.to_array()
        return a if dtype is None else a.astype(dtype, copy=False)


def rotdeg(Ra, Rb) -> float:
    return float(np.degrees(np.linalg.norm(Rotation.from_matrix(Rb @ Ra.T).as_rotvec())))


class Handoff:
    def __init__(self, arm):
        self.arm, self.m, self.d = arm, arm.m, arm.d
        self._arm_step = arm.step                  # bound original: arm.step may be routed through self.step (tour turns)
        m = self.m
        self.tipsA, self.tipsB = list(arm.tipsA), list(arm.tipsB)
        self.cub = set(arm.cubie.tolist())
        self.f6 = np.zeros(6)
        # the gripper actuators drive a tendon (= driver angle); the angle is read from the left driver joint
        self.qgA = m.jnt_qposadr[m.joint("left_driver_joint").id]
        self.qgB = m.jnt_qposadr[m.joint("B_left_driver_joint").id]
        sid = m.sensor("B_ft_force").id
        self.ft_adr, self.ft_site = int(m.sensor_adr[sid]), m.site("B_ft_site").id
        self.trace, self.phase, self.k = TraceBlocks(), "t0", 0     # P-194 F2: float64 blocks (was a list)
        self.min_support = {}
        self.unsupported_steps = {}
        self.mon = None
        self.first_unsupported_t = None

    # ---- audit-channel measurements ----------------------------------------------------------------------------
    def tip_forces(self) -> np.ndarray:
        d, f = self.d, np.zeros(4)
        idx = {g: i for i, g in enumerate(self.tipsA + self.tipsB)}
        for i in range(d.ncon):
            c = d.contact[i]
            g1, g2 = int(c.geom1), int(c.geom2)
            if g1 in idx and g2 in self.cub:
                j = idx[g1]
            elif g2 in idx and g1 in self.cub:
                j = idx[g2]
            else:
                continue
            mujoco.mj_contactForce(self.m, d, i, self.f6)
            f[j] += self.f6[0]
        return f

    def rel(self, body):
        d = self.d
        R, p = d.xmat[body].reshape(3, 3), d.xpos[body]
        return R.T @ (d.xpos[self.arm.core] - p), R.T @ d.xmat[self.arm.core].reshape(3, 3)

    def ft_world(self) -> np.ndarray:            # robot-side signal (noise-free here; noise is added at analysis)
        R = self.d.site_xmat[self.ft_site].reshape(3, 3)
        return R @ self.d.sensordata[self.ft_adr:self.ft_adr + 3]

    # ---- stepping ----------------------------------------------------------------------------------------------
    def step(self, n: int = 1) -> None:
        for _ in range(n):
            self._arm_step(1)
            f = self.tip_forces()
            sup = int(f[0] > SUPPORT_N and f[1] > SUPPORT_N) + int(f[2] > SUPPORT_N and f[3] > SUPPORT_N)
            ph = self.phase
            if self.mon is not None:
                self.mon.tick(ph)
            self.min_support[ph] = min(self.min_support.get(ph, 9), sup)
            self.unsupported_steps[ph] = self.unsupported_steps.get(ph, 0) + int(sup == 0)
            if sup == 0 and self.first_unsupported_t is None:
                self.first_unsupported_t = float(self.d.time)
            if self.k % TRACE_EVERY == 0:
                pA, _ = self.rel(self.arm.baseA)
                pB, _ = self.rel(self.arm.bodyB)
                d = self.d
                self.trace.append([float(d.time), PHASES.index(ph), sup, *f, *(pA * 1e3), *(pB * 1e3),
                                   float(d.xpos[self.arm.core][2] * 1e3), *self.ft_world(),
                                   float(d.qpos[self.qgA]), float(d.qpos[self.qgB]),
                                   *(d.xpos[self.arm.baseA] * 1e3), *(d.xpos[self.arm.bodyB] * 1e3),
                                   *(d.xpos[self.arm.core] * 1e3)])
            self.k += 1

    def secs(self, s: float) -> int:
        return self.arm.secs(s)

    # ---- arm A (joint-position servo) -------------------------------------------------------------------------
    def a_ik_local(self, q0: np.ndarray, dp_local: np.ndarray, dR_local: np.ndarray | None = None) -> np.ndarray:
        """IK for arm A's gripper base moved by (dp_local, dR_local), expressed in the gripper frame at joints q0, on an
        arm-A-only model (A's base is the world origin, as layout.solve). Robot state only."""
        mA = H.robot_spec(LY.robot_path()).compile()
        dA = mujoco.MjData(mA)
        qa = np.array([mA.jnt_qposadr[mA.joint(j).id] for j in bm.ARM_JOINTS])
        dA.qpos[qa] = q0
        mujoco.mj_kinematics(mA, dA)
        b = mA.body("xarm_gripper_base_link").id
        R, p = dA.xmat[b].reshape(3, 3).copy(), dA.xpos[b].copy()
        R1 = R if dR_local is None else R @ dR_local
        q1, e, er = LY.ik(mA, dA, "xarm_gripper_base_link", p + R @ dp_local, R1, [q0])
        assert e < 1e-5 and er < 1e-3, (e, er)
        # hold.robot_spec uninstalls the magnet callback (so it cannot run on a model being compiled); reinstall it,
        # as TwoArm.__init__ does after its own IK model (P-130). The per-step magnet counter checks this.
        self.arm.ms.install()
        return q1

    def a_fk(self, q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Arm A's gripper-base pose at joints q (arm-A-only model, A's base at the world origin). Robot state only."""
        mA = H.robot_spec(LY.robot_path()).compile()
        dA = mujoco.MjData(mA)
        dA.qpos[[mA.jnt_qposadr[mA.joint(j).id] for j in bm.ARM_JOINTS]] = q
        mujoco.mj_kinematics(mA, dA)
        b = mA.body("xarm_gripper_base_link").id
        self.arm.ms.install()                          # hold.robot_spec uninstalls the magnet callback (P-130)
        return dA.xpos[b].copy(), dA.xmat[b].reshape(3, 3).copy()

    def a_retreat_targets(self) -> np.ndarray:
        """IK for arm A's gripper base moved RETREAT along minus its approach axis, from A's COMMANDED joints."""
        return self.a_ik_local(np.array(self.d.ctrl[self.arm.aA], float), np.array([0.0, 0.0, -RETREAT]))

    def move_A(self, q1: np.ndarray, T: float) -> None:
        q0 = np.array(self.d.ctrl[self.arm.aA], float)
        n = self.secs(T)
        for k in range(1, n + 1):
            s = 0.5 - 0.5 * np.cos(np.pi * k / n)
            self.d.ctrl[self.arm.aA] = q0 + s * (q1 - q0)
            self.step(1)

    def release(self, act: int, qadr: int) -> dict:
        """Ramped release (HD §2.3) of one gripper: target to (measured angle + RELEASE_PRE) in 0.1 s, down at
        RELEASE_RATE over RELEASE_SPAN, then open at the G2 rate. Robot state only (its own driver angle)."""
        d, arm = self.d, self.arm
        qg = float(d.qpos[qadr])
        start = qg + RELEASE_PRE
        c0 = float(d.ctrl[act])
        n = self.secs(0.1)
        for k in range(1, n + 1):
            d.ctrl[act] = c0 + (start - c0) * k / n
            self.step(1)
        n = self.secs(RELEASE_SPAN / RELEASE_RATE)
        for k in range(1, n + 1):
            d.ctrl[act] = start - RELEASE_SPAN * k / n
            self.step(1)
        c1 = float(d.ctrl[act])
        n = self.secs(abs(c1 - arm.th_open) / H.CLOSE_RATE)
        for k in range(1, n + 1):
            d.ctrl[act] = c1 + (arm.th_open - c1) * k / n
            self.step(1)
        return {"gripper_angle_at_release_rad": qg}

    def release_A(self) -> dict:
        return self.release(self.arm.gA, self.qgA)


PHASES = ["t0", "H0", "H1", "H2", "H3", "H4", "H5", "H6", "HOLD", "R1", "R2", "R3", "R4", "R5", "R6", "BACK", "T1",
          "HOLD2"]
K_P_GIVER = 1000.0                                             # HD §2.2 H2: B as giver, N/m, normal to its axis
GIVER_KP_MODE = "aniso"     # "aniso": K_P_GIVER normal to B's axis only, the default K_P along it (HD §2.2 H2);
                            # "iso": K_P_GIVER in all directions (slice 2's implementation, a deviation from HD)
REGRASP = "clff"            # arm A's re-grasp target in R1 (all robot state only):
#   "none"  A's commanded grasp joints (slice 2)
#   "kin"   A's H3 gripper pose carried by B's measured gripper motion since H3 (B's kinematics), open loop
#   "cl"    "kin", then closed loop on A's own encoders: the measured gripper pose is servoed to that target
#           (A's position servo settles path-dependently, 0.45 mm short along its axis on dev seeds)
#   "clff"  "cl" with the target moved FF_AXIAL along A's approach axis (toward the cube): feed-forward for the
#           axial drag of A's closing pads on a B-held cube (+0.53..0.59 mm on dev seeds 29878-29880). Default since
#           slice 3: round trip 0.08-0.10 mm on 29878-29880, 0.10-0.12 mm on 29881/29882/29888 (out of sample)
REGRASP_MODES = ("none", "kin", "cl", "clff")
FF_AXIAL = 0.00055
CL_ITERS = 2
RETURN = True
FAULTS = (None, "F1", "F2", "F3", "F4", "F5")
F1_APERTURE_M, F2_SHORT_M, F3_GRIP_N, F4_OFFSET_M = 0.070, 0.008, 10.0, 0.003
NULL_TAU = True             # P-170: H3 nulling of the torque about B's axis (HD §2.2 H3 "nulling"; torque only)
NULL_TOL, NULL_PROBE_DEG, NULL_MAX_STEP_DEG, NULL_ITERS = 0.05, 0.25, 2.0, 3
HOLDS = {"c1": 0.014, "straddle": 0.025}                       # B's insertion (TU.INSERTION_U; G2 / G2-7 two_layer)
EXT_OFF, EXT_ROT_DEG = 0.002, 2.0                              # HD §6.3 blocks A2/B2
# P-173 step 1 (HD §6.6 (1)): the return goes to FIXED's next grasp (A enters R, pads on B/F), after a transit planned
# offline by transit.py (results/transit_plan.json). None = the pilot's return to the same grasp.
NEXT_GRASP = None
TRANSIT_RATE = 0.8                                             # rad/s, the fastest joint of each transit segment
NEXT_SEEDS_OK = ((29875, 29899), (28100, 28199))               # used reserve (P-173); fresh block (P-174)


def load_plan() -> dict:
    return json.loads((HERE / "results" / "transit_plan.json").read_text(encoding="utf-8"))


def extended_draw(seed: int) -> dict:
    rng = np.random.default_rng([seed, 2602])
    return {"cube_offset_m": rng.uniform(-EXT_OFF, EXT_OFF, 3).tolist(),
            "whole_cube_rot_deg_xyz": rng.uniform(-EXT_ROT_DEG, EXT_ROT_DEG, 3).tolist()}


def install_whole_cube_rotation(rot_deg_xyz) -> None:
    """Wraps G2's logged setup hook (scored.apply_setup_misalignment, called by TwoArm before the first step) so that
    it also rotates the whole cube about its centre: the core's free-joint quaternion is premultiplied by the world
    rotation (the cubies hang on ball joints in the core frame). A logged setup write before t0, as G2's start draw."""
    orig = TA.scored.apply_setup_misalignment
    if getattr(orig, "_d26", False):
        orig = orig._orig
    Rw = Rotation.from_euler("xyz", rot_deg_xyz, degrees=True)

    def wrapped(sim, mis):
        orig(sim, mis)
        m, d = sim.m, sim.d
        adr = m.jnt_qposadr[m.joint("core_free").id]
        q = d.qpos[adr + 3:adr + 7].copy()                         # MuJoCo (w, x, y, z)
        R0 = Rotation.from_quat([q[1], q[2], q[3], q[0]])
        x, y, z, w = (Rw * R0).as_quat()
        d.qpos[adr + 3:adr + 7] = [w, x, y, z]
        mujoco.mj_forward(m, d)
        sim.log_setup({"kind": "whole-cube rotation (D26 extended start)", "rot_deg_xyz": list(rot_deg_xyz)})

    wrapped._d26, wrapped._orig = True, orig
    TA.scored.apply_setup_misalignment = wrapped


def run(seed: int, fault: str | None = None, hold: str = "c1", start_mode: str = "g2",
        delta_deg: float | None = None) -> dict:
    if NEXT_GRASP is None:
        assert SEEDS_OK[0] <= seed <= SEEDS_OK[1], seed
    else:
        assert any(lo <= seed <= hi for lo, hi in NEXT_SEEDS_OK), seed
    assert fault in FAULTS, fault
    assert hold in HOLDS and start_mode in ("g2", "extended"), (hold, start_mode)
    SQR.SQ.clear()
    SQR.SQ.update(FR.FROZEN_ARMS["b1c"])
    start = TR.start_draw(seed)
    if start_mode == "extended":
        ext = extended_draw(seed)
        start = {**start, "cube_offset_m": ext["cube_offset_m"], "whole_cube_rot_deg_xyz": ext["whole_cube_rot_deg_xyz"]}
        install_whole_cube_rotation(ext["whole_cube_rot_deg_xyz"])
    TR.configure({"insertion_u": HOLDS[hold]}, start)
    cfg = RA.RunConfig(policy=RA.ZeroResidual(), seed=seed, trace=False)
    FR.FreshArm.ABORT_IF_VOID = False
    arm = FR.FreshArm(TR.L, TR.HC, TR.DEFAULTS["grip"], config=cfg)
    t0rec = FR.FreshArm.T0
    rec = {"seed": seed, "fault": fault, "start_draw": start, "t0": t0rec, "void": bool(t0rec["void_reasons"]),
           "hold": hold, "start_mode": start_mode, "delta_deg": delta_deg,
           "signals_thresholds": SG.ACTIVE, "giver_kp_mode": GIVER_KP_MODE, "regrasp": REGRASP, "null_tau": NULL_TAU,
           "ff_axial_mm": FF_AXIAL * 1e3 if REGRASP == "clff" else 0.0, "next_grasp": NEXT_GRASP}
    if rec["void"]:
        return rec
    h = Handoff(arm)
    h.mon = SG.Monitor(h, seed, LY.calib(), TA.FT_NOISE)
    finfo = {}
    close_target = bm.DRIVE_RANGE[1]
    if fault == "F1":
        close_target = h.mon.angle_for_aperture(F1_APERTURE_M)
        finfo["gripperB_target_rad"] = close_target
    elif fault == "F2":
        ax = (arm.pB_pre - arm.pB_grasp) / np.linalg.norm(arm.pB_pre - arm.pB_grasp)
        arm.pB_grasp = arm.pB_grasp + F2_SHORT_M * ax
        finfo["axis_world"] = ax.tolist()
    elif fault == "F3":
        TA.TU.set_grip(arm.m, LY.calib(), "B_gripper", F3_GRIP_N)
        finfo["B_forcerange"] = arm.m.actuator_forcerange[arm.gB].tolist()
    elif fault == "F4":
        u = arm.d.geom_xpos[h.tipsB[1]] - arm.d.geom_xpos[h.tipsB[0]]
        u = u / np.linalg.norm(u)
        arm.pB_grasp = arm.pB_grasp + F4_OFFSET_M * u
        arm.pB_pre = arm.pB_pre + F4_OFFSET_M * u
        finfo["closing_dir_world"] = u.tolist()
    rec["fault_info"] = finfo
    d, ro = arm.d, arm.ro
    obs0 = ro.observe(d)
    res0 = TA.lattice_residual_deg(ro.poses(d)[1])
    z0 = float(d.xpos[arm.core][2])
    phases, poses = {}, {}

    _, rots_t0 = ro.poses(d)
    memU, memD = ro.layer_members(d, "U"), ro.layer_members(d, "D")
    layer_off = {}

    def mark(name):
        _, rots = ro.poses(d)
        layer_off[name] = float(np.mean(ro.rotation_about_deg(rots_t0, rots, memU, "U"))
                                - np.mean(ro.rotation_about_deg(rots_t0, rots, memD, "U")))
        pA, RA_ = h.rel(arm.baseA)
        pB, RB_ = h.rel(arm.bodyB)
        poses[name] = {"A": (pA, RA_), "B": (pB, RB_)}

    def run_phase(name, fn):
        h.phase = name
        arm.new_acc()
        t = float(d.time)
        out = fn() or {}
        out.update({k: v for k, v in arm.acc.items() if k in TA.CONTACT_KEYS or k in ("pen_pad", "track_err_mm")})
        out["sim_s"] = float(d.time) - t
        out["min_support"] = h.min_support.get(name)
        out["unsupported_steps"] = h.unsupported_steps.get(name, 0)
        out["ft_world_end_N"] = h.ft_world().round(3).tolist()
        phases[name] = out
        mark(name)

    mark("t0")

    def h1():
        r = {}
        n = arm.secs(1.0)
        for k in range(1, n + 1):
            s = 0.5 - 0.5 * np.cos(np.pi * k / n)
            arm.p_d = arm.pB_pre + s * (arm.pB_grasp - arm.pB_pre)
            h.step(1)
        h.step(arm.secs(1.0))
        r["final_err_mm"] = float(np.linalg.norm(arm.p_d - d.xpos[arm.bodyB]) * 1e3)
        return r

    def h2():
        arm.integ = False
        startg = float(d.ctrl[arm.gB])
        target = close_target
        n = arm.secs(abs(target - startg) / H.CLOSE_RATE)
        for k in range(1, n + 1):
            d.ctrl[arm.gB] = startg + (target - startg) * k / n
            h.step(1)
        h.step(arm.secs(0.3))
        return {"gripperB_angle_rad": float(d.qpos[h.qgB])}

    kin = {}

    def roll_layer(deg: float, T: float) -> None:
        """B rolls J7 so that the held layer turns by deg about U's outward normal (G2 roll profile, nominal-layout
        sign arm.roll_sign), then holds the command."""
        dl = np.radians(deg)
        start_r = arm.roll_cmd()
        n = arm.secs(T)
        Aamp, Tn = arm.roll_sign * dl, n * arm.m.opt.timestep
        for k in range(1, n + 1):
            ph = np.pi * k / n
            arm.set_roll(start_r + Aamp * (0.5 - 0.5 * np.cos(ph)), Aamp * np.pi / (2 * Tn) * np.sin(ph),
                         Aamp * np.pi ** 2 / (2 * Tn ** 2) * np.cos(ph))
            h.step(1)
        arm.set_roll(arm.roll_cmd())

    def tau_now(n: int = 20) -> float:                 # B's wrist torque about its axis: the monitor's noisy samples
        return float(np.mean([x["tau"][2] for x in h.mon.samples["H3"][-n:]]))

    def null_tau() -> dict:
        """P-170: probe-and-secant nulling of B's wrist torque about its axis before the release (robot signals only).
        Dev runs 29894/29895: the torque falls as the layer turns positive (-0.006..-0.024 N.m/deg), so a correction
        of the sign of tau reduces |tau|. A probe step measures the local slope; the next step is the secant estimate,
        clipped to NULL_MAX_STEP_DEG. Stops below NULL_TOL or after NULL_ITERS; aborts on an unexpected slope sign."""
        log = {"tau0": tau_now(), "steps_deg": [], "tau": [], "slope_Nm_per_deg": [], "stopped": None}
        tau = log["tau0"]
        if abs(tau) < NULL_TOL:
            log["stopped"] = "below tolerance"
            return log
        step = NULL_PROBE_DEG * np.sign(tau)
        total = 0.0
        for _ in range(NULL_ITERS):
            roll_layer(step, 0.1)
            h.step(arm.secs(0.15))
            total += step
            t1 = tau_now()
            slope = (t1 - tau) / step
            log["steps_deg"].append(float(step))
            log["tau"].append(t1)
            log["slope_Nm_per_deg"].append(float(slope))
            tau = t1
            if abs(tau) < NULL_TOL:
                log["stopped"] = "below tolerance"
                break
            if slope >= 0:
                log["stopped"] = "unexpected slope sign"
                break
            step = float(np.clip(-tau / slope, -NULL_MAX_STEP_DEG, NULL_MAX_STEP_DEG))
        else:
            log["stopped"] = "iterations"
        log["total_deg"] = float(total)
        log["tau_end"] = tau
        return log

    def h3():
        h.step(arm.secs(0.5))
        out = {}
        if NULL_TAU:
            out["null_tau"] = null_tau()
            h.step(arm.secs(0.2))
        if delta_deg is not None:                     # HD §6.2 step 3: B rolls J7 by delta (G2 roll profile), holds
            roll_layer(delta_deg, max(0.3, abs(delta_deg) / 90.0))
            h.step(arm.secs(0.5))
        kin["B_H3"] = (d.xpos[arm.bodyB].copy(), d.xmat[arm.bodyB].reshape(3, 3).copy())
        kin["A_H3"] = (d.xpos[arm.baseA].copy(), d.xmat[arm.baseA].reshape(3, 3).copy())
        return out

    def h4():
        r = h.release_A()
        h.step(arm.secs(0.3))
        return r

    q_grasp = np.array(d.ctrl[arm.aA], float)        # A's commanded grasp joints (robot state)
    q_ret = h.a_retreat_targets()

    def h5():
        h.move_A(q_ret, 1.0)
        h.step(arm.secs(0.3))
        return {}

    def h6():
        h.step(arm.secs(1.0))
        return {}

    def hold():
        h.step(arm.secs(HOLD_S))
        return {}

    # ---- return stage (HD §6.2 step 6, D-5): B gives, A receives (stiff), B compliant with a lowered K_P ----
    def r1():                                         # A re-approaches its grasp joints, open
        out = {}
        q_tgt = q_grasp
        if REGRASP != "none":
            # B holds the cube; B's gripper motion since H3 (from B's joint encoders) moves the cube with it. A's target
            # is A's H3 gripper pose carried by that motion, expressed in A's H3 gripper frame (robot state only).
            (pB0, RB0), (pB1, RB1) = kin["B_H3"], (d.xpos[arm.bodyB].copy(), d.xmat[arm.bodyB].reshape(3, 3).copy())
            pA0, RA0 = kin["A_H3"]
            Rm = RB1 @ RB0.T
            pA1, RA1 = Rm @ (pA0 - pB0) + pB1, Rm @ RA0
            if REGRASP == "clff":
                pA1 = pA1 + FF_AXIAL * RA1[:, 2]
            dp_local, dR_local = RA0.T @ (pA1 - pA0), RA0.T @ RA1
            q_tgt = h.a_ik_local(q_grasp, dp_local, dR_local)
            out["regrasp_dp_local_mm"] = (dp_local * 1e3).round(4).tolist()
            out["regrasp_drot_deg"] = rotdeg(np.eye(3), dR_local)
        h.move_A(q_tgt, 1.0)
        h.step(arm.secs(1.0))
        if REGRASP in ("cl", "clff"):
            errs = []
            for _ in range(CL_ITERS):
                pm, Rm_ = d.xpos[arm.baseA].copy(), d.xmat[arm.baseA].reshape(3, 3).copy()   # A's encoders (FK)
                e_loc, eR = Rm_.T @ (pA1 - pm), Rm_.T @ RA1
                errs.append((e_loc * 1e3).round(4).tolist())
                q_tgt = h.a_ik_local(np.array(d.ctrl[arm.aA], float), e_loc, eR)
                h.move_A(q_tgt, 0.3)
                h.step(arm.secs(0.5))
            pm = d.xpos[arm.baseA].copy()
            errs.append((d.xmat[arm.baseA].reshape(3, 3).T @ (pA1 - pm) * 1e3).round(4).tolist())
            out["cl_err_local_mm"] = errs
        return out

    plan = load_plan() if NEXT_GRASP is not None else None

    def t1():                                         # A's transit (offline plan; joint-space segments, A open)
        wps = [np.array(w) for w in plan["chosen"]["waypoints"]]
        seg = []
        q = np.array(d.ctrl[arm.aA], float)
        for w in wps:
            T = max(0.3, float(np.max(np.abs(w - q))) / TRANSIT_RATE)
            h.move_A(w, T)
            seg.append(T)
            q = w
        h.step(arm.secs(0.5))
        return {"segments_s": seg, "start_dev_rad": float(np.max(np.abs(wps[0] - np.array(plan["qA_retreat"]))))}

    def next_target():
        """A's target at the next grasp, from robot state only: A's H3 gripper pose composed with the nominal transform
        from the G2 grasp to the next grasp (D22 geometry), carried by B's measured gripper motion since H3."""
        RA0n, pA0n = np.array(plan["RA_g2"]), np.array(plan["pA_g2"])
        R1n, p1n = np.array(plan["chosen"]["R_grasp"]), np.array(plan["chosen"]["p_grasp"])
        R_rel, p_rel = RA0n.T @ R1n, RA0n.T @ (p1n - pA0n)
        pA0, RA0 = kin["A_H3"]
        R1, p1 = RA0 @ R_rel, pA0 + RA0 @ p_rel
        (pB0, RB0), (pB1, RB1) = kin["B_H3"], (d.xpos[arm.bodyB].copy(), d.xmat[arm.bodyB].reshape(3, 3).copy())
        Rm = RB1 @ RB0.T
        return Rm @ (p1 - pB0) + pB1, Rm @ R1

    def a_ik_world(q0, p, R):                         # IK for a world gripper pose, expressed in the frame at q0
        dq = h.a_fk(q0)
        return h.a_ik_local(q0, dq[1].T @ (p - dq[0]), dq[1].T @ R)

    def r1_next():                                    # approach the next grasp (open), then CL on A's encoders
        p1, R1 = next_target()
        q_app = a_ik_world(np.array(plan["chosen"]["q_app"]), p1 - TA.APPROACH * R1[:, 2], R1)
        h.move_A(q_app, 1.0)
        h.step(arm.secs(0.3))
        q = q_app
        for s_ in np.linspace(0, 1, 6)[1:]:          # Cartesian approach along A's axis (5 IK steps, 1 s)
            pt = p1 - (1 - s_) * TA.APPROACH * R1[:, 2]
            q = a_ik_world(q, pt, R1)
            h.move_A(q, 0.2)
        h.step(arm.secs(1.0))
        errs = []
        for _ in range(CL_ITERS):
            pm, Rm_ = d.xpos[arm.baseA].copy(), d.xmat[arm.baseA].reshape(3, 3).copy()   # A's encoders (FK)
            e_loc, eR = Rm_.T @ (p1 - pm), Rm_.T @ R1
            errs.append((e_loc * 1e3).round(4).tolist())
            q = h.a_ik_local(np.array(d.ctrl[arm.aA], float), e_loc, eR)
            h.move_A(q, 0.3)
            h.step(arm.secs(0.5))
        pm = d.xpos[arm.baseA].copy()
        errs.append((d.xmat[arm.baseA].reshape(3, 3).T @ (p1 - pm) * 1e3).round(4).tolist())
        kin["A_next"] = (p1, R1)
        return {"cl_err_local_mm": errs, "target_world_mm": (p1 * 1e3).round(3).tolist()}

    def hold2():                                      # A holds the cube alone at the next grasp
        h.step(arm.secs(HOLD_S))
        return {}

    def r2():                                         # B softens, A force-closes at the G2 rate
        if GIVER_KP_MODE == "aniso":
            ax = (arm.pB_pre - arm.pB_grasp) / np.linalg.norm(arm.pB_pre - arm.pB_grasp)
            assert abs(abs(ax[0]) - 1.0) < 1e-9, ax                    # B's axis is world x (nominal layout)
            TA.K_P = np.array([TR.DEFAULTS["kp"], K_P_GIVER, K_P_GIVER])
        else:
            TA.K_P = K_P_GIVER
        start_g = float(d.ctrl[arm.gA])
        n = arm.secs(abs(bm.DRIVE_RANGE[1] - start_g) / H.CLOSE_RATE)
        for k in range(1, n + 1):
            d.ctrl[arm.gA] = start_g + (bm.DRIVE_RANGE[1] - start_g) * k / n
            h.step(1)
        h.step(arm.secs(0.3))
        return {"gripperA_angle_rad": float(d.qpos[h.qgA])}

    def r3():
        h.step(arm.secs(0.5))
        return {}

    def r4():                                         # B's ramped release, then G2's post-open integral on
        r = h.release(arm.gB, h.qgB)
        h.step(arm.secs(0.3))
        arm.integ = True
        TA.K_P = TR.DEFAULTS["kp"]
        return r

    def r5():                                         # B back to its pre-grasp pose (G2 approach reversed)
        n = arm.secs(1.0)
        p0 = arm.p_d.copy()
        for k in range(1, n + 1):
            s = 0.5 - 0.5 * np.cos(np.pi * k / n)
            arm.p_d = p0 + s * (arm.pB_pre - p0)
            h.step(1)
        h.step(arm.secs(0.3))
        return {}

    def r6():
        h.step(arm.secs(1.0))
        return {}

    def h0():                                         # HD H0 pre-check: B free and parked; F/T tare (as D23)
        h.step(arm.secs(0.5))
        h.mon.take_tare("H0")
        return {"tare_world_N": None if h.mon.tare is None else h.mon.tare.round(3).tolist()}

    def back():                                       # HD A2 path: the receiver opens and returns to its pre-grasp
        c0 = float(d.ctrl[arm.gB])
        n = arm.secs(abs(c0 - arm.th_open) / H.CLOSE_RATE)
        for k in range(1, n + 1):
            d.ctrl[arm.gB] = c0 + (arm.th_open - c0) * k / n
            h.step(1)
        arm.integ = True
        n = arm.secs(1.0)
        p0 = arm.p_d.copy()
        for k in range(1, n + 1):
            s = 0.5 - 0.5 * np.cos(np.pi * k / n)
            arm.p_d = p0 + s * (arm.pB_pre - p0)
            h.step(1)
        h.step(arm.secs(0.3))
        return {}

    def rename_attempt(a):
        for key in ("H1", "H2", "H3", "BACK"):
            new = f"{key}_try{a}"
            for dct in (phases, poses, h.min_support, h.unsupported_steps):
                if key in dct:
                    dct[new] = dct.pop(key)
            h.mon.rename(key, new)

    rec["safe_stop"] = None
    completed = False
    try:
        run_phase("H0", h0)
        if fault == "F5":                             # deliberate unsupported release (positive control)
            for name, fn in (("H1", h1), ("H4", h4), ("H2", h2), ("H3", h3), ("H5", h5), ("H6", h6), ("HOLD", hold)):
                run_phase(name, fn)
        else:
            for attempt in (1, 2):
                run_phase("H1", h1)
                run_phase("H2", h2)
                ok = h.mon.a2_now("H2", "apB")["ok"]
                if ok:
                    run_phase("H3", h3)
                    ok = h.mon.i1_now("H2", "apB")["ok"]
                if ok:
                    break
                run_phase("BACK", back)
                rename_attempt(attempt)
            if ok:
                for name, fn in (("H4", h4), ("H5", h5), ("H6", h6), ("HOLD", hold)):
                    run_phase(name, fn)
                completed = True
                if RETURN and delta_deg is None:
                    stage = ((("T1", t1), ("R1", r1_next)) if NEXT_GRASP is not None else (("R1", r1),))
                    stage += (("R2", r2), ("R3", r3), ("R4", r4), ("R5", r5), ("R6", r6))
                    stage += ((("HOLD2", hold2),) if NEXT_GRASP is not None else ())
                    for name, fn in stage:
                        run_phase(name, fn)
            else:
                rec["safe_stop"] = {"reason": "A2/I1 failed twice", "t": float(d.time)}
    finally:
        TA.K_P = TR.DEFAULTS["kp"]
    rec["handoff_completed"] = completed
    rec["online_decisions"] = h.mon.online
    rec["first_unsupported_t"] = h.first_unsupported_t

    def dpose(a, b, frame):
        if a not in poses or b not in poses:
            return None
        (p0, R0), (p1, R1) = poses[a][frame], poses[b][frame]
        return {"slip_mm": float(np.linalg.norm(p1 - p0) * 1e3), "rot_deg": rotdeg(R0, R1),
                "delta_mm_in_frame": ((p1 - p0) * 1e3).round(4).tolist()}

    rec["signals"] = h.mon.evaluate()
    obs1 = ro.observe(d)
    res1 = TA.lattice_residual_deg(ro.poses(d)[1])
    rec.update({
        "phases": phases,
        "cube_rel_A_t0_to_H3": dpose("t0", "H3", "A"),
        "cube_rel_B_H2_to_H6": dpose("H2", "H6", "B"),
        "cube_rel_B_H6_to_HOLD": dpose("H6", "HOLD", "B"),
        "cube_rel_A_R2_to_R6": dpose("R2", "R6", "A"),
        "cube_rel_A_t0_to_R6": dpose("t0", "R6", "A") if NEXT_GRASP is None else None,
        "cube_rel_A_R6_to_HOLD2": dpose("R6", "HOLD2", "A"),
        "core_drop_mm": float((z0 - d.xpos[arm.core][2]) * 1e3),
        "layer_offset_U_minus_D_deg": layer_off,
        "state_valid_before": bool(obs0.valid), "state_valid_after": bool(obs1.valid),
        "state_unchanged": bool(obs0.valid and obs1.valid and obs0.state == obs1.state),
        "residual_t0_max_deg": float(np.max(np.abs(res0))), "residual_end_max_deg": float(np.max(np.abs(res1))),
        "unsupported_steps_total": int(sum(h.unsupported_steps.values())),
        "magnets": arm.magnet_stats(),
        "audit_violations": list(getattr(arm.sim, "violations", []) or []),
    })
    if NEXT_GRASP is not None and "R6" in poses:
        # audit: the core's offset in A's gripper frame at the next grasp vs the nominal D22 geometry (cube centre)
        R1n, p1n = np.array(plan["chosen"]["R_grasp"]), np.array(plan["chosen"]["p_grasp"])
        C = np.array([TR.L / 2, 0.0, TR.HC])
        nom1 = R1n.T @ (C - p1n)
        RA0n, pA0n = np.array(plan["RA_g2"]), np.array(plan["pA_g2"])
        nom0 = RA0n.T @ (C - pA0n)
        rec["grasp_offset_mm"] = {ph: ((poses[ph]["A"][0] - (nom1 if ph in ("R6", "HOLD2") else nom0)) * 1e3)
                                  .round(3).tolist() for ph in ("t0", "H3", "R6", "HOLD2") if ph in poses}
    rec["_trace"] = np.array(h.trace)
    rec["_signals"] = h.mon.export()
    return rec


def main() -> None:
    global GIVER_KP_MODE, REGRASP, NULL_TAU, NEXT_GRASP
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", default=str(HERE / "runs"))
    ap.add_argument("--fault", default=None, choices=[f for f in FAULTS if f])
    ap.add_argument("--giver-kp", default=GIVER_KP_MODE, choices=["aniso", "iso"])
    ap.add_argument("--regrasp", default=REGRASP, choices=REGRASP_MODES)
    ap.add_argument("--tag", default="", help="suffix for output files (variants)")
    ap.add_argument("--hold", default="c1", choices=list(HOLDS))
    ap.add_argument("--start", default="g2", choices=["g2", "extended"])
    ap.add_argument("--delta", type=float, default=None)
    ap.add_argument("--no-null", action="store_true", help="disable P-170 torque nulling (slice-4 behaviour)")
    ap.add_argument("--next", default=None, choices=["R"], help="P-173: B->A at FIXED's next grasp (A enters R)")
    a = ap.parse_args()
    GIVER_KP_MODE, REGRASP = a.giver_kp, a.regrasp
    NULL_TAU = not a.no_null
    NEXT_GRASP = a.next
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t = time.perf_counter()
    try:
        rec = run(a.seed, a.fault, a.hold, a.start, a.delta)
    except Exception as e:  # noqa: BLE001
        rec = {"seed": a.seed, "harness_error": f"{type(e).__name__}: {e}\n{traceback.format_exc()[-2000:]}"}
    finally:
        TR.MagnetSystem.uninstall()
    rec["wall_s"] = time.perf_counter() - t
    tr = rec.pop("_trace", None)
    sig = rec.pop("_signals", None)
    tag = f"{a.seed}" + (f"_{a.fault}" if a.fault else "") + (f"_{a.tag}" if a.tag else "")
    if tr is not None:
        np.savez_compressed(out / f"trace_{tag}.npz", tr=tr, phases=np.array(PHASES))
    if sig is not None:
        np.savez_compressed(out / f"signals_{tag}.npz", **sig)
    (out / f"handoff_{tag}.json").write_text(json.dumps(rec, indent=1, default=float))
    keys = ("fault", "handoff_completed", "safe_stop", "first_unsupported_t", "void", "state_unchanged",
            "core_drop_mm", "unsupported_steps_total", "cube_rel_B_H2_to_H6",
            "cube_rel_B_H6_to_HOLD", "residual_end_max_deg", "harness_error")
    print("HANDOFF_DONE", json.dumps({k: rec.get(k) for k in keys}, default=float)[:1500])


if __name__ == "__main__":
    main()
