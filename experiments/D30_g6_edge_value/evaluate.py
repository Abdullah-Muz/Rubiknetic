"""D30 evaluation (UNSCORED; planner only; static kinematics; offline draws): curves of modelled hours, handoffs and
reorients against the number of added edges, for every solution-choice policy, on the development pools and on the
disjoint held-out pools; plus a ceiling (all coax edges but 5 and 6) and the solver/planner runtime per solve.

Usage (WSL, repo root): python experiments/D30_g6_edge_value/evaluate.py DEV.json HELD.json OUT.json RANKING.json...
"""
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fastplan as FP  # noqa: E402
from common import load_pools, policy_members  # noqa: E402

dev_path, held_path, out = sys.argv[1:4]
rank_paths = sys.argv[4:]
t0 = time.time()
F = FP.Fast("coax")
ALLOWED, EXCL, RUN, ORDER = FP.allowed_p184()
CEIL = F.universe - EXCL
POLICIES = ["first", "t22", "t20", "k20", "k20_plus_t20", "short", "big_first5", "big_first20", "big_first50",
            "big_first100", "pool_all"]
# solver calls each policy needs (k20's bound uses len(t22); short and big use len(t20))
SOLVER_CALLS = {"first": ["first"], "t22": ["t22"], "t20": ["t20"], "k20": ["t22", "k20"],
                "k20_plus_t20": ["t22", "t20", "k20"], "short": ["t20", "short"], "big_first5": ["t20", "big"],
                "big_first20": ["t20", "big"], "big_first50": ["t20", "big"], "big_first100": ["t20", "big"],
                "pool_all": ["first", "t22", "t20", "k20", "short", "big"]}
S = lambda e: [str(x) for x in e]  # noqa: E731
K = lambda e: FP.key_from_json(e)  # noqa: E731


def st(a):
    a = np.asarray(a, float)
    return {"mean": round(float(a.mean()), 4), "p50": round(float(np.percentile(a, 50)), 4),
            "min": round(float(a.min()), 4), "max": round(float(a.max()), 4)}


def costs_all(scs, E, timing=None):
    """Per scramble: list over all solutions of (wall_h, (h, r), len) or None."""
    out = []
    for sc in scs:
        row = []
        for _, mv in sc["sols"]:
            ts = time.perf_counter()
            c = F.cost(mv, E)
            if timing is not None:
                timing.append(time.perf_counter() - ts)
            row.append(None if c is None else (FP.wall_h(c, len(mv)), c, len(mv)))
        out.append(row)
    return out


def pick(sc, row, pol):
    """Best member by (wall, handoffs, length, index) as common.best."""
    cands = [(round(row[i][0], 9), row[i][1][0], row[i][2], i) for i in policy_members(sc, pol) if row[i] is not None]
    if not cands:
        return None
    i = min(cands)[3]
    return row[i], i


def summarise(scs, rows, base_rows=None):
    res = {}
    for pol in POLICIES:
        picks = [pick(sc, r, pol) for sc, r in zip(scs, rows)]
        ok = [p for p in picks if p is not None]
        d = {"planned": len(ok), "n": len(scs),
             "wall_h": st([p[0][0] for p in ok]), "handoffs": st([p[0][1][0] for p in ok]),
             "reorients": st([p[0][1][1] for p in ok]), "moves": st([p[0][2] for p in ok])}
        if base_rows is not None and len(ok) == len(scs):
            b = [pick(sc, r, pol)[0][0] for sc, r in zip(scs, base_rows)]
            d["saving_vs_k0_h"] = st([x - p[0][0] for x, p in zip(b, ok)])
        res[pol] = d
    return res


def solver_runtime(scs):
    res = {}
    for pol in POLICIES:
        t = [sum(sc["solve_s"][c] for c in SOLVER_CALLS[pol]) for sc in scs]
        n = [len(policy_members(sc, pol)) for sc in scs]
        res[pol] = {"solver_s": st(t), "n_solutions_planned": st(n)}
    return res


sets = {"dev": load_pools(dev_path), "heldout": load_pools(held_path)}
rankings = {}
for p in rank_paths:
    r = json.load(open(p))
    rankings[r["meta"]["policy"]] = [K(e) for e in r["ranking"]]
res = {"meta": {"dev": dev_path, "heldout": held_path, "rankings": {k: [S(e) for e in v] for k, v in rankings.items()},
                "ranking_files": rank_paths, "policies": POLICIES, "solver_calls": SOLVER_CALLS,
                "wall_s_model": FP.WALL_S, "allowed_start": len(ALLOWED), "ceiling_edges": len(CEIL),
                "excluded": [S(e) for e in sorted(EXCL, key=str)],
                "note": "planner only (static kinematics); modelled hours, not measured tour time; UNSCORED"},
       "sets": {}}
for name, (meta, scs) in sets.items():
    ts = time.time()
    timing = []
    base = costs_all(scs, ALLOWED, timing)
    r = {"n": len(scs), "seed0": meta["seed0"], "pool_sizes": st([len(sc["sols"]) for sc in scs]),
         "k0_allowed": summarise(scs, base), "runtime": solver_runtime(scs),
         "fast_plan_s_per_solution_allowed": st(timing), "curves": {}}
    for rn, rk in rankings.items():
        curve = []
        for k in range(1, len(rk) + 1):
            E = ALLOWED | set(rk[:k])
            curve.append({"k": k, "added": S(rk[k - 1]), "policies": summarise(scs, costs_all(scs, E), base)})
            print(name, rn, "k", k, {p: curve[-1]["policies"][p]["wall_h"]["mean"] for p in ("t20", "k20", "pool_all")},
                  round(time.time() - ts), "s", flush=True)
        r["curves"][rn] = curve
    timing_c = []
    r["ceiling_all_but_5_6"] = summarise(scs, costs_all(scs, CEIL, timing_c), base)
    r["fast_plan_s_per_solution_ceiling"] = st(timing_c)
    unres = [F.cost(sc["sols"][sc["named"]["t22"][0]][1], None) for sc in scs]
    r["t22_unrestricted_incl_5_6"] = {"handoffs": st([c[0] for c in unres]), "reorients": st([c[1] for c in unres])}
    res["sets"][name] = r
    print(name, "k0", {p: r["k0_allowed"][p]["wall_h"]["mean"] for p in POLICIES}, flush=True)
    print(name, "ceiling", {p: r["ceiling_all_but_5_6"][p]["wall_h"]["mean"] for p in POLICIES}, round(time.time() - ts), "s", flush=True)
res["meta"]["runtime_s"] = round(time.time() - t0, 1)
res["meta"]["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
print("done", res["meta"]["runtime_s"], "s; peak", res["meta"]["peak_rss_mb"], "MB")
