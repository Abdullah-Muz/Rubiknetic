"""Solver measurement: N scrambles random_scramble(30, SEED0 + j); three configurations. Offline draws only."""
import json, platform, resource, sys, time
sys.path.insert(0, "src")
import numpy as np
from rubiknetic.cube_solve.solver import tables, solve
from rubiknetic.cube_logic.cubie import SOLVED
from rubiknetic.cube_logic.geometric import GeometricCube
from rubiknetic.cube_logic.notation import to_string
from rubiknetic.cube_logic.scramble import random_scramble
N, SEED0 = int(sys.argv[1]), int(sys.argv[2]); out = sys.argv[3]
t = time.perf_counter(); T = tables(); build = time.perf_counter() - t
CONFIGS = {"first": dict(max_length=30, timeout_s=30.0),
           "t22_10s": dict(max_length=30, target_length=22, timeout_s=10.0),
           "t20_30s": dict(max_length=30, target_length=20, timeout_s=30.0)}
res = {"meta": {"N": N, "seed0": SEED0, "scramble_len": 30, "build_s": build, "table_stats": T.stats,
                "python": platform.python_version(), "numpy": np.__version__, "machine": platform.platform(),
                "configs": CONFIGS}, "rows": []}
for j in range(N):
    sc = random_scramble(30, SEED0 + j); c = SOLVED.apply_all(sc)
    row = {"seed": SEED0 + j, "scramble": to_string(sc)}
    for name, kw in CONFIGS.items():
        r = solve(c, **kw)
        ok = r.moves is not None and c.apply_all(r.moves).is_solved() and \
            GeometricCube().apply_all(sc).apply_all(r.moves).is_solved()
        row[name] = {"status": r.status, "len": r.length, "p1": r.phase1_length, "s": round(r.elapsed_s, 3),
                     "timed_out": r.timed_out, "nodes": r.nodes, "verified": ok,
                     "moves": to_string(r.moves) if r.moves else None}
    res["rows"].append(row)
    print(j, {k: (row[k]["len"], row[k]["s"]) for k in CONFIGS}, flush=True)
res["meta"]["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
json.dump(res, open(out, "w"), indent=1)
print("done")
