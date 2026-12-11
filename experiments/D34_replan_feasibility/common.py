"""D34 shared helpers (UNSCORED; offline; no simulation): replay a D28 plan's steps over the D22 grasp graph to get
the graph state after each step, the A posture the D28 compiler carried to each op boundary, and the logical cube
state at a boundary (cube_logic only; never simulator truth).

Read-only use of D28 (planner.py, compile.py), D22 (graph.py) and D30 (fastplan.py); nothing there is changed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "experiments" / "D30_g6_edge_value"))
sys.path.insert(0, str(REPO / "experiments" / "D28_g4_planner"))
import planner as PL  # noqa: E402
import graph as GR  # noqa: E402  (D22; planner put it on sys.path)
import fastplan as FP  # noqa: E402

from rubiknetic.cube_logic.cubie import SOLVED  # noqa: E402
from rubiknetic.cube_logic.notation import Move, invert, parse  # noqa: E402

D28 = REPO / "experiments" / "D28_g4_planner"


def edge_tuple(e):
    return tuple(int(x) if isinstance(x, str) and x.isdigit() else x for x in e)


def replay(B, G, start, steps):
    """Graph state before step 0 and after every step. Each handoff / reorient step must match exactly one
    graph neighbour (by D28 planner.edge_key and, for reorients, the recorded R_after); each turn must be a turn the
    graph allows in that state (face, half_ok, edge key). Raises AssertionError otherwise."""
    states = [start]
    s = start
    for i, st in enumerate(steps):
        e = edge_tuple(st["edge"])
        if st["kind"] == "turn":
            f, t = GR.turnable(B, G, s)
            mv = parse(st["move"])[0]
            gid = B["lut"][s[2]][s[1]]
            assert f == mv.face and (mv.quarter_turns != 2 or t["half_ok"]), (i, st, f)
            assert ("turn", gid, t["turn_grasp"], mv.quarter_turns) == e, (i, e)
        else:
            nxt = set()
            for w, how, s2 in GR.neighbours(B, G, s):
                if how[0] != st["kind"] or PL.edge_key(B, s, how, s2) != e:
                    continue
                if st["kind"] == "reorient" and not np.allclose(B["rots"][s2[2]], np.array(st["R_after"])):
                    continue
                nxt.add(s2)
            assert len(nxt) == 1, (i, st["kind"], e, nxt)
            s = nxt.pop()
        states.append(s)
    return states


def a_posture_at(ops, k, q_g2):
    """A's joint posture and nominal pose (compile.py's (qA, nomA)) at the boundary before op k, as the compiler
    carried them: start q_g2; a_receive -> chosen q_grasp; carry -> chosen q_end; turn and b_receive leave A as is.
    nomA in force before op k is the nomA recorded on op k-1 (compile.py _dfs records the current one)."""
    q = np.array(q_g2, float)
    for o in ops[:k]:
        c = o["plan"].get("chosen")
        if o["op"] == "a_receive":
            q = np.array(c["q_grasp"], float)
        elif o["op"] == "carry":
            q = np.array(c["q_end"], float)
    nomA = ops[k - 1]["nomA"] if k > 0 else {"kind": "fk", "q": list(map(float, q_g2))}
    return q, nomA


def holder_after(steps, k):
    """Which arm holds the cube at the boundary before step k (A at the G2 start)."""
    h = "A"
    for st in steps[:k]:
        if st["kind"] == "handoff":
            h = st["edge"][3]
    return h


def logical_states(moves: list[Move]):
    """G6-miniature framing (ASSUMPTION, see README): the tour's move list is treated as a SOLUTION, so the cube
    starts at inverse(moves) applied to the solved cube; C[j] is the state after the first j moves."""
    c = SOLVED.apply_all(invert(moves))
    out = [c]
    for m in moves:
        c = c.apply(m)
        out.append(c)
    assert out[-1].is_solved()
    return out


def load_plan(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    assert d.get("fail") is None and len(d["steps"]) == len(d["ops"]), path
    return d


def vmhwm_kb():
    try:
        for line in open("/proc/self/status"):
            if line.startswith("VmHWM"):
                return int(line.split()[1])
    except OSError:
        return None
    return None


class FastFrom(FP.Fast):
    """D30 fastplan with an arbitrary start state (same graph, same cost). The state set is enumerated by BFS from
    the G2 start over all graph edges, so every state a plan can reach is indexed."""

    def cost_from(self, start_state, moves, allowed=None):
        adj, turns = self.compiled(allowed)
        d = {self.idx[start_state]: 0}
        for mv in moves:
            d = self._relax(adj, d)
            nd = {s: d[s] for s in turns.get((mv.face, mv.quarter_turns), ()) if s in d}
            if not nd:
                return None
            d = nd
        return divmod(min(d.values()), FP.HC)

    def return_cost(self, start_state, allowed=None):
        """(handoffs, reorients) of the cheapest way back to the G2 start state, or None."""
        adj, _ = self.compiled(allowed)
        dist = self._relax(adj, {self.idx[start_state]: 0})
        return None if 0 not in dist else divmod(dist[0], FP.HC)
