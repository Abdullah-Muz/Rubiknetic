"""D49: c1-only planning study (G4 scope option B, "narrow G4 to one-layer c1 grips": what G6 would need).
UNSCORED; offline and symbolic only: no MuJoCo, no compile, no rendering.

Question: if G4 (and so G6) used the c1 hold only, can every face turn still be planned, and what happens to ops and
handoffs per solve? Method:
  1. Static audit (``FACT``, code read): where the hold enters. The D28 planner (``planner.plan``) and its allowed set
     are inspected for any hold parameter or hold-dependent edge; the hold depths are read from D26 ``handoff.py``
     (``HOLDS``) and ``transit.py`` (``DEPTHS``); the compiler's use of both depths is counted in D28 ``compile.py``
     (text only; it imports MuJoCo, so it is not imported); the G6 hold rule is read from ``g6_runner.py``.
  2. Planner-level restriction (``c1_only_allowed``): remove every allowed edge whose key depends on the hold
     (mentions a hold depth or the straddle hold). A second ``g6_pipeline.Planner`` is given the restricted set.
  3. Replanning on the D49 development draws of the cost-aware study (880100-880419, inside 880000-880999 only): the
     first and the cost-chosen solution of every scramble with both planners, and every candidate of every pool with
     the current planner, compared with the op counts the study recorded.
Output: ``results/c1_only_planning_2026-12-20.json``; report ``C1_ONLY_PLANNING_STUDY.md``; tests
``test_d49_c1_only_planning.py``.

Run (WSL, worktree root): PYTHONPATH=src OMP_NUM_THREADS=1 python -B experiments/D49_g6_offline/c1_only_planning.py
    [--out FILE] [--no-pool]
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cost_choice as CC  # noqa: E402
import d49_readonly as RO  # noqa: E402
import g6_pipeline as PIPE  # noqa: E402

COST_STUDY = HERE / "results" / "cost_aware_solve_study_2026-12-20.json"
OUT_DEFAULT = HERE / "results" / "c1_only_planning_2026-12-20.json"
HANDOFF_PY = RO.REPO / "experiments" / "D26_handoff_pilot" / "handoff.py"
TRANSIT_PY = RO.REPO / "experiments" / "D26_handoff_pilot" / "transit.py"
COMPILE_PY = RO.REPO / "experiments" / "D28_g4_planner" / "compile.py"
RUNNER_PY = HERE / "g6_runner.py"
DRAW_RANGE = CC.STUDY_DRAW_RANGE                    # (880000, 880999): D49 symbolic development draws only
HOLD_WORDS = ("straddle", "two_layer", "depth", "insertion")
STAGES = ("L8", "L10", "L12", "uniform")
COUNT_KEYS = ("ops_incl_t0", "handoffs", "reorients")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------------ static audit
def _assigned_literal(path: Path, name: str):
    """Value of a top-level ``NAME = <literal>`` in a source file (read as text, never imported)."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(f"{name} not assigned in {path.name}")


def hold_sources() -> dict:
    """Where the hold enters (FACT, source text): B's insertion depth per hold, the compiler's depth loops, the G6 rule."""
    comp = COMPILE_PY.read_text(encoding="utf-8")
    head = comp.split('"""', 2)[1]
    return {"handoff_HOLDS_m": _assigned_literal(HANDOFF_PY, "HOLDS"),
            "transit_DEPTHS_m": _assigned_literal(TRANSIT_PY, "DEPTHS"),
            "compile_TT_DEPTHS_uses": comp.count("TT.DEPTHS"),
            "compile_header_both_depths": ["both B hold depths" in head, "both depths" in head],
            "g6_HOLD_BY_SEED_PARITY": list(_assigned_literal(RUNNER_PY, "HOLD_BY_SEED_PARITY"))}


def planner_audit(planner) -> dict:
    """Does the planner know about holds? Signature, state, edge keys, which arm holds during turns."""
    sig = list(inspect.signature(planner.PL.plan).parameters)
    init = list(inspect.signature(PIPE.Planner.__init__).parameters)[1:]
    kinds: dict[str, int] = {}
    elem_types = set()
    for e in planner.allowed:
        kinds[e[0]] = kinds.get(e[0], 0) + 1
        elem_types |= {type(x).__name__ for x in e[1:]}
    turn_holders = sorted({k[0] for k in planner.B["turn"]})
    turn_edges = [e for e in planner.allowed if e[0] == "turn"]
    return {"plan_parameters": sig, "planner_init_parameters": init,
            "hold_word_in_signatures": any(w in p for p in sig + init for w in HOLD_WORDS + ("hold",)),
            "state": "(holding arm, grasp in the cube frame, cube orientation)",
            "allowed_edges": len(planner.allowed), "allowed_by_kind": dict(sorted(kinds.items())),
            "edge_element_types": sorted(elem_types),
            "arm_tips": dict(planner.B["holds"]),
            "turn_holders_in_graph": turn_holders,
            "allowed_turn_hold_grasps_p97": all(str(e[1]).startswith("COAX-p97") for e in turn_edges),
            "allowed_turn_turner_grasps_c1_pads": all(str(e[2]).startswith("COAX-c1") for e in turn_edges)}


def hold_dependent_edges(allowed) -> set:
    """Edges whose key depends on the hold: an element naming the straddle hold or a depth, or a depth value. The pad
    family 'COAX-c1' (B's C1 pads) is a tooling name, not the c1 hold, and does not count."""
    depths = set(_assigned_literal(TRANSIT_PY, "DEPTHS").values())
    out = set()
    for e in allowed:
        for x in e:
            if isinstance(x, float) and x in depths:
                out.add(e)
            if isinstance(x, str) and any(w in x.lower() for w in HOLD_WORDS):
                out.add(e)
    return out


