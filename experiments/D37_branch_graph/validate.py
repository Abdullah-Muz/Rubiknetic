"""D37 step 2: validate the branch graph against every committed compiled plan (UNSCORED; offline; no step calls
except FK for the carry end-grasp gate).

Step level: every recorded op (the compiler's own result at the exact posture) vs the graph's result for the class
the posture falls in (same edge, same compiler variant): ok/fail, number of alternatives, and the class of the
alternative the compiler took.
Plan level: compile._dfs replayed on the graph (bgraph.emulate) for every plan's step list, under the compiler
variant that produced the record, vs the recorded outcome (compiled / failed at step i).

Usage (WSL, repo root): python experiments/D37_branch_graph/validate.py --graph experiments/D37_branch_graph/results/graph.json
          --out experiments/D37_branch_graph/results/validate.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402
import bgraph as BGm  # noqa: E402

VER = {"greedy": "greedy", "dfs_nowrap": "dfs_nowrap", "dfs_unwound": "dfs_unwound", "d22_regression": "dfs_unwound"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graph", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t0 = time.perf_counter()
    Cm = K.CP.Compiler()
    G = BGm.BG(a.graph, Cm)
    hist = K.load_history(Cm)
    out = {"meta": {"graph": a.graph, "graph_meta": G.meta, "history_plans": len(hist)}}

    # ---------------------------------------------------------------- step level -------------------------------
    rows = []
    for tag, ver, r, q0, g0 in hist:
        v = VER[ver]
        for i, st, op, q, g in K.walk(r, q0, g0):
            o = K.op_obs(tag, ver, i, st, op, q, g)
            e = K.PC.edge_t(st["edge"])
            c = G.C.find(g, q) if g is not None else None
            o["cls"] = c["id"] if c else None
            o["dq_to_rep"] = float(np.max(np.abs(c["q"] - q))) if c else None
            if c is None:
                o["pred"] = {"exact_gate": "outside", "rep_gate": "outside"}
                rows.append(o)
                continue
            pred = {}
            for gm, ql in (("exact_gate", q), ("rep_gate", None)):
                status, succ, why = G.successors(c["id"], ql if ql is not None else c["q"], e, v,
                                                 "path" if gm == "exact_gate" else "rep")
                p = {"status": status, "why": why, "n_alts": len(succ)}
                if o["kind"] in ("a_receive", "carry") and o["ok"] and status == "ok":
                    tg = e[4] if o["kind"] == "a_receive" else e[3]
                    ce = G.C.find(tg, o["q_end"])
                    o["end_cls"] = ce["id"] if ce else None
                    b = o.get("branch") or 0
                    p["end_cls_pred"] = succ[b][0] if b < len(succ) else None
                    p["end_match"] = bool(ce is not None and b < len(succ) and succ[b][0] == ce["id"])
                pred[gm] = p
            o["pred"] = pred
            o.pop("q", None)
            o.pop("q_end", None)
            rows.append(o)

    def agree(rows_, gm):
        n = Counter()
        for o in rows_:
            p = o["pred"].get(gm)
            if isinstance(p, str):
                n["outside_graph"] += 1
                continue
            if p["status"] == "unknown":
                n["unknown"] += 1
                continue
            n["n"] += 1
            pok = p["status"] == "ok"
            n["ok_agree"] += pok == o["ok"]
            n["rec_ok_pred_fail"] += o["ok"] and not pok
            n["rec_fail_pred_ok"] += (not o["ok"]) and pok
            n["rec_fail"] += not o["ok"]
            n["rec_fail_pred_fail"] += (not o["ok"]) and not pok
            if "end_match" in p:
                n["end_n"] += 1
                n["end_match"] += p["end_match"]
            if o.get("n_branches") is not None and o["ok"] and pok:
                n["nb_n"] += 1
                n["nb_match"] += p["n_alts"] == o["n_branches"]
        return dict(n)

    step = {}
    for gm in ("exact_gate", "rep_gate"):
        step[gm] = {"all": agree(rows, gm)}
        for kind in ("turn", "b_receive", "a_receive", "carry"):
            step[gm][kind] = agree([o for o in rows if o["kind"] == kind], gm)
        for ver in sorted({o["ver"] for o in rows}):
            step[gm]["ver:" + ver] = agree([o for o in rows if o["ver"] == ver], gm)
    out["step_level"] = step
    dis = [o for o in rows if not isinstance(o["pred"].get("exact_gate"), str)
           and o["pred"]["exact_gate"]["status"] != "unknown"
           and ((o["pred"]["exact_gate"]["status"] == "ok") != o["ok"] or o["pred"]["exact_gate"].get("end_match") is False)]
    out["step_disagreements"] = dis[:200]
    out["step_disagreement_count"] = len(dis)
    out["step_disagreement_by_edge"] = Counter(" ".join(o["edge"]) + " " + o["kind"] for o in dis).most_common()
    out["step_unknown_by_cls"] = Counter(o["cls"] for o in rows if not isinstance(o["pred"].get("exact_gate"), str)
                                         and o["pred"]["exact_gate"]["status"] == "unknown").most_common()
    out["step_outside"] = len([o for o in rows if o["cls"] is None])
    # distinct (class, edge) pairs observed, and whether outcomes within one class agree with each other
    by = defaultdict(set)
    for o in rows:
        if o["cls"] is not None:
            by[(o["cls"], " ".join(o["edge"]), o["ver"])].add(o["ok"])
    out["class_homogeneity"] = {"pairs": len(by), "mixed_outcome_pairs": [list(k) for k, v in by.items() if len(v) > 1]}
    print("step level", json.dumps(step["exact_gate"]["all"]), flush=True)

    # ------------------------------------------------- carry end-grasp gate at the exact recorded postures ------
    gate_rows = []
    for o in rows:
        if o["kind"] == "carry":
            gate_rows.append(o)
    out["carry_gate_note"] = ("compile.carry rejects a start posture whose FK rotation, carried by Qc, differs from the "
                              "plan's grasp by > 1e-6 (np.allclose atol); DFS dead ends are not recorded, so only "
                              "the recorded ops are listed")

    # residual distribution of history postures by how they were reached
    res_by = defaultdict(list)
    for tag, ver, r, q0, g0 in hist:
        prev = "start"
        for i, st, op, q, g in K.walk(r, q0, g0):
            if g is not None and op["op"] in ("carry", "turn", "b_receive"):
                res_by[prev].append(K.grasp_residual(Cm, q, g))
            if op["op"] == "a_receive":
                prev = "transit_landing"
            elif op["op"] == "carry":
                prev = "carry_landing"
    out["posture_residual"] = {k: {"n": len(v), "gt_1e-6": int(np.sum(np.array(v) > 1e-6)),
                                   "p50": float(np.median(v)), "max": float(np.max(v))} for k, v in res_by.items()}
    # gate pass rate of the graph's own landing postures (all alternatives of carries and transits)
    land = defaultdict(lambda: [0, 0])
    for cid, node in G.nodes.items():
        for k, r in node["steps"].items():
            e = K.PC.edge_t(k.split("|"))
            if e[0] == "reorient":
                for a_ in r["relaxed"]["alts"]:
                    land["carry_landing"][0] += 1
                    land["carry_landing"][1] += K.grasp_residual(Cm, a_["q"], e[3]) <= 1e-6
        for k, r in node["transit"].items():
            e = K.PC.edge_t(k.split("|"))
            for a_ in r["alts"]:
                land["transit_landing"][0] += 1
                land["transit_landing"][1] += K.grasp_residual(Cm, a_["q"], e[4]) <= 1e-6
    out["graph_landing_residual_le_1e-6"] = {k: {"n": v[0], "pass": int(v[1])} for k, v in land.items()}

    # ------------------------------------------------------------------- plan level -----------------------------
    plans = []
    for tag, ver, r, q0, g0 in hist:
        v = VER[ver]
        c0 = G.C.find(g0, q0) if g0 else None
        row = {"src": tag, "ver": ver, "n_steps": len(r["steps"]), "rec_ok": r.get("fail") is None,
               "rec_fail": r.get("fail"), "start_cls": c0 and c0["id"],
               "rec_branches_nonzero": sum(1 for op in r.get("ops", []) if op["plan"].get("branch", 0))}
        for gm in BGm.GATES:
            if c0 is None:
                row[gm] = {"status": "outside"}
                continue
            em = G.emulate(r["steps"], c0["id"], q0, v, gm)
            row[gm] = {"status": em["status"], "fail": em["fail"], "expansions": em["expansions"],
                       "hit_max": em["hit_max"]}
            if em["path"] is not None and row["rec_ok"]:
                # recorded A-branch path (classes after each a_receive / carry) vs the emulated first success
                rec_path = []
                for i, st, op, q, g in K.walk(r, q0, g0):
                    if op["op"] in ("a_receive", "carry") and op["plan"].get("chosen"):
                        ch = op["plan"]["chosen"]
                        tg = op["A_gid"]
                        cc = G.C.find(tg, ch["q_grasp"] if op["op"] == "a_receive" else ch["q_end"])
                        rec_path.append(cc and cc["id"])
                emp = [c for (c, n), st in zip(em["path"], r["steps"])
                       if st["kind"] == "reorient" or (st["kind"] == "handoff" and st["edge"][1] == "B")]
                row[gm]["path_equal"] = rec_path == emp
        plans.append(row)

    def plan_agree(rows_, gm):
        n = Counter()
        for p in rows_:
            s = p[gm]["status"]
            n[f"pred_{s}"] += 1
            if s in ("ok", "fail"):
                n["decided"] += 1
                n["agree"] += (s == "ok") == p["rec_ok"]
                if not p["rec_ok"] and s == "fail":
                    n["fail_step_equal"] += p[gm]["fail"]["step"] == p["rec_fail"]["step"]
                    n["fail_kind_equal"] += p[gm]["fail"]["kind"] == p["rec_fail"]["kind"]
                if p["rec_ok"] and s == "ok" and "path_equal" in p[gm]:
                    n["path_equal"] += p[gm]["path_equal"]
            n["rec_ok"] += p["rec_ok"]
        return dict(n)

    pl = {}
    for gm in BGm.GATES:
        pl[gm] = {ver: plan_agree([p for p in plans if p["ver"] == ver], gm) for ver in sorted({p["ver"] for p in plans})}
        pl[gm]["all"] = plan_agree(plans, gm)
    out["plan_level"] = pl
    out["plans"] = plans
    for gm in BGm.GATES:
        print("plan level", gm, json.dumps(pl[gm]), flush=True)

    # ------------------------------------- D33 downstream: rank 3 landing postures, next carries ------------------
    r3 = K.ekey(("reorient", "A", "COAX-p97:n-x:y+y", "COAX-p97:n-y:y+z"))
    ds = []
    for cid, node in G.nodes.items():
        r = node["steps"].get(r3)
        if not r:
            continue
        for a_, c2 in zip(r["relaxed"]["alts"], r["relaxed"]["alt_cls"]):
            row = {"from": cid, "rank3_strict_ok": r["ok"], "land_cls": c2,
                   "land_residual": K.grasp_residual(Cm, a_["q"], "COAX-p97:n-y:y+z"), "next": {}}
            for e in G.edges:
                if e[0] == "reorient" and e[2] == "COAX-p97:n-y:y+z":
                    st_, succ, why = G.successors(c2, np.array(a_["q"]), e, "dfs_unwound", "path")
                    st2, succ2, _ = G.successors(c2, np.array(a_["q"]), e, "dfs_unwound", "none")
                    row["next"][K.ekey(e)] = {"strict_path_gate": st_, "why": why, "relaxed": st2}
            ds.append(row)
    out["rank3_downstream"] = ds
    out["meta"]["runtime_s"] = time.perf_counter() - t0
    out["meta"]["vm_hwm_mb"] = K.vm_hwm_mb()
    Path(a.out).write_text(json.dumps(K.jsonable(out), indent=1), encoding="utf-8")
    print("DONE", f"{out['meta']['runtime_s']:.0f} s", "VmHWM", out["meta"]["vm_hwm_mb"], flush=True)


if __name__ == "__main__":
    main()
