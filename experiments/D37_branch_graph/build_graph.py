"""D37 step 1: branch-level graph for arm A (UNSCORED; offline; kinematics only; no mj_step, no seq_tour, no
compile_batch, no whole-plan compiles: single D28 Compiler step-function calls only).

Nodes: (A grasp, IK-branch class). A class is a set of A postures within BRANCH_TOL (0.2 rad, max |dq| over raw
joints, as compile._branches) of its representative. Seeds: every A posture in every committed compiled plan
(common.history_files: D28 batch / batch_greedy / batch_dfs_nowrap_partial / dev / pilot_d10 / d22_tour, D34),
clustered most-frequent first; then closure: the end postures of every passing alternative ("alts", the branches
compile._dfs backtracks over) of every carry and transit, expanded best-first by (non-first alternatives on the
discovery path, depth), within a wall-time budget.

Per node (from its representative posture, with the compiler's own functions, read-only import):
  turn       Compiler.turn_x / turn_y   (A holds; B turns)             -> ok / fail
  b_receive  Compiler.b_receive         (A hands to B; A stays)        -> ok / fail
  carry      Compiler.carry             (A reorients)                  -> alts (end postures) / fail
             if it fails only on the end-grasp test (np.allclose atol 1e-6 on FK rotations), the same call is repeated
             with the residual absorbed into Qc (Qc' = R_target FK(q)^T, a ~1e-6 rad change) -> 'relaxed' alts
  transit    Compiler.transit           (B -> A after A gave at this posture; per B grasp and target A grasp,
                                         target != giver grasp)        -> alts with 'near' (unwound) flags / fail
Edges covered: the 18 allowed edges (P-184 (1)) + D30 pool_all ranks 1-4.

Usage (WSL, repo root): python experiments/D37_branch_graph/build_graph.py --out experiments/D37_branch_graph/results/graph.json
          [--budget-s 10800] [--harvest-only]
Resumable: raw step results are appended to results/step_cache.jsonl and reused on restart.
"""
from __future__ import annotations

import argparse
import heapq
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

CP, TT, LY, PC = K.CP, K.TT, K.LY, K.PC


def mem_available_gb():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable"):
            return int(line.split()[1]) / 1024 ** 2
    return None


def mem_wait(log):
    """Wait (polling every 60 s) while MemAvailable < 4 GB (shared host rule)."""
    waited = 0
    while True:
        m = mem_available_gb()
        if m is None or m >= 4.0:
            return waited
        if waited % 600 == 0:
            log(f"MemAvailable {m:.1f} GB < 4 GB: waiting")
        time.sleep(60)
        waited += 60


def qkey(q):
    return ",".join(f"{x:.12g}" for x in np.asarray(q, float))


def qc_table():
    """Cube rotation Qc of every A reorient world key (R_after R_before^T as compile._dfs; one per key, checked)."""
    from fastplan import Fast
    F = Fast()
    out = {}
    for s, o in enumerate(F.out):
        for w, j, e in o:
            if e[0] == "reorient":
                Ri = np.array(F.B["rots"][F.states[s][2]])
                Rj = np.array(F.B["rots"][F.states[j][2]])
                Q = Rj @ Ri.T
                if e in out:
                    assert np.allclose(out[e], Q), e
                out[e] = Q
    return out


