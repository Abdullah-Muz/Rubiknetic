"""D35 planner-only cost of excluding stand-gate-failing edges (UNSCORED; no MuJoCo, no compile).

Uses D30 fastplan.Fast.cost (equal to D28 planner.plan()["cost"] on 1,320 D30 cross-check cases) and D30's WALL_S
model (MODELLED hours: 375 s per handoff or reorient, 470 s per turn; INFERENCE, calibrated on six-move tours).
Edge sets: P-184 (1) allowed set (18 edges, D30 fastplan.allowed_p184), minus greedy rank 8, and minus the allowed
edges that fail each static stand gate on every compiled path (results/edges.json from analyze.py).

(a) six-move draws random_scramble(6, 533000 + j), j < 1000 (as D28 coverage_allowed.py / D30 crosscheck.py)
(b) D30 G6 pools (dev 610000-610039, held-out 620000-620039): t20 solution (D30 baseline) and best-of-all (pool_all)
(c) the six D10 pilot sequences (E9 pilot_d10/trials.json, read-only): fastplan cost and a live planner.plan() step
    list per edge set, compared with the compiled plan's plan_cost

Usage (WSL, repo root): PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 python experiments/D35_stand_gate/gate_cost.py
"""
from __future__ import annotations

import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D30 = REPO / "experiments" / "D30_g6_edge_value"
sys.path.insert(0, str(D30))
import fastplan as FP  # noqa: E402  (D30, read-only import; puts D28 planner and src/ on sys.path)
import common as CM  # noqa: E402
import planner as PL  # noqa: E402
from rubiknetic.cube_logic.notation import parse  # noqa: E402
from rubiknetic.cube_logic.scramble import random_scramble  # noqa: E402

RANK8 = ("reorient", "A", "COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z")


def k_from(e):
    return tuple(int(x) if isinstance(x, str) and x.isdigit() else x for x in e)


def sname(s):
    return " ".join(map(str, s))


def mean(xs):
    return round(sum(xs) / len(xs), 4) if xs else None


def six_move(F, allowed, base_costs=None):
    costs = [F.cost(random_scramble(6, 533000 + j), allowed) for j in range(1000)]
    ok = [c for c in costs if c is not None]
    out = {"planned": len(ok), "n": 1000, "unplannable_draws": [533000 + j for j, c in enumerate(costs) if c is None],
           "handoffs_mean": mean([c[0] for c in ok]), "reorients_mean": mean([c[1] for c in ok]),
           "handoffs_max": max(c[0] for c in ok) if ok else None, "reorients_max": max(c[1] for c in ok) if ok else None,
           "hours_mean_planned": mean([FP.wall_h(c, 6) for c in ok])}
    if base_costs is not None:
        both = [(b, c) for b, c in zip(base_costs, costs) if b is not None and c is not None]
        out["paired_vs_base"] = {"n_both": len(both),
                                 "handoffs_delta_mean": mean([c[0] - b[0] for b, c in both]),
                                 "reorients_delta_mean": mean([c[1] - b[1] for b, c in both]),
                                 "hours_delta_mean": mean([FP.wall_h(c, 6) - FP.wall_h(b, 6) for b, c in both]),
                                 "draws_costlier": sum(1 for b, c in both if c != b)}
    return out, costs


def pools(F, scs, allowed, base=None):
    out = {}
    for pol in ("t20", "pool_all"):
        rows = []
        for sc in scs:
            r = CM.best(F, sc, CM.policy_members(sc, pol), allowed)
            rows.append(None if r is None else {"seed": sc["seed"], "h": r[0], "handoffs": r[1][0],
                                                "reorients": r[1][1], "moves": r[2]})
        ok = [r for r in rows if r]
        o = {"n": len(rows), "plannable": len(ok), "unplannable_seeds": [sc["seed"] for sc, r in zip(scs, rows) if not r],
             "hours_mean": mean([r["h"] for r in ok]), "handoffs_mean": mean([r["handoffs"] for r in ok]),
             "reorients_mean": mean([r["reorients"] for r in ok]), "rows": rows}
        if base is not None:
            b = base[pol]["rows"]
            both = [(x, y) for x, y in zip(b, rows) if x and y]
            o["paired_vs_base"] = {"n_both": len(both), "hours_delta_mean": mean([y["h"] - x["h"] for x, y in both]),
                                   "hours_delta_max": round(max(y["h"] - x["h"] for x, y in both), 4) if both else None,
                                   "scrambles_costlier": sum(1 for x, y in both if y["h"] > x["h"] + 1e-9),
                                   "handoffs_delta_mean": mean([y["handoffs"] - x["handoffs"] for x, y in both]),
                                   "reorients_delta_mean": mean([y["reorients"] - x["reorients"] for x, y in both])}
        out[pol] = o
    return out


