"""Near-shortest solution candidates for a robot-cost-aware choice (P-205 (3); DEVELOPMENT ONLY; not in force).

P-205 (3) (user decision 2026-12-19): "later, a robot-cost-aware layer that chooses among near-shortest solutions the
one with the fewest handoffs/regrasps; development only until pre-registered". This module is the solver half of that
layer; the robot cost (D28 planner, static kinematics) and the choice live in
``experiments/D49_g6_offline/cost_choice.py``.

How candidates are generated (``FACT``, code read): ``cube_solve.solver.solve_many`` (the solver's public API, written
"for choosing among alternatives with an external cost", ``solver.py:398-421``) continues the two-phase search past
the first solution and returns distinct solutions of length <= ``max_length`` in search order (one per phase-1
solution, each with its shortest phase-2 completion), up to ``max_solutions`` or ``timeout_s``. The solver is NOT
modified (``cube_solve`` is read-only for G6; ``cube_logic`` is G2-frozen).

* search: the first solution (from ``stage_solve``) plus up to ``max_candidates`` distinct ``solve_many`` solutions
  of length <= len(first) + ``slack`` (search order);
* commuting variants (``commuting_variants``): the solver writes moves of opposite faces in one fixed order (U before
  D, R before L, F before B; ``solver.py:255-260``), but the robot may find the other order cheaper; every ordering of
  each run of same-axis moves is added (same length, same state), capped per solution;
* the pool = every search solution followed by its variants (sorted), duplicates removed, the first solution at index
  0, at most ``max_pool`` entries;
* every candidate is checked by the independent oracle (``stage_solve.verify_solution``: cubie model, and the
  geometric model applied from the scramble's own move sequence); a candidate that fails is dropped and counted
  (``rejected``), never used;
* reproducibility: ``solve_many`` does not report a time-out; it is inferred conservatively as "fewer than
  ``max_candidates`` solutions AND elapsed >= ``timeout_s``" (the solver raises its time-out only after the deadline,
  so a search that ran out of solutions before the deadline is never marked timed out). A pool is ``reproducible``
  only if neither the first solve nor the candidate search hit a time bound.

Labels: ``FACT`` = code read / test result; ``INFERENCE`` = argument made here; ``PROPOSAL`` = values for the user.
"""
from __future__ import annotations

import itertools
import time

from rubiknetic.cube_logic import CubieCube, Move, parse, to_string
from rubiknetic.cube_solve.solver import solve_many

from .stage_solve import verify_solution

# PROPOSAL values (development study defaults; the user fixes them if the layer is ever pre-registered)
CANDIDATE_SLACK = 2               # near-shortest = at most 2 moves longer than the first solution
MAX_CANDIDATES = 32               # solve_many cap (search order)
CANDIDATE_TIMEOUT_S = 20.0        # solve_many wall-clock bound per scramble
MAX_VARIANTS = 64                 # commuting-order variants per search solution
MAX_POOL = 128                    # candidates kept per scramble (pool order)
AXIS = {"U": 0, "D": 0, "R": 1, "L": 1, "F": 2, "B": 2}


def _orders(seg: list[Move]) -> list[list[Move]]:
    """Distinct orderings of one same-axis run with no two turns of one face adjacent (so the result stays reduced)."""
    out, seen = [], set()
    for perm in itertools.permutations(seg):
        key = tuple((m.face, m.quarter_turns) for m in perm)
        if key in seen or any(perm[i].face == perm[i + 1].face for i in range(len(perm) - 1)):
            continue
        seen.add(key)
        out.append(list(perm))
    return out


def commuting_variants(moves: list[Move] | str, cap: int = MAX_VARIANTS) -> list[list[Move]]:
    """Every sequence obtained by reordering runs of consecutive moves on one axis (opposite faces commute), the
    input first, the rest sorted by move string; at most ``cap``. Each variant reaches the same state (checked by the
    caller with both cube models, never assumed)."""
    mv = parse(moves) if isinstance(moves, str) else list(moves)
    segs, i = [], 0
    while i < len(mv):
        j = i + 1
        while j < len(mv) and AXIS[mv[j].face] == AXIS[mv[i].face]:
            j += 1
        segs.append(mv[i:j])
        i = j
    combos = [[]]
    for seg in segs:
        opts = _orders(seg) if len(seg) > 1 else [seg]
        combos = [c + o for c in combos for o in opts]
        if len(combos) > 4 * cap:                     # bound the work; the cap below keeps the sorted first ones
            combos = combos[:4 * cap]
    first = to_string(mv)
    rest = sorted({to_string(c) for c in combos} - {first})
    return [mv] + [parse(s) for s in rest[:max(0, cap - 1)]]


def near_shortest_candidates(state: CubieCube, first_solution: list[Move] | str,
                             scramble_moves: list[Move] | str | None = None, *, slack: int = CANDIDATE_SLACK,
                             max_candidates: int = MAX_CANDIDATES, timeout_s: float = CANDIDATE_TIMEOUT_S,
                             max_phase1_depth: int = 12, first_reproducible: bool = True, variants: bool = True,
                             max_variants: int = MAX_VARIANTS, max_pool: int = MAX_POOL) -> dict:
    """The candidate pool of one scramble state (JSON-clean record).

    ``first_solution``: the solution the pipeline would use without the cost layer (e.g. ``stage_solve``'s); it is
    always candidate 0. ``scramble_moves``: a move sequence realising ``state`` (for the geometric check)."""
    if slack < 0 or max_candidates < 1 or timeout_s <= 0:
        raise ValueError("need slack >= 0, max_candidates >= 1, timeout_s > 0")
    first = parse(first_solution) if isinstance(first_solution, str) else list(first_solution)
    max_len = len(first) + slack
    t0 = time.perf_counter()
    found = solve_many(state, max_length=max_len, max_solutions=max_candidates, timeout_s=timeout_s,
                       max_phase1_depth=max_phase1_depth)
    elapsed = time.perf_counter() - t0
    timed_out = len(found) < max_candidates and elapsed >= timeout_s
    pool, seen = [], set()
    for k, mv in enumerate([first] + list(found)):
        for v_i, v in enumerate(commuting_variants(mv, max_variants) if variants else [mv]):
            s = to_string(v)
            if s in seen or len(pool) >= max_pool:
                continue
            seen.add(s)
            pool.append((v, "first" if k == 0 and v_i == 0 else "search" if v_i == 0 else "variant"))
    cands, rejected = [], []
    for i, (mv, src) in enumerate(pool):
        ver = verify_solution(scramble_moves, state, mv)
        rec = {"index": i, "moves": to_string(mv), "length": len(mv), "is_first": i == 0, "source": src,
               "verification": ver}
        (cands if ver["ok"] else rejected).append(rec)
    if not cands or not cands[0]["is_first"]:
        raise ValueError("the first solution does not solve the state in both models")
    return {"first": to_string(first), "first_length": len(first), "slack": slack, "max_length": max_len,
            "max_candidates": max_candidates, "timeout_s": timeout_s, "max_phase1_depth": max_phase1_depth,
            "search_found": len(found), "search_elapsed_s": round(elapsed, 4), "search_timed_out": timed_out,
            "reproducible": bool(first_reproducible and not timed_out), "variants": variants,
            "max_variants": max_variants, "max_pool": max_pool, "pool_truncated": len(seen) >= max_pool,
            "sources": _hist(c["source"] for c in cands), "candidates": cands,
            "rejected": rejected, "length_hist": _hist(c["length"] for c in cands)}


def _hist(xs) -> dict:
    out: dict = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return dict(sorted(out.items()))