class Builder:
    def __init__(self, out_path, cache_path, log):
        self.log = log
        self.Cm = CP.Compiler()
        self.out_path, self.cache_path = Path(out_path), Path(cache_path)
        allowed, ranks, run = K.edge_sets()
        self.allowed, self.ranks, self.run = allowed, ranks, run
        self.E = sorted(set(allowed) | set(ranks), key=str)
        self.Q = qc_table()
        self.C = K.Classes()
        self.nodes = {}                   # class id -> {"steps": {ekey: res}, "transit": {ekey: res}}
        self.cache = {}
        if self.cache_path.exists():
            for line in self.cache_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    d = json.loads(line)
                    self.cache[tuple(d["k"])] = d["r"]
        self.calls = defaultdict(lambda: {"n": 0, "s": 0.0, "cached": 0})

    # ---- edges from an A grasp --------------------------------------------------------------------------------
    def turns(self, g):
        return [e for e in self.E if e[0] == "turn" and e[1] == g]

    def brecv(self, g):
        return [e for e in self.E if e[0] == "handoff" and e[1] == "A" and e[2] == g]

    def carries(self, g):
        return [e for e in self.E if e[0] == "reorient" and e[1] == "A" and e[2] == g]

    def transits(self, g):
        """(giver edge A g -> B gb, receive edge B gb -> A ta) with ta != g."""
        return [(eA, eB) for eA in self.brecv(g) for eB in self.E
                if eB[0] == "handoff" and eB[1] == "B" and eB[2] == eA[4] and eB[4] != g]

    # ---- cached step calls ------------------------------------------------------------------------------------
    def call(self, kind, e, q, fn):
        k = (kind, K.ekey(e), qkey(q))
        if k in self.cache:
            self.calls[kind]["cached"] += 1
            return self.cache[k]
        if kind == "transit":
            mem_wait(self.log)
        t = time.perf_counter()
        r = fn()
        r["t_s"] = time.perf_counter() - t
        r = K.jsonable(r)
        self.calls[kind]["n"] += 1
        self.calls[kind]["s"] += r["t_s"]
        self.cache[k] = r
        with self.cache_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"k": list(k), "r": r}) + "\n")
        return r

    def do_turn(self, q, e):
        side = e[2].split(":n")[1][:2]
        Cm = self.Cm

        def fn():
            r = Cm.turn_x(q, e[2], e[3]) if side == "+x" else Cm.turn_y(q, side, e[2], e[3])
            tc = r.get("turn_check") or {}
            return {"ok": r["chosen"] is not None, "fail": r["fail"], "side": side,
                    "sweep_min_m": min(tc["sweep_min_clear_m"].values()) if tc else None,
                    "path_score_m": (r["chosen"] or {}).get("score_m")}
        return self.call("turn", e, q, fn)

    def do_brecv(self, q, e):
        Cm = self.Cm

        def fn():
            r = Cm.b_receive(q, e[4])
            lm = r.get("line_min")
            return {"ok": bool(r["ok"]), "fail": r["fail"],
                    "line_min_m": None if not lm else min(min(v.values()) for v in lm.values())}
        return self.call("b_receive", e, q, fn)

    def do_carry(self, q, e):
        Cm, Qc = self.Cm, self.Q[e]

        def pack(r):
            alts = r.pop("alts", [])
            return {"ok": r["chosen"] is not None, "fail": r["fail"],
                    "alts": [{"q": a["q_end"], "clear_m": a["clear_m"], "sense": a["sense"],
                              "max_step_rad": a["max_step_rad"]} for a in alts]}

        def fn():
            gate_ok, resid, Rt = K.end_gate(Cm, q, e[3], Qc)
            out = pack(Cm.carry(np.asarray(q, float), e[2], e[3], Qc))
            out["gate_ok"], out["gate_residual"] = gate_ok, resid
            if out["fail"] == "carry does not end at the plan's grasp":
                _, Rq = TT.fk(Cm.mA, Cm.dA, np.asarray(q, float))
                Qc2 = Rt @ Rq.T                                  # residual absorbed (~1e-6 rad); compiler's own carry
                out["relaxed"] = pack(Cm.carry(np.asarray(q, float), e[2], e[3], Qc2))
                out["relaxed"]["qc_change_rad"] = float(np.linalg.norm(
                    K.PC.Rotation.from_matrix(Qc2 @ Qc.T).as_rotvec()))
            else:
                out["relaxed"] = {"ok": out["ok"], "fail": out["fail"], "alts": out["alts"], "same_as_strict": True}
            return out
        return self.call("carry", e, q, fn)

    def do_transit(self, q, eB):
        Cm = self.Cm

        def fn():
            r = Cm.transit(np.asarray(q, float), eB[4], eB[2])
            alts = r.pop("alts", [])
            return {"ok": r["chosen"] is not None, "fail": r["fail"], "n_candidates": r.get("n_candidates"),
                    "alts": [{"q": a["q_grasp"], "near": bool(a.get("near", False)), "score_m": a["score_m"],
                              "path": a["path"], "gid": a["gid"]} for a in alts],
                    "top5": r.get("top5")}
        return self.call("transit", eB, q, fn)

    # ---- graph ------------------------------------------------------------------------------------------------
    def seed_history(self):
        hist = K.load_history(self.Cm)
        post = defaultdict(list)
        for tag, ver, r, q0, g0 in hist:
            for i, st, op, q, g in K.walk(r, q0, g0):
                if g is not None:
                    post[g].append((q, f"{tag}#{i}"))
        n = 0
        for g in K.A_GIDS:
            for rep in PC.distinct(post[g]):
                c, new = self.C.add(g, rep["q"], origin="history", n_hist=rep["n"], src=rep["src"][:2],
                                    dev=0, depth=0)
                if not new:
                    c["n_hist"] += rep["n"]
                n += 1
        return {g: {"postures": len(post[g]), "classes": len(self.C.by_gid[g])} for g in K.A_GIDS}, len(hist)

    def expand(self, c):
        q, g = c["q"], c["gid"]
        node = {"steps": {}, "transit": {}}
        new = []
        for e in self.turns(g):
            node["steps"][K.ekey(e)] = self.do_turn(q, e)
        for e in self.brecv(g):
            node["steps"][K.ekey(e)] = self.do_brecv(q, e)
        for e in self.carries(g):
            r = self.do_carry(q, e)
            r = {**r, "relaxed": dict(r["relaxed"])}
            for lab, rr in (("strict", r), ("relaxed", r["relaxed"])):
                cl = []
                for n, a in enumerate(rr["alts"]):
                    c2, isnew = self.C.add(e[3], a["q"], origin="closure", n_hist=0, src=[f"{c['id']}:{K.ekey(e)}:{lab}#{n}"],
                                           dev=c["dev"] + (n > 0) + (lab == "relaxed" and not r["ok"]), depth=c["depth"] + 1)
                    cl.append(c2["id"])
                    if isnew:
                        new.append(c2)
                rr["alt_cls"] = cl
            node["steps"][K.ekey(e)] = r
        for eA, eB in self.transits(g):
            if not node["steps"][K.ekey(eA)]["ok"]:
                continue
            r = dict(self.do_transit(q, eB))
            cl = []
            for n, a in enumerate(r["alts"]):
                c2, isnew = self.C.add(eB[4], a["q"], origin="closure", n_hist=0, src=[f"{c['id']}:{K.ekey(eB)}#{n}"],
                                       dev=c["dev"] + (n > 0), depth=c["depth"] + 1)
                cl.append(c2["id"])
                if isnew:
                    new.append(c2)
            r["alt_cls"] = cl
            node["transit"][K.ekey(eB)] = r
        self.nodes[c["id"]] = node
        c["expanded"] = True
        return new

    def save(self, meta):
        cls = {g: [{k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in c.items()} for c in cs]
               for g, cs in self.C.by_gid.items()}
        out = {"meta": meta, "edges": [list(map(str, e)) for e in self.E],
               "allowed": [list(map(str, e)) for e in sorted(self.allowed, key=str)],
               "ranks": [list(map(str, e)) for e in self.ranks], "classes": cls, "nodes": self.nodes,
               "calls": dict(self.calls)}
        tmp = self.out_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(K.jsonable(out)), encoding="utf-8")
        os.replace(tmp, self.out_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=None)
    ap.add_argument("--budget-s", type=float, default=10800.0)
    ap.add_argument("--max-dev", type=int, default=99)
    ap.add_argument("--harvest-only", action="store_true")
    a = ap.parse_args()
    t0 = time.perf_counter()
    logf = Path(a.out).with_suffix(".log")

    def log(*x):
        s = f"[{time.perf_counter() - t0:8.0f} s] " + " ".join(map(str, x))
        print(s, flush=True)

    cache = a.cache or str(Path(a.out).parent / "step_cache.jsonl")
    B = Builder(a.out, cache, log)
    log("init; cached step results:", len(B.cache), "edges:", len(B.E))
    seeded, nhist = B.seed_history()
    log("history plans", nhist, "seeded", json.dumps(seeded))
    meta = {"note": "D37 branch graph; kinematics only; no mj_step; single Compiler step calls; UNSCORED",
            "argv": sys.argv, "branch_tol_rad": K.BRANCH_TOL, "history_plans": nhist, "seeded": seeded,
            "budget_s": a.budget_s, "max_dev": a.max_dev, "omp_num_threads": os.environ.get("OMP_NUM_THREADS")}
    if a.harvest_only:
        for g, cs in B.C.by_gid.items():
            log(g, [(c["id"], c["n_hist"]) for c in cs])
        log("VmHWM", K.vm_hwm_mb())
        return
    heap, seq = [], 0
    for c in B.C.all():
        heapq.heappush(heap, (c["dev"], c["depth"], -c["n_hist"], seq, c["id"]))
        seq += 1
    expanded, stopped = 0, None
    while heap:
        dev, depth, _, _, cid = heapq.heappop(heap)
        c = B.C.get(cid)
        if c.get("expanded"):
            continue
        if dev > a.max_dev:
            continue
        if time.perf_counter() - t0 > a.budget_s:
            stopped = "budget"
            break
        tn = time.perf_counter()
        new = B.expand(c)
        expanded += 1
        for c2 in new:
            heapq.heappush(heap, (c2["dev"], c2["depth"], 0, seq, c2["id"]))
            seq += 1
        meta.update({"expanded": expanded, "runtime_s": time.perf_counter() - t0, "vm_hwm_mb": K.vm_hwm_mb(),
                     "stopped": stopped, "frontier": len({x[4] for x in heap if not B.C.get(x[4]).get("expanded")})})
        B.save(meta)
        n_tr = len(B.nodes[cid]["transit"])
        log(f"expanded {cid} dev {dev} depth {depth} n_hist {c['n_hist']} transits {n_tr} new {[x['id'] for x in new]} "
            f"{time.perf_counter() - tn:.0f} s; classes {len(B.C.all())} frontier {meta['frontier']} "
            f"VmHWM {meta['vm_hwm_mb']:.0f} MB MemAvail {mem_available_gb():.1f} GB")
    meta.update({"expanded": expanded, "runtime_s": time.perf_counter() - t0, "vm_hwm_mb": K.vm_hwm_mb(),
                 "stopped": stopped or "closed",
                 "unexpanded": sorted(c["id"] for c in B.C.all() if not c.get("expanded"))})
    B.save(meta)
    log("DONE", meta["stopped"], "expanded", expanded, "classes", len(B.C.all()), "unexpanded", len(meta["unexpanded"]),
        "VmHWM", meta["vm_hwm_mb"], "MB")


if __name__ == "__main__":
    main()
