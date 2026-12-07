"""D28 (P-178 step 2; UNSCORED; static kinematics only): sequence planner over D22's checked grasp graph, and an offline
feasibility check for random move sequences.

Planner. A state is D22's (holding arm, grasp in the CUBE frame, cube orientation); edges are D22's handoffs and
reorients (graph.neighbours; cost lexicographic (handoffs, reorients), graph.HCOST). A move X^q is a zero-cost edge
(s, i) -> (s, i+1) from any state where face X is turnable (graph.turnable: the holder's grasp stabilises X and the
other arm's C1 turn passes reach.py's check), and for q = 2 only if that turn's half turn passed. Turns do not change
the grasp state (the cube box is invariant under face turns). Layered Dijkstra over (state, i) gives a plan of least
(handoffs, reorients) for the whole sequence.

What D22's checks cover (FACT, D22 README): handoff and turn end poses, approaches and sweeps are collision-checked
statically; the reorient's path between end poses is NOT checked; no dynamics. A plan here is therefore static
feasibility, not an executable tour: D26 additionally needs a planned transit for every new handoff/turn pose pair.

Edges are compared in WORLD terms (robot motion depends only on world grasps): handoff (holder, hold gid, receiver,
recv gid), reorient (arm, gid before, gid after), turn (hold gid, turn gid, quarter turns). 'Run' edges are those D26
has executed: the D22 FIXED-coax tour (turn_dev4: handoffs, the carry, quarter turns q=1) plus G2's U, U', U2 at the
G2 pose.

Usage (WSL): python planner.py [--n 1000] [--lengths 6,8,10] [--seed0 178000]
Sequence seeds 178000+ are OFFLINE planning draws only (cube_logic.scramble); they are not simulation seeds and are
not to be reused for scored sequences.
"""
from __future__ import annotations

import argparse
import heapq
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D22 = REPO / "experiments" / "D22_face_reach"
sys.path.insert(0, str(D22))
import graph as GR  # noqa: E402

from rubiknetic.cube_logic.notation import Move, parse  # noqa: E402
from rubiknetic.cube_logic.scramble import random_scramble  # noqa: E402

# INFERENCE (wall time, shared host, two tours in parallel): tour_dev6 (10 handoffs + carry, no turns) 3916-4248 s;
# turn_dev4 (same + 6 quarter turns) 6548-7247 s -> ~470 s per turn, ~375 s per handoff or reorient incl. set-up share.
WALL_S = {"handoff": 375.0, "reorient": 375.0, "turn": 470.0}


def load(families: str = "coax"):
    r, G = GR.load(D22 / "results" / "reach.json")
    B = GR.build(r, G, "FIXED", families)
    starts, _ = GR.start_states(B, G)
    return B, G, starts[0]


def edge_key(B, s, how, s2=None):
    """World edge key of a step from state s (as in `_steps`): handoff (holder, hold gid, receiver, recv gid),
    reorient (arm, gid before, gid after), turn (hold gid, turn gid, quarter turns)."""
    kind, info = how
    arm, ck, oi = s
    gid = B["lut"][oi][ck]
    if kind == "turn":
        mv, t = info
        return ("turn", gid, t["turn_grasp"], mv.quarter_turns)
    if kind == "handoff":
        return ("handoff", info["holder"], info["hold_grasp"], info["receiver"], info["recv_grasp"])
    return ("reorient", arm, gid, B["lut"][s2[2]][s2[1]])


def plan(B, G, start, moves: list[Move], allowed: set | None = None, known: set | None = None, new_cost: int = 0):
    """Least-cost plan for `moves` from `start`; None if no plan exists. Cost: handoffs * HCOST + reorients, plus
    `new_cost` per use of an edge not in `known` (P-179 3a: fewest uses of unrun edges first). With `allowed`, only
    edges in `allowed` are used. Returns {"cost": (handoffs, reorients), "steps": [{"kind": ..., "edge": ...}]}."""
    n = len(moves)
    s0 = (start, 0)
    dist, prev, pq, k = {s0: 0}, {}, [(0, 0, s0)], 0
    while pq:
        c, _, node = heapq.heappop(pq)
        if c > dist.get(node, 1 << 60):
            continue
        s, i = node
        if i == n:
            steps = _steps(B, prev, node)
            kinds = Counter(st["kind"] for st in steps)
            return {"cost": (kinds["handoff"], kinds["reorient"]), "steps": steps}
        f, t = GR.turnable(B, G, s)
        cand = []
        if f == moves[i].face and (moves[i].quarter_turns != 2 or t["half_ok"]):
            cand.append((0, ("turn", (moves[i], t)), (s, i + 1)))
        cand += [(w, how, (s2, i)) for w, how, s2 in GR.neighbours(B, G, s)]
        for w, how, n2 in cand:
            if allowed is not None or new_cost:
                e = edge_key(B, s, how, n2[0])
                if allowed is not None and e not in allowed:
                    continue
                if new_cost and e not in known:
                    w += new_cost
            if c + w < dist.get(n2, 1 << 60):
                dist[n2] = c + w
                prev[n2] = (node, how)
                k += 1
                heapq.heappush(pq, (c + w, k, n2))
    return None


