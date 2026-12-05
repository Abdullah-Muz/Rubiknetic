"""D26 step 3 preparation (HD §6.6 (3); P-176; UNSCORED, static kinematics only): arm B's transits for the ±y turns of
the D22 FIXED-coax tour, planned and collision-checked offline as tour_plan.py does for arm A (D22 scene and code
imported read-only; clearances measured to 60 mm; blocking classes as D22).

D22 tour (results/graph.json, FIXED coax): after A receives at handoff 2, 4, 8, 10, A holds by COAX-p97 entering ±y
(A's grasps from results/tour_plan.json, transits 0, 1, 3, 4) and B turns the face at the other ±y side:
    k=2  L (-y): B COAX-c1:n-y:y+x      k=4  R (+y): B COAX-c1:n+y:y+x
    k=8  B (-y): as k=2 (same world grasps)   k=10 F (+y): as k=4
The +x turns (U at t0, D after handoff 6) use B's handoff pose (G2's turn) and need no transit.

Per turn side: B starts at its handoff pre-grasp (COAX-c1:n+x:y+y at one-layer depth, 40 mm out along +x; the pose B
retreats to after A's receive). Candidates: B's move-out from there (+z, +x+z, or +x), a joint-space swing to 80 mm
outside the turn approach pose, a Cartesian move-in to the approach pose (40 mm out), for each IK posture of the turn
grasp (both 180-degree roll variants, up to 3 postures each). Collision sweep with A holding (closed, 'grasp') and B
open ('free'). The return is the same path reversed. At the chosen posture: the grasp and the quarter-turn sweep as D22
(split cube; turner co-rotating), with clearances to 60 mm.

Output: results/turn_plan.json (B joint waypoints, start -> turn approach pose). Usage (WSL): python turn_plan.py
"""
from __future__ import annotations

import json
import time

import mujoco
import numpy as np

import transit as TT

RC, LY, TU = TT.RC, TT.LY, TT.TU
L, HC = TT.L, TT.HC
SIDES = {"-y": {"turn_grasp": "COAX-c1:n-y:y+x", "A_transit": 0, "faces": {2: "L", 8: "B"}},
         "+y": {"turn_grasp": "COAX-c1:n+y:y+x", "A_transit": 1, "faces": {4: "R", 10: "F"}}}
B_HOLD = "COAX-c1:n+x:y+y"
DEPTH = TT.DEPTHS["c1"]
ROLL = {"y+x": "y-x", "y-x": "y+x"}
SWEEP_DEG = (-90, -60, -30, 0, 30, 60, 90)
SIM_QB_PRE = np.array([0.2074, -0.2843, -0.2552, 0.0065, 3.1021, 1.2863, -0.0598])


