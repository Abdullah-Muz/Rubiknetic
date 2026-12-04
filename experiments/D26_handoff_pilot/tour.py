"""D26 step 2 (HD §6.6 (2); P-173; UNSCORED): the chained FIXED-coax tour without turns (D22 results/graph.json):
10 handoffs and one reorientation, with arm A's transits and the carry from tour_plan.py (static plans).

    t0  A holds at G2 (enters D = -x)
    k=1 A->B  (B C1 enters +x)            k=2 B->A at n+y (A transit 0)
    k=3 A->B                               k=4 B->A at n-y (A transit 1)
    carry: B parks, A rotates the cube 180 deg (U+x/B+z -> U-x/B-y); A's grasp is then n+z
    k=5 A->B  (B rolled 90 deg: pads on the world-z faces)
    k=6 B->A at n-x (A transit 2)          k=7 A->B   k=8 B->A at n+y (transit 3)   k=9 A->B   k=10 B->A at n-y (t. 4)
    then A holds alone 5 s.

Controller (robot state only, as the D26 pilot, P-169..P-171): every receiver's target is the cube centre estimated
from the GIVER's encoders (forward kinematics) and the giver's nominal grasp geometry (D22), plus the receiver's nominal
grasp offset; arm A then closes the loop on its own encoders (as `cl`). B receives with the pilot's H1-H3 (approach,
close, dwell, torque nulling), online A2/I1; A releases with the ramp (H4) and retreats 40 mm (H5). A receives with
B soft normal to its axis (aniso), B releases with the ramp, then retreats to its pre-grasp.
No guarded touch: step 2 MEASURES the axial drift (HD R3). Before each handoff the holder re-centres its own cube
estimate on C (`recentre`; `--no-recentre` gives the behaviour of tour_dev3/ and pilot_tour/ 28120-28123).
Shared estimate (P-176, `fuse`): each arm keeps the cube centre in its own gripper frame. While both arms hold the
cube (after the receiver's close, before the giver's release), the receiver takes the giver's estimate (giver's FK +
the giver's in-grip estimate) into its own frame, with the component along its own pad axis set to its nominal (its
pads centre the cube there). This carries the ~1 mm shift of the cube along the receiver's approach axis during its
close (tour_dev5 traces: seen by the giver's encoders, not by the receiver's nominal). A's estimate at t0 is the
nominal cube centre C in A's measured gripper frame; A's re-centre before B receives leaves out world x (B's approach
axis), which B's own re-centre corrects. `--no-fuse` gives the behaviour of tour_dev5/.

Audit (not used by the controller): per stage, the core's offset in the holder's gripper frame against the nominal
geometry; cube motion relative to the receiver across each handoff; per-cubie misalignment; state continuity; support
continuity; magnets.

Usage (WSL): python tour.py --seed S [--hold c1|straddle] [--stop-after K] --out DIR
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

import handoff as HO

H, LY, TA, TR, FR, RA, SQR, bm, SG = HO.H, HO.LY, HO.TA, HO.TR, HO.FR, HO.RA, HO.SQR, HO.bm, HO.SG
HERE = HO.HERE
SEEDS_OK = ((29875, 29899), (28100, 28199))          # used reserve (P-173), fresh block (P-174)
TRANSIT_RATE = 0.8
CARRY_T = 6.0                                        # s, A's carry (joint path from the plan)
APPROACH = TA.APPROACH
REZERO = True                                        # B's impedance target re-zeroed after its close (step 2 dev)
RECENTRE = True                                      # holder re-centres its cube estimate on C before each handoff
RECENTRE_MAX = 0.005                                 # m; a larger re-centre error is not acted on (recorded)
FUSE = True                                          # shared in-grip estimate passed at each handoff (P-176)


def run(seed: int, hold: str = "c1", stop_after: int = 10) -> dict:
    assert any(lo <= seed <= hi for lo, hi in SEEDS_OK), seed
    plan = json.loads((HERE / "results" / "tour_plan.json").read_text(encoding="utf-8"))
    tr_plans, carry_plan = plan["transits"], plan["carry"][0]
    need = [j for j, kk in enumerate((2, 4, 6, 8, 10)) if kk <= stop_after]   # transit j serves handoff kk
    assert all(tr_plans[j]["chosen"] for j in need) and (stop_after < 5 or carry_plan["chosen"]), "tour plan incomplete"
    SQR.SQ.clear()
    SQR.SQ.update(FR.FROZEN_ARMS["b1c"])
    start = TR.start_draw(seed)
    TR.configure({"insertion_u": HO.HOLDS[hold]}, start)
    cfg = RA.RunConfig(policy=RA.ZeroResidual(), seed=seed, trace=False)
    FR.FreshArm.ABORT_IF_VOID = False
    arm = FR.FreshArm(TR.L, TR.HC, TR.DEFAULTS["grip"], config=cfg)
    t0rec = FR.FreshArm.T0
    rec = {"seed": seed, "hold": hold, "t0": t0rec, "void": bool(t0rec["void_reasons"]), "stop_after": stop_after,
           "signals_thresholds": SG.ACTIVE, "plan_meta": plan["meta"], "rezero": REZERO,
           "recentre": RECENTRE, "fuse": FUSE}
    if rec["void"]:
        return rec
    h = HO.Handoff(arm)
    h.mon = SG.Monitor(h, seed, LY.calib(), TA.FT_NOISE)
    d, ro = arm.d, arm.ro
    obs0 = ro.observe(d)
    C = np.array([TR.L / 2, 0.0, TR.HC])
    phases, poses, stages = {}, {}, []

    def nominal_A(k):                                # A's nominal grasp pose: "start" (G2), "carry", or transit k
        if k == "start":
            return h.a_fk(np.array(tr_plans[0]["qA_start"]))
        if k == "carry":
            return h.a_fk(np.array(carry_plan["chosen"]["q_end"]))
        c = tr_plans[k]["chosen"]
        return np.array(c["p_grasp"]), np.array(c["R_grasp"])

    pBn = arm.pB_grasp.copy()                        # B's nominal grasp position (sim's G2 target, hold depth)

    cin = {"B": arm.RB.T @ (C - pBn)}                # each arm's estimate of the cube centre in its gripper frame

    def cube_from_A(nomA):                           # robot state: A's FK + A's in-grip estimate (nominal: no fuse)
        if not FUSE:
            pn, Rn = nomA
            cin["A"] = Rn.T @ (C - pn)
        return d.xpos[arm.baseA] + d.xmat[arm.baseA].reshape(3, 3) @ cin["A"]

    def cube_from_B():                               # robot state: B's FK + B's in-grip estimate
        return d.xpos[arm.bodyB] + d.xmat[arm.bodyB].reshape(3, 3) @ cin["B"]

    def fuse(giver, receiver, pad_nom):
        """Both arms hold the cube: the receiver's in-grip estimate becomes the giver's estimate (giver FK + giver
        in-grip estimate) in the receiver's measured frame, its pad-axis component set to the nominal (the receiver's
        pads centre the cube there). Robot state only (both arms' encoders and their estimates)."""
        if not FUSE:
            return None
        c = cube_from_A(None) if giver == "A" else cube_from_B()
        b = arm.baseA if receiver == "A" else arm.bodyB
        v = d.xmat[b].reshape(3, 3).T @ (c - d.xpos[b])
        old = cin[receiver].copy()
        log = {"pad_nominal_minus_giver_mm": float((pad_nom - v[1]) * 1e3)}
        v[1] = pad_nom
        cin[receiver] = v
        log["new_minus_old_mm"] = ((v - old) * 1e3).round(3).tolist()
        return log

    def add_phase(name):
        if name not in HO.PHASES:
            HO.PHASES.append(name)

    def run_phase(name, fn):
        add_phase(name)
        h.phase = name
        arm.new_acc()
        t = float(d.time)
        out = fn() or {}
        out.update({k: v for k, v in arm.acc.items() if k in TA.CONTACT_KEYS or k in ("pen_pad", "track_err_mm")})
        out["sim_s"] = float(d.time) - t
        out["min_support"] = h.min_support.get(name)
        out["unsupported_steps"] = h.unsupported_steps.get(name, 0)
        phases[name] = out
        pA, RA_ = h.rel(arm.baseA)                   # audit
        pB, RB_ = h.rel(arm.bodyB)
        poses[name] = {"A": (pA, RA_), "B": (pB, RB_), "res": float(np.max(np.abs(TA.lattice_residual_deg(
            ro.poses(d)[1]))))}

    # ---- B receives (A->B) -------------------------------------------------------------------------------------
    def b_receive(k, nomA, pad_axis):
        tgt = pBn + (cube_from_A(nomA) - C)
        pre = tgt + APPROACH * np.array([1.0, 0, 0])
        out = {"B_target_offset_mm": ((tgt - pBn) * 1e3).round(3).tolist()}

        def p1():                                   # to the pre-grasp (its own phase: A1's tracking judgement
            p0 = arm.p_d.copy()                      # starts 1 s into H1, after the 1 s approach, as in the pilot)
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (pre - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {"pads": set_B_pads(pad_axis)}

        def h1():
            p0 = arm.p_d.copy()
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (tgt - p0)
                h.step(1)
            h.step(arm.secs(1.0))
            return {}

        def h2():
            arm.integ = False
            g0 = float(d.ctrl[arm.gB])
            n = arm.secs(abs(bm.DRIVE_RANGE[1] - g0) / H.CLOSE_RATE)
            for i in range(1, n + 1):
                d.ctrl[arm.gB] = g0 + (bm.DRIVE_RANGE[1] - g0) * i / n
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        def h3():
            # re-zero B's impedance target to its measured gripper position (B's own encoders): after closing on a cube
            # that A holds stiffly, B has complied onto the cube, off its target; without this, B's spring moves B and
            # the cube back to the target when A releases (dev tour 29899/29889: world drift +1.2..+2.9 mm per B grasp)
            off = (d.xpos[arm.bodyB] - arm.p_d).copy()
            if REZERO:
                arm.p_d = d.xpos[arm.bodyB].copy()
            h.step(arm.secs(0.5))
            out = {"B_comply_offset_mm": (off * 1e3).round(3).tolist(), "rezero": REZERO}
            if HO.NULL_TAU:
                out["null_tau"] = null_tau(f"H3_{k}")
            return out

        run_phase(f"P1_{k}", p1)
        run_phase(f"H1_{k}", h1)
        run_phase(f"H2_{k}", h2)
        a2 = h.mon.a2_now(f"H2_{k}", "apB")
        run_phase(f"H3_{k}", h3)
        i1 = h.mon.i1_now(f"H2_{k}", "apB")
        out["A2_ok"], out["I1_ok"] = a2["ok"], i1["ok"]
        if not (a2["ok"] and i1["ok"]):
            return out, False
        out["fuse"] = fuse("A", "B", float((arm.RB.T @ (C - pBn))[1]))

        def h4():
            r = h.release_A()
            h.step(arm.secs(0.3))
            return r

        def h5():
            h.move_A(h.a_retreat_targets(), 1.0)
            h.step(arm.secs(0.3))
            return {}

        run_phase(f"H4_{k}", h4)
        run_phase(f"H5_{k}", h5)
        run_phase(f"H6_{k}", lambda: (h.step(arm.secs(1.0)), {})[1])
        return out, True

    def set_B_pads(axis):
        """D22 tour: B's pad normal along world y (n+x:y+y) or world z (n+x:y+z, tour step 6). B rolls J7 by 90 deg at
        its pre-grasp if its pad normal (its own FK) is not along the axis; the sense is checked on its own FK."""
        ax = np.array({"y": [0, 1.0, 0], "z": [0, 0, 1.0]}[axis])
        n0 = d.xmat[arm.bodyB].reshape(3, 3)[:, 1].copy()
        if abs(n0 @ ax) > 0.99:
            return {"rolled_deg": 0.0, "pad_normal": n0.round(4).tolist()}
        roll_B(90.0, 1.5)
        h.step(arm.secs(0.5))
        n1 = d.xmat[arm.bodyB].reshape(3, 3)[:, 1]
        rolled = 90.0
        if abs(n1 @ ax) < 0.99:
            roll_B(-180.0, 2.0)
            h.step(arm.secs(0.5))
            rolled = -90.0
            n1 = d.xmat[arm.bodyB].reshape(3, 3)[:, 1]
        return {"rolled_deg": rolled, "pad_normal": n1.round(4).tolist(), "ok": bool(abs(n1 @ ax) > 0.99)}

    def roll_B(deg, T):
        dl = np.radians(deg)
        s0 = arm.roll_cmd()
        n = arm.secs(T)
        for i in range(1, n + 1):
            arm.set_roll(s0 + dl * (0.5 - 0.5 * np.cos(np.pi * i / n)))
            h.step(1)

    def tau_now(ph, n=20):
        return float(np.mean([x["tau"][2] for x in h.mon.samples[ph][-n:]]))

    def null_tau(ph):                                # P-170, as handoff.null_tau, on the phase's samples
        log = {"tau0": tau_now(ph), "steps_deg": [], "tau": []}
        tau = log["tau0"]
        if abs(tau) < HO.NULL_TOL:
            return log
        step = HO.NULL_PROBE_DEG * np.sign(tau)
        for _ in range(HO.NULL_ITERS):
            roll_B(arm.roll_sign * step, 0.1)
            h.step(arm.secs(0.15))
            t1 = tau_now(ph)
            slope = (t1 - tau) / step
            log["steps_deg"].append(float(step))
            log["tau"].append(t1)
            tau = t1
            if abs(tau) < HO.NULL_TOL or slope >= 0:
                break
            step = float(np.clip(-tau / slope, -HO.NULL_MAX_STEP_DEG, HO.NULL_MAX_STEP_DEG))
        return log

    # ---- A receives (B->A) at tour transit j ------------------------------------------------------------------
    def a_receive(k, j):
        c = tr_plans[j]["chosen"]
        out = {}

        def t1():
            q = np.array(d.ctrl[arm.aA], float)
            for w in [np.array(x) for x in c["waypoints"]]:
                h.move_A(w, max(0.3, float(np.max(np.abs(w - q))) / TRANSIT_RATE))
                q = w
            h.step(arm.secs(0.5))
            return {"start_dev_rad": float(np.max(np.abs(np.array(c["waypoints"][0]) - np.array(tr_plans[j]["qA_retreat"]))))}

        def r1():
            off = cube_from_B() - C
            p1, R1 = np.array(c["p_grasp"]) + off, np.array(c["R_grasp"])
            pa, Ra = h.a_fk(np.array(c["q_app"]))
            q = h.a_ik_local(np.array(c["q_app"]), Ra.T @ (p1 - APPROACH * R1[:, 2] - pa), Ra.T @ R1)
            h.move_A(q, 1.0)
            h.step(arm.secs(0.3))
            for s_ in np.linspace(0, 1, 6)[1:]:
                pq, Rq = h.a_fk(q)
                q = h.a_ik_local(q, Rq.T @ (p1 - (1 - s_) * APPROACH * R1[:, 2] - pq), Rq.T @ R1)
                h.move_A(q, 0.2)
            h.step(arm.secs(1.0))
            errs = []
            for _ in range(HO.CL_ITERS):
                pm, Rm_ = d.xpos[arm.baseA].copy(), d.xmat[arm.baseA].reshape(3, 3).copy()
                e_loc = Rm_.T @ (p1 - pm)
                errs.append((e_loc * 1e3).round(4).tolist())
                q = h.a_ik_local(np.array(d.ctrl[arm.aA], float), e_loc, Rm_.T @ R1)
                h.move_A(q, 0.3)
                h.step(arm.secs(0.5))
            return {"target_offset_mm": (off * 1e3).round(3).tolist(), "cl_err_local_mm": errs}

        def r2():
            TA.K_P = np.array([TR.DEFAULTS["kp"], HO.K_P_GIVER, HO.K_P_GIVER])
            g0 = float(d.ctrl[arm.gA])
            n = arm.secs(abs(bm.DRIVE_RANGE[1] - g0) / H.CLOSE_RATE)
            for i in range(1, n + 1):
                d.ctrl[arm.gA] = g0 + (bm.DRIVE_RANGE[1] - g0) * i / n
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        def r4():
            r = h.release(arm.gB, h.qgB)
            h.step(arm.secs(0.3))
            arm.integ = True
            TA.K_P = TR.DEFAULTS["kp"]
            return r

        def r5():
            p0 = arm.p_d.copy()
            pre = p0 + APPROACH * np.array([1.0, 0, 0])
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (pre - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        run_phase(f"T1_{k}", t1)
        run_phase(f"R1_{k}", r1)
        run_phase(f"R2_{k}", r2)
        run_phase(f"R3_{k}", lambda: (h.step(arm.secs(0.5)), {})[1])
        pg, Rg = np.array(c["p_grasp"]), np.array(c["R_grasp"])
        if FUSE:
            cin["A"] = Rg.T @ (C - pg)                   # placeholder; replaced by the fused estimate below
        out["fuse"] = fuse("B", "A", float((Rg.T @ (C - pg))[1]))
        run_phase(f"R4_{k}", r4)
        run_phase(f"R5_{k}", r5)
        run_phase(f"R6_{k}", lambda: (h.step(arm.secs(1.0)), {})[1])
        return out

    # ---- holder re-centre (after step 2 dev: world drift) ----------------------------------------------------------
    def recentre(k, holder, nom, skip_x=False):
        """Before handoff k, the arm holding the cube (alone; the other arm has retreated) moves its gripper to its
        nominal grasp pose, closed loop on its own encoders, so that its cube estimate (own FK + own nominal grasp
        geometry) is at C. Receivers aim at the giver's estimate, so without this each handoff's grip error is added
        to the next target and the cube's world offset accumulates (tour_dev3: 3.3-3.6 mm by the end). Robot state
        only. With FUSE the target uses the holder's in-grip estimate; skip_x leaves out world x (A before B
        receives: B approaches along x; tour_dev5 29889 straddle arm-arm contact after A moved 0.8 mm toward B)."""
        def z():
            errs = []
            if holder == "A":
                pn, Rn = nom
                for _ in range(HO.CL_ITERS + 1):
                    pm, Rm_ = d.xpos[arm.baseA].copy(), d.xmat[arm.baseA].reshape(3, 3).copy()
                    ew = (C - Rn @ cin["A"] if FUSE else pn) - pm
                    if skip_x:
                        ew[0] = 0.0
                    e = Rm_.T @ ew
                    errs.append((e * 1e3).round(3).tolist())
                    if np.linalg.norm(e) > RECENTRE_MAX:
                        return {"err_mm": errs, "skipped": "error above RECENTRE_MAX"}
                    q = h.a_ik_local(np.array(d.ctrl[arm.aA], float), e, Rm_.T @ Rn)
                    h.move_A(q, 0.5)
                    h.step(arm.secs(0.3))
            else:
                for _ in range(3):
                    e = C - cube_from_B()
                    errs.append((e * 1e3).round(3).tolist())
                    if np.linalg.norm(e) > RECENTRE_MAX:
                        return {"err_mm": errs, "skipped": "error above RECENTRE_MAX"}
                    p0 = arm.p_d.copy()
                    n = arm.secs(0.5)
                    for i in range(1, n + 1):
                        arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * e
                        h.step(1)
                    h.step(arm.secs(0.3))
            return {"err_mm": errs, "skip_x": skip_x}

        run_phase(f"Z_{k}", z)

    # ---- the carry (tour step 5) ------------------------------------------------------------------------------
    def carry():
        def park():
            p0 = arm.p_d.copy()
            up = p0 + np.array([0, 0, 0.10])
            n = arm.secs(1.5)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (up - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        def turn():
            wps = [np.array(w) for w in carry_plan["chosen"]["waypoints"]]
            for w in wps[1:]:
                h.move_A(w, CARRY_T / (len(wps) - 1))
            h.step(arm.secs(1.0))
            return {}

        run_phase("C1_park", park)
        run_phase("C2_carry", turn)

    def mark_stage(k, holder, nom):
        pn, Rn = nom
        body = arm.baseA if holder == "A" else arm.bodyB
        p, R = d.xpos[body], d.xmat[body].reshape(3, 3)
        core = d.xpos[arm.core]                      # audit
        nom_in = Rn.T @ (C - pn)
        est = cube_from_A(nom) if holder == "A" else cube_from_B()
        stages.append({"k": k, "holder": holder, "t": float(d.time),
                       "estimate_minus_core_mm": ((est - core) * 1e3).round(3).tolist(),
                       "core_in_holder_minus_nominal_mm": ((R.T @ (core - p) - nom_in) * 1e3).round(3).tolist(),
                       "core_world_minus_C_mm": ((core - C) * 1e3).round(3).tolist(),
                       "residual_max_deg": float(np.max(np.abs(TA.lattice_residual_deg(ro.poses(d)[1]))))})

    RBn = arm.RB
    completed, k = 0, 0
    rec["safe_stop"] = None
    logs = {}
    try:
        run_phase("H0", lambda: (h.step(arm.secs(0.5)), h.mon.take_tare("H0"), {})[2])
        pS, RS = nominal_A("start")
        if FUSE:                                     # prior: the cube at its nominal centre C, in A's measured frame
            RA0 = d.xmat[arm.baseA].reshape(3, 3)
            cin["A"] = RA0.T @ (C - d.xpos[arm.baseA])
            rec["cinA_t0_minus_plan_nominal_mm"] = ((cin["A"] - RS.T @ (C - pS)) * 1e3).round(3).tolist()
        mark_stage(0, "A", nominal_A("start"))
        # B entries carry B's pad axis (D22 tour: y, y, then z after the carry (step 6), then y, y)
        seq = [("B", "y"), ("A", 0), ("B", "y"), ("A", 1), ("carry", None), ("B", "z"), ("A", 2), ("B", "y"),
               ("A", 3), ("B", "y"), ("A", 4)]
        nomA = nominal_A("start")
        for item, arg in seq:
            if item == "carry":
                carry()
                nomA = nominal_A("carry")
                mark_stage("carry", "A", nomA)
                continue
            k += 1
            if k > stop_after:
                break
            if RECENTRE:
                recentre(k, "A" if item == "B" else "B", nomA, skip_x=FUSE and item == "B")
                mark_stage(f"z{k}", "A" if item == "B" else "B", nomA if item == "B" else (pBn, RBn))
            if item == "B":
                out, ok = b_receive(k, nomA, arg)
                logs[k] = out
                if not ok:
                    rec["safe_stop"] = {"k": k, "reason": "A2/I1 failed", "t": float(d.time)}
                    break
                mark_stage(k, "B", (pBn, RBn))
            else:
                logs[k] = a_receive(k, arg)
                nomA = nominal_A(arg)
                mark_stage(k, "A", nomA)
            completed = k
        if completed == 10:
            run_phase("HOLD_end", lambda: (h.step(arm.secs(HO.HOLD_S)), {})[1])
            mark_stage("hold", "A", nomA)
    finally:
        TA.K_P = TR.DEFAULTS["kp"]
    obs1 = ro.observe(d)
    rec.update({
        "handoffs_completed": completed, "handoff_logs": logs, "stages": stages, "phases": phases,
        "online_decisions": h.mon.online, "first_unsupported_t": h.first_unsupported_t,
        "unsupported_steps_total": int(sum(h.unsupported_steps.values())),
        "state_valid_after": bool(obs1.valid), "state_unchanged": bool(obs0.valid and obs1.valid and
                                                                     obs0.state == obs1.state),
        "magnets": arm.magnet_stats(), "audit_violations": list(getattr(arm.sim, "violations", []) or []),
        "residual_end_max_deg": float(np.max(np.abs(TA.lattice_residual_deg(ro.poses(d)[1])))),
    })
    rec["_trace"] = np.array(h.trace)
    rec["_signals"] = h.mon.export()
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--hold", default="c1", choices=list(HO.HOLDS))
    ap.add_argument("--stop-after", type=int, default=10)
    ap.add_argument("--out", default=str(HERE / "tour_runs"))
    ap.add_argument("--tag", default="")
    ap.add_argument("--no-rezero", action="store_true")
    ap.add_argument("--no-recentre", action="store_true")
    ap.add_argument("--no-fuse", action="store_true")
    a = ap.parse_args()
    global REZERO, RECENTRE, FUSE
    REZERO = not a.no_rezero
    RECENTRE = not a.no_recentre
    FUSE = not a.no_fuse
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t = time.perf_counter()
    try:
        rec = run(a.seed, a.hold, a.stop_after)
    except Exception as e:  # noqa: BLE001
        rec = {"seed": a.seed, "harness_error": f"{type(e).__name__}: {e}\n{traceback.format_exc()[-2500:]}"}
    finally:
        TR.MagnetSystem.uninstall()
    rec["wall_s"] = time.perf_counter() - t
    tr = rec.pop("_trace", None)
    sig = rec.pop("_signals", None)
    tag = f"{a.seed}" + (f"_{a.tag}" if a.tag else "")
    if tr is not None:
        np.savez_compressed(out / f"trace_{tag}.npz", tr=tr, phases=np.array(HO.PHASES))
    if sig is not None:
        np.savez_compressed(out / f"signals_{tag}.npz", **sig)
    (out / f"tour_{tag}.json").write_text(json.dumps(rec, indent=1, default=float), encoding="utf-8")
    keys = ("handoffs_completed", "safe_stop", "state_unchanged", "unsupported_steps_total", "residual_end_max_deg",
            "harness_error")
    print("TOUR_DONE", json.dumps({k: rec.get(k) for k in keys}, default=float)[:2500])
    for s in rec.get("stages", []):
        print("  stage", s)


if __name__ == "__main__":
    main()
