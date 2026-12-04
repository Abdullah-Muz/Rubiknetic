"""D26 step 2 preparation (HD §6.6 (2); P-173; UNSCORED, static kinematics only): arm A's transits for the D22
FIXED-coax tour without turns, planned and collision-checked offline as transit.py does for step 1 (D22 scene and code
imported read-only; clearances measured to 60 mm; blocking classes as D22).

The tour at world level (D22 results/graph.json, FIXED coax): B always holds by C1 entering +x (U, later D); arm A
takes, in turn, the grasps
    G2 (n-x:y+y) -> n+y:y+z -> n-y:y+z -> [reorientation: A carries the cube; A's grasp becomes n+z:y-y]
    -> n-x:y+y -> n+y:y+z -> n-y:y+z
B's holding grasp is n+x:y+y, except after the reorientation (step 6: n+x:y+z, B's roll turned 90 deg).

This script plans every A transit between consecutive grasps (B holding), each starting from the posture the previous
transit ended in. Candidates per transit: as transit.py (Cartesian move-out from the retreat pose in several directions,
joint-space swing to 80 mm outside the target approach pose, Cartesian move-in), plus "over" paths that pass a waypoint
high above the cube. The reorientation (A carrying the cube with B away) is not planned here.

Output: results/tour_plan.json. Usage (WSL): python tour_plan.py
"""
from __future__ import annotations

import json
import time

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

import transit as TT

RC, LY, TU = TT.RC, TT.LY, TT.TU
L, HC = TT.L, TT.HC
TRANSITS = [  # (from A grasp, to A grasp, B's holding grasp)
    ("COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z", "COAX-c1:n+x:y+y"),
    ("COAX-p97:n+y:y+z", "COAX-p97:n-y:y+z", "COAX-c1:n+x:y+y"),
    ("COAX-p97:n+z:y-y", "COAX-p97:n-x:y+y", "COAX-c1:n+x:y+z"),
    ("COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z", "COAX-c1:n+x:y+y"),
    ("COAX-p97:n+y:y+z", "COAX-p97:n-y:y+z", "COAX-c1:n+x:y+y"),
]
ROLL = {"y+z": "y-z", "y-z": "y+z", "y+y": "y-y", "y-y": "y+y"}
OVER_Z = 0.20                                                     # "over" waypoint height above the cube centre
CARRY_FROM, CARRY_TO = "COAX-p97:n-y:y+z", "COAX-p97:n+z:y-y"     # D22 tour step 5 (A carries; cube U+x/B+z -> U-x/B-y)
CARRY_MIN_CLEAR = 0.010
# self-clearance (arm A against itself) depends only on A's joint tracking (stiff position servo, sub-mm), not on the
# cube's pose uncertainty; it is accepted at D22's 10 mm margin, the other classes at transit.py's 15 mm
SELF_CREDIT = 0.005
B_AWAY = 0.10                                                     # B's parking during the carry: 100 mm out along +x


