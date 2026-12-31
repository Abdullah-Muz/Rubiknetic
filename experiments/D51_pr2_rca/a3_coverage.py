"""D51 option A3 (UNSCORED, PROPOSAL; static kinematics only, planner only, NO compile, NO MuJoCo): how many receives
of the PR2 and D10 tour plans, and of the 1000 offline planning draws, the D28 planner could make orthogonal-pad-axis
receives, and at what cost in plan length and coverage.

A receive is a handoff edge ("handoff", holder, hold gid, receiver, recv gid) of a planner plan. It is PARALLEL when the
holder's and the receiver's pad normals lie along the same world axis (`pad_axis`, as option_numbers.py S2: the last
character of the third gid token, e.g. 'COAX-p97:n-x:y+y' -> 'y'); otherwise ORTHOGONAL. Through a parallel receive an
offset about the shared pad normal passes unsquared (OPTION_DESIGNS.md §1.2 A3).

The planner is D28 planner.plan's layered Dijkstra, unchanged in its graph (D22 graph.neighbours / turnable, FIXED
scenario, coax families), with one extra term per PARALLEL receive. planner.py is not edited and not monkey-patched:
`plan_cost` below repeats planner.plan's loop with a cost hook. Variants (edge weights handoff H, parallel receive P,
reorient 1; the D28 planner is H = graph.HCOST = 100, P = 0):
  base  H 100,   P 0       reproduces the D28 planner (checked against every compiled plan's plan_cost)
  tie   H 1e6,   P 1e3     fewest handoffs first, then fewest parallel receives, then fewest reorients
  p05   H 1000,  P 500     a parallel receive costs half a handoff
  p1    H 1000,  P 999     a parallel receive costs (just under) one handoff
  max   H 1000,  P 1e6     fewest parallel receives first, then handoffs, then reorients
  tienew H 1e7,  P 1e4, N 10   as tie, then fewest uses of edges outside the pilot set (N per use), then reorients
Edge sets:
  pilot   PR2's allowed set (run edges + greedy ranks 1-4, 7 of coverage_coax_L6.json; plan meta 'k8-x568-sg10')
  d10     D10's allowed set (run edges + greedy ranks 1-4, 7, 8; plan meta 'k8-x56')
  all     every D22 FIXED coax edge (static feasibility only; edges outside the pilot set need a compile with
          transit planning, which uses MuJoCo and is NOT run here: see a3_compile.py)
Inputs (read only): D22 results/reach.json and graph.json (through planner.py / graph.py), D28
results/coverage_coax_L6.json, D28 results/compiled/pilot_r2/seq_*.json and pilot_d10/seq_*.json (the compiled plans:
pre-launch inputs, no outcome). Nothing under experiments/E9_scored_g4/pilot_r2/ is read.
Output: results/a3_coverage.json. Draws 178000-178999 are D28's offline planning draws (not simulation seeds).

Usage (WSL, repo root): PYTHONPATH=src python -B experiments/D51_pr2_rca/a3_coverage.py [--n 1000] [--variants ...]
"""
from __future__ import annotations

import argparse
import heapq
import json
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
sys.path.insert(0, str(D28))
import planner as PL  # noqa: E402  (imports D22 graph.py and cube_logic only; no MuJoCo)

from rubiknetic.cube_logic.notation import parse  # noqa: E402
from rubiknetic.cube_logic.scramble import random_scramble  # noqa: E402

GR = PL.GR
VARIANTS = {"base": (100, 0, 0), "tie": (10 ** 6, 10 ** 3, 0), "p05": (1000, 500, 0), "p1": (1000, 999, 0),
            "max": (1000, 10 ** 6, 0), "tienew": (10 ** 7, 10 ** 4, 10)}
SETS_RANKS = {"pilot": (1, 2, 3, 4, 7), "d10": (1, 2, 3, 4, 7, 8)}
PLAN_DIRS = {"PR2": D28 / "results" / "compiled" / "pilot_r2", "D10": D28 / "results" / "compiled" / "pilot_d10"}
PLAN_SET = {"PR2": "pilot", "D10": "d10"}
WALL_HANDOFF_S = PL.WALL_S["handoff"]


