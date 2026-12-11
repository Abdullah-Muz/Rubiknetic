"""Two-phase solver (src/rubiknetic/cube_solve/solver.py; G6 preparation, UNSCORED).

Every returned solution is checked by applying it, never by trusting the solver: (1) with CubieCube's move
application, and (2) independently of cubie.py's move tables, with the exact-geometry model (GeometricCube), the
solver's input itself being derived from the geometric model through convert.py.

Long batch: set RUBIKNETIC_SLOW=1.
"""

from __future__ import annotations

import os
import time

import numpy as np
import pytest

from rubiknetic.cube_logic.convert import geometric_to_cubie
from rubiknetic.cube_logic.cubie import SOLVED, CubieCube
from rubiknetic.cube_logic.geometric import GeometricCube
from rubiknetic.cube_logic.notation import ALL_MOVES, Move, parse, to_string
from rubiknetic.cube_logic.scramble import random_scramble
from rubiknetic.cube_solve import solver as S

SEED0 = 600000                      # offline test draws (cube_logic.scramble only; not simulation seeds)
SLOW = pytest.mark.skipif(os.environ.get("RUBIKNETIC_SLOW") != "1", reason="long batch; set RUBIKNETIC_SLOW=1")


def _geom_solved_after(scramble: list[Move], solution: list[Move]) -> bool:
    return GeometricCube().apply_all(scramble).apply_all(solution).is_solved()


# ------------------------------------------------------------------ tables and coordinates


def test_tables_build_and_depths():
    T = S.tables()
    assert T.build_s > 0
    d = T.stats["max_depth"]
    # Distances are bounded by the phase depth limits used in the search (phase 1 <= 12, phase 2 <= 18).
    assert 1 <= d["p1_twist_slice"] <= 12 and 1 <= d["p1_flip_slice"] <= 12
    assert 1 <= d["p2_cperm_sperm"] <= 18 and 1 <= d["p2_udep_sperm"] <= 18
    assert len(T.p1_twist_slice) == S.N_TWIST * S.N_SLICE
    assert len(T.p2_udep_sperm) == S.N_UDEP * S.N_SPERM


def test_phase2_move_set():
    names = sorted(str(S.index_to_move(m)) for m in S.PHASE2_MOVES)
    assert names == sorted(["U", "U2", "U'", "D", "D2", "D'", "R2", "L2", "F2", "B2"])


def test_index_to_move_covers_all_moves():
    assert {S.index_to_move(m) for m in range(S.N_MOVES)} == set(ALL_MOVES)


@pytest.mark.parametrize("seed", range(5))
def test_move_tables_agree_with_cubie_moves(seed):
    """Table lookups equal the coordinates of the cube after CubieCube.apply, on random cubes."""
    T = S.tables()
    rng = np.random.default_rng(SEED0 + 900 + seed)
    c = SOLVED.apply_all(random_scramble(30, SEED0 + 900 + seed))
    for m in range(S.N_MOVES):
        c2 = c.apply(S.index_to_move(m))
        assert T.twist_mv[S.twist_coord(c) * 18 + m] == S.twist_coord(c2)
        assert T.flip_mv[S.flip_coord(c) * 18 + m] == S.flip_coord(c2)
        assert T.slice_mv[S.slice_coord(c) * 18 + m] == S.slice_coord(c2)
    # Phase 2: a random G1 element (built from G1 moves only).
    g = SOLVED
    for _ in range(25):
        g = g.apply(S.index_to_move(int(rng.choice(S.PHASE2_MOVES))))
    cp, ud, sp = S.phase2_coords(g)
    for m in S.PHASE2_MOVES:
        cp2, ud2, sp2 = S.phase2_coords(g.apply(S.index_to_move(m)))
        assert (T.cperm_mv[cp * 18 + m], T.udep_mv[ud * 18 + m], T.sperm_mv[sp * 18 + m]) == (cp2, ud2, sp2)


def test_pruning_tables_are_admissible_on_short_scrambles():
    """A pruning value never exceeds the length of a known solution (the inverse scramble)."""
    T = S.tables()
    for j in range(40):
        L = 1 + j % 8
        sc = random_scramble(L, SEED0 + 800 + j)
        c = SOLVED.apply_all(sc)
        t, f, s = S.twist_coord(c), S.flip_coord(c), S.slice_coord(c)
        assert T.p1_twist_slice[t * S.N_SLICE + s] <= L
        assert T.p1_flip_slice[f * S.N_SLICE + s] <= L


def test_phase2_coords_reject_non_g1():
    with pytest.raises(ValueError):
        S.phase2_coords(SOLVED.apply(Move("R", 1)))


# ------------------------------------------------------------------ trivial cases


def test_solved_cube_gives_empty_solution():
    r = S.solve(SOLVED)
    assert r.status == "solved" and r.moves == [] and r.length == 0


@pytest.mark.parametrize("move", ALL_MOVES, ids=str)
def test_single_move_solved_by_its_inverse(move):
    r = S.solve(SOLVED.apply(move), target_length=1)
    assert r.status == "solved" and r.moves == [move.inverse()]
    assert _geom_solved_after([move], r.moves)


@pytest.mark.parametrize("j", range(12))
def test_short_sequences_solved_no_longer_than_their_inverse(j):
    L = 2 + j % 5
    sc = random_scramble(L, SEED0 + 700 + j)
    r = S.solve(SOLVED.apply_all(sc), target_length=L, timeout_s=30.0)
    assert r.status == "solved" and r.length <= L, (to_string(sc), r)
    assert SOLVED.apply_all(sc).apply_all(r.moves).is_solved()
    assert _geom_solved_after(sc, r.moves)


