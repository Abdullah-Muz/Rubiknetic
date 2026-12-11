"""D35 analysis (UNSCORED; no MuJoCo; JSON only): per-edge stand clearance from results/stand_clear.json, the sim
calibration from D28's seq_dev tour records (read-only), and the edge sets failing a static stand gate.

Gate definitions evaluated (all on the static robot-stand distance of the moving/holding arms, A and B, min over the
edge's compiled motions; values capped at the 60 mm contact margin):
  metric  no_hull | hull    (D33: the finger meshes are visual-only in the simulation -> no_hull is the sim-like one)
  scope   carry   (reorients only, D33 PROPOSAL 2)  | all (every op kind: carry, a_receive, b_receive, turn)
  T       5, 10, 15 mm
  rule    edge fails if EVERY compiled path of it is < T (branch-independent failure); paths < T are also listed
          (a compile-time gate would reject those branches; if some path of the edge passes it is branch-dependent)

Usage: python experiments/D35_stand_gate/analyze.py   (writes results/edges.json, prints the tables)
"""
from __future__ import annotations

import glob
import json
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
GATES_MM = (5, 10, 15)


def k_from(e):
    return tuple(int(x) if isinstance(x, str) and x.isdigit() else x for x in e)


def ekey(e):
    return " ".join(map(str, e))


def allowed_p184():
    """As D30 fastplan.allowed_p184 (JSON only): run edges are those of coverage_x56 'allowed_non_run' complement;
    here: greedy ranks from coverage_coax_L6.json and the allowed_non_run list of coverage_x56_533000.json."""
    cov = json.loads((D28 / "results" / "coverage_coax_L6.json").read_text(encoding="utf-8"))
    order = [k_from(e) for e, _ in cov["greedy_order"]]
    x56 = json.loads((D28 / "results" / "coverage_x56_533000.json").read_text(encoding="utf-8"))
    non_run = {k_from(e) for e in x56["meta"]["allowed_non_run"]}
    return order, non_run


def phase_map(r, ops):
    """op index -> list of phase names of that op in a seq_tour record (seq_tour.py naming)."""
    ph = r.get("phases", {})
    names = list(ph)
    out, k, ncarry, tags = {}, 0, 0, set()
    for i, op in enumerate(ops):
        if op["op"] == "turn":
            tag = f"t{k}"
            while tag in tags:
                tag += "+"
            tags.add(tag)
            out[i] = [n for n in (f"TP_{tag}", f"TA_{tag}", f"TURN_{tag}", f"TR_{tag}") if n in ph]
        elif op["op"] == "carry":
            ncarry += 1
            s = "" if ncarry == 1 else f"#{ncarry}"
            out[i] = [n for n in (f"C1_park{s}", f"C2_carry{s}") if n in ph]
        else:
            k += 1
            pat = re.compile(rf"^(Z|P1|H\d|BACK|T1|R\d)_{k}(#\d+)?$")
            out[i] = [n for n in names if pat.match(n)]
    return out


def sim_calibration():
    """Per (plan tag, op index): executions and stand contact counts in the D28 seq_dev tour records."""
    per = defaultdict(lambda: {"runs": 0, "robot_stand_phases": 0, "cube_stand_phases": 0, "records": []})
    nrec = 0
    for f in sorted(glob.glob(str(D28 / "seq_dev" / "**" / "tour_*.json"), recursive=True)):
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        if not isinstance(r, dict) or not r.get("plan") or "phases" not in r:
            continue
        nrec += 1
        plan = json.loads((D28 / r["plan"]).read_text(encoding="utf-8"))
        tag = Path(r["plan"]).parent.name + "/" + Path(r["plan"]).stem
        for i, names in phase_map(r, plan["ops"]).items():
            if not names:
                continue
            p = per[f"{tag}#{i}"]
            p["runs"] += 1
            p["robot_stand_phases"] += sum(1 for n in names if (r["phases"][n] or {}).get("robot_stand", 0) > 0)
            p["cube_stand_phases"] += sum(1 for n in names if (r["phases"][n] or {}).get("cube_stand", 0) > 0)
            p["records"].append(str(Path(f).relative_to(D28)))
    return per, nrec