def pad_axis(gid: str) -> str:
    return gid.split(":")[2][-1]


def parallel(edge) -> bool:
    return edge[0] == "handoff" and pad_axis(edge[2]) == pad_axis(edge[4])


def greedy_ranks(ranks) -> set:
    cov = json.loads((D28 / "results" / "coverage_coax_L6.json").read_text(encoding="utf-8"))
    return {tuple(int(x) if x.isdigit() else x for x in e) for r, (e, _) in enumerate(cov["greedy_order"], 1)
            if r in ranks}


CACHE: dict = {}


def expand(B, G, s):
    """Cached per state (the graph does not depend on the layer or the variant): turnable(s) and the neighbour list
    with each edge's key, in graph.neighbours' order."""
    v = CACHE.get(s)
    if v is None:
        v = (GR.turnable(B, G, s), [(w, how, s2, PL.edge_key(B, s, how, s2)) for w, how, s2 in GR.neighbours(B, G, s)])
        CACHE[s] = v
    return v


def plan_cost(B, G, start, moves, H: int, P: int, allowed: set | None, N: int = 0, known: set | None = None):
    """planner.plan's layered Dijkstra with edge weights: handoff H (+P if parallel), reorient 1, turn 0, plus N per
    use of an edge not in `known` (reorients and handoffs). Same candidate order and tie handling as planner.plan, so
    (H, P, N) = (100, 0, 0) reproduces it."""
    n = len(moves)
    s0 = (start, 0)
    dist, prev, pq, k = {s0: 0}, {}, [(0, 0, s0)], 0
    while pq:
        c, _, node = heapq.heappop(pq)
        if c > dist.get(node, 1 << 60):
            continue
        s, i = node
        if i == n:
            steps = PL._steps(B, prev, node)
            kinds = Counter(st["kind"] for st in steps)
            return {"cost": (kinds["handoff"], kinds["reorient"]), "steps": steps}
        (f, t), nb = expand(B, G, s)
        cand = []
        if f == moves[i].face and (moves[i].quarter_turns != 2 or t["half_ok"]):
            cand.append((0, ("turn", (moves[i], t)), (s, i + 1), None))
        cand += [(w, how, (s2, i), e) for w, how, s2, e in nb]
        for w, how, n2, e in cand:
            if e is not None:
                if allowed is not None and e not in allowed:
                    continue
                if how[0] == "handoff":
                    w = H + (P if parallel(e) else 0)
                if N and e not in known:
                    w += N
            elif allowed is not None:                    # a turn edge: checked against the allowed set as planner.plan
                if PL.edge_key(B, s, how, n2[0]) not in allowed:
                    continue
            if c + w < dist.get(n2, 1 << 60):
                dist[n2] = c + w
                prev[n2] = (node, how)
                k += 1
                heapq.heappush(pq, (c + w, k, n2))
    return None


def describe(p, pilot_allowed: set) -> dict:
    rec = [tuple(s["edge"]) for s in p["steps"] if s["kind"] == "handoff"]
    par = [parallel(e) for e in rec]
    run, best = 0, 0
    for x in par:
        run = run + 1 if x else 0
        best = max(best, run)
    new = sorted({tuple(map(str, s["edge"])) for s in p["steps"] if tuple(s["edge"]) not in pilot_allowed})
    return {"handoffs": p["cost"][0], "reorients": p["cost"][1], "receives": len(rec), "parallel": sum(par),
            "orthogonal": len(rec) - sum(par),
            "parallel_B_receives": sum(1 for e, x in zip(rec, par) if x and e[3] == "B"),
            "parallel_A_receives": sum(1 for e, x in zip(rec, par) if x and e[3] == "A"),
            "max_consecutive_parallel": best, "edges_outside_pilot_set": new}


def mean(v):
    return round(sum(v) / len(v), 3) if v else None


