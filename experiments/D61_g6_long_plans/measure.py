"""D61: plan length, planning time and memory by number of turns; cost of the G5 solver rule for more than 6 turns (DEVELOPMENT; UNSCORED).

  python -B measure.py plans | solver     prints JSON. Development seeds 886020-886099. Seconds are information only; nothing depends on them.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
import resource  # noqa: E402
import time  # noqa: E402

import made_up as M  # noqa: E402

LENGTHS = (6, 10, 15, 20)
SIM_S = {"a_to_b": 15.05, "b_to_a": 25.36, "carry": 9.04, "turn": 28.0}      # D49 README section 3, measured on the six D10 tours
SIM_START_S = 0.5 + 6.9


def rss_mb() -> float:
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)


def spread(v) -> dict:
    v = sorted(v)
    return {"mean": round(sum(v) / len(v), 2), "min": round(v[0], 2), "max": round(v[-1], 2)}


def plans() -> dict:
    t = time.perf_counter()
    planner = M.LP.LongPlanner()
    out = {"load_s": round(time.perf_counter() - t, 2), "rss_after_load_mb": rss_mb(), "lengths": {}}
    for k, n in enumerate(LENGTHS):
        rows = []
        for j in range(20):
            scramble, solution = M.case(n, 886020 + 20 * k + j)
            raw = M.raw(M.state_of(scramble))
            t = time.perf_counter()
            r = planner.plan(raw, solution)
            s = time.perf_counter() - t
            if r["action"] != "PLAN":
                raise SystemExit(f"{n} turns, {j}: {r['reason']}")
            c = r["plan"]["counts"]
            rows.append({**c, "handoffs": c["a_to_b"] + c["b_to_a"], "operations": sum(c.values()) + 1, "plan_s": s, "result_kB": len(M.RL.canonical(r)) / 1000,
                         "simulated_s": SIM_START_S + sum(SIM_S[x] * v for x, v in c.items())})
        out["lengths"][n] = {"plans": len(rows), **{x: spread([r[x] for r in rows]) for x in rows[0]}, "peak_rss_mb": rss_mb()}
    return out


def solver(budget_s: float = 100.0, one_cap_s: float = 25.0) -> dict:
    """The rule of D59 ``camera_planner._solve`` (cap 0, 1, 2, ... until solved) for made-up states of 5 to 12 turns."""
    from rubiknetic.cube_logic import GeometricCube, geometric_to_cubie
    from rubiknetic.cube_solve.solver import solve, tables
    tables()
    t0, rows = time.perf_counter(), []
    for n in (5, 6, 7, 8, 9, 10, 12):
        for seed in (886020, 886021):
            if time.perf_counter() - t0 > budget_s:
                return {"rows": rows, "peak_rss_mb": rss_mb(), "stopped": "time budget"}
            cube, caps = geometric_to_cubie(GeometricCube().apply_all(M.case(n, seed)[0])), []
            for cap in range(n + 1):
                t = time.perf_counter()
                r = solve(cube, max_length=cap, timeout_s=one_cap_s)
                caps.append({"cap": cap, "status": r.status, "timed_out": r.timed_out, "nodes": r.nodes, "s": round(time.perf_counter() - t, 2)})
                if r.timed_out or r.status == "solved":
                    break
            rows.append({"made_with_turns": n, "seed": seed, "result": caps[-1], "nodes_all_caps": sum(c["nodes"] for c in caps),
                         "s_all_caps": round(sum(c["s"] for c in caps), 2)})
    return {"rows": rows, "peak_rss_mb": rss_mb(), "stopped": None}


if __name__ == "__main__":
    print(json.dumps({"plans": plans, "solver": solver}[sys.argv[1]](), indent=1))