def main() -> None:
    sc = json.loads((HERE / "results" / "stand_clear.json").read_text(encoding="utf-8"))
    order, non_run = allowed_p184()
    rank = {e: i + 1 for i, e in enumerate(order[:8])}
    allowed = set()
    cal, nrec = sim_calibration()
    edges = defaultdict(lambda: {"paths": []})
    for row in sc["rows"]:
        e = k_from(row["edge"])
        t = row["total"]
        sim_runs = sum(cal[s]["runs"] for s in row["srcs"] if s in cal)
        sim_rs = sum(cal[s]["robot_stand_phases"] for s in row["srcs"] if s in cal)
        sim_cs = sum(cal[s]["cube_stand_phases"] for s in row["srcs"] if s in cal)
        robot_nh = min(t["robot_stand_A_no_hull_m"], t["robot_stand_B_no_hull_m"])
        robot_h = min(t["robot_stand_A_m"], t["robot_stand_B_m"])
        # the segment and body of the no-hull minimum
        segs = row["segments"]
        arm = "A" if t["robot_stand_A_no_hull_m"] <= t["robot_stand_B_no_hull_m"] else "B"
        sname = min(segs, key=lambda s: segs[s][f"robot_stand_{arm}_no_hull_m"])
        near = (segs[sname].get("nearest") or {}).get(f"{arm}_no_hull")
        edges[e]["kind"] = row["kind"]
        edges[e]["paths"].append({"uses": row["uses"], "robot_no_hull_mm": round(robot_nh * 1e3, 1),
                                  "robot_hull_mm": round(robot_h * 1e3, 1),
                                  "A_no_hull_mm": round(t["robot_stand_A_no_hull_m"] * 1e3, 1),
                                  "B_no_hull_mm": round(t["robot_stand_B_no_hull_m"] * 1e3, 1),
                                  "A_hull_mm": round(t["robot_stand_A_m"] * 1e3, 1),
                                  "B_hull_mm": round(t["robot_stand_B_m"] * 1e3, 1),
                                  "cube_mm": round(t["cube_stand_m"] * 1e3, 1),
                                  "min_segment_no_hull": sname, "min_arm_no_hull": arm, "nearest_no_hull": near,
                                  "sim_runs": sim_runs, "sim_robot_stand_phases": sim_rs,
                                  "sim_cube_stand_phases": sim_cs, "first_src": row["srcs"][0],
                                  "joint_linear_approx": row["info"].get("joint_linear_approx")})
    out_edges = []
    for e, v in edges.items():
        ps = v["paths"]
        status = ("run" if (e not in non_run and e not in {order[4], order[5]}) else
                  "allowed (greedy rank %d)" % rank[e] if e in non_run else "EXCLUDED (greedy rank %d)" % rank[e])
        if not status.startswith("EXCLUDED"):
            allowed.add(e)
        rec = {"edge": list(map(str, e)), "kind": v["kind"], "status": status, "greedy_rank": rank.get(e),
               "distinct_paths": len(ps), "compiled_uses": sum(p["uses"] for p in ps),
               "robot_no_hull_min_mm": min(p["robot_no_hull_mm"] for p in ps),
               "robot_no_hull_max_mm": max(p["robot_no_hull_mm"] for p in ps),
               "robot_hull_min_mm": min(p["robot_hull_mm"] for p in ps),
               "robot_hull_max_mm": max(p["robot_hull_mm"] for p in ps),
               "A_no_hull_min_mm": min(p["A_no_hull_mm"] for p in ps), "B_no_hull_min_mm": min(p["B_no_hull_mm"] for p in ps),
               "A_hull_min_mm": min(p["A_hull_mm"] for p in ps), "B_hull_min_mm": min(p["B_hull_mm"] for p in ps),
               "cube_min_mm": min(p["cube_mm"] for p in ps),
               "min_segment_no_hull": min(ps, key=lambda p: p["robot_no_hull_mm"])["min_segment_no_hull"],
               "nearest_no_hull": min(ps, key=lambda p: p["robot_no_hull_mm"])["nearest_no_hull"],
               "sim_runs": sum(p["sim_runs"] for p in ps),
               "sim_robot_stand_phases": sum(p["sim_robot_stand_phases"] for p in ps),
               "sim_cube_stand_phases": sum(p["sim_cube_stand_phases"] for p in ps),
               "paths": sorted(ps, key=lambda p: p["robot_no_hull_mm"])}
        out_edges.append(rec)
    korder = {"carry": 0, "a_receive": 1, "b_receive": 2, "turn": 3}
    out_edges.sort(key=lambda r: (korder[r["kind"]], r["robot_no_hull_min_mm"]))

    gates = {}
    for metric in ("no_hull", "hull"):
        for scope in ("carry", "all"):
            for T in GATES_MM:
                fail_all, fail_some = [], []
                for r in out_edges:
                    if scope == "carry" and r["kind"] != "carry":
                        continue
                    vals = [p[f"robot_{metric}_mm"] for p in r["paths"]]
                    if all(x < T for x in vals):
                        fail_all.append(r["edge"])
                    elif any(x < T for x in vals):
                        fail_some.append(r["edge"])
                gates[f"{metric}/{scope}/{T}mm"] = {
                    "edges_all_paths_fail": fail_all,
                    "allowed_edges_all_paths_fail": [x for x in fail_all if k_from(x) in allowed],
                    "edges_some_paths_fail": fail_some,
                    "allowed_edges_some_paths_fail": [x for x in fail_some if k_from(x) in allowed]}
    res = {"meta": {"source": "results/stand_clear.json", "sim_records": nrec, "gates_mm": GATES_MM,
                    "allowed_edges": len(allowed),
                    "note": "UNSCORED; static kinematics; robot = min over arms A and B; values capped at 60 mm"},
           "edges": out_edges, "gates": gates}
    (HERE / "results" / "edges.json").write_text(json.dumps(res, indent=1), encoding="utf-8")

    print(f"sim records {nrec}; edges {len(out_edges)} (allowed {len(allowed)})")
    print(f"{'kind':9s} {'edge':58s} {'status':26s} {'paths':>5s} {'uses':>5s} {'noHull min/max':>15s} "
          f"{'hull min/max':>13s} {'cube':>5s} {'sim runs/stand':>14s}  min at")
    for r in out_edges:
        print(f"{r['kind']:9s} {' '.join(r['edge'][1:]):58s} {r['status']:26s} {r['distinct_paths']:5d} "
              f"{r['compiled_uses']:5d} {r['robot_no_hull_min_mm']:6.1f}/{r['robot_no_hull_max_mm']:5.1f}   "
              f"{r['robot_hull_min_mm']:6.1f}/{r['robot_hull_max_mm']:5.1f} {r['cube_min_mm']:5.1f} "
              f"{r['sim_runs']:7d}/{r['sim_robot_stand_phases']:<3d}     {r['min_segment_no_hull']} {r['nearest_no_hull']}")
    for g, v in gates.items():
        print(g, "fail(all paths):", [" ".join(x[1:]) for x in v["edges_all_paths_fail"]],
              "| some paths:", [" ".join(x[1:]) for x in v["edges_some_paths_fail"]])


if __name__ == "__main__":
    main()
