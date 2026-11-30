"""Squaring diagnostic (UNSCORED; P-158): change B0's START sequence (before arm B acts) so the cube sits square in arm
A's grip (delta0 ~ 0, no diagonal grip), then run B0 unchanged.

Nothing frozen is edited. The start sequence lives inside two_arm.TwoArm.__init__; a subclass (of the read-only RCA
instrumented arm, ../rca_core_physics/rca_run.py, itself a G3TwoArm) overrides `step` and follows the frozen call
pattern of that sequence (two_arm.py, STAND branch):
    call 0          step(0.3 s)                cube settles on the stand            -> hook "pre_close"
    calls 1..N      step(1) x SETUP_S/dt        arm A's ramped close (ctrl written)  -> hook "close" (may rewrite ctrl[A])
    call N+1        step(0.3 s)                hold                                 -> hook "post_close" (after it)
    then            stand drop, 0.5 s settle    unchanged
Candidates only ever change ROBOT / STAND ACTUATOR COMMANDS (arm A gripper ctrl, the stand slide ctrl) or, for the
"stand" candidates, the stand geometry in the in-memory compiled model copy. No state is written, nothing is snapped,
and no force is computed from the cube state or a target (P-16): squaring can only come from contact forces.
After the start, B0 runs unchanged (zero residual through residual_arm.run_trial, as b0_rate).

Candidates (--cand):
  base         B0's start, unchanged (reference; must reproduce B0)
  regrip       after the hold: open arm A by OPEN_RAD (cube back on the stand), wait, re-close at the B0 rate, hold
  regrip2      as regrip, twice
  loosen       after the hold: back arm A off to a light grip (ctrl just past first contact) for a while, re-close
  slowclose    arm A closes at 1/5 of the B0 rate from 2 mm before contact (two-stage close)
  standfull    stand box extended under the U layer as well (full cube length) (model copy)
  standlift    after the close, the stand is pushed up a little against the cube (its servo target +LIFT) and lowered
               back before the normal drop -- a squaring press from below while arm A holds lightly
  shiftA       arm A's gripper is moved SHIFT m sideways (world y, along its closing axis) by its joint-position
               targets during the stand settle, so ONE pad reaches the cube first and pushes it flush (a flat pusher
               squares the yawed cube on the low-friction stand) before the other pad closes; after the close and
               hold, arm A moves back by -SHIFT carrying the cube; then B0's drop. Robot commands only.
  shiftA_regrip  B0's close first, then open, shift, re-close, shift back (same squaring after a normal close)
  cage         arm A closes only to a cage QCAGE (about 65 mm aperture; gripper calibration 0.338 rad = 57 mm,
               0.103 m/rad), then arm A moves sideways by SHIFT (straight lateral push, no finger-arc travel) so one pad
               pushes the cube flush, moves back to its original joint targets, then closes fully at B0's rate.
Usage (WSL): python sq_run.py --seed S --cand NAME [--t0only] [--nmoves 1] --tag TAG
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rca_core_physics"))
import rca_run as RR  # noqa: E402

RA, TA = RR.RA, RR.TA
TR = RA.TR
SQ: dict = {"cand": "base"}
OPEN_RAD = 0.15          # regrip: how far arm A's driver target is backed off (rad); checked in the trace (pad force 0)
WAIT_S = 0.5             # regrip: time on the stand with arm A open
LOOSE_RAD = 0.02         # loosen: target this far past the first-contact driver angle (light grip)
SHIFT = 0.004            # shiftA: lateral offset of arm A's gripper base during the close (m, world y; sign below)
QCAGE = 0.26             # cage: arm A driver target during the cage (rad): 57 mm + ~8 mm
LIFT = 0.0004            # standlift: stand servo target raised by 0.4 mm into the cube's underside
_STEP = TA.TwoArm.step   # the ORIGINAL two_arm.TwoArm.step (run_trial later rebinds TA.TwoArm)
HOME = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]


class SquareArm(RR.RCAArm):
    def __init__(self, *a, **k):
        self._sq_on, self._sq_calls, self._sq_steps, self.sq_trace, self.sq_events = True, 0, 0, [], []
        self._sq_R0 = None
        self._sq_qcontact = None
        super().__init__(*a, **k)
        self._sq_on = False
        d = self.d                                         # t0 (end of the start sequence): delta0 recorded here
        zc = d.xmat[self.core].reshape(3, 3)[:, 2]
        u = zc if zc @ self.a_d > 0 else -zc
        self.sq_delta0_t0 = float(np.degrees(np.arcsin(min(1.0, np.linalg.norm(np.cross(self.a_d, u))))))

    # ---- helpers (robot commands only) ------------------------------------------------------------------------
    def _drv(self) -> float:
        return float(self.d.qpos[self.m.jnt_qposadr[self.m.joint("left_driver_joint").id]])

    def _hold(self, s: float) -> None:
        for _ in range(self.secs(s)):
            self._step1()

    def _ramp_gripA(self, target: float, rate: float) -> None:
        d = self.d
        start = float(d.ctrl[self.gA])
        n = max(1, self.secs(abs(target - start) / rate))
        for k in range(1, n + 1):
            d.ctrl[self.gA] = start + (target - start) * k / n
            self._step1()

    def _step1(self) -> None:
        _STEP(self, 1)
        self._sq_steps += 1
        if self._sq_steps % 20 == 0:
            self._trace()

    def _trace(self) -> None:
        d, m = self.d, self.m
        if self._sq_R0 is None:
            return
        Rc = d.xmat[self.core].reshape(3, 3)
        rv = np.degrees(Rotation.from_matrix(self._sq_R0.T @ Rc).as_rotvec())   # core axes at the first call
        fE = fD = 0.0
        stand = 0.0
        f6 = np.zeros(6)
        sg = m.geom("stand_g").id
        for i in range(d.ncon):
            con = d.contact[i]
            g1, g2 = int(con.geom1), int(con.geom2)
            if (g1 in self.tipsA_set_sq and g2 in self.g2home_sq) or (g2 in self.tipsA_set_sq and g1 in self.g2home_sq):
                mujoco.mj_contactForce(m, d, i, f6)
                h = self.g2home_sq[g2 if g2 in self.g2home_sq else g1]
                if h[2] == 0:
                    fE += f6[0]
                elif h[2] == -1:
                    fD += f6[0]
            elif g1 == sg or g2 == sg:
                mujoco.mj_contactForce(m, d, i, f6)
                stand += f6[0]
        dp = (d.xpos[self.core] - np.array(self.info["cube_centre"])) * 1e3
        self.sq_trace.append([float(d.time), *rv.tolist(), fE, fD, stand, float(d.ctrl[self.gA]), self._drv(),
                              *dp.tolist()])

    # ---- the start-sequence override ---------------------------------------------------------------------------
    def step(self, n: int) -> None:
        if not self._sq_on:
            return super().step(n)
        if self._sq_R0 is None:
            self._sq_R0 = self.d.xmat[self.core].reshape(3, 3).copy()
            self.tipsA_set_sq = set(self.tipsA)
            self.g2home_sq = {int(g): HOME[i] for i, g in enumerate(self.ro.geom_ids)}
            self.nclose = int(TA.H.SETUP_S / self.m.opt.timestep)
        idx = self._sq_calls
        self._sq_calls += 1
        c = SQ["cand"]
        if idx == 0:
            if c == "shiftA":
                self._shiftA_ramp(SQ.get("shift", SHIFT), n)
                return
            for _ in range(n):
                self._step1()
            return
        if 1 <= idx <= self.nclose:
            if c == "slowclose":
                self._slowclose()
            if c == "cage":
                self.d.ctrl[self.gA] = min(float(self.d.ctrl[self.gA]), SQ.get("qcage", QCAGE))
            if self._sq_qcontact is None and self._padA_force() > 0.5:
                self._sq_qcontact = self._drv()
                self.sq_events.append(("first_contact", float(self.d.time), self._sq_qcontact,
                                       float(self.d.ctrl[self.gA])))
            self._step1()
            return
        if idx == self.nclose + 1:
            for _ in range(n):
                self._step1()
            self._post_close()
            return
        return super().step(n)

    def _shiftA_ramp(self, dy: float, n: int) -> None:
        """Move arm A's gripper base by dy along world y over n steps (cosine), through its joint-position targets
        (resolved-rate: dq = pinv(J) [0, dy, 0, 0, 0, 0] at the current pose; orientation held). Robot command only."""
        m, d = self.m, self.d
        jp, jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        mujoco.mj_jacBody(m, d, jp, jr, self.baseA)
        dofs = [int(m.jnt_dofadr[m.joint(j).id]) for j in TA.bm.ARM_JOINTS]
        J = np.vstack([jp[:, dofs], jr[:, dofs]])
        dq = np.linalg.pinv(J) @ np.array([0.0, dy, 0.0, 0.0, 0.0, 0.0])
        q0 = d.ctrl[self.aA].copy()
        p0 = d.xpos[self.baseA].copy()
        if getattr(self, "_qA_home", None) is not None and getattr(self, "_shift_out", False):   # return: back to the ORIGINAL joint targets
            dq = self._qA_home - q0
            self._shift_out = False
        else:
            self._qA_home, self._shift_out = q0.copy(), True
        for k in range(1, n + 1):
            d.ctrl[self.aA] = q0 + dq * (0.5 - 0.5 * np.cos(np.pi * k / n))
            self._step1()
        self.sq_events.append(("shiftA", float(d.time), dy, (d.xpos[self.baseA] - p0).round(5).tolist()))

    def _padA_force(self) -> float:
        d, m, tot = self.d, self.m, 0.0
        f6 = np.zeros(6)
        for i in range(d.ncon):
            con = d.contact[i]
            if (int(con.geom1) in self.tipsA_set_sq) != (int(con.geom2) in self.tipsA_set_sq):
                mujoco.mj_contactForce(m, d, i, f6)
                tot += f6[0]
        return tot

    def _slowclose(self) -> None:
        """Two-stage close: B0's ramp until 0.05 rad before the driver angle where first contact WILL be expected is
        unknown in advance, so: once the pads first touch (force > 0.5 N, robot-side F/T-free proxy: the driver
        lags its target), the remaining ramp runs at 1/5 of B0's rate. Robot command only."""
        d = self.d
        if self._sq_qcontact is None:
            return
        if not hasattr(self, "_slow_t0"):
            self._slow_t0, self._slow_c0 = float(d.time), float(d.ctrl[self.gA])
        tgt = min(TA.bm.DRIVE_RANGE[1], self._slow_c0 + 0.2 * TA.H.CLOSE_RATE * (float(d.time) - self._slow_t0))
        d.ctrl[self.gA] = tgt

    def _post_close(self) -> None:
        c = SQ["cand"]
        d = self.d
        full = float(TA.bm.DRIVE_RANGE[1])
        if c == "slowclose" and float(d.ctrl[self.gA]) < full:      # finish the slow ramp, then hold
            self._ramp_gripA(full, 0.2 * TA.H.CLOSE_RATE)
            self._hold(0.3)
        if c == "shiftA":
            self._shiftA_ramp(-SQ.get("shift", SHIFT), self.secs(0.5))
            self._hold(0.3)
        if c == "cage":
            self.sq_events.append(("cage", float(d.time), self._drv(), self._padA_force()))
            self._shiftA_ramp(SQ.get("shift", 0.011), self.secs(0.5))
            self._hold(0.2)
            self.sq_events.append(("pushed", float(d.time), self._padA_force()))
            self._shiftA_ramp(-1.0, self.secs(0.5))              # back to the original joint targets
            self._hold(0.2)
            self._ramp_gripA(full, TA.H.CLOSE_RATE)
            self._hold(0.3)
        if c == "shiftA_regrip":
            q = self._drv()
            self._ramp_gripA(q - OPEN_RAD, TA.H.CLOSE_RATE)
            self._shiftA_ramp(SQ.get("shift", SHIFT), self.secs(0.3))
            self._ramp_gripA(full, TA.H.CLOSE_RATE)
            self._hold(0.3)
            self._shiftA_ramp(-SQ.get("shift", SHIFT), self.secs(0.5))
            self._hold(0.3)
        if c in ("regrip", "regrip2"):
            for _ in range(2 if c == "regrip2" else 1):
                q = self._drv()
                self.sq_events.append(("open", float(d.time), q))
                self._ramp_gripA(q - OPEN_RAD, TA.H.CLOSE_RATE)
                for _ in range(self.secs(WAIT_S)):
                    self._step1()
                self.sq_events.append(("reclose", float(d.time), self._drv(), self._padA_force()))
                self._ramp_gripA(full, TA.H.CLOSE_RATE)
                for _ in range(self.secs(0.3)):
                    self._step1()
        elif c == "loosen":
            q = self._sq_qcontact if self._sq_qcontact is not None else self._drv()
            self._ramp_gripA(q + LOOSE_RAD, TA.H.CLOSE_RATE)
            for _ in range(self.secs(WAIT_S)):
                self._step1()
            self.sq_events.append(("loose", float(d.time), self._drv(), self._padA_force()))
            self._ramp_gripA(full, TA.H.CLOSE_RATE)
            for _ in range(self.secs(0.3)):
                self._step1()
        elif c == "standlift":
            sa = self.m.actuator("stand_z").id
            q = self._sq_qcontact if self._sq_qcontact is not None else self._drv()
            self._ramp_gripA(q + LOOSE_RAD, TA.H.CLOSE_RATE)          # light grip so the press can seat the cube
            n = self.secs(0.3)
            for k in range(1, n + 1):
                d.ctrl[sa] = LIFT * k / n
                self._step1()
            for _ in range(self.secs(0.3)):
                self._step1()
            self.sq_events.append(("pressed", float(d.time), self._padA_force()))
            self._ramp_gripA(full, TA.H.CLOSE_RATE)
            for _ in range(self.secs(0.3)):
                self._step1()
            for k in range(1, n + 1):
                d.ctrl[sa] = LIFT * (1 - k / n)
                self._step1()
            for _ in range(self.secs(0.2)):
                self._step1()


