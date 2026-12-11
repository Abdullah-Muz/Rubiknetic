"""D30 greedy edge-value ranking for FULL solves (UNSCORED; planner only; static kinematics; offline draws).

Start: P-184 (1) allowed set (12 run edges + greedy ranks 1-4, 7, 8 of coverage_coax_L6.json = 18 edges).
Candidates: every other world edge of the coax graph (fastplan.Fast.universe) EXCEPT ranks 5 and 6 (edge 5: prime turn
at COAX-p97:n-y:y+z, excluded by P-183 D1 for core rotation; edge 6: carry reorient COAX-p97:n+y:y+z -> n-x:y+y,
excluded by P-184 (1) for stand contact).
Objective: mean over the development scrambles of the modelled wall time (D28 planner.WALL_S) of the solution chosen
by POLICY under the edge set: 't20' = the target-20 solution only (option A); 'pool_all' = the best of every solution
found for the scramble (first, t22, t20, k20, short, big pools).
Greedy step (with pair look-ahead):
  * singles: candidates whose source state is reachable under the current set (an edge from an unreachable state
    cannot change any plan, so the pruning is exact); each scored exactly (all dev scrambles; for pool_all on the
    reduced pool: per scramble the top M solutions under the current set, the top M under the ceiling set
    (all edges but 5 and 6) and t20).
  * pairs (e1, e2): e1 a handoff/reorient from a reachable state to an unreachable one, e2 any candidate leaving that
    state. Screened on the first PAIR_SUB scrambles with each scramble's current best solution fixed; the top
    PAIR_TOP pairs are then scored exactly as singles.
  * If the best pair saves more than twice the best single, both edges are added (the one with the larger single
    saving first); else the best single. Stop at K edges or when nothing saves time.
After each addition the exact objective on the FULL pools is recorded.

Usage (WSL, repo root): python experiments/D30_g6_edge_value/edge_value.py POOLS.json POLICY OUT.json
                        [K=8] [M=3] [PAIR_SUB=20] [PAIR_TOP=10]
"""
import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fastplan as FP  # noqa: E402
from common import best, load_pools, mean_obj, policy_members  # noqa: E402

pools_path, POLICY, out = sys.argv[1], sys.argv[2], sys.argv[3]
K, M, PAIR_SUB, PAIR_TOP = (int(x) for x in (sys.argv[4:8] + ["8", "3", "20", "10"][len(sys.argv[4:8]):]))
t0 = time.time()
F = FP.Fast("coax")
ALLOWED, EXCL, RUN, ORDER = FP.allowed_p184()
CAND = F.universe - ALLOWED - EXCL
CEIL = F.universe - EXCL
meta, SCS = load_pools(pools_path)
S = lambda e: [str(x) for x in e]  # noqa: E731
print("scrambles", len(SCS), "candidates", len(CAND), "policy", POLICY, flush=True)

# per-scramble top-M under the ceiling set (fixed; computed once)
top_ceil = []
if POLICY == "pool_all":
    for sc in SCS:
        sc_all = list(range(len(sc["sols"])))
        ws = []
        for i in sc_all:
            c = F.cost(sc["sols"][i][1], CEIL)
            ws.append((FP.wall_h(c, len(sc["sols"][i][1])), i))
        top_ceil.append([i for _, i in sorted(ws)[:M]])
    print("ceiling top-M done", round(time.time() - t0, 1), flush=True)


def reduced(E):
    """Per-scramble member lists for scoring under the current set E."""
    if POLICY != "pool_all":
        return [list(policy_members(sc, POLICY)) for sc in SCS]
    red = []
    for k, sc in enumerate(SCS):
        ws = []
        for i in range(len(sc["sols"])):
            c = F.cost(sc["sols"][i][1], E)
            if c is not None:
                ws.append((FP.wall_h(c, len(sc["sols"][i][1])), i))
        red.append(sorted(set([i for _, i in sorted(ws)[:M]] + top_ceil[k] + sc["named"]["t20"])))
    return red


def obj_on(E, red, idx=None):
    idx = range(len(SCS)) if idx is None else idx
    sub = [SCS[k] for k in idx]
    mem = {id(SCS[k]): red[k] for k in idx}
    return mean_obj(F, sub, lambda sc: mem[id(sc)], E)