def summarise(rows: list, base_rows: list, ref_rows: list | None = None) -> dict:
    """base_rows: the same edge set's base plans; ref_rows: the D28 planner's plans as compiled / on the pilot set."""
    ok = [r for r in rows if r is not None]
    ref = [(r, b) for r, b in zip(rows, ref_rows or base_rows) if r is not None and b is not None]
    pairs = [(r, b) for r, b in zip(rows, base_rows) if r is not None and b is not None]
    rec = sum(r["receives"] for r in ok)
    return {"planned": len(ok), "n": len(rows),
            "handoffs_mean": mean([r["handoffs"] for r in ok]), "reorients_mean": mean([r["reorients"] for r in ok]),
            "added_handoffs_vs_base_mean": mean([r["handoffs"] - b["handoffs"] for r, b in pairs]),
            "added_handoffs_vs_base_max": max((r["handoffs"] - b["handoffs"] for r, b in pairs), default=None),
            "added_wall_h_vs_base_mean": mean([(r["handoffs"] - b["handoffs"]) * WALL_HANDOFF_S / 3600
                                               for r, b in pairs]),
            "added_handoffs_vs_pilot_planner_mean": mean([r["handoffs"] - b["handoffs"] for r, b in ref]),
            "added_reorients_vs_pilot_planner_mean": mean([r["reorients"] - b["reorients"] for r, b in ref]),
            "receives": rec, "parallel": sum(r["parallel"] for r in ok),
            "orthogonal_share": round(1 - sum(r["parallel"] for r in ok) / rec, 4) if rec else None,
            "parallel_B_receives": sum(r["parallel_B_receives"] for r in ok),
            "parallel_A_receives": sum(r["parallel_A_receives"] for r in ok),
            "plans_with_edges_outside_pilot_set": sum(1 for r in ok if r["edges_outside_pilot_set"]),
            "distinct_edges_outside_pilot_set": len({e for r in ok for e in r["edges_outside_pilot_set"]})}


