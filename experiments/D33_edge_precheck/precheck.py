"""D33: static pre-check of the D30 candidate edges (ranks 1-4) before any simulation (UNSCORED; kinematics only).

What it does (single process; no mj_step, no seq_tour, no compile_batch):
1. Harvests, from D28's compiled plans (results/compiled: batch, dev, pilot_d10, d22_tour), the arm-A postures the
   compiler actually reached at each A grasp, and the clearances it recorded for every a_receive / b_receive / carry.
2. Runs the D28 compiler's own per-step functions (compile.Compiler: transit, b_receive, carry; read-only import) on
   each new edge from every distinct harvested start posture (IK branch, BRANCH_TOL as compile.py):
     rank 1  handoff B c1:n+x:y+y -> A p97:n-x:y+y   -> Compiler.transit   (A's swept transit, >= 15 mm; self 10 mm)
     rank 2  handoff A p97:n-y:y+z -> B c1:n+x:y+y   -> Compiler.b_receive (B's receive line, D22 criterion >= 0)
     rank 3  reorient A p97:n-x:y+y -> p97:n-y:y+z   -> Compiler.carry     (37-waypoint carry, >= 10 mm, step < 0.5 rad)
     rank 4  reorient A p97:n+y:y+z -> p97:n-y:y+z   -> Compiler.carry
   and, for comparison, excluded edge 6 (reorient A p97:n+y:y+z -> p97:n-x:y+y) from the same postures.
3. Checks that the compiler does NOT make (labelled `extra` in the output):
   - handoff completion: the receiver's final 40 mm approach line (open), both grippers closed, the giver open, the
     giver's 40 mm retreat (A along its axis; B along +x), in the compiler's own scene and classes;
   - the stand. D22's static scene (reach.Scene) has a table plane but no stand. The simulation (D18 two_arm.build)
     has a 33 x 40 mm box under the D/E layers, lowered 30 mm after the start grasp. StandScene below is a copy of
     reach.Scene.__init__ with that box added (dimensions from two_arm.build); robot-stand and cube-stand distances are
     measured along carry paths sampled joint-linearly at TT.STEP_RAD (as the sim's move_A interpolates), with the cube
     rigidly attached to A's gripper. Its standard-class results are checked equal to reach.Scene's.
4. Calibration: the same stand measure on every carry path that the D26/D28 simulations executed (plans referenced by
   the D28 seq_dev tour records, and D26's carry), joined with the recorded robot_stand counts; from the D28 traces
   (gripper-base and core positions, read-only), A's gripper-base deviation from the planned path during C2_carry.

Usage (WSL, repo root): python experiments/D33_edge_precheck/precheck.py --out experiments/D33_edge_precheck/results/precheck.json [--smoke]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import mujoco
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
D26 = REPO / "experiments" / "D26_handoff_pilot"
sys.path.insert(0, str(D28))
import compile as CP  # noqa: E402  (D28 compiler, read-only import)

PL, TT, TP, TN, RC, LY, TU = CP.PL, CP.TT, CP.TP, CP.TN, CP.RC, CP.LY, CP.TU
TA = RC.TA                                         # D18 two_arm (stand constants)
L, HC = CP.L, CP.HC
APPROACH = RC.APPROACH

E1 = ("handoff", "B", "COAX-c1:n+x:y+y", "A", "COAX-p97:n-x:y+y")
E2 = ("handoff", "A", "COAX-p97:n-y:y+z", "B", "COAX-c1:n+x:y+y")
E3 = ("reorient", "A", "COAX-p97:n-x:y+y", "COAX-p97:n-y:y+z")
E4 = ("reorient", "A", "COAX-p97:n+y:y+z", "COAX-p97:n-y:y+z")
EDGE6 = ("reorient", "A", "COAX-p97:n+y:y+z", "COAX-p97:n-x:y+y")
EDGE5 = ("turn", "COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", 3)
COUNTERPARTS = {
    "rank1": {"reverse": ("handoff", "A", "COAX-p97:n-x:y+y", "B", "COAX-c1:n+x:y+y"),
              "same_receive_grasp": ("handoff", "B", "COAX-c1:n+x:y+z", "A", "COAX-p97:n-x:y+y")},
    "rank2": {"reverse": ("handoff", "B", "COAX-c1:n+x:y+y", "A", "COAX-p97:n-y:y+z"),
              "mirror": ("handoff", "A", "COAX-p97:n+y:y+z", "B", "COAX-c1:n+x:y+y")},
    "rank3": {"reverse": ("reorient", "A", "COAX-p97:n-y:y+z", "COAX-p97:n-x:y+y")},
    "rank4": {"same_start_excluded_edge6": EDGE6,
              "reverse": ("reorient", "A", "COAX-p97:n-y:y+z", "COAX-p97:n+y:y+z")},
}


def jsonable(v):
    if isinstance(v, np.ndarray):
        return v.tolist()
    if isinstance(v, (np.floating, np.integer, np.bool_)):
        return v.item()
    if isinstance(v, dict):
        return {str(k): jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [jsonable(x) for x in v]
    return v


def edge_t(e):
    return tuple(int(x) if isinstance(x, str) and x.isdigit() else x for x in e)


def vm_hwm_mb():
    for line in open("/proc/self/status"):
        if line.startswith("VmHWM"):
            return int(line.split()[1]) / 1024.0
    return None


# ------------------------------------------------------------------ the stand (sim geometry) in D22's static scene ---
def stand_box(G):
    """two_arm.build (D18, lines 338-352): box under D and E, x from 2.5 mm inside the D face to 2.5 mm before the
    E/U boundary, 40 mm wide, from z = 10 mm to 0.1 mm below the cube's lower face; lowered STAND_DROP after the
    start grasp (slide servo kp 20000, gravcomp) and kept there for the whole tour."""
    C, half, pitch = G["C"], G["half"], G["pitch"]
    x0, x1 = C[0] - half + 0.0025, C[0] + 0.5 * pitch - 0.0025
    top = C[2] - half - TA.STAND_GAP
    hz = (top - 0.010) / 2
    pos = np.array([(x0 + x1) / 2, 0.0, top - hz - TA.STAND_DROP])
    size = np.array([(x1 - x0) / 2, 0.020, hz])
    return pos, size


class StandScene(RC.Scene):
    """reach.Scene with one extra static box, the simulation's stand (dropped). __init__ is a copy of
    reach.Scene.__init__ (D22 reach.py, unchanged there) plus the stand geom; check() is inherited unchanged and
    ignores the stand (its owner is the geom name 'stand'); stand distances are read by stand_dist()."""

    def __init__(self, G: dict, tipA: str, tipB: str):
        self.G = G
        half, pitch, gap = G["half"], G["pitch"], G["gap"]
        rp = LY.robot_path()
        H = RC.H
        parent = H.robot_spec(rp, tip_half=RC.TIP[tipA]["half"], tag=tipA)
        bsp = H.robot_spec(rp, tip_half=RC.TIP[tipB]["half"], tag=tipB)
        RC.TA.add_ft_sensor(bsp)
        for sp in (parent, bsp):
            for key in list(sp.keys):
                sp.delete(key)
            for side in ("left", "right"):
                for g in sp.body(f"{side}_finger").geoms:
                    if g.type == mujoco.mjtGeom.mjGEOM_MESH:
                        g.contype, g.conaffinity = 1, 1
        fr = parent.worldbody.add_frame(pos=[G["L"], 0, 0], quat=[0, 0, 0, 1.0])
        fr.attach_body(bsp.body("link_base"), "B_", "")
        tbl = parent.worldbody.add_geom()
        tbl.name, tbl.type, tbl.size, tbl.pos = "table", mujoco.mjtGeom.mjGEOM_PLANE, [3, 3, 0.01], [G["L"] / 2, 0, 0]
        spos, ssize = stand_box(G)                                        # ---- the only addition ----
        sg = parent.worldbody.add_geom()
        sg.name, sg.type, sg.size, sg.pos = "stand", mujoco.mjtGeom.mjGEOM_BOX, ssize.tolist(), spos.tolist()
        lt = pitch - gap
        for nm, size in (("cube_full", [half, half, half]), ("cube_held", [half, half, (2 * half - pitch) / 2]),
                         ("cube_layer", [half, half, lt / 2])):
            b = parent.worldbody.add_body(name=nm, pos=self.FAR.tolist(), mocap=True)
            g = b.add_geom()
            g.name, g.type, g.size = nm, mujoco.mjtGeom.mjGEOM_BOX, size
        for b in ("link_base", "B_link_base"):
            ex = parent.add_exclude()
            ex.bodyname1, ex.bodyname2 = "world", b
        m = parent.compile()
        m.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_GRAVITY
        coll = (m.geom_contype != 0) | (m.geom_conaffinity != 0)
        m.geom_margin[coll] = RC.MARGIN
        m.geom_gap[:] = 0.0
        self.m, self.d = m, mujoco.MjData(m)
        self.tips = {"A": tipA, "B": tipB}
        rid = {"A": m.body("link_base").id, "B": m.body("B_link_base").id}
        self.owner = np.array([("A" if m.body_rootid[m.geom_bodyid[g]] == rid["A"] else
                                "B" if m.body_rootid[m.geom_bodyid[g]] == rid["B"] else
                                m.geom(g).name) for g in range(m.ngeom)], dtype=object)
        self.pad = np.zeros(m.ngeom, bool)
        for pre in ("", "B_"):
            tag = tipA if pre == "" else tipB
            for s in ("left", "right"):
                self.pad[m.geom(f"{pre}{s}_fingertip_{tag}").id] = True
        self.finger = np.zeros(m.ngeom, bool)
        for pre in ("", "B_"):
            for s in ("left", "right"):
                b = m.body(f"{pre}{s}_finger").id
                self.finger[(m.geom_bodyid == b) & (m.geom_type == mujoco.mjtGeom.mjGEOM_MESH)] = True
        chain = {"link_base": 0, **{f"link{i}": i for i in range(1, 8)}}
        self.link = np.array([chain.get(m.body(m.geom_bodyid[g]).name.removeprefix("B_"), 8) for g in range(m.ngeom)])
        J = lambda pre, js: [m.jnt_qposadr[m.joint(pre + j).id] for j in js]  # noqa: E731
        self.qa = {"A": J("", RC.bm.ARM_JOINTS), "B": J("B_", RC.bm.ARM_JOINTS)}
        self.qg = {"A": J("", RC.bm.GRIPPER_JOINTS), "B": J("B_", RC.bm.GRIPPER_JOINTS)}
        cal = LY.calib()
        self.th_closed, self.th_open = cal["theta_at_calib_width_rad"], cal["theta_open_rad"]
        self.gb = {"A": m.body("xarm_gripper_base_link").id, "B": m.body("B_xarm_gripper_base_link").id}
        self.mocap = {nm: m.body_mocapid[m.body(nm).id] for nm in ("cube_full", "cube_held", "cube_layer")}
        self.stand = m.geom("stand").id
        self.cube_full = m.geom("cube_full").id
        self.stand_pos, self.stand_size = spos, ssize

    def stand_dist(self):
        """After check(): min distance (m) between the stand and each arm's geoms within the 60 mm margin; also
        without the conservative finger-mesh hulls (the simulation's finger meshes are visual-only); cube-stand by
        mj_geomDistance."""
        m, d = self.m, self.d
        out = {"A": RC.MARGIN, "B": RC.MARGIN, "A_no_hull": RC.MARGIN, "B_no_hull": RC.MARGIN,
               "nearest_body": None, "nearest_body_no_hull": None}
        best = best_nh = RC.MARGIN
        for i in range(d.ncon):
            c = d.contact[i]
            g1, g2 = int(c.geom1), int(c.geom2)
            if self.stand not in (g1, g2):
                continue
            g = g2 if g1 == self.stand else g1
            arm = self.owner[g]
            if arm not in ("A", "B"):
                continue
            dist = float(c.dist)
            out[arm] = min(out[arm], dist)
            bname = ("B_" if arm == "B" else "") + m.body(m.geom_bodyid[g]).name.removeprefix("B_")
            if not self.finger[g]:
                out[arm + "_no_hull"] = min(out[arm + "_no_hull"], dist)
                if dist < best_nh:
                    best_nh, out["nearest_body_no_hull"] = dist, bname
            if dist < best:
                best, out["nearest_body"] = dist, bname
        ft = np.zeros(6)
        out["cube"] = float(mujoco.mj_geomDistance(m, d, self.cube_full, self.stand, 0.2, ft))
        return out


# ------------------------------------------------------------------------------------------- harvesting ----------
def distinct(qs, tol=CP.BRANCH_TOL):
    """[(q, count, sources)] with one representative per IK branch (max |dq| <= tol), most frequent first."""
    reps = []
    for q, src in qs:
        q = np.asarray(q, float)
        for r in reps:
            if np.max(np.abs(r["q"] - q)) <= tol:
                r["n"] += 1
                if len(r["src"]) < 4:
                    r["src"].append(src)
                break
        else:
            reps.append({"q": q, "n": 1, "src": [src]})
    reps.sort(key=lambda r: -r["n"])
    return reps


def plan_files():
    fs = sorted(glob.glob(str(D28 / "results" / "compiled" / "batch" / "*.json")))
    fs += sorted(glob.glob(str(D28 / "results" / "compiled" / "dev" / "*.json")))
    fs += sorted(glob.glob(str(D28 / "results" / "compiled" / "pilot_d10" / "*.json")))
    fs += [str(D28 / "results" / "compiled" / "d22_tour.json")]
    return fs


def walk_plan(r, qA0):
    """(step, op, A's posture and grasp BEFORE the op) for every op with a chosen plan."""
    qA, gidA = np.array(qA0), "COAX-p97:n-x:y+y"              # G2 start: A holds at n-x:y+y in G2's posture
    for st, op in zip(r.get("steps", []), r.get("ops", [])):
        pl = op["plan"]
        yield st, op, qA.copy(), gidA
        if op["op"] == "a_receive":
            if not pl.get("chosen"):
                return
            qA, gidA = np.array(pl["chosen"]["q_grasp"]), op["A_gid"]
        elif op["op"] == "carry":
            if not pl.get("chosen"):
                return
            qA, gidA = np.array(pl["chosen"]["q_end"]), op["A_gid"]
        elif op["op"] == "turn" and not pl.get("chosen"):
            return
        elif op["op"] == "b_receive" and not pl.get("ok"):
            return


def harvest(qA0):
    post = defaultdict(list)            # A gid -> [(q, src)]
    b_recv_start = defaultdict(list)    # B gid A hands to -> [(q, src)] (A's posture when B receives)
    rec = {"a_receive": defaultdict(list), "b_receive": defaultdict(list), "carry": defaultdict(list)}
    carries = []
    nfiles = 0
    for f in plan_files():
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        nfiles += 1
        tag = Path(f).parent.name + "/" + Path(f).stem
        for i, (st, op, qA, gidA) in enumerate(walk_plan(r, qA0)):
            src = f"{tag}#{i}"
            post[gidA].append((qA, src))
            e = edge_t(st["edge"])
            pl = op["plan"]
            if op["op"] == "b_receive" and pl.get("ok"):
                b_recv_start[op["B_gid"]].append((qA, src))
                lm = pl["line_min"]
                rec["b_receive"][e].append({"src": src, "min_m": min(min(v.values()) for v in lm.values()),
                                            "worst": min(((k, c, v) for k, d_ in lm.items() for c, v in d_.items()),
                                                         key=lambda t: t[2])[:2],
                                            "arm_arm_m": {k: d_["arm_arm"] for k, d_ in lm.items()}})
            elif op["op"] == "a_receive" and pl.get("chosen"):
                ch = pl["chosen"]
                rec["a_receive"][e].append({"src": src, "score_m": ch["score_m"], "clear_m": ch["clear_m"],
                                            "path": ch["path"], "near": ch.get("near", False),
                                            "per_class_min": ch["per_class_min"], "chosen": ch})
            elif op["op"] == "carry" and pl.get("chosen"):
                ch = pl["chosen"]
                rec["carry"][e].append({"src": src, "clear_m": ch["clear_m"], "worst_class": ch["worst_class"],
                                        "max_step_rad": ch["max_step_rad"], "angle_deg": ch["angle_deg"]})
                carries.append({"edge": e, "src": src, "file": f, "op_index": i, "q0": qA,
                                "waypoints": np.array(ch["waypoints"])})
    for k in post:
        post[k].append((np.array(qA0), "G2")) if k == "COAX-p97:n-x:y+y" else None
    return post, b_recv_start, rec, carries, nfiles


# --------------------------------------------------------------------------------------------- checks -------------
def blocking_min(res):
    k = min(TT.BLOCKING, key=lambda c: res[c])
    return {"min_m": float(res[k]), "class": k, "per_class": {c: float(res[c]) for c in TT.BLOCKING}}


def b_world_pose(Cm, q):
    pb, Rb = TT.fk(Cm.mB, Cm.dB, q)
    Y = TA.YAW180
    return Y @ pb + np.array([L, 0, 0]), Y @ Rb


def a_receive_completion(Cm, ch, b_gid):
    """extra: A's final 40 mm approach (open) with B holding, both closed, B open, B's 40 mm retreat along +x."""
    qg, qa = np.array(ch["q_grasp"]), np.array(ch["q_app"])
    pg, Rg = np.array(ch["p_grasp"]), np.array(ch["R_grasp"])
    line = Cm.a_line(qa, pg - APPROACH * Rg[:, 2], Rg, pg)
    out = {}
    for k, dep in TT.DEPTHS.items():
        qB = Cm.b_conf(b_gid, dep)["q"]
        o = {}
        o["A_approach_line"] = None if line is None else blocking_min(Cm.sweep_A(line, qB))
        sc = Cm.sc
        sc.set_cube("full")
        sc.set_arm("A", qg, "closed")
        sc.set_arm("B", qB, "closed")
        o["both_closed"] = blocking_min(sc.check({"A": "grasp", "B": "grasp"}))
        sc.set_arm("B", qB, "open")
        o["B_open"] = blocking_min(sc.check({"A": "grasp", "B": "free"}))
        pw, Rw = b_world_pose(Cm, qB)
        bl = Cm.b_line(qB, pw, Rw, pw + APPROACH * np.array([1.0, 0, 0]))
        o["B_retreat"] = None if bl is None else blocking_min(Cm.sweep_B(bl, qg))
        out[k] = o
    return out


def b_receive_completion(Cm, qA, b_gid):
    """extra: both closed at the handoff pose, A open, A's 40 mm retreat along its axis (B holding)."""
    p0, R0 = TT.fk(Cm.mA, Cm.dA, qA)
    line = Cm.a_line(qA, p0, R0, p0 - APPROACH * R0[:, 2])
    out = {}
    for k, dep in TT.DEPTHS.items():
        qB = Cm.b_conf(b_gid, dep)["q"]
        sc = Cm.sc
        sc.set_cube("full")
        sc.set_arm("A", qA, "closed")
        sc.set_arm("B", qB, "closed")
        o = {"both_closed": blocking_min(sc.check({"A": "grasp", "B": "grasp"}))}
        sc.set_arm("A", qA, "open")
        o["A_open"] = blocking_min(sc.check({"A": "free", "B": "grasp"}))
        o["A_retreat"] = None if line is None else blocking_min(Cm.sweep_A(line, qB))
        out[k] = o
    return out


def min_over(d, key="min_m"):
    """min of every nested {'min_m': ...} in d."""
    vals = []

    def rec(x):
        if isinstance(x, dict):
            if key in x and isinstance(x[key], float):
                vals.append(x[key])
            for v in x.values():
                rec(v)
    rec(d)
    return min(vals) if vals else None


def Qc_of(Cm, gfrom, gto, graph_Qc):
    R0, R1 = Cm.grasps[gfrom]["R"], Cm.grasps[gto]["R"]
    Q = R1 @ R0.T
    gq = graph_Qc.get((gfrom, gto))
    return Q, (None if gq is None else [bool(np.allclose(Q, x)) for x in gq])


def graph_rotations():
    """Cube rotation Qc of every A reorient world edge in the D22 coax graph (rots[oj] rots[oi]^T)."""
    B, G, _ = PL.load("coax")
    out = defaultdict(list)
    for (arm, ck), ojs in B["valid"].items():
        if arm != "A":
            continue
        for oi in ojs:
            for oj in ojs:
                if oi == oj:
                    continue
                e = (B["lut"][oi][ck], B["lut"][oj][ck])
                Q = np.array(B["rots"][oj]) @ np.array(B["rots"][oi]).T
                if not any(np.allclose(Q, x) for x in out[e]):
                    out[e].append(Q)
    return out


def carry_paths(Cm, q0, Qc):
    """The compiler's carry IK paths (compile.Compiler.carry, same loop), every sense, with waypoints."""
    mA, dA, C = Cm.mA, Cm.dA, Cm.G["C"]
    p0, Rq0 = TT.fk(mA, dA, q0)
    rv = Rotation.from_matrix(Qc).as_rotvec()
    half = abs(np.linalg.norm(rv) - np.pi) < 1e-6
    res = []
    for sense, rvs in enumerate([rv, -rv] if half else [rv]):
        qs, q, ok = [q0], q0, True
        for s_ in np.linspace(0, 1, 37)[1:]:
            Qs = Rotation.from_rotvec(s_ * rvs).as_matrix()
            q = TT.ik1(mA, dA, C + Qs @ (p0 - C), Qs @ Rq0, [q])
            if q is None:
                ok = False
                break
            qs.append(q)
        res.append({"sense": sense, "axis": (rvs / np.linalg.norm(rvs)).round(3).tolist(),
                     "angle_deg": float(np.degrees(np.linalg.norm(rvs))), "ik": ok,
                     "waypoints": np.array(qs) if ok else None})
    return res


def stand_sweep(Cm, S, wps, depths=("c1", "straddle")):
    """Fine (STEP_RAD) joint-linear sampling of a carry path; cube rigidly attached to A's gripper; B parked as the
    compiler's b_away. Returns robot-stand / cube-stand minima and the standard classes at fine sampling."""
    mA, dA = Cm.mA, Cm.dA
    C = Cm.G["C"]
    p0, R0 = TT.fk(mA, dA, wps[0])
    out = {}
    for k in depths:
        qb, _ = Cm.b_away(TT.DEPTHS[k])
        S.set_cube("full")
        S.set_arm("B", qb, "open")
        st = {"A": RC.MARGIN, "B": RC.MARGIN, "A_no_hull": RC.MARGIN, "B_no_hull": RC.MARGIN, "cube": 1.0}
        nearest, at, nearest_nh, at_nh = None, None, None, None
        std = {c: RC.MARGIN for c in TT.CLASSES}
        n_samples = 0
        for j, (a, b) in enumerate(zip(wps[:-1], wps[1:])):
            n = max(2, int(np.ceil(np.max(np.abs(b - a)) / TT.STEP_RAD)) + 1)
            for s in np.linspace(0, 1, n):
                q = a + s * (b - a)
                p, R = TT.fk(mA, dA, q)
                Q = R @ R0.T
                S.d.mocap_pos[S.mocap["cube_full"]] = p + Q @ (C - p0)
                S.d.mocap_quat[S.mocap["cube_full"]] = RC.quat_of(Q)
                S.set_arm("A", q, "closed")
                r = S.check({"A": "grasp", "B": "free"})
                for c in TT.CLASSES:
                    std[c] = min(std[c], r[c])
                sd = S.stand_dist()
                if sd["A"] < st["A"]:
                    nearest, at = sd["nearest_body"], round((j + s) / (len(wps) - 1), 3)
                if sd["A_no_hull"] < st["A_no_hull"]:
                    nearest_nh, at_nh = sd["nearest_body_no_hull"], round((j + s) / (len(wps) - 1), 3)
                for kk in st:
                    st[kk] = min(st[kk], sd[kk])
                n_samples += 1
        out[k] = {"robot_stand_A_m": st["A"], "robot_stand_B_m": st["B"], "robot_stand_A_no_hull_m": st["A_no_hull"],
                  "cube_stand_m": st["cube"], "nearest_A_body": nearest, "at_fraction": at,
                  "nearest_A_body_no_hull": nearest_nh, "at_fraction_no_hull": at_nh,
                  "fine_blocking": blocking_min(std), "samples": n_samples}
    S.set_cube("full")
    return out


def stand_summary(ss):
    return {"robot_stand_A_m": min(v["robot_stand_A_m"] for v in ss.values()),
            "robot_stand_A_no_hull_m": min(v["robot_stand_A_no_hull_m"] for v in ss.values()),
            "robot_stand_B_m": min(v["robot_stand_B_m"] for v in ss.values()),
            "cube_stand_m": min(v["cube_stand_m"] for v in ss.values()),
            "nearest_A_body": ss["c1"]["nearest_A_body"], "at_fraction": ss["c1"]["at_fraction"],
            "nearest_A_body_no_hull": ss["c1"]["nearest_A_body_no_hull"],
            "at_fraction_no_hull": ss["c1"]["at_fraction_no_hull"],
            "fine_blocking_min_m": min(v["fine_blocking"]["min_m"] for v in ss.values()),
            "fine_blocking_class": min(ss.values(), key=lambda v: v["fine_blocking"]["min_m"])["fine_blocking"]["class"]}


def carry_check(Cm, S, q0, gfrom, gto, Qc):
    """Compiler.carry (the compile criterion) + every sense's path with stand and fine-sampled clearances."""
    r = Cm.carry(q0, gfrom, gto, Qc)
    alts = r.pop("alts", [])
    ch = r["chosen"]
    out = {"compile_ok": ch is not None, "fail": r["fail"], "n_branches": len(alts),
           "candidates": r.get("candidates"),
           "chosen": None if ch is None else {k: ch[k] for k in ("gid", "sense", "angle_deg", "clear_m", "worst_class",
                                                                 "per_class", "max_step_rad", "margin_end_deg")},
           "q_end": None if ch is None else ch["q_end"], "senses": []}
    for p in carry_paths(Cm, q0, Qc):
        e = {k: p[k] for k in ("sense", "axis", "angle_deg", "ik")}
        if p["ik"]:
            wps = p["waypoints"]
            e["max_step_rad"] = float(np.max(np.abs(np.diff(wps, axis=0))))
            e["is_chosen"] = bool(ch is not None and len(ch["waypoints"]) == len(wps)
                                  and np.max(np.abs(np.array(ch["waypoints"]) - wps)) < 1e-9)
            e["stand"] = stand_summary(stand_sweep(Cm, S, wps))
        out["senses"].append(e)
    return out


def downstream(Cm, S, qA, gid, edges, gQ):
    """Branch continuity (the compiler's next-step checks): every edge in `edges` (allowed set + ranks 1-4) that A can
    take from grasp `gid`, run from posture qA with the compiler's own step functions (turn_x / turn_y / b_receive /
    carry; transit is not needed: no A-holding handoff to A exists)."""
    out = []
    for e in sorted(edges, key=str):
        if e[0] == "turn" and e[1] == gid:
            side = e[2].split(":n")[1][:2]                     # the turner's entry face direction, e.g. "+y"
            r = Cm.turn_x(qA, e[2], e[3]) if side == "+x" else Cm.turn_y(qA, side, e[2], e[3])
            ok = r["chosen"] is not None
            tc = r.get("turn_check") or {}
            out.append({"edge": list(map(str, e)), "ok": ok, "fail": r["fail"],
                        "sweep_min_m": min(tc["sweep_min_clear_m"].values()) if tc else None,
                        "path_score_m": (r["chosen"] or {}).get("score_m") if side != "+x" else None})
        elif e[0] == "handoff" and e[1] == "A" and e[2] == gid:
            r = Cm.b_receive(qA, e[4])
            out.append({"edge": list(map(str, e)), "ok": bool(r["ok"]), "fail": r["fail"],
                        "line_min_m": None if not r.get("line_min") else min(min(v.values()) for v in r["line_min"].values())})
        elif e[0] == "reorient" and e[1] == "A" and e[2] == gid:
            Qc, _ = Qc_of(Cm, e[2], e[3], gQ)
            c = carry_check(Cm, S, qA, e[2], e[3], Qc)
            chs = [s_ for s_ in c["senses"] if s_.get("is_chosen")]
            # tolerance-relaxed reading (compile.carry's end-grasp test is np.allclose(atol=1e-6) on rotation matrices;
            # an IK residual of ~1e-6 fails it): the same IK paths, accepted as compile.carry would (max step < 0.5 rad,
            # clearance >= CARRY_MIN_CLEAR, here at fine sampling), best sense by clearance
            ok_s = sorted([s_ for s_ in c["senses"] if s_["ik"] and s_["max_step_rad"] < 0.5
                           and s_["stand"]["fine_blocking_min_m"] >= TP.CARRY_MIN_CLEAR],
                          key=lambda s_: -s_["stand"]["fine_blocking_min_m"])
            best = chs[0] if chs else (ok_s[0] if ok_s else None)
            out.append({"edge": list(map(str, e)), "ok": c["compile_ok"], "fail": c["fail"],
                        "relaxed_ok": bool(ok_s), "clear_m": c["chosen"] and c["chosen"]["clear_m"],
                        "fine_blocking_min_m": best and best["stand"]["fine_blocking_min_m"],
                        "robot_stand_A_m": best and best["stand"]["robot_stand_A_m"],
                        "robot_stand_A_no_hull_m": best and best["stand"]["robot_stand_A_no_hull_m"]})
    return out


# ----------------------------------------------------------------------------- simulation records (read-only) ------
def sim_carry_records(Cm, S, fk_cache, limit=None):
    """Every C2_carry phase in the D28 seq_dev tour records: edge, hold, robot_stand count, the static stand
    clearance of the executed planned path, and (traces) A's gripper-base deviation from the planned path and the core
    offset from C during the carry."""
    rows = []
    C = Cm.G["C"]
    for f in sorted(glob.glob(str(D28 / "seq_dev" / "**" / "tour_*.json"), recursive=True))[:limit]:
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        if not isinstance(r, dict) or not r.get("plan"):
            continue
        plan = json.loads((D28 / r["plan"]).read_text(encoding="utf-8"))
        cops = [(i, st, op) for i, (st, op) in enumerate(zip(plan["steps"], plan["ops"])) if op["op"] == "carry"]
        tr_f = Path(f).with_name(Path(f).name.replace("tour_", "trace_").replace(".json", ".npz"))
        tr = names = None
        if tr_f.exists():
            z = np.load(tr_f, allow_pickle=False)
            tr, names = z["tr"], [str(x) for x in z["phases"]]
        for k, (i, st, op) in enumerate(cops):
            name = "C2_carry" if k == 0 else f"C2_carry#{k + 1}"
            ph = r.get("phases", {}).get(name)
            if ph is None:
                continue
            wps = np.array(op["plan"]["chosen"]["waypoints"])
            key = (op["plan"]["chosen"]["q_end"][0], wps.shape[0], float(np.round(wps.sum(), 6)))
            if key not in fk_cache:
                fk_cache[key] = {"stand": stand_summary(stand_sweep(Cm, S, wps)), "poly": dense_fk(Cm, wps)}
            row = {"record": str(Path(f).relative_to(D28)), "seed": r.get("seed"), "hold": r.get("hold"),
                   "plan": r["plan"], "op_index": i, "phase": name, "edge": list(map(str, st["edge"])),
                   "robot_stand": ph.get("robot_stand"), "cube_stand": ph.get("cube_stand"),
                   "arm_arm": ph.get("arm_arm"), "robot_table": ph.get("robot_table"),
                   "static_stand": fk_cache[key]["stand"]}
            if tr is not None and name in names:
                rows_ = tr[:, 1].astype(int) == names.index(name)
                if rows_.any():
                    pA = tr[rows_, -9:-6] / 1e3
                    core = tr[rows_, -3:] / 1e3
                    poly = fk_cache[key]["poly"]
                    dev = cKDTree(poly).query(pA)[0]
                    row["trace"] = {"samples": int(rows_.sum()), "gripper_dev_from_plan_max_mm": float(dev.max() * 1e3),
                                    "gripper_dev_p95_mm": float(np.percentile(dev, 95) * 1e3),
                                    "core_offset_from_C_max_mm": float(np.max(np.linalg.norm(core - C, axis=1)) * 1e3),
                                    "gripper_z_min_mm": float(pA[:, 2].min() * 1e3)}
            rows.append(row)
    return rows


def dense_fk(Cm, wps, step=0.002):
    pts = []
    for a, b in zip(wps[:-1], wps[1:]):
        n = max(2, int(np.ceil(np.max(np.abs(b - a)) / step)) + 1)
        for s in np.linspace(0, 1, n):
            pts.append(TT.fk(Cm.mA, Cm.dA, a + s * (b - a))[0])
    return np.array(pts)


# ------------------------------------------------------------------------------------------------------ main -------
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--smoke", action="store_true", help="one start posture per edge, no calibration")
    ap.add_argument("--max-starts", type=int, default=8, help="most frequent IK branches per edge")
    a = ap.parse_args()
    t0 = time.perf_counter()
    T = {}
    Cm = CP.Compiler()
    S = StandScene(Cm.G, "p97", "c1")
    S.set_cube("full")
    T["init_s"] = time.perf_counter() - t0
    out = {"meta": {"note": "D33 static pre-check; kinematics only (mj_kinematics / mj_collision / mj_geomDistance); "
                            "no mj_step; UNSCORED", "argv": sys.argv, "mujoco": mujoco.__version__,
                    "margin_m": RC.MARGIN, "step_rad": TT.STEP_RAD, "branch_tol_rad": CP.BRANCH_TOL,
                    "thresholds": {"transit_min_clear_m": TT.MIN_CLEAR, "self_credit_m": TP.SELF_CREDIT,
                                   "carry_min_clear_m": TP.CARRY_MIN_CLEAR, "pose_clear_m": CP.POSE_CLEAR,
                                   "carry_max_step_rad": 0.5},
                    "stand_box": {"pos_m": S.stand_pos.tolist(), "half_size_m": S.stand_size.tolist(),
                                  "top_z_m": float(S.stand_pos[2] + S.stand_size[2]),
                                  "cube_bottom_z_m": float(Cm.G["C"][2] - Cm.G["half"]),
                                  "STAND_DROP": TA.STAND_DROP, "STAND_GAP": TA.STAND_GAP}}}
    half_ly = LY.targets(L, HC)[1]
    assert abs(half_ly - Cm.G["half"]) < 1e-12, (half_ly, Cm.G["half"])

    # allowed set (P-184 (1)) and edge membership
    RUN = PL.run_edges()
    cov = json.loads((D28 / "results" / "coverage_coax_L6.json").read_text(encoding="utf-8"))
    greedy = [edge_t(e) for e, _ in cov["greedy_order"][:8]]
    allowed = RUN | {e for i, e in enumerate(greedy) if i not in (4, 5)}
    assert greedy[5] == EDGE6 and greedy[4] == EDGE5, greedy
    out["meta"]["edges"] = {}
    for nm, e in (("rank1", E1), ("rank2", E2), ("rank3", E3), ("rank4", E4), ("edge6", EDGE6)):
        out["meta"]["edges"][nm] = {"edge": list(map(str, e)), "in_run": e in RUN, "in_allowed": e in allowed}
    for nm, d_ in COUNTERPARTS.items():
        for k, e in d_.items():
            out["meta"]["edges"][f"{nm}.{k}"] = {"edge": list(map(str, e)), "in_run": e in RUN,
                                                 "in_allowed": e in allowed}

    # D22 handoff records (reach.json, FIXED) for the handoff edges and their counterparts
    reach = json.loads((REPO / "experiments" / "D22_face_reach" / "results" / "reach.json").read_text(encoding="utf-8"))
    d22 = {}
    for e in (E1, E2, COUNTERPARTS["rank1"]["reverse"], COUNTERPARTS["rank1"]["same_receive_grasp"],
              COUNTERPARTS["rank2"]["reverse"], COUNTERPARTS["rank2"]["mirror"]):
        hs = [h for h in reach["handoffs"] if h["scenario"] == "FIXED" and h["holder"] == e[1]
              and h["hold_grasp"] == e[2] and h["receiver"] == e[3] and h["recv_grasp"] == e[4]]
        d22[" ".join(e[1:])] = [{k: h.get(k) for k in ("ok", "fail", "approach_clear_mm", "grasp_clear_mm",
                                                         "margin_holder_deg", "margin_recv_deg")} for h in hs]
    del reach
    out["d22_handoff_records"] = d22

    # harvest postures and recorded clearances from the compiled plans
    qA0 = np.array(Cm.sol["A"]["q"])
    post, b_recv_start, rec, carries, nfiles = harvest(qA0)
    out["harvest"] = {"plan_files": nfiles,
                      "postures_per_A_grasp": {g: {"uses": len(v), "branches": len(distinct(v))} for g, v in post.items()},
                      "carry_paths": len(carries)}

    def rec_summary(kind, e):
        xs = rec[kind].get(e, [])
        if not xs:
            return {"n": 0}
        if kind == "a_receive":
            sc_ = [x["score_m"] for x in xs]
            cls = defaultdict(list)
            for x in xs:
                for c, v in x["per_class_min"].items():
                    cls[c].append(v)
            return {"n": len(xs), "score_min_m": min(sc_), "score_median_m": float(np.median(sc_)),
                    "near_used": sum(x["near"] for x in xs),
                    "per_class_min_m": {c: min(v) for c, v in cls.items()}}
        if kind == "b_receive":
            m_ = [x["min_m"] for x in xs]
            return {"n": len(xs), "min_m": min(m_), "median_m": float(np.median(m_)),
                    "worst": min(xs, key=lambda x: x["min_m"])["worst"],
                    "arm_arm_min_m": min(min(x["arm_arm_m"].values()) for x in xs)}
        c_ = [x["clear_m"] for x in xs]
        return {"n": len(xs), "clear_min_m": min(c_), "clear_median_m": float(np.median(c_)),
                "worst_classes": sorted({x["worst_class"] for x in xs}),
                "max_step_rad_max": max(x["max_step_rad"] for x in xs)}

    out["recorded"] = {kind: {" ".join(map(str, e[1:])): rec_summary(kind, e) for e in rec[kind]}
                       for kind in rec}
    allowed_recorded = {kind: {" ".join(map(str, e[1:])): rec_summary(kind, e) for e in rec[kind] if e in allowed}
                        for kind in rec}
    out["recorded_allowed_minima"] = {
        "a_receive_score_min_m": min(v["score_min_m"] for v in allowed_recorded["a_receive"].values()),
        "b_receive_min_m": min(v["min_m"] for v in allowed_recorded["b_receive"].values()),
        "b_receive_arm_arm_min_m": min(v["arm_arm_min_m"] for v in allowed_recorded["b_receive"].values()),
        "carry_clear_min_m": min(v["clear_min_m"] for v in allowed_recorded["carry"].values()
                                 if v["n"]),
    }
    T["harvest_s"] = time.perf_counter() - t0
    print("harvest", json.dumps(out["harvest"]), f"{T['harvest_s']:.0f} s", flush=True)

    nst = 1 if a.smoke else a.max_starts

    # ---- rank 1: B c1:n+x:y+y -> A p97:n-x:y+y (Compiler.transit) -----------------------------------------------
    starts1 = distinct(b_recv_start["COAX-c1:n+x:y+y"] + post["COAX-p97:n-y:y+z"])
    r1 = []
    for s in starts1[:nst]:
        t = time.perf_counter()
        r = Cm.transit(s["q"], E1[4], E1[2])
        alts = r.pop("alts", [])
        ch = r["chosen"]
        e = {"start_q": s["q"], "start_uses": s["n"], "start_src": s["src"], "compile_ok": ch is not None,
             "fail": r["fail"], "n_candidates": r["n_candidates"], "n_passing_branches": len(alts), "top5": r["top5"]}
        if ch is not None:
            e["chosen"] = {k: ch[k] for k in ("gid", "path", "near", "margin_deg", "clear_m", "score_m",
                                              "per_class_min", "worst_class")}
            e["end_q"] = ch["q_grasp"]
            known = distinct(post["COAX-p97:n-x:y+y"])
            e["end_matches_known_branch"] = bool(any(np.max(np.abs(np.array(ch["q_grasp"]) - k["q"])) <= CP.BRANCH_TOL
                                                     for k in known))
            e["completion_extra"] = a_receive_completion(Cm, ch, E1[2])
        e["runtime_s"] = time.perf_counter() - t
        r1.append(e)
        print("rank1", s["n"], e["compile_ok"], e.get("chosen", {}).get("score_m"), f"{e['runtime_s']:.0f} s", flush=True)
    # counterpart completions (recorded chosen transits of run edges into A grasps from B)
    cpl = {}
    for ce in (COUNTERPARTS["rank1"]["same_receive_grasp"], COUNTERPARTS["rank2"]["reverse"],
               ("handoff", "B", "COAX-c1:n+x:y+y", "A", "COAX-p97:n+y:y+z")):
        xs = rec["a_receive"].get(ce, [])
        reps = distinct([(x["chosen"]["q_grasp"], x["src"]) for x in xs])[: (1 if a.smoke else 3)]
        cpl[" ".join(ce[1:])] = []
        for rp in reps:
            x = next(x for x in xs if np.max(np.abs(np.array(x["chosen"]["q_grasp"]) - rp["q"])) <= CP.BRANCH_TOL)
            comp = a_receive_completion(Cm, x["chosen"], ce[2])
            cpl[" ".join(ce[1:])].append({"uses": rp["n"], "min_m": min_over(comp), "completion": comp})
    out["rank1"] = {"edge": list(E1), "starts_total_branches": len(starts1), "starts_checked": len(r1), "results": r1,
                    "counterpart_recorded": {k: rec_summary("a_receive", e) for k, e in COUNTERPARTS["rank1"].items()
                                             if k == "same_receive_grasp"},
                    "counterpart_recorded_reverse_b_receive": rec_summary("b_receive", COUNTERPARTS["rank1"]["reverse"]),
                    "a_receive_completion_run_edges": cpl}
    T["rank1_s"] = time.perf_counter() - t0

    # ---- rank 2: A p97:n-y:y+z -> B c1:n+x:y+y (Compiler.b_receive) ---------------------------------------------
    def b_recv_block(a_gid, b_gid, n):
        res = []
        for s in distinct(post[a_gid])[:n]:
            r = Cm.b_receive(s["q"], b_gid)
            res.append({"start_q": s["q"], "start_uses": s["n"], "start_src": s["src"], "compile_ok": bool(r["ok"]),
                        "fail": r["fail"], "line_min": r.get("line_min"),
                        "line_min_m": None if not r.get("line_min") else min(min(v.values()) for v in r["line_min"].values()),
                        "completion_extra": b_receive_completion(Cm, s["q"], b_gid)})
        return res
    r2 = b_recv_block(E2[2], E2[4], nst)
    for e in r2:
        e["completion_min_m"] = min_over(e["completion_extra"])
    mirror = b_recv_block(COUNTERPARTS["rank2"]["mirror"][2], E2[4], 1 if a.smoke else 3)
    g2h = b_recv_block("COAX-p97:n-x:y+y", E2[4], 1 if a.smoke else 3)
    for e in mirror + g2h:
        e["completion_min_m"] = min_over(e["completion_extra"])
    out["rank2"] = {"edge": list(E2), "starts_total_branches": len(distinct(post[E2[2]])), "results": r2,
                    "recomputed_mirror_run_edge": mirror, "recomputed_G2_run_edge": g2h,
                    "counterpart_recorded": {"mirror": rec_summary("b_receive", COUNTERPARTS["rank2"]["mirror"]),
                                             "G2_start": rec_summary("b_receive", COUNTERPARTS["rank1"]["reverse"]),
                                             "reverse_a_receive": rec_summary("a_receive",
                                                                              COUNTERPARTS["rank2"]["reverse"])}}
    T["rank2_s"] = time.perf_counter() - t0
    print("rank2", [(e["compile_ok"], e["line_min_m"], e["completion_min_m"]) for e in r2], flush=True)

    # ---- ranks 3, 4 and edge 6: carries ----------------------------------------------------------------------------
    gQ = graph_rotations()
    out["carries"] = {}
    for nm, e in (("rank3", E3), ("rank4", E4), ("edge6", EDGE6), ("rank3_reverse_edge3", COUNTERPARTS["rank3"]["reverse"]),
                  ("rank4_reverse", COUNTERPARTS["rank4"]["reverse"])):
        Qc, gq_ok = Qc_of(Cm, e[2], e[3], gQ)
        res = []
        nn = nst if nm in ("rank3", "rank4", "edge6") else (1 if a.smoke else 3)
        for s in distinct(post[e[2]])[:nn]:
            t = time.perf_counter()
            c = carry_check(Cm, S, s["q"], e[2], e[3], Qc)
            c.update({"start_q": s["q"], "start_uses": s["n"], "start_src": s["src"], "runtime_s": time.perf_counter() - t})
            if c["q_end"] is not None:
                c["end_matches_known_branch"] = bool(any(np.max(np.abs(np.array(c["q_end"]) - k["q"])) <= CP.BRANCH_TOL
                                                         for k in distinct(post[e[3]])))
            res.append(c)
            print(nm, s["n"], c["compile_ok"], c["chosen"] and round(c["chosen"]["clear_m"] * 1e3, 1),
                  [(x["sense"], x.get("is_chosen"), x.get("stand") and round(x["stand"]["robot_stand_A_m"] * 1e3, 1))
                   for x in c["senses"]], f"{c['runtime_s']:.0f} s", flush=True)
        out["carries"][nm] = {"edge": list(e), "Qc": Qc, "Qc_matches_graph": gq_ok,
                              "rotation_deg": float(np.degrees(np.linalg.norm(Rotation.from_matrix(Qc).as_rotvec()))),
                              "starts_total_branches": len(distinct(post[e[2]])), "results": res,
                              "recorded": rec_summary("carry", e)}
    T["carries_s"] = time.perf_counter() - t0

    # ---- branch continuity: the compiler's next steps from the new end postures -------------------------------------
    edges_all = allowed | {E1, E2, E3, E4}
    ends = defaultdict(list)
    for e in out["rank1"]["results"]:
        if e.get("end_q") is not None and not e["end_matches_known_branch"]:
            ends[E1[4]].append((e["end_q"], "rank1"))
    for nm in ("rank3", "rank4"):
        for c in out["carries"][nm]["results"]:
            if c["q_end"] is not None:
                ends[out["carries"][nm]["edge"][3]].append((c["q_end"], nm))
    out["downstream"] = []
    for gid, qs in ends.items():
        for s in distinct(qs)[: (1 if a.smoke else 4)]:
            t = time.perf_counter()
            known = bool(any(np.max(np.abs(s["q"] - k["q"])) <= CP.BRANCH_TOL for k in distinct(post[gid])))
            ds = downstream(Cm, S, s["q"], gid, edges_all, gQ)
            out["downstream"].append({"gid": gid, "q": s["q"], "from": sorted(set(s["src"])), "uses": s["n"],
                                      "known_branch": known, "ops": ds, "runtime_s": time.perf_counter() - t})
            print("downstream", gid, s["src"][:2], known, [(x["edge"][0], x["edge"][-1], x["ok"], x["fail"]) for x in ds],
                  f"{time.perf_counter() - t:.0f} s", flush=True)
    T["downstream_s"] = time.perf_counter() - t0

    # ---- calibration: every carry the simulations executed ---------------------------------------------------------
    fk_cache = {}
    out["sim_carries"] = sim_carry_records(Cm, S, fk_cache, limit=2 if a.smoke else None)
    if not a.smoke:
        # D26's carry (run edge n-y:y+z -> n+z:y-y; compiled d22_tour.json reproduces tour_plan.json's carry)
        d22 = json.loads((D28 / "results" / "compiled" / "d22_tour.json").read_text(encoding="utf-8"))
        d26c = [op for op in d22["ops"] if op["op"] == "carry"]
        out["d26_carry_static_stand"] = [stand_summary(stand_sweep(Cm, S, np.array(op["plan"]["chosen"]["waypoints"])))
                                         for op in d26c]
        # every distinct compiled carry path (100-plan batch etc.), by edge
        by_edge = defaultdict(list)
        seen = set()
        for c in carries:
            key = (c["edge"], tuple(np.round(c["waypoints"][-1], 3)), tuple(np.round(c["waypoints"][0], 3)))
            if key in seen:
                continue
            seen.add(key)
            st = stand_summary(stand_sweep(Cm, S, c["waypoints"]))
            by_edge[" ".join(map(str, c["edge"][1:]))].append({"src": c["src"], **st})
        out["compiled_carry_stand_by_edge"] = {
            k: {"distinct_paths": len(v), "robot_stand_A_min_m": min(x["robot_stand_A_m"] for x in v),
                "robot_stand_A_max_m": max(x["robot_stand_A_m"] for x in v),
                "robot_stand_A_no_hull_min_m": min(x["robot_stand_A_no_hull_m"] for x in v),
                "cube_stand_min_m": min(x["cube_stand_m"] for x in v),
                "nearest_bodies": sorted({str(x["nearest_A_body"]) for x in v}), "paths": v}
            for k, v in by_edge.items()}
        T["calibration_s"] = time.perf_counter() - t0

    # ---- equivalence: StandScene.check == reach.Scene.check on sampled configurations -----------------------------
    rng = np.random.default_rng(33)
    diffs = []
    for _ in range(25):
        qa_, qb_ = rng.uniform(-np.pi, np.pi, 7), rng.uniform(-np.pi, np.pi, 7)
        for sc_ in (Cm.sc, S):
            sc_.set_cube("full")
            sc_.set_arm("A", qa_, "closed")
            sc_.set_arm("B", qb_, "open")
        r_a, r_b = Cm.sc.check({"A": "grasp", "B": "free"}), S.check({"A": "grasp", "B": "free"})
        diffs.append(max(abs(r_a[k] - r_b[k]) for k in r_a))
    for c in carries[:3]:
        for q in c["waypoints"][::6]:
            for sc_ in (Cm.sc, S):
                sc_.set_cube("full")
                sc_.set_arm("A", q, "closed")
                sc_.set_arm("B", Cm.b_away(0.014)[0], "open")
            r_a, r_b = Cm.sc.check({"A": "grasp", "B": "free"}), S.check({"A": "grasp", "B": "free"})
            diffs.append(max(abs(r_a[k] - r_b[k]) for k in r_a))
    out["meta"]["standscene_equivalence_max_abs_diff_m"] = float(max(diffs))
    out["meta"]["standscene_equivalence_cases"] = len(diffs)

    T["total_s"] = time.perf_counter() - t0
    out["meta"]["runtime_s"] = T
    out["meta"]["vm_hwm_mb"] = vm_hwm_mb()
    out["meta"]["omp_num_threads"] = os.environ.get("OMP_NUM_THREADS")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(jsonable(out), indent=1), encoding="utf-8")
    print("DONE", f"{T['total_s']:.0f} s", "VmHWM", out["meta"]["vm_hwm_mb"], "MB", flush=True)


if __name__ == "__main__":
    main()
