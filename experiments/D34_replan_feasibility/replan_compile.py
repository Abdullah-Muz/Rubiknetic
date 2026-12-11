"""D34 step 3 (UNSCORED; static kinematics only; no mj_step, no simulation): compile a replan that starts at a
mid-tour op boundary of a committed D28 compiled plan, from the A posture the compiler had reached there.

D28 compile.py's Compiler.compile() always starts A at the G2 posture (compile.py: qA = self.sol["A"]["q"]). This
script does not change D28: MidCompiler (below) subclasses Compiler and calls its own depth-first search (_dfs) with
the boundary's (qA, nomA) instead. Everything else (transits, carries, turn sweeps, B receive lines, thresholds,
branch search, MAX_EXPANSIONS) is D28's code, unchanged.

Cases:
  nom  replan the plan's remaining moves from boundary k (regression: the planner steps and compiled ops should equal
       the original plan's ops k.. if the original search did not backtrack past k);
  CF1 / CF2  the G5 camera-fault states at a turn boundary (see replan_planner.py), solver "tight" solution
       (target = remaining + 1, 10 s), planned from the boundary's graph state and compiled from its A posture.
A single compile is aborted after --timeout seconds (SIGALRM). VmHWM is read from /proc/self/status.

Usage (WSL, repo root): python experiments/D34_replan_feasibility/replan_compile.py --plan P --k K --case nom|CF1|CF2
                        --out OUT.json [--timeout 1200]
"""
from __future__ import annotations

import argparse
import json
import platform
import signal
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as CM  # noqa: E402
from common import GR, PL, FP  # noqa: E402,F401
import compile as CP  # noqa: E402  (D28 compile.py, read-only)
import compile_batch as CB  # noqa: E402  (D28, read-only: _min_pose only)

from rubiknetic.cube_logic.cubie import SOLVED  # noqa: E402
from rubiknetic.cube_logic.geometric import GeometricCube  # noqa: E402
from rubiknetic.cube_logic.notation import Move, invert, parse, to_string  # noqa: E402
from rubiknetic.cube_solve.solver import solve, tables  # noqa: E402


class Timeout(Exception):
    pass


class MidCompiler(CP.Compiler):
    def compile_from(self, steps, qA, nomA):
        """As Compiler.compile, but A starts at qA with nominal pose nomA (a mid-tour boundary)."""
        self._memo, self._deep, self._nodes = set(), None, 0
        res = self._dfs(steps, 0, np.array(qA, float), nomA, [])
        if res is None:
            i, ops, fail = self._deep
            res = {"ops": ops, "fail": fail}
        res["search"] = {"expansions": self._nodes, "dead_ends": len(self._memo)}
        return res


def op_arrays(o):
    """The joint arrays an op commits the executor to (for the regression comparison)."""
    c = o["plan"].get("chosen") or {}
    out = {}
    for key in ("waypoints", "q_grasp", "q_end"):
        if key in c:
            out[key] = np.array(c[key], float)
    return out


def compare_ops(new, old):
    rows, worst = [], 0.0
    for a, b in zip(new, old):
        r = {"op": a["op"], "op_old": b["op"], "same_kind": a["op"] == b["op"]}
        A, Bv = op_arrays(a), op_arrays(b)
        for key in set(A) | set(Bv):
            if key in A and key in Bv and A[key].shape == Bv[key].shape:
                d = float(np.max(np.abs(A[key] - Bv[key])))
                r[f"max_dq_{key}"] = d
                worst = max(worst, d)
            else:
                r[f"max_dq_{key}"] = "shape/presence differs"
                worst = float("inf")
        if a["op"] == "b_receive":
            r["line_min_equal"] = a["plan"].get("line_min") == b["plan"].get("line_min")
        rows.append(r)
    return rows, worst


