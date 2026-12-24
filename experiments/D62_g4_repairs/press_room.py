"""D62, way II, first step, part 1 (P-234; UNSCORED; DEVELOPMENT; 2026-12-24): has arm B room to press the cube at two-layer depth (25 mm) from its side +x, while arm A holds the cube for a turn on +x, +y or -y?

  python -B press_room.py --code /mnt/c/dev/Rubiknetic --plans pilot_r2 pilot_r3 [--out FILE]

STATIC GEOMETRY ONLY: ``mj_kinematics`` and ``mj_collision`` in D22's scene of both arms (``reach.py`` ``Scene``: collision meshes, fingertips, the G2 finger meshes as conservative hulls, cube as a box,
table). No ``mj_step``, no forward dynamics, no tour, no render. Nothing of the code folder is changed; its files are compared with round 3's commit by the caller.

For every turn of the plans: arm A in the posture that it really has there (followed through the plan), arm B where D57's hook ``pre_turn`` (opta_hooks.py 387-445) sends it:
  1. from its pre-grasp to the one for two layers (40 mm before the grasp), hand open; its pads are rolled across arm A's pads there
  2. straight in to 25 mm depth, hand open
  3. hand closed on the cube, and pushed along its pads' normal by up to +-``PUSH`` mm
  4. straight out again (the same way as 2)
Smallest distance between any two parts that must not touch: arm-arm, arm-table, arm with itself, and every part but the fingertips with the cube. The search ends at ``FAR`` mm; "40" means 40 or more.
The fingertips of arm B are listed apart: with the hand open they must not touch the cube; when they push, they press into the box, because the box does not give way.
The finger meshes are hulls that the simulation itself does not use (visual only there, ``reach.py``); their distance to the cube is listed apart.
**Found on the way:** ``reach.py`` sets ``geom_margin`` after the model is compiled, but not ``body_margin``. MuJoCo 4.0.1 then drops pairs whose boxes do not touch before it measures them: a real gap of 12.5 mm was
given as 19.8. Between two boxes the contact list also gives wrong gaps, too large or too small. Collisions are found, near misses are not reliable. Here ``body_margin`` is set, every distance between the
arms is also asked for directly (``mj_geomDistance``), and the smaller of the two counts.
``SHIFTS``: the whole grip displaced by the error with which the controller may know the cube's place.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--code", type=Path, required=True)
ap.add_argument("--plans", nargs="+", required=True)
ap.add_argument("--out", type=Path)
a = ap.parse_args()
sys.dont_write_bytecode = True
sys.path[:0] = [str(a.code / "src"), str(a.code / "experiments/D28_g4_planner")]

import compile as CP  # noqa: E402  (G4's compiler, read only; puts D26, D22 and D18 on the path)
import mujoco  # noqa: E402
import numpy as np  # noqa: E402

RC, TT, LY = CP.RC, CP.TT, CP.LY


def no_step(*_a, **_k):
    raise RuntimeError("static geometry only: no simulation step")


mujoco.mj_step = mujoco.mj_step1 = mujoco.mj_step2 = no_step
DEPTH, PUSH, FAR = 0.025, 5.0, 0.040                   # m, mm, m. Version 4: arm B's hand goes at most 5 mm from its middle place (3 mm in the first check, same file at d1515f31)
SHIFTS = (0.0, 3.0)                                    # mm
X = np.array([1.0, 0, 0])
CLASSES = ("arm_arm", "robot_table", "self_A", "self_B", "other_part_cube", "B_fingertip_cube", "finger_hull_cube")
FREE = ("arm_arm", "robot_table", "self_A", "self_B", "other_part_cube")


class Room:
    def __init__(self):
        RC.MARGIN = FAR
        self.c = CP.Compiler()
        self.sc = self.c.sc
        coll = (self.sc.m.geom_contype != 0) | (self.sc.m.geom_conaffinity != 0)
        self.sc.m.geom_margin[coll] = FAR
        self.sc.m.body_margin[:] = FAR             # see below: without it MuJoCo leaves out near misses between parts with several shapes
        self.memo, self.nearest, self.direct = {}, (FAR, "", ""), True

    def look(self, qA, qB, hand, role) -> dict:
        self.sc.set_arm("A", qA, "closed")
        self.sc.set_arm("B", qB, hand)
        r = self.sc.check({"A": "grasp", "B": role})
        out = {k: float(r[k]) for k in ("arm_arm", "robot_table", "self_A", "self_B")}
        if self.direct:
            m0, own = self.sc.m, self.sc.owner
            solid = [g for g in range(m0.ngeom) if m0.geom_contype[g] or m0.geom_conaffinity[g]]
            d = min(mujoco.mj_geomDistance(m0, self.sc.d, g, h, FAR, None) for g in solid if own[g] == "A" for h in solid if own[h] == "B")
            out["arm_arm"] = min(out["arm_arm"], float(d))
        out.update(other_part_cube=FAR, B_fingertip_cube=FAR, finger_hull_cube=FAR)
        m, sc = self.sc.m, self.sc
        for c in (self.sc.d.contact[i] for i in range(self.sc.d.ncon)):
            g1, g2, dist = int(c.geom1), int(c.geom2), float(c.dist)
            o1, o2 = sc.owner[g1], sc.owner[g2]
            if {o1, o2} == {"A", "B"} and dist < self.nearest[0]:
                self.nearest = (dist, *sorted(f"{m.body(m.geom_bodyid[g]).name}:{m.geom(g).name or 'mesh'}" for g in (g1, g2)))
            for o, g, other in ((o1, g1, o2), (o2, g2, o1)):
                if o in ("A", "B") and str(other).startswith("cube"):
                    k = "finger_hull_cube" if sc.finger[g] else "other_part_cube" if not sc.pad[g] else "B_fingertip_cube" if o == "B" else None
                    if k:
                        out[k] = min(out[k], dist)
        return out

    def b_way(self, pads: str, depth: float, off=(0, 0, 0)):
        """Arm B's joints for the way in, at the grasp and for the push, continued from its resting pre-grasp. None: no inverse kinematics."""
        key = (pads, depth, tuple(off))
        if key not in self.memo:
            self.memo[key] = self._b_way(pads, depth, np.array(off, float) * 1e-3)
        return self.memo[key]

    def _b_way(self, pads, depth, off):
        c, o = self.c, {}
        Rs = [c.Rh]
        turn = {"y": 0.0, "z": np.pi / 2}[pads]
        z = c.Rh[:, 2]
        K = np.array([[0, -z[2], z[1]], [z[2], 0, -z[0]], [-z[1], z[0], 0]])
        for f in np.linspace(0, 1, 10)[1:] if turn else []:
            t = f * turn
            Rs.append((np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K) @ c.Rh)
        in_ = (depth - CP.TN.DEPTH) * -X                                # p_pre is the pre-grasp at one-layer depth
        q, o["open"] = c.q_pre, [c.q_pre]
        for f in np.linspace(0, 1, 4)[1:]:                              # to the pre-grasp for this depth
            q = c.b_ik(c.p_pre + f * (in_ + off), c.Rh, [q])
            if q is None:
                return None
            o["open"].append(q)
        for R in Rs[1:]:                                                # the pads roll across arm A's
            q = c.b_ik(c.p_pre + in_ + off, R, [q])
            if q is None:
                return None
            o["open"].append(q)
        for f in np.linspace(0, 1, 9)[1:]:                              # straight in
            q = c.b_ik(c.p_pre + in_ + off - f * RC.APPROACH * X, Rs[-1], [q])
            if q is None:
                return None
            o["open"].append(q)
        o["closed"] = []
        p = c.p_pre + in_ + off - RC.APPROACH * X
        for s in (0.0, PUSH / 2, PUSH, -PUSH / 2, -PUSH):
            qs = c.b_ik(p + s * 1e-3 * Rs[-1][:, 1], Rs[-1], [q])
            if qs is None:
                return None
            o["closed"].append(qs)
        lo, hi = c.mB.jnt_range[[c.mB.joint(j).id for j in RC.bm.ARM_JOINTS]].T
        o["margin_deg"] = float(np.degrees(min(np.min(np.minimum(x - lo, hi - x)) for x in o["open"] + o["closed"])))
        return o

    def turn(self, qA, pads: str, depth: float = DEPTH, off=(0, 0, 0)) -> dict:
        self.nearest = (FAR, "", "")
        w = self.b_way(pads, depth, off)
        if w is None:
            return {"ik": False}
        out = {"ik": True, "joint_margin_deg": round(w["margin_deg"], 1)}
        for hand, role, qs in (("open", "free", w["open"]), ("closed", "grasp", w["closed"]), ("open at the grasp", "grasp", w["open"][-1:])):
            rows = [self.look(qA, q, hand.split()[0], role) for q in qs]
            out[hand] = {k: round(1e3 * min(r[k] for r in rows), 2) for k in CLASSES}
        out["least_mm"] = min([out[h][k] for h in ("open", "closed", "open at the grasp") for k in FREE] + [out["open"]["B_fingertip_cube"]])
        out["nearest_parts_of_the_arms"] = [round(1e3 * self.nearest[0], 2), *self.nearest[1:]]
        out["least_between_the_arms_mm"] = min(out[h]["arm_arm"] for h in ("open", "closed", "open at the grasp"))
        out["finger_hull_to_cube_mm"] = min(out[h]["finger_hull_cube"] for h in ("open", "closed", "open at the grasp"))
        return out


