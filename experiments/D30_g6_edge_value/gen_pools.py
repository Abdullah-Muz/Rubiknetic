"""D30: solution pools for full solves (solver only; offline symbolic draws; no planner, no MuJoCo).

Scrambles random_scramble(30, SEED0 + j), j < N. Per scramble (every solution checked with CubieCube and
GeometricCube; solver time recorded per call):
  first   solve(max_length=30, timeout_s=30)                        (D29 setting)
  t22     solve(max_length=30, target_length=22, timeout_s=10)      (D29 setting)
  t20     solve(max_length=30, target_length=20, timeout_s=30)      (D29 setting; option A baseline)
  k20     solve_many(max_length=len(t22) + 2, max_solutions=20, timeout_s=20)   (D29 option B, as D29)
  short   solve_many(max_length=len(t20), max_solutions=K_SHORT, timeout_s=T_SHORT)   (shortest-length pool)
  big     solve_many(max_length=len(t20) + 2, max_solutions=K_BIG, timeout_s=T_BIG)  (larger pool)

Usage (WSL, repo root): python experiments/D30_g6_edge_value/gen_pools.py N SEED0 OUT.json [K_SHORT T_SHORT K_BIG T_BIG]
Seeds: development 610000+, held-out 620000+ (offline planning draws only; see README seed note).
"""
import json
import platform
import resource
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
import numpy as np  # noqa: E402
from rubiknetic.cube_logic.cubie import SOLVED  # noqa: E402
from rubiknetic.cube_logic.geometric import GeometricCube  # noqa: E402
from rubiknetic.cube_logic.notation import to_string  # noqa: E402
from rubiknetic.cube_logic.scramble import random_scramble  # noqa: E402
from rubiknetic.cube_logic.solver import solve, solve_many, tables  # noqa: E402

N, SEED0, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
K_SHORT, T_SHORT, K_BIG, T_BIG = (int(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]), float(sys.argv[7])) \
    if len(sys.argv) > 7 else (50, 20.0, 100, 30.0)
t0 = time.time()
tb = time.perf_counter(); tables(); build_s = time.perf_counter() - tb
SINGLE = {"first": dict(max_length=30, timeout_s=30.0),
          "t22": dict(max_length=30, target_length=22, timeout_s=10.0),
          "t20": dict(max_length=30, target_length=20, timeout_s=30.0)}
rows = []
for j in range(N):
    sc = random_scramble(30, SEED0 + j)
    c = SOLVED.apply_all(sc)
    g = GeometricCube().apply_all(sc)

    def check(m):
        assert c.apply_all(m).is_solved() and g.apply_all(m).is_solved()
        return to_string(m)

    row = {"seed": SEED0 + j, "scramble": to_string(sc)}
    for name, kw in SINGLE.items():
        r = solve(c, **kw)
        assert r.status == "solved"
        row[name] = {"moves": check(r.moves), "len": r.length, "solve_s": round(r.elapsed_s, 3), "timed_out": r.timed_out}
    for name, Lmax, K, T in (("k20", row["t22"]["len"] + 2, 20, 20.0),
                             ("short", row["t20"]["len"], K_SHORT, T_SHORT),
                             ("big", row["t20"]["len"] + 2, K_BIG, T_BIG)):
        ts = time.perf_counter()
        sols = solve_many(c, max_length=Lmax, max_solutions=K, timeout_s=T)
        row[name] = {"max_length": Lmax, "K": K, "timeout_s": T, "solve_s": round(time.perf_counter() - ts, 3),
                     "moves": [check(s) for s in sols]}
    rows.append(row)
    print(j, SEED0 + j, {k: row[k]["len"] for k in SINGLE}, {k: len(row[k]["moves"]) for k in ("k20", "short", "big")},
          {k: row[k]["solve_s"] for k in ("t20", "k20", "short", "big")}, flush=True)
res = {"meta": {"N": N, "seed0": SEED0, "scramble_len": 30, "single": SINGLE,
                "pools": {"k20": "solve_many(len(t22)+2, 20, 20 s)", "short": f"solve_many(len(t20), {K_SHORT}, {T_SHORT} s)",
                          "big": f"solve_many(len(t20)+2, {K_BIG}, {T_BIG} s)"},
                "tables_build_s": round(build_s, 2), "runtime_s": round(time.time() - t0, 1),
                "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
                "python": platform.python_version(), "numpy": np.__version__, "machine": platform.platform(),
                "note": "offline symbolic draws only; every solution verified with CubieCube and GeometricCube"},
       "rows": rows}
Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
print("done", res["meta"]["runtime_s"], "s; peak", res["meta"]["peak_rss_mb"], "MB")
