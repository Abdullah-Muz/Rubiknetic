"""D37 step 3: re-score D30's edge ranking with IK-branch feasibility (UNSCORED; offline; planner + branch graph
only; no step-function calls except FK for the carry end-grasp gate).

For each D30 scramble (dev 610000-610039, held-out 620000-620039; the t20 solution) and edge set k = 0..4
(P-184 (1) allowed set + D30 pool_all ranks 1..k):
  - D30 cost: fastplan.Fast.cost (the grasp-level planner's least cost) -> modelled hours (planner.WALL_S);
  - the plan the D28 planner actually returns (planner.plan) replayed through the compiler's DFS on the branch graph
    (bgraph.emulate, current compiler): branch-feasible or not, and where it fails;
  - a branch-aware planner: layered Dijkstra over (planner state, A branch class, A's landing posture) whose edges
    exist only where the branch graph says the compiler's step passes (alternatives = compile._branches alts):
    the least modelled cost of a plan the compiler can compile, by the graph's prediction.
Unexpanded classes (budget): 'cons' = dead end; 'opt' = wildcard (every step passes). Gate modes as bgraph.

Usage (WSL, repo root): python experiments/D37_branch_graph/rescore.py --graph experiments/D37_branch_graph/results/graph.json
          --out experiments/D37_branch_graph/results/rescore.json
"""
from __future__ import annotations

import argparse
import heapq
import itertools
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402
import bgraph as BGm  # noqa: E402
from fastplan import Fast, wall_h, HC  # noqa: E402  (D30, read-only)
import planner as PL  # noqa: E402  (D28, read-only)
from rubiknetic.cube_logic.notation import parse  # noqa: E402

INF = 1 << 60


