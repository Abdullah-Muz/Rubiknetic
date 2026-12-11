"""D37 shared helpers (UNSCORED; offline; kinematics only).

Read-only imports: D28 `compile.py` (Compiler, BRANCH_TOL, _roll), D33 `precheck.py` (walk_plan, distinct, edge_t),
D30 `fastplan.py` (Fast, allowed_p184, wall_h). Nothing here writes outside experiments/D37_branch_graph/.
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
D30 = REPO / "experiments" / "D30_g6_edge_value"
D33 = REPO / "experiments" / "D33_edge_precheck"
D34 = REPO / "experiments" / "D34_replan_feasibility"
for p in (D33, D30, REPO / "src"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

import precheck as PC  # noqa: E402  (D33, read-only; puts D28 on sys.path and imports compile as CP)

CP = PC.CP
TT, LY = CP.TT, CP.LY
BRANCH_TOL = CP.BRANCH_TOL

SHORT = {"COAX-p97:n-x:y+y": "X", "COAX-p97:n+y:y+z": "P", "COAX-p97:n-y:y+z": "N", "COAX-p97:n+z:y-y": "Z"}
A_GIDS = list(SHORT)


def ekey(e):
    """Edge as a string key ('|'-joined)."""
    return "|".join(map(str, e))


def edge_sets():
    """allowed (P-184 (1), 18 edges), D30 pool_all ranks 1-4 (in order), run edges."""
    from fastplan import allowed_p184
    allowed, excluded, run, order = allowed_p184()
    rk = json.loads((D30 / "results" / "ranking_pool_all.json").read_text(encoding="utf-8"))["ranking"][:4]
    ranks = [PC.edge_t(e) for e in rk]
    return allowed, ranks, run


def jsonable(v):
    return PC.jsonable(v)


def vm_hwm_mb():
    return PC.vm_hwm_mb()


# ------------------------------------------------------------------------------------------ classes -------------
class Classes:
    """IK-branch classes per A grasp (plan gid): a posture joins the nearest class whose representative is within
    BRANCH_TOL (max |dq|, raw joints, so +-2 pi windings are distinct classes, as compile._branches)."""

    def __init__(self):
        self.by_gid = {g: [] for g in A_GIDS}

    def find(self, gid, q):
        q = np.asarray(q, float)
        best, bd = None, np.inf
        for c in self.by_gid[gid]:
            d = float(np.max(np.abs(c["q"] - q)))
            if d <= BRANCH_TOL and d < bd:
                best, bd = c, d
        return best

    def add(self, gid, q, **kw):
        c = self.find(gid, q)
        if c is not None:
            return c, False
        c = {"id": f"{SHORT[gid]}{len(self.by_gid[gid])}", "gid": gid, "q": np.asarray(q, float).copy(), **kw}
        self.by_gid[gid].append(c)
        return c, True

    def get(self, cid):
        for cs in self.by_gid.values():
            for c in cs:
                if c["id"] == cid:
                    return c
        raise KeyError(cid)

    def all(self):
        return [c for cs in self.by_gid.values() for c in cs]


# ----------------------------------------------------------------------------------- residual gate -------------
def at_grasp(Cm, q, gid):
    """compile.carry's first check (atol 1e-3)."""
    _, Rq = TT.fk(Cm.mA, Cm.dA, np.asarray(q, float))
    R0 = Cm.grasps[gid]["R"]
    return bool(np.allclose(Rq, R0, atol=1e-3) or np.allclose(Rq, R0 @ LY.ROLL180, atol=1e-3))


def end_gate(Cm, q, gid_to, Qc):
    """compile.carry's end-grasp test (np.allclose, atol 1e-6) evaluated at posture q, and the residual (max abs
    entry difference to the nearest target rotation). Returns (ok, residual, R_target)."""
    _, Rq = TT.fk(Cm.mA, Cm.dA, np.asarray(q, float))
    R_end = Qc @ Rq
    ok, best, Rt = False, np.inf, None
    for k in (gid_to, CP._roll(gid_to)):
        for R in (Cm.grasps[k]["R"], Cm.grasps[k]["R"] @ LY.ROLL180):
            if np.allclose(R, R_end, atol=1e-6):
                ok = True
            d = float(np.max(np.abs(R - R_end)))
            if d < best:
                best, Rt = d, R
    return ok, best, Rt