def c1_only_allowed(allowed) -> set:
    """Planner-level c1-only restriction (PROPOSAL for how it would be done): drop hold-dependent edges."""
    return set(allowed) - hold_dependent_edges(allowed)


class C1Planner(PIPE.Planner):
    """The G6 planner with the c1-only allowed set (``c1_only_allowed`` of the round-2 set)."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.allowed = c1_only_allowed(self.allowed)
        self.tag = self.tag + "-c1only"


# --------------------------------------------------------------------------------------------------------- replanning
def step_profile(planner, moves: str) -> dict | None:
    """Plan once; op counts (cost_choice.op_counts) plus who holds during turns and who carries."""
    p = planner.plan(moves)
    if p is None:
        return None
    c = CC.op_counts(p["steps"])
    turns = [s for s in p["steps"] if s["kind"] == "turn"]
    reo = [s for s in p["steps"] if s["kind"] == "reorient"]
    c["turns_held_by_A_p97"] = sum(str(s["edge"][1]).startswith("COAX-p97") for s in turns)
    c["reorients_by_arm"] = {a: sum(s["edge"][1] == a for s in reo) for a in "AB"}
    c["steps"] = [list(map(str, s["edge"])) for s in p["steps"]]
    return c


def check_draw(rec: dict) -> None:
    d = rec["draw_seed"]
    if not DRAW_RANGE[0] <= d <= DRAW_RANGE[1]:
        raise ValueError(f"refused: draw {d} outside {DRAW_RANGE}")


def _m(xs):
    return sum(xs) / len(xs) if xs else None


def study(cur, c1, data: dict, pool: bool = True) -> dict:
    out = {}
    for st in STAGES:
        recs = data["stages"][st]["records"]
        rows, n_pool, n_pool_plan, n_pool_match = [], 0, 0, 0
        for r in recs:
            check_draw(r)
            row = {"draw_seed": r["draw_seed"]}
            for which, sol in (("first", r["first"]), ("chosen", r["chosen"]["ops"])):
                a, b = step_profile(cur, sol["moves"]), step_profile(c1, sol["moves"])
                row[which] = {"moves": sol["moves"], "current": a, "c1_only": b,
                              "same_plan": a is not None and b is not None and a["steps"] == b["steps"],
                              "matches_study": a is not None and all(a[k] == sol[k] for k in COUNT_KEYS)}
                for x in (a, b):
                    if x is not None:
                        x.pop("steps")
            if pool:
                for cand in r["candidates"]:
                    n_pool += 1
                    pc = CC.plan_cost(cur, cand["moves"])
                    if pc is not None:
                        n_pool_plan += 1
                        n_pool_match += all(pc[k] == cand[k] for k in COUNT_KEYS)
            rows.append(row)
        summ = {"scrambles": len(rows), "draws": [min(x["draw_seed"] for x in rows), max(x["draw_seed"] for x in rows)]}
        for which in ("first", "chosen"):
            for plan in ("current", "c1_only"):
                xs = [x[which][plan] for x in rows]
                ok = [x for x in xs if x is not None]
                summ[f"{which}_{plan}"] = {
                    "plannable": len(ok), "of": len(xs),
                    "mean_ops": _m([x["ops_incl_t0"] for x in ok]), "mean_handoffs": _m([x["handoffs"] for x in ok]),
                    "mean_a_to_b": _m([x["a_to_b"] for x in ok]), "mean_b_to_a": _m([x["b_to_a"] for x in ok]),
                    "mean_reorients": _m([x["reorients"] for x in ok]), "mean_turns": _m([x["turns"] for x in ok]),
                    "turns_all_held_by_A_p97": all(x["turns_held_by_A_p97"] == x["turns"] for x in ok),
                    "reorients_by_B": sum(x["reorients_by_arm"]["B"] for x in ok)}
            summ[f"{which}_same_plan_all"] = all(x[which]["same_plan"] for x in rows)
            summ[f"{which}_matches_study_all"] = all(x[which]["matches_study"] for x in rows)
        summ["pool"] = {"candidates": n_pool, "plannable_current": n_pool_plan, "counts_match_study": n_pool_match} \
            if pool else None
        out[st] = {"summary": summ, "rows": rows}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    ap.add_argument("--no-pool", action="store_true", help="skip replanning every pool candidate")
    a = ap.parse_args(argv)
    t0 = time.time()
    data = json.loads(COST_STUDY.read_text(encoding="utf-8"))
    cur, c1 = PIPE.Planner(), C1Planner()
    res = {"meta": {"label": "UNSCORED; offline planner only (no compile, no MuJoCo); G4 option B question",
                    "cost_study": COST_STUDY.name, "cost_study_sha256": sha256(COST_STUDY),
                    "draw_range": list(DRAW_RANGE), "allowed_tag_current": cur.tag, "allowed_tag_c1": c1.tag},
           "hold_sources": hold_sources(), "planner_audit": planner_audit(cur),
           "hold_dependent_edges": sorted(map(list, (map(str, e) for e in hold_dependent_edges(cur.allowed)))),
           "c1_allowed_equals_current": c1.allowed == cur.allowed,
           "stages": study(cur, c1, data, pool=not a.no_pool)}
    del data
    res["meta"]["runtime_s"] = round(time.time() - t0, 1)
    a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    for st in STAGES:
        s = res["stages"][st]["summary"]
        print(st, {k: (v["plannable"], v["of"], round(v["mean_ops"], 2), round(v["mean_handoffs"], 2))
                   for k, v in s.items() if isinstance(v, dict) and "plannable" in v}, s["pool"])
    print("c1 allowed == current:", res["c1_allowed_equals_current"], "runtime", res["meta"]["runtime_s"], "s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