def stand_full(m) -> dict:
    """Model copy: the stand box extended along the cube axis (world x) to the U face as well (same top height)."""
    g = m.geom("stand_g").id
    b = m.geom_bodyid[g]
    half = float(m.geom_size[g, 0])
    x0 = float(m.body_pos[b, 0] + m.geom_pos[g, 0]) - half
    x1 = x0 + 2 * half + 0.019                       # + one layer: up to 2.5 mm before the U face
    m.geom_size[g, 0] = (x1 - x0) / 2
    m.geom_pos[g, 0] = (x0 + x1) / 2 - float(m.body_pos[b, 0])
    m.geom_rbound[g] = float(np.linalg.norm(m.geom_size[g]))
    return {"stand_x_range_m": [x0, x1]}


def t0_metrics(arm) -> dict:
    d = arm.d
    Rc = d.xmat[arm.core].reshape(3, 3)
    zc = Rc[:, 2]
    u = zc if zc @ arm.a_d > 0 else -zc
    v = np.cross(arm.a_d, u)
    # delta0_deg: the angle NOW (= at t0 only with --t0only; after the last move otherwise); delta0_t0_deg: at t0
    out = {"delta0_deg": float(np.degrees(np.arcsin(min(1.0, np.linalg.norm(v))))),
           "delta0_t0_deg": getattr(arm, "sq_delta0_t0", None)}
    out["delta0_vec_core_deg"] = (np.degrees(Rc.T @ v)).round(3).tolist()
    sp = {}
    for x in arm.t0_info["padA_contacts_t0"]:
        key = f"pad{x['pad']}_{'DEU'[x['cubie_home'][2] + 1]}"
        sp[key] = round(sp.get(key, 0.0) + x["fn_N"], 2)
    out["pad_split_N"] = sp
    out["core_offset_world_mm"] = ((d.xpos[arm.core] - np.array(arm.info["cube_centre"])) * 1e3).round(3).tolist()
    out["start"] = {k: v for k, v in arm.start.items() if not isinstance(v, dict)}
    out["start_contacts"] = arm.start.get("contacts")
    out["events"] = arm.sq_events
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--cand", default="base")
    ap.add_argument("--t0only", action="store_true")
    ap.add_argument("--nmoves", type=int, default=1)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--shift", type=float, default=None, help="shiftA lateral offset (m, signed)")
    ap.add_argument("--qcage", type=float, default=None, help="cage driver angle (rad)")
    a = ap.parse_args()
    SQ["cand"] = a.cand
    if a.shift is not None:
        SQ["shift"] = a.shift
    if a.qcage is not None:
        SQ["qcage"] = a.qcage
    spec = RR.episode_spec(a.seed)
    model_edit = {}
    if a.cand == "standfull":
        orig = TA.build

        def build(*args, **kw):
            m, *rest = orig(*args, **kw)
            model_edit.update(stand_full(m))
            return (m, *rest)
        TA.build = build
    out = HERE / "runs"
    out.mkdir(exist_ok=True)
    t = time.perf_counter()
    if a.t0only:
        start = TR.start_draw(a.seed)
        start["misalign_deg"] = {**start["misalign_deg"], **spec["overrides"]["misalign_override"]}
        TR.configure({}, start)
        cfg = RA.RunConfig(policy=RA.ZeroResidual(), seed=a.seed, trace=False)
        try:
            arm = SquareArm(TR.L, TR.HC, TR.DEFAULTS["grip"], config=cfg)
        finally:
            TR.MagnetSystem.uninstall()
        rec = {"pass": None, "per_move": []}
    else:
        RA.G3TwoArm = SquareArm
        moves = " ".join(spec["moves"].split()[:a.nmoves])
        rec, arm = RA.run_trial(moves, a.seed, RA.ZeroResidual(), overrides=spec["overrides"], trace=False,
                                seed_block="pilot")
    meta = {"seed": a.seed, "cand": a.cand, "shift": SQ.get("shift", SHIFT), "qcage": SQ.get("qcage", QCAGE), "tag": a.tag, "spec": spec, "t0only": a.t0only, "model_edit": model_edit,
            "wall_s": time.perf_counter() - t, **t0_metrics(arm),
            "pass": rec.get("pass"), "fail_reasons": rec.get("fail_reasons"),
            "per_move": [{k: v for k, v in pm.items() if not isinstance(v, (dict, list))} for pm in rec["per_move"]],
            "trial": {k: v for k, v in rec.get("trial", {}).items() if k in ("core_rot_total_deg", "core_slip_total_mm",
                                                                            "residual_end_deg")}}
    (out / f"{a.tag}.json").write_text(json.dumps(meta, indent=1, default=float))
    np.save(out / f"{a.tag}_start.npy", np.array(arm.sq_trace))
    print("SQ_DONE", a.tag, json.dumps({"delta0": round(meta["delta0_deg"], 3), "split": meta["pad_split_N"],
                                        "pass": meta["pass"], "fail": meta["fail_reasons"],
                                        "core_rot": [round(p["core_rot_deg"], 3) for p in meta["per_move"]],
                                        "wall": round(meta["wall_s"], 1)}), flush=True)


if __name__ == "__main__":
    main()
