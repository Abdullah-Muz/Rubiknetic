"""Planner-only (D28 planner.plan; static kinematics; no MuJoCo) handoff counts for full two-phase solutions.
Allowed set = run edges + greedy ranks 1-4,7,8 of coverage_coax_L6.json (P-184 (1)). Offline draws only."""
import json, sys, time, resource
sys.path.insert(0, "experiments/D28_g4_planner"); sys.path.insert(0, "src")
import numpy as np
import planner as PL
from rubiknetic.cube_logic.notation import parse, to_string
from rubiknetic.cube_logic.scramble import random_scramble
from rubiknetic.cube_logic.cubie import SOLVED
from rubiknetic.cube_logic.geometric import GeometricCube
from rubiknetic.cube_logic.solver import solve, solve_many
N, SEED0, K, out = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
HERE = "experiments/D28_g4_planner"
B, G, start = PL.load("coax"); RUN = PL.run_edges()
cov = json.load(open(HERE + "/results/coverage_coax_L6.json"))
greedy = {tuple(int(x) if x.isdigit() else x for x in e) for r, (e, _) in enumerate(cov["greedy_order"][:8], 1) if r not in (5, 6)}
ALLOWED = RUN | greedy
W = PL.WALL_S
def wall_h(c, L): return (c[0] * W["handoff"] + c[1] * W["reorient"] + L * W["turn"]) / 3600
def P(moves, allowed=ALLOWED):
    p = PL.plan(B, G, start, moves, allowed=allowed)
    return None if p is None else list(p["cost"])
t0 = time.time()
# reproduction check of the allowed set: coverage_x56_533000.json reports handoffs_mean 14.572 over draws 533000-533999
rep = [P(random_scramble(6, 533000 + j)) for j in range(int(sys.argv[5]) if len(sys.argv) > 5 else 0)]
rows = []
for j in range(N):
    sc = random_scramble(30, SEED0 + j); c = SOLVED.apply_all(sc); g = GeometricCube().apply_all(sc)
    row = {"seed": SEED0 + j}
    for name, kw in {"first": dict(max_length=30, timeout_s=30.0),
                     "t22": dict(max_length=30, target_length=22, timeout_s=10.0),
                     "t20": dict(max_length=30, target_length=20, timeout_s=30.0)}.items():
        r = solve(c, **kw)
        assert r.status == "solved" and g.apply_all(r.moves).is_solved()
        cost = P(r.moves)
        row[name] = {"len": r.length, "moves": to_string(r.moves), "cost": cost, "solve_s": round(r.elapsed_s, 2),
                     "wall_h": cost and round(wall_h(cost, r.length), 2)}
    row["t22"]["cost_unrestricted"] = P(parse(row["t22"]["moves"]), None)
    Lmax = row["t22"]["len"] + 2
    sols = solve_many(c, max_length=Lmax, max_solutions=K, timeout_s=20.0)
    cands = []
    for s in sols:
        assert g.apply_all(s).is_solved()
        cost = P(s)
        if cost is not None:
            cands.append({"len": len(s), "cost": cost, "wall_h": round(wall_h(cost, len(s)), 2), "moves": to_string(s)})
    row["n_alternatives"] = len(sols); row["n_alt_planned"] = len(cands)
    row["best_handoffs"] = min(cands, key=lambda x: (x["cost"][0], x["cost"][1], x["len"])) if cands else None
    row["best_wall"] = min(cands, key=lambda x: x["wall_h"]) if cands else None
    rows.append(row)
    print(j, {k: (row[k]["len"], row[k]["cost"]) for k in ("first", "t22", "t20")}, "alt", len(sols),
          row["best_handoffs"] and (row["best_handoffs"]["len"], row["best_handoffs"]["cost"]), flush=True)
res = {"meta": {"N": N, "seed0": SEED0, "K": K, "allowed_edges": len(ALLOWED), "wall_s_model": W,
                "runtime_s": round(time.time() - t0, 1), "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024},
       "repro_533000": {"n": len(rep), "planned": sum(x is not None for x in rep),
                        "handoffs_mean": float(np.mean([x[0] for x in rep if x])) if rep else None,
                        "reorients_mean": float(np.mean([x[1] for x in rep if x])) if rep else None},
       "rows": rows}
json.dump(res, open(out, "w"), indent=1)
print("repro", res["repro_533000"]); print("done", res["meta"])
