"""D64: the real gaps along every arm path of one compiled G4 plan (static geometry; no step, no render, no planning).

The method is that of ``experiments/D62_g4_repairs/clearance_remeasure.py`` (branch g4-repair-design, blob 2026-12-24), taken over as code and extended; P-239 asks for it. Used by ``gap_check.py``; not a program of its own.

Why not the planner's own values: D22 ``reach.py`` sets ``geom_margin`` after the model is compiled but not ``body_margin``. MuJoCo 4.0.1 then leaves out pairs of parts whose boxes do not touch, so its contact list, which the planner
reads as "gap", can miss a near part. Here ``mj_geomDistance`` is asked for every pair of parts; a pair is left out only if the spheres around the two parts are further apart than the smallest gap so far.
The planner's files are imported and used unchanged (scene, inverse kinematics, places of the grasps); its ``check`` is called only when the planner's own view is asked for as well.

Paths of an operation, in the order in which the arms are there. ``seen``: the planner looked at the path; ``new``: not among the paths measured on 2026-12-24.
  a_receive  A leaves its old grasp (not seen); A's transit; A goes to its new grasp (not seen); the hand-over; B leaves after A has taken the cube (not seen, new)
  carry      B goes up (not seen, new); the carry; B comes down (not seen, new); if B's hand is still rolled for upright pads, the carry again with that hand (not seen, new: the planner assumes the other roll)
  b_receive  B's roll and line to its grasp; the hand-over
             hand-over (not seen, new): both arms stand still at the cube; the receiving hand closes, then the giving hand opens. Between the two both are closed on the cube
  turn, +x   B's line to the turn; the turn.   turn, +y or -y   B leaves its pre-grasp; B's way to the turn; B goes in; B's last 40 mm (not seen); the turn
             after every turn B's open hand rolls back beside the cube (not seen, new; here B's fingertips count as well, because they are meant to be free)
  before a b_receive or a turn: B's hand rolls back at its pre-grasp, if it has to (not seen, new)
Aiming (P-277, P-288): the robot takes the cube with a small turn of arm A's hand at every receive directly before a half turn. The angle is the plan's own, from ``experiments/D28_g4_planner/aim.py`` and the registered numbers beside it. There the TURNED
target is measured in place of the planned one, and every path after it with arm A where it then stands. The method is that of practice round 4 (``pilot_r4/gaps_aimed.py``, ``gaps_after.py``):
  a_receive  A goes to its turned grasp (from the planned pre-grasp, as the robot does); the hand-over and B's leaving with arm A turned; arm A turns back with the cube (the re-centring before the turn: planned direction and place, only along x where it stands)
  after it   every path until arm A lets go or a carry has led it to a planned posture, twice: "turned back" (as flown) and "still turned" (the robot leaves the re-centring out if it finds an error above 5 mm; never seen so far)
A turned target counts as reached only within the tolerance at which the ROBOT stops with an error (0.01 mm, 0.001 degrees); the planner's own is ten times wider. If it is not reached, the row says so, and the rest of the plan is measured with the planned
posture, so that nothing else stays unseen.
WHERE THE CUBE THEN STANDS (second reader, 2026-12-30; until then the cube and arm B stayed at the planned place): the turned hand grips up to 3 mm beside the plan along the world's x, and the re-centring before a turn or before arm B receives leaves x out
(seq_tour.py, recentre, skip_x). So the cube stands off by the same amount (``cube_x_mm`` in the rows), and the robot sends arm B there: its line to a grasp, the turn, the open hand, the hand-over (turn, turn_y, b_receive: "cube_from_A(nomA) - C"). That is measured
until a carry has led arm A to a planned posture, or until arm B, which then holds the cube, has centred it again before arm A receives (a path of its own: "B centres the cube"). "Still turned": the cube stands at its planned place, as the robot believes.
NOT measured, because no plan holds it: what the arms miss their targets by. In round 4 the robot's own estimate of the cube's place at the 27 aimed turns was up to 0.95 mm off the one calculated here (mean +0.26), and at the other 33 turns up to 1.7 mm off the planned place, both along x. Also left out: the cube's own small
turn in the hand (at most 1 degree, 0.7 mm at its edge), and up to 3 mm along x in the place where arm B waits after a carry.

Samples: at most 0.01 rad per joint between two postures (the planner's step; in carries the planner looked at 37 postures only); the turn every 10 degrees (planner: 30), the open hand every 5. Both senses of a turn are measured, as the planner does; a tour uses one of them.
"""
from __future__ import annotations

import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np