def carry_precondition_sensitivity(C, q, gid, eps_list=(1e-4, 5e-4, 1e-3, 2e-3, 5e-3), n=200, seed=34):
    """compile.py carry(): A's FK rotation must equal the plan's grasp rotation within atol 1e-3 (or its roll).
    Fraction of random joint offsets (uniform, max-norm eps) that still pass, from posture q."""
    rng = np.random.default_rng(seed)
    R0 = C.grasps[gid]["R"]
    out = {}
    for eps in eps_list:
        ok = 0
        for _ in range(n):
            _, Rq = CP.TT.fk(C.mA, C.dA, q + rng.uniform(-eps, eps, 7))
            ok += bool(np.allclose(Rq, R0, atol=1e-3) or np.allclose(Rq, R0 @ CP.LY.ROLL180, atol=1e-3))
        out[str(eps)] = ok / n
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--case", choices=("nom", "CF1", "CF2"), required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=int, default=1200)
    a = ap.parse_args()
    T0 = time.perf_counter()
    rec = {"meta": {"plan": a.plan, "k": a.k, "case": a.case, "timeout_s": a.timeout,
                    "note": "D34 step 3; static kinematics only; no mj_step; UNSCORED",
                    "python": platform.python_version(), "numpy": np.__version__, "machine": platform.platform()}}
    d = CM.load_plan(CM.REPO / a.plan)
    moves, steps, ops, k = parse(d["meta"]["moves"]), d["steps"], d["ops"], a.k
    B, G, start = PL.load("coax")
    allowed, _, RUN, _ = FP.allowed_p184()
    states = CM.replay(B, G, start, steps)
    s_k = states[k]
    j = sum(st["kind"] == "turn" for st in steps[:k])
    suffix = moves[j:]
    rec["boundary"] = {"after": steps[k - 1]["kind"], "holder": CM.holder_after(steps, k), "turns_done": j,
                       "state": GR.state_text(B, G, s_k), "orig_next_op": ops[k]["op"],
                       "remaining_planned": to_string(suffix)}
    # ---- moves to plan -------------------------------------------------------------------------------------------
    t = time.perf_counter()
    tables()
    rec["solver_tables_s"] = round(time.perf_counter() - t, 3)
    if a.case == "nom":
        mv, rec["solver"] = suffix, None
    else:
        assert steps[k - 1]["kind"] == "turn", "CF cases are at turn boundaries"
        m = moves[j - 1]
        c0 = SOLVED.apply_all(invert(moves)).apply_all(moves[:j - 1])
        g0 = GeometricCube().apply_all(invert(moves)).apply_all(moves[:j - 1])
        if a.case == "CF2":
            assert m.quarter_turns in (1, 3)
            c0, g0 = c0.apply(Move(m.face, 2)), g0.apply(Move(m.face, 2))
        r = solve(c0, max_length=30, target_length=len(suffix) + 1, timeout_s=10.0)
        assert r.status == "solved" and c0.apply_all(r.moves).is_solved() and g0.apply_all(r.moves).is_solved()
        mv = r.moves
        rec["solver"] = {"moves": to_string(mv), "len": r.length, "solve_s": round(r.elapsed_s, 3),
                         "timed_out": r.timed_out, "fault_turn": str(m)}
    t = time.perf_counter()
    p = PL.plan(B, G, s_k, mv, allowed=allowed)
    rec["planner_s"] = round(time.perf_counter() - t, 4)
    if p is None:
        rec.update({"plan": None, "fail": {"kind": "graph"}})
        Path(a.out).write_text(json.dumps(rec, indent=1, default=float), encoding="utf-8")
        print("NO PLAN")
        return
    rec.update({"moves": to_string(mv), "plan_cost": p["cost"], "steps": p["steps"],
                "unrun_edges": [list(map(str, st["edge"])) for st in p["steps"] if st["edge"] not in RUN]})
    if a.case == "nom":
        rec["steps_equal_orig_suffix"] = [tuple(CM.edge_tuple(x["edge"])) for x in p["steps"]] == \
                                         [tuple(CM.edge_tuple(x["edge"])) for x in steps[k:]]
    # ---- compile from the boundary posture ---------------------------------------------------------------------
    t = time.perf_counter()
    C = MidCompiler()
    rec["compiler_init_s"] = round(time.perf_counter() - t, 2)
    qA, nomA = CM.a_posture_at(ops, k, C.sol["A"]["q"])
    rec["qA"], rec["nomA"] = qA.tolist(), nomA
    chk = {}                                       # posture reconstruction vs what the original op k recorded
    pk = ops[k]["plan"]
    if "qA_start" in pk:
        chk["qA_start"] = float(np.max(np.abs(np.array(pk["qA_start"]) - qA)))
    if "qA" in pk:
        chk["qA"] = float(np.max(np.abs(np.array(pk["qA"]) - qA)))
    rec["posture_check_vs_orig_op_k"] = chk
    if rec["boundary"]["holder"] == "A":
        gidA = B["lut"][s_k[2]][s_k[1]]
        rec["carry_precondition_pass_fraction"] = {"gid": gidA, **carry_precondition_sensitivity(C, qA, gidA)}

    def alarm(*_):
        raise Timeout()
    signal.signal(signal.SIGALRM, alarm)
    signal.alarm(a.timeout)
    t = time.perf_counter()
    try:
        res = C.compile_from(p["steps"], qA, nomA)
        rec["timed_out"] = False
    except Timeout:
        res = {"ops": [], "fail": {"kind": "timeout", "why": f"compile > {a.timeout} s"}}
        rec["timed_out"] = True
    finally:
        signal.alarm(0)
    rec["compile_s"] = round(time.perf_counter() - t, 1)
    rec.update({"ops": res["ops"], "fail": res["fail"], "search": res.get("search"), "n_ops": len(res["ops"]),
                "op_kinds": dict(Counter(o["op"] for o in res["ops"])),
                "branches": [o["plan"].get("branch") for o in res["ops"] if "branch" in o["plan"]]})
    if res["fail"] is None and res["ops"]:
        rec["min_pose_clear_m"] = CB._min_pose(res["ops"])
    if a.case == "nom" and res["ops"]:
        rows, worst = compare_ops(res["ops"], ops[k:])
        rec["regression_vs_orig_ops"] = {"rows": rows, "max_dq": worst, "n_compared": len(rows)}
    rec["VmHWM_kB"] = CM.vmhwm_kb()
    rec["total_s"] = round(time.perf_counter() - T0, 1)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rec, indent=1, default=float), encoding="utf-8")
    print("CASE", a.case, a.plan, "k", k, "moves", rec["moves"], "cost", p["cost"], "ops", rec["n_ops"],
          "fail", rec["fail"], "compile_s", rec["compile_s"], "VmHWM_MB", round((rec["VmHWM_kB"] or 0) / 1024, 1),
          "regression_max_dq", rec.get("regression_vs_orig_ops", {}).get("max_dq"), flush=True)


if __name__ == "__main__":
    main()
