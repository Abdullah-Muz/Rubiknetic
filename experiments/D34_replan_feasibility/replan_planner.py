"""D34 step 2 (UNSCORED; offline; planner only: no MuJoCo, no compile, no simulation): can the D28 planner replan
from a mid-tour grasp state, and what does that cost against replanning from the G2 start?

Part A (compiled G4-type plans). Plans: the 6 committed pilot_d10 plans (allowed = P-184 (1) set) and the first 4
committed batch plans (seq 178001+) whose every edge is in that set. For every op boundary k (1..n-1):
  graph state s_k   = replay of the plan's steps from the G2 start over D22's graph (common.replay; checked);
  logical state     = cube_logic only (common.logical_states: the six moves are treated as a SOLUTION, ASSUMPTION);
  NOM               = planner.plan(s_k, remaining moves, allowed): must cost exactly the original plan's suffix
                      (optimal substructure; a check of planning from a mid state);
  at turn boundaries, two G5 camera-fault states (G5 draft §9.2): CF1 the last turn did not happen; CF2 a quarter
  turn was executed as a half turn. For each: solver.solve on that state ("tight": target = remaining + 1, 10 s;
  "t20": D30 setting target 20, 30 s); every solution checked with CubieCube and GeometricCube; planner.plan of the
  tight solution from s_k (mid) and from the G2 start (canon); the cheapest way back to the G2 start (return);
  and the explicit correction (undo/redo the faulty turn, then the remaining moves) planned from s_k.
Part B (G6 scale; planner tours only, never compiled): D30 dev scrambles 610000-610009 (recorded t20 solutions,
no new draws); full tour planned from the G2 start; after turns 5, 10 and 15 the same NOM / CF (CF2 if the turn is a
quarter turn, else CF1) analysis.
Every planner.plan cost is cross-checked against D30 fastplan run from the same start (common.FastFrom).

Usage (WSL, repo root): python experiments/D34_replan_feasibility/replan_planner.py OUT.json
"""
from __future__ import annotations

import json
import platform
import resource
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as CM  # noqa: E402
from common import GR, PL, FP  # noqa: E402,F401

from rubiknetic.cube_logic.cubie import SOLVED  # noqa: E402
from rubiknetic.cube_logic.geometric import GeometricCube  # noqa: E402
from rubiknetic.cube_logic.notation import Move, invert, parse, to_string  # noqa: E402
from rubiknetic.cube_solve.solver import solve, tables  # noqa: E402

PILOT = sorted((CM.D28 / "results" / "compiled" / "pilot_d10").glob("seq_*.json"))
BATCH = sorted((CM.D28 / "results" / "compiled" / "batch").glob("seq_*.json"))
D30_DEV = CM.REPO / "experiments" / "D30_g6_edge_value" / "results" / "pools_dev_610000.json"


def timed(f, *a, **k):
    t = time.perf_counter()
    r = f(*a, **k)
    return r, time.perf_counter() - t


class Ctx:
    def __init__(self):
        self.B, self.G, self.start = PL.load("coax")
        self.allowed, _, self.run, _ = FP.allowed_p184()
        self.F = CM.FastFrom("coax")
        self.mismatch = []

    def plan(self, s, moves):
        p, dt = timed(PL.plan, self.B, self.G, s, moves, allowed=self.allowed)
        fc, dtf = timed(self.F.cost_from, s, moves, self.allowed)
        pc = None if p is None else tuple(p["cost"])
        if pc != (None if fc is None else tuple(fc)):
            self.mismatch.append({"start": str(s), "moves": to_string(moves), "plan": pc, "fast": fc})
        return {"cost": pc, "plan_s": round(dt, 4), "fast_s": round(dtf, 5),
                "new_edges": None if p is None else sorted({str(st["edge"]) for st in p["steps"]
                                                            if tuple(st["edge"]) not in self.run})}