FAR = 0.060                                                     # m, as the planner: 60 mm means 60 or more
JUDGED = ("arm_arm", "robot_table", "self_A", "self_B", "robot_cube", "robot_stand", "cube_table", "cube_stand")
CLASSES = JUDGED + ("finger_hull_cube",)                        # the last one: the extra hull of the own finger beside the cube it grips; never judged
PLANNER = ("arm_arm", "robot_table", "self_A", "self_B", "robot_cube")
TURN_DEG, OPEN_DEG = 10, 5
TURNED, BACK, STILL = "turned", "turned back", "still turned"   # where arm A's hand is, in the rows that belong to an aimed receive
REACH_M, REACH_DEG = 1e-5, 1e-3                                 # handoff.py, a_ik_local: beyond this the robot's own program stops with an error
JUMP_RAD = 0.2                                                  # as compile.py CONTINUITY_TOL: a path that begins further than this from where the arm is, is named


def load(code: Path):
    """The planner's own modules of the given code folder, unchanged."""
    sys.path[:0] = [str(code / "src"), str(code / "experiments/D28_g4_planner"), str(code / "experiments/D33_edge_precheck")]
    import aim as AM
    import compile as CP
    import precheck as PC
    return CP, PC, AM


def no_step(mujoco) -> None:
    def refuse(*_a, **_k):
        raise RuntimeError("static geometry only: no simulation step here")
    mujoco.mj_step = mujoco.mj_step1 = mujoco.mj_step2 = mujoco.mj_forward = refuse


def fine(a, b, step: float) -> list:
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(2, int(np.ceil(np.max(np.abs(b - a)) / step)) + 1)
    return [a + s * (b - a) for s in np.linspace(0, 1, n)]


def carry_from(W: list, qA, aimed: bool) -> tuple[list, float]:
    """(the carry's postures, how far its first one is from where arm A stands). After an aimed receive arm A stands a little beside the plan and the carry leads it from there; a first posture that is far away (a whole joint turn) stays and is named."""
    jump = float(np.max(np.abs(np.asarray(W[0], float) - qA)))
    return ([np.asarray(qA, float), *W[1:]], 0.0) if aimed and jump <= JUMP_RAD else (W, jump)


def mark(rows: list, about: dict | None, posture: str) -> list:
    """Says in every row to which aimed receive it belongs and where arm A's hand is."""
    return rows if about is None else [{**r, "aim": {"receive": about["receive"], "hand_deg": about["hand_deg"], "arm_A": posture, "cube_x_mm": round(1e3 * float(about["cube_x"]), 3) if posture == BACK else 0.0}} for r in rows]


HAND_OVER = "hand-over: one hand closes, the other opens"
OPEN_HAND = "B's open hand rolls back after the turn"


def hand_over(opened: float, closed: float, step: float) -> list:
    """(what happens, finger joint of the receiving hand, of the giving hand), in order. The posture with both hands closed is in it, as the end of the first part and the beginning of the second."""
    way = [float(opened), *(float(x[0]) for x in fine([opened], [closed], step)[1:-1]), float(closed)]          # both ends exact
    return [("receiver closes", x, closed) for x in way] + [("giver opens", closed, x) for x in way[::-1]]