def grasp_residual(Cm, q, gid):
    """max abs entry difference between FK(q) and the grasp rotation (or its 180-deg roll)."""
    _, Rq = TT.fk(Cm.mA, Cm.dA, np.asarray(q, float))
    out = np.inf
    for k in (gid, CP._roll(gid)):
        for R in (Cm.grasps[k]["R"], Cm.grasps[k]["R"] @ LY.ROLL180):
            out = min(out, float(np.max(np.abs(R - Rq))))
    return out


def gid_of_posture(Cm, q):
    for g in A_GIDS:
        if at_grasp(Cm, q, g):
            return g
    return None


# ----------------------------------------------------------------------------------- history -------------------
def history_files():
    """Every committed compiled plan: D28 results/compiled (batch, batch_greedy, batch_dfs_nowrap_partial, dev,
    pilot_d10, d22_tour) and D34 mid-tour compiles. Version tag = which compiler produced it."""
    out = []
    for sub, ver in (("batch", "dfs_unwound"), ("batch_greedy", "greedy"), ("batch_dfs_nowrap_partial", "dfs_nowrap"),
                     ("dev", "dfs_unwound"), ("pilot_d10", "dfs_unwound")):
        for f in sorted(glob.glob(str(D28 / "results" / "compiled" / sub / "*.json"))):
            out.append((f, ver, "g2"))
    out.append((str(D28 / "results" / "compiled" / "d22_tour.json"), "d22_regression", "g2"))
    for f in sorted(glob.glob(str(D34 / "results" / "compile_*.json"))):
        out.append((f, "dfs_unwound", "mid"))
    return out


def walk(r, qA0, gid0):
    """As D33 precheck.walk_plan, with a given start: yields (index, step, op, A posture and A grasp BEFORE the op).
    The failing op (if any) is yielded last."""
    qA, gidA = np.array(qA0, float), gid0
    for i, (st, op) in enumerate(zip(r.get("steps", []), r.get("ops", []))):
        pl = op["plan"]
        yield i, st, op, qA.copy(), gidA
        if op["op"] == "a_receive":
            if not pl.get("chosen"):
                return
            qA, gidA = np.array(pl["chosen"]["q_grasp"]), op["A_gid"]
        elif op["op"] == "carry":
            if not pl.get("chosen"):
                return
            qA, gidA = np.array(pl["chosen"]["q_end"]), op["A_gid"]
        elif op["op"] == "turn" and not pl.get("chosen"):
            return
        elif op["op"] == "b_receive" and not pl.get("ok"):
            return


def load_history(Cm):
    """[(file tag, version, record, qA0, gid0)] for every committed compiled plan."""
    qG2 = np.array(Cm.sol["A"]["q"])
    out = []
    for f, ver, start in history_files():
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        if not r.get("steps"):
            continue
        tag = str(Path(f).relative_to(REPO))
        if start == "g2":
            q0, g0 = qG2, "COAX-p97:n-x:y+y"
        else:
            q0 = np.array(r["qA"], float)
            g0 = gid_of_posture(Cm, q0)
        out.append((tag, ver, r, q0, g0))
    return out


def op_obs(tag, ver, i, st, op, q, gid):
    """One recorded step outcome (the compiler's own result at the exact posture)."""
    pl = op["plan"]
    e = PC.edge_t(st["edge"])
    o = {"src": f"{tag}#{i}", "ver": ver, "i": i, "kind": op["op"], "edge": list(map(str, e)), "gid": gid,
         "q": np.asarray(q).tolist()}
    if op["op"] in ("a_receive", "carry"):
        ch = pl.get("chosen")
        o["ok"] = ch is not None
        o["fail"] = pl.get("fail")
        o["branch"] = pl.get("branch", 0)
        o["n_branches"] = pl.get("n_branches")
        if ch is not None:
            o["q_end"] = ch["q_grasp"] if op["op"] == "a_receive" else ch["q_end"]
            o["near"] = bool(ch.get("near", False))
    elif op["op"] == "b_receive":
        o["ok"] = bool(pl.get("ok"))
        o["fail"] = pl.get("fail")
    else:
        o["ok"] = pl.get("chosen") is not None
        o["fail"] = pl.get("fail")
    return o
