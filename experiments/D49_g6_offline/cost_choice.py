"""D49: robot-cost-aware solution choice (P-205 (3); DEVELOPMENT ONLY; UNSCORED; not in force; no MuJoCo, no compile).

P-205 (3) (user decision 2026-12-19): a layer that chooses, among near-shortest solutions, the one with the fewest
handoffs / regrasps; "development only until pre-registered". Nothing in the G6 runner, pipeline or verdict uses this
module (it is not in ``g6_integrity.CODE_FILES``).

Pipeline per scramble (every step offline and symbolic):
  draw rule -> scramble (``g6_pipeline.make_scramble``) -> first solution (``g6_pipeline.solve_scramble_staged``, the
  D49 stage policy: target = L_s for short random walks, target 20 + ladder for random states) -> candidate pool
  (``rubiknetic.g6.candidates.near_shortest_candidates``: the first solution plus distinct ``solve_many`` solutions of
  length <= first + slack, and the commuting-order variants of each, every one verified in both cube models) -> robot
  cost of every candidate (``plan_cost``) ->
  the minimum-cost candidate (``choose``).

Robot cost (``plan_cost``; ``FACT`` code read): the D28 planner's static kinematic plan over the G4 round-2 allowed set
(``g6_pipeline.Planner``, the same planner and allowed set as the G6 plan specs). The plan's steps are counted as the
compiler would emit them (``compile.py`` emits exactly one op per plan step: turn, b_receive = A->B handoff,
a_receive = B->A handoff, carry = reorient) plus the t0 op. **No compile is run**: whether every planned candidate
also COMPILES (collision-checked transits) is not known; the cost is the planner-only cost.

Choice (``choose``; ``PROPOSAL``): minimum of ``cost_key(objective)`` then (moves, the move string) for determinism.
  * ``ops`` (default): (ops incl. t0, handoffs, reorients) -- the per-op exposure that the reliability model uses;
  * ``handoffs_regrasps``: (handoffs + reorients, handoffs, ops) -- the literal P-205 wording.
An unplannable candidate is never chosen; the first solution is always a candidate, so the chosen cost is never above
the first solution's cost under the chosen objective.

Implied solve success (``implied_success``; ``INFERENCE`` under an ``ASSUMPTION``): P = (1 - p) ** N_ops, N_ops = ops
incl. t0, assuming independent op failures with one per-op probability p and no retries; p = 2.0 % (PR2 interim, 3/150)
and 3.38 % (PR2 + D10 pooled, 9/266), from ``RELIABILITY_UPDATE_PR2_INTERIM.md``.

Study draws: only the D49 symbolic development range 880000-880999 (``seed_audit.REGISTRY``: "D49 unit tests and
probes (symbolic only)"); the CLI refuses any other draw, so no G6 scored / held-out block and no G4 PR2 seed can be
used.

Usage (WSL, worktree root, PYTHONPATH=src, OMP_NUM_THREADS=1):
  python -B experiments/D49_g6_offline/cost_choice.py study --stage short:8:880100:40 --stage uniform:880400:20 \
      --out experiments/D49_g6_offline/results/cost_aware_solve_study_<date>.json
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_pipeline as PIPE  # noqa: E402

from rubiknetic.g6.candidates import (CANDIDATE_SLACK, CANDIDATE_TIMEOUT_S, MAX_CANDIDATES,  # noqa: E402
                                      near_shortest_candidates)
from rubiknetic.g6.cube import cubie_from_record  # noqa: E402
from rubiknetic.g6.stage_solve import policy_for_stage  # noqa: E402

LABEL = "DEVELOPMENT (P-205 (3)); UNSCORED; not in force; static planner cost only, not compiled, not executed"
OBJECTIVES = ("ops", "handoffs_regrasps")
OBJECTIVE = "ops"
PER_OP_FAILURE = {"pr2_interim_2.0pct": 0.020, "pooled_pr2_d10_3.38pct": 0.0338}
STUDY_DRAW_RANGE = (880000, 880999)      # seed_audit.REGISTRY row "D49 unit tests and probes (symbolic only)"


# ------------------------------------------------------------------------------------------------------- cost model
def op_counts(steps: list[dict]) -> dict:
    """Op counts of a planned solve as the compiler emits them (one op per step) plus t0; handoff direction from the
    holder (edge[1] = "A": A gives, i.e. A->B), as ``g6_runner.plan_op_counts``."""
    c = {"a_to_b": 0, "b_to_a": 0, "reorients": 0, "turns": 0}
    for s in steps:
        k = s.get("kind")
        if k == "handoff":
            c["a_to_b" if s["edge"][1] == "A" else "b_to_a"] += 1
        elif k == "reorient":
            c["reorients"] += 1
        elif k == "turn":
            c["turns"] += 1
    c["handoffs"] = c["a_to_b"] + c["b_to_a"]
    c["ops_incl_t0"] = c["handoffs"] + c["reorients"] + c["turns"] + 1
    return c


def plan_cost(planner, moves: str) -> dict | None:
    """Planner-only robot cost of one face-move sequence (None = no plan over the allowed edges)."""
    p = planner.plan(moves)
    if p is None:
        return None
    return {**op_counts(p["steps"]), "plan_cost": list(p["plan_cost"]), "unrun_edges": len(p["unrun_edges"])}


def cost_key(cost: dict, objective: str = OBJECTIVE) -> tuple:
    if objective == "ops":
        return (cost["ops_incl_t0"], cost["handoffs"], cost["reorients"])
    if objective == "handoffs_regrasps":
        return (cost["handoffs"] + cost["reorients"], cost["handoffs"], cost["ops_incl_t0"])
    raise ValueError(f"objective must be one of {OBJECTIVES}")


def choose(costed: list[dict], objective: str = OBJECTIVE, max_length: int | None = None) -> dict | None:
    """The minimum-cost candidate: ``cost_key`` then (length, move string). Entries: {"moves", "length", "cost"};
    cost None (unplannable) is never chosen; ``max_length`` restricts the pool (slack variants)."""
    ok = [c for c in costed if c.get("cost") is not None and (max_length is None or c["length"] <= max_length)]
    if not ok:
        return None
    return min(ok, key=lambda c: cost_key(c["cost"], objective) + (c["length"], c["moves"]))


def implied_success(ops: int, p: float) -> float:
    """P(solve) = (1 - p) ** ops (independent op failures, one per-op probability, no retries; ASSUMPTION)."""
    if not 0.0 <= p <= 1.0 or ops < 0:
        raise ValueError("need 0 <= p <= 1 and ops >= 0")
    return (1.0 - p) ** ops


# ------------------------------------------------------------------------------------------------- one scramble
def _summary_of(c: dict | None) -> dict | None:
    if c is None:
        return None
    k = c["cost"]
    return {"moves": c["moves"], "length": c["length"], "index": c["index"], "source": c["source"],
            "ops_incl_t0": k["ops_incl_t0"],
            "handoffs": k["handoffs"], "a_to_b": k["a_to_b"], "b_to_a": k["b_to_a"], "reorients": k["reorients"],
            "plan_cost": k["plan_cost"],
            "implied_success": {n: implied_success(k["ops_incl_t0"], p) for n, p in PER_OP_FAILURE.items()}}


def cost_aware_solve(trial_seed: int, rule: "PIPE.DrawRule", planner, *, policy=None, slack: int = CANDIDATE_SLACK,
                     max_candidates: int = MAX_CANDIDATES, timeout_s: float = CANDIDATE_TIMEOUT_S) -> dict:
    """First solution vs cost-chosen solution for one draw (JSON-clean record)."""
    t0 = time.perf_counter()
    draw = rule.draw_seed(trial_seed)
    sc = PIPE.make_scramble(rule, draw)
    policy = policy or policy_for_stage(rule.kind, rule.length)
    so = PIPE.solve_scramble_staged(sc, policy)
    rec = {"trial_seed": trial_seed, "draw_seed": draw, "kind": rule.kind, "length": rule.length,
           "scramble_moves_derived_by_solver": sc["moves_derived_by_solver"], "first_status": so["reason"],
           "first_reproducible": so["reproducible"], "first_solve_s": so["elapsed_s"]}
    if so["solution"] is None:
        return {**rec, "status": "SOLVER_FAILED", "elapsed_s": round(time.perf_counter() - t0, 3)}
    state = cubie_from_record(sc["cubie"])
    pool = near_shortest_candidates(state, so["solution"], sc.get("moves"), slack=slack,
                                    max_candidates=max_candidates, timeout_s=timeout_s,
                                    max_phase1_depth=max(a.max_phase1_depth for a in policy.ladder),
                                    first_reproducible=so["reproducible"])
    tp = time.perf_counter()
    for c in pool["candidates"]:
        c["cost"] = plan_cost(planner, c["moves"])
    plan_s = time.perf_counter() - tp
    first = pool["candidates"][0]
    chosen = {obj: _summary_of(choose(pool["candidates"], obj)) for obj in OBJECTIVES}
    by_slack = {str(s): _summary_of(choose(pool["candidates"], OBJECTIVE, pool["first_length"] + s))
                for s in range(slack + 1)}
    return {**rec, "status": "OK" if first["cost"] is not None else "FIRST_UNPLANNABLE",
            "first": _summary_of(first) if first["cost"] is not None else None, "chosen": chosen,
            "chosen_ops_by_slack": by_slack,
            "pool": {k: pool[k] for k in ("first_length", "slack", "max_length", "max_candidates", "timeout_s",
                                          "search_found", "search_elapsed_s", "search_timed_out", "reproducible",
                                          "length_hist", "sources", "pool_truncated")},
            "n_candidates": len(pool["candidates"]), "n_rejected": len(pool["rejected"]),
            "n_unplannable": sum(c["cost"] is None for c in pool["candidates"]),
            "all_verified_both_models": all(c["verification"]["ok"] for c in pool["candidates"]),
            "candidates": [{"moves": c["moves"], "length": c["length"], "source": c["source"],
                            "ops_incl_t0": None if c["cost"] is None else c["cost"]["ops_incl_t0"],
                            "handoffs": None if c["cost"] is None else c["cost"]["handoffs"],
                            "reorients": None if c["cost"] is None else c["cost"]["reorients"],
                            "cubie_solved": c["verification"]["cubie_solved"],
                            "geometric_solved": c["verification"]["geometric_solved"]} for c in pool["candidates"]],
            "plan_s": round(plan_s, 3), "elapsed_s": round(time.perf_counter() - t0, 3)}


# ------------------------------------------------------------------------------------------------------- summary
def _mean(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 4) if xs else None


def summarise(recs: list[dict]) -> dict:
    ok = [r for r in recs if r["status"] == "OK"]
    out = {"n": len(recs), "n_ok": len(ok), "statuses": {}}
    for r in recs:
        out["statuses"][r["status"]] = out["statuses"].get(r["status"], 0) + 1
    if not ok:
        return out

    def block(get):
        rows = [get(r) for r in ok]
        rows = [x for x in rows if x is not None]
        return {"n": len(rows), "moves": _mean(x["length"] for x in rows),
                "ops_incl_t0": _mean(x["ops_incl_t0"] for x in rows), "handoffs": _mean(x["handoffs"] for x in rows),
                "reorients": _mean(x["reorients"] for x in rows),
                "ops_min": min(x["ops_incl_t0"] for x in rows), "ops_max": max(x["ops_incl_t0"] for x in rows),
                "implied_success_mean": {n: round(_mean(x["implied_success"][n] for x in rows), 4)
                                         for n in PER_OP_FAILURE}}

    out["first"] = block(lambda r: r["first"])
    for obj in OBJECTIVES:
        out[f"chosen_{obj}"] = block(lambda r, o=obj: r["chosen"][o])
    for s in sorted({k for r in ok for k in r["chosen_ops_by_slack"]}, key=int):
        out[f"chosen_ops_slack{s}"] = block(lambda r, s=s: r["chosen_ops_by_slack"].get(s))
    saved = [r["first"]["ops_incl_t0"] - r["chosen"][OBJECTIVE]["ops_incl_t0"] for r in ok]
    out["ops_saved"] = {"mean": _mean(saved), "max": max(saved), "scrambles_improved": sum(s > 0 for s in saved),
                        "scrambles_changed": sum(r["chosen"][OBJECTIVE]["moves"] != r["first"]["moves"] for r in ok)}
    src: dict = {}
    for r in ok:
        k = r["chosen"][OBJECTIVE]["source"]
        src[k] = src.get(k, 0) + 1
    out["chosen_source"] = src
    out["pool"] = {"candidates_mean": _mean(r["n_candidates"] for r in ok),
                   "candidates_min": min(r["n_candidates"] for r in ok),
                   "unplannable_total": sum(r["n_unplannable"] for r in ok),
                   "rejected_total": sum(r["n_rejected"] for r in ok),
                   "search_timed_out": sum(r["pool"]["search_timed_out"] for r in ok),
                   "search_solutions_mean": _mean(r["pool"]["search_found"] for r in ok),
                   "pool_truncated": sum(r["pool"]["pool_truncated"] for r in ok),
                   "not_reproducible": sum(not r["pool"]["reproducible"] for r in ok),
                   "all_verified_both_models": all(r["all_verified_both_models"] for r in ok)}
    out["time_s"] = {"mean": _mean(r["elapsed_s"] for r in recs), "max": max(r["elapsed_s"] for r in recs)}
    return out


# ------------------------------------------------------------------------------------------------------------ CLI
def parse_stage(s: str) -> tuple[str, "PIPE.DrawRule", int]:
    """short:L:first_draw:n -> random_moves L; uniform:first_draw:n -> uniform_state. Trial seeds 0..n-1 with
    offset = first_draw (draw = offset + seed)."""
    parts = s.split(":")
    if parts[0] == "short" and len(parts) == 4:
        L, first, n = map(int, parts[1:])
        rule = PIPE.DrawRule("random_moves", first, L)
        name = f"L{L}"
    elif parts[0] == "uniform" and len(parts) == 3:
        first, n = map(int, parts[1:])
        rule = PIPE.DrawRule("uniform_state", first)
        name = "uniform"
    else:
        raise ValueError(f"stage {s!r}: short:L:first_draw:n or uniform:first_draw:n")
    lo, hi = rule.draw_seed(0), rule.draw_seed(n - 1)
    if n < 1 or lo < STUDY_DRAW_RANGE[0] or hi > STUDY_DRAW_RANGE[1]:
        raise ValueError(f"stage {s!r}: draws {lo}-{hi} outside the D49 development range {STUDY_DRAW_RANGE}")
    return name, rule, n


def _peak_rss_mb() -> float | None:
    try:
        import resource
        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)     # Linux: KiB
    except Exception:  # noqa: BLE001
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 robot-cost-aware solution choice (DEVELOPMENT; P-205 (3))")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("study")
    s.add_argument("--stage", action="append", required=True)
    s.add_argument("--slack", type=int, default=CANDIDATE_SLACK)
    s.add_argument("--max-candidates", type=int, default=MAX_CANDIDATES)
    s.add_argument("--timeout", type=float, default=CANDIDATE_TIMEOUT_S)
    s.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.out.exists():
        print(f"refused: {a.out} exists", file=sys.stderr)
        return 2
    try:
        stages = [parse_stage(x) for x in a.stage]
    except ValueError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    t0 = time.time()
    planner = PIPE.Planner()
    out = {"label": LABEL, "objective": OBJECTIVE, "objectives": list(OBJECTIVES), "per_op_failure": PER_OP_FAILURE,
           "implied_success_formula": "P = (1 - p) ** ops_incl_t0 (independent op failures, no retries; ASSUMPTION)",
           "settings": {"slack": a.slack, "max_candidates": a.max_candidates, "timeout_s": a.timeout,
                        "allowed": planner.tag, "stages": a.stage},
           "host": {"python": platform.python_version(), "machine": platform.machine(), "threads": "single process"},
           "stages": {}}
    for name, rule, n in stages:
        recs = []
        for j in range(n):
            r = cost_aware_solve(j, rule, planner, slack=a.slack, max_candidates=a.max_candidates,
                                 timeout_s=a.timeout)
            recs.append(r)
            f, c = r.get("first"), (r.get("chosen") or {}).get(OBJECTIVE)
            print(f"{name} draw {r['draw_seed']}: {r['status']} first {f and (f['length'], f['ops_incl_t0'])} "
                  f"chosen {c and (c['length'], c['ops_incl_t0'])} pool {r.get('n_candidates')} "
                  f"{r['elapsed_s']} s", flush=True)
        out["stages"][name] = {"rule": {"kind": rule.kind, "offset": rule.offset, "length": rule.length},
                               "draws": [rule.draw_seed(0), rule.draw_seed(n - 1)], "summary": summarise(recs),
                               "records": recs}
    out["runtime_s"] = round(time.time() - t0, 1)
    out["peak_rss_mb"] = _peak_rss_mb()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "x", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v["summary"] for k, v in out["stages"].items()}, indent=1))
    print(f"wrote {a.out} in {out['runtime_s']} s, peak RSS {out['peak_rss_mb']} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