class Real:
    """Smallest true distance per class over all postures since ``start``."""

    def __init__(self, sc, mujoco):
        self.sc, self.mj, m = sc, mujoco, sc.m
        solid = [g for g in range(m.ngeom) if m.geom_contype[g] or m.geom_conaffinity[g]]
        own, link = sc.owner, sc.link
        self.pairs = {"arm_arm": [(a, b) for a in solid if own[a] == "A" for b in solid if own[b] == "B"]}
        # parts that move as one with a neighbour in the chain touch by design; MuJoCo never compares them
        weld = m.body_weldid

        def up(b):
            return int(weld[m.body_parentid[weld[b]]])

        def near(a, b):
            return weld[a] == weld[b] or up(a) == weld[b] or up(b) == weld[a]
        for s in ("A", "B"):
            G = [g for g in solid if own[g] == s]
            self.pairs[f"self_{s}"] = [(a, b) for i, a in enumerate(G) for b in G[i + 1:]
                                       if not (link[a] == 8 and link[b] == 8 or abs(link[a] - link[b]) < 2 or near(m.geom_bodyid[a], m.geom_bodyid[b]))]
        self.arms = [g for g in solid if own[g] in ("A", "B")]
        self.table = [g for g in solid if own[g] == "table"][0]
        self.stand = [g for g in range(m.ngeom) if own[g] == "stand"][0]
        base = {m.body(n).id for n in ("link_base", "B_link_base")}
        self.pairs["robot_table"] = [(a, self.table) for a in self.arms if m.geom_bodyid[a] not in base]
        self.pairs["robot_stand"] = [(a, self.stand) for a in self.arms if not sc.finger[a]]
        self.cubes = {n: m.geom(n).id for n in ("cube_full", "cube_held", "cube_layer")}
        self.r = np.array(m.geom_rbound)
        self.asked = 0
        self.start()

    def start(self) -> None:
        self.best = {c: (FAR, None) for c in CLASSES}
        self.bare = {c: FAR for c in CLASSES}                                   # the same without the extra hulls around the fingers, which the simulation does not have

    def look(self, roles: dict, corotating: str | None = None, at=None) -> None:
        sc, m, d = self.sc, self.sc.m, self.sc.d
        P = dict(self.pairs)
        for k in ("robot_cube", "finger_hull_cube", "cube_table", "cube_stand"):
            P[k] = []
        for name, c in self.cubes.items():
            if d.geom_xpos[c][2] > 10:                                      # put away by the planner's scene
                continue
            P["cube_table"].append((c, self.table))
            P["cube_stand"].append((c, self.stand))
            for g in self.arms:
                arm = sc.owner[g]
                if name == "cube_layer" and arm == corotating or sc.pad[g] and roles.get(arm) == "grasp":
                    continue
                P["finger_hull_cube" if sc.finger[g] and roles.get(arm) == "grasp" else "robot_cube"].append((g, c))
        X = d.geom_xpos
        for k, L in P.items():
            if not L:
                continue
            i = np.array(L)
            if k.endswith("table"):
                low = X[i[:, 0], 2] - X[self.table, 2] - self.r[i[:, 0]]
            else:
                low = np.linalg.norm(X[i[:, 0]] - X[i[:, 1]], axis=1) - self.r[i[:, 0]] - self.r[i[:, 1]]
            for j in np.argsort(low):
                g, h = int(i[j, 0]), int(i[j, 1])
                b, bare, hull = self.best[k][0], self.bare[k], sc.finger[g] or sc.finger[h]
                if low[j] >= bare:                                                  # never smaller than b
                    break
                if hull and low[j] >= b:
                    continue
                self.asked += 1
                v = float(self.mj.mj_geomDistance(m, d, g, h, max(b if hull else bare, 0.0), None))
                if v < b:
                    self.best[k] = (v, (g, h, at))
                if not hull and v < bare:
                    self.bare[k] = v

    def name(self, g: int) -> str:
        """Body, and the part's own name if it has one; a mesh stays "mesh" (no private file names)."""
        m = self.sc.m
        return f"{m.body(m.geom_bodyid[g]).name}/{m.geom(g).name or 'mesh'}" + (" (extra hull)" if self.sc.finger[g] else "")


