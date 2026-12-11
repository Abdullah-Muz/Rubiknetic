"""D34: summary tables from results/planner_replan.json and results/compile_*.json -> results/summary.json.

Usage (repo root): python experiments/D34_replan_feasibility/analyze.py
"""
import json
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
R = HERE / "results"
WALL_S = {"handoff": 375.0, "reorient": 375.0, "turn": 470.0}       # D28 planner.WALL_S (INFERENCE model)


def st(v):
    a = np.asarray([x for x in v if x is not None], float)
    if not len(a):
        return None
    return {"n": int(len(a)), "mean": round(float(a.mean()), 3), "min": round(float(a.min()), 3),
            "p50": round(float(np.median(a)), 3), "max": round(float(a.max()), 3)}


def fault_rows(d):
    rows = []
    for p in d["part_a"]:
        for b in p["boundaries"]:
            for f in b.get("faults", []):
                rows.append(("A", b, f))
    for r in d["part_b"]:
        for c in r["cuts"]:
            rows.append(("B", c, c["fault"]))
    return rows


def main():
    d = json.loads((R / "planner_replan.json").read_text(encoding="utf-8"))
    out = {"planner": {}, "compile": [], "latency": {}}
    for part in ("A", "B"):
        F = [(b, f) for p_, b, f in fault_rows(d) if p_ == part]
        same_moves = sum(f["solve_tight"]["moves"] == f["explicit_fix"] for _, f in F)
        dh = [f["tight_canon"]["cost"][0] - f["tight_mid"]["cost"][0] for _, f in F]
        ret = [b["return_to_start"] for b, _ in F]
        dh_ret = [f["tight_canon"]["cost"][0] + r[0] - f["tight_mid"]["cost"][0] for (b, f), r in zip(F, ret)]
        mid_s = [WALL_S["handoff"] * f["tight_mid"]["cost"][0] + WALL_S["reorient"] * f["tight_mid"]["cost"][1]
                 + WALL_S["turn"] * f["solve_tight"]["len"] for _, f in F]
        out["planner"][part] = {
            "n_fault_cases": len(F),
            "by_fault": dict(Counter(f["fault"] for _, f in F)),
            "tight_solution_equals_explicit_fix": same_moves,
            "canon_minus_mid_handoffs": st(dh),
            "canon_minus_mid_negative": sum(x < 0 for x in dh),
            "canon_plus_return_minus_mid_handoffs": st(dh_ret),
            "mid_replan_model_tour_s": st(mid_s),
            "t20_len_minus_tight_len": st(f["solve_t20"]["len"] - f["solve_tight"]["len"] for _, f in F),
            "mid_cost_by_next_op": {k: st(f["tight_mid"]["cost"][0] for b, f in F if b.get("next_op", "") == k)
                                    for k in sorted({b.get("next_op", "") for b, _ in F})},
        }
    nomA = [b for p in d["part_a"] for b in p["boundaries"] if "nom_canon" in b]
    out["planner"]["A_nominal_canon_minus_mid_handoffs"] = st(
        b["nom_canon"]["cost"][0] - b["nom_mid"]["cost"][0] for b in nomA)
    out["planner"]["A_nominal_canon_minus_mid_negative"] = sum(
        b["nom_canon"]["cost"][0] < b["nom_mid"]["cost"][0] for b in nomA)
    for f in sorted(R.glob("compile_*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        out["compile"].append({
            "file": f.name, "plan": c["meta"]["plan"], "k": c["meta"]["k"], "case": c["meta"]["case"],
            "boundary": c.get("boundary"), "moves": c.get("moves"), "solver": c.get("solver"),
            "plan_cost": c.get("plan_cost"), "planner_s": c.get("planner_s"), "n_ops": c.get("n_ops"),
            "op_kinds": c.get("op_kinds"), "fail": c.get("fail"), "timed_out": c.get("timed_out"),
            "compile_s": c.get("compile_s"), "compiler_init_s": c.get("compiler_init_s"),
            "total_s": c.get("total_s"), "VmHWM_MB": round(c["VmHWM_kB"] / 1024, 1) if c.get("VmHWM_kB") else None,
            "search": c.get("search"), "branches": c.get("branches"),
            "posture_check_vs_orig_op_k": c.get("posture_check_vs_orig_op_k"),
            "steps_equal_orig_suffix": c.get("steps_equal_orig_suffix"),
            "regression_max_dq": (c.get("regression_vs_orig_ops") or {}).get("max_dq"),
            "carry_precondition_pass_fraction": c.get("carry_precondition_pass_fraction"),
            "min_pose_clear_m": c.get("min_pose_clear_m"),
            "compile_s_per_op": round(c["compile_s"] / c["n_ops"], 1) if c.get("n_ops") else None})
    ok = [c for c in out["compile"] if c["fail"] is None and c["n_ops"]]
    out["latency"] = {
        "solver_tables_build_s": d["meta"]["solver_tables_build_s"],
        "solver_tight_s_A": st(f["solve_tight"]["solve_s"] for p_, _, f in fault_rows(d) if p_ == "A"),
        "solver_tight_s_B": st(f["solve_tight"]["solve_s"] for p_, _, f in fault_rows(d) if p_ == "B"),
        "planner_s_A": st(f["tight_mid"]["plan_s"] for p_, _, f in fault_rows(d) if p_ == "A"),
        "planner_s_B": st(f["tight_mid"]["plan_s"] for p_, _, f in fault_rows(d) if p_ == "B"),
        "compile_s_per_op_measured": st(c["compile_s_per_op"] for c in ok),
        "compiler_init_s": st(c["compiler_init_s"] for c in out["compile"]),
        "note": "compile per op is from <= 3 single-process compiles; INFERENCE when extrapolated"}
    (R / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
