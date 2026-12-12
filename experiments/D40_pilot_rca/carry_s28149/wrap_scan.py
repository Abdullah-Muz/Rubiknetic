"""D40 carry RCA: the +-pi wrap mismatch between an a_receive's q_app and q_grasp in compiled D28 plans (static JSON
scan; no MuJoCo, no simulation).

Mechanism under test (s28149 carry 3): D22 reach.wrap() maps J1/J3/J5/J7 to [-pi, pi) separately for q_grasp
(reach.solve_all) and q_app (reach.approach_ik). Near +-pi the two land on opposite sides. At run time A reaches the
grasp by local IK seeded at q_app (seq_tour.a_receive r1), so A's joints are continuous with q_app; the compiler chains
the next op from q_grasp. A carry starts h.move_A from A's commanded joints straight to waypoint 1 in
CARRY_T / 36 = 0.167 s, so a 2 pi difference there is a commanded ~360 deg joint swing in 0.167 s.

Outputs (stdout JSON + wrap_scan.json):
 - per compiled plan folder: a_receive ops with max |q_app - q_grasp| > pi on a +-2pi joint, and what A-moving op
   follows (carry -> fast swing; transit -> speed-limited unplanned swing);
 - per D10 pilot record: every executed carry, its plan edge, the preceding a_receive's mismatch, and the predicted
   first-segment command step |wp1 - q_runtime| (q_runtime = q_grasp unwound to q_app; INFERENCE: r1's IK is local).
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
COMP = ROOT / "experiments/D28_g4_planner/results/compiled"
RES = ROOT / "experiments/E9_scored_g4/pilot_d10/run/results/D10"
CARRY_T, N_WP = 6.0, 37
WJ = (0, 2, 4, 6)


def unwind_to(q, ref):
    q = np.array(q, float).copy()
    for j in WJ:
        q[j] = q[j] + 2 * np.pi * np.round((ref[j] - q[j]) / (2 * np.pi))
    return q


def plan_scan(p):
    ops = p.get("ops") or []
    hits = []
    for i, o in enumerate(ops):
        if o["op"] != "a_receive" or not o["plan"].get("chosen"):
            continue
        c = o["plan"]["chosen"]
        qa, qg = np.array(c["q_app"]), np.array(c["q_grasp"])
        dq = np.abs(qa - qg)
        if dq.max() > np.pi:
            nxt = next((n for n in ops[i + 1:] if n["op"] in ("carry", "a_receive")), None)
            hits.append({"op": i, "joints": [int(j) + 1 for j in np.flatnonzero(dq > np.pi)],
                         "q_app_minus_q_grasp_rad": np.round(qa - qg, 3).tolist(), "gid": o["A_gid"],
                         "next_A_motion": None if nxt is None else nxt["op"],
                         "next_A_motion_op": None if nxt is None else ops.index(nxt)})
    return hits


def main():
    out = {"plans": {}, "pilot_carries": []}
    for d in sorted(x for x in COMP.iterdir() if x.is_dir()):
        n, n_hit, n_carry_after, n_transit_after, items = 0, 0, 0, 0, {}
        for f in sorted(d.glob("*.json")):
            try:
                p = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            n += 1
            h = plan_scan(p)
            if h:
                n_hit += 1
                n_carry_after += sum(1 for x in h if x["next_A_motion"] == "carry")
                n_transit_after += sum(1 for x in h if x["next_A_motion"] == "a_receive")
                items[f.name] = h
        out["plans"][d.name] = {"n_plans": n, "n_plans_with_mismatch": n_hit,
                                "n_mismatch_then_carry": n_carry_after, "n_mismatch_then_transit": n_transit_after,
                                "items": items if d.name == "pilot_d10" else {k: items[k] for k in list(items)[:5]}}
    for rf in sorted(RES.glob("s*.json")):
        r = json.loads(rf.read_text(encoding="utf-8"))
        plan = json.loads((ROOT / "experiments/D28_g4_planner/results/compiled/pilot_d10" /
                           Path(r["plan"]).name).read_text(encoding="utf-8"))
        ops = plan["ops"]
        n_done = r["ops_completed"]
        nc = 0
        for i, o in enumerate(ops):
            if o["op"] != "carry":
                continue
            nc += 1
            executed = i < n_done or (r.get("safe_stop") and r["safe_stop"]["op"] > i)
            prev = next((ops[j] for j in range(i - 1, -1, -1) if ops[j]["op"] in ("a_receive", "carry")), None)
            w = np.array(o["plan"]["chosen"]["waypoints"])
            row = {"trial": rf.stem, "carry": nc, "op": i, "edge": f'{o["plan"]["from"]} -> {o["plan"]["to"]}',
                   "executed": bool(executed), "prev_A_op": None if prev is None else prev["op"]}
            if prev is not None and prev["op"] == "a_receive":
                c = prev["plan"]["chosen"]
                qa, qg = np.array(c["q_app"]), np.array(c["q_grasp"])
                q_rt = unwind_to(qg, qa)                     # INFERENCE: runtime grasp joints continuous with q_app
                row.update({"prev_a_receive_op": ops.index(prev),
                            "q_app_minus_q_grasp_maxabs_rad": round(float(np.abs(qa - qg).max()), 3),
                            "wp0_minus_q_grasp_maxabs_rad": round(float(np.abs(w[0] - qg).max()), 4),
                            "wp0_minus_q_runtime_rad": np.round(w[0] - q_rt, 3).tolist(),
                            "first_segment_cmd_step_maxabs_rad": round(float(np.abs(w[1] - q_rt).max()), 3),
                            "first_segment_s": round(CARRY_T / (N_WP - 1), 4),
                            "q_grasp_J1_J3_J5_J7": np.round(qg[list(WJ)], 3).tolist(),
                            "q_app_J1_J3_J5_J7": np.round(qa[list(WJ)], 3).tolist()})
            else:
                row["first_segment_cmd_step_maxabs_rad"] = None
                row["note"] = "previous A op is a carry or the start: compiler chain = runtime chain (q_end)"
            out["pilot_carries"].append(row)
    (Path(__file__).parent / "wrap_scan.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, v in out["plans"].items():
        print(k, {kk: vv for kk, vv in v.items() if kk != "items"})
    print(json.dumps(out["plans"]["pilot_d10"]["items"], indent=1))
    for row in out["pilot_carries"]:
        print(row["trial"], row["carry"], row["op"], row["edge"], "exec", row["executed"], "prev", row["prev_A_op"],
              "app-grasp", row.get("q_app_minus_q_grasp_maxabs_rad"), "seg1 step", row["first_segment_cmd_step_maxabs_rad"],
              "qg", row.get("q_grasp_J1_J3_J5_J7"), "qa", row.get("q_app_J1_J3_J5_J7"))


if __name__ == "__main__":
    main()