def full_eval(E):
    rows = [best(F, sc, policy_members(sc, POLICY), E) for sc in SCS]
    n = len(rows)
    return {"wall_h_mean": round(sum(r[0] for r in rows) / n, 4),
            "handoffs_mean": round(sum(r[1][0] for r in rows) / n, 3),
            "reorients_mean": round(sum(r[1][1] for r in rows) / n, 3),
            "moves_mean": round(sum(r[2] for r in rows) / n, 3)}


E = set(ALLOWED)
chosen, steps = [], []
curve = [{"k": 0, "added": None, **full_eval(E)}]
print("k=0", curve[0], flush=True)
while len(chosen) < K:
    ts = time.time()
    red = reduced(E)
    base = obj_on(E, red)
    R = F.reach(E)
    singles = sorted((e for e in CAND - E if any(a in R for a, _ in F.src[e])), key=str)
    sg = {e: base - obj_on(E | {e}, red) for e in singles}
    s_best = max(singles, key=lambda e: (round(sg[e], 9), str(e))) if singles else None
    s_gain = sg[s_best] if s_best else 0.0
    # pair look-ahead
    p_best, p_gain, n_pairs, top_pairs = None, 0.0, 0, []
    if len(chosen) <= K - 2:
        sub = list(range(min(PAIR_SUB, len(SCS))))
        cur = [[best(F, SCS[k], red[k], E)[3]] for k in range(len(SCS))]
        sbase = obj_on(E, cur, sub)
        scr = []
        for e1 in singles:
            if e1[0] == "turn":
                continue
            T = {b for a, b in F.src[e1] if a in R and b not in R}
            if not T:
                continue
            for e2 in sorted(CAND - E - {e1}, key=str):
                if any(a in T for a, _ in F.src[e2]):
                    n_pairs += 1
                    g = sbase - obj_on(E | {e1, e2}, cur, sub)
                    if g > 1e-9:
                        scr.append((g, str(e1), str(e2), e1, e2))
        scr.sort(reverse=True)
        for g_scr, _, _, e1, e2 in scr[:PAIR_TOP]:
            g = base - obj_on(E | {e1, e2}, red)
            top_pairs.append({"e1": S(e1), "e2": S(e2), "screen_gain_h": round(g_scr, 4), "gain_h": round(g, 4)})
            if g > p_gain + 1e-9:
                p_best, p_gain = (e1, e2), g
    if p_best and p_gain > 2 * s_gain + 1e-9:
        add = sorted(p_best, key=lambda e: (-sg.get(e, 0.0), str(e)))
        kind = "pair"
    elif s_best and s_gain > 1e-9:
        add, kind = [s_best], "single"
    else:
        print("no saving left", flush=True)
        steps.append({"stop": "no candidate or pair saves time", "n_singles": len(singles), "n_pairs": n_pairs})
        break
    top_s = sorted(singles, key=lambda e: (-round(sg[e], 9), str(e)))[:8]
    steps.append({"kind": kind, "added": [S(e) for e in add], "base_reduced_h": round(base, 4),
                  "n_reachable_states": len(R), "n_singles": len(singles), "n_pairs_screened": n_pairs,
                  "best_single": s_best and S(s_best), "best_single_gain_h": round(s_gain, 4),
                  "best_pair": p_best and [S(e) for e in p_best], "best_pair_gain_h": round(p_gain, 4),
                  "top_singles": [[S(e), round(sg[e], 4)] for e in top_s], "top_pairs": top_pairs,
                  "step_s": round(time.time() - ts, 1)})
    for e in add:
        if len(chosen) >= K:
            break
        E.add(e)
        chosen.append(e)
        curve.append({"k": len(chosen), "added": S(e), **full_eval(E)})
        print("k=%d" % len(chosen), kind, curve[-1], "step %.0f s" % (time.time() - ts), flush=True)
res = {"meta": {"pools": pools_path, "policy": POLICY, "K": K, "M": M, "pair_sub": PAIR_SUB, "pair_top": PAIR_TOP,
                "n_scrambles": len(SCS), "seed0": meta["seed0"], "allowed_start": sorted(S(e) for e in ALLOWED),
                "excluded": [S(e) for e in sorted(EXCL, key=str)], "n_candidates": len(CAND),
                "wall_s_model": FP.WALL_S, "runtime_s": round(time.time() - t0, 1),
                "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
                "note": "planner only (static kinematics, D22 graph); modelled time, not measured tour time; UNSCORED"},
       "ranking": [S(e) for e in chosen], "curve": curve, "steps": steps}
Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
print("done", res["meta"]["runtime_s"], "s; peak", res["meta"]["peak_rss_mb"], "MB")