def main() -> None:
    t = time.perf_counter()
    G = RC.geometry(L, HC)
    grasps = {g["id"]: g for g in RC.world_grasps(G)}
    mA, dA = RC.arm_model("A")
    mB, dB = RC.arm_model("B")
    sol = LY.solve(L, HC)
    sc = RC.Scene(G, "p97", "c1")
    sc.set_cube("full")
    seeds_rand = list(np.random.default_rng(26).uniform(-np.pi, np.pi, (12, 7)))

    def b_conf(gid, depth):
        """B's joints at its holding grasp (gid), at insertion depth, G2 posture as the IK seed."""
        g = grasps[gid]
        p = g["p"] + (TU.INSERTION_U - depth) * np.array([1.0, 0, 0])
        out, q2 = {}, np.array(sol["B"]["q"])
        for R in (g["R"], g["R"] @ LY.ROLL180):    # G2's posture: IK seeded from G2's B joints, nearest solution kept
            pb, Rb = RC.to_base("B", p, R, L)
            q = TT.ik1(mB, dB, pb, Rb, [q2])
            if q is not None and (not out or np.max(np.abs(q - q2)) < out["dist"]):
                out = {"q": q, "margin_deg": RC.margin_deg(mB, q), "dist": float(np.max(np.abs(q - q2)))}
        return out

    def sweep(path, qB):
        sc.set_arm("B", qB, "closed")
        best = {c: RC.MARGIN for c in TT.CLASSES}
        for a, b in zip(path[:-1], path[1:]):
            n = max(2, int(np.ceil(np.max(np.abs(b - a)) / TT.STEP_RAD)) + 1)
            for s in np.linspace(0, 1, n):
                sc.set_arm("A", a + s * (b - a), "open")
                r = sc.check({"A": "free", "B": "grasp"})
                for c in TT.CLASSES:
                    best[c] = min(best[c], r[c])
        return best

    def cart_line(q0, p0, R0, p1, n=9):
        out, q = [q0], q0
        for s in np.linspace(0, 1, n)[1:]:
            q = TT.ik1(mA, dA, p0 + s * (p1 - p0), R0, [q])
            if q is None:
                return None
            out.append(q)
        return out

    def plan_carry(q0):
        """Tour step 5: A carries the cube from its n-y grasp to the orientation where its grasp is n+z (cube centre
        fixed at C, as D22), with B parked B_AWAY out along +x (open). The cube box rotates with A's gripper. Both
        roll variants of the end grasp and both senses of the rotation are tried; IK warm-started along the path."""
        C = G["C"]
        R0 = grasps[CARRY_FROM]["R"]
        p0, Rq0 = TT.fk(mA, dA, q0)
        assert np.allclose(Rq0 @ np.diag([1, 1, 1.0]), R0, atol=1e-3) or np.allclose(Rq0, R0 @ LY.ROLL180, atol=1e-3)
        res = []
        # the cube's rotation is fixed by D22's tour: U+x/B+z -> U-x/B-y, i.e. x -> -x, y -> -z, z -> -y
        Qc = np.array([[-1.0, 0, 0], [0, 0, -1.0], [0, -1.0, 0]])
        rv = Rotation.from_matrix(Qc).as_rotvec()
        R_end = Qc @ Rq0
        gid = [k for k in (CARRY_TO, CARRY_TO.rsplit(":", 1)[0] + ":" + ROLL[CARRY_TO.rsplit(":", 1)[1]])
               if np.allclose(grasps[k]["R"], R_end, atol=1e-6) or np.allclose(grasps[k]["R"] @ LY.ROLL180, R_end,
                                                                              atol=1e-6)]
        assert gid, "the carry does not end at D22's grasp"
        gid = gid[0]
        if True:
            if True:
                for sense, rvs in enumerate([rv, -rv]):        # 180 deg: both senses about the same axis
                    qs, q, ok = [q0], q0, True
                    for s_ in np.linspace(0, 1, 37)[1:]:
                        Qs = Rotation.from_rotvec(s_ * rvs).as_matrix()
                        q = TT.ik1(mA, dA, C + Qs @ (p0 - C), Qs @ Rq0, [q])
                        if q is None:
                            ok = False
                            break
                        qs.append(q)
                    if not ok:
                        res.append({"gid": gid, "sense": sense, "angle_deg": float(np.degrees(np.linalg.norm(rvs))),
                                    "ik": False})
                        continue
                    best = {c: RC.MARGIN for c in TT.CLASSES}
                    for kk, dep in TT.DEPTHS.items():
                        qb = b_away(dep)
                        sc.set_arm("B", qb, "open")
                        for j, qq in enumerate(qs):
                            Qs = Rotation.from_rotvec(np.linspace(0, 1, 37)[j] * rvs).as_matrix()
                            sc.set_cube("full")
                            sc.d.mocap_quat[sc.mocap["cube_full"]] = RC.quat_of(Qs)
                            sc.set_arm("A", qq, "closed")
                            r = sc.check({"A": "grasp", "B": "free"})
                            best = {c: min(best[c], r[c]) for c in TT.CLASSES}
                    sc.set_cube("full")
                    jump = float(np.max(np.abs(np.diff(np.array(qs), axis=0))))
                    res.append({"gid": gid, "sense": sense, "angle_deg": float(np.degrees(np.linalg.norm(rvs))),
                                "ik": True, "clear_m": TT.worst(best)[0], "worst_class": TT.worst(best)[1],
                                "per_class": {c: float(v) for c, v in best.items()}, "max_step_rad": jump,
                                "margin_end_deg": RC.margin_deg(mA, qs[-1]), "waypoints": [x.tolist() for x in qs],
                                "q_end": qs[-1].tolist()})
        ok = [r for r in res if r.get("ik") and r["max_step_rad"] < 0.5]
        ok.sort(key=lambda r: -r["clear_m"])
        # acceptance: D22's 10 mm margin. While A holds the cube, its knuckles sit a constant 14.7 mm from the cube
        # (D22: "finger-hull and knuckle clearances (14.7 mm to the cube, constant)"), so 15 mm cannot be met by any carry
        chosen = ok[0] if ok and ok[0]["clear_m"] >= CARRY_MIN_CLEAR else None
        print("CARRY", [(r["gid"][-3:], r["sense"], round(r["angle_deg"]), r.get("ik"),
                         None if not r.get("ik") else (round(r["clear_m"] * 1e3, 1), r["worst_class"],
                                                       round(r["max_step_rad"], 2))) for r in res], flush=True)
        return {"from": CARRY_FROM, "to": CARRY_TO, "B_away_reached_m": getattr(b_away, "reached", None),
                "candidates": [{k: v for k, v in r.items() if k not in ("waypoints",)} for r in res],
                "chosen": chosen}

    def b_away(depth):
        g = grasps["COAX-c1:n+x:y+y"]
        q = np.array(sol["B"]["q"])
        # walk out 40 mm along +x (B's pre-grasp), then up along +z (walking further along +x folds B into itself)
        steps = [np.array([a, 0, 0]) for a in np.arange(0.0, RC.APPROACH + 1e-9, 0.01)]
        steps += [np.array([RC.APPROACH, 0, z]) for z in np.arange(0.01, B_AWAY + 1e-9, 0.01)]
        for st in steps:
            away = st
            p = g["p"] + (TU.INSERTION_U - depth) * np.array([1.0, 0, 0]) + st
            pb, Rb = RC.to_base("B", p, g["R"] @ (LY.ROLL180 if sol["B"]["roll180"] else np.eye(3)), L)
            q1 = TT.ik1(mB, dB, pb, Rb, [q])
            if q1 is None:
                break
            q, b_away.reached = q1, away.tolist()
        return q

    out_carry = []
    q_start = np.array(sol["A"]["q"])
    plans = []
    for i, (fa, ta, gb) in enumerate(TRANSITS):
        if i == 2:
            carry = plan_carry(q_start)
            out_carry.append(carry)
            if carry["chosen"] is None:
                g = grasps[fa]
                q_start = RC.solve_all(mA, dA, g["p"], g["R"], LY.SEEDS + seeds_rand, keep=1)[0]["q"]
            else:
                q_start = np.array(carry["chosen"]["q_end"])
        p0, R0 = TT.fk(mA, dA, q_start)
        pret = p0 - RC.APPROACH * R0[:, 2]
        qret = TT.ik1(mA, dA, pret, R0, [q_start])
        qB = {k: b_conf(gb, dep) for k, dep in TT.DEPTHS.items()}
        backs = {}
        for bk, v in (("+z", np.array([0, 0, 1.0])), ("-x+z", np.array([-1.0, 0, 1.0]) / np.sqrt(2)),
                      ("-x", np.array([-1.0, 0, 0])), ("out", -R0[:, 2])):
            bl = cart_line(qret, pret, R0, pret + TT.VIA * v)
            if bl is not None:
                backs[bk] = bl
        cands = []
        for gid in (ta, ta.rsplit(":", 1)[0] + ":" + ROLL[ta.rsplit(":", 1)[1]]):
            g = grasps[gid]
            if gid.startswith("COAX-p97:n-x:"):        # G2's own posture at the G2 grasp (the sim's arm-A posture)
                q = TT.ik1(mA, dA, g["p"], g["R"], [np.array(sol["A"]["q"])])
                if q is not None and np.max(np.abs(q - np.array(sol["A"]["q"]))) < 0.05:
                    app = RC.approach_ik(mA, dA, g["p"], g["R"], q)
                    if app is not None:
                        cands.append({"gid": gid, "q_grasp": q, "q_app": app["q"], "margin_deg": RC.margin_deg(mA, q),
                                      "p": g["p"], "R": g["R"]})
            for s in RC.solve_all(mA, dA, g["p"], g["R"], [qret] + LY.SEEDS + seeds_rand, keep=3):
                app = RC.approach_ik(mA, dA, g["p"], g["R"], s["q"])
                if app is not None:
                    cands.append({"gid": gid, "q_grasp": s["q"], "q_app": app["q"], "margin_deg": s["margin_deg"],
                                  "p": g["p"], "R": g["R"]})
        results = []
        for c in cands:
            papp = c["p"] - RC.APPROACH * c["R"][:, 2]
            q_out = TT.ik1(mA, dA, papp - TT.VIA * c["R"][:, 2], c["R"], [c["q_app"]])
            if q_out is None:
                continue
            inn = cart_line(q_out, papp - TT.VIA * c["R"][:, 2], c["R"], papp)
            if inn is None or np.max(np.abs(inn[-1] - c["q_app"])) > 0.05:
                continue
            for bk, bl in backs.items():
                paths = {f"via{bk}": bl + inn}
                # "over": a waypoint above the cube, gripper pointing down, between the move-out and the swing
                q_over = TT.ik1(mA, dA, np.array([L / 2, 0, HC + OVER_Z]),
                                np.column_stack([[1.0, 0, 0], [0, -1.0, 0], [0, 0, -1.0]]), [bl[-1], q_out])
                if q_over is not None:
                    paths[f"over{bk}"] = bl + [q_over] + inn
                for name, path in paths.items():
                    per = {k: sweep(path, qB[k]["q"]) for k in TT.DEPTHS}
                    clr = min(TT.worst(per[k])[0] for k in TT.DEPTHS)
                    # score: self-clearance gets SELF_CREDIT (accept self >= 10 mm, others >= 15 mm; see SELF_CREDIT)
                    score = min(min(per[k][c_] + (SELF_CREDIT if c_.startswith("self") else 0.0)
                                    for c_ in TT.BLOCKING) for k in TT.DEPTHS)
                    results.append({"gid": c["gid"], "path": name, "margin_deg": c["margin_deg"], "clear_m": clr,
                                    "score_m": score,
                                    "per_class_min": {c_: float(min(per[k][c_] for k in TT.DEPTHS)) for c_ in TT.CLASSES},
                                    "worst_class": {k: TT.worst(per[k])[1] for k in TT.DEPTHS},
                                    "waypoints": [q.tolist() for q in path], "q_grasp": c["q_grasp"].tolist(),
                                    "q_app": c["q_app"].tolist(), "p_grasp": c["p"].tolist(),
                                    "R_grasp": c["R"].tolist()})
        results.sort(key=lambda r: -r["score_m"])
        chosen = results[0] if results and results[0]["score_m"] >= TT.MIN_CLEAR else None
        plans.append({"from": fa, "to": ta, "B": gb, "qA_start": q_start.tolist(), "qA_retreat": qret.tolist(),
                      "qB": {k: v["q"].tolist() for k, v in qB.items()},
                      "B_margin_deg": {k: v["margin_deg"] for k, v in qB.items()},
                      "n_candidates": len(results),
                      "top5": [{k: r[k] for k in ("gid", "path", "margin_deg", "clear_m", "score_m", "worst_class", "per_class_min")}
                               for r in results[:5]],
                      "chosen": chosen})
        print(i, fa, "->", ta, "| B", gb, "| candidates", len(results), "| chosen",
              None if chosen is None else (chosen["gid"], chosen["path"], round(chosen["clear_m"] * 1e3, 1),
                                           round(chosen["margin_deg"], 1)),
              "| top", [(r["path"], round(r["clear_m"] * 1e3, 1)) for r in results[:3]], flush=True)
        if chosen is not None:
            q_start = np.array(chosen["q_grasp"])
        else:
            g = grasps[ta]
            q_start = RC.solve_all(mA, dA, g["p"], g["R"], LY.SEEDS + seeds_rand, keep=1)[0]["q"]
    out = {"meta": {"L": L, "H": HC, "via_m": TT.VIA, "over_z_m": OVER_Z, "margin_m": RC.MARGIN,
                    "min_clear_m": TT.MIN_CLEAR, "runtime_s": time.perf_counter() - t,
                    "note": "static kinematics; reorientation not planned"},
           "transits": plans, "carry": out_carry}
    (TT.HERE / "results" / "tour_plan.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
