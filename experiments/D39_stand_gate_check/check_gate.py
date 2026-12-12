"""D39 verification 1 (UNSCORED; kinematics only): the P-188 G-1 c carry stand gate (compile.CARRY_STAND_GATE_MM) on
every carry of the D28 compiled plans, with D35's own code.

Single process; mj_kinematics / mj_collision / mj_geomDistance only (D33 StandScene via D35 stand_clear); NO mj_step,
no seq_tour, no compile_batch, no full compile. The compiled plans are read read-only (D35 stand_clear.plan_files():
results/compiled/{batch,batch_greedy,batch_dfs_nowrap_partial,dev,pilot_d10} and d22_tour.json).

(a) D35 measure. D35 stand_clear.harvest() + m_carry() + merge() on every distinct compiled carry path, and D35
    analyze's robot no-hull value min(A no hull, B); the gate's own function Compiler.carry_stand_clear() on the same
    waypoints must give the same number (bit-identical).
(b) The gated compiler. Compiler.carry (gate 10 mm) and Compiler.carry with the gate off (stand_gate_mm=None), on
    every distinct carry INPUT of the plans (A's posture before the op, from/to grasp, Qc): fail reason, whether the
    chosen path equals the compiled one, and whether the passing branches (alts) change.
Edge-level outcome: an edge is removed when every one of its compiled paths fails the gate (D35 analyze rule).

Usage (WSL, repo root): PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 python experiments/D39_stand_gate_check/check_gate.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "experiments" / "D35_stand_gate"))
import stand_clear as SC  # noqa: E402  (D35, read-only import; brings D33 precheck as SC.PC and D28 compile as SC.CP)

PC, CP = SC.PC, SC.CP
RANK8 = ("reorient", "A", "COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z")
EDGE6 = ("reorient", "A", "COAX-p97:n+y:y+z", "COAX-p97:n-x:y+y")
ALLOWED_CARRIES_P184 = {                       # D35 README §2 table: carry edges in P-184 (1)'s allowed set
    RANK8, ("reorient", "A", "COAX-p97:n-y:y+z", "COAX-p97:n+z:y-y"),
    ("reorient", "A", "COAX-p97:n-y:y+z", "COAX-p97:n-x:y+y"), ("reorient", "A", "COAX-p97:n-x:y+y", "COAX-p97:n+z:y-y")}


def carry_inputs(qA0):
    """Distinct carry inputs (edge, A posture before, from, to, Qc) -> compiled chosen waypoints and sources."""
    out = {}
    for f in SC.plan_files():
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        tag = Path(f).parent.name + "/" + Path(f).stem
        for i, (st, op, qA, _gid) in enumerate(PC.walk_plan(r, qA0)):
            if op["op"] != "carry" or not op["plan"].get("chosen"):
                continue
            pl = op["plan"]
            e = PC.edge_t(st["edge"])
            key = (e, SC.rkey(qA, pl["Qc"]))
            m = out.setdefault(key, {"edge": e, "qA": np.array(qA), "from": pl["from"], "to": pl["to"],
                                     "Qc": np.array(pl["Qc"]), "compiled": [], "srcs": []})
            m["compiled"].append(np.array(pl["chosen"]["waypoints"]))
            m["srcs"].append(f"{tag}#{i}")
    return out


def main() -> None:
    t0 = time.perf_counter()
    Cm = CP.Compiler()                                  # gate on (CP.CARRY_STAND_GATE_MM)
    gate_m = Cm.stand_gate_mm / 1e3
    S = PC.StandScene(Cm.G, "p97", "c1")
    S.set_cube("full")
    qA0 = np.array(Cm.sol["A"]["q"])

    # (a) D35's measure on every distinct compiled carry path, and the gate's own function on the same path
    motions, nfiles, nops = SC.harvest(qA0)
    paths = []
    for m in motions.values():
        if m["kind"] != "carry":
            continue
        seg, _ = SC.m_carry(Cm, S, m)
        tot = SC.merge(seg)
        d35 = min(tot["robot_stand_A_no_hull_m"], tot["robot_stand_B_no_hull_m"])       # D35 analyze robot_nh
        wps = np.array(m["op"]["plan"]["chosen"]["waypoints"])
        g, per = Cm.carry_stand_clear(wps)
        paths.append({"edge": list(map(str, m["edge"])), "uses": len(m["srcs"]), "first_src": m["srcs"][0],
                      "d35_robot_no_hull_mm": round(d35 * 1e3, 3), "gate_fn_mm": round(g * 1e3, 3),
                      "identical": bool(g == d35), "passes_gate": bool(g >= gate_m)})
    print(f"(a) files {nfiles} ops {nops} distinct motions {len(motions)} carry paths {len(paths)} "
          f"{time.perf_counter() - t0:.0f} s", flush=True)

    # (b) the gated Compiler.carry (and the ungated one) on every distinct carry input
    ins = carry_inputs(qA0)
    rows = []
    for k, m in ins.items():
        Cm.stand_gate_mm = CP.CARRY_STAND_GATE_MM
        rg = Cm.carry(m["qA"], m["from"], m["to"], m["Qc"])
        Cm.stand_gate_mm = None
        ru = Cm.carry(m["qA"], m["from"], m["to"], m["Qc"])
        Cm.stand_gate_mm = CP.CARRY_STAND_GATE_MM
        comp = m["compiled"]
        same_compiled = all(np.array_equal(c, comp[0]) for c in comp)
        ch_g, ch_u = rg["chosen"], ru["chosen"]
        rows.append({
            "edge": list(map(str, m["edge"])), "uses": len(m["srcs"]), "first_src": m["srcs"][0],
            "compiled_paths_identical_across_uses": same_compiled,
            "ungated_fail": ru["fail"], "gated_fail": rg["fail"],
            "ungated_chosen_equals_compiled": ch_u is not None and np.array_equal(np.array(ch_u["waypoints"]), comp[0]),
            "gated_chosen_equals_compiled": ch_g is not None and np.array_equal(np.array(ch_g["waypoints"]), comp[0]),
            "gated_chosen_stand_mm": None if ch_g is None else round(ch_g["stand_clear_no_hull_m"] * 1e3, 3),
            "candidate_stand_mm": [None if c.get("stand_clear_no_hull_m") is None else
                                   round(c["stand_clear_no_hull_m"] * 1e3, 3) for c in rg["candidates"]],
            "alts_gated": len(rg.get("alts", [])), "alts_ungated": len(ru.get("alts", [])),
            "alts_same": [a["q_end"] for a in rg.get("alts", [])] == [a["q_end"] for a in ru.get("alts", [])]})
    print(f"(b) carry inputs {len(rows)} {time.perf_counter() - t0:.0f} s", flush=True)

    # per edge
    per_edge = defaultdict(lambda: {"paths": 0, "paths_fail": 0, "min_mm": 1e9, "max_mm": -1e9, "inputs": 0,
                                    "inputs_gated_fail": 0, "inputs_chosen_changed": 0, "inputs_alts_changed": 0,
                                    "fail_reasons": defaultdict(int)})
    for p in paths:
        e = per_edge[" ".join(p["edge"])]
        e["paths"] += 1
        e["paths_fail"] += not p["passes_gate"]
        e["min_mm"] = min(e["min_mm"], p["gate_fn_mm"])
        e["max_mm"] = max(e["max_mm"], p["gate_fn_mm"])
    for r in rows:
        e = per_edge[" ".join(r["edge"])]
        e["inputs"] += 1
        e["inputs_gated_fail"] += r["gated_fail"] is not None
        e["inputs_chosen_changed"] += (r["gated_fail"] is None) and not r["gated_chosen_equals_compiled"]
        e["inputs_alts_changed"] += not r["alts_same"]
        e["fail_reasons"][str(r["gated_fail"])] += 1
    removed = sorted(k for k, v in per_edge.items() if v["paths"] and v["paths_fail"] == v["paths"])
    allowed_keys = {" ".join(x) for x in ALLOWED_CARRIES_P184}
    out = {"meta": {"note": "D39 verification 1; static kinematics; UNSCORED; gate = compile.CARRY_STAND_GATE_MM",
                    "gate_mm": CP.CARRY_STAND_GATE_MM, "plan_files": nfiles, "ops_with_plan": nops,
                    "distinct_motions": len(motions), "carry_paths": len(paths), "carry_inputs": len(rows),
                    "runtime_s": round(time.perf_counter() - t0, 1), "vm_hwm_mb": SC.vm_hwm_mb(),
                    "omp_num_threads": os.environ.get("OMP_NUM_THREADS")},
           "summary": {"gate_fn_identical_to_d35_all_paths": all(p["identical"] for p in paths),
                       "edges_all_paths_fail": removed,
                       "allowed_edges_all_paths_fail": [x for x in removed if x in allowed_keys],
                       "edges_some_paths_fail": sorted(k for k, v in per_edge.items() if 0 < v["paths_fail"] < v["paths"]),
                       "non_failing_edge_inputs_gated_fail": sum(r["gated_fail"] is not None for r in rows
                                                                 if " ".join(r["edge"]) not in removed),
                       "non_failing_edge_inputs_chosen_changed": sum(
                           (r["gated_fail"] is None) and not r["gated_chosen_equals_compiled"] for r in rows
                           if " ".join(r["edge"]) not in removed),
                       "ungated_reproduces_compiled": sum(r["ungated_chosen_equals_compiled"] for r in rows),
                       "inputs": len(rows)},
           "per_edge": {k: {**v, "fail_reasons": dict(v["fail_reasons"])} for k, v in per_edge.items()},
           "paths": paths, "inputs": rows}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "check_gate.json").write_text(json.dumps(PC.jsonable(out), indent=1), encoding="utf-8")
    for k, v in sorted(per_edge.items(), key=lambda kv: kv[1]["min_mm"]):
        print(f"{k:58s} paths {v['paths']:3d} fail {v['paths_fail']:3d}  {v['min_mm']:7.3f}/{v['max_mm']:7.3f} mm  "
              f"inputs {v['inputs']:3d} gated_fail {v['inputs_gated_fail']:3d} chosen_changed "
              f"{v['inputs_chosen_changed']} alts_changed {v['inputs_alts_changed']} {dict(v['fail_reasons'])}")
    print(json.dumps(out["summary"], indent=1))
    print("DONE", out["meta"]["runtime_s"], "s VmHWM", out["meta"]["vm_hwm_mb"], flush=True)


if __name__ == "__main__":
    main()