def main() -> None:
    t0 = time.time()
    F = FP.Fast("coax")
    ALLOWED, EXCL, RUN, ORDER = FP.allowed_p184()
    assert ORDER[7] == RANK8 and RANK8 in ALLOWED, ORDER[7]
    ed = json.loads((HERE / "results" / "edges.json").read_text(encoding="utf-8"))
    sets = {"P184_allowed": frozenset(ALLOWED), "P184_minus_rank8": frozenset(ALLOWED - {RANK8})}
    gate_of = {}
    for g, v in ed["gates"].items():
        rm = {k_from(x) for x in v["allowed_edges_all_paths_fail"]}
        s = frozenset(ALLOWED - rm)
        name = next((n for n, x in sets.items() if x == s), None)
        if name is None:
            name = f"P184_minus_gate[{g}]"
            sets[name] = s
        gate_of[g] = {"set": name, "removed": sorted(map(sname, rm))}
    res = {"meta": {"states": len(F.states), "allowed_edges": len(ALLOWED), "wall_s": FP.WALL_S,
                    "note": "planner only; MODELLED hours (D28 WALL_S); UNSCORED"},
           "sets": {n: {"edges": len(s), "removed_from_P184": sorted(map(sname, ALLOWED - s))} for n, s in sets.items()},
           "gate_to_set": gate_of}
    print(json.dumps(res["sets"], indent=1), flush=True)

    # (a) six-move draws
    res["six_move_533000"] = {}
    base_c = None
    for n, s in sets.items():
        o, c = six_move(F, s, base_c)
        if base_c is None:
            base_c = c
            assert (o["handoffs_mean"], o["reorients_mean"], o["planned"]) == (14.572, 5.871, 1000), o
        res["six_move_533000"][n] = o
        print("six", n, {k: v for k, v in o.items() if k != "unplannable_draws"}, len(o["unplannable_draws"]), flush=True)

    # (b) D30 pools
    res["g6_pools"] = {}
    for tag, f in (("dev_610000", "pools_dev_610000.json"), ("heldout_620000", "pools_heldout_620000.json")):
        _, scs = CM.load_pools(D30 / "results" / f)
        res["g6_pools"][tag] = {}
        base = None
        for n, s in sets.items():
            o = pools(F, scs, s, base)
            if base is None:
                base = o
            res["g6_pools"][tag][n] = o
            print("pools", tag, n, {p: {k: v for k, v in o[p].items() if k != "rows"} for p in o}, flush=True)
        del scs

    # (c) D10 pilot sequences
    trials = json.loads((REPO / "experiments/E9_scored_g4/pilot_d10/trials.json").read_text(encoding="utf-8"))["trials"]
    res["pilot_d10"] = []
    for t in trials:
        mv = parse(t["sequence"])
        comp = json.loads((REPO / t["plan"]).read_text(encoding="utf-8"))
        csteps = [k_from(s["edge"]) for s in comp["steps"]]
        row = {"tid": t["tid"], "seed": t["seed"], "hold": t["hold"], "sequence": t["sequence"],
               "compiled_plan_cost": comp.get("plan_cost"), "compiled_rank8_uses": csteps.count(RANK8),
               "compiled_hours": round(FP.wall_h(tuple(comp["plan_cost"]), len(mv)), 4), "sets": {}}
        for n, s in sets.items():
            c = F.cost(mv, s)
            p = PL.plan(F.B, F.G, F.start, mv, allowed=set(s))
            pc = None if p is None else tuple(p["cost"])
            steps = [] if p is None else [s_["edge"] for s_ in p["steps"]]
            row["sets"][n] = {"fast_cost": c, "plan_cost": pc, "equal": c == pc,
                              "hours": None if c is None else round(FP.wall_h(c, len(mv)), 4),
                              "rank8_uses": steps.count(RANK8),
                              "non_run_edges_used": sorted({sname(e) for e in steps if e not in RUN}),
                              "steps_same_as_compiled": steps == csteps,
                              "steps": [sname(e) for e in steps]}
        res["pilot_d10"].append(row)
        print("pilot", t["tid"], t["sequence"], row["compiled_plan_cost"], row["compiled_rank8_uses"],
              {n: (v["fast_cost"], v["plan_cost"], v["rank8_uses"], v["hours"]) for n, v in row["sets"].items()},
              flush=True)
    res["meta"]["runtime_s"] = round(time.time() - t0, 1)
    res["meta"]["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    (HERE / "results" / "gate_cost.json").write_text(json.dumps(res, indent=1, default=list), encoding="utf-8")
    print("DONE", res["meta"]["runtime_s"], "s peak RSS", res["meta"]["peak_rss_mb"], "MB", flush=True)


if __name__ == "__main__":
    main()
