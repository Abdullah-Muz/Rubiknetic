"""D35 (UNSCORED; kinematics only): static robot-stand / cube-stand clearance of every compiled motion, per edge.

Single process; mj_kinematics / mj_collision / mj_geomDistance only (via D33's StandScene); NO mj_step, no seq_tour,
no compile_batch, no full compile. Reads D28's compiled plans (results/compiled/*/*.json and d22_tour.json) read-only
and imports D33 precheck.py (StandScene, stand_sweep, stand_summary, walk_plan, edge_t) and D28 compile.Compiler
read-only.

For every op the compiler produced with a chosen plan, the motion is re-sampled joint-linearly at TT.STEP_RAD
(0.01 rad; as the sim interpolates) in D33's StandScene (D22 static scene + the simulation's dropped stand box):
  carry      (reorient A): A closed with the cube rigidly attached along the 37 waypoints; B at b_away
             (both depths)            -> D33 stand_sweep, unchanged
  a_receive  (handoff B->A): B holds (closed, cube at C, both depths); A open: retreat q_start -> q_retreat,
             transit waypoints (retreat-back line, [over], inner line) -> q_app, approach q_app -> q_grasp
  b_receive  (handoff A->B): A closed at its hold posture with the cube at C; B open along the compiler's
             [q_pre, q_r, q_hold] at both depths
  turn       (B turns a face; A holds): B open from q_pre along the approach (+x: compiler b_line; +-y: the chosen
             waypoints out+in, then q_app -> q_grasp); B closed at q_grasp with J7 swept over the angles the compiler
             checks (QUARTER for q=1,3, SWEEP_DEG for q=2), the turned layer co-rotating (split cube, as turn_sweep)
Retreat / approach lines are rebuilt as the compiler's Cartesian lines (compile.a_line / b_line: 9 IK points, 5 mm
apart), sampled joint-linearly between points; if a line's IK fails the joint-linear segment is used and FLAGGED
(info.joint_linear_approx). 'grasp_open' is A at q_grasp with the gripper open (one sample).

Per sample: robot-stand distance for each arm with and without the conservative finger-mesh hulls (D33 semantics;
values are capped at the 60 mm contact margin), cube-stand (full cube or held part + turned layer, mj_geomDistance).
Distinct motions are de-duplicated by edge and rounded joint path; sources are counted.

Usage (WSL, repo root): PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 python experiments/D35_stand_gate/stand_clear.py
        --out experiments/D35_stand_gate/results/stand_clear.json [--dry] [--limit N]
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

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
D30 = REPO / "experiments" / "D30_g6_edge_value"
sys.path.insert(0, str(REPO / "experiments" / "D33_edge_precheck"))
import precheck as PC  # noqa: E402  (D33, read-only import; brings D28 compile as PC.CP)

CP, TT, RC, LY, TU = PC.CP, PC.TT, PC.RC, PC.LY, PC.TU
MARGIN = RC.MARGIN


def plan_files():
    fs = []
    for sub in ("batch", "batch_greedy", "batch_dfs_nowrap_partial", "dev", "pilot_d10"):
        fs += sorted(glob.glob(str(D28 / "results" / "compiled" / sub / "*.json")))
    fs.append(str(D28 / "results" / "compiled" / "d22_tour.json"))
    return fs


def ekey(e):
    return " ".join(map(str, e))


def rkey(*arrs):
    return tuple(tuple(np.round(np.asarray(a, float).ravel(), 3)) for a in arrs)


def harvest(qA0):
    """Distinct op motions: key -> {kind, edge, op, qA, srcs}."""
    motions, nfiles, nops = {}, 0, 0
    for f in plan_files():
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        nfiles += 1
        tag = Path(f).parent.name + "/" + Path(f).stem
        for i, (st, op, qA, gidA) in enumerate(PC.walk_plan(r, qA0)):
            pl = op["plan"]
            e = PC.edge_t(st["edge"])
            k = op["op"]
            if k in ("a_receive", "carry", "turn") and not pl.get("chosen"):
                continue
            if k == "b_receive" and not pl.get("ok"):
                continue
            nops += 1
            if k == "carry":
                key = (k, e, rkey(pl["chosen"]["waypoints"]))
            elif k == "a_receive":
                ch = pl["chosen"]
                key = (k, e, rkey(pl["qA_start"], ch["waypoints"], ch["q_grasp"]))
            elif k == "b_receive":
                key = (k, e, rkey(qA))
            else:
                ch = pl["chosen"]
                key = (k, e, rkey(qA, ch["q_grasp"], ch.get("waypoints", [])))
            m = motions.get(key)
            if m is None:
                m = motions[key] = {"kind": k, "edge": e, "op": op, "step": st, "qA": np.array(qA), "gidA": gidA,
                                    "srcs": []}
            m["srcs"].append(f"{tag}#{i}")
    return motions, nfiles, nops


# ----------------------------------------------------------------------------------------------- sampling ----------
def interp(wps):
    """Joint-linear samples at STEP_RAD between consecutive waypoints (as compile.sweep_A / D33 stand_sweep)."""
    out = []
    for a, b in zip(wps[:-1], wps[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(2, int(np.ceil(np.max(np.abs(b - a)) / TT.STEP_RAD)) + 1)
        for s in np.linspace(0, 1, n):
            out.append(a + s * (b - a))
    return out


def cube_stand(S):
    ft = np.zeros(6)
    d = []
    for nm in ("cube_full", "cube_held", "cube_layer"):
        b = S.m.body(nm).id
        if np.linalg.norm(S.d.xpos[b] - S.FAR) < 1.0:
            continue
        d.append(float(mujoco.mj_geomDistance(S.m, S.d, S.m.geom(nm).id, S.stand, 0.2, ft)))
    return min(d)


class Acc:
    def __init__(self):
        self.v = {"A": MARGIN, "A_no_hull": MARGIN, "B": MARGIN, "B_no_hull": MARGIN, "cube": 1.0}
        self.near = {"A": None, "A_no_hull": None, "B": None, "B_no_hull": None}
        self.n = 0

    def add(self, S, where):
        sd = S.stand_dist()
        for arm in ("A", "B"):
            if sd[arm] < self.v[arm]:
                self.near[arm] = [sd["nearest_body"], where]
            if sd[arm + "_no_hull"] < self.v[arm + "_no_hull"]:
                self.near[arm + "_no_hull"] = [sd["nearest_body_no_hull"], where]
        for k in ("A", "A_no_hull", "B", "B_no_hull"):
            self.v[k] = min(self.v[k], sd[k])
        self.v["cube"] = min(self.v["cube"], cube_stand(S))
        self.n += 1

    def out(self):
        return {"robot_stand_A_m": self.v["A"], "robot_stand_A_no_hull_m": self.v["A_no_hull"],
                "robot_stand_B_m": self.v["B"], "robot_stand_B_no_hull_m": self.v["B_no_hull"],
                "cube_stand_m": self.v["cube"], "nearest": self.near, "samples": self.n}


def merge(parts):
    keys = ("robot_stand_A_m", "robot_stand_A_no_hull_m", "robot_stand_B_m", "robot_stand_B_no_hull_m", "cube_stand_m")
    tot = {k: min(p[k] for p in parts.values()) for k in keys}
    for k in keys[:4]:
        tot[k.replace("_m", "_segment")] = min(parts, key=lambda s: parts[s][k])
    return tot


def m_carry(Cm, S, m):
    wps = np.array(m["op"]["plan"]["chosen"]["waypoints"])
    ss = PC.stand_sweep(Cm, S, wps)
    seg = {}
    for dep, v in ss.items():
        seg[f"carry[{dep}]"] = {"robot_stand_A_m": v["robot_stand_A_m"], "robot_stand_A_no_hull_m":
                                v["robot_stand_A_no_hull_m"], "robot_stand_B_m": v["robot_stand_B_m"],
                                "robot_stand_B_no_hull_m": v["robot_stand_B_m"], "cube_stand_m": v["cube_stand_m"],
                                "nearest": {"A": [v["nearest_A_body"], v["at_fraction"]],
                                            "A_no_hull": [v["nearest_A_body_no_hull"], v["at_fraction_no_hull"]]},
                                "samples": v["samples"]}
    # B (b_away, open) never approaches the stand in a carry; B no-hull not separated by stand_sweep (B fingers are
    # open meshes far from the stand) -> B_no_hull reported = B (conservative)
    return seg, {"waypoints": len(wps), "joint_linear_approx": False}


def cart_line(Cm, arm, q0, p1, R=None):
    """The compiler's Cartesian line (compile.a_line / b_line, 9 IK points, orientation held) from posture q0 to p1;
    joint-linear STEP_RAD sampling between the 9 points (5 mm apart for a 40 mm line)."""
    if arm == "A":
        p0, R0 = TT.fk(Cm.mA, Cm.dA, q0)
        return Cm.a_line(q0, p0, R0 if R is None else R, p1)
    pb, Rb = TT.fk(Cm.mB, Cm.dB, q0)
    Y = PC.TA.YAW180
    p0, R0 = Y @ pb + np.array([PC.L, 0, 0]), Y @ Rb
    return Cm.b_line(q0, p0, R0 if R is None else R, p1)


def m_a_receive(Cm, S, m):
    pl, ch = m["op"]["plan"], m["op"]["plan"]["chosen"]
    q0, qret = np.array(pl["qA_start"]), np.array(pl["qA_retreat"])
    wps = [np.array(x) for x in ch["waypoints"]]
    p0, R0 = TT.fk(Cm.mA, Cm.dA, q0)
    retreat = Cm.a_line(q0, p0, R0, p0 - RC.APPROACH * R0[:, 2])          # as compile.transit's qret (A opens first)
    pg, Rg = np.array(ch["p_grasp"]), np.array(ch["R_grasp"])
    qa = np.array(ch["q_app"])
    pa, Ra = TT.fk(Cm.mA, Cm.dA, qa)
    approach = Cm.a_line(qa, pa, Ra, pa + (pg - (pg - RC.APPROACH * Rg[:, 2])))  # 40 mm along the grasp axis
    info = {"path": ch["path"], "near": ch.get("near"), "transit_waypoints": len(wps),
            "retreat_line_ok": retreat is not None, "approach_line_ok": approach is not None,
            "retreat_end_minus_q_retreat_rad": None if retreat is None else float(np.max(np.abs(retreat[-1] - qret))),
            "approach_end_minus_q_grasp_rad": None if approach is None else
            float(np.max(np.abs(approach[-1] - np.array(ch["q_grasp"])))),
            "transit_starts_at_retreat": bool(np.max(np.abs(wps[0] - qret)) < 1e-6),
            "transit_ends_at_q_app": bool(np.max(np.abs(wps[-1] - qa)) < 0.05)}
    if retreat is None:
        retreat = [q0, qret]
    if approach is None:
        approach = [qa, np.array(ch["q_grasp"])]
    info["joint_linear_approx"] = [k for k, ok in (("retreat", info["retreat_line_ok"]),
                                                   ("approach", info["approach_line_ok"])) if not ok]
    segs_q = {"retreat": retreat, "transit": wps, "approach": approach, "grasp_open": [np.array(ch["q_grasp"])] * 2}
    seg = {}
    for dep in TT.DEPTHS:
        qB = np.array(pl["qB"][dep])
        for nm, path in segs_q.items():
            acc = Acc()
            S.set_cube("full")
            S.set_arm("B", qB, "closed")
            for q in (interp(path) if nm != "grasp_open" else path[:1]):
                S.set_arm("A", q, "open")
                S.check({"A": "free", "B": "grasp"})
                acc.add(S, nm)
            seg[f"{nm}[{dep}]"] = acc.out()
    return seg, info


def m_b_receive(Cm, S, m):
    qA = m["qA"]
    recv = m["op"]["B_gid"]
    seg = {}
    for dep_k, dep in TT.DEPTHS.items():
        qh = Cm.b_conf(recv, dep)
        q_r = Cm.q_pre.copy()
        q_r[6] = qh["q"][6]
        acc = Acc()
        S.set_cube("full")
        S.set_arm("A", qA, "closed")
        for q in interp([Cm.q_pre, q_r, qh["q"]]):
            S.set_arm("B", q, "open")
            S.check({"A": "grasp", "B": "free"})
            acc.add(S, "b_line")
        seg[f"b_line[{dep_k}]"] = acc.out()
    return seg, {"joint_linear_approx": False}


def m_turn(Cm, S, m):
    op, qA = m["op"], m["qA"]
    pl = op["plan"]
    ch = pl["chosen"]
    q = int(m["edge"][3])
    side = op["side"]
    if side == "+x":
        g = Cm.grasps[pl["turn_grasp"]]
        p_hold = g["p"] + (TU.INSERTION_U - TT.DEPTHS["c1"]) * np.array([1.0, 0, 0])
        line = Cm.b_line(Cm.q_pre, Cm.p_pre, Cm.Rh, p_hold)
        qg = np.array(line[-1])
        qg_diff = float(np.max(np.abs(qg - np.array(ch["q_grasp"]))))      # compiled q_grasp reproduced?
        approach = [np.array(x) for x in line]
        R_grasp = Cm.Rh
        approx = False
    else:
        qg_diff = 0.0
        qg = np.array(ch["q_grasp"])
        R_grasp = np.array(ch["R_grasp"])
        qa = np.array(ch["q_app"])
        pa, _ = TT.fk(Cm.mB, Cm.dB, qa)
        Y = PC.TA.YAW180
        pa = Y @ pa + np.array([PC.L, 0, 0])
        app = Cm.b_line(qa, pa, R_grasp, np.array(ch["p_grasp"]))          # compile.turn_y: B at q_app, R = grasp R
        approx = [] if app is not None else ["q_app->q_grasp"]
        if app is not None:
            qg_diff = float(np.max(np.abs(np.array(app[-1]) - qg)))
        app = app if app is not None else [qa, qg]
        approach = [Cm.q_pre] + [np.array(x) for x in ch["waypoints"]] + [np.array(x) for x in app]
    seg = {}
    acc = Acc()
    S.set_cube("full")
    S.set_arm("A", qA, "closed")
    for qq in interp(approach):
        S.set_arm("B", qq, "open")
        S.check({"A": "grasp", "B": "free"})
        acc.add(S, "approach")
    seg["approach"] = acc.out()
    # the turn: J7 swept over the compiler's checked angles, layer co-rotating (compile.turn_sweep)
    need = CP.SWEEP_DEG if q == 2 else CP.QUARTER
    nf = -np.array(R_grasp)[:, 2]
    S.set_arm("B", qg, "closed")
    S.set_cube("split", nf)
    mujoco.mj_kinematics(S.m, S.d)
    R0 = S.d.xmat[S.gb["B"]].reshape(3, 3).copy()
    acc = Acc()
    for ang in np.arange(min(need), max(need) + 1e-9, np.degrees(TT.STEP_RAD)):
        qq = qg.copy()
        qq[6] += np.radians(ang)
        S.set_arm("B", qq, "closed")
        mujoco.mj_kinematics(S.m, S.d)
        R1 = S.d.xmat[S.gb["B"]].reshape(3, 3)
        S.set_cube("split", nf, R1 @ R0.T)
        S.check({"A": "grasp", "B": "grasp"}, corotating="B")
        acc.add(S, f"sweep {ang:.0f} deg")
    S.set_cube("full")
    seg["sweep"] = acc.out()
    return seg, {"side": side, "sweep_deg": [float(min(need)), float(max(need))], "joint_linear_approx": approx,
                 "line_end_q_grasp_diff_rad": qg_diff}


FUN = {"carry": m_carry, "a_receive": m_a_receive, "b_receive": m_b_receive, "turn": m_turn}


def vm_hwm_mb():
    for line in open("/proc/self/status"):
        if line.startswith("VmHWM"):
            return int(line.split()[1]) / 1024.0
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--dry", action="store_true", help="harvest and count only")
    ap.add_argument("--limit", type=int, default=None, help="at most N motions per kind (smoke)")
    a = ap.parse_args()
    t0 = time.perf_counter()
    Cm = CP.Compiler()
    S = PC.StandScene(Cm.G, "p97", "c1")
    S.set_cube("full")
    qA0 = np.array(Cm.sol["A"]["q"])
    motions, nfiles, nops = harvest(qA0)
    by_kind = defaultdict(int)
    by_edge = defaultdict(int)
    for m in motions.values():
        by_kind[m["kind"]] += 1
        by_edge[ekey(m["edge"])] += 1
    print("harvest files", nfiles, "ops", nops, "distinct", len(motions), dict(by_kind), flush=True)
    if a.dry:
        for k, v in sorted(by_edge.items()):
            print(f"  {v:4d}  {k}")
        print("VmHWM", vm_hwm_mb())
        return
    rows, done = [], defaultdict(int)
    for key, m in motions.items():
        if a.limit is not None and done[m["kind"]] >= a.limit:
            continue
        done[m["kind"]] += 1
        t = time.perf_counter()
        seg, info = FUN[m["kind"]](Cm, S, m)
        tot = merge(seg)
        rows.append({"kind": m["kind"], "edge": list(map(str, m["edge"])), "gidA_before": m["gidA"],
                     "uses": len(m["srcs"]), "srcs": m["srcs"], "qA_before": m["qA"].tolist(),
                     "total": tot, "segments": seg, "info": info, "runtime_s": round(time.perf_counter() - t, 2)})
        if len(rows) % 25 == 0:
            print(len(rows), m["kind"], ekey(m["edge"]), {k: round(v * 1e3, 1) for k, v in tot.items()
                                                          if isinstance(v, float)},
                  f"{time.perf_counter() - t0:.0f} s", "VmHWM", round(vm_hwm_mb()), flush=True)
    out = {"meta": {"note": "D35 static stand clearance of every distinct compiled motion; kinematics only "
                            "(mj_kinematics / mj_collision / mj_geomDistance); no mj_step; UNSCORED",
                    "argv": sys.argv, "mujoco": mujoco.__version__, "margin_m": MARGIN, "step_rad": TT.STEP_RAD,
                    "plan_files": nfiles, "ops_with_plan": nops, "distinct_motions": len(motions),
                    "measured": len(rows), "stand_box": {"pos_m": S.stand_pos.tolist(),
                                                         "half_size_m": S.stand_size.tolist()},
                    "runtime_s": round(time.perf_counter() - t0, 1), "vm_hwm_mb": vm_hwm_mb(),
                    "omp_num_threads": os.environ.get("OMP_NUM_THREADS")},
           "rows": rows}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(PC.jsonable(out), indent=1), encoding="utf-8")
    print("DONE", out["meta"]["runtime_s"], "s VmHWM", out["meta"]["vm_hwm_mb"], flush=True)


if __name__ == "__main__":
    main()
