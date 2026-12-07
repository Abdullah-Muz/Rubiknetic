"""D28 (P-179 step 3a; UNSCORED; static kinematics only): coverage curve for random 6-move sequences when only the
edges D26 has run plus the top-k unrun edges are allowed (coax grasp families).

1. Per sequence, the plan with the fewest uses of unrun edges (planner.plan with new_cost; ties by handoffs, then
   reorients). Its unrun edges S_j are a sufficient set for sequence j.
2. Greedy order of unrun edges: at each step the edge that completes the most sequences (S_j inside the chosen set);
   if none completes one, the edge with the largest sum of 1/|S_j \\ chosen| over incomplete sequences. The share of
   sequences with S_j inside RUN + top-k is a LOWER bound on coverage (other plans may exist).
3. Exact coverage at every k: planner.plan restricted to RUN + top-k (no penalty), every sequence.

Usage (WSL): python coverage.py [--n 1000] [--length 6] [--seed0 178000] [--workers 12]
Sequence seeds 178000+ are the same offline planning draws as feasibility.json (not simulation seeds).
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import planner as PL
from rubiknetic.cube_logic.scramble import random_scramble

HERE = Path(__file__).resolve().parent
BIG = 10 ** 6                                   # per unrun-edge use; dominates any handoff/reorient cost
W = {}


def _init(fam):
    W["B"], W["G"], W["start"] = PL.load(fam)
    W["RUN"] = PL.run_edges()


def _min_new(args):
    j, L, seed0 = args
    mv = random_scramble(L, seed0 + j)
    p = PL.plan(W["B"], W["G"], W["start"], mv, known=W["RUN"], new_cost=BIG)
    if p is None:
        return j, None, None
    new = sorted({s["edge"] for s in p["steps"] if s["edge"] not in W["RUN"]}, key=str)
    return j, new, p["cost"]


def _restricted(args):
    j, L, seed0, allowed = args
    p = PL.plan(W["B"], W["G"], W["start"], random_scramble(L, seed0 + j), allowed=allowed)
    return j, None if p is None else p["cost"]


def greedy(S: dict) -> list:
    chosen, order, done = set(), [], {j for j, s in S.items() if not s}
    curve = [len(done)]
    while len(done) < len(S):
        miss = {j: set(s) - chosen for j, s in S.items() if j not in done}
        single = Counter(next(iter(m)) for m in miss.values() if len(m) == 1)
        if single:
            e = max(single, key=lambda x: (single[x], str(x)))
        else:
            score = Counter()
            for m in miss.values():
                for x in m:
                    score[x] += 1.0 / len(m)
            e = max(score, key=lambda x: (score[x], str(x)))
        chosen.add(e)
        order.append(e)
        done |= {j for j, m in miss.items() if m <= chosen}
        curve.append(len(done))
    return order, curve


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--length", type=int, default=6)
    ap.add_argument("--seed0", type=int, default=178000)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--fam", default="coax")
    a = ap.parse_args()
    t0 = time.time()
    _init(a.fam)
    RUN = W["RUN"]
    with Pool(a.workers, initializer=_init, initargs=(a.fam,)) as pool:
        r1 = pool.map(_min_new, [(j, a.length, a.seed0) for j in range(a.n)], chunksize=4)
        S = {j: [tuple(e) for e in new] for j, new, _ in r1 if new is not None}
        unplannable = [j for j, new, _ in r1 if new is None]
        pen_cost = [c for _, new, c in r1 if new is not None]
        print(f"step 1 done {time.time() - t0:.0f} s: plannable {len(S)}/{a.n}; "
              f"min distinct unrun edges per seq {Counter(len(s) for s in S.values())}", flush=True)
        order, curve = greedy(S)
        lb = [c / a.n for c in curve]
        ks = range(len(order) + 1)                       # exact coverage at every k (cheap at L = 6)
        exact = {}
        for k in ks:
            allowed = RUN | set(order[:k])
            r3 = pool.map(_restricted, [(j, a.length, a.seed0, allowed) for j in range(a.n)], chunksize=4)
            costs = [c for _, c in r3 if c is not None]
            exact[k] = {"planned": len(costs), "lower_bound": curve[k],
                        "handoffs_mean": round(float(np.mean([c[0] for c in costs])), 3) if costs else None,
                        "reorients_mean": round(float(np.mean([c[1] for c in costs])), 3) if costs else None,
                        "edge_kinds": dict(Counter(e[0] if e[0] != "turn" else
                                                   ("turn_new_sweep" if ("turn", e[1], e[2], 1) in RUN else "turn_new_pose")
                                                   for e in order[:k]))}
            print(f"k={k:3d}: exact {len(costs)}/{a.n} (lower bound {curve[k]}) {exact[k]}", flush=True)
    out = {"meta": {"n": a.n, "length": a.length, "seed0": a.seed0, "families": a.fam, "run_edges": len(RUN),
                    "runtime_s": round(time.time() - t0, 1), "note": "static kinematics only (D22); UNSCORED; P-179 3a"},
           "unplannable": unplannable,
           "min_unrun_per_seq": dict(Counter(len(s) for s in S.values())),
           "penalised_plan_handoffs_mean": round(float(np.mean([c[0] for c in pen_cost])), 3),
           "penalised_plan_reorients_mean": round(float(np.mean([c[1] for c in pen_cost])), 3),
           "greedy_order": [[list(map(str, e)), curve[i + 1]] for i, e in enumerate(order)],
           "lower_bound_curve": curve, "exact": exact}
    p = HERE / "results" / f"coverage_{a.fam}_L{a.length}.json"
    p.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("wrote", p, "in", out["meta"]["runtime_s"], "s")


if __name__ == "__main__":
    main()
