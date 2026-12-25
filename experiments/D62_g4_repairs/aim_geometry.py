"""D62, aiming (P-243): can arm A's hand reach the turned targets, and what are the real gaps? (DEVELOPMENT; UNSCORED; 2026-12-24.) Static geometry: ``mj_step`` raises an error; distances asked directly (P-239).

  python -B aim_geometry.py --code CODE --out FILE [--table aim_table_step2.json]

Per receive of the angle table, once with angle zero and once with the angle: arm A from the end of its way (planned joints) through the 40 mm to the grasp, fingers open, as ``r1`` of the tour program sends it (small steps of
inverse kinematics from the last joints); fingers closed; arm B open and back by 40 mm. The cube is taken to be where the plan has it, straight, in B's one-layer grip. Limit of the page: no gap below 10 mm.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--code", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--table", default="aim_table.json", help="aim_table_step2.json for step 2")
a = ap.parse_args()
HERE = Path(__file__).resolve().parent
argv, sys.argv = sys.argv, ["clearance_remeasure.py", "measure", "--code", str(a.code), "--out", str(a.out)]
sys.path.insert(0, str(HERE))
import aim_hand  # noqa: E402
import clearance_remeasure as G  # noqa: E402

M = G.Measure(a.code)
c, sc, RC, TT, CP = M.c, M.sc, M.RC, M.TT, M.CP
C, STEPS = c.G["C"], 6
BLOCK = ("arm_arm", "robot_table", "self_A", "self_B", "robot_cube", "robot_stand")


def line(q, p, R):
    """Joints from the planned approach posture to the grasp (p, R), as r1 does: first 40 mm before it, then in five steps."""
    out = [np.asarray(q, float)]
    for s in np.linspace(0, 1, STEPS):
        q = TT.ik1(c.mA, c.dA, p - (1 - s) * RC.APPROACH * R[:, 2], R, [out[-1]])
        if q is None:
            return None
        out.append(q)
    return out


def least(name, at_least=None):
    v = {k: round(1e3 * M.real.best[k][0], 1) for k in BLOCK}
    k = min(v, key=v.get)
    return {"part": name, "least_mm": v[k], "kind": k, "parts": (M.real.best[k][1] or {}).get("parts"), "arm_arm_mm": v["arm_arm"]}


rows = []
for r in json.loads((HERE / a.table).read_bytes())["rows"]:
    ops = json.loads((a.code / f"experiments/D28_g4_planner/results/compiled/pilot_r3/seq_{500000 + int(r['tour'][1:])}.json").read_bytes())["ops"]
    o = [x for x in ops if x["op"] in ("a_receive", "b_receive")][r["receive"] - 1]
    ch = o["plan"]["chosen"]
    qB = c.b_conf(o["B_gid"], TT.DEPTHS["c1"])["q"]
    one = {"tour": r["tour"], "tag": r["tag"], "side": r["side"], "hand_deg": r["hand_deg"]}
    for name, h in (("angle zero", [0.0, 0.0, 0.0]), ("with the angle", r["hand_deg"])):
        p, R = aim_hand.turned(np.array(ch["p_grasp"]), np.array(ch["R_grasp"]), C, h)
        W = line(ch["q_app"], p, R)
        if W is None:
            one[name] = {"reached": False}
            continue
        pf, Rf = TT.fk(c.mA, c.dA, W[-1])
        res = {"reached": True, "miss_mm": round(1e3 * float(np.linalg.norm(pf - p)), 4), "miss_deg": round(float(np.linalg.norm(np.degrees(np.arccos(np.clip((np.trace(Rf @ R.T) - 1) / 2, -1, 1))))), 4),
               "hand_moved_mm": round(1e3 * float(np.linalg.norm(p - np.array(ch["p_grasp"]))), 2), "largest_joint_step_rad": round(float(max(np.abs(np.diff(np.array(W), axis=0)).max(1))), 3), "joint_margin_deg": round(min(RC.margin_deg(c.mA, q) for q in W), 1), "gaps": []}
        sc.set_cube("full")
        sc.set_arm("B", qB, "closed")
        M.begin()
        for u, v in zip(W[:-1], W[1:]):
            for q in G.fine(u, v, M.step):
                sc.set_arm("A", q, "open")
                M.pose({"A": "free", "B": "grasp"}, stand=True)
        res["gaps"].append(least("A moves in, open"))
        M.begin()
        sc.set_arm("A", W[-1], "closed")
        M.pose({"A": "grasp", "B": "grasp"}, stand=True)
        res["gaps"].append(least("both closed"))
        M.begin()
        g = c.grasps[o["B_gid"]]
        pB, RB = RC.to_base("B", g["p"], np.eye(3), 1.0)[0], None
        L = [qB]
        fkp, fkR = TT.fk(c.mB, c.dB, qB)
        away = RC.to_base("B", g["p"] + np.array([1.0, 0, 0]), np.eye(3), 1.0)[0] - pB
        for s in np.linspace(0, 1, 9)[1:]:
            q = TT.ik1(c.mB, c.dB, fkp + s * RC.APPROACH * away, fkR, [L[-1]])
            assert q is not None
            L.append(q)
        for q in L:
            sc.set_arm("B", q, "open")
            M.pose({"A": "grasp", "B": "grasp"}, stand=True)
        res["gaps"].append(least("B open and back"))
        one[name] = res
    rows.append(one)
t = M.test()
ok = all(x["with the angle"].get("reached") and min(g["least_mm"] for g in x["with the angle"]["gaps"]) >= 10 for x in rows)
out = {"what": "static geometry, no step", "limit_mm": 10, "all_reached_and_at_least_10_mm": ok, "rows": rows, "check_of_the_check": {k: v for k, v in t.items() if "fingertips" in k or "pads" in k or "same" in k or "random" in k}}
a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
print("all reached and at least 10 mm:", ok)
for x in rows:
    for n in ("angle zero", "with the angle"):
        y = x[n]
        print(x["tour"], x["tag"], n, {k: y.get(k) for k in ("reached", "miss_mm", "miss_deg", "hand_moved_mm", "largest_joint_step_rad", "joint_margin_deg")}, [(g["part"], g["least_mm"], g["kind"], g["arm_arm_mm"]) for g in y.get("gaps", [])])
