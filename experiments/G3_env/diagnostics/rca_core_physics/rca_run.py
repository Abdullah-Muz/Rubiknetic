"""RCA (UNSCORED diagnostic): what physically drives the M7 core to rotate relative to arm A during B0 episodes.

Runs B0 (zero residual through the G3 path, residual_arm.run_trial; bit-identical to G2 per tests/test_g3_env.py) on a
pilot/dev seed with a READ-ONLY instrumented subclass of residual_arm.G3TwoArm. Nothing frozen is edited: the subclass
only reads the simulator after each control step (contacts, constraint forces, magnet law re-evaluated on a subset of
pairs, poses). Optional COUNTERFACTUAL model edits (--cf-*) are applied in memory to the compiled model by wrapping
two_arm.build at run time; they are labelled in the output and are not fixes.

Logged at 200 Hz (every 10 physics steps of 0.5 ms), from t0 (end of the start sequence):
  * rotation (rotation vector, deg) relative to arm A's gripper base since t0, in the core-at-t0 axes (z = cube U axis)
    of: the core, every cubie, arm A's two fingertip pads (plus pad translation, mm);
  * torques (N.m) about the core centre on the HELD BLOCK H = core + every cubie not in the U layer, split by source:
      padA  - arm A fingertip contacts on H cubies
      padB  - arm B fingertip contacts on H cubies (expected 0)
      cU_n / cU_t - U-layer cubie <-> H cubie contacts, normal and tangential (friction) parts (+ torsional, none at condim 3)
      mag   - corner-edge magnet pairs with one magnet in U and one in H (pair_forces on that subset)
      jU_f / jU_d - frictionloss / damping of the U-layer cubies' retention joints (ball / U-centre hinge), reaction on core
      jU_tot - total core->U-cubie joint interaction from cfrc_int (includes the U-centre hinge's constraint torques)
      grav  - gravity on H
    and on the U layer: padB (arm B tool torque on U cubies), padA (expected 0);
  * arm A / arm B pad normal force sums, U-centre hinge angle and rate (U layer vs core), J7(B) angle and torque.
Usage (WSL): OMP_NUM_THREADS=1 python rca_run.py --seed 50033 [--nmoves 1] [--cf-... ] --tag NAME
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
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "experiments" / "G3_env" / "residual"))
sys.path.insert(0, str(REPO / "experiments" / "G3_env" / "env"))
import residual_arm as RA  # noqa: E402
from rubiknetic.cube_physics import magnets as MG  # noqa: E402

TA = RA.TA
EVERY = 10
PHASE_CODE = {p: i for i, p in enumerate(RA.PHASES)}   # idle P2 P3 P4 P5 P6 P7 P8 post
FRIC_DOF = int(mujoco.mjtConstraint.mjCNSTR_FRICTION_DOF)
SOURCES_H = ("padA", "padB", "cU_n", "cU_t", "mag", "jU_f", "jU_d", "jU_tot", "grav", "other")
CF: dict = {}


def episode_spec(seed: int) -> dict:
    """G3Env.episode_spec, replicated (streams [5, seed] and [6, seed]; g3_env.py MIS_RANGE (3, 6), N_MOVES 3)."""
    rng = np.random.default_rng([5, int(seed)])
    m = float(rng.uniform(3.0, 6.0))
    mis = {f: float(rng.uniform(-m, m)) for f in ("U", "D", "F", "B", "L", "R")}
    moves = " ".join(np.random.default_rng([6, int(seed)]).choice(("U", "U'", "U2"), size=3).tolist())
    return {"seed": int(seed), "mis_bound_deg": m, "overrides": {"misalign_override": mis}, "moves": moves}


def rv_deg(R: np.ndarray) -> np.ndarray:
    return np.degrees(Rotation.from_matrix(R).as_rotvec())


class RCAArm(RA.G3TwoArm):
    def __init__(self, *a, **k):
        self._rca_on = False
        super().__init__(*a, **k)
        m, d = self.m, self.d
        self._k_rca = 0
        self._mi = -1
        self.cub_b = np.array(self.ro.body_ids)
        self.cub_g = np.array(self.ro.geom_ids)
        self.g2b = {int(g): int(b) for g, b in zip(self.cub_g, self.cub_b)}
        self.b2i = {int(b): i for i, b in enumerate(self.cub_b)}
        self.tipsA_set, self.tipsB_set = set(self.tipsA), set(self.tipsB)
        self.jinfo = []
        for b in self.cub_b:
            j = int(m.body_jntadr[b])
            assert m.body_jntnum[b] == 1
            self.jinfo.append((int(m.jnt_type[j]), int(m.jnt_dofadr[j]), m.jnt_axis[j].copy()))
        self.ucentre = m.body("cubie_00p").id
        self.ucentre_q = int(m.jnt_qposadr[m.body_jntadr[self.ucentre]])
        self.ucentre_v = int(m.jnt_dofadr[m.body_jntadr[self.ucentre]])
        self.ft_t = int(m.sensor_adr[m.sensor("B_ft_torque").id])
        Rb0 = d.xmat[self.baseA].reshape(3, 3)
        self.Rc0rel = self.R_t0.copy()                     # core rel arm A at t0 (two_arm.rel())
        self.Rcub0rel = np.einsum("ij,njk->nik", Rb0.T, d.xmat[self.cub_b].reshape(-1, 3, 3))
        self.Rpad0rel = [Rb0.T @ d.geom_xmat[g].reshape(3, 3) for g in self.tipsA]
        self.ppad0rel = [Rb0.T @ (d.geom_xpos[g] - d.xpos[self.baseA]) for g in self.tipsA]
        self.log = {k: [] for k in ("t", "move", "phase", "core_rv", "cub_rv", "padA_rv", "padA_dp", "tauH", "tauU_padB",
                                    "tauU_padA", "FnA", "FnB", "uq", "uqd", "j7", "j7tau", "ftz", "nU", "core_w",
                                    "tauCube_padA", "tauCube_padB", "tauCube_grav", "act", "coreU_vs_Baxis_deg")}
        self.body_mass = m.body_mass.copy()
        self.grav = m.opt.gravity.copy()
        # t0 geometry: which cubies arm A's pads touch, and the contact normals in the core frame
        Rc = d.xmat[self.core].reshape(3, 3)
        home = TA.scored.HOME_POSITIONS
        touch = []
        for i in range(d.ncon):
            con = d.contact[i]
            g1, g2 = int(con.geom1), int(con.geom2)
            for gp, gc in ((g1, g2), (g2, g1)):
                if gp in self.tipsA_set and gc in self.g2b:
                    f6 = np.zeros(6)
                    mujoco.mj_contactForce(m, d, i, f6)
                    touch.append({"pad": gp, "cubie_home": list(home[self.b2i[self.g2b[gc]]]),
                                  "normal_core": np.round(Rc.T @ con.frame[:3], 3).tolist(), "fn_N": float(f6[0])})
        self.t0_info = {"padA_contacts_t0": touch, "home": [list(h) for h in home],
                        "armA_base_axes_in_core_t0": np.round(self.Rc0rel.T, 4).tolist()}
        self._rca_on = True
        self._sample()

    def move(self, mv):
        self._mi += 1
        return super().move(mv)

    def impedance(self) -> None:
        kr = CF.get("kr_grip")
        if kr is None or self.integ:                       # integ is False only while arm B grips (two_arm.move)
            return super().impedance()
        k0 = TA.K_R
        TA.K_R = kr                                        # COUNTERFACTUAL: softer axis stiffness while gripping
        try:
            return super().impedance()
        finally:
            TA.K_R = k0

    def ctrl_step(self, n: int = 1) -> None:
        for _ in range(n):
            super().ctrl_step(1)
            if self._rca_on:
                self._k_rca += 1
                if self._k_rca % EVERY == 0:
                    self._sample()

    # ------------------------------------------------------------------------------------------------------------
    def _sample(self) -> None:
        m, d = self.m, self.d
        c = d.xpos[self.core].copy()
        Rc = d.xmat[self.core].reshape(3, 3).copy()
        Rb = d.xmat[self.baseA].reshape(3, 3)
        pb = d.xpos[self.baseA]
        A0 = self.Rc0rel                                   # core-at-t0 axes in arm A frame (columns)
        L = self.log
        L["t"].append(float(d.time))
        L["move"].append(self._mi)
        L["phase"].append(PHASE_CODE.get(self._phase, -1))
        L["core_rv"].append(A0.T @ rv_deg((Rb.T @ Rc) @ A0.T))
        Rcub = np.einsum("ij,njk->nik", Rb.T, d.xmat[self.cub_b].reshape(-1, 3, 3))
        L["cub_rv"].append(np.array([A0.T @ rv_deg(Rcub[i] @ self.Rcub0rel[i].T) for i in range(len(self.cub_b))]))
        L["padA_rv"].append(np.array([A0.T @ rv_deg((Rb.T @ d.geom_xmat[g].reshape(3, 3)) @ self.Rpad0rel[k].T)
                                      for k, g in enumerate(self.tipsA)]))
        L["padA_dp"].append(np.array([A0.T @ ((Rb.T @ (d.geom_xpos[g] - pb)) - self.ppad0rel[k]) * 1e3
                                      for k, g in enumerate(self.tipsA)]))
        # U-layer membership from the cubie geom position in the current core frame
        zc = (d.geom_xpos[self.cub_g] - c) @ Rc[:, 2]
        isU_i = zc > 0.5 * self.p.pitch
        isU_b = {int(b): bool(u) for b, u in zip(self.cub_b, isU_i)}
        L["nU"].append(int(isU_i.sum()))

        def cls(g):
            g = int(g)
            if g in self.g2b:
                return "U" if isU_b[self.g2b[g]] else "H"
            if g in self.tipsA_set:
                return "A"
            if g in self.tipsB_set:
                return "B"
            return "o"
        tH = {k: np.zeros(3) for k in SOURCES_H}
        tU_B, tU_A = np.zeros(3), np.zeros(3)
        tC = {"A": np.zeros(3), "B": np.zeros(3)}
        FnA = FnB = 0.0
        f6 = np.zeros(6)
        for i in range(d.ncon):
            con = d.contact[i]
            c1, c2 = cls(con.geom1), cls(con.geom2)
            if "H" not in (c1, c2) and "U" not in (c1, c2):
                continue
            mujoco.mj_contactForce(m, d, i, f6)
            fr = con.frame.reshape(3, 3)
            F2 = fr.T @ f6[:3]
            T2 = fr.T @ f6[3:]
            Fn2 = f6[0] * fr[0]
            r = con.pos - c
            for me, other, sgn in ((c2, c1, 1.0), (c1, c2, -1.0)):
                if me not in ("H", "U"):
                    continue
                tau = sgn * (np.cross(r, F2) + T2)
                if other in ("A", "B"):
                    tC[other] += tau
                    if me == "H":
                        tH["padA" if other == "A" else "padB"] += tau
                    else:
                        if other == "B":
                            tU_B += tau
                        else:
                            tU_A += tau
                    if other == "A":
                        FnA += f6[0]
                    else:
                        FnB += f6[0]
                elif me == "H" and other == "U":
                    tn = sgn * np.cross(r, Fn2)
                    tH["cU_n"] += tn
                    tH["cU_t"] += tau - tn
                elif me == "H" and other == "o":
                    tH["other"] += tau
        # magnets: pairs with one magnet in U and one in H
        ms = self.ms
        p, n = ms.world(d.xpos, d.xmat)
        mb = ms.body
        mU = np.array([isU_b.get(int(b), False) for b in mb])
        ii, jj = ms.ii_all, ms.jj_all
        sel = mU[ii] != mU[jj]
        if sel.any():
            F, T, _ = MG.pair_forces(ms.mp, ms.spline, ii[sel], jj[sel], p, n, None,
                                     MG.scatter_matrices(ms.n, ii[sel], jj[sel]))
            h = ~mU
            tH["mag"] = (T[h] + np.cross(p[h] - c, F[h])).sum(axis=0)
        # U-layer retention joints: frictionloss and damping (reaction on the core = H)
        ne = d.nefc
        fr_dof = np.zeros(m.nv)
        selc = d.efc_type[:ne] == FRIC_DOF
        np.add.at(fr_dof, d.efc_id[:ne][selc], d.efc_force[:ne][selc])
        damp = d.qfrc_damper
        for idx, b in enumerate(self.cub_b):
            if not isU_i[idx]:
                continue
            jt, da, ax = self.jinfo[idx]
            Rch = d.xmat[b].reshape(3, 3)
            if jt == int(mujoco.mjtJoint.mjJNT_BALL):
                tf, td = Rch @ fr_dof[da:da + 3], Rch @ damp[da:da + 3]
            else:
                aw = Rch @ ax
                tf, td = fr_dof[da] * aw, damp[da] * aw
            tH["jU_f"] -= tf
            tH["jU_d"] -= td
            # total interaction core -> cubie (cfrc_int: [torque, force] at subtree_com of the root = core's subtree)
            ref = d.subtree_com[m.body_rootid[b]]
            ci = d.cfrc_int[b]
            tH["jU_tot"] -= ci[:3] + np.cross(ref - c, ci[3:])
        # gravity on H (core + non-U cubies) and whole-cube gravity torque
        gH = np.zeros(3)
        gC = np.zeros(3)
        for b in [self.core] + list(self.cub_b):
            tg = np.cross(d.xipos[b] - c, self.body_mass[b] * self.grav)
            gC += tg
            if b == self.core or not isU_b[int(b)]:
                gH += tg
        tH["grav"] = gH
        L["tauH"].append(np.array([Rc.T @ tH[k] for k in SOURCES_H]))
        L["tauU_padB"].append(Rc.T @ tU_B)
        L["tauU_padA"].append(Rc.T @ tU_A)
        L["tauCube_padA"].append(Rc.T @ tC["A"])
        L["tauCube_padB"].append(Rc.T @ tC["B"])
        L["tauCube_grav"].append(Rc.T @ gC)
        L["FnA"].append(FnA)
        L["FnB"].append(FnB)
        L["uq"].append(float(np.degrees(d.qpos[self.ucentre_q])))
        L["uqd"].append(float(np.degrees(d.qvel[self.ucentre_v])))
        L["j7"].append(float(np.degrees(d.qpos[self.qB[6]])))
        L["j7tau"].append(float(d.actuator_force[self.aB[6]]))
        L["ftz"].append(float(d.sensordata[self.ft_t + 2]))
        L["core_w"].append(np.degrees(Rc.T @ d.cvel[self.core, :3]))
        L["act"].append(self._a.copy())
        zc = Rc[:, 2]
        aB = d.xmat[self.bodyB].reshape(3, 3)[:, 2]
        L["coreU_vs_Baxis_deg"].append(float(np.degrees(np.arccos(np.clip(abs(zc @ aB), -1, 1)))))

    def arrays(self) -> dict:
        return {k: np.asarray(v) for k, v in self.log.items()}


class MomentNullOracle(RA.ResidualPolicy):
    """COUNTERFACTUAL ONLY (privileged oracle, not a deployable policy): at each 20 Hz decision, integrate arm B's
    axis-tilt residual so as to cancel the bending moment (perpendicular to the nominal tool axis) that arm B's
    fingertips apply to the cube, read from the simulator contacts. Impedance: a tilt v of the axis setpoint changes the
    gripper moment by ~K_R v, so v <- v - g * M_perp / K_R. Position and roll residuals stay 0."""

    def __init__(self, gain: float = 0.5):
        self.g, self.v = gain, np.zeros(3)

    def reset(self, move):
        self.v = np.zeros(3)

    def __call__(self, obs):
        arm = RA._LAST[0]
        d, m = arm.d, arm.m
        f6 = np.zeros(6)
        c = d.xpos[arm.core]
        M = np.zeros(3)
        cub = set(int(g) for g in arm.cub_g) if hasattr(arm, "cub_g") else set(arm.ro.geom_ids.tolist())
        tips = set(arm.tipsB)
        for i in range(d.ncon):
            con = d.contact[i]
            g1, g2 = int(con.geom1), int(con.geom2)
            if g1 in tips and g2 in cub:
                sgn = 1.0
            elif g2 in tips and g1 in cub:
                sgn = -1.0
            else:
                continue
            mujoco.mj_contactForce(m, d, i, f6)
            fr = con.frame.reshape(3, 3)
            M += sgn * (np.cross(con.pos - c, fr.T @ f6[:3]) + fr.T @ f6[3:])
        a = arm.a_d
        Mp = M - (M @ a) * a
        self.v = self.v - self.g * Mp / TA.K_R
        lim = RA.TILT_BOUND_RAD
        out = np.zeros(6)
        out[3] = np.clip(self.v @ arm.e1 / lim, -1, 1)
        out[4] = np.clip(self.v @ arm.e2 / lim, -1, 1)
        self.v = lim * (out[3] * arm.e1 + out[4] * arm.e2)
        return out


class AxisAlignOracle(RA.ResidualPolicy):
    """COUNTERFACTUAL ONLY (privileged oracle): at each move's window start, read the core's U axis from the simulator
    and hold a constant axis-tilt residual that turns arm B's axis setpoint a_d onto it (scaled by `frac`; frac -1 =
    tilt the other way, doubling the error). Position and roll residuals 0. Tests whether the B-axis / cube-axis
    coaxiality error drives the core rotation."""

    def __init__(self, frac: float = 1.0):
        self.frac, self.a = frac, np.zeros(6)
        self.info = []

    def reset(self, move):
        arm = RA._LAST[0]
        zc = arm.d.xmat[arm.core].reshape(3, 3)[:, 2].copy()
        ad = arm.a_d
        u = zc if zc @ ad > 0 else -zc
        cr = np.cross(ad, u)
        ang = float(np.arcsin(np.clip(np.linalg.norm(cr), 0, 1)))
        v = self.frac * ang * cr / max(np.linalg.norm(cr), 1e-12)
        lim = RA.TILT_BOUND_RAD
        self.a = np.zeros(6)
        self.a[3] = np.clip(v @ arm.e1 / lim, -1, 1)
        self.a[4] = np.clip(v @ arm.e2 / lim, -1, 1)
        self.info.append({"move": move, "axis_err_deg": float(np.degrees(ang)),
                          "v_e1_deg": float(np.degrees(v @ arm.e1)), "v_e2_deg": float(np.degrees(v @ arm.e2)),
                          "a3": float(self.a[3]), "a4": float(self.a[4])})
        print("ORACLE_ALIGN", self.info[-1], flush=True)

    def __call__(self, obs):
        return self.a.copy()


class AxisAlignClosedOracle(RA.ResidualPolicy):
    """COUNTERFACTUAL ONLY (privileged oracle): integral control of arm B's axis-tilt residual on the MEASURED angle
    between arm B's gripper axis and the core's U axis (both read from the simulator), every 20 Hz decision in the
    window, so that the axis B rolls about is driven onto the cube's axis. Use with a large --cf-tilt-bound-deg."""

    def __init__(self, gain: float = 0.5):
        self.g, self.v = gain, np.zeros(3)
        self.info = []

    def reset(self, move):
        self.v = np.zeros(3)

    def __call__(self, obs):
        arm = RA._LAST[0]
        d = arm.d
        zc = d.xmat[arm.core].reshape(3, 3)[:, 2]
        aB = d.xmat[arm.bodyB].reshape(3, 3)[:, 2]
        u = zc if zc @ aB > 0 else -zc
        e = np.cross(aB, u)                       # rotation (small angle) taking B's actual axis onto the core axis
        self.v = self.v + self.g * e
        lim = RA.TILT_BOUND_RAD
        out = np.zeros(6)
        out[3] = np.clip(self.v @ arm.e1 / lim, -1, 1)
        out[4] = np.clip(self.v @ arm.e2 / lim, -1, 1)
        self.v = lim * (out[3] * arm.e1 + out[4] * arm.e2)
        self.info.append(float(np.degrees(np.linalg.norm(e))))
        return out