def postures(plan: dict):
    """(number of the operation, operation, arm A's joints at that moment) for every turn."""
    q = np.array(plan["ops"][0]["nomA"]["q"], float) if "q" in plan["ops"][0]["nomA"] else None
    if plan["ops"][0]["op"] == "carry":
        q = np.array(plan["ops"][0]["plan"]["chosen"]["waypoints"][0], float)
    for i, o in enumerate(plan["ops"]):
        ch = (o.get("plan") or {}).get("chosen")
        if o["op"] == "a_receive":
            q = np.array(CP.unwind_to(ch["q_grasp"], ch["q_app"]), float)
        elif o["op"] == "carry":
            q = np.array(ch["waypoints"][-1], float)
        elif o["op"] == "turn":
            yield i, o, q


def pads_across(qA, room) -> str:
    """Arm B's pad axis across arm A's, from arm A's own kinematics (as opta_hooks.b_axis_orthogonal)."""
    _, R = TT.fk(room.c.mA, room.c.dA, qA)
    n = np.abs(R[:, 1])
    return "z" if n[1] > 0.99 else "y" if n[2] > 0.99 else "none"


def main() -> None:
    t0 = time.time()
    room = Room()
    out = {"made": "static geometry; no simulation step", "depth_mm": 1e3 * DEPTH, "push_mm": PUSH, "looked_up_to_mm": 1e3 * FAR, "turns": [], "check_of_the_check": {}}
    seen = {}
    for name in a.plans:
        for f in sorted((a.code / "experiments/D28_g4_planner/results/compiled" / name).glob("seq_*.json")):
            for i, o, qA in postures(json.loads(f.read_bytes())):
                pads = pads_across(qA, room)
                row = {"round": name, "plan": f.stem, "op": i, "move": o["move"], "side": o["side"], "A_grasp": o["A_gid"], "b_pads": pads}
                p, R = TT.fk(room.c.mA, room.c.dA, qA)
                g = room.c.grasps[o["A_gid"]]
                row["A_off_its_nominal_grasp_mm"] = round(1e3 * float(np.linalg.norm(p - g["p"])), 3)
                key = (pads, tuple(np.round(qA, 4)))
                if key not in seen:
                    seen[key] = {"exact": room.turn(qA, pads)}
                    s = SHIFTS[1]
                    beside = [room.turn(qA, pads, off=v) for v in ((s, 0, 0), (-s, 0, 0), (0, s, 0), (0, -s, 0), (0, 0, s), (0, 0, -s))]
                    seen[key]["cube 3 mm beside"] = min(x.get("least_mm", -999) for x in beside)
                    seen[key]["cube 3 mm beside, between the arms"] = min(x.get("least_between_the_arms_mm", -999) for x in beside)
                    seen[key]["one layer"] = room.turn(qA, pads, depth=0.014)["least_mm"]
                out["turns"].append({**row, **seen[key]})
    # the check itself: poses where a collision is certain, and one that was simulated without contact
    for side in ("+x", "+y", "-y"):
        r = next(t for t in out["turns"] if t["side"] == side)
        qA = next(q for i, o, q in postures(json.loads((a.code / "experiments/D28_g4_planner/results/compiled" / r["round"] / f"{r['plan']}.json").read_bytes())) if i == r["op"])
        wrong = {"y": "z", "z": "y"}[r["b_pads"]]
        out["check_of_the_check"][side] = {"right pads (must be free)": room.turn(qA, r["b_pads"])["least_between_the_arms_mm"], "pads along arm A's": room.turn(qA, wrong)["least_between_the_arms_mm"],
                                           "pads along arm A's, 30 mm deep": room.turn(qA, wrong, depth=0.030)["least_between_the_arms_mm"],
                                           "what it must be": "+x: fingertips on one face, 56.95 - 30 - 25 = 1.95 mm apart at 25 mm depth, and 3.05 mm in each other at 30 mm; sides y: collision at both"}
    out["different_postures_of_arm_A"], out["seconds"] = len(seen), round(time.time() - t0, 1)
    sides = {}
    for t in out["turns"]:
        sides.setdefault(t["side"], []).append(t)
    out["by_side"] = {s: {"turns": len(v), "without_ik": sum(not t["exact"]["ik"] for t in v), "least_mm": min(t["exact"].get("least_mm", -999) for t in v),
                          "least_between_the_arms_mm": min(t["exact"].get("least_between_the_arms_mm", -999) for t in v), "least_with_the_cube_3_mm_beside_mm": min(t["cube 3 mm beside"] for t in v),
                          "between_the_arms_with_the_cube_3_mm_beside_mm": min(t["cube 3 mm beside, between the arms"] for t in v), "nearest_parts_of_the_arms": min((t["exact"]["nearest_parts_of_the_arms"] for t in v), key=lambda x: x[0]),
                          "finger_hull_to_cube_mm": min(t["exact"].get("finger_hull_to_cube_mm", -999) for t in v), "least_at_one_layer_mm": min(t["one layer"] for t in v),
                          "smallest_joint_margin_of_B_deg": min(t["exact"].get("joint_margin_deg", -999) for t in v), "A_off_nominal_mm_most": max(t["A_off_its_nominal_grasp_mm"] for t in v)} for s, v in sides.items()}
    text = json.dumps(out, indent=1)
    if a.out:
        a.out.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: out[k] for k in ("by_side", "check_of_the_check", "different_postures_of_arm_A", "seconds")}, indent=1))


if __name__ == "__main__":
    main()