def solve_checked(c, g, target, timeout):
    r = solve(c, max_length=30, target_length=target, timeout_s=timeout)
    if r.status != "solved":
        return {"status": r.status, "solve_s": round(r.elapsed_s, 3), "moves": None}
    assert c.apply_all(r.moves).is_solved() and g.apply_all(r.moves).is_solved()
    return {"status": "solved", "moves": to_string(r.moves), "len": r.length, "solve_s": round(r.elapsed_s, 3),
            "timed_out": r.timed_out, "reason": r.reason}


def cost_h(c, n):
    return None if c is None else round(FP.wall_h(c, n), 4)


def fault_case(X, s_k, base_moves, j, fault):
    """base_moves: the planned move list; j: turns done incl. the faulty one. Returns the CF record."""
    m = base_moves[j - 1]
    suffix = base_moves[j:]
    c0 = SOLVED.apply_all(invert(base_moves)).apply_all(base_moves[:j - 1])
    g0 = GeometricCube().apply_all(invert(base_moves)).apply_all(base_moves[:j - 1])
    if fault == "CF1":                                   # the turn did not happen
        cx, gx, fix = c0, g0, [m] + suffix
    else:                                                # CF2: quarter turn executed as a half turn
        assert m.quarter_turns in (1, 3)
        cx, gx = c0.apply(Move(m.face, 2)), g0.apply(Move(m.face, 2))
        fix = [Move(m.face, (m.quarter_turns - 2) % 4)] + suffix
    assert cx.apply_all(fix).is_solved()
    tight = solve_checked(cx, gx, len(fix), 10.0)
    t20 = solve_checked(cx, gx, 20, 30.0)
    rec = {"fault": fault, "turn": str(m), "remaining_planned": len(suffix), "explicit_fix": to_string(fix),
           "solve_tight": tight, "solve_t20": t20, "fix_mid": X.plan(s_k, fix)}
    if tight["moves"] is not None:
        mv = parse(tight["moves"])
        rec["tight_mid"] = X.plan(s_k, mv)
        rec["tight_canon"] = X.plan(X.start, mv)
        rec["tight_mid_h"] = cost_h(rec["tight_mid"]["cost"], len(mv))
        rec["tight_canon_h"] = cost_h(rec["tight_canon"]["cost"], len(mv))
    if t20["moves"] is not None:
        mv = parse(t20["moves"])
        rec["t20_mid"] = X.plan(s_k, mv)
    return rec


def part_a(X):
    plans = list(PILOT)
    for f in BATCH:
        if len(plans) >= 10:
            break
        if f.name == "seq_178000.json":
            continue
        d = CM.load_plan(f)
        if all(CM.edge_tuple(s["edge"]) in X.allowed for s in d["steps"]):
            plans.append(f)
    out = []
    for f in plans:
        d = CM.load_plan(f)
        moves = parse(d["meta"]["moves"])
        steps = d["steps"]
        states = CM.replay(X.B, X.G, X.start, steps)
        full = X.plan(X.start, moves)
        prec = {"plan": str(f.relative_to(CM.REPO)), "moves": d["meta"]["moves"], "allowed_tag": d["meta"]["allowed"],
                "plan_cost": d["plan_cost"], "replanned_full_cost": full["cost"], "n_ops": len(steps),
                "boundaries": []}
        nturn = 0
        for k in range(1, len(steps)):
            if steps[k - 1]["kind"] == "turn":
                nturn += 1
            j = nturn
            s_k = states[k]
            suffix = moves[j:]
            kinds = Counter(st["kind"] for st in steps[k:])
            orig = (kinds["handoff"], kinds["reorient"])
            nom = X.plan(s_k, suffix)
            b = {"k": k, "after": steps[k - 1]["kind"], "holder": CM.holder_after(steps, k), "turns_done": j,
                 "state": GR.state_text(X.B, X.G, s_k), "next_op": d["ops"][k]["op"],
                 "orig_suffix_cost": list(orig), "nom_mid": nom, "nom_equal": nom["cost"] == orig,
                 "return_to_start": X.F.return_cost(s_k, X.allowed)}
            if suffix:
                b["nom_canon"] = X.plan(X.start, suffix)
            if steps[k - 1]["kind"] == "turn":
                b["faults"] = [fault_case(X, s_k, moves, j, "CF1")]
                if moves[j - 1].quarter_turns in (1, 3):
                    b["faults"].append(fault_case(X, s_k, moves, j, "CF2"))
            prec["boundaries"].append(b)
        out.append(prec)
        print("A", f.name, d["meta"]["moves"], "boundaries", len(prec["boundaries"]),
              "nom_equal", sum(b["nom_equal"] for b in prec["boundaries"]), flush=True)
    return out


