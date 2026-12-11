"""D30 (UNSCORED; static kinematics only; planner only, no MuJoCo, no compile): a faster re-implementation of
D28 `planner.plan()`'s COST (not its step list) for many (sequence, allowed edge set) pairs.

Same graph, same edges, same cost: the state graph is enumerated once from D28's `planner.load("coax")` by BFS over
D22 `graph.neighbours` from the G2 start state; every edge carries D28 `planner.edge_key` (world key); turns use
D22 `graph.turnable` and the same rule as `plan()` (face matches, half turn only if `half_ok`, turn key
("turn", hold gid, turn gid, q) must be allowed). `plan()` runs one Dijkstra over (state, move index) with zero-cost
turn edges; here the same shortest path is computed layer by layer (multi-source Dijkstra inside layer i, then the
allowed turns move the distances to layer i + 1). The least total cost (handoffs * HCOST + reorients) is identical by
construction; `crosscheck.py` compares the returned (handoffs, reorients) with `planner.plan()` on real solutions.
Reorients are assumed < HCOST (= 100) per plan, so (h, r) = divmod(cost, HCOST); checked against plan() there.
"""
from __future__ import annotations

import heapq
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "experiments" / "D28_g4_planner"))
sys.path.insert(0, str(REPO / "src"))
import planner as PL  # noqa: E402
import graph as GR  # noqa: E402  (D22; planner put it on sys.path)

HC = GR.HCOST
INF = 1 << 60


def key_from_json(e):
    """Edge key as stored in coverage_coax_L6.json (all strings) -> planner key (quarter turns as int)."""
    return tuple(int(x) if isinstance(x, str) and x.isdigit() else x for x in e)


def allowed_p184():
    """P-184 (1): run edges + greedy ranks 1-4, 7, 8 of coverage_coax_L6.json (ranks 5, 6 excluded). As D29."""
    import json
    cov = json.loads((REPO / "experiments/D28_g4_planner/results/coverage_coax_L6.json").read_text(encoding="utf-8"))
    order = [key_from_json(e) for e, _ in cov["greedy_order"]]
    run = PL.run_edges()
    excluded = {order[4], order[5]}                               # ranks 5 and 6 (P-183 D1, P-184 (1))
    allowed = run | {e for r, e in enumerate(order[:8], 1) if r not in (5, 6)}
    return allowed, excluded, run, order


class Fast:
    def __init__(self, fam: str = "coax"):
        self.B, self.G, self.start = PL.load(fam)
        B, G = self.B, self.G
        idx, states, todo = {self.start: 0}, [self.start], [self.start]
        out = []                                                   # per state: [(w, j, edge key)]
        while todo:
            s = todo.pop()
            for w, how, s2 in GR.neighbours(B, G, s):
                if s2 not in idx:
                    idx[s2] = len(states)
                    states.append(s2)
                    todo.append(s2)
        for s in states:
            out.append([(w, idx[s2], PL.edge_key(B, s, how, s2)) for w, how, s2 in GR.neighbours(B, G, s)])
        self.idx, self.states, self.out = idx, states, out
        self.turn = []                                             # per state: (face, half_ok, hold gid, turn gid)
        for s in states:
            f, t = GR.turnable(B, G, s)
            if f is None:
                self.turn.append(None)
            else:
                gid = B["lut"][s[2]][s[1]]
                self.turn.append((f, bool(t["half_ok"]), gid, t["turn_grasp"]))
        self.universe = set()
        for o in out:
            self.universe |= {e for _, _, e in o}
        for s, t in enumerate(self.turn):
            if t is not None:
                for q in ((1, 2, 3) if t[1] else (1, 3)):
                    self.universe.add(("turn", t[2], t[3], q))
        self.src = {}                                              # edge key -> {(from state, to state)}
        for s, o in enumerate(out):
            for _, j, e in o:
                self.src.setdefault(e, set()).add((s, j))
        for s, t in enumerate(self.turn):
            if t is not None:
                for q in (1, 2, 3):
                    self.src.setdefault(("turn", t[2], t[3], q), set()).add((s, s))
        self._cache = {}

    def reach(self, allowed):
        """States reachable from the start with handoffs/reorients in `allowed` (turns do not change the state)."""
        R, todo = {0}, [0]
        while todo:
            s = todo.pop()
            for _, j, e in self.out[s]:
                if j not in R and (allowed is None or e in allowed):
                    R.add(j)
                    todo.append(j)
        return R

    def compiled(self, allowed):
        """Adjacency and turn table restricted to `allowed` (None = unrestricted)."""
        key = None if allowed is None else frozenset(allowed)
        if key in self._cache:
            return self._cache[key]
        ok = (lambda e: True) if allowed is None else (lambda e: e in key)  # noqa: E731
        adj = [[(w, j) for w, j, e in o if ok(e)] for o in self.out]
        turns = {}                                                 # (face, q) -> [state]
        for s, t in enumerate(self.turn):
            if t is None:
                continue
            f, half, gid, tg = t
            for q in (1, 2, 3):
                if (q == 2 and not half) or not ok(("turn", gid, tg, q)):
                    continue
                turns.setdefault((f, q), []).append(s)
        c = (adj, turns)
        if len(self._cache) > 256:                                 # memory bound (each entry ~768 lists)
            self._cache.clear()
        self._cache[key] = c
        return c

    def cost(self, moves, allowed=None):
        """(handoffs, reorients) of the least-cost plan, or None (as planner.plan(...)["cost"])."""
        adj, turns = self.compiled(allowed)
        d = {0: 0}
        for mv in moves:
            d = self._relax(adj, d)
            nd = {}
            for s in turns.get((mv.face, mv.quarter_turns), ()):
                if s in d:
                    nd[s] = d[s]
            if not nd:
                return None
            d = nd
        c = min(d.values())
        return divmod(c, HC)

    @staticmethod
    def _relax(adj, d):
        dist = dict(d)
        pq = [(c, s) for s, c in d.items()]
        heapq.heapify(pq)
        while pq:
            c, s = heapq.heappop(pq)
            if c > dist.get(s, INF):
                continue
            for w, j in adj[s]:
                c2 = c + w
                if c2 < dist.get(j, INF):
                    dist[j] = c2
                    heapq.heappush(pq, (c2, j))
        return dist


WALL_S = PL.WALL_S


def wall_h(cost, n_moves):
    """D28 linear wall model (INFERENCE, calibrated on six-move tours): hours for one solve."""
    h, r = cost
    return (h * WALL_S["handoff"] + r * WALL_S["reorient"] + n_moves * WALL_S["turn"]) / 3600.0