def apply_cf(m) -> dict:
    """Counterfactual model edits (in memory), recorded. Applied right after two_arm.build compiles the model."""
    done = {}
    cub = [i for i in range(m.nbody) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, i) or "").startswith("cubie_")]
    if "joint_scale" in CF:
        s = CF["joint_scale"]
        for b in cub:
            j = m.body_jntadr[b]
            da, nd = m.jnt_dofadr[j], (3 if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_BALL else 1)
            m.dof_frictionloss[da:da + nd] *= s
            m.dof_damping[da:da + nd] *= s
        done["joint_friction_damping_scale"] = s
    if "cubie_mu" in CF:
        gs = [g for g in range(m.ngeom) if m.geom_bodyid[g] in cub]
        m.geom_friction[gs, 0] = CF["cubie_mu"]
        done["cubie_mu"] = CF["cubie_mu"]
    if "padA_mu" in CF:
        for nme in TA.H.FINGERTIPS:
            m.geom_friction[m.geom(nme).id, 0] = CF["padA_mu"]
        done["padA_mu"] = CF["padA_mu"]
    if "padA_solref" in CF:
        for nme in TA.H.FINGERTIPS:
            g = m.geom(nme).id
            m.geom_solref[g] = [CF["padA_solref"], 1.0]
        done["padA_solref_timeconst"] = CF["padA_solref"]
    return done


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--block", default="pilot")
    ap.add_argument("--nmoves", type=int, default=3)
    ap.add_argument("--moves", default=None, help="override the move string (default: the episode's)")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--cf-joint-scale", type=float)
    ap.add_argument("--cf-cubie-mu", type=float)
    ap.add_argument("--cf-padA-solref", type=float)
    ap.add_argument("--cf-padA-mu", type=float)
    ap.add_argument("--cf-kr-grip", type=float)
    ap.add_argument("--const", default=None, help="COUNTERFACTUAL constant residual (6 values in [-1, 1])")
    ap.add_argument("--oracle-moment-null", type=float, default=None, help="COUNTERFACTUAL oracle tilt policy gain")
    ap.add_argument("--oracle-align", type=float, default=None, help="COUNTERFACTUAL oracle axis alignment fraction")
    ap.add_argument("--oracle-align-closed", type=float, default=None, help="COUNTERFACTUAL closed-loop align gain")
    ap.add_argument("--cf-tilt-bound-deg", type=float, default=None, help="COUNTERFACTUAL residual tilt bound (deg)")
    a = ap.parse_args()
    if a.cf_joint_scale is not None:
        CF["joint_scale"] = a.cf_joint_scale
    if a.cf_cubie_mu is not None:
        CF["cubie_mu"] = a.cf_cubie_mu
    if a.cf_padA_solref is not None:
        CF["padA_solref"] = a.cf_padA_solref
    if a.cf_padA_mu is not None:
        CF["padA_mu"] = a.cf_padA_mu
    if a.cf_kr_grip is not None:
        CF["kr_grip"] = a.cf_kr_grip
    spec = episode_spec(a.seed)
    moves = a.moves or " ".join(spec["moves"].split()[:a.nmoves])
    cf_done = {}
    if CF:
        orig_build = TA.build

        def build(*args, **kw):
            m, *rest = orig_build(*args, **kw)
            cf_done.update(apply_cf(m))
            return (m, *rest)
        TA.build = build
    RA.G3TwoArm = RCAArm                                   # residual_arm.run_trial binds TA.TwoArm to this name
    pol = RA.ZeroResidual() if a.const is None else RA.ConstantResidual([float(x) for x in a.const.split(",")])
    if a.oracle_moment_null is not None:
        pol = MomentNullOracle(a.oracle_moment_null)
    if a.oracle_align is not None:
        pol = AxisAlignOracle(a.oracle_align)
    if a.oracle_align_closed is not None:
        pol = AxisAlignClosedOracle(a.oracle_align_closed)
    if a.cf_tilt_bound_deg is not None:
        RA.TILT_BOUND_RAD = float(np.radians(a.cf_tilt_bound_deg))
        cf_done["residual_tilt_bound_deg"] = a.cf_tilt_bound_deg
    t = time.perf_counter()
    rec, arm = RA.run_trial(moves, a.seed, pol, overrides=spec["overrides"], trace=False, seed_block=a.block)
    out = HERE / "runs"
    out.mkdir(exist_ok=True)
    if "kr_grip" in CF:
        cf_done["armB_K_R_while_gripping"] = CF["kr_grip"]
    meta = {"seed": a.seed, "spec": spec, "moves_run": moves, "tag": a.tag, "counterfactual": cf_done or None,
            "const_residual": a.const, "oracle_moment_null_gain": a.oracle_moment_null,
            "oracle_align": getattr(pol, "info", None), "oracle_align_frac": a.oracle_align, "oracle_align_closed_gain": a.oracle_align_closed, "wall_s": time.perf_counter() - t, "sources_H": SOURCES_H,
            "phases": RA.PHASES, "sample_every_steps": EVERY,
            "pass": rec.get("pass"), "fail_reasons": rec.get("fail_reasons"),
            "per_move": [{k: v for k, v in pm.items() if not isinstance(v, (dict, list))} for pm in rec["per_move"]],
            "trial": {k: v for k, v in rec.get("trial", {}).items() if k in ("core_rot_total_deg", "core_slip_total_mm")},
            "start": {k: v for k, v in rec.get("start", {}).items() if not isinstance(v, dict)},
            "t0_info": arm.t0_info}
    (out / f"{a.tag}.json").write_text(json.dumps(meta, indent=1, default=float))
    np.savez_compressed(out / f"{a.tag}.npz", **arm.arrays())
    print("RCA_DONE", a.tag, json.dumps({"pass": rec.get("pass"), "fail": rec.get("fail_reasons"),
                                         "core_rot": [round(pm["core_rot_deg"], 3) for pm in rec["per_move"]],
                                         "wall_s": round(meta["wall_s"], 1)}), flush=True)


if __name__ == "__main__":
    main()
