"""D49 C2: G6 scramble -> solution -> plan pipeline (UNSCORED; DRAFT PROPOSAL; no MuJoCo, no compile).

registered draw rule -> scramble (random walk ``random_scramble(L_s, draw)`` or uniform random state) -> solver (target
20 by default, ``cube_solve.solver.solve``; or the stage-aware ``rubiknetic.g6.stage_solve``) -> D28 planner
(``planner.plan`` over the G4 round-2 allowed set, pure Python) -> a PLAN SPEC: the pre-compile half of a
``compile_batch --keep`` plan file (meta, plan_cost, steps, unrun_edges) plus a
``g6`` block with the scramble in both cube models, the solver result, the recolouring (D48 D-3 a) and the checks.

Every check is made with the independent oracle (``cube_logic``), never by trusting the solver or planner:
  * scramble: cubie state (model B, tables) and geometric state (model A) agree (``convert.geometric_to_cubie``);
  * scramble o solution = identity in BOTH models (cubie apply, and geometric apply from the scramble's geometry);
  * the plan's turn steps, in order, equal the solution;
  * recolouring: physical cube home at t0, logical state = scramble; after the solution the cube is colour-solved by
    the cubie check and by the geometric sticker-paint check.

Compile is NOT run here (D48 C3: about 40-53 CPU-min per full plan, needs MuJoCo kinematics). ``attach_compile`` merges a
compile result into the spec (tested with recorded D10 plans and a fake compiler only).

FINDING (FACT, read from the code): neither existing compile CLI accepts a G6 solution with the G4 allowed set:
``compile.py --moves`` builds its own allowed set from ``--allowed k8`` and cannot exclude ranks 5-6 (P-184 (1)),
and ``compile_batch.py`` only compiles ``random_scramble(L, seed)`` draws. The G6 compile driver is ``g6_compile.py``
(2026-12-19; equivalence with compile_batch tested with a fake compiler; untested against a real compile).

Usage (WSL, repo root, PYTHONPATH=src):
  python experiments/D49_g6_offline/g6_pipeline.py spec --seed S --kind random_moves --length 10 --offset O --out F
  python experiments/D49_g6_offline/g6_pipeline.py verify F
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import d49_readonly as RO  # noqa: E402

from rubiknetic.cube_logic import SOLVED, geometric_to_cubie, invert, parse, random_scramble, to_string  # noqa: E402
from rubiknetic.g6.cube import (Recolouring, cubie_from_record, geometric_from_record, inverse,  # noqa: E402
                                state_record, uniform_random_state)

SPEC_SCHEMA = "d49-g6-plan-spec-v1"
KINDS = ("random_moves", "uniform_state", "inverse_of_g4_draw")   # the last one only for D10 fixtures (tests)

# Occupied integer ranges a G6 draw must avoid (D48 C2; G6 draft §10). Since 2026-12-19 this is the hand-read
# registry of the seed / draw audit (``seed_audit.REGISTRY``: used, approved-unused and reserved rows of BOTH spaces,
# because trial seeds and draws are all numpy ``default_rng(int)`` seeds in one integer namespace). Inclusive ranges.
# The earlier hand list (16 draw rows) is contained in it; ``seed_audit.py check`` is the full P-196-style check.
def _known_used() -> tuple:
    import seed_audit as SA
    return tuple((e.lo, e.hi, f"{e.space} {e.status}: {e.use} ({e.source})") for e in SA.REGISTRY)


KNOWN_USED_DRAW_RANGES = _known_used()


def draw_collisions(draws, trial_seed: int | None = None) -> list[str]:
    """Registry rows (``seed_audit.REGISTRY``, read live) that contain a draw. D53 F-1: with ``trial_seed``, the rows of
    the registered G6 block whose seed row contains that seed (``seed_audit.own_block_tags``) are the list's own
    registration and are not reported; every other row is."""
    import seed_audit as SA
    own = SA.own_block_tags(trial_seed)
    out = []
    for d in draws:
        for e in SA.REGISTRY:
            if e.lo <= d <= e.hi and not SA.is_own_row(e, own):
                out.append(f"draw {d} in used range {e.lo}-{e.hi} ({e.space} {e.status}: {e.use} ({e.source}))")
    return out


# ------------------------------------------------------------------------------------------------------------ draw rule
@dataclass(frozen=True)
class DrawRule:
    """PROPOSAL: draw seed = trial seed + offset + step * r (r = replacement index, as G4's 500000 + 1000 r).
    ``kind`` random_moves: ``random_scramble(length, draw)``; uniform_state: ``uniform_random_state(draw)`` (length
    unused). The offset is for the user to assign (G6 draft Q7); D49 uses 880000 only in tests."""

    kind: str
    offset: int
    length: int | None = None
    step: int = 1000

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"kind must be one of {KINDS}")
        if self.kind in ("random_moves", "inverse_of_g4_draw") and not (isinstance(self.length, int) and
                                                                         self.length > 0):
            raise ValueError(f"{self.kind} needs a positive length")
        if self.kind == "uniform_state" and self.length is not None:
            raise ValueError("uniform_state takes no length")

    def draw_seed(self, trial_seed: int, r: int = 0) -> int:
        if r < 0:
            raise ValueError("r must be >= 0")
        return trial_seed + self.offset + self.step * r


@dataclass(frozen=True)
class SolverSettings:
    """G6 draft §5.3 setting 'target 20, 30 s' by default (max_length 30, phase-1 depth 12)."""

    target_length: int | None = 20
    max_length: int = 30
    timeout_s: float = 30.0
    max_phase1_depth: int = 12


def make_scramble(rule: DrawRule, draw: int) -> dict:
    """The scramble of a draw, in both cube models where a move sequence exists."""
    if rule.kind == "random_moves":
        mv = random_scramble(rule.length, draw)
        rec = state_record(mv)
        derived = False
    elif rule.kind == "inverse_of_g4_draw":          # fixture: scramble = inverse of a G4 six-move draw
        mv = invert(random_scramble(rule.length, draw))
        rec = state_record(mv)
        derived = False
    else:
        x = uniform_random_state(draw)
        # A move sequence realising X is needed for model A (geometry) and the sticker paint: the inverse of the
        # FIRST solver solution <= 30 (a different setting from the main target-20 solve). Reachability itself is
        # already proven by the group invariants (cubie.invariant_violations).
        from rubiknetic.cube_solve.solver import solve
        r = solve(x, max_length=30, timeout_s=30.0)
        if r.status != "solved":
            raise RuntimeError(f"could not derive a move sequence for the uniform state of draw {draw}: {r.reason}")
        mv = invert(r.moves)
        rec = state_record(mv, state=x)
        derived = True
    return {"kind": rule.kind, "length": rule.length, "draw": draw, "moves_derived_by_solver": derived, **rec}


def scramble_cubie(rule: DrawRule, draw: int) -> dict:
    """The cubie record of a draw's scramble STATE, without the solver (review IR-6). The state is fixed by the draw
    rule alone (``random_scramble`` / ``uniform_random_state``); ``make_scramble`` additionally derives a move sequence
    for a uniform state with the wall-clock-limited solver, which the verdict must not re-run (its result would depend
    on the verdict host's load). The verdict compares this state with the recorded one and checks the RECORDED move
    sequence against it, so no solver runs at verdict time."""
    if rule.kind == "random_moves":
        return state_record(random_scramble(rule.length, draw))["cubie"]
    if rule.kind == "inverse_of_g4_draw":
        return state_record(invert(random_scramble(rule.length, draw)))["cubie"]
    return state_record(None, state=uniform_random_state(draw))["cubie"]


def scramble_state(sc: dict):
    return cubie_from_record(sc["cubie"])


def solve_scramble(sc: dict, settings: SolverSettings = SolverSettings(), n_alternatives: int = 0,
                   alt_timeout_s: float = 20.0) -> dict:
    from rubiknetic.cube_solve.solver import solve, solve_many
    x = scramble_state(sc)
    r = solve(x, max_length=settings.max_length, timeout_s=settings.timeout_s, target_length=settings.target_length,
              max_phase1_depth=settings.max_phase1_depth)
    out = {"settings": asdict(settings), "status": r.status, "length": r.length, "elapsed_s": round(r.elapsed_s, 3),
           "timed_out": r.timed_out, "nodes": r.nodes, "reason": r.reason,
           "reproducible": not r.timed_out,      # a time-bounded result may differ on a re-run (wall-clock dependent)
           "solution": None if r.moves is None else to_string(r.moves), "alternatives": []}
    if r.moves is not None and n_alternatives > 0:
        alts = solve_many(x, max_length=len(r.moves) + 2, max_solutions=n_alternatives + 1, timeout_s=alt_timeout_s,
                          max_phase1_depth=settings.max_phase1_depth)
        out["alternatives"] = [to_string(a) for a in alts if to_string(a) != out["solution"]][:n_alternatives]
    return out


def solve_scramble_staged(sc: dict, policy, n_alternatives: int = 0, alt_timeout_s: float = 20.0) -> dict:
    """As ``solve_scramble`` but with the stage-aware call (``rubiknetic.g6.stage_solve``, D49 finding 1): target =
    L_s for short random-walk stages, target 20 with a retry ladder for random states. Same output keys, plus
    ``stage`` (the full stage record: policy, attempts, minimise, both-model verification)."""
    from rubiknetic.cube_solve.solver import solve_many
    from rubiknetic.g6.stage_solve import stage_solve
    x = scramble_state(sc)
    rec = stage_solve(x, policy, scramble_moves=sc.get("moves"))
    first = policy.ladder[0]
    settings = SolverSettings(target_length=policy.target_length, max_length=policy.max_length,
                              timeout_s=first.timeout_s, max_phase1_depth=first.max_phase1_depth)
    out = {"settings": asdict(settings), "status": "solved" if rec["solution"] is not None else "not_found",
           "length": rec["length"], "elapsed_s": rec["elapsed_s"], "timed_out": not rec["reproducible"],
           "nodes": sum(a["nodes"] or 0 for a in rec["attempts"] + rec["minimise"]["steps"]),
           "reason": rec["status"], "reproducible": rec["reproducible"],
           "solution": rec["solution"] if rec["status"] in ("TARGET_MET", "TARGET_MISSED") else None,
           "alternatives": [], "stage": rec}
    if out["solution"] is not None and n_alternatives > 0:
        alts = solve_many(x, max_length=rec["length"] + 2, max_solutions=n_alternatives + 1, timeout_s=alt_timeout_s,
                          max_phase1_depth=max(a.max_phase1_depth for a in policy.ladder))
        out["alternatives"] = [to_string(a) for a in alts if to_string(a) != out["solution"]][:n_alternatives]
    return out


def solution_checks(sc: dict, solution: str) -> dict:
    """scramble o solution = identity in both models, and the recolouring's colour-solved checks."""
    mv = parse(solution)
    x = scramble_state(sc)
    cub_ok = x.apply_all(mv) == SOLVED
    geo_ok = None
    if sc.get("geometric") is not None:
        g = geometric_from_record(sc["geometric"])
        geo_ok = bool(g.apply_all(mv).is_solved())
    rc = Recolouring(x, sc.get("moves"))
    cs = rc.colour_solved_after(mv)
    return {"scramble_models_agree": sc.get("models_agree"), "solution_solves_cubie": cub_ok,
            "solution_solves_geometric": geo_ok, "colour_solved_after_solution": cs,
            "physical_final_is_inverse_scramble": SOLVED.apply_all(mv) == inverse(x)}


# -------------------------------------------------------------------------------------------------------------- planner
# Allowed sets (FACT): D10 pilot = run edges + greedy ranks 1-4, 7, 8 (P-184 (1), tag "k8-x56"); G4 round 2 (PR2, the
# pilot of record, P-196) = run edges + greedy ranks 1-4, 7 (rank 8 also out, P-188 G-1 c; compile_batch
# --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10). G6 uses the round-2 set (D49 g6_compile.G4_R2).
ALLOWED_D10 = {"k": 8, "exclude_ranks": (5, 6), "tag": "k8-x56"}
ALLOWED_G4_R2 = {"k": 8, "exclude_ranks": (5, 6, 8), "tag": "k8-x568-sg10"}


class Planner:
    """D28 planner over a G4 allowed set (default: the round-2 set ALLOWED_G4_R2; ALLOWED_D10 for the D10 plans).
    Own copy of compile_batch.greedy_edges (compile_batch imports MuJoCo through compile.py); the tests check it by
    re-planning the committed D10 and round-2 plans and comparing their steps exactly, and g6_compile's tests check it
    against compile_batch's own allowed_set."""

    def __init__(self, k: int = 8, exclude_ranks=(5, 6, 8), tag: str = "k8-x568-sg10"):
        self.PL = RO.planner()
        self.B, self.G, self.start = self.PL.load("coax")
        self.RUN = self.PL.run_edges()
        cov = json.loads(RO.COVERAGE_PATH.read_text(encoding="utf-8"))
        ex = set(exclude_ranks)
        greedy = {tuple(int(x) if x.isdigit() else x for x in e)
                  for rk, (e, _) in enumerate(cov["greedy_order"][:k], 1) if rk not in ex}
        self.allowed = self.RUN | greedy
        self.k, self.exclude_ranks, self.tag = k, tuple(exclude_ranks), tag

    def plan(self, moves: str) -> dict | None:
        p = self.PL.plan(self.B, self.G, self.start, parse(moves), allowed=self.allowed)
        if p is None:
            return None
        steps = json.loads(json.dumps(p["steps"]))
        return {"plan_cost": list(p["cost"]), "steps": steps,
                "unrun_edges": [list(map(str, s["edge"])) for s in p["steps"] if s["edge"] not in self.RUN]}


def plan_turn_moves(steps: list[dict]) -> list[str]:
    return [s["move"] for s in steps if s.get("kind") == "turn"]


def plan_counts(steps: list[dict]) -> dict:
    """Operation counts of a plan (static): handoffs, reorients (= carries when compiled), turns; ops incl. t0."""
    k = [s.get("kind") for s in steps]
    h, ro, t = k.count("handoff"), k.count("reorient"), k.count("turn")
    return {"handoffs": h, "reorients": ro, "turns": t, "ops_incl_t0": h + ro + t + 1}


# ---------------------------------------------------------------------------------------------------------- plan spec
def build_plan_spec(trial_seed: int, rule: DrawRule, r: int = 0, settings: SolverSettings = SolverSettings(),
                    planner: Planner | None = None, n_alternatives: int = 0, plan_alternatives: bool = True,
                    alt_timeout_s: float = 20.0, stage_policy=None) -> dict:
    """``stage_policy`` (a ``rubiknetic.g6.stage_solve.StagePolicy``, e.g. ``policy_for_stage(rule.kind,
    rule.length)``): use the stage-aware solve instead of the fixed ``settings`` (D49 finding 1)."""
    t0 = time.perf_counter()
    draw = rule.draw_seed(trial_seed, r)
    sc = make_scramble(rule, draw)
    if stage_policy is not None:
        so = solve_scramble_staged(sc, stage_policy, n_alternatives, alt_timeout_s)
    else:
        so = solve_scramble(sc, settings, n_alternatives, alt_timeout_s)
    if so["solution"] is None:
        return {"g6": {"schema": SPEC_SCHEMA, "status": "SOLVER_FAILED", "trial_seed": trial_seed, "r": r,
                       "draw_rule": asdict(rule), "draw_seed": draw, "scramble": sc, "solver": so}}
    planner = planner or Planner()
    p = planner.plan(so["solution"])
    checks = solution_checks(sc, so["solution"])
    alts = []
    for a in so["alternatives"]:
        ap = planner.plan(a) if plan_alternatives else None
        alts.append({"moves": a, "checks": solution_checks(sc, a),
                     "plan_cost": None if ap is None else ap["plan_cost"], "plannable": ap is not None})
    g6 = {"schema": SPEC_SCHEMA, "status": "PLANNED_NOT_COMPILED" if p else "PLANNER_FAILURE",
          "label": "UNSCORED DRAFT (D49); static kinematics only; not compiled; not executed",
          "trial_seed": trial_seed, "r": r, "draw_rule": asdict(rule), "draw_seed": draw,
          "draw_collisions": draw_collisions([draw], trial_seed), "scramble": sc, "solver": so,
          "solution": so["solution"], "alternatives": alts,
          "recolouring": Recolouring(scramble_state(sc), sc.get("moves")).to_record(),
          "allowed": {"tag": planner.tag, "k": planner.k, "exclude_ranks": list(planner.exclude_ranks)},
          "checks": checks, "pipeline_s": None}
    spec = {"meta": {"moves": so["solution"], "allowed": planner.tag, "seed": None, "draw_seed": draw,
                     "note": "D49 G6 plan spec; static; UNSCORED; not compiled"}}
    if p is None:
        spec.update({"plan": None, "fail": {"kind": "graph", "why": "no plan over the allowed edges"}})
    else:
        spec.update(p)
        g6["checks"]["plan_turns_equal_solution"] = plan_turn_moves(p["steps"]) == [str(m) for m in
                                                                                      parse(so["solution"])]
        g6["counts"] = plan_counts(p["steps"])
    g6["pipeline_s"] = round(time.perf_counter() - t0, 3)
    spec["g6"] = g6
    return spec


def spec_sha256(spec: dict) -> str:
    return hashlib.sha256(json.dumps(spec, sort_keys=True, default=str).encode()).hexdigest()


def verify_plan_spec(spec: dict, planner: Planner | None = None, replan: bool = True,
                     resolve: bool = False) -> list[str]:
    """Re-derive and re-check a plan spec from scratch. Returns problems (empty = consistent). ``replan``: plan the
    solution again and require identical steps and cost. ``resolve``: re-run the solver and require the same solution
    (only meaningful when the recorded solve was not time-bounded)."""
    out = []
    g = spec.get("g6")
    if not isinstance(g, dict) or g.get("schema") != SPEC_SCHEMA:
        return ["not a D49 G6 plan spec (g6.schema)"]
    try:
        rule = DrawRule(**g["draw_rule"])
    except (TypeError, ValueError, KeyError) as e:
        return [f"draw rule invalid: {e}"]
    draw = rule.draw_seed(g["trial_seed"], g.get("r", 0))
    if draw != g.get("draw_seed"):
        out.append(f"draw_seed {g.get('draw_seed')} != rule({g['trial_seed']}, r={g.get('r', 0)}) = {draw}")
    sc = g.get("scramble") or {}
    if rule.kind == "uniform_state":
        want = uniform_random_state(draw)
    else:
        want = SOLVED.apply_all(random_scramble(rule.length, draw) if rule.kind == "random_moves"
                                else invert(random_scramble(rule.length, draw)))
    try:
        got = scramble_state(sc)
    except (ValueError, KeyError) as e:
        return out + [f"scramble state unreadable: {e}"]
    if got != want:
        out.append("scramble state != state recomputed from the draw rule")
    if sc.get("moves") is not None:
        if SOLVED.apply_all(parse(sc["moves"])) != got:
            out.append("scramble moves do not realise the recorded cubie state")
        try:
            geo = geometric_from_record(sc["geometric"])
            if geometric_to_cubie(geo) != got:
                out.append("scramble geometric state != cubie state (models disagree)")
        except (ValueError, KeyError, TypeError) as e:
            out.append(f"scramble geometric state unreadable: {e}")
    sol = g.get("solution")
    if not sol:
        return out + ["no solution"]
    if spec.get("meta", {}).get("moves") != sol:
        out.append("meta.moves != g6.solution")
    ch = solution_checks(sc, sol)
    if not ch["solution_solves_cubie"]:
        out.append("scramble o solution != identity (cubie model)")
    if ch["solution_solves_geometric"] is False:
        out.append("scramble o solution != identity (geometric model)")
    if not (ch["colour_solved_after_solution"]["cubie"] and ch["colour_solved_after_solution"]["geometric"]):
        out.append(f"not colour-solved after the solution: {ch['colour_solved_after_solution']}")
    try:
        rc = Recolouring.from_record(g["recolouring"])
        if rc.logical_t0 != got:
            out.append("recolouring logical_t0 != scramble state")
    except (ValueError, KeyError, TypeError) as e:
        out.append(f"recolouring invalid: {e}")
    if "steps" in spec:
        if plan_turn_moves(spec["steps"]) != [str(m) for m in parse(sol)]:
            out.append("plan turn steps != solution")
        if replan:
            if planner is None:                       # re-plan with the spec's own allowed set
                al = g.get("allowed") or {}
                planner = Planner(al.get("k", 8), tuple(al.get("exclude_ranks", (5, 6, 8))),
                                  al.get("tag", "k8-x568-sg10"))
            elif list(planner.exclude_ranks) != list((g.get("allowed") or {}).get("exclude_ranks",
                                                                                   planner.exclude_ranks)):
                out.append("planner allowed set != the spec's allowed set")
            p = planner.plan(sol)
            if p is None or p["steps"] != spec["steps"] or p["plan_cost"] != spec.get("plan_cost"):
                out.append("re-planning the solution does not reproduce the recorded steps / cost")
    if resolve:
        so = g.get("solver") or {}
        if not so.get("reproducible"):
            out.append("solver result was time-bounded: re-solve not comparable (recorded solution is authoritative)")
        else:
            if so.get("stage"):
                from rubiknetic.g6.stage_solve import StagePolicy
                again = solve_scramble_staged(sc, StagePolicy.from_record(so["stage"]["policy"]))
            else:
                again = solve_scramble(sc, SolverSettings(**so["settings"]))
            if again["solution"] != sol:
                out.append("re-solving gives a different solution")
    return out


# ------------------------------------------------------------------------------------------------------------- compile
def compiled_turn_moves(compiled: dict) -> list[str]:
    """Turn moves of a compiled plan's ops, in order (FACT, D10 compiled plans: {"op": "turn", "move": "L", ...})."""
    return [str(o.get("move")) for o in compiled.get("ops") or [] if o.get("op") == "turn"]


def attach_compile(spec: dict, compiled: dict) -> dict:
    """Merge a ``Compiler().compile(steps)`` result ({ops, fail, search}) into a copy of the spec: the result has the
    ``compile_batch --keep`` file layout plus the g6 block. Refuses a compile whose turn ops differ from the solution."""
    if not isinstance(compiled, dict) or "ops" not in compiled or "fail" not in compiled:
        raise ValueError("compile result must have ops and fail")
    out = json.loads(json.dumps(spec))
    out.update({k: compiled[k] for k in ("ops", "fail", "search") if k in compiled})
    if compiled["fail"] is None and compiled_turn_moves(compiled) != [str(m) for m in parse(spec["g6"]["solution"])]:
        raise ValueError("compiled turn ops != solution")
    out["g6"]["status"] = "COMPILED" if compiled["fail"] is None else "COMPILE_FAILED"
    out["meta"]["note"] = "D49 G6 plan; compiled; UNSCORED"
    return out


def compile_spec(spec: dict) -> dict:  # pragma: no cover
    """Superseded (2026-12-19) by ``g6_compile.py``, which reproduces compile_batch's per-seed path with the G4
    round-2 semantics (tested for equivalence with a fake compiler). Kept as a name only, so that there is one compile
    path."""
    raise NotImplementedError("use experiments/D49_g6_offline/g6_compile.py (G4 round-2 compile semantics)")


# ------------------------------------------------------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 G6 plan spec (no compile)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("spec")
    s.add_argument("--seed", type=int, required=True)
    s.add_argument("--kind", choices=("random_moves", "uniform_state"), required=True)
    s.add_argument("--length", type=int)
    s.add_argument("--offset", type=int, required=True)
    s.add_argument("--r", type=int, default=0)
    s.add_argument("--target", type=int, default=20)
    s.add_argument("--timeout", type=float, default=30.0)
    s.add_argument("--alternatives", type=int, default=0)
    s.add_argument("--out", required=True)
    v = sub.add_parser("verify")
    v.add_argument("spec")
    a = ap.parse_args(argv)
    if a.cmd == "spec":
        import seed_audit as SA
        if SA.own_block_tags(a.seed):
            print("refused: this command uses one fixed solver setting; a G6 seed needs the rule of its stage (draft v2 §3.3) and the user's row: "
                  "experiments/D53_g6_s1_tools/s1p2_preflight.py specs", file=sys.stderr)
            return 2
        print("note: one fixed solver setting, not the rule of each stage; for development only")
        out = Path(a.out)
        if out.exists():
            print(f"refused: {out} exists", file=sys.stderr)
            return 2
        rule = DrawRule(a.kind, a.offset, a.length if a.kind == "random_moves" else None)
        spec = build_plan_spec(a.seed, rule, a.r, SolverSettings(target_length=a.target, timeout_s=a.timeout),
                               n_alternatives=a.alternatives)
        out.write_text(json.dumps(spec, indent=1), encoding="utf-8")
        g = spec["g6"]
        print(f"{g['status']} draw {g['draw_seed']} solution {g['solver']['length']} moves, counts {g.get('counts')}, "
              f"collisions {g['draw_collisions']}")
        return 0
    probs = verify_plan_spec(json.loads(Path(a.spec).read_text(encoding="utf-8")))
    print("OK" if not probs else "\n".join(probs))
    return 0 if not probs else 1


if __name__ == "__main__":
    sys.exit(main())
