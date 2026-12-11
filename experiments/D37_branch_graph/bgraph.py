"""D37: the branch graph (results/graph.json) as a static compile predictor (UNSCORED; offline).

Two uses:
- emulate(steps, ...): the D28 compiler's depth-first search (compile._dfs) replayed on the graph instead of calling
  the step functions: each step's outcome and end branches are looked up for the current IK-branch class.
- Product planner (rescore.py): (planner state, A branch class, A's exact landing posture) Dijkstra.

Compiler variants (which alternatives the search may use):
  greedy       84e8dce compiler: first passing candidate only, no unwound transit candidates
  dfs_nowrap   DFS over alternatives, no unwound (near) transit candidates
  dfs_unwound  current compile.py (19abe86): DFS over all alternatives
Carry end-grasp gate modes (compile.carry's np.allclose(atol=1e-6) test on FK rotations):
  rep    gate evaluated at the class representative (what the graph's strict call saw)
  path   gate evaluated at the exact landing posture the graph's own step call produced on this path
  none   gate ignored (a compiler with a looser tolerance)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import common as K

VERSIONS = ("greedy", "dfs_nowrap", "dfs_unwound")
GATES = ("rep", "path", "none")


def qkey(q):
    return ",".join(f"{x:.12g}" for x in np.asarray(q, float))


class BG:
    def __init__(self, path, Cm=None):
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        self.meta = d["meta"]
        self.edges = [K.PC.edge_t(e) for e in d["edges"]]
        self.allowed = {K.PC.edge_t(e) for e in d["allowed"]}
        self.ranks = [K.PC.edge_t(e) for e in d["ranks"]]
        self.nodes = d["nodes"]
        self.C = K.Classes()
        for g, cs in d["classes"].items():
            for c in cs:
                c = dict(c)
                c["q"] = np.array(c["q"], float)
                self.C.by_gid[g].append(c)
        self.cls = {c["id"]: c for c in self.C.all()}
        self.Cm = Cm
        self._gate = {}
        self.Q = None

    # ---- gate ---------------------------------------------------------------------------------------------------
    def gate(self, q, e):
        """compile.carry's two posture tests for carry edge e from posture q: at the plan's grasp (1e-3) and the
        end-grasp test (1e-6)."""
        k = (qkey(q), K.ekey(e))
        if k not in self._gate:
            if self.Q is None:
                from build_graph import qc_table
                self.Q = qc_table()
            ok = K.at_grasp(self.Cm, q, e[2]) and K.end_gate(self.Cm, q, e[3], self.Q[e])[0]
            self._gate[k] = bool(ok)
        return self._gate[k]

    # ---- one step ---------------------------------------------------------------------------------------------
    def successors(self, cid, q_land, e, version="dfs_unwound", gate="path"):
        """Outcome of step e from class cid (A's landing posture q_land). Returns (status, [(cid2, q_land2)], why):
        status 'ok' | 'fail' | 'unknown' (class not expanded). Turns and B receives keep (cid, q_land)."""
        node = self.nodes.get(cid)
        if node is None:
            return "unknown", [], "class not expanded"
        k = K.ekey(e)
        if e[0] == "turn" or (e[0] == "handoff" and e[1] == "A"):
            r = node["steps"].get(k)
            if r is None:
                return "unknown", [], "step not computed"
            return ("ok", [(cid, q_land)], None) if r["ok"] else ("fail", [], r["fail"])
        if e[0] == "handoff":                                     # B -> A: A's transit from its parked posture
            r = node["transit"].get(k)
            if r is None:
                return "fail", [], "no transit (giver b_receive failed or target == giver)"
            alts = list(zip(r["alts"], r["alt_cls"]))
            if version != "dfs_unwound":
                alts = [(a, c) for a, c in alts if not a["near"]]
            if version == "greedy":
                alts = alts[:1] if r["alts"] and not r["alts"][0]["near"] else []
            if not alts:
                return "fail", [], r["fail"] or "no non-unwound transit"
            return "ok", [(c, np.array(a["q"])) for a, c in alts], None
        if e[0] == "reorient":
            if e[1] != "A":
                return "fail", [], "only A carries (D26)"
            r = node["steps"].get(k)
            if r is None:
                return "unknown", [], "step not computed"
            if gate == "rep":
                g_ok = r["gate_ok"]
            elif gate == "path":
                g_ok = self.gate(q_land if q_land is not None else self.cls[cid]["q"], e)
            else:
                g_ok = True
            if not g_ok:
                return "fail", [], "carry does not end at the plan's grasp"
            rr = r["relaxed"]
            alts = list(zip(rr["alts"], rr["alt_cls"]))
            if version == "greedy":
                alts = alts[:1]
            if not alts:
                return "fail", [], rr["fail"]
            return "ok", [(c, np.array(a["q"])) for a, c in alts], None
        raise ValueError(e)

    # ---- the compiler's DFS on the graph -------------------------------------------------------------------------
    def emulate(self, steps, cid0, q0, version="dfs_unwound", gate="path", max_exp=400):
        """compile._dfs on the graph. Returns {"status": ok|fail|unknown, "fail": deepest {step, kind, why},
        "expansions", "path": [(cid, branch)] of the first success}."""
        memo, st = set(), {"deep": None, "exp": 0, "unknown": False}

        def kind_of(e):
            return {"turn": "turn", "reorient": "carry"}.get(e[0], "b_receive" if e[0] == "handoff" and e[1] == "A"
                                                              else "a_receive")

        def dead(i, why, kind):
            if why is not None and (st["deep"] is None or i >= st["deep"]["step"]):
                st["deep"] = {"step": i, "kind": kind, "why": why}

        def dfs(i, cid, ql, path):
            if i == len(steps):
                return path
            key = (i, cid, qkey(ql) if (gate == "path" and ql is not None) else None)
            if key in memo or st["exp"] >= max_exp:
                return None
            st["exp"] += 1
            e = K.PC.edge_t(steps[i]["edge"])
            status, succ, why = self.successors(cid, ql, e, version, gate)
            if status == "unknown":
                st["unknown"] = True
                memo.add(key)
                dead(i, why, kind_of(e))
                return None
            if status == "fail":
                memo.add(key)
                dead(i, why, kind_of(e))
                return None
            for n, (c2, q2) in enumerate(succ):
                out = dfs(i + 1, c2, q2, path + [(c2, n)])
                if out is not None:
                    return out
            memo.add(key)
            return None

        p = dfs(0, cid0, q0, [])
        status = "ok" if p is not None else ("unknown" if st["unknown"] else "fail")
        return {"status": status, "fail": None if p is not None else st["deep"], "expansions": st["exp"],
                "hit_max": st["exp"] >= max_exp, "path": p}