class Measure:
    def __init__(self, code: Path, planner_view: bool = False, aim: bool = True):
        import mujoco
        no_step(mujoco)
        self.CP, self.PC, self.AM = load(code)
        self.AM.numbers()                                                       # read now, so that the checksums cover the file; refuses one that is not registered
        self.aim_numbers_sha256, self.with_aim = self.AM.NUMBERS_SHA256, aim
        self.mj, self.RC, self.TT = mujoco, self.CP.RC, self.CP.TT
        self.c = self.CP.Compiler()
        self.sc = self.PC.StandScene(self.c.G, "p97", "c1")
        self.sc.set_cube("full")
        self.real, self.step, self.poses, self.planner_view = Real(self.sc, mujoco), self.TT.STEP_RAD, 0, planner_view
        assert self.sc.G is self.c.G                                             # one place for the cube, in the scene and in the kinematics
        self.cube_x, self.rest_x = 0.0, 0.0                                     # how far the cube, and arm B at its pre-grasp, stand off along x (after an aimed receive)
        self.start_A = np.array(self.c.sol["A"]["q"], float)
        self.limits = {"transit": self.TT.MIN_CLEAR, "transit, an arm to itself": self.TT.MIN_CLEAR - self.CP.TP.SELF_CREDIT, "carry": self.CP.TP.CARRY_MIN_CLEAR, "carry, arm to stand": self.CP.CARRY_STAND_GATE_MM / 1e3}

    def model_bytes(self) -> bytes:
        """The scene as MuJoCo has it (all shapes included), for the checksum."""
        n = self.mj.mj_sizeModel(self.sc.m)
        buf = np.zeros(n, np.uint8)
        self.mj.mj_saveModel(self.sc.m, None, buf)
        return buf.tobytes()

    # ---- one path -------------------------------------------------------------------------------------------------------------------------------------------
    def begin(self) -> None:
        self.real.start()
        self.view = {c: FAR for c in PLANNER + ("robot_stand",)}
        self.n = 0

    def pose(self, roles: dict, corotating=None, at=None) -> None:
        if self.planner_view:
            r = self.sc.check(roles, corotating=corotating)                    # the planner's own code, unchanged
            s = self.sc.stand_dist()
            for c in PLANNER:
                self.view[c] = min(self.view[c], float(r[c]))
            self.view["robot_stand"] = min(self.view["robot_stand"], float(min(s["A_no_hull"], s["B"])))
        else:
            self.mj.mj_kinematics(self.sc.m, self.sc.d)
        self.real.look(roles, corotating, at)
        self.poses += 1
        self.n += 1

    def end(self, path: str, limits: dict | None = None, stored: dict | None = None, seen: bool = True, new: bool = False, hold=None, start_jump=0.0) -> dict:
        def mm(v):
            return None if v is None else round(1e3 * float(v), 3)
        out = {"path": path, "grip_depth": hold, "planner_looked": seen, "new": new, "postures": self.n, "real_mm": {k: mm(v[0]) for k, v in self.real.best.items()}, "without_extra_hull_mm": {k: mm(v) for k, v in self.real.bare.items()},
               "where": {k: {"parts": [self.real.name(v[1][0]), self.real.name(v[1][1])], "at": v[1][2]} for k, v in self.real.best.items() if v[1]},
               "limit_mm": {k: mm(v) for k, v in (limits or {}).items()}, "stored_mm": {k: mm(v) for k, v in (stored or {}).items() if v is not None}, "start_jump_rad": round(float(start_jump), 4)}
        if self.planner_view:
            out["planner_view_mm"] = {k: mm(v) for k, v in self.view.items()}
        return out

    def arm_path(self, arm, path, other, q_other, hand, hand_other, roles, name, **about) -> dict:
        self.sc.set_cube("full")
        self.sc.set_arm(other, q_other, hand_other)
        self.begin()
        for j, (a, b) in enumerate(zip(path[:-1], path[1:])):
            for i, q in enumerate(fine(a, b, self.step)):
                self.sc.set_arm(arm, q, hand)
                self.pose(roles, at=[j, i])
        return self.end(name, **about)

    def hand_over(self, receiver, q_receiver, giver, q_giver, hold) -> dict:
        sc = self.sc
        sc.set_cube("full")
        self.begin()
        for i, (what, a, b) in enumerate(hand_over(sc.th_open, sc.th_closed, self.step)):
            for arm, q, joint in ((receiver, q_receiver, a), (giver, q_giver, b)):
                sc.set_arm(arm, q, "closed")
                sc.d.qpos[sc.qg[arm]] = joint                                           # all joints of the hand together, as the planner's scene sets them
            self.pose({"A": "grasp", "B": "grasp"}, at=[what, i])
        return self.end(HAND_OVER, hold=hold, seen=False, new=True)

    def aimed(self, ops: list) -> dict:
        """{number of the receive: turn of arm A's hand in degrees}, by the robot's own program."""
        return self.AM.angles(ops)[0] if self.with_aim else {}

    @contextmanager
    def standing(self, x: float):
        """The cube stands ``x`` metres beside its planned place along the world's x, and arm B's grasps at the cube with it. Nothing else moves."""
        G, C, grasps, v = self.c.G, self.c.G["C"], self.c.grasps, np.array([x, 0.0, 0.0])
        if x:
            G["C"], self.c.grasps, self.cube_x = C + v, {k: {**g, "p": g["p"] + v} for k, g in grasps.items()}, x
        try:
            yield
        finally:
            G["C"], self.c.grasps, self.cube_x = C, grasps, 0.0

    def b_pre(self, x: float) -> np.ndarray:
        """Arm B's joints at its pre-grasp, ``x`` metres further out."""
        if not x:
            return self.c.q_pre.copy()
        L = self.b_line_from(self.c.q_pre, [x, 0, 0])
        if L is None:
            raise ValueError("arm B's pre-grasp cannot be reached beside the plan")
        return L[-1]

    def turned_target(self, ch: dict, hand: list) -> tuple[dict | None, str | None]:
        """Arm A's joints on its way to the turned target ("in", from the planned pre-grasp) and after it has turned back ("back"), or what cannot be reached."""
        c, TT, RC = self.c, self.TT, self.RC
        p, R = np.array(ch["p_grasp"], float), np.array(ch["R_grasp"], float)
        p1, R1 = self.AM.turned(p, R, c.G["C"], hand)

        def to(p_, R_, seed):
            q, ep, er = TT.LY.ik(c.mA, c.dA, "xarm_gripper_base_link", p_, R_, [seed])
            return None if q is None or ep >= REACH_M or er >= REACH_DEG else q
        way = [np.asarray(ch["q_app"], float)]
        for s in np.linspace(0, 1, 6):
            q = to(p1 - (1 - s) * RC.APPROACH * R1[:, 2], R1, way[-1])
            if q is None:
                return None, "the turned target"
            way.append(q)
        back = to(np.array([p1[0], p[1], p[2]]), R, way[-1])
        return ({"in": way, "back": back, "cube_x": float(p1[0] - p[0])}, None) if back is not None else (None, "the way back to the planned direction")

    def turns_back(self, q0, q1, qB, hold) -> dict:
        """Arm A with the cube from the turned posture to the planned direction; B open at its pre-grasp, its hand as it is."""
        sc, C = self.sc, self.c.G["C"]
        p0, R0 = self.TT.fk(self.c.mA, self.c.dA, q0)
        sc.set_cube("full")
        sc.set_arm("B", qB, "open")
        self.begin()
        for i, q in enumerate(fine(q0, q1, self.step)):
            p, R = self.TT.fk(self.c.mA, self.c.dA, q)
            sc.set_cube("full")
            sc.d.mocap_pos[sc.mocap["cube_full"]] = p + R @ R0.T @ (C - p0)
            sc.d.mocap_quat[sc.mocap["cube_full"]] = self.RC.quat_of(R @ R0.T)
            sc.set_arm("A", q, "closed")
            self.pose({"A": "grasp", "B": "free"}, at=[0, i])
        sc.set_cube("full")
        return self.end("arm A turns back with the cube", hold=hold, seen=False, new=True)

    def line_a(self, q0, back: float):
        """Arm A along its own approach axis; joints, or None."""
        p, R = self.TT.fk(self.c.mA, self.c.dA, q0)
        return self.c.a_line(q0, p, R, p + back * R[:, 2])

    def b_line_from(self, q0, move):
        """Arm B from its joints ``q0`` along a straight line in the world, the hand not turning."""
        pb, Rb = self.TT.fk(self.c.mB, self.c.dB, q0)
        Y, base = self.CP.RC.TA.YAW180, np.array([self.CP.L, 0, 0])
        p, R = Y @ pb + base, Y @ Rb
        return self.c.b_line(q0, p, R, p + np.asarray(move, float))

    # ---- one plan -------------------------------------------------------------------------------------------------------------------------------------------
    def plan(self, ops: list, depths: list) -> list:
        """One row for every path of the plan. ``depths``: grip depths of B's hold to be measured."""
        rows, qA = [], self.start_A.copy()
        roll = {k: 0.0 for k in depths}                                         # B's hand at its pre-grasp against the planner's (0 = pads level), per grip depth
        self.rest_x = 0.0
        aimed, n, off = self.aimed(ops), 0, None                                # off: the aimed receive after which arm A is not yet at a planned posture again
        for i, o in enumerate(ops):
            n += o["op"] in ("a_receive", "b_receive")
            if o["op"] == "a_receive":
                new, qA, off = self.receive(o, qA, roll, depths, off, {"receive": n, "hand_deg": aimed.pop(n)} if n in aimed else None)
            else:
                with self.standing(off["cube_x"] if off else 0.0):
                    here, q1 = getattr(self, "op_" + o["op"])(o, qA, roll, depths, **({"aimed": off is not None} if o["op"] == "carry" else {}))
                new = mark(here, off, BACK)
                if off:
                    new += mark(getattr(self, "op_" + o["op"])(o, off["still"], off["roll"], depths, **({"aimed": True} if o["op"] == "carry" else {}))[0], off, STILL)
                    off = None if o["op"] == "carry" else off
                qA = q1
            rows += [{"op": i, "kind": o["op"], "move": o.get("move"), "side": o.get("side"), **r} for r in new]
        if aimed:
            raise ValueError(f"angles for receives {sorted(aimed)} that arm A does not make")
        return rows

    def receive(self, o, qA, roll, depths, off, aim):
        """(rows, arm A's posture afterwards, what stays different because of the angle). ``off``: the aimed receive whose cube arm A gave away just now; ``aim``: this receive's own angle."""
        way = what = None
        if aim:
            way, what = self.turned_target(o["plan"]["chosen"], aim["hand_deg"])
        rows, qg = self.op_a_receive(o, qA, roll, depths, off, {**aim, **way} if way else None)
        if aim and not way:
            rows.append(mark([{"path": "A goes to its turned grasp", "grip_depth": None, "out_of_reach": what}], aim, TURNED)[0])
        self.rest_x = 0.0
        return rows, qg, {**aim, "still": way["in"][-1], "roll": dict(roll), "cube_x": way["cube_x"]} if way else None

    def missing(self, name, hold=None, **k) -> dict:
        return {"path": name, "grip_depth": hold, "no_way": "the arm's joints could not be found", **k}

    def rolled(self, k, roll) -> np.ndarray:
        q = self.b_pre(self.rest_x if self.cube_x else 0.0)
        q[6] += roll[k]
        return q

    def roll_back(self, qA, roll, depths) -> list:
        """B's hand turns at its pre-grasp until the pads are level."""
        out = []
        for k in depths:
            if abs(roll[k]) > 0.1:
                out.append(self.arm_path("B", [self.rolled(k, roll), self.rolled(k, {k: 0.0})], "A", qA, "open", "closed", {"A": "grasp", "B": "free"}, "B's hand rolls back", hold=k, seen=False, new=True))
                roll[k] = 0.0
        return out

    def op_a_receive(self, o, qA, roll, depths, off=None, aim=None):
        CP, TT, RC, c = self.CP, self.TT, self.RC, self.c
        ch, rows = o["plan"]["chosen"], []
        W = [np.array(q, float) for q in ch["waypoints"]]
        qg = np.array(CP.unwind_to(ch["q_grasp"], ch["q_app"]), float)
        lim = {k: self.limits["transit, an arm to itself" if k.startswith("self") else "transit"] for k in PLANNER}
        for k in depths:
            qB = c.b_conf(o["B_gid"], TT.DEPTHS[k])["q"]
            both = {"A": "grasp", "B": "grasp"}
            for posture, q in ((STILL, off["still"]), (BACK, qA)) if off else ((None, qA),):
                L = self.line_a(q, -RC.APPROACH)
                with self.standing(off["cube_x"] if posture == BACK else 0.0):
                    qb = c.b_conf(o["B_gid"], TT.DEPTHS[k])["q"] if self.cube_x else qB
                    rows += mark([self.arm_path("A", L, "B", qb, "open", "closed", both, "A leaves its old grasp", hold=k, seen=False) if L else self.missing("A leaves its old grasp", k)], off, posture)
                if posture == BACK:
                    rows += mark([self.b_centres(qb, qB, L[-1], k) if L else self.missing("B centres the cube", k)], off, BACK)
            jump = np.max(np.abs(W[0] - L[-1])) if L else 0.0
            rows.append(self.arm_path("A", W, "B", qB, "open", "closed", {"A": "free", "B": "grasp"}, "transit", hold=k, limits=lim, stored=ch["per_class_min"], start_jump=jump))
            q = aim["in"][-1] if aim else qg
            if aim:
                rows += mark([self.arm_path("A", aim["in"], "B", qB, "open", "closed", {"A": "free", "B": "grasp"}, "A goes to its turned grasp", hold=k, seen=False, new=True, start_jump=np.max(np.abs(aim["in"][0] - W[-1])))], aim, TURNED)
            else:
                L = self.line_a(qg, -RC.APPROACH)
                rows.append(self.arm_path("A", L, "B", qB, "open", "closed", both, "A goes to its new grasp", hold=k, seen=False, start_jump=np.max(np.abs(L[-1] - W[-1]))) if L else self.missing("A goes to its new grasp", k))
            rows += mark([self.hand_over("A", q, "B", qB, k)], aim, TURNED)
            L = self.b_line_from(qB, [RC.APPROACH, 0, 0])
            rows += mark([self.arm_path("B", L, "A", q, "open", "closed", both, "B leaves after A took the cube", hold=k, seen=False, new=True) if L else self.missing("B leaves after A took the cube", k)], aim, TURNED)
            roll[k] = float((qB[6] - c.q_pre[6] + np.pi) % (2 * np.pi) - np.pi)
            if abs(roll[k]) < np.radians(10):                                       # level pads: the small rest comes from the arm's other joints, not from a roll of the hand
                roll[k] = 0.0
            if aim:
                rows += mark([self.turns_back(q, aim["back"], self.rolled(k, roll), k)], aim, BACK)
        return rows, aim["back"] if aim else qg

    def b_centres(self, q0, q1, qA, hold) -> dict:
        """Arm B, which holds the cube beside the planned place, brings it back there; arm A has left and stands open."""
        sc, RC, C = self.sc, self.RC, self.c.G["C"]
        ends = [self.TT.fk(self.c.mB, self.c.dB, q)[0] for q in (q0, q1)]
        Y = RC.TA.YAW180
        sc.set_cube("full")
        sc.set_arm("A", qA, "open")
        self.begin()
        for i, q in enumerate(fine(q0, q1, self.step)):
            sc.set_cube("full")
            sc.d.mocap_pos[sc.mocap["cube_full"]] = C + Y @ (self.TT.fk(self.c.mB, self.c.dB, q)[0] - ends[1])
            sc.set_arm("B", q, "closed")
            self.pose({"A": "free", "B": "grasp"}, at=[0, i])
        sc.set_cube("full")
        return self.end("B centres the cube", hold=hold, seen=False, new=True)

    def op_carry(self, o, qA, roll, depths, aimed=False):
        TT, RC, c, sc = self.TT, self.RC, self.c, self.sc
        ch, rows = o["plan"]["chosen"], []
        W, jump = carry_from([np.array(q, float) for q in ch["waypoints"]], qA, aimed)
        p0, R0 = TT.fk(c.mA, c.dA, W[0])
        C = c.G["C"]
        lim = {**{k: self.limits["carry"] for k in PLANNER}, "robot_stand": self.limits["carry, arm to stand"]}
        one = {"A": "grasp", "B": "free"}

        def with_cube(name, q_b, **about):
            sc.set_arm("B", q_b, "open")
            self.begin()
            for j, (a, b) in enumerate(zip(W[:-1], W[1:])):
                for i, q in enumerate(fine(a, b, self.step)):
                    p, R = TT.fk(c.mA, c.dA, q)
                    Q = R @ R0.T
                    sc.set_cube("full")
                    sc.d.mocap_pos[sc.mocap["cube_full"]] = p + Q @ (C - p0)
                    sc.d.mocap_quat[sc.mocap["cube_full"]] = RC.quat_of(Q)
                    sc.set_arm("A", q, "closed")
                    self.pose(one, at=[j, i])
            sc.set_cube("full")
            return self.end(name, start_jump=jump, **about)
        for k in depths:
            qb, _ = c.b_away(TT.DEPTHS[k])                                      # inside standing(): beside the plan like the cube
            if self.cube_x and self.rest_x != self.cube_x:
                qb = self.b_line_from(qb, [self.rest_x - self.cube_x, 0, 0])[-1]
            L = self.b_line_from(qb, [0, 0, -0.10])
            turned = L and [q + np.r_[np.zeros(6), roll[k]] for q in L]
            rows.append(self.arm_path("B", turned[::-1], "A", W[0], "open", "closed", one, "B goes up before the carry", hold=k, seen=False, new=True) if L else self.missing("B goes up before the carry", k))
            rows.append(with_cube("carry", qb, hold=k, limits=lim, stored={**ch["per_class"], "robot_stand": ch.get("stand_clear_no_hull_m"), "cube_stand": ((ch.get("stand_per_depth") or {}).get(k) or {}).get("cube_m")}))
            if abs(roll[k]) > 0.1:
                rows.append(with_cube("carry with B's hand as it is", qb + np.r_[np.zeros(6), roll[k]], hold=k, limits=lim, seen=False, new=True))
            c.G["C"] = C - np.array([self.cube_x, 0, 0])                        # the carry has led cube and arm A to their planned places
            rows.append(self.arm_path("B", turned, "A", W[-1], "open", "closed", one, "B comes down after the carry", hold=k, seen=False, new=True) if L else self.missing("B comes down after the carry", k))
            c.G["C"] = C
        return rows, W[-1]

    def op_b_receive(self, o, qA, roll, depths):
        c, rows = self.c, []
        for k in depths:
            qh = c.b_conf(o["B_gid"], self.TT.DEPTHS[k])["q"]
            want = float((qh[6] - c.q_pre[6] + np.pi) % (2 * np.pi) - np.pi)
            if abs(want) < np.radians(10):
                rows += self.roll_back(qA, roll, [k])
            q0 = self.b_pre(self.cube_x)                                        # the robot goes to the pre-grasp of its target first and turns its hand there
            qr = q0.copy()
            qr[6] = qh[6]
            way = [q0, qr, qh] if self.cube_x == self.rest_x or not self.cube_x else [self.b_pre(self.rest_x), q0, qr, qh]
            rows.append(self.arm_path("B", way, "A", qA, "open", "closed", {"A": "grasp", "B": "free"}, "B's line to its grasp", hold=k, stored=o["plan"]["line_min"][k]))
            rows.append(self.hand_over("B", qh, "A", qA, k))
            roll[k] = 0.0                                                       # it holds the cube now; what its hand has later is set when A takes the cube
        return rows, qA

    def op_turn(self, o, qA, roll, depths):
        TT, RC, c, sc = self.TT, self.RC, self.c, self.sc
        ch, one = o["plan"]["chosen"], {"A": "grasp", "B": "free"}
        rows = self.roll_back(qA, roll, depths)
        if o["side"] == "+x":
            g = c.grasps[o["plan"]["turn_grasp"]]
            ph = g["p"] + (self.CP.TU.INSERTION_U - TT.DEPTHS["c1"]) * np.array([1.0, 0, 0])
            L = c.b_line(c.q_pre, c.p_pre, c.Rh, ph)                            # beside the plan the line is the same one, only longer or shorter
            rows.append(self.arm_path("B", L, "A", qA, "open", "closed", one, "B's line to the turn", stored=o["plan"]["approach_line_min"]))
            qg, R = L[-1], c.Rh
        else:
            W = [np.array(q, float) for q in ch["waypoints"]]
            n = next(len(v) for v in c.outs.values())                                        # first part away from the pre-grasp, last part in; the planner applies its limit to the middle
            thr = o["plan"]["thresholds"]
            lim = {k: thr[k] - 1e-4 for k in PLANNER}                                          # with the 0.1 mm that the planner itself allows there (compile.py turn_y)
            for name, w in (("B leaves its pre-grasp", W[:n]), ("B's way to the turn", W[n - 1:n + 1]), ("B goes in", W[n:])):
                mid = name == "B's way to the turn"
                rows.append(self.arm_path("B", w, "A", qA, "open", "closed", one, name, limits=lim if mid else None, stored={"smallest": ch["clear_m"]} if mid else None))
            qg, R, p = np.array(ch["q_grasp"], float), np.array(ch["R_grasp"]), np.array(ch["p_grasp"], float)
            app, q_app = p - RC.APPROACH * R[:, 2], np.array(ch["q_app"], float)
            if self.cube_x:                                                     # turn_y: the planned way as it is, then beside it to the cube, then in
                v = np.array([self.cube_x, 0, 0])
                beside = c.b_line(q_app, app, R, app + v)
                to_cube = beside and c.b_line(beside[-1], app + v, R, p + v)
                L = to_cube and [*beside, *to_cube[1:]]
                qg = L[-1] if L else qg
            else:
                L = c.b_line(q_app, app, R, p)
            rows.append(self.arm_path("B", L, "A", qA, "open", "closed", one, "B's last 40 mm to the turn", seen=False) if L else self.missing("B's last 40 mm to the turn"))
        sc.set_arm("A", qA, "closed")
        sc.set_arm("B", qg, "closed")
        nf = -R[:, 2]
        sc.set_cube("split", nf)
        self.mj.mj_kinematics(sc.m, sc.d)
        r0 = sc.d.xmat[sc.gb["B"]].reshape(3, 3).copy()
        half = 180 if o["move"].endswith("2") else 90
        self.begin()
        for ang in range(-half, half + 1, TURN_DEG):
            q = qg.copy()
            q[6] += np.radians(ang)
            sc.set_arm("B", q, "closed")
            self.mj.mj_kinematics(sc.m, sc.d)
            sc.set_cube("split", nf, sc.d.xmat[sc.gb["B"]].reshape(3, 3) @ r0.T)
            self.pose({"A": "grasp", "B": "grasp"}, corotating="B", at=["degrees", ang])
        rows.append(self.end("turn", stored={"smallest": min(v for a, v in o["plan"]["turn_check"]["sweep_min_clear_m"].items() if abs(int(a)) <= half)}))
        sc.set_cube("full")
        self.begin()
        for ang in range(-half, half + 1, OPEN_DEG):
            q = qg.copy()
            q[6] += np.radians(ang)
            sc.set_arm("B", q, "open")
            self.pose(one, at=["degrees", ang])
        rows.append(self.end(OPEN_HAND, seen=False, new=True))
        if self.cube_x:
            self.rest_x = self.cube_x if o["side"] == "+x" else 0.0             # where arm B waits: after a turn at +x beside the plan, after the others at the plan's own place
        return rows, qA
