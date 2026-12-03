"""D26 handoff pilot, development slice 1 (UNSCORED; P-168; G4 preparation; no gate).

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
Usage (WSL): python handoff.py --seed 29875 --out runs/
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


def rotdeg(Ra, Rb) -> float:
    return float(np.degrees(np.linalg.norm(Rotation.from_matrix(Rb @ Ra.T).as_rotvec())))


class Handoff:
    def __init__(self, arm):
        self.arm, self.m, self.d = arm, arm.m, arm.d
        m = self.m
        self.tipsA, self.tipsB = list(arm.tipsA), list(arm.tipsB)
        self.cub = set(arm.cubie.tolist())
        self.f6 = np.zeros(6)
        # the gripper actuators drive a tendon (= driver angle); the angle is read from the left driver joint
        self.qgA = m.jnt_qposadr[m.joint("left_driver_joint").id]
        self.qgB = m.jnt_qposadr[m.joint("B_left_driver_joint").id]
        sid = m.sensor("B_ft_force").id
        self.ft_adr, self.ft_site = int(m.sensor_adr[sid]), m.site("B_ft_site").id
        self.trace, self.phase, self.k = [], "t0", 0
        self.min_support = {}
        self.unsupported_steps = {}
        self.mon = None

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
            self.arm.step(1)
            f = self.tip_forces()
            sup = int(f[0] > SUPPORT_N and f[1] > SUPPORT_N) + int(f[2] > SUPPORT_N and f[3] > SUPPORT_N)
            ph = self.phase
            if self.mon is not None:
                self.mon.tick(ph)
            self.min_support[ph] = min(self.min_support.get(ph, 9), sup)
            self.unsupported_steps[ph] = self.unsupported_steps.get(ph, 0) + int(sup == 0)
            if self.k % TRACE_EVERY == 0:
                pA, _ = self.rel(self.arm.baseA)
                pB, _ = self.rel(self.arm.bodyB)
                d = self.d
                self.trace.append([float(d.time), PHASES.index(ph), sup, *f, *(pA * 1e3), *(pB * 1e3),
                                   float(d.xpos[self.arm.core][2] * 1e3), *self.ft_world(),
                                   float(d.qpos[self.qgA]), float(d.qpos[self.qgB])])
            self.k += 1

    def secs(self, s: float) -> int:
        return self.arm.secs(s)

    # ---- arm A (joint-position servo) -------------------------------------------------------------------------
    def a_retreat_targets(self) -> np.ndarray:
        """IK for arm A's gripper base moved RETREAT along minus its approach axis, from A's COMMANDED joints (robot
        state only), on an arm-A-only model (A's base is the world origin, as layout.solve)."""
        mA = H.robot_spec(LY.robot_path()).compile()
        dA = mujoco.MjData(mA)
        qa = np.array([mA.jnt_qposadr[mA.joint(j).id] for j in bm.ARM_JOINTS])
        q0 = np.array(self.d.ctrl[self.arm.aA], float)
        dA.qpos[qa] = q0
        mujoco.mj_kinematics(mA, dA)
        b = mA.body("xarm_gripper_base_link").id
        R, p = dA.xmat[b].reshape(3, 3).copy(), dA.xpos[b].copy()
        q1, e, er = LY.ik(mA, dA, "xarm_gripper_base_link", p - RETREAT * R[:, 2], R, [q0])
        assert e < 1e-5 and er < 1e-3, (e, er)
        # hold.robot_spec uninstalls the magnet callback (so it cannot run on a model being compiled); reinstall it,
        # as TwoArm.__init__ does after its own IK model (P-130). The per-step magnet counter checks this.
        self.arm.ms.install()
        return q1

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


PHASES = ["t0", "H0", "H1", "H2", "H3", "H4", "H5", "H6", "HOLD", "R1", "R2", "R3", "R4", "R5", "R6"]
K_P_GIVER = 1000.0                                             # HD §2.2 H2: B as giver, N/m
RETURN = True


def run(seed: int) -> dict:
    assert SEEDS_OK[0] <= seed <= SEEDS_OK[1], seed
    SQR.SQ.clear()
    SQR.SQ.update(FR.FROZEN_ARMS["b1c"])
    start = TR.start_draw(seed)
    TR.configure({}, start)
    cfg = RA.RunConfig(policy=RA.ZeroResidual(), seed=seed, trace=False)
    FR.FreshArm.ABORT_IF_VOID = False
    arm = FR.FreshArm(TR.L, TR.HC, TR.DEFAULTS["grip"], config=cfg)
    t0rec = FR.FreshArm.T0
    rec = {"seed": seed, "start_draw": start, "t0": t0rec, "void": bool(t0rec["void_reasons"])}
    if rec["void"]:
        return rec
    h = Handoff(arm)
    h.mon = SG.Monitor(h, seed, LY.calib(), TA.FT_NOISE)
    d, ro = arm.d, arm.ro
    obs0 = ro.observe(d)
    res0 = TA.lattice_residual_deg(ro.poses(d)[1])
    z0 = float(d.xpos[arm.core][2])
    phases, poses = {}, {}

    def mark(name):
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
        target = bm.DRIVE_RANGE[1]
        n = arm.secs(abs(target - startg) / H.CLOSE_RATE)
        for k in range(1, n + 1):
            d.ctrl[arm.gB] = startg + (target - startg) * k / n
            h.step(1)
        h.step(arm.secs(0.3))
        return {"gripperB_angle_rad": float(d.qpos[h.qgB])}

    def h3():
        h.step(arm.secs(0.5))
        return {}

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
        h.move_A(q_grasp, 1.0)
        h.step(arm.secs(1.0))
        return {}

    def r2():                                         # B softens, A force-closes at the G2 rate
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

    seq = [("H0", h0), ("H1", h1), ("H2", h2), ("H3", h3), ("H4", h4), ("H5", h5), ("H6", h6), ("HOLD", hold)]
    if RETURN:
        seq += [("R1", r1), ("R2", r2), ("R3", r3), ("R4", r4), ("R5", r5), ("R6", r6)]
    try:
        for name, fn in seq:
            run_phase(name, fn)
    finally:
        TA.K_P = TR.DEFAULTS["kp"]

    def dpose(a, b, frame):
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
        **({"cube_rel_A_R2_to_R6": dpose("R2", "R6", "A"), "cube_rel_A_t0_to_R6": dpose("t0", "R6", "A")}
           if RETURN else {}),
        "core_drop_mm": float((z0 - d.xpos[arm.core][2]) * 1e3),
        "state_valid_before": bool(obs0.valid), "state_valid_after": bool(obs1.valid),
        "state_unchanged": bool(obs0.valid and obs1.valid and obs0.state == obs1.state),
        "residual_t0_max_deg": float(np.max(np.abs(res0))), "residual_end_max_deg": float(np.max(np.abs(res1))),
        "unsupported_steps_total": int(sum(h.unsupported_steps.values())),
        "magnets": arm.magnet_stats(),
        "audit_violations": list(getattr(arm.sim, "violations", []) or []),
    })
    rec["_trace"] = np.array(h.trace)
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", default=str(HERE / "runs"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t = time.perf_counter()
    try:
        rec = run(a.seed)
    except Exception as e:  # noqa: BLE001
        rec = {"seed": a.seed, "harness_error": f"{type(e).__name__}: {e}\n{traceback.format_exc()[-2000:]}"}
    finally:
        TR.MagnetSystem.uninstall()
    rec["wall_s"] = time.perf_counter() - t
    tr = rec.pop("_trace", None)
    if tr is not None:
        np.savez(out / f"trace_{a.seed}.npz", tr=tr, phases=np.array(PHASES))
    (out / f"handoff_{a.seed}.json").write_text(json.dumps(rec, indent=1, default=float))
    keys = ("void", "state_unchanged", "core_drop_mm", "unsupported_steps_total", "cube_rel_B_H2_to_H6",
            "cube_rel_B_H6_to_HOLD", "residual_end_max_deg", "harness_error")
    print("HANDOFF_DONE", json.dumps({k: rec.get(k) for k in keys}, default=float)[:1500])


if __name__ == "__main__":
    main()
