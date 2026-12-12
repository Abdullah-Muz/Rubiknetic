"""D39 verification 2 (UNSCORED; planner only; no MuJoCo, no compile): D35's plannability check (gate_cost.six_move,
1000 six-move draws random_scramble(6, 533000 + j)) with the planner's allowed set derived from the gate.

The allowed set is built as D35's numbers were: P-184 (1) (D30 fastplan.allowed_p184) minus every allowed edge whose
EVERY compiled path fails the gate (here read from verification 1's results/check_gate.json, the gate function on all
compiled carry paths). It is also compared with compile_batch.allowed_set(8, (5, 6, 8)), the set the two recompiles of
verification 3 use. The D10 pilot sequences s28146 / s28147 are planned with it (planner.plan steps, for comparison
with the recompiled plans).

Usage (WSL, repo root): PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 python experiments/D39_stand_gate_check/plannable.py
"""
from __future__ import annotations

import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "experiments" / "D35_stand_gate"))
import gate_cost as GC  # noqa: E402  (D35, read-only import: D30 fastplan, D28 planner)

sys.path.insert(0, str(REPO / "experiments" / "D28_g4_planner"))
import compile_batch as CB  # noqa: E402  (imports compile.py: module definitions only, no model is built here)

FP, PL = GC.FP, GC.PL
D35_SIX = {"P184_allowed": (1000, 14.572, 5.871), "P184_minus_rank8": (1000, 17.262, 5.216)}
D35_PAIRED = {"handoffs_delta_mean": 2.69, "reorients_delta_mean": -0.655, "hours_delta_mean": 0.212,
              "draws_costlier": 732}


def main() -> None:
    t0 = time.time()
    chk = json.loads((HERE / "results" / "check_gate.json").read_text(encoding="utf-8"))
    removed = {GC.k_from(e.split(" ")) for e in chk["summary"]["edges_all_paths_fail"]}
    F = FP.Fast("coax")
    ALLOWED, _EXCL, _RUN, ORDER = FP.allowed_p184()
    gated = frozenset(ALLOWED - removed)
    cb = frozenset(CB.allowed_set(8, (5, 6, 8)))
    res = {"meta": {"note": "D39 verification 2; planner only; MODELLED hours (D28 WALL_S); UNSCORED"},
           "removed_by_gate_from_P184": sorted(map(GC.sname, ALLOWED - gated)),
           "gated_set_edges": len(gated), "equals_P184_minus_rank8": gated == frozenset(ALLOWED - {GC.RANK8}),
           "equals_compile_batch_k8_x568": gated == cb, "rank8_is_greedy_rank_8": ORDER[7] == GC.RANK8}
    base, base_c = GC.six_move(F, frozenset(ALLOWED))
    gate, _ = GC.six_move(F, gated, base_c)
    res["six_move_533000"] = {"P184_allowed": base, "gated": gate}
    res["vs_d35"] = {
        "base_equal": (base["planned"], base["handoffs_mean"], base["reorients_mean"]) == D35_SIX["P184_allowed"],
        "gated_equal": (gate["planned"], gate["handoffs_mean"], gate["reorients_mean"]) == D35_SIX["P184_minus_rank8"],
        "paired_equal": {k: gate["paired_vs_base"][k] == v for k, v in D35_PAIRED.items()}}
    trials = {t["seed"]: t for t in json.loads((REPO / "experiments/E9_scored_g4/pilot_d10/trials.json")
                                                .read_text(encoding="utf-8"))["trials"]}
    d35 = {r["seed"]: r for r in json.loads((REPO / "experiments/D35_stand_gate/results/gate_cost.json")
                                             .read_text(encoding="utf-8"))["pilot_d10"]}
    res["pilot"] = {}
    for seed in (28146, 28147):
        t = trials[seed]
        p = PL.plan(F.B, F.G, F.start, GC.parse(t["sequence"]), allowed=set(gated))
        steps = [GC.sname(s["edge"]) for s in p["steps"]]
        res["pilot"][str(seed)] = {"sequence": t["sequence"], "cost": list(p["cost"]), "steps": steps,
                                   "rank8_uses": sum(s == GC.sname(GC.RANK8) for s in steps),
                                   "equals_d35_steps": steps == d35[seed]["sets"]["P184_minus_rank8"]["steps"]}
    res["meta"]["runtime_s"] = round(time.time() - t0, 1)
    res["meta"]["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "plannable.json").write_text(json.dumps(res, indent=1, default=list), encoding="utf-8")
    show = {k: v for k, v in res.items() if k not in ("six_move_533000", "pilot")}
    print(json.dumps(show, indent=1))
    for n, o in res["six_move_533000"].items():
        print("six", n, {k: v for k, v in o.items() if k != "unplannable_draws"}, len(o["unplannable_draws"]))
    for s, v in res["pilot"].items():
        print("pilot", s, v["sequence"], v["cost"], "rank8", v["rank8_uses"], "equals D35 steps", v["equals_d35_steps"])
    print("DONE", res["meta"]["runtime_s"], "s peak RSS", res["meta"]["peak_rss_mb"], "MB", flush=True)


if __name__ == "__main__":
    main()
