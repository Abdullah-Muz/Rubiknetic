"""D42 P2 static check (UNSCORED; plan JSON + record JSON, seq_tour's pure helpers; no model, no simulation).

1. Carries of the D10 pre-freeze pilot (every carry op the 6 tours executed): A's commanded joints at the carry start
   are not logged, so they are modelled as the compiler's run-time chain (compile.py continuity_violations: after an A
   receive, q_grasp unwound to q_app; after a carry, its last waypoint). Per carry: P2's guard (seq_tour.align_start:
   shift, start deviation, ok) and the speed cap (seq_tour.carry_segment_T) on every segment of the executed path:
   the number of segments whose duration would change, the first commanded step and the largest planned step.
   A clean carry must keep CARRY_T / 36 on every segment (timing unchanged).
2. The same over every carry of every compiled plan (batch*, pilot_d10, dev, d22_tour.json; main working tree).
3. Transit starts (A receives) of the D10 tours: the run-time deviation |A's commanded joints - waypoint 0| is not
   logged either; it is bounded from the recorded T1 phase duration: T1 = first segment max(0.3 s, dev / TRANSIT_RATE)
   + the planned segments + 0.5 s, all rounded to whole 0.5 ms steps as seq_tour / two_arm.secs. A first segment of
   exactly 0.3 s means dev <= 0.24 rad (not below P2's 0.2 rad by this bound alone); a longer one gives dev. A second
   bound from the trace: A's gripper-base displacement over the first 0.3 s of T1 (the segment from A's commanded
   joints to waypoint 0): a joint offset of 0.2 rad moves the gripper by centimetres; a few tenths of a mm means
   the offset is small (a pure null-space offset, which neither bound sees, is not expected: the compiler's retreat
   and A's run-time retreat are the same IK, RETREAT = APPROACH = 40 mm, seeded at near-identical postures).
Output: p2_check.json and a summary on stdout.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1]
sys.path.insert(0, str(WT / "experiments" / "D28_g4_planner"))
import compile as CP  # noqa: E402
import seq_tour as ST  # noqa: E402

MAIN = Path("/mnt/c/dev/Rubiknetic/experiments")
COMP = MAIN / "D28_g4_planner/results/compiled"
D10 = MAIN / "E9_scored_g4/pilot_d10/run/results/D10"
DT = 0.0005                                          # the simulation's timestep (two_arm; C2_carry = 36 x 333 + 2000 steps)


def secs(s):
    return max(1, int(round(s / DT)))


def chain(ops, q0):
    """[(op index, A's modelled commanded joints at the op's start)] for every carry and A receive."""
    q, out = np.array(q0, float), []
    for i, o in enumerate(ops):
        c = (o.get("plan") or {}).get("chosen")
        if o["op"] == "a_receive" and c:
            out.append((i, q.copy()))
            q = CP.unwind_to(c["q_grasp"], c["q_app"])
        elif o["op"] == "carry" and c:
            out.append((i, q.copy()))
            q = np.array(c["waypoints"][-1], float)
    return out


def carry_eval(c, q):
    g = ST.align_start(q, c["waypoints"])
    W = [np.array(w) for w in g["waypoints"]]
    nominal = ST.CARRY_T / (len(W) - 1)
    changed, qq = [], q
    for i, w in enumerate(W[1:]):
        T = ST.carry_segment_T(qq, w, first=i == 0, n_wp=len(W))
        if T != nominal:
            changed.append([i + 1, round(T, 4)])
        qq = w
    W0 = np.array(c["waypoints"], float)
    return {"shifted": g["shifted"], "shift_rad": [round(x, 4) for x in g["shift_rad"]],
            "start_dev_rad": round(g["start_dev_rad"], 4), "guard_ok": g["ok"],
            "first_step_unshifted_rad": round(float(np.abs(W0[1] - q).max()), 4),
            "first_step_rad": round(float(np.abs(W[1] - q).max()), 4),
            "first_step_rate_rad_s": round(float(np.abs(W[1] - q).max()) / nominal, 4),
            "planned_max_step_rad": round(float(np.abs(np.diff(W0, axis=0)).max()), 4),
            "segments_slowed": changed}


def start_posture():
    for f in sorted(COMP.glob("pilot_d10/*.json")):
        ops = json.loads(f.read_text(encoding="utf-8"))["ops"]
        if ops[0]["op"] != "carry":
            return ops[0]["nomA"]["q"]
    raise SystemExit("no start posture")


def main():
    q0 = start_posture()
    out = {"d10_carries": [], "d10_transits": [], "all_plans": {}}
    for rf in sorted(D10.glob("s*.json")):
        r = json.loads(rf.read_text(encoding="utf-8"))
        plan = json.loads((COMP / "pilot_d10" / Path(r["plan"]).name).read_text(encoding="utf-8"))
        ops = plan["ops"]
        stop_op = (r.get("safe_stop") or {}).get("op")
        executed = r["ops_completed"] + (1 if stop_op is not None else 0)   # the stopped op ran (its start did)
        k_of = {}
        k = 0
        for i, o in enumerate(ops):
            if o["op"] in ("a_receive", "b_receive"):
                k += 1
                k_of[i] = k
        n_carry = 0
        for i, q in chain(ops, q0):
            o = ops[i]
            if i >= executed:
                break
            c = o["plan"]["chosen"]
            if o["op"] == "carry":
                n_carry += 1
                out["d10_carries"].append({"trial": rf.stem, "op": i, "carry": n_carry, **carry_eval(c, q)})
            else:
                ph = r["phases"].get(f"T1_{k_of[i]}")
                if ph is None:
                    continue
                W = [np.array(w) for w in c["waypoints"]]
                rest = sum(secs(max(0.3, float(np.abs(b - a).max()) / ST.TRANSIT_RATE)) for a, b in zip(W[:-1], W[1:]))
                n_total = int(round(ph["sim_s"] / DT))
                n_first = n_total - rest - secs(0.5)
                g = ST.align_start(q, c["waypoints"])
                z = np.load(D10 / (rf.stem + ".trace.npz"))
                P, tr = [str(p) for p in z["phases"]], z["tr"]
                T = tr[tr[:, 1] == P.index(f"T1_{k_of[i]}")]
                m = T[:, 0] <= T[0, 0] + 0.3
                disp = float(np.linalg.norm(T[m, 19:22] - T[0, 19:22], axis=1).max())
                out["d10_transits"].append({
                    "trial": rf.stem, "op": i, "k": k_of[i], "T1_steps": n_total, "first_segment_steps": n_first,
                    "first_segment_s": round(n_first * DT, 4),
                    "runtime_dev_bound_rad": (round(0.3 * ST.TRANSIT_RATE, 3) if n_first <= secs(0.3)
                                              else round(n_first * DT * ST.TRANSIT_RATE, 4)),
                    "bound_kind": "<=" if n_first <= secs(0.3) else "=",
                    "A_disp_first_0p3s_mm": round(disp, 3),
                    "grasp_to_retreat_rad (not the run-time offset)": round(g["start_dev_rad"], 4)})
    for name in ("batch", "batch_greedy", "pilot_d10", "dev", "batch_dfs_nowrap_partial", "d22_tour.json"):
        p = COMP / name
        files = [p] if p.is_file() else sorted(p.glob("*.json"))
        rows = []
        for f in files:
            plan = json.loads(f.read_text(encoding="utf-8"))
            if plan.get("fail") is not None or not plan.get("ops"):
                continue
            for i, q in chain(plan["ops"], q0):
                if plan["ops"][i]["op"] == "carry":
                    rows.append({"plan": f.name, "op": i, **carry_eval(plan["ops"][i]["plan"]["chosen"], q)})
        cont = [x for x in rows if not x["shifted"]]
        out["all_plans"][name] = {
            "n_carries": len(rows), "n_shifted": sum(x["shifted"] for x in rows),
            "n_guard_stop": sum(not x["guard_ok"] for x in rows),
            "n_continuous_with_slowed_segment": sum(bool(x["segments_slowed"]) for x in cont),
            "continuous_first_step_max_rad": max((x["first_step_rad"] for x in cont), default=None),
            "continuous_planned_max_step_rad": max((x["planned_max_step_rad"] for x in cont), default=None),
            "n_continuous_planned_step_over_transit_rate": sum(
                x["planned_max_step_rad"] > ST.TRANSIT_RATE * ST.CARRY_T / 36 for x in cont),
            "shifted": [x for x in rows if x["shifted"]]}
    dc = out["d10_carries"]
    clean = [x for x in dc if not x["shifted"]]
    out["summary"] = {
        "d10_carries": len(dc), "d10_shifted": [(x["trial"], x["op"], x["carry"], x["shift_rad"]) for x in dc if x["shifted"]],
        "d10_clean": len(clean), "d10_clean_first_step_max_rad": max(x["first_step_rad"] for x in clean),
        "d10_clean_first_step_min_rad": min(x["first_step_rad"] for x in clean),
        "first_segment_cap_rad": round(ST.TRANSIT_RATE * ST.CARRY_T / 36, 4),
        "d10_clean_with_slowed_segment": sum(bool(x["segments_slowed"]) for x in clean),
        "d10_clean_planned_max_step_rad": max(x["planned_max_step_rad"] for x in clean),
        "d10_clean_carries_with_planned_step_over_transit_rate": sum(
            x["planned_max_step_rad"] > ST.TRANSIT_RATE * ST.CARRY_T / 36 for x in clean),
        "d10_transits": len(out["d10_transits"]),
        "d10_transit_first_segment_s": sorted({x["first_segment_s"] for x in out["d10_transits"]}),
        "d10_transit_A_disp_first_0p3s_max_mm": max(x["A_disp_first_0p3s_mm"] for x in out["d10_transits"])}
    (HERE / "p2_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out["summary"], indent=1))
    for x in dc:
        if x["shifted"] or x["segments_slowed"]:
            print("D10 carry", x)
    for k, v in out["all_plans"].items():
        print(k, {kk: vv for kk, vv in v.items() if kk != "shifted"})


if __name__ == "__main__":
    main()
