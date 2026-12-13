"""D28 step 3b (P-179; UNSCORED; static kinematics only): compile a planner plan (planner.plan) into an executable plan
for the D26 executor (seq_tour.py): every arm motion planned and collision-checked offline, from the postures the
preceding steps leave, with D26's methods (D22 scene and code, read-only; clearances to 60 mm; blocking classes as D22):

- A receives (B -> A): A's transit from its retreat pose to the new grasp's approach pose, B holding at +x
  (D26 tour_plan.py: move-out / joint swing / move-in and "over" candidates, both B hold depths, same seeds);
- reorient (A carries the cube with B parked): tour_plan.py's carry, generalised to any cube rotation of the plan
  (180 deg: both senses; otherwise the shorter rotation);
- turn at the +x side: B from its +x pre-grasp to its one-layer turn grasp (G2's turn pose), and the turn sweep;
- turn at the ±y side: D26 turn_plan.py (B's path from its +x pre-grasp to the turn approach pose), against A's actual
  posture, and the turn sweep;
- B receives (A -> B): B's line from its +x pre-grasp (pads rolled to the receive axis) to the hold grasp, both depths,
  against A's actual posture.
Turn sweeps as D22 reach.py (split cube, turner co-rotating, J7 swept in 30-deg steps): quarter turns need -90..90,
half turns -180..180.
Criteria: swept transits (A's transits, B's ±y path, the carry) as D26 (15 mm; self 10 mm; carry 10 mm); handoff and
turn poses (B's receive line, B's +x turn line, turn sweeps) as D22 accepted them: no contact in the static scene
(reach.verdict: every blocking class >= 0); their clearances are recorded.

A step that cannot be planned makes the sequence a PLANNER_FAILURE (recorded, not repaired).
Regression (test mode `--d22`): compiling D22's FIXED-coax tour reproduces D26's results/tour_plan.json transits and
carry and results/turn_plan.json paths.

Usage (WSL): python compile.py --moves "U L R D B F" --out results/compiled/x.json [--allowed k8]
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
D26 = HERE.parents[0] / "D26_handoff_pilot"
sys.path.insert(0, str(D26))
import planner as PL  # noqa: E402
import tour_plan as TP  # noqa: E402
import transit as TT  # noqa: E402
import turn_plan as TN  # noqa: E402
from rubiknetic.cube_logic.notation import parse  # noqa: E402

RC, LY, TU = TT.RC, TT.LY, TT.TU
L, HC = TT.L, TT.HC
SWEEP_DEG = [a for a in range(-180, 181, 30)]                     # D22 reach.py SWEEP_DEG plus 0
QUARTER = [a for a in SWEEP_DEG if abs(a) <= 90]
SWEEP_CLASSES = TT.BLOCKING
POSE_CLEAR = 0.0                                                  # D22 reach.verdict: no contact


def _roll(gid):
    head, r = gid.rsplit(":", 1)
    return head + ":" + {**TP.ROLL, **TN.ROLL}[r]


JLIM = 2 * np.pi - 0.01                                           # xArm7 J1/J3/J5/J7 limits +-2 pi
BRANCH_TOL = 0.2                                                 # rad; end postures closer than this are one branch
MAX_ALTS = 4

# P1 (D40 carry RCA, s28149 carry 3): reach.wrap maps the +-2 pi joints of an IK solution to [-pi, pi) separately for
# the grasp (solve_all) and its approach pose (approach_ik); near +-pi they land a full turn apart. At run time the arm
# reaches the grasp from the approach pose by local IK (seq_tour a_receive r1; B's +-y turn: Cartesian line at the
# approach posture), so the grasp actually reached is continuous with q_app. Every grasp candidate's q_grasp is
# therefore unwound to q_app (same posture, whole turns on J1/J3/J5/J7), and the compiled plan is checked for joint
# continuity along A's run-time chain (continuity_violations): a violation is a compile failure.
WRAP_JOINTS = (0, 2, 4, 6)                                        # the +-2 pi joints reach.wrap maps (J1, J3, J5, J7)
CONTINUITY_TOL = 0.2                                              # rad, any joint: an op starts where A actually is


def unwind_to(q, ref) -> np.ndarray:
    """q with each +-2 pi joint moved by the whole turns that bring it nearest ref (the same posture; FK unchanged).
    Joints that need no turn keep their exact value."""
    q = np.array(q, float).copy()
    for j in WRAP_JOINTS:
        n = np.round((ref[j] - q[j]) / (2 * np.pi))
        if n != 0:
            q[j] = q[j] + 2 * np.pi * n
    return q


def _grasp_continuous_with_app(q_grasp, q_app):
    """P1: q_grasp unwound to q_app (the grasp reached at run time from the approach pose), or None if that posture is
    outside the +-2 pi joint limits."""
    qg = unwind_to(q_grasp, q_app)
    return qg if np.all(np.abs(qg[list(WRAP_JOINTS)]) < JLIM) else None


def continuity_violations(ops: list, qA0, tol: float = CONTINUITY_TOL) -> list[dict]:
    """P1 check on a compiled op list: every A motion starts within `tol` rad (every joint) of where A actually is.

    A's run-time chain: start qA0 (G2's arm-A posture); a turn or a B receive leaves A's joints as they are (after a B
    receive A retreats from them, and the next transit's retreat was planned from the plan's qA_start); an A receive's
    transit starts at the retreat planned from qA_start (so qA_start must be A's posture), ends at q_app, and A then
    reaches the grasp by local IK from q_app, i.e. at q_grasp unwound to q_app; a carry follows its joint waypoints and
    ends at the last one. Checked: an A receive's qA_start and a carry's first waypoint against A's posture, and an A
    receive's last transit waypoint against its q_app. Returns [] or one entry per violation."""
    q = np.asarray(qA0, float)
    out = []

    def chk(i, kind, what, a, b):
        dv = np.abs(np.asarray(a, float) - np.asarray(b, float))
        if float(dv.max()) > tol:
            out.append({"op": i, "kind": kind, "check": what, "joint": int(np.argmax(dv)) + 1,
                        "dev_rad": float(dv.max())})

    for i, o in enumerate(ops):
        p = o.get("plan") or {}
        c = p.get("chosen")
        if o.get("op") == "a_receive" and c:
            chk(i, "a_receive", "transit start posture (qA_start) vs A's posture", p["qA_start"], q)
            chk(i, "a_receive", "transit end vs q_app", c["waypoints"][-1], c["q_app"])
            q = unwind_to(c["q_grasp"], c["q_app"])
        elif o.get("op") == "carry" and c:
            chk(i, "carry", "carry waypoint 0 vs A's posture", c["waypoints"][0], q)
            q = np.asarray(c["waypoints"][-1], float)
    return out


def continuity_fail(viol: list[dict], tol: float = CONTINUITY_TOL) -> dict | None:
    """The compile failure for continuity_violations' result (the first violation), or None."""
    if not viol:
        return None
    v = viol[0]
    return {"step": None, "op": v["op"], "kind": "continuity",
            "why": f"op {v['op']} ({v['kind']}): {v['check']} differ by {v['dev_rad']:.4f} rad on J{v['joint']} "
                   f"(limit {tol} rad; P1)", "violations": viol}

# P-188 G-1 c (D35 7528df2 §6): a carry branch whose minimum static robot-stand clearance along its path is below this
# is rejected by Compiler.carry. Carries only; measured WITHOUT the finger-mesh hulls (visual-only in the simulation),
# exactly as D35: D33 precheck.stand_sweep (D33 StandScene = D22 static scene + the simulation's dropped stand box; A
# closed with the cube attached, joint-linear STEP_RAD samples between the 37 carry waypoints; B at b_away), both hold
# depths, value = min over depths of min(A no hull, B) (D35 stand_clear.m_carry + analyze robot_nh).
CARRY_STAND_GATE_MM = 10.0
D33 = HERE.parents[0] / "D33_edge_precheck"


def _precheck():
    """D33 precheck (StandScene, stand_sweep), imported on first use: it imports this module itself."""
    if str(D33) not in sys.path:
        sys.path.insert(0, str(D33))
    import precheck as PC
    return PC


def carry_stand_clear_m(ss: dict) -> float:
    """D35's carry measure from a D33 stand_sweep result {depth: {...}}: min over depths of min(A without hulls, B)."""
    return float(min(min(v["robot_stand_A_no_hull_m"], v["robot_stand_B_m"]) for v in ss.values()))


def select_carry(res: list, stand_gate_mm: float | None):
    """(chosen, alts, fail) from Compiler.carry's candidates. Without the gate this is the original selection: IK ok and
    max step < 0.5 rad, best clear_m first, chosen if >= CARRY_MIN_CLEAR. With the gate, a branch that passes those
    must also have stand_clear_no_hull_m >= stand_gate_mm / 1000 (P-188 G-1 c); alts are the branches passing both."""
    ok = sorted([r for r in res if r.get("ik") and r["max_step_rad"] < 0.5], key=lambda r: -r["clear_m"])
    clear = [r for r in ok if r["clear_m"] >= TP.CARRY_MIN_CLEAR]
    if stand_gate_mm is None:
        passing = clear
    else:
        passing = [r for r in clear if r["stand_clear_no_hull_m"] >= stand_gate_mm / 1e3]
    chosen = passing[0] if passing else None
    if chosen is not None:
        fail = None
    elif clear:
        best = max(r["stand_clear_no_hull_m"] for r in clear)
        fail = (f"no carry above CARRY_STAND_GATE_MM (robot-stand clearance, no hull: best branch {best * 1e3:.2f} mm "
                f"< {stand_gate_mm:.1f} mm)")
    else:
        fail = "no carry above CARRY_MIN_CLEAR"
    return chosen, _branches(passing, "q_end"), fail


def _branches(passing, qkey):
    """Passing candidates (best first) reduced to one per distinct end posture (IK branch); A's later steps depend
    on which branch it ends in, so compile() may backtrack over these."""
    out = []
    for r in passing:
        if all(np.max(np.abs(np.array(r[qkey]) - np.array(o[qkey]))) > BRANCH_TOL for o in out):
            out.append(r)
    return out[:MAX_ALTS]


class Compiler:
    def __init__(self, stand_gate_mm: float | None = CARRY_STAND_GATE_MM):
        self.stand_gate_mm = stand_gate_mm           # P-188 G-1 c; None: no stand gate (the pre-P-188 compiler)
        self._stand_scene = None                     # D33 StandScene, built on the first gated carry
        self.G = RC.geometry(L, HC)
        self.grasps = {g["id"]: g for g in RC.world_grasps(self.G)}
        self.mA, self.dA = RC.arm_model("A")
        self.mB, self.dB = RC.arm_model("B")
        self.sol = LY.solve(L, HC)
        self.sc = RC.Scene(self.G, "p97", "c1")
        self.sc.set_cube("full")
        self.seeds_A = list(np.random.default_rng(26).uniform(-np.pi, np.pi, (12, 7)))    # as tour_plan.py
        self.seeds_B = list(np.random.default_rng(263).uniform(-np.pi, np.pi, (12, 7)))   # as turn_plan.py
        # B's +x pre-grasp (turn_plan.py): the pose B rests at between operations (one-layer depth, 40 mm out, y pads)
        gh = self.grasps[TN.B_HOLD]
        self.q2 = np.array(self.sol["B"]["q"])
        self.Rh = gh["R"] @ (LY.ROLL180 if self.sol["B"]["roll180"] else np.eye(3))
        p_hold = gh["p"] + (TU.INSERTION_U - TN.DEPTH) * np.array([1.0, 0, 0])
        self.p_pre = p_hold + RC.APPROACH * np.array([1.0, 0, 0])
        self.q_pre = TT.ik1(self.mB, self.dB, *RC.to_base("B", self.p_pre, self.Rh, L), [TN.SIM_QB_PRE])
        assert self.q_pre is not None and np.max(np.abs(self.q_pre - TN.SIM_QB_PRE)) < 1e-3, self.q_pre
        self.outs = {}
        for name, v in (("+z", np.array([0, 0, 1.0])), ("+x+z", np.array([1.0, 0, 1.0]) / np.sqrt(2)),
                        ("+x", np.array([1.0, 0, 0]))):
            bl = self.b_line(self.q_pre, self.p_pre, self.Rh, self.p_pre + TT.VIA * v)
            if bl is not None:
                self.outs[name] = bl

    # ---- kinematics helpers (as tour_plan.py / turn_plan.py) ---------------------------------------------------
    def b_ik(self, p_world, R_world, seeds):
        pb, Rb = RC.to_base("B", p_world, R_world, L)
        return TT.ik1(self.mB, self.dB, pb, Rb, seeds)

    def b_line(self, q0, p0, R0, p1, n=9):
        out, q = [q0], q0
        for s in np.linspace(0, 1, n)[1:]:
            q = self.b_ik(p0 + s * (p1 - p0), R0, [q])
            if q is None:
                return None
            out.append(q)
        return out

    def a_line(self, q0, p0, R0, p1, n=9):
        out, q = [q0], q0
        for s in np.linspace(0, 1, n)[1:]:
            q = TT.ik1(self.mA, self.dA, p0 + s * (p1 - p0), R0, [q])
            if q is None:
                return None
            out.append(q)
        return out

    def sweep_A(self, path, qB):                      # A moves (open), B holds (tour_plan.sweep)
        self.sc.set_arm("B", qB, "closed")
        best = {c: RC.MARGIN for c in TT.CLASSES}
        for a, b in zip(path[:-1], path[1:]):
            n = max(2, int(np.ceil(np.max(np.abs(b - a)) / TT.STEP_RAD)) + 1)
            for s in np.linspace(0, 1, n):
                self.sc.set_arm("A", a + s * (b - a), "open")
                r = self.sc.check({"A": "free", "B": "grasp"})
                for c in TT.CLASSES:
                    best[c] = min(best[c], r[c])
        return best

    def sweep_B(self, path, qA):                      # B moves (open), A holds (turn_plan.sweep)
        self.sc.set_arm("A", qA, "closed")
        best = {c: RC.MARGIN for c in TT.CLASSES}
        for a, b in zip(path[:-1], path[1:]):
            n = max(2, int(np.ceil(np.max(np.abs(b - a)) / TT.STEP_RAD)) + 1)
            for s in np.linspace(0, 1, n):
                self.sc.set_arm("B", a + s * (b - a), "open")
                r = self.sc.check({"A": "grasp", "B": "free"})
                for c in TT.CLASSES:
                    best[c] = min(best[c], r[c])
        return best

    def b_conf(self, gid, depth):                     # tour_plan.b_conf
        g = self.grasps[gid]
        p = g["p"] + (TU.INSERTION_U - depth) * np.array([1.0, 0, 0])
        out = {}
        for R in (g["R"], g["R"] @ LY.ROLL180):
            pb, Rb = RC.to_base("B", p, R, L)
            q = TT.ik1(self.mB, self.dB, pb, Rb, [self.q2])
            if q is not None and (not out or np.max(np.abs(q - self.q2)) < out["dist"]):
                out = {"q": q, "margin_deg": RC.margin_deg(self.mB, q), "dist": float(np.max(np.abs(q - self.q2)))}
        return out

    def a_grasp_alone(self, qA):                      # A's holding grasp with B folded away: per-class baseline
        self.sc.set_cube("full")
        self.sc.set_arm("A", qA, "closed")
        self.sc.set_arm("B", np.zeros(7), "open")
        rb = self.sc.check({"A": "grasp", "B": "free"})
        base = {c: float(rb[c]) for c in TT.BLOCKING}
        return base, {c: min(TT.MIN_CLEAR, base[c]) for c in TT.BLOCKING}

    # ---- A's transit (tour_plan.py main loop body) ---------------------------------------------------------------
    def transit(self, q_start, ta, gb):
        mA, dA = self.mA, self.dA
        p0, R0 = TT.fk(mA, dA, q_start)
        pret = p0 - RC.APPROACH * R0[:, 2]
        qret = TT.ik1(mA, dA, pret, R0, [q_start])
        if qret is None:
            return {"to": ta, "B": gb, "chosen": None, "fail": "retreat IK"}
        qB = {k: self.b_conf(gb, dep) for k, dep in TT.DEPTHS.items()}
        backs = {}
        for bk, v in (("+z", np.array([0, 0, 1.0])), ("-x+z", np.array([-1.0, 0, 1.0]) / np.sqrt(2)),
                      ("-x", np.array([-1.0, 0, 0])), ("out", -R0[:, 2])):
            bl = self.a_line(qret, pret, R0, pret + TT.VIA * v)
            if bl is not None:
                backs[bk] = bl
        cands = []
        for gid in (ta, _roll(ta)):
            g = self.grasps[gid]
            if gid.startswith("COAX-p97:n-x:"):
                q = TT.ik1(mA, dA, g["p"], g["R"], [np.array(self.sol["A"]["q"])])
                if q is not None and np.max(np.abs(q - np.array(self.sol["A"]["q"]))) < 0.05:
                    app = RC.approach_ik(mA, dA, g["p"], g["R"], q)
                    qg = None if app is None else _grasp_continuous_with_app(q, app["q"])      # P1
                    if qg is not None:
                        cands.append({"gid": gid, "q_grasp": qg, "q_app": app["q"], "margin_deg": RC.margin_deg(mA, qg),
                                      "p": g["p"], "R": g["R"]})
            for s in RC.solve_all(mA, dA, g["p"], g["R"], [qret] + LY.SEEDS + self.seeds_A, keep=3):
                app = RC.approach_ik(mA, dA, g["p"], g["R"], s["q"])
                qg = None if app is None else _grasp_continuous_with_app(s["q"], app["q"])     # P1
                if qg is not None:
                    cands.append({"gid": gid, "q_grasp": qg, "q_app": app["q"], "margin_deg": RC.margin_deg(mA, qg),
                                  "p": g["p"], "R": g["R"]})
        for c in list(cands):                       # the same grasp posture with the +-2 pi joints unwound
            sh = np.zeros(7)                        # towards A's present posture (tried after tour_plan's candidates)
            for j_ in (0, 2, 4, 6):
                sh[j_] = 2 * np.pi * np.round((qret[j_] - c["q_grasp"][j_]) / (2 * np.pi))
            qg, qa = c["q_grasp"] + sh, c["q_app"] + sh
            if np.any(sh) and np.all(np.abs(qg[[0, 2, 4, 6]]) < JLIM) and np.all(np.abs(qa[[0, 2, 4, 6]]) < JLIM):
                cands.append({**c, "q_grasp": qg, "q_app": qa, "near": True})
        results = []
        for c in cands:
            papp = c["p"] - RC.APPROACH * c["R"][:, 2]
            q_out = TT.ik1(mA, dA, papp - TT.VIA * c["R"][:, 2], c["R"], [c["q_app"]])
            if q_out is None:
                continue
            inn = self.a_line(q_out, papp - TT.VIA * c["R"][:, 2], c["R"], papp)
            if inn is None or np.max(np.abs(inn[-1] - c["q_app"])) > 0.05:
                continue
            for bk, bl in backs.items():
                paths = {f"via{bk}": bl + inn}
                q_over = TT.ik1(mA, dA, np.array([L / 2, 0, HC + TP.OVER_Z]),
                                np.column_stack([[1.0, 0, 0], [0, -1.0, 0], [0, 0, -1.0]]), [bl[-1], q_out])
                if q_over is not None:
                    paths[f"over{bk}"] = bl + [q_over] + inn
                for name, path in paths.items():
                    per = {k: self.sweep_A(path, qB[k]["q"]) for k in TT.DEPTHS}
                    clr = min(TT.worst(per[k])[0] for k in TT.DEPTHS)
                    score = min(min(per[k][c_] + (TP.SELF_CREDIT if c_.startswith("self") else 0.0)
                                    for c_ in TT.BLOCKING) for k in TT.DEPTHS)
                    results.append({"gid": c["gid"], "path": name, "near": c.get("near", False),
                                    "margin_deg": c["margin_deg"], "clear_m": clr,
                                    "score_m": score,
                                    "per_class_min": {c_: float(min(per[k][c_] for k in TT.DEPTHS)) for c_ in TT.CLASSES},
                                    "worst_class": {k: TT.worst(per[k])[1] for k in TT.DEPTHS},
                                    "waypoints": [q.tolist() for q in path], "q_grasp": c["q_grasp"].tolist(),
                                    "q_app": c["q_app"].tolist(), "p_grasp": c["p"].tolist(),
                                    "R_grasp": c["R"].tolist()})
        results.sort(key=lambda r: (r["near"], -r["score_m"]))    # tour_plan's candidates first
        passing = [r for r in results if r["score_m"] >= TT.MIN_CLEAR]
        chosen = passing[0] if passing else None
        alts = _branches(passing, "q_grasp")
        return {"to": ta, "B": gb, "qA_start": q_start.tolist(), "qA_retreat": qret.tolist(), "alts": alts,
                "qB": {k: v["q"].tolist() for k, v in qB.items()}, "n_candidates": len(results),
                "top5": [{k: r[k] for k in ("gid", "path", "margin_deg", "clear_m", "score_m", "worst_class")}
                         for r in results[:5]],
                "chosen": chosen, "fail": None if chosen else "no transit above MIN_CLEAR"}

    # ---- the carry (tour_plan.plan_carry, any rotation) ----------------------------------------------------------
    def b_away(self, depth):                          # tour_plan.b_away
        g = self.grasps["COAX-c1:n+x:y+y"]
        q = np.array(self.sol["B"]["q"])
        steps = [np.array([a, 0, 0]) for a in np.arange(0.0, RC.APPROACH + 1e-9, 0.01)]
        steps += [np.array([RC.APPROACH, 0, z]) for z in np.arange(0.01, TP.B_AWAY + 1e-9, 0.01)]
        reached = None
        for st in steps:
            p = g["p"] + (TU.INSERTION_U - depth) * np.array([1.0, 0, 0]) + st
            pb, Rb = RC.to_base("B", p, g["R"] @ (LY.ROLL180 if self.sol["B"]["roll180"] else np.eye(3)), L)
            q1 = TT.ik1(self.mB, self.dB, pb, Rb, [q])
            if q1 is None:
                break
            q, reached = q1, st.tolist()
        return q, reached

    def carry(self, q0, gid_from, gid_to, Qc):
        mA, dA, sc, C = self.mA, self.dA, self.sc, self.G["C"]
        p0, Rq0 = TT.fk(mA, dA, q0)
        R0 = self.grasps[gid_from]["R"]
        if not (np.allclose(Rq0, R0, atol=1e-3) or np.allclose(Rq0, R0 @ LY.ROLL180, atol=1e-3)):
            return {"from": gid_from, "to": gid_to, "chosen": None, "fail": "A is not at the plan's grasp"}
        rv = Rotation.from_matrix(Qc).as_rotvec()
        R_end = Qc @ Rq0
        gid = [k for k in (gid_to, _roll(gid_to))
               if np.allclose(self.grasps[k]["R"], R_end, atol=1e-6)
               or np.allclose(self.grasps[k]["R"] @ LY.ROLL180, R_end, atol=1e-6)]
        if not gid:
            return {"from": gid_from, "to": gid_to, "chosen": None, "fail": "carry does not end at the plan's grasp"}
        gid = gid[0]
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
            if not ok:
                res.append({"gid": gid, "sense": sense, "angle_deg": float(np.degrees(np.linalg.norm(rvs))), "ik": False})
                continue
            best = {c: RC.MARGIN for c in TT.CLASSES}
            for kk, dep in TT.DEPTHS.items():
                qb, _ = self.b_away(dep)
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
        for r in res:                                 # P-188 G-1 c: the stand clearance of every branch the gate sees
            if r.get("ik") and r["max_step_rad"] < 0.5 and r["clear_m"] >= TP.CARRY_MIN_CLEAR \
                    and self.stand_gate_mm is not None:
                r["stand_clear_no_hull_m"], r["stand_per_depth"] = self.carry_stand_clear(np.array(r["waypoints"]))
        chosen, alts, fail = select_carry(res, self.stand_gate_mm)
        return {"from": gid_from, "to": gid_to, "Qc": Qc.tolist(), "alts": alts,
                "B_away_reached_m": self.b_away(TT.DEPTHS["c1"])[1], "stand_gate_mm": self.stand_gate_mm,
                "candidates": [{k: v for k, v in r.items() if k != "waypoints"} for r in res], "chosen": chosen,
                "fail": fail}

    def carry_stand_clear(self, waypoints):
        """(D35 no-hull robot-stand clearance in m, per-depth summary) of a carry path: D33 precheck.stand_sweep in
        D33's StandScene (unchanged code, as D35 stand_clear.m_carry), reduced by carry_stand_clear_m."""
        PC = _precheck()
        if self._stand_scene is None:
            self._stand_scene = PC.StandScene(self.G, "p97", "c1")
            self._stand_scene.set_cube("full")
        ss = PC.stand_sweep(self, self._stand_scene, np.asarray(waypoints, float))
        per = {k: {"A_no_hull_m": v["robot_stand_A_no_hull_m"], "A_hull_m": v["robot_stand_A_m"],
                   "B_m": v["robot_stand_B_m"], "cube_m": v["cube_stand_m"],
                   "nearest_A_no_hull": [v["nearest_A_body_no_hull"], v["at_fraction_no_hull"]]} for k, v in ss.items()}
        return carry_stand_clear_m(ss), per

    # ---- turn sweep (D22 reach.py, at the actual postures) -------------------------------------------------------
    def turn_sweep(self, qA, qg, R_grasp, q_app, quarter_turns, thr):
        sc = self.sc
        sc.set_arm("A", qA, "closed")
        nf = -np.array(R_grasp)[:, 2]
        sc.set_arm("B", np.array(q_app), "open")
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
            sw[ang] = {c_: float(r[c_]) for c_ in SWEEP_CLASSES}
        sc.set_cube("full")
        need = SWEEP_DEG if quarter_turns == 2 else QUARTER
        ok = all(sw[a][c_] >= POSE_CLEAR for a in need for c_ in SWEEP_CLASSES)
        span = np.pi if quarter_turns == 2 else np.pi / 2
        margin = float(min(RC.margin_deg(self.mB, qg + np.r_[0, 0, 0, 0, 0, 0, sg * span]) for sg in (-1, 1)))
        return {"approach_clear": {c_: float(r_app[c_]) for c_ in TT.BLOCKING},
                "sweep_min_clear_m": {str(a): min(v.values()) for a, v in sw.items()},
                "sweep_worst_class": {str(a): min(v, key=v.get) for a, v in sw.items()},
                "needed_deg": [need[0], need[-1]], "ok": bool(ok and margin > 0), "margin_span_deg": margin}

    # ---- turn at +x (B's G2 turn pose) ---------------------------------------------------------------------------
    def turn_x(self, qA, turn_gid, quarter_turns):
        if turn_gid.rsplit(":", 1)[1] not in ("y+y", "y-y"):     # tour.turn: B's pads on y for +x turns
            return {"side": "+x", "turn_grasp": turn_gid, "chosen": None, "fail": "unsupported +x turn pad axis"}
        base, thr = self.a_grasp_alone(qA)
        g = self.grasps[turn_gid]
        R = self.Rh
        p_hold = g["p"] + (TU.INSERTION_U - TT.DEPTHS["c1"]) * np.array([1.0, 0, 0])
        line = self.b_line(self.q_pre, self.p_pre, self.Rh, p_hold)
        if line is None:
            return {"side": "+x", "chosen": None, "fail": "approach line IK"}
        per = self.sweep_B(line, qA)
        ok_line = all(per[c_] >= POSE_CLEAR for c_ in TT.BLOCKING)
        tc = self.turn_sweep(qA, line[-1], R, self.q_pre, quarter_turns, thr)
        ok = ok_line and tc["ok"]
        return {"side": "+x", "turn_grasp": turn_gid, "A_grasp_alone": base, "thresholds": thr,
                "approach_line_min": {k: float(v) for k, v in per.items()}, "turn_check": tc,
                "chosen": {"q_grasp": line[-1].tolist()} if ok else None,
                "fail": None if ok else ("approach line" if not ok_line else "turn sweep")}

    # ---- turn at ±y (turn_plan.py per side, at A's actual posture) ----------------------------------------------
    def turn_y(self, qA, side, gid0, quarter_turns):
        sc, mB, dB = self.sc, self.mB, self.dB
        base, thr = self.a_grasp_alone(qA)
        sc.set_arm("A", qA, "closed")
        sc.set_arm("B", self.q_pre, "open")
        r0 = sc.check({"A": "grasp", "B": "free"})
        start_clear = {c_: float(r0[c_]) for c_ in TT.BLOCKING}
        cands = []
        for gid in (gid0, _roll(gid0)):
            g = self.grasps[gid]
            p = g["p"] + (TU.INSERTION_U - TN.DEPTH) * (-g["R"][:, 2])
            pb, Rb = RC.to_base("B", p, g["R"], L)
            for s_ in RC.solve_all(mB, dB, pb, Rb, [self.q_pre, self.q2] + LY.SEEDS + self.seeds_B, keep=3):
                app = RC.approach_ik(mB, dB, pb, Rb, s_["q"])
                qg = None if app is None else _grasp_continuous_with_app(s_["q"], app["q"])    # P1 (B: the turn
                if qg is not None:                                                         # sweep checks this posture)
                    cands.append({"gid": gid, "q_grasp": qg, "q_app": app["q"], "margin_deg": RC.margin_deg(mB, qg),
                                  "p": p, "R": g["R"]})
        results = []
        for c in cands:
            papp = c["p"] - RC.APPROACH * c["R"][:, 2]
            pvia = papp - TT.VIA * c["R"][:, 2]
            q_via = self.b_ik(pvia, c["R"], [c["q_app"]])
            if q_via is None:
                continue
            inn = self.b_line(q_via, pvia, c["R"], papp)
            if inn is None or np.max(np.abs(inn[-1] - c["q_app"])) > 0.05:
                continue
            for on, ol in self.outs.items():
                path = ol + inn
                per_out = self.sweep_B(ol, qA)
                per_in = self.sweep_B(inn, qA)
                per = self.sweep_B([ol[-1], inn[0]], qA)
                sc.set_arm("A", qA, "closed")
                sc.set_arm("B", inn[-1], "open")
                r_end = sc.check({"A": "grasp", "B": "free"})
                ok = (all(per[c_] >= thr[c_] - 1e-4 for c_ in TT.BLOCKING)
                      and all(per_out[c_] >= min(thr[c_], start_clear[c_]) - 1e-4 for c_ in TT.BLOCKING)
                      and all(per_in[c_] >= min(thr[c_], float(r_end[c_])) - 1e-4 for c_ in TT.BLOCKING))
                clr = TT.worst(per)[0]
                score = min([per[c_] + (0.005 if c_.startswith("self") else 0.0) for c_ in TT.BLOCKING
                             if base[c_] >= TT.MIN_CLEAR] or [clr])
                if not ok:
                    score = -1.0
                results.append({"gid": c["gid"], "path": f"out{on}", "margin_deg": c["margin_deg"], "clear_m": clr,
                                "score_m": score, "worst_class": TT.worst(per)[1],
                                "waypoints": [q.tolist() for q in path], "q_grasp": c["q_grasp"].tolist(),
                                "q_app": c["q_app"].tolist(), "p_grasp": c["p"].tolist(), "R_grasp": c["R"].tolist()})
        results.sort(key=lambda r: -r["score_m"])
        chosen = results[0] if results and results[0]["score_m"] >= TT.MIN_CLEAR else None
        tc = None
        if chosen is not None:
            tc = self.turn_sweep(qA, np.array(chosen["q_grasp"]), chosen["R_grasp"], chosen["q_app"], quarter_turns, thr)
            if not tc["ok"]:
                chosen = None
        return {"side": side, "turn_grasp": gid0, "qA": np.asarray(qA).tolist(), "A_grasp_alone": base,
                "thresholds": thr, "start_clear": start_clear, "n_candidates": len(results),
                "top5": [{k: r[k] for k in ("gid", "path", "margin_deg", "clear_m", "score_m", "worst_class")}
                         for r in results[:5]],
                "chosen": chosen, "turn_check": tc,
                "fail": None if chosen else ("no path above MIN_CLEAR" if tc is None else "turn sweep")}

    # ---- B receives at +x ----------------------------------------------------------------------------------------
    def b_receive(self, qA, recv_gid):
        base, thr = self.a_grasp_alone(qA)
        axis = {"y+y": "y", "y-y": "y", "y+z": "z", "y-z": "z"}[recv_gid.rsplit(":", 1)[1]]
        per_depth, ok = {}, True
        for k, dep in TT.DEPTHS.items():
            qh = self.b_conf(recv_gid, dep)
            if not qh:
                return {"recv": recv_gid, "pad_axis": axis, "ok": False, "fail": f"hold IK ({k})"}
            q_r = self.q_pre.copy()                  # B rolls J7 at its pre-grasp to the hold grasp's roll
            q_r[6] = qh["q"][6]
            path = [self.q_pre, q_r, qh["q"]]
            per = self.sweep_B(path, qA)
            per_depth[k] = {c_: float(per[c_]) for c_ in TT.BLOCKING}
            ok &= all(per[c_] >= POSE_CLEAR for c_ in TT.BLOCKING)
        return {"recv": recv_gid, "pad_axis": axis, "thresholds": thr, "line_min": per_depth, "ok": bool(ok),
                "fail": None if ok else "B approach line"}

    # ---- the whole plan --------------------------------------------------------------------------------------------
    def compile(self, steps):
        """steps: planner.plan(...)["steps"]. Returns {"ops": [...], "fail": None | {...}, "search": {...}}.

        Depth-first over A's IK branches: at each A receive and carry the passing alternatives (distinct end postures,
        same thresholds) are tried best first, so the first branch tried is the greedy (tour_plan) choice. A step's
        feasibility depends on A's branch, not only on the planner's edge. Failed (step, branch) pairs are memoised."""
        qA = np.array(self.sol["A"]["q"])            # A at G2 (the sim's arm-A posture)
        self._memo, self._deep, self._nodes = set(), None, 0
        res = self._dfs(steps, 0, qA, {"kind": "fk", "q": qA.tolist()}, [])
        if res is None:
            i, ops, fail = self._deep
            res = {"ops": ops, "fail": fail}
        elif res["fail"] is None:                    # P1: A's run-time joint chain must be continuous (compile failure)
            cf = continuity_fail(continuity_violations(res["ops"], qA))
            if cf is not None:
                res["fail"] = cf
        res["search"] = {"expansions": self._nodes, "dead_ends": len(self._memo)}
        res["carry_stand_gate_mm"] = self.stand_gate_mm      # P-188 G-1 c, recorded in every compiled plan
        return res

    def _dead(self, i, ops, fail, key):
        self._memo.add(key)
        if fail is not None and (self._deep is None or i >= self._deep[0]):
            self._deep = (i, ops, fail)
        return None

    def _dfs(self, steps, i, qA, nomA, ops):
        if i == len(steps):
            return {"ops": ops, "fail": None}
        key = (i, tuple(np.round(qA, 1)))
        if key in self._memo or self._nodes >= MAX_EXPANSIONS:
            return None
        self._nodes += 1
        st = steps[i]
        e = st["edge"]
        if st["kind"] == "turn":
            _, a_gid, t_gid, q = e
            side = st["face_dir"]
            r = self.turn_x(qA, t_gid, q) if side == "+x" else self.turn_y(qA, side, t_gid, q)
            op = {"op": "turn", "move": st["move"], "side": side, "A_gid": a_gid, "nomA": nomA, "plan": r}
            if r["chosen"] is None:
                return self._dead(i, ops + [op], {"step": i, "kind": "turn", "why": r["fail"]}, key)
            return self._dfs(steps, i + 1, qA, nomA, ops + [op]) or self._dead(i, ops, None, key)
        if st["kind"] == "handoff" and e[1] == "A":
            r = self.b_receive(qA, e[4])
            op = {"op": "b_receive", "pad_axis": r["pad_axis"], "A_gid": e[2], "B_gid": e[4], "nomA": nomA, "plan": r}
            if not r["ok"]:
                return self._dead(i, ops + [op], {"step": i, "kind": "b_receive", "why": r["fail"]}, key)
            return self._dfs(steps, i + 1, qA, nomA, ops + [op]) or self._dead(i, ops, None, key)
        if st["kind"] == "handoff":
            r = self.transit(qA, e[4], e[2])
            kind, qk = "a_receive", "q_grasp"
            mk = lambda c: {"op": "a_receive", "A_gid": e[4], "B_gid": e[2],
                            "nomA": {"kind": "pose", "p": c["p_grasp"], "R": c["R_grasp"]} if c else nomA}
        elif st["kind"] == "reorient":
            if e[1] != "A":
                return self._dead(i, ops, {"step": i, "kind": "reorient", "why": "only A carries (D26)"}, key)
            Qc = np.array(st["R_after"]) @ np.array(st["R_before"]).T
            r = self.carry(qA, e[2], e[3], Qc)
            kind, qk = "carry", "q_end"
            mk = lambda c: {"op": "carry", "A_gid": e[3], "nomA": {"kind": "fk", "q": c["q_end"]} if c else nomA}
        else:
            raise ValueError(st)
        alts = r.pop("alts", [])
        if r["chosen"] is None:
            return self._dead(i, ops + [{**mk(None), "plan": r}], {"step": i, "kind": kind, "why": r["fail"]}, key)
        for n, c in enumerate(alts):
            op = {**mk(c), "plan": {**r, "chosen": c, "branch": n, "n_branches": len(alts)}}
            out = self._dfs(steps, i + 1, np.array(c[qk]), op["nomA"], ops + [op])
            if out is not None:
                return out
        return self._dead(i, ops, None, key)


MAX_EXPANSIONS = 400


def plan_for(moves: str, allowed: str | None):
    B, G, start = PL.load("coax")
    RUN = PL.run_edges()
    allow = None
    if allowed:
        cov = json.loads((HERE / "results" / "coverage_coax_L6.json").read_text(encoding="utf-8"))
        k = int(allowed.lstrip("k"))
        allow = RUN | {tuple(int(x) if x.isdigit() else x for x in e) for e, _ in cov["greedy_order"][:k]}
    p = PL.plan(B, G, start, parse(moves), allowed=allow)
    return p, RUN


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--moves", required=True)
    ap.add_argument("--allowed", default="k8", help="'k8': run edges + the first 8 of coverage_coax_L6; '' = any")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t = time.perf_counter()
    p, RUN = plan_for(a.moves, a.allowed)
    out = {"meta": {"moves": a.moves, "allowed": a.allowed, "note": "static kinematics; UNSCORED; P-179 3b"}}
    if p is None:
        out.update({"plan": None, "fail": {"kind": "graph", "why": "no plan over the allowed edges"}})
    else:
        c = Compiler().compile(p["steps"])
        out.update({"plan_cost": p["cost"], "steps": p["steps"],
                    "unrun_edges": [list(map(str, s["edge"])) for s in p["steps"] if s["edge"] not in RUN], **c})
    out["meta"]["runtime_s"] = round(time.perf_counter() - t, 1)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print("COMPILED", a.moves, "cost", out.get("plan_cost"), "ops", len(out.get("ops", [])), "fail", out.get("fail"),
          f"{out['meta']['runtime_s']} s", flush=True)


if __name__ == "__main__":
    main()
