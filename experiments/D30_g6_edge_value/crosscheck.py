"""D30 check that fastplan.Fast.cost == D28 planner.plan()["cost"] (UNSCORED; planner only; offline draws only).

1. Six-move draws random_scramble(6, 533000 + j), j < 1000, allowed set of P-184 (1): handoff/reorient means must
   equal results/coverage_x56_533000.json (14.572 / 5.871) and every per-draw cost must equal planner.plan().
2. Every solution recorded in D29 results/plan_602000.json (first, t22, t20 with the allowed set; t22 unrestricted;
   best alternatives): fast cost must equal the recorded planner.plan() cost.
3. Live planner.plan() on the first N_LIVE D29 t20 solutions (allowed and unrestricted), with timings.

Usage (WSL, repo root): python experiments/D30_g6_edge_value/crosscheck.py OUT.json [N_LIVE]
"""
import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fastplan as FP  # noqa: E402
import planner as PL  # noqa: E402
from rubiknetic.cube_logic.notation import parse  # noqa: E402
from rubiknetic.cube_logic.scramble import random_scramble  # noqa: E402

out = sys.argv[1]
N_LIVE = int(sys.argv[2]) if len(sys.argv) > 2 else 10
t0 = time.time()
F = FP.Fast("coax")
ALLOWED, EXCL, RUN, ORDER = FP.allowed_p184()
res = {"meta": {"states": len(F.states), "universe_edges": len(F.universe), "run_edges": len(RUN),
                "allowed_edges": len(ALLOWED), "build_s": round(time.time() - t0, 2)}}
print(res["meta"], flush=True)

# 1. six-move reproduction (fast for all 1000; planner.plan for all 1000 as well)
fast6, slow6, mism6 = [], [], []
ts = time.time()
for j in range(1000):
    mv = random_scramble(6, 533000 + j)
    fast6.append(F.cost(mv, ALLOWED))
t_fast6 = time.time() - ts
ts = time.time()
for j in range(1000):
    p = PL.plan(F.B, F.G, F.start, random_scramble(6, 533000 + j), allowed=ALLOWED)
    slow6.append(None if p is None else tuple(p["cost"]))
    if slow6[-1] != fast6[j]:
        mism6.append([533000 + j, fast6[j], slow6[-1]])
t_slow6 = time.time() - ts
ok = [c for c in fast6 if c]
res["six_move_533000"] = {"n": 1000, "planned": len(ok), "handoffs_mean": round(sum(c[0] for c in ok) / len(ok), 3),
                          "reorients_mean": round(sum(c[1] for c in ok) / len(ok), 3),
                          "expected": {"handoffs_mean": 14.572, "reorients_mean": 5.871, "planned": 1000},
                          "mismatches_vs_planner_plan": mism6, "fast_s": round(t_fast6, 2), "plan_s": round(t_slow6, 2)}
print("six", {k: v for k, v in res["six_move_533000"].items()}, flush=True)

# 2. D29 recorded costs
d29 = json.loads((PL.REPO / "experiments/D29_g6_solver_feasibility/results/plan_602000.json").read_text(encoding="utf-8"))
n2, mism2 = 0, []
for row in d29["rows"]:
    checks = [(row[k]["moves"], ALLOWED, row[k]["cost"], k) for k in ("first", "t22", "t20")]
    checks.append((row["t22"]["moves"], None, row["t22"]["cost_unrestricted"], "t22_unrestricted"))
    for k in ("best_handoffs", "best_wall"):
        if row[k]:
            checks.append((row[k]["moves"], ALLOWED, row[k]["cost"], k))
    for mv, al, rec, k in checks:
        c = F.cost(parse(mv), al)
        n2 += 1
        if (list(c) if c else None) != (list(rec) if rec else None):
            mism2.append([row["seed"], k, c, rec])
res["d29_recorded"] = {"n": n2, "mismatches": mism2}
print("d29", n2, "mismatches", len(mism2), flush=True)

# 3. live timing on full solutions
live = []
for row in d29["rows"][:N_LIVE]:
    mv = parse(row["t20"]["moves"])
    r = {"seed": row["seed"], "len": len(mv)}
    for name, al in (("allowed", ALLOWED), ("unrestricted", None)):
        ts = time.time(); p = PL.plan(F.B, F.G, F.start, mv, allowed=al); r[name + "_plan_s"] = round(time.time() - ts, 3)
        ts = time.time(); c = F.cost(mv, al); r[name + "_fast_s"] = round(time.time() - ts, 4)
        r[name + "_equal"] = (None if p is None else tuple(p["cost"])) == c
        r[name + "_cost"] = c
    live.append(r)
    print(r, flush=True)
res["live"] = live
res["meta"]["runtime_s"] = round(time.time() - t0, 1)
res["meta"]["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
res["meta"]["all_equal"] = not mism6 and not mism2 and all(r["allowed_equal"] and r["unrestricted_equal"] for r in live) \
    and res["six_move_533000"]["handoffs_mean"] == 14.572 and res["six_move_533000"]["reorients_mean"] == 5.871
Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
print("done", res["meta"])