def part_b(X, n=10, at=(5, 10, 15)):
    rows = json.loads(D30_DEV.read_text(encoding="utf-8"))["rows"][:n]
    out = []
    for row in rows:
        moves = parse(row["t20"]["moves"])
        p, dt = timed(PL.plan, X.B, X.G, X.start, moves, allowed=X.allowed)
        steps = p["steps"]
        states = CM.replay(X.B, X.G, X.start, steps)
        rec = {"seed": row["seed"], "solution": row["t20"]["moves"], "len": len(moves), "cost": p["cost"],
               "plan_s": round(dt, 3), "cuts": []}
        nturn = 0
        for k in range(1, len(steps) + 1):
            if steps[k - 1]["kind"] != "turn":
                continue
            nturn += 1
            if nturn not in at:
                continue
            s_k, j = states[k], nturn
            suffix = moves[j:]
            kinds = Counter(st["kind"] for st in steps[k:])
            orig = (kinds["handoff"], kinds["reorient"])
            nom = X.plan(s_k, suffix)
            fault = "CF2" if moves[j - 1].quarter_turns in (1, 3) else "CF1"
            rec["cuts"].append({"k": k, "turns_done": j, "state": GR.state_text(X.B, X.G, s_k),
                                "orig_suffix_cost": list(orig), "nom_mid": nom, "nom_equal": nom["cost"] == orig,
                                "nom_canon": X.plan(X.start, suffix),
                                "return_to_start": X.F.return_cost(s_k, X.allowed),
                                "fault": fault_case(X, s_k, moves, j, fault)})
        out.append(rec)
        print("B", row["seed"], "len", len(moves), "cost", p["cost"], "cuts", len(rec["cuts"]), flush=True)
    return out


def summarise(vals):
    a = np.asarray([v for v in vals if v is not None], float)
    if not len(a):
        return None
    return {"n": int(len(a)), "mean": round(float(a.mean()), 4), "p50": round(float(np.median(a)), 4),
            "p95": round(float(np.percentile(a, 95)), 4), "max": round(float(a.max()), 4)}