def load_t20(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return [(row["seed"], row["t20"]["moves"]) for row in d["rows"]]


class Aware:
    """Branch-aware least cost (handoffs * HC + reorients) over (state, class, landing posture key)."""

    def __init__(self, F, G, version="dfs_unwound", gate="path", unknown="cons"):
        self.F, self.G, self.version, self.gate, self.unknown = F, G, version, gate, unknown
        self.qs = {}
        self._succ = {}

    def _key(self, q):
        if self.gate != "path" or q is None:
            return None
        k = BGm.qkey(q)
        self.qs[k] = np.asarray(q, float)
        return k

    def step(self, cid, lk, e):
        """[(cid2, lk2)] or [] for step e from (cid, lk)."""
        ck = (cid, lk, e)
        if ck in self._succ:
            return self._succ[ck]
        if cid.startswith("?"):
            out = [(self._wild(cid, e), None)]
        else:
            ql = self.qs.get(lk) if lk is not None else None
            status, succ, _ = self.G.successors(cid, ql, e, self.version, self.gate)
            if status == "ok":
                keep = e[0] == "turn" or (e[0] == "handoff" and e[1] == "A")
                out = [(c2, lk if keep else self._key(q2)) for c2, q2 in succ]
            elif status == "unknown" and self.unknown == "opt":
                out = [(self._wild(cid, e), None)]
            else:
                out = []
        self._succ[ck] = out
        return out

    def _wild(self, cid, e):
        if e[0] == "turn" or (e[0] == "handoff" and e[1] == "A"):
            return cid if cid.startswith("?") else "?" + self.G.cls[cid]["gid"]
        return "?" + (e[4] if e[0] == "handoff" else e[3])

    def cost(self, moves, allowed, start):
        F = self.F
        d = {start: 0}
        for mv in moves:
            d = self._relax(d, allowed)
            nd = {}
            for (s, cid, lk), c in d.items():
                t = F.turn[s]
                if t is None or t[0] != mv.face:
                    continue
                f, half, gid, tg = t
                q = mv.quarter_turns
                if q == 2 and not half:
                    continue
                e = ("turn", gid, tg, q)
                if e not in allowed:
                    continue
                if self.step(cid, lk, e):
                    nk = (s, cid, lk)
                    if c < nd.get(nk, INF):
                        nd[nk] = c
            if not nd:
                return None
            d = nd
        return divmod(min(d.values()), HC)

    def _relax(self, d, allowed):
        F = self.F
        dist = dict(d)
        pq = [(c, i, n) for i, (n, c) in enumerate(d.items())]
        heapq.heapify(pq)
        cnt = len(pq)
        while pq:
            c, _, n = heapq.heappop(pq)
            if c > dist.get(n, INF):
                continue
            s, cid, lk = n
            for w, j, e in F.out[s]:
                if e not in allowed:
                    continue
                for c2, lk2 in self.step(cid, lk, e):
                    n2 = (j, c2, lk2)
                    if c + w < dist.get(n2, INF):
                        dist[n2] = c + w
                        cnt += 1
                        heapq.heappush(pq, (c + w, cnt, n2))
        return dist


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graph", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=40)
    a = ap.parse_args()
    t0 = time.perf_counter()
    Cm = K.CP.Compiler()
    G = BGm.BG(a.graph, Cm)
    F = Fast()
    allowed = set(G.allowed)
    ranks = G.ranks
    qG2 = np.array(Cm.sol["A"]["q"])
    c0 = G.C.find("COAX-p97:n-x:y+y", qG2)
    assert c0 is not None
    sets = {f"k{k}": allowed | set(ranks[:k]) for k in range(5)}
    pools = {"dev": load_t20(K.D30 / "results" / "pools_dev_610000.json")[:a.n],
             "heldout": load_t20(K.D30 / "results" / "pools_heldout_620000.json")[:a.n]}
    modes = [("path", "cons"), ("path", "opt"), ("rep", "cons"), ("none", "cons"), ("none", "opt")]
    out = {"meta": {"graph": a.graph, "graph_meta": G.meta, "ranks": [list(map(str, e)) for e in ranks],
                    "start_cls": c0["id"], "modes": modes, "wall_s": PL.WALL_S}, "rows": []}
    aw = {m: Aware(F, G, "dfs_unwound", m[0], m[1]) for m in modes}

    def start(m):
        return (0, c0["id"], aw[m]._key(qG2))

    # ---------------------------------------------- per scramble, per prefix k ----------------------------------
    for split, rows in pools.items():
        for seed, mstr in rows:
            mv = parse(mstr)
            for kname, S in sets.items():
                r = {"split": split, "seed": seed, "k": kname, "n_moves": len(mv)}
                c = F.cost(mv, S)
                r["d30_cost"] = c
                r["d30_h"] = wall_h(c, len(mv)) if c else None
                p = PL.plan(F.B, F.G, F.start, mv, allowed=S)
                assert p is not None and tuple(p["cost"]) == tuple(c), (seed, kname, p and p["cost"], c)
                used = [i + 1 for i, e in enumerate(ranks) if any(K.PC.edge_t(s["edge"]) == e for s in p["steps"])]
                r["plan_uses_ranks"] = used
                r["plan_rank_uses"] = {str(i + 1): sum(K.PC.edge_t(s["edge"]) == e for s in p["steps"])
                                       for i, e in enumerate(ranks)}
                for gm in ("path", "none", "rep"):
                    em = G.emulate(p["steps"], c0["id"], qG2, "dfs_unwound", gm)
                    fe = em["fail"]
                    r[f"plan_{gm}"] = {"status": em["status"], "expansions": em["expansions"], "hit_max": em["hit_max"],
                                       "fail": fe, "fail_edge": None if fe is None else
                                       list(map(str, p["steps"][fe["step"]]["edge"]))}
                for m in modes:
                    ca = aw[m].cost(mv, S, start(m))
                    r["aware_" + "_".join(m)] = {"cost": ca, "h": wall_h(ca, len(mv)) if ca else None}
                out["rows"].append(r)
            print(split, seed, f"{time.perf_counter() - t0:.0f} s",
                  [(x["k"], x["plan_path"]["status"], x["aware_path_cons"]["cost"], x["d30_cost"])
                   for x in out["rows"][-5:]], flush=True)

    # ---------------------------------------------- summaries ---------------------------------------------------
    def mean(xs):
        xs = [x for x in xs if x is not None]
        return float(np.mean(xs)) if xs else None

    summ = {}
    for split in pools:
        for kname in sets:
            rs = [x for x in out["rows"] if x["split"] == split and x["k"] == kname]
            s = {"n": len(rs), "d30_h": mean([x["d30_h"] for x in rs])}
            for gm in ("path", "none", "rep"):
                s[f"plan_feasible_{gm}"] = Counter(x[f"plan_{gm}"]["status"] for x in rs)
                ur = [x for x in rs if x["plan_uses_ranks"]]
                s[f"plan_uses_ranks_n"] = len(ur)
                s[f"plan_uses_ranks_feasible_{gm}"] = Counter(x[f"plan_{gm}"]["status"] for x in ur)
                s[f"plan_fail_edges_{gm}"] = Counter(" ".join(x[f"plan_{gm}"]["fail_edge"][1:]) +
                                                     f" [{x[f'plan_{gm}']['fail']['why']}]"
                                                     for x in rs if x[f"plan_{gm}"]["status"] == "fail").most_common()
            for m in modes:
                hs = [x["aware_" + "_".join(m)]["h"] for x in rs]
                s["aware_" + "_".join(m)] = {"mean_h": mean(hs), "infeasible": sum(h is None for h in hs),
                                             "mean_h_over_d30": mean([(x["aware_" + "_".join(m)]["h"] or np.nan) - x["d30_h"]
                                                                      for x in rs])}
            summ[f"{split}:{kname}"] = s
    out["summary"] = summ

    # ---------------------------------------------- re-rank ranks 1-4 by branch-aware hours ---------------------
    def obj(split, S, m):
        hs = []
        for seed, mstr in pools[split]:
            mv = parse(mstr)
            ca = aw[m].cost(mv, S, start(m))
            hs.append(wall_h(ca, len(mv)) if ca else None)
        return mean(hs), sum(h is None for h in hs)

    rr = {}
    for m in (("path", "cons"), ("none", "cons"), ("path", "opt")):
        cur, order, steps = set(allowed), [], []
        base = obj("dev", cur, m)
        for _ in range(4):
            cand = []
            for i, e in enumerate(ranks):
                if e in cur:
                    continue
                v = obj("dev", cur | {e}, m)
                cand.append((v[1], v[0] if v[0] is not None else np.inf, i + 1, v))
            cand.sort()
            _, _, best_rank, v = cand[0]
            cur |= {ranks[best_rank - 1]}
            order.append(best_rank)
            steps.append({"added_d30_rank": best_rank, "dev": v, "heldout": obj("heldout", cur, m),
                          "candidates": [(c[2], c[3]) for c in cand]})
        rr["_".join(m)] = {"base_dev": base, "base_heldout": obj("heldout", set(allowed), m), "order": order,
                           "steps": steps}
        print("rerank", m, order, flush=True)
    out["rerank"] = rr
    out["meta"]["runtime_s"] = time.perf_counter() - t0
    out["meta"]["vm_hwm_mb"] = K.vm_hwm_mb()
    out["summary"] = json.loads(json.dumps(K.jsonable(out["summary"]), default=str))
    Path(a.out).write_text(json.dumps(K.jsonable(out), indent=1, default=str), encoding="utf-8")
    print("DONE", f"{out['meta']['runtime_s']:.0f} s", "VmHWM", out["meta"]["vm_hwm_mb"], flush=True)


if __name__ == "__main__":
    main()
