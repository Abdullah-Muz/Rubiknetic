"""Practice round 4 (PR4): the gaps on every path on which arm A is still off its planned pose because of an aimed receive. Static geometry, no simulation step. Uses the pinned measuring program of D64 (gap_measure.py, gap_check.py) unchanged,
with another posture of arm A. Called by gaps_aimed.py.

What the robot does after an aimed receive (seq_tour.py; names, because lines move; at this commit):
  R1       l. 746   arm A goes to the turned target                                                           gaps_aimed.py, moving in
  R2-R6    l. 770   A closes, B opens, B leaves; A stands still, turned                                       gaps_aimed.py, closed and B away
  Z        l. 811   recentre, called first by do_turn (l. 1035): A, with the cube, goes BACK TO THE PLANNED DIRECTION before arm B comes. Along the world's x it stays where the turned pose was (skip_x), at most 3 mm beside the plan
  TP, TA, TURN, TR  l. 948   B comes, turns the layer, leaves: A in the planned direction, beside the plan along x
  then              Z and b_receive (l. 1188, 525), A lets go and leaves; or a carry, whose first piece leads to the planned posture (l. 1081)
  ONLY IF the re-centring finds an error above 5 mm (RECENTRE_MAX, l. 101) it does nothing; then A stays turned through the whole turn. Never so far: 27 of 27 aimed turns went back, largest error 3.1 mm

So every path is measured for two postures of arm A: "back" (as flown) and "still turned" (if the re-centring were skipped). The cube stands at its planned place: its own small turn in the hand (at most 1 degree, 0.7 mm at its edge) is left out.
A target or posture counts as reached only within the tolerance at which the ROBOT stops with an error (handoff.py a_ik_local: 0.01 mm, 0.001 degrees); the planner's own is ten times wider.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
D64 = REPO / "experiments/D64_scored_plan_checks"
POS_M, ROT_DEG = 1e-5, 1e-3                                                   # handoff.py, a_ik_local
BACK, TURNED = "back", "still turned"


def reach(c, TT, p, R, seed):
    """Arm A's joints for this hand pose, or None where the robot's own program would stop with an error."""
    q, ep, er = TT.LY.ik(c.mA, c.dA, "xarm_gripper_base_link", p, R, [seed])
    return None if q is None or ep >= POS_M or er >= ROT_DEG else q


def tools():
    sys.path.insert(0, str(D64))
    import gap_check
    import gap_measure
    return gap_measure.Measure(REPO), gap_check.judge


def roll_of_b(M, o) -> float:
    """B's hand at its pre-grasp after this receive, against level pads (as gap_measure.op_a_receive)."""
    r = float((M.c.b_conf(o["B_gid"], M.TT.DEPTHS["c1"])["q"][6] - M.c.q_pre[6] + np.pi) % (2 * np.pi) - np.pi)
    return 0.0 if abs(r) < np.radians(10) else r


def way_back(M, q0, q1, q_b) -> dict:
    """Phase Z: arm A with the cube from one posture to the other; B open at its pre-grasp."""
    sc, TT, C = M.sc, M.TT, M.c.G["C"]
    p0, R0 = TT.fk(M.c.mA, M.c.dA, q0)
    sc.set_arm("B", q_b, "open")
    M.begin()
    n = max(2, int(np.ceil(np.max(np.abs(q1 - q0)) / M.step)) + 1)
    for i, s in enumerate(np.linspace(0, 1, n)):
        q = q0 + s * (q1 - q0)
        p, R = TT.fk(M.c.mA, M.c.dA, q)
        sc.set_cube("full")
        sc.d.mocap_pos[sc.mocap["cube_full"]] = p + R @ R0.T @ (C - p0)
        sc.d.mocap_quat[sc.mocap["cube_full"]] = M.RC.quat_of(R @ R0.T)
        sc.set_arm("A", q, "closed")
        M.pose({"A": "grasp", "B": "free"}, at=[0, i])
    sc.set_cube("full")
    return M.end("arm A turns back with the cube", hold="c1", seen=False, new=True)


def follow(M, ops: list, i: int, qA, roll: float) -> list:
    """Every path from the operation after receive ``i`` until arm A lets go or a carry has led it to a planned posture; arm A stands at ``qA``."""
    rows, r = [], {"c1": roll}
    for j in range(i + 1, len(ops)):
        o = ops[j]
        if o["op"] == "turn":
            new, last = M.op_turn(o, qA, r, ["c1"])[0], False
        elif o["op"] == "carry":
            o = copy.deepcopy(o)
            o["plan"]["chosen"]["waypoints"][0] = np.asarray(qA, float).tolist()       # the carry starts where arm A stands
            new, last = M.op_carry(o, qA, r, ["c1"])[0], True
        elif o["op"] == "b_receive":
            new, last = M.op_b_receive(o, qA, r, ["c1"])[0], True
            if j + 1 < len(ops) and ops[j + 1]["op"] == "a_receive":
                new += [x for x in M.op_a_receive(ops[j + 1], qA, r, ["c1"])[0] if x["path"] == "A leaves its old grasp"]
        else:
            raise ValueError(f"step {j}: {o['op']} after arm A's receive")
        rows += [{"op": j, "kind": o["op"], **x} for x in new]
        if last:
            break
    return rows


def after(M, judge, turned, ops: list, k: int, hand: list) -> dict:
    """{"reached": bool, "rows": [...]} for aimed receive ``k``."""
    i = [n for n, x in enumerate(ops) if x["op"] in ("a_receive", "b_receive")][k - 1]
    ch, c, TT, rows = ops[i]["plan"]["chosen"], M.c, M.TT, []
    p, R = np.array(ch["p_grasp"], float), np.array(ch["R_grasp"], float)
    p1, R1 = turned(p, R, c.G["C"], hand)
    q = np.asarray(ch["q_app"], float)
    for s in np.linspace(0, 1, 6):
        q = reach(c, TT, p1 - (1 - s) * M.RC.APPROACH * R1[:, 2], R1, q)
        if q is None:
            return {"reached": False, "rows": [], "what": "the turned target"}
    q_back = reach(c, TT, np.array([p1[0], p[1], p[2]]), R, q)                    # Z: planned direction and place, only along x as it stands
    if q_back is None:
        return {"reached": False, "rows": [], "what": "the way back to the planned direction"}
    roll = roll_of_b(M, ops[i])
    q_b = M.rolled("c1", {"c1": roll})
    rows.append({"posture": BACK, "op": i + 1, "kind": "turn", **way_back(M, q, q_back, q_b)})
    for name, qA in ((BACK, q_back), (TURNED, q)):
        rows += [{"posture": name, **x} for x in follow(M, ops, i, qA, roll)]
    return {"reached": True, "rows": [judge(x) for x in rows]}