def main() -> None:
    t = time.perf_counter()
    G = RC.geometry(L, HC)
    grasps = {g["id"]: g for g in RC.world_grasps(G)}
    mB, dB = RC.arm_model("B")
    sol = LY.solve(L, HC)
    sc = RC.Scene(G, "p97", "c1")
    sc.set_cube("full")
    plan = json.loads((TT.HERE / "results" / "tour_plan.json").read_text(encoding="utf-8"))
    seeds_rand = list(np.random.default_rng(263).uniform(-np.pi, np.pi, (12, 7)))

    def b_ik(p_world, R_world, seeds):
        pb, Rb = RC.to_base("B", p_world, R_world, L)
        return TT.ik1(mB, dB, pb, Rb, seeds)

    def b_line(q0, p0, R0, p1, n=9):                 # Cartesian straight line of B's gripper (world frame)
        out, q = [q0], q0
        for s in np.linspace(0, 1, n)[1:]:
            q = b_ik(p0 + s * (p1 - p0), R0, [q])
            if q is None:
                return None
            out.append(q)
        return out

    def sweep(path, qA):
        sc.set_arm("A", qA, "closed")
        best = {c: RC.MARGIN for c in TT.CLASSES}
        for a, b in zip(path[:-1], path[1:]):
            n = max(2, int(np.ceil(np.max(np.abs(b - a)) / TT.STEP_RAD)) + 1)
            for s in np.linspace(0, 1, n):
                sc.set_arm("B", a + s * (b - a), "open")
                r = sc.check({"A": "grasp", "B": "free"})
                for c in TT.CLASSES:
                    best[c] = min(best[c], r[c])
        return best

    # B's start: handoff pre-grasp at +x (one-layer depth), G2's posture as the IK seed (as tour_plan.b_conf)
    gh = grasps[B_HOLD]
    q2 = np.array(sol["B"]["q"])
    Rh = gh["R"] @ (LY.ROLL180 if sol["B"]["roll180"] else np.eye(3))
    p_hold = gh["p"] + (TU.INSERTION_U - DEPTH) * np.array([1.0, 0, 0])
    q_hold = b_ik(p_hold, Rh, [q2])
    p_pre = p_hold + RC.APPROACH * np.array([1.0, 0, 0])
    # B's posture at its pre-grasp as the simulation has it (TwoArm.q0B at t0: layout only, the same for every seed;
    # read from the sim, seed 29899, 2026-12-04). The sim's layout solve runs after G2's configure, which this static
    # script does not run, and its seed lands in the other elbow branch for the same pose; tour.py checks at run time
    # that the sim's B posture equals this before it follows the plan.
    q_pre = TT.ik1(mB, dB, *RC.to_base("B", p_pre, Rh, L), [SIM_QB_PRE])
    assert q_hold is not None and q_pre is not None and np.max(np.abs(q_pre - SIM_QB_PRE)) < 1e-3, q_pre
    pf, Rf = TT.fk(mB, dB, q_pre)                    # the same pose in D22's B model
    pb_pre, Rb_pre = RC.to_base("B", p_pre, Rh, L)
    assert np.linalg.norm(pf - pb_pre) < 1e-4 and np.abs(Rf - Rb_pre).max() < 1e-3, (pf, pb_pre)
    outs = {}
    for name, v in (("+z", np.array([0, 0, 1.0])), ("+x+z", np.array([1.0, 0, 1.0]) / np.sqrt(2)),
                    ("+x", np.array([1.0, 0, 0]))):
        bl = b_line(q_pre, p_pre, Rh, p_pre + TT.VIA * v)
        if bl is not None:
            outs[name] = bl
    res_all, start_clear = {}, {}
    for side, S in SIDES.items():
        qA = np.array(plan["transits"][S["A_transit"]]["chosen"]["q_grasp"])
        sc.set_arm("A", qA, "closed")
        sc.set_arm("B", np.zeros(7), "open")         # B folded upright, far from the cube: A's own grasp only
        rb = sc.check({"A": "grasp", "B": "free"})
        base = {c_: float(rb[c_]) for c_ in TT.BLOCKING}
        thr = {c_: min(TT.MIN_CLEAR, base[c_]) for c_ in TT.BLOCKING}
        sc.set_arm("B", q_pre, "open")
        r0 = sc.check({"A": "grasp", "B": "free"})
        start_clear[side] = {c_: float(r0[c_]) for c_ in TT.BLOCKING}
        gid0 = S["turn_grasp"]
        cands = []
        for gid in (gid0, gid0.rsplit(":", 1)[0] + ":" + ROLL[gid0.rsplit(":", 1)[1]]):
            g = grasps[gid]
            p = g["p"] + (TU.INSERTION_U - DEPTH) * (-g["R"][:, 2])  # one-layer depth (g["p"] is at TU.INSERTION_U)
            pb, Rb = RC.to_base("B", p, g["R"], L)
            for s_ in RC.solve_all(mB, dB, pb, Rb, [q_pre, q2] + LY.SEEDS + seeds_rand, keep=3):
                app = RC.approach_ik(mB, dB, pb, Rb, s_["q"])
                if app is not None:
                    cands.append({"gid": gid, "q_grasp": s_["q"], "q_app": app["q"], "margin_deg": s_["margin_deg"],
                                  "p": p, "R": g["R"]})
        results = []
        for c in cands:
            papp = c["p"] - RC.APPROACH * c["R"][:, 2]
            pvia = papp - TT.VIA * c["R"][:, 2]
            q_via = b_ik(pvia, c["R"], [c["q_app"]])
            if q_via is None:
                continue
            inn = b_line(q_via, pvia, c["R"], papp)
            if inn is None or np.max(np.abs(inn[-1] - c["q_app"])) > 0.05:
                continue
            for on, ol in outs.items():
                path = ol + inn
                # Thresholds: per class min(MIN_CLEAR, A's own grasp with B far away) (A's holding grasp alone has robot_cube
                # 14.7 mm: A's non-pad finger parts near the cube). The move-out starts at B's handoff pre-grasp and the
                # move-in ends at the turn's pre-grasp (40 mm out, fingers open, G2's standoff): each straight line is
                # judged against its own end pose as well (no class closer than there), the swing against thr.
                per_out = sweep(ol, qA)
                per_in = sweep(inn, qA)
                per = sweep([ol[-1], inn[0]], qA)
                sc.set_arm("A", qA, "closed")
                sc.set_arm("B", inn[-1], "open")
                r_end = sc.check({"A": "grasp", "B": "free"})
                ok = (all(per[c_] >= thr[c_] - 1e-4 for c_ in TT.BLOCKING)
                      and all(per_out[c_] >= min(thr[c_], start_clear[side][c_]) - 1e-4 for c_ in TT.BLOCKING)
                      and all(per_in[c_] >= min(thr[c_], float(r_end[c_])) - 1e-4 for c_ in TT.BLOCKING))
                clr = TT.worst(per)[0]
                # rank: the smallest clearance among the classes A's grasp does not already limit (self +5 mm credit)
                score = min([per[c_] + (0.005 if c_.startswith("self") else 0.0) for c_ in TT.BLOCKING
                             if base[c_] >= TT.MIN_CLEAR] or [clr])
                if not ok:
                    score = -1.0
                results.append({"gid": c["gid"], "path": f"out{on}", "margin_deg": c["margin_deg"], "clear_m": clr,
                                "score_m": score, "move_out_min": {k: float(v) for k, v in per_out.items()},
                                "move_in_min": {k: float(v) for k, v in per_in.items()},
                                "approach_pose_clear": {k: float(r_end[k]) for k in TT.BLOCKING},
                                "per_class_min": {k: float(v) for k, v in per.items()},
                                "worst_class": TT.worst(per)[1], "waypoints": [q.tolist() for q in path],
                                "q_grasp": c["q_grasp"].tolist(), "q_app": c["q_app"].tolist(),
                                "p_grasp": c["p"].tolist(), "R_grasp": c["R"].tolist()})
        results.sort(key=lambda r: -r["score_m"])
        chosen = results[0] if results and results[0]["score_m"] >= TT.MIN_CLEAR else None
        turn = None
        if chosen is not None:                      # D22's grasp and quarter sweep at the chosen posture, to 60 mm
            sc.set_arm("A", qA, "closed")
            qg = np.array(chosen["q_grasp"])
            nf = -np.array(chosen["R_grasp"])[:, 2]  # the turned face's outward normal (B enters against it)
            sc.set_arm("B", np.array(chosen["q_app"]), "open")
            sc.set_cube("full")
            r_app = sc.check({"A": "grasp"})
            sc.set_arm("B", qg, "closed")
            sc.set_cube("split", nf)
            mujoco.mj_kinematics(sc.m, sc.d)
            R0 = sc.d.xmat[sc.gb["B"]].reshape(3, 3).copy()
            sw = {}
            for ang in SWEEP_DEG:
                q = qg.copy()
                q[6] += np.radians(ang)
                sc.set_arm("B", q, "closed")
                mujoco.mj_kinematics(sc.m, sc.d)
                R1 = sc.d.xmat[sc.gb["B"]].reshape(3, 3)
                sc.set_cube("split", nf, R1 @ R0.T)
                r = sc.check({"A": "grasp", "B": "grasp"}, corotating="B")
                sw[ang] = {c_: float(r[c_]) for c_ in TT.BLOCKING}
            sc.set_cube("full")
            turn = {"approach_clear": {c_: float(r_app[c_]) for c_ in TT.BLOCKING},
                    "sweep_min_clear_m": {str(a): min(v.values()) for a, v in sw.items()},
                    "sweep_worst_class": {str(a): min(v, key=v.get) for a, v in sw.items()},
                    "margin_quarter_deg": float(min(RC.margin_deg(mB, qg + np.r_[0, 0, 0, 0, 0, 0, sg * np.pi / 2])
                                                    for sg in (-1, 1)))}
        res_all[side] = {"faces": S["faces"], "turn_grasp": gid0, "A_transit": S["A_transit"], "qA": qA.tolist(),
                         "start_clear": start_clear[side], "A_grasp_alone": base, "thresholds": thr,
                         "n_candidates": len(results),
                         "top5": [{k: r[k] for k in ("gid", "path", "margin_deg", "clear_m", "score_m", "worst_class", "per_class_min", "move_out_min", "move_in_min", "approach_pose_clear")}
                                  for r in results[:5]],
                         "chosen": chosen, "turn_check": turn}
        print(side, gid0, "| candidates", len(results), "| chosen",
              None if chosen is None else (chosen["gid"], chosen["path"], round(chosen["clear_m"] * 1e3, 1),
                                           round(chosen["margin_deg"], 1)),
              "| turn", None if turn is None else {a: round(v * 1e3, 1) for a, v in turn["sweep_min_clear_m"].items()},
              flush=True)
    out = {"meta": {"L": L, "H": HC, "via_m": TT.VIA, "margin_m": RC.MARGIN, "min_clear_m": TT.MIN_CLEAR,
                    "depth_m": DEPTH, "runtime_s": time.perf_counter() - t,
                    "B_start": {"grasp": B_HOLD, "q_hold": q_hold.tolist(), "q_pre": q_pre.tolist()},
                    "note": "static kinematics; return = the path reversed"},
           "sides": res_all}
    (TT.HERE / "results" / "turn_plan.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