def verdict(s: dict, key: str) -> str:
    """OPTION_DESIGNS.md §1.2 A3, pre-stated: PASS >= 99 % plannable, <= +1 handoff per six-move tour on average,
    >= 80 % of receives orthogonal; FAIL coverage < 95 % or >= +2 handoffs on average; otherwise BETWEEN. `key`: the
    added-handoff reference (the same edge set's base plan, or the D28 planner on the pilot set)."""
    cov = s["planned"] / s["n"]
    add = s[key]
    if cov < 0.95 or (add is not None and add >= 2.0):
        return "FAIL"
    if cov >= 0.99 and add is not None and add <= 1.0 and (s["orthogonal_share"] or 0) >= 0.80:
        return "PASS"
    return "BETWEEN"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed0", type=int, default=178000)
    ap.add_argument("--length", type=int, default=6)
    ap.add_argument("--variants", default="base,tie,p05,max,tienew")
    ap.add_argument("--draw-sets", default="pilot,all", help="edge sets for the offline draws")
    ap.add_argument("--out", default=str(HERE / "results" / "a3_coverage.json"))
    a = ap.parse_args()
    t0 = time.time()
    B, G, start = PL.load("coax")
    RUN = PL.run_edges()
    sets = {name: RUN | greedy_ranks(r) for name, r in SETS_RANKS.items()}
    sets["all"] = None
    pilot = sets["pilot"]
    variants = a.variants.split(",")
    assert variants[0] == "base", "base first (the reference for added handoffs)"
    out = {"meta": {"note": "UNSCORED; PROPOSAL; static kinematics (D22), planner only, no compile, no MuJoCo",
                    "variants": {v: dict(zip("HPN", VARIANTS[v])) for v in variants},
                    "sets": {"pilot": "run + greedy ranks 1-4,7", "d10": "run + greedy ranks 1-4,7,8",
                             "all": "every D22 FIXED coax edge"},
                    "draws": f"{a.seed0}-{a.seed0 + a.n - 1}", "length": a.length,
                    "pad_axis": "last char of the 3rd gid token (option_numbers.py S2)",
                    "wall_s_per_handoff": WALL_HANDOFF_S},
           "tours": {}, "tour_summary": {}, "draws": {}}
    # ---- 1. the PR2 and D10 compiled plans ----------------------------------------------------------------------
    for tset, d in PLAN_DIRS.items():
        for f in sorted(d.glob("seq_*.json")):
            plan = json.loads(f.read_text(encoding="utf-8"))
            mv = parse(plan["meta"]["moves"])
            seed = plan["meta"]["seed"]
            assert [str(m) for m in random_scramble(len(mv), seed)] == [str(m) for m in mv], f
            orig = describe({"cost": tuple(plan["plan_cost"]), "steps": plan["steps"]}, pilot)
            e = {"set": tset, "moves": plan["meta"]["moves"], "allowed_meta": plan["meta"]["allowed"],
                 "compiled_plan": orig, "replans": {}}
            for es in (PLAN_SET[tset], "all"):
                for v in variants:
                    H, P, N = VARIANTS[v]
                    p = plan_cost(B, G, start, mv, H, P, sets[es], N, pilot)
                    e["replans"][f"{es}/{v}"] = None if p is None else describe(p, pilot)
            rb = e["replans"][f"{PLAN_SET[tset]}/base"]
            e["base_reproduces_compiled_cost"] = bool(rb and (rb["handoffs"], rb["reorients"]) == tuple(plan["plan_cost"]))
            out["tours"][f"s{str(seed)[1:]}"] = e
            print(f"{tset} s{str(seed)[1:]} compiled h{orig['handoffs']} par {orig['parallel']}/{orig['receives']} | "
                  + "  ".join(f"{k}: h{r['handoffs']} p{r['parallel']}/{r['receives']}" if r else f"{k}: none"
                              for k, r in e["replans"].items()), flush=True)
    for tset in PLAN_DIRS:
        T = [e for e in out["tours"].values() if e["set"] == tset]
        s = {"n_tours": len(T), "base_reproduces_all": all(e["base_reproduces_compiled_cost"] for e in T),
             "compiled": summarise([e["compiled_plan"] for e in T], [e["compiled_plan"] for e in T])}
        for key in T[0]["replans"]:
            es = key.split("/")[0]
            s[key] = summarise([e["replans"][key] for e in T], [e["replans"][f"{es}/base"] for e in T],
                               [e["compiled_plan"] for e in T])
        out["tour_summary"][tset] = s
    # ---- 2. the offline draws (the pre-stated A3 test) ---------------------------------------------------------
    pilot_base = None
    for es in a.draw_sets.split(","):
        rows = {v: [] for v in variants}
        t1 = time.time()
        for j in range(a.n):
            mv = random_scramble(a.length, a.seed0 + j)
            for v in variants:
                H, P, N = VARIANTS[v]
                p = plan_cost(B, G, start, mv, H, P, sets[es], N, pilot)
                rows[v].append(None if p is None else describe(p, pilot))
            if (j + 1) % 100 == 0:
                print(f"draws {es}: {j + 1}/{a.n} ({time.time() - t1:.0f} s)", flush=True)
        if es == "pilot":
            pilot_base = rows["base"]
        res = {}
        for v in variants:
            s = summarise(rows[v], rows["base"], pilot_base)
            s["verdict_vs_prestated_A3 (ref: same-set base)"] = None if v == "base" else verdict(
                s, "added_handoffs_vs_base_mean")
            s["verdict_vs_prestated_A3 (ref: D28 planner, pilot set)"] = (
                None if pilot_base is None or (es == "pilot" and v == "base")
                else verdict(s, "added_handoffs_vs_pilot_planner_mean"))
            s["unplannable_draws"] = [a.seed0 + j for j, r in enumerate(rows[v]) if r is None][:20]
            res[v] = s
        out["draws"][es] = res
        print(es, json.dumps({v: {k: res[v][k] for k in ("planned", "handoffs_mean", "added_handoffs_vs_base_mean",
                                                          "added_handoffs_vs_pilot_planner_mean", "orthogonal_share",
                                                          "distinct_edges_outside_pilot_set")}
                              for v in variants}), flush=True)
    out["meta"]["runtime_s"] = round(time.time() - t0, 1)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("wrote", a.out, "in", out["meta"]["runtime_s"], "s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
