"""D62: the gaps along every arm path of the G4 plans, measured again (UNSCORED; DEVELOPMENT; 2026-12-24). Static geometry: positions and distances; ``mj_step`` raises an error; no render; nothing outside this folder is written.

  python -B clearance_remeasure.py measure --code CODE --plans pilot_d10 [--only 528145,...] --out FILE
  python -B clearance_remeasure.py stand   --code CODE --plans pilot_d10 pilot_r2 pilot_r3 --out FILE        the stand beside arm A's moves without the cube
  (the report over all files: clearance_report.py)

Why: D22's ``reach.py`` sets ``geom_margin`` after the model is compiled but not ``body_margin``. MuJoCo 4.0.1 then drops pairs of parts whose boxes do not touch before it measures them, so the contact list misses near misses.
Between two boxes the contact list also gives wrong gaps. The compiler (D28 ``compile.py``) and the carry's stand gate (D33) read that contact list.

Two values for every path, at the same samples:
  believed   what the compiler's own ``check`` says (its scene, its code, unchanged), at ITS samples, and once more at the finer ones
  real       ``mj_geomDistance`` asked for every pair of parts that the compiler's classes contain; a pair is left out only if the spheres around the two parts are further apart than the smallest gap so far
Shapes are those of the compiler's scene: collision meshes as hulls; the finger meshes as extra hulls ("finger_hull_cube", not a reason to refuse a path there and not one here).

Paths, in the order in which the arms are there:
  a_receive  the transit of arm A (open), arm B holds; plus, not looked at by the compiler: A's way back from its old grasp (40 mm) and its last 40 mm to the new grasp
  carry      arm A with the cube, arm B parked; also the distance to the lowered stand
  turn       B's way to the turn pose and the turn itself (turning layer turns with B)
  b_receive  B's roll at the pre-grasp and its line to the grasp
Samples: at most 0.01 rad per joint between two waypoints (the compiler's step); carries too, where the compiler looked only at 37 waypoints up to 0.1 rad apart; the turn every 10 degrees (compiler: 30).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("what", choices=["measure", "stand"])
ap.add_argument("--code", type=Path, required=True)
ap.add_argument("--plans", nargs="*", default=[])
ap.add_argument("--only", default="")
ap.add_argument("--out", type=Path, required=True)
FAR = 0.060                                                     # m, as the compiler: 60 means 60 or more
CLASSES = ("arm_arm", "robot_table", "self_A", "self_B", "robot_cube", "finger_hull_cube", "robot_stand")
LIMIT = {"transit": 0.015, "self": 0.010, "carry": 0.010, "stand": 0.010}      # transit.py 37, tour_plan.py 40 and 43, compile.py CARRY_STAND_GATE_MM


def load(code: Path):
    sys.path[:0] = [str(code / "src"), str(code / "experiments/D28_g4_planner"), str(code / "experiments/D33_edge_precheck")]
    import compile as CP
    import precheck as PC
    return CP, PC


class Real:
    """Smallest true distance per class over all poses since ``start``."""

    def __init__(self, sc, mujoco):
        self.sc, self.mj, m = sc, mujoco, sc.m
        solid = [g for g in range(m.ngeom) if m.geom_contype[g] or m.geom_conaffinity[g]]
        own, link = sc.owner, sc.link
        self.pairs = {"arm_arm": [(a, b) for a in solid if own[a] == "A" for b in solid if own[b] == "B"]}
        # parts that move as one with a neighbour in the chain touch by design; MuJoCo never compares them (e.g. link 6 and the gripper's base, which is fixed to link 7)
        weld = m.body_weldid
        up = lambda b: int(weld[m.body_parentid[weld[b]]])  # noqa: E731
        near = lambda a, b: weld[a] == weld[b] or up(a) == weld[b] or up(b) == weld[a]  # noqa: E731
        for s in ("A", "B"):
            G = [g for g in solid if own[g] == s]
            self.pairs[f"self_{s}"] = [(a, b) for i, a in enumerate(G) for b in G[i + 1:] if not (link[a] == 8 and link[b] == 8 or abs(link[a] - link[b]) < 2 or near(m.geom_bodyid[a], m.geom_bodyid[b]))]
        arms = [g for g in solid if own[g] in ("A", "B")]
        self.arms = arms
        table = [g for g in solid if own[g] == "table"][0]
        base = {m.body(n).id for n in ("link_base", "B_link_base")}
        self.pairs["robot_table"] = [(a, table) for a in arms if m.geom_bodyid[a] not in base]
        stand = [g for g in range(m.ngeom) if own[g] == "stand"]
        self.pairs["robot_stand"] = [(a, stand[0]) for a in arms if not sc.finger[a]] if stand else []
        self.cubes = {n: m.geom(n).id for n in ("cube_full", "cube_held", "cube_layer")}
        self.table, self.r = table, np.array(m.geom_rbound)
        self.asked = 0

    def start(self):
        self.best = {c: (FAR, None) for c in CLASSES}

    def look(self, roles: dict, corotating: str | None = None, at=None, stand: bool = False) -> None:
        sc, m, d = self.sc, self.sc.m, self.sc.d
        P = dict(self.pairs)
        if not stand:
            P["robot_stand"] = []
        P["robot_cube"], P["finger_hull_cube"] = [], []
        for name, c in self.cubes.items():
            if d.geom_xpos[c][2] > 10:
                continue
            for g in self.arms:
                arm = sc.owner[g]
                if name == "cube_layer" and arm == corotating or sc.pad[g] and roles.get(arm) == "grasp":
                    continue
                P["finger_hull_cube" if sc.finger[g] and roles.get(arm) == "grasp" else "robot_cube"].append((g, c))
        X = d.geom_xpos
        for k, L in P.items():
            if not L:
                continue
            I = np.array(L)
            if k == "robot_table":
                low = X[I[:, 0], 2] - X[self.table, 2] - self.r[I[:, 0]]
            else:
                low = np.linalg.norm(X[I[:, 0]] - X[I[:, 1]], axis=1) - self.r[I[:, 0]] - self.r[I[:, 1]]
            for i in np.argsort(low):
                b = self.best[k][0]
                if low[i] >= b:
                    break
                self.asked += 1
                v = float(self.mj.mj_geomDistance(m, d, int(I[i, 0]), int(I[i, 1]), b if b > 0 else 0.0, None)) if b > 0 else float(self.mj.mj_geomDistance(m, d, int(I[i, 0]), int(I[i, 1]), 0.0, None))
                if v < b:
                    self.best[k] = (v, {"parts": [self.name(I[i, 0]), self.name(I[i, 1])], "geoms": [int(I[i, 0]), int(I[i, 1])], "at": at})

    def name(self, g) -> str:
        m = self.sc.m
        return f"{m.body(m.geom_bodyid[g]).name}/{m.geom(g).name or 'mesh'}"


def fine(a, b, step):
    n = max(2, int(np.ceil(np.max(np.abs(b - a)) / step)) + 1)
    return [a + s * (b - a) for s in np.linspace(0, 1, n)]


class Measure:
    def __init__(self, code: Path):
        import mujoco

        def no_step(*_a, **_k):
            raise RuntimeError("static geometry only")
        mujoco.mj_step = mujoco.mj_step1 = mujoco.mj_step2 = no_step
        self.CP, self.PC = load(code)
        self.mj, self.RC, self.TT = mujoco, self.CP.RC, self.CP.TT
        self.c = self.CP.Compiler()
        self.sc = self.PC.StandScene(self.c.G, "p97", "c1")
        self.sc.set_cube("full")
        self.c.sc = self.sc                                         # the compiler's sweeps on the same scene with the stand beside it, which its check does not look at
        self.real = Real(self.sc, mujoco)
        self.step = self.TT.STEP_RAD
        self.poses = 0

    # one path: believed and real at the same poses
    def begin(self):
        self.real.start()
        self.bel = {c: FAR for c in CLASSES}

    def pose(self, roles, corotating=None, at=None, stand=False):
        r = self.sc.check(roles, corotating=corotating)                    # kinematics and contact list, the compiler's own code
        for c in CLASSES[:-1]:
            self.bel[c] = min(self.bel[c], float(r[c]))
        if stand:
            s = self.sc.stand_dist()
            self.bel["robot_stand"] = min(self.bel["robot_stand"], float(min(s["A_no_hull"], s["B"])))
        self.real.look(roles, corotating, at, stand)
        self.poses += 1

    def end(self, **about) -> dict:
        out = {**about, "believed_mm": {k: round(1e3 * v, 3) for k, v in self.bel.items()}, "real_mm": {k: round(1e3 * v[0], 3) for k, v in self.real.best.items()},
               "where": {k: v[1] for k, v in self.real.best.items() if v[1]}}
        return out

    def arm_path(self, arm, path, other, q_other, hand, hand_other, roles, name, **about):
        sc = self.sc
        sc.set_cube("full")
        sc.set_arm(other, q_other, hand_other)
        self.begin()
        for j, (a, b) in enumerate(zip(path[:-1], path[1:])):
            for i, q in enumerate(fine(np.asarray(a, float), np.asarray(b, float), self.step)):
                sc.set_arm(arm, q, hand)
                self.pose(roles, at=[name, j, i])
        return self.end(path=name, **about)

    def line_a(self, q0, back: float):
        """Arm A along its own approach axis, 40 mm; joints."""
        p, R = self.TT.fk(self.c.mA, self.c.dA, q0)
        return self.c.a_line(q0, p, R, p + back * R[:, 2])

    def op(self, o: dict, qA: np.ndarray):
        """(rows, arm A's joints afterwards)."""
        CP, TT, RC, c, sc = self.CP, self.TT, self.RC, self.c, self.sc
        ch, rows = (o.get("plan") or {}).get("chosen"), []
        if o["op"] == "a_receive":
            W = [np.array(q, float) for q in ch["waypoints"]]
            for k, dep in TT.DEPTHS.items():
                qB = c.b_conf(o["B_gid"], dep)["q"]
                rows.append(self.arm_path("A", W, "B", qB, "open", "closed", {"A": "free", "B": "grasp"}, "transit", hold=k, stored=ch["per_class_min"]))
                for name, q0, back in (("A leaves its old grasp", qA, -RC.APPROACH), ("A goes to its new grasp", np.array(CP.unwind_to(ch["q_grasp"], ch["q_app"]), float), -RC.APPROACH)):
                    L = self.line_a(q0, back)
                    if L is None:
                        rows.append({"path": name, "hold": k, "no_ik": True})
                        continue
                    rows.append(self.arm_path("A", L, "B", qB, "open", "closed", {"A": "grasp", "B": "grasp"}, name, hold=k))
            return rows, np.array(CP.unwind_to(ch["q_grasp"], ch["q_app"]), float)
        if o["op"] == "carry":
            W = [np.array(q, float) for q in ch["waypoints"]]
            p0, R0 = TT.fk(c.mA, c.dA, W[0])
            C = c.G["C"]
            for k, dep in TT.DEPTHS.items():
                qb, _ = c.b_away(dep)
                for name, step in (("carry", self.step), ("carry, only the compiler's 37 points", None)):
                    sc.set_arm("B", qb, "open")
                    self.begin()
                    P = [(j, i, q) for j, (a, b) in enumerate(zip(W[:-1], W[1:])) for i, q in enumerate(fine(a, b, step))] if step else [(j, 0, q) for j, q in enumerate(W)]
                    for j, i, q in P:
                        p, R = TT.fk(c.mA, c.dA, q)
                        Q = R @ R0.T
                        sc.set_cube("full")
                        sc.d.mocap_pos[sc.mocap["cube_full"]] = p + Q @ (C - p0)
                        sc.d.mocap_quat[sc.mocap["cube_full"]] = RC.quat_of(Q)
                        sc.set_arm("A", q, "closed")
                        self.pose({"A": "grasp", "B": "free"}, at=[name, j, i], stand=True)
                    rows.append(self.end(path=name, hold=k, stored={**ch["per_class"], "robot_stand": ch.get("stand_clear_no_hull_m")}))
            sc.set_cube("full")
            return rows, W[-1]
        if o["op"] == "b_receive":
            for k, dep in TT.DEPTHS.items():
                qh = c.b_conf(o["B_gid"], dep)["q"]
                qr = c.q_pre.copy()
                qr[6] = qh[6]
                rows.append(self.arm_path("B", [c.q_pre, qr, qh], "A", qA, "open", "closed", {"A": "grasp", "B": "free"}, "B's line to its grasp", hold=k, stored=o["plan"]["line_min"][k]))
            return rows, qA
        # turn
        if o["side"] == "+x":
            g = c.grasps[o["plan"]["turn_grasp"]]
            ph = g["p"] + (CP.TU.INSERTION_U - TT.DEPTHS["c1"]) * np.array([1.0, 0, 0])
            L = c.b_line(c.q_pre, c.p_pre, c.Rh, ph)
            rows.append(self.arm_path("B", L, "A", qA, "open", "closed", {"A": "grasp", "B": "free"}, "B's line to the turn", stored=o["plan"]["approach_line_min"]))
            qg, R = L[-1], c.Rh
        else:
            W = [np.array(q, float) for q in ch["waypoints"]]
            n = next(len(v) for v in c.outs.values())                                        # the first part leads away from the pre-grasp, the last one in; the compiler applies its 15 mm to the middle
            parts = (("B leaves its pre-grasp", W[:n]), ("B's way to the turn", W[n - 1:n + 1]), ("B goes in", W[n:]))
            rows += [self.arm_path("B", w, "A", qA, "open", "closed", {"A": "grasp", "B": "free"}, name, stored={"clear_m": ch["clear_m"]} if name == "B's way to the turn" else None) for name, w in parts]
            qg, R = np.array(ch["q_grasp"], float), np.array(ch["R_grasp"])
            p = np.array(ch["p_grasp"], float)
            L = c.b_line(np.array(ch["q_app"], float), p - RC.APPROACH * R[:, 2], R, p)
            rows.append(self.arm_path("B", L, "A", qA, "open", "closed", {"A": "grasp", "B": "free"}, "B's last 40 mm to the turn") if L else {"path": "B's last 40 mm to the turn", "no_ik": True})
        sc.set_arm("A", qA, "closed")
        sc.set_arm("B", qg, "closed")
        nf = -R[:, 2]
        sc.set_cube("split", nf)
        self.mj.mj_kinematics(sc.m, sc.d)
        R0 = sc.d.xmat[sc.gb["B"]].reshape(3, 3).copy()
        half = o["move"].endswith("2")
        self.begin()
        for ang in range(-180 if half else -90, 181 if half else 91, 10):
            q = qg.copy()
            q[6] += np.radians(ang)
            sc.set_arm("B", q, "closed")
            self.mj.mj_kinematics(sc.m, sc.d)
            sc.set_cube("split", nf, sc.d.xmat[sc.gb["B"]].reshape(3, 3) @ R0.T)
            self.pose({"A": "grasp", "B": "grasp"}, corotating="B", at=["turn", ang])
        rows.append(self.end(path="turn", stored={"sweep": min(v for a, v in o["plan"]["turn_check"]["sweep_min_clear_m"].items() if abs(int(a)) <= (180 if half else 90))}))
        sc.set_cube("full")
        return rows, qA

    # ---- the check itself -------------------------------------------------------------------------------------------------------------------------------
    def test(self) -> dict:
        sc, c = self.sc, self.c
        out = {}
        qA = np.array(c.sol["A"]["q"])
        for name, depth, gid in (("pads of both arms on one face, 25 mm deep: 56.8 - 30 - 25 mm", 0.025, "COAX-c1:n+x:y+y"), ("the same, 30 mm deep: in each other", 0.030, "COAX-c1:n+x:y+y"), ("pads across, one layer: free", 0.014, "COAX-c1:n+x:y+z")):
            self.begin()
            sc.set_cube("full")
            sc.set_arm("A", qA, "closed")
            sc.set_arm("B", c.b_conf(gid, depth)["q"], "closed")
            self.pose({"A": "grasp", "B": "grasp"})
            sc.m.body_margin[:] = FAR
            again = float(sc.check({"A": "grasp", "B": "grasp"})["arm_arm"])
            sc.m.body_margin[:] = 0.0
            out[name] = {"believed": round(1e3 * self.bel["arm_arm"], 2), "contact list with body_margin set": round(1e3 * again, 2), "real": round(1e3 * self.real.best["arm_arm"][0], 2)}
        # table: the lowest corner of the hull, worked out from the mesh's own points, against the direct question
        m, d, low = sc.m, sc.d, 1.0
        for g, _ in self.real.pairs["robot_table"]:
            R, x = d.geom_xmat[g].reshape(3, 3), d.geom_xpos[g]
            if m.geom_type[g] == self.mj.mjtGeom.mjGEOM_MESH:
                i = m.geom_dataid[g]
                V = m.mesh_vert[m.mesh_vertadr[i]:m.mesh_vertadr[i] + m.mesh_vertnum[i]]
                low = min(low, float((V @ R.T + x)[:, 2].min()))
            elif m.geom_type[g] == self.mj.mjtGeom.mjGEOM_BOX:
                low = min(low, float(x[2] - np.abs(R[2]) @ m.geom_size[g]))
        best = min(float(self.mj.mj_geomDistance(m, d, g, t, 1.0, None)) for g, t in self.real.pairs["robot_table"])
        out["arm to table, from the mesh points and asked directly"] = [round(1e3 * low, 2), round(1e3 * best, 2)]
        # leaving out by spheres changes nothing: all pairs asked, at one pose
        self.begin()
        self.pose({"A": "grasp", "B": "grasp"})
        full = {}
        for k in ("arm_arm", "self_A", "self_B"):
            full[k] = min([FAR] + [float(self.mj.mj_geomDistance(m, d, a, b, FAR, None)) for a, b in self.real.pairs[k]])
        out["with and without leaving pairs out by their spheres"] = {k: [round(1e3 * self.real.best[k][0], 3), round(1e3 * v, 3)] for k, v in full.items()}
        # 400 random postures of both arms: does the contact list miss any real collision?
        rng, n = np.random.default_rng(886020), dict.fromkeys(("both see it", "only the contact list", "only asked directly", "neither"), 0)
        lo, hi = np.array([-np.pi, -2.0, -np.pi, -0.19, -np.pi, -1.69, -np.pi]), np.array([np.pi, 2.0, np.pi, 3.9, np.pi, 3.14, np.pi])
        deepest, off, repaired = 0.0, [], []
        for _ in range(400):
            sc.set_arm("A", rng.uniform(lo, hi), "open")
            sc.set_arm("B", rng.uniform(lo, hi), "open")
            self.begin()
            self.pose({"A": "free", "B": "free"})
            sc.m.body_margin[:] = FAR                                                             # the one-line repair, for comparison
            again = sc.check({"A": "free", "B": "free"})
            sc.m.body_margin[:] = 0.0
            for k in ("arm_arm", "self_A", "self_B", "robot_table", "robot_cube"):
                b, r = self.bel[k], self.real.best[k][0]
                word = "both see it" if b < 0 and r <= 0 else "only the contact list" if b < 0 else "only asked directly" if r <= 0 else "neither"
                n[word] += 1
                if word == "only asked directly":
                    deepest = min(deepest, r)
                if word == "neither" and r < FAR - 1e-9:
                    off.append(1e3 * (b - r))
                    repaired.append(1e3 * (float(again[k]) - r))
        out["random postures, class by class: collisions"] = {**n, "deepest one that the contact list missed, mm": round(1e3 * deepest, 2)}
        for name, x in (("as it is", off), ("with body_margin set", repaired)):
            x = np.array(x)
            out[f"random postures without a collision, contact list {name}: minus real gap, mm"] = {"values": len(x), "more than 1 mm too large": int((x > 1).sum()), "more than 1 mm too small": int((x < -1).sum()), "smallest": round(float(x.min()), 1), "largest": round(float(x.max()), 1)}
        return out


def stand(a) -> None:
    """Only the lowered stand, for the moves of arm A without the cube: way back, transit, last 40 mm (D35 gives 12.1 mm there as the next smallest gap; no gate looks at it)."""
    M, out = Measure(a.code), {}
    M.real.pairs = {k: (v if k == "robot_stand" else []) for k, v in M.real.pairs.items()}
    M.real.arms = []
    for rd in a.plans:
        for f in sorted((a.code / "experiments/D28_g4_planner/results/compiled" / rd).glob("seq_*.json")):
            q, L = np.array(M.c.sol["A"]["q"], float), []
            for i, o in enumerate(json.loads(f.read_bytes())["ops"]):
                ch = (o.get("plan") or {}).get("chosen")
                if o["op"] == "carry":
                    q = np.array(ch["waypoints"][-1], float)
                if o["op"] != "a_receive":
                    continue
                new = np.array(M.CP.unwind_to(ch["q_grasp"], ch["q_app"]), float)
                M.sc.set_cube("full")
                M.sc.set_arm("B", M.c.b_conf(o["B_gid"], 0.014)["q"], "closed")
                for name, W in (("A leaves its old grasp", M.line_a(q, -M.RC.APPROACH)), ("transit", ch["waypoints"]), ("A goes to its new grasp", M.line_a(new, -M.RC.APPROACH))):
                    M.begin()
                    for u, v in zip(W[:-1], W[1:]):
                        for x in fine(np.asarray(u, float), np.asarray(v, float), M.step):
                            M.sc.set_arm("A", x, "open")
                            M.pose({"A": "free", "B": "grasp"}, stand=True)
                    L.append({"op": i, "path": name, "to": o["A_gid"], "believed_mm": round(1e3 * M.bel["robot_stand"], 2), "real_mm": round(1e3 * M.real.best["robot_stand"][0], 2), "where": M.real.best["robot_stand"][1]})
                q = new
            out[f"{rd}/{f.stem}"] = L
    a.out.write_text(json.dumps(out) + "\n", encoding="utf-8", newline="\n")
    flat = [x for L in out.values() for x in L]
    for name in ("A leaves its old grasp", "transit", "A goes to its new grasp"):
        R = [x for x in flat if x["path"] == name]
        m = min(R, key=lambda x: x["real_mm"])
        print(name, len(R), "believed least", min(x["believed_mm"] for x in R), "real least", m["real_mm"], m["to"], m["where"] and m["where"]["parts"], "real below 10 mm:", sum(x["real_mm"] < 10 for x in R))


def measure(a) -> None:
    t0, M = time.time(), Measure(a.code)
    out = {"what": "static geometry, no step", "step_rad": M.step, "test": M.test(), "plans": {}}
    only = {x for x in a.only.split(",") if x}
    for rd in a.plans:
        for f in sorted((a.code / "experiments/D28_g4_planner/results/compiled" / rd).glob("seq_*.json")):
            if only and f.stem.split("_")[1] not in only:
                continue
            ops, q, L = json.loads(f.read_bytes())["ops"], np.array(M.c.sol["A"]["q"], float), []
            for i, o in enumerate(ops):
                rows, q = M.op(o, q)
                L += [{"op": i, "kind": o["op"], "move": o.get("move"), "side": o.get("side"), **r} for r in rows]
            out["plans"][f"{rd}/{f.stem}"] = L
            print(rd, f.stem, len(L), "paths", M.poses, "poses", M.real.asked, "distances", round(time.time() - t0), "s", flush=True)
            a.out.write_text(json.dumps(out) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    a = ap.parse_args()
    (measure if a.what == "measure" else stand)(a)