def _steps(B, prev, node):
    out = []
    while node in prev:
        p, (kind, info) = prev[node]
        (arm, ck, oi), (arm2, ck2, oj) = p[0], node[0]
        gid = B["lut"][oi][ck]
        if kind == "turn":
            mv, t = info
            out.append({"kind": "turn", "move": str(mv), "edge": ("turn", gid, t["turn_grasp"], mv.quarter_turns),
                        "face_dir": t["face_dir"], "orientation": GR.oname(B["rots"][oi])})
        elif kind == "handoff":
            out.append({"kind": "handoff", "edge": ("handoff", info["holder"], info["hold_grasp"], info["receiver"],
                                                    info["recv_grasp"])})
        else:
            out.append({"kind": "reorient", "edge": ("reorient", arm, gid, B["lut"][oj][ck2]),
                        "to": GR.oname(B["rots"][oj]), "R_before": B["rots"][oi].tolist(),
                        "R_after": B["rots"][oj].tolist()})
        node = p
    return out[::-1]


def run_edges() -> set:
    """World edges D26 has executed (D22 FIXED-coax tour, turn_dev4) plus G2's U/U'/U2 at the G2 pose."""
    g = json.loads((D22 / "results" / "graph.json").read_text(encoding="utf-8"))
    (run,) = [x for x in g["runs"] if x["scenario"] == "FIXED" and x["families"] == "coax"]
    gid = lambda st: re.search(r"\[([^;]+);", st).group(1)  # noqa: E731
    arm = lambda st: st.split(" ")[0]  # noqa: E731
    E, prev = set(), None
    for s in run["tour"]:
        cur = s["state"]
        if s["step"] == "handoff":
            E.add(("handoff", arm(prev), gid(prev), arm(cur), gid(cur)))
        elif s["step"] == "reorient":
            E.add(("reorient", arm(cur), gid(prev), gid(cur)))
        if s["turnable"]:
            E.add(("turn", gid(cur), s["turn"]["turn_grasp"], 1))
            if s["step"] == "start":                                   # G2: U, U', U2 at the G2 pose
                E |= {("turn", gid(cur), s["turn"]["turn_grasp"], q) for q in (2, 3)}
        prev = cur
    return E


def summarise(vals):
    a = np.asarray(vals, float)
    return {"mean": round(float(a.mean()), 3), "p50": float(np.percentile(a, 50)),
            "p95": float(np.percentile(a, 95)), "max": float(a.max())} if len(a) else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--lengths", default="6,8,10")
    ap.add_argument("--seed0", type=int, default=178000)
    ap.add_argument("--out", default=str(HERE / "results" / "feasibility.json"))
    a = ap.parse_args()
    t0 = time.time()
    RUN = run_edges()
    out = {"meta": {"n_per_length": a.n, "lengths": a.lengths, "seed0": a.seed0, "wall_s_model": WALL_S,
                    "run_edges": sorted(map(list, RUN)), "note": "static kinematics only (D22); UNSCORED; P-178"},
           "sanity": {}, "results": {}}
    for fam in ("coax", "all"):
        B, G, start = load(fam)
        tour = plan(B, G, start, parse("U L R D B F"))
        out["sanity"][fam] = {"d26_tour_cost": tour and tour["cost"],
                              "d26_tour_new_edges": tour and sorted({tuple(map(str, s["edge"])) for s in tour["steps"]}
                                                                     - {tuple(map(str, e)) for e in RUN})}
        for L in map(int, a.lengths.split(",")):
            planned, fails, H, Ro, per_move, wall, new_any, newE, newK = 0, [], [], [], [], [], 0, Counter(), Counter()
            for j in range(a.n):
                mv = random_scramble(L, a.seed0 + j)       # same draws for every family; shorter = prefix of longer
                p = plan(B, G, start, mv)
                if p is None:
                    fails.append(" ".join(map(str, mv)))
                    continue
                planned += 1
                h, ro = p["cost"]
                H.append(h)
                Ro.append(ro)
                per_move.append(h / L)
                wall.append(h * WALL_S["handoff"] + ro * WALL_S["reorient"] + L * WALL_S["turn"])
                new = [s for s in p["steps"] if s["edge"] not in RUN]
                if new:
                    new_any += 1
                for s in new:
                    e = s["edge"]
                    newE[e] += 1
                    newK[s["kind"] if s["kind"] != "turn" else
                         ("turn_new_sweep" if ("turn", e[1], e[2], 1) in RUN else "turn_new_pose")] += 1
            out["results"][f"{fam}_L{L}"] = {
                "planned": planned, "n": a.n, "unplannable_examples": fails[:10],
                "handoffs": summarise(H), "reorients": summarise(Ro), "handoffs_per_move": summarise(per_move),
                "est_wall_min": summarise(np.asarray(wall) / 60) if wall else None,
                "seqs_needing_unrun_edges": new_any, "distinct_unrun_edges": len(newE),
                "unrun_edge_uses_by_kind": dict(newK),
                "top_unrun_edges": [[list(map(str, e)), c] for e, c in newE.most_common(15)]}
            rr = out["results"][f"{fam}_L{L}"]
            print(f"{fam:4s} L={L:2d} planned {planned}/{a.n}  handoffs {rr['handoffs']}  reorients {rr['reorients']}  "
                  f"wall_min {rr['est_wall_min']}  unrun: seqs {new_any}, distinct {len(newE)}, {dict(newK)}")
    out["meta"]["runtime_s"] = round(time.time() - t0, 1)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("sanity", json.dumps(out["sanity"]))
    print("wrote", a.out, "in", out["meta"]["runtime_s"], "s")


if __name__ == "__main__":
    main()