def test_known_sequence_solved_within_its_length():
    sc = parse("R U R' U' F2 D L' B2")
    r = S.solve(SOLVED.apply_all(sc), target_length=8, timeout_s=30.0)
    assert r.status == "solved" and r.length <= 8
    assert _geom_solved_after(sc, r.moves)


# ------------------------------------------------------------------ random legal scrambles, independent checks


@pytest.mark.parametrize("j", range(15))
def test_random_scramble_solution_verified_by_both_models(j):
    sc = random_scramble(25, SEED0 + j)
    g = GeometricCube().apply_all(sc)
    cube = geometric_to_cubie(g)                    # input derived from the geometric model
    assert cube == SOLVED.apply_all(sc)
    r = S.solve(cube, max_length=30, target_length=22, timeout_s=20.0)
    assert r.status == "solved", r
    assert r.length == len(r.moves) <= 30
    assert all(isinstance(m, Move) for m in r.moves)
    assert parse(to_string(r.moves)) == r.moves
    assert cube.apply_all(r.moves).is_solved()                    # model B (cubie tables)
    assert g.apply_all(r.moves).is_solved(ignore_centers=True)    # model A (exact geometry), independent of BASIC
    for a, b in zip(r.moves, r.moves[1:]):                        # no same-face repeats in a returned solution
        assert a.face != b.face


def test_solve_is_deterministic():
    c = SOLVED.apply_all(random_scramble(25, SEED0 + 50))
    a = S.solve(c, target_length=22, timeout_s=20.0)
    b = S.solve(c, target_length=22, timeout_s=20.0)
    if not (a.timed_out or b.timed_out):
        assert a.moves == b.moves


def test_solve_many_distinct_and_verified():
    sc = random_scramble(25, SEED0 + 60)
    c = SOLVED.apply_all(sc)
    sols = S.solve_many(c, max_length=24, max_solutions=5, timeout_s=20.0)
    assert 1 <= len(sols) <= 5
    assert len({tuple(s) for s in sols}) == len(sols)
    for s in sols:
        assert len(s) <= 24
        assert _geom_solved_after(sc, s)


# ------------------------------------------------------------------ illegal input


def _with(c: CubieCube, **kw) -> CubieCube:
    d = {"cp": c.cp, "co": c.co, "ep": c.ep, "eo": c.eo}
    d.update(kw)
    return CubieCube(**d)


@pytest.mark.parametrize(
    "bad",
    [
        _with(SOLVED, co=(1, 0, 0, 0, 0, 0, 0, 0)),                                   # single twisted corner
        _with(SOLVED, eo=(1,) + (0,) * 11),                                          # single flipped edge
        _with(SOLVED, ep=(1, 0) + tuple(range(2, 12))),                              # two edges swapped (parity)
        _with(SOLVED, cp=(1, 0) + tuple(range(2, 8))),                               # two corners swapped
        _with(SOLVED, cp=(0, 0) + tuple(range(2, 8))),                               # not a permutation
        _with(SOLVED, co=(3, 0, 0, 0, 0, 0, 0, 0)),                                  # out-of-range twist value
        _with(SOLVED, ep=tuple(range(11))),                                          # wrong length
    ],
    ids=["twist", "flip", "edge-swap", "corner-swap", "not-perm", "co-range", "length"],
)
def test_illegal_cube_rejected(bad):
    with pytest.raises(ValueError):
        S.solve(bad)
    with pytest.raises(ValueError):
        S.solve_many(bad, max_length=20)


def test_non_cube_rejected():
    with pytest.raises(TypeError):
        S.solve("R U")  # type: ignore[arg-type]


def test_bad_bounds_rejected():
    with pytest.raises(ValueError):
        S.solve(SOLVED.apply(Move("R", 1)), timeout_s=0.0)
    with pytest.raises(ValueError):
        S.solve(SOLVED.apply(Move("R", 1)), max_length=-1)


# ------------------------------------------------------------------ bounds respected


def test_max_length_too_small_gives_not_found():
    c = SOLVED.apply_all(random_scramble(12, SEED0 + 70))
    r = S.solve(c, max_length=3, timeout_s=20.0)
    assert r.status == "not_found" and r.moves is None and not r.timed_out


def test_phase1_depth_bound_gives_not_found():
    c = SOLVED.apply(Move("R", 1))                   # not in G1: needs a phase-1 move
    r = S.solve(c, max_phase1_depth=0)
    assert r.status == "not_found" and not r.timed_out


def test_time_bound_respected():
    c = SOLVED.apply_all(random_scramble(25, SEED0 + 80))
    S.tables()                                       # exclude the one-off table build from the timing
    t0 = time.perf_counter()
    r = S.solve(c, max_length=30, target_length=0, timeout_s=0.2)   # target 0 is unreachable: runs to the bound
    wall = time.perf_counter() - t0
    assert r.timed_out
    assert wall < 0.2 + 1.0                          # generous margin for a shared host
    if r.status == "solved":
        assert c.apply_all(r.moves).is_solved()


def test_returned_length_never_exceeds_max_length():
    for j in range(5):
        c = SOLVED.apply_all(random_scramble(25, SEED0 + 90 + j))
        r = S.solve(c, max_length=23, timeout_s=5.0)
        assert r.status == "not_found" or (r.length <= 23 and c.apply_all(r.moves).is_solved())


# ------------------------------------------------------------------ long batch (opt-in)


@SLOW
def test_batch_100_scrambles_target_20():
    lengths = []
    for j in range(100):
        sc = random_scramble(30, SEED0 + 1000 + j)
        g = GeometricCube().apply_all(sc)
        r = S.solve(geometric_to_cubie(g), max_length=30, target_length=20, timeout_s=30.0)
        assert r.status == "solved"
        assert g.apply_all(r.moves).is_solved()
        lengths.append(r.length)
    assert max(lengths) <= 30