def summary(A, B):
    bnds = [b for p in A for b in p["boundaries"]]
    fA = [fc for b in bnds for fc in b.get("faults", [])]
    fB = [c["fault"] for r in B for c in r["cuts"]]
    cuts = [c for r in B for c in r["cuts"]]

    def fsum(F, bset):
        ok_mid = [x for x in F if x.get("tight_mid", {}).get("cost") is not None]
        d_h = [(x["tight_canon"]["cost"][0] - x["tight_mid"]["cost"][0]) for x in ok_mid]
        ret = [b["return_to_start"] for b in bset]
        return {
            "n": len(F),
            "solver_tight_solved": sum(x["solve_tight"]["status"] == "solved" for x in F),
            "solver_tight_len_minus_fix": Counter(x["solve_tight"]["len"] - (x["remaining_planned"] + 1)
                                                  for x in F if x["solve_tight"]["status"] == "solved"),
            "solver_t20_len_minus_fix": Counter(x["solve_t20"]["len"] - (x["remaining_planned"] + 1)
                                                for x in F if x["solve_t20"]["status"] == "solved"),
            "solve_tight_s": summarise(x["solve_tight"]["solve_s"] for x in F),
            "solve_t20_s": summarise(x["solve_t20"]["solve_s"] for x in F),
            "plan_mid_ok": len(ok_mid),
            "plan_canon_ok": sum(x.get("tight_canon", {}).get("cost") is not None for x in F),
            "mid_handoffs": summarise(x["tight_mid"]["cost"][0] for x in ok_mid),
            "mid_reorients": summarise(x["tight_mid"]["cost"][1] for x in ok_mid),
            "canon_handoffs": summarise(x["tight_canon"]["cost"][0] for x in ok_mid),
            "canon_reorients": summarise(x["tight_canon"]["cost"][1] for x in ok_mid),
            "canon_minus_mid_handoffs": summarise(d_h),
            "mid_h_model": summarise(x["tight_mid_h"] for x in ok_mid),
            "canon_h_model": summarise(x["tight_canon_h"] for x in ok_mid),
            "return_to_start_handoffs": summarise(r[0] for r in ret if r is not None),
            "fix_mid_ok": sum(x["fix_mid"]["cost"] is not None for x in F),
            "tight_vs_fix_mid_cost": Counter("same" if x["tight_mid"]["cost"] == x["fix_mid"]["cost"] else
                                             ("tight cheaper" if x["fix_mid"]["cost"] is None
                                              or tuple(x["tight_mid"]["cost"]) < tuple(x["fix_mid"]["cost"])
                                              else "fix cheaper") for x in ok_mid),
            "plan_s_mid": summarise(x["tight_mid"]["plan_s"] for x in ok_mid),
            "fast_s_mid": summarise(x["tight_mid"]["fast_s"] for x in ok_mid),
            "plan_new_edges": sum(bool(x["tight_mid"]["new_edges"]) for x in ok_mid)}
    turnb = [b for b in bnds if "faults" in b]
    return {
        "A_plans": len(A), "A_boundaries": len(bnds),
        "A_boundaries_by_after_kind_holder": Counter(f"{b['after']}/{b['holder']}" for b in bnds),
        "A_nom_plannable": sum(b["nom_mid"]["cost"] is not None for b in bnds),
        "A_nom_equal_orig_suffix": sum(b["nom_equal"] for b in bnds),
        "A_nom_plan_s": summarise(b["nom_mid"]["plan_s"] for b in bnds),
        "A_return_to_start_handoffs": summarise(b["return_to_start"][0] for b in bnds if b["return_to_start"]),
        "A_faults": fsum(fA, turnb),
        "B_solves": len(B), "B_full_plan_s": summarise(r["plan_s"] for r in B),
        "B_cuts": len(cuts), "B_nom_plannable": sum(c["nom_mid"]["cost"] is not None for c in cuts),
        "B_nom_equal_orig_suffix": sum(c["nom_equal"] for c in cuts),
        "B_nom_plan_s": summarise(c["nom_mid"]["plan_s"] for c in cuts),
        "B_nom_canon_minus_mid_handoffs": summarise(c["nom_canon"]["cost"][0] - c["nom_mid"]["cost"][0]
                                                    for c in cuts if c["nom_canon"]["cost"] and c["nom_mid"]["cost"]),
        "B_faults": fsum(fB, cuts),
        "fastplan_mismatches": len(X_.mismatch)}


X_ = None


def main():
    global X_
    out_path = Path(sys.argv[1])
    t0 = time.time()
    _, tb = timed(tables)
    X_ = X = Ctx()
    A = part_a(X)
    B = part_b(X)
    S = summary(A, B)
    res = {"meta": {"note": "D34 step 2; offline; planner + solver only; no MuJoCo, no compile; UNSCORED",
                    "allowed": "P-184 (1): run edges + greedy ranks 1-4, 7, 8 (D30 fastplan.allowed_p184)",
                    "n_allowed": len(X.allowed), "solver_tables_build_s": round(tb, 2),
                    "runtime_s": round(time.time() - t0, 1),
                    "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
                    "python": platform.python_version(), "numpy": np.__version__, "machine": platform.platform()},
           "summary": S, "fastplan_mismatches": X.mismatch, "part_a": A, "part_b": B}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(res, indent=1, default=lambda o: o if not isinstance(o, tuple) else list(o)),
                        encoding="utf-8")
    print(json.dumps(S, indent=1, default=str))
    print("wrote", out_path, res["meta"]["runtime_s"], "s")


if __name__ == "__main__":
    main()
