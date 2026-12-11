"""Bounded two-phase solver: CubieCube -> face-turn sequence in this package's notation.

Method (two-phase reduction). Phase 1 searches for a move sequence that brings the cube into the subgroup
G1 = <U, D, R2, L2, F2, B2>; phase 2 then solves the cube using only G1's ten moves. The subgroup and the idea
of continuing the search for shorter total solutions follow H. Kociemba's description ("Two-Phase Algorithm Details",
https://kociemba.org/math/imptwophase.htm, accessed 2026-12-10). This module is written from that description;
no code from any published solver was used.

Coordinates (this module's own choice; a simpler variant than the one on that page, without symmetry reduction):
  phase 1: corner twist (3^7 = 2187), edge flip (2^11 = 2048), positions of the four UD-slice edges (C(12,4) = 495);
           goal twist = flip = 0 and the slice edges in the slice;
  phase 2: corner permutation (8! = 40320), permutation of the eight U/D edges (8!), slice-edge permutation (4! = 24).
Each phase uses IDA* with the maximum of two pruning tables (twist x slice, flip x slice; corners x slice perm,
U/D edges x slice perm), built by breadth-first search with numpy on first use and kept in memory (``tables()``).

All move tables are derived from ``cubie.BASIC``; returned solutions should be checked independently (the test suite
applies them with ``CubieCube`` and, separately, with ``GeometricCube``).

Bounds: ``max_length`` (no returned solution is longer), ``timeout_s`` (wall time; checked inside the search, so the
call returns, never hangs) and ``max_phase1_depth``. ``solve`` returns a ``SolveResult`` with status ``"solved"`` or
``"not_found"`` (no solution within the bounds). Illegal (unreachable) cubes raise ``ValueError``.
"""

from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field
from math import factorial

import numpy as np

from ..cube_logic.cubie import BASIC, CubieCube
from ..cube_logic.notation import FACES, Move

N_MOVES = 18                     # move index m = face_index * 3 + (quarter_turns - 1), faces in notation.FACES order
N_TWIST, N_FLIP, N_SLICE = 2187, 2048, 495
N_CPERM, N_UDEP, N_SPERM = 40320, 40320, 24
PHASE2_MOVES = tuple(m for m in range(N_MOVES) if FACES[m // 3] in ("U", "D") or m % 3 == 1)   # U*, D*, R2 L2 F2 B2
_FACE = [m // 3 for m in range(N_MOVES)]


def index_to_move(m: int) -> Move:
    return Move(FACES[m // 3], m % 3 + 1)


def _move_cubes() -> list[CubieCube]:
    out = []
    for m in range(N_MOVES):
        out.append(CubieCube().apply(index_to_move(m)))
    return out


# ------------------------------------------------------------------ coordinates (scalar, from a CubieCube)

def twist_coord(c: CubieCube) -> int:
    v = 0
    for i in range(7):
        v = 3 * v + c.co[i]
    return v


def flip_coord(c: CubieCube) -> int:
    v = 0
    for i in range(11):
        v = 2 * v + c.eo[i]
    return v


_COMBOS = list(itertools.combinations(range(12), 4))          # positions holding the slice edges (8..11)
_COMBO_INDEX = {cmb: i for i, cmb in enumerate(_COMBOS)}
_SLICE_GOAL = _COMBO_INDEX[(8, 9, 10, 11)]


def slice_coord(c: CubieCube) -> int:
    return _COMBO_INDEX[tuple(i for i in range(12) if c.ep[i] >= 8)]


def _perm_rank(p) -> int:
    """Lexicographic rank of a permutation of 0..n-1 (matches itertools.permutations order)."""
    n, r = len(p), 0
    for i in range(n):
        smaller = sum(1 for j in range(i + 1, n) if p[j] < p[i])
        r += smaller * factorial(n - 1 - i)
    return r


def phase2_coords(c: CubieCube) -> tuple[int, int, int]:
    """(corner perm, U/D edge perm, slice perm); defined only for cubes in G1 (checked)."""
    if any(e >= 8 for e in c.ep[:8]) or any(c.co) or any(c.eo):
        raise ValueError("cube is not in G1")
    return _perm_rank(c.cp), _perm_rank(c.ep[:8]), _perm_rank([e - 8 for e in c.ep[8:]])


# ------------------------------------------------------------------ table construction (vectorised)

def _rank_rows(P: np.ndarray) -> np.ndarray:
    """Vectorised lexicographic rank of each row of P (k x n permutations)."""
    k, n = P.shape
    r = np.zeros(k, dtype=np.int64)
    for i in range(n):
        smaller = (P[:, i + 1:] < P[:, i:i + 1]).sum(axis=1)
        r += smaller * factorial(n - 1 - i)
    return r


def _bfs(n_states: int, goal, step, moves) -> np.ndarray:
    """Distance table by breadth-first search; step(frontier, m) -> neighbour indices (vectorised)."""
    dist = np.full(n_states, -1, dtype=np.int8)
    dist[goal] = 0
    d = 0
    while True:
        frontier = np.flatnonzero(dist == d)
        if frontier.size == 0:
            break
        for m in moves:
            nb = step(frontier, m)
            new = nb[dist[nb] == -1]
            dist[new] = d + 1
        d += 1
    if (dist < 0).any():
        raise RuntimeError("pruning table BFS did not reach every coordinate")
    return dist


@dataclass
class Tables:
    twist_mv: list            # flattened [coord * 18 + m]
    flip_mv: list
    slice_mv: list
    cperm_mv: list            # flattened [coord * 18 + m]; only PHASE2_MOVES entries are valid (others -1)
    udep_mv: list
    sperm_mv: list
    p1_twist_slice: bytes     # [twist * 495 + slice]
    p1_flip_slice: bytes      # [flip * 495 + slice]
    p2_cperm_sperm: bytes     # [cperm * 24 + sperm]
    p2_udep_sperm: bytes      # [udep * 24 + sperm]
    build_s: float = 0.0
    stats: dict = field(default_factory=dict)


def build_tables() -> Tables:
    t0 = time.perf_counter()
    mc = _move_cubes()
    mcp = np.array([m.cp for m in mc])
    mco = np.array([m.co for m in mc])
    mep = np.array([m.ep for m in mc])
    meo = np.array([m.eo for m in mc])

    # twist: decode all 2187 coordinates to co arrays
    tw = np.arange(N_TWIST)
    CO = np.zeros((N_TWIST, 8), dtype=np.int64)
    v = tw.copy()
    for i in range(6, -1, -1):
        CO[:, i] = v % 3
        v //= 3
    CO[:, 7] = (-CO[:, :7].sum(axis=1)) % 3
    twist_mv = np.zeros((N_TWIST, N_MOVES), dtype=np.int64)
    w3 = 3 ** np.arange(6, -1, -1)
    for m in range(N_MOVES):
        new = (CO[:, mcp[m]] + mco[m]) % 3                       # co'[i] = co[b.cp[i]] + b.co[i]
        twist_mv[:, m] = new[:, :7] @ w3

    fl = np.arange(N_FLIP)
    EO = np.zeros((N_FLIP, 12), dtype=np.int64)
    v = fl.copy()
    for i in range(10, -1, -1):
        EO[:, i] = v % 2
        v //= 2
    EO[:, 11] = EO[:, :11].sum(axis=1) % 2
    flip_mv = np.zeros((N_FLIP, N_MOVES), dtype=np.int64)
    w2 = 2 ** np.arange(10, -1, -1)
    for m in range(N_MOVES):
        new = (EO[:, mep[m]] + meo[m]) % 2
        flip_mv[:, m] = new[:, :11] @ w2

    slice_mv = np.zeros((N_SLICE, N_MOVES), dtype=np.int64)
    for s, cmb in enumerate(_COMBOS):
        ep = [0] * 12
        others = iter(range(8))
        sl = iter(range(8, 12))
        for i in range(12):
            ep[i] = next(sl) if i in cmb else next(others)
        for m in range(N_MOVES):
            new = [ep[mep[m][i]] for i in range(12)]
            slice_mv[s, m] = _COMBO_INDEX[tuple(i for i in range(12) if new[i] >= 8)]

    P8 = np.array(list(itertools.permutations(range(8))), dtype=np.int64)
    P4 = np.array(list(itertools.permutations(range(4))), dtype=np.int64)
    cperm_mv = np.full((N_CPERM, N_MOVES), -1, dtype=np.int64)
    udep_mv = np.full((N_UDEP, N_MOVES), -1, dtype=np.int64)
    sperm_mv = np.full((N_SPERM, N_MOVES), -1, dtype=np.int64)
    EP_full = np.concatenate([P8, np.tile(np.arange(8, 12), (N_UDEP, 1))], axis=1)
    SP_full = np.concatenate([np.tile(np.arange(8), (N_SPERM, 1)), P4 + 8], axis=1)
    for m in PHASE2_MOVES:
        cperm_mv[:, m] = _rank_rows(P8[:, mcp[m]])
        ue = EP_full[:, mep[m]]
        assert (ue[:, :8] < 8).all() and (ue[:, 8:] >= 8).all()
        udep_mv[:, m] = _rank_rows(ue[:, :8])
        se = SP_full[:, mep[m]]
        sperm_mv[:, m] = _rank_rows(se[:, 8:] - 8)
    t_mv = time.perf_counter() - t0

    all_m = range(N_MOVES)
    p1a = _bfs(N_TWIST * N_SLICE, [_SLICE_GOAL],
               lambda f, m: twist_mv[f // N_SLICE, m] * N_SLICE + slice_mv[f % N_SLICE, m], all_m)
    p1b = _bfs(N_FLIP * N_SLICE, [_SLICE_GOAL],
               lambda f, m: flip_mv[f // N_SLICE, m] * N_SLICE + slice_mv[f % N_SLICE, m], all_m)
    p2a = _bfs(N_CPERM * N_SPERM, [0],
               lambda f, m: cperm_mv[f // N_SPERM, m] * N_SPERM + sperm_mv[f % N_SPERM, m], PHASE2_MOVES)
    p2b = _bfs(N_UDEP * N_SPERM, [0],
               lambda f, m: udep_mv[f // N_SPERM, m] * N_SPERM + sperm_mv[f % N_SPERM, m], PHASE2_MOVES)
    T = Tables(
        twist_mv.ravel().tolist(), flip_mv.ravel().tolist(), slice_mv.ravel().tolist(),
        cperm_mv.ravel().tolist(), udep_mv.ravel().tolist(), sperm_mv.ravel().tolist(),
        p1a.tobytes(), p1b.tobytes(), p2a.tobytes(), p2b.tobytes(),
    )
    T.build_s = time.perf_counter() - t0
    T.stats = {"move_tables_s": round(t_mv, 3), "build_s": round(T.build_s, 3),
               "max_depth": {"p1_twist_slice": int(p1a.max()), "p1_flip_slice": int(p1b.max()),
                             "p2_cperm_sperm": int(p2a.max()), "p2_udep_sperm": int(p2b.max())}}
    return T


_TABLES: Tables | None = None


def tables() -> Tables:
    """Process-wide tables, built on first use (deterministic; no file cache)."""
    global _TABLES
    if _TABLES is None:
        _TABLES = build_tables()
    return _TABLES


# ------------------------------------------------------------------ search

@dataclass
class SolveResult:
    status: str                        # "solved" or "not_found"
    moves: list[Move] | None           # best solution found (None if not found)
    length: int | None
    elapsed_s: float
    timed_out: bool                    # the time bound ended the search
    solutions_found: int               # improving solutions seen (solve) / distinct solutions (solve_many)
    phase1_length: int | None = None
    nodes: int = 0
    reason: str = ""


class _Timeout(Exception):
    pass


def _allowed_after(last: int, m: int) -> bool:
    """No two turns of one face in a row; of two opposite faces, only U before D, R before L, F before B."""
    if last < 0:
        return True
    fl, fm = _FACE[last], _FACE[m]
    return fl != fm and fl != fm + 3


def _check_input(cube: CubieCube) -> None:
    if not isinstance(cube, CubieCube):
        raise TypeError("cube must be a CubieCube")
    if len(cube.cp) != 8 or len(cube.co) != 8 or len(cube.ep) != 12 or len(cube.eo) != 12:
        raise ValueError("illegal cube: wrong array lengths")
    if any(not 0 <= x < 3 for x in cube.co) or any(x not in (0, 1) for x in cube.eo):
        raise ValueError("illegal cube: orientation values out of range")
    v = cube.invariant_violations()
    if v:
        raise ValueError("illegal (unreachable) cube: " + "; ".join(v))


def _search(cube: CubieCube, limit: dict, deadline: float, max_phase1_depth: int, counter: dict, T: Tables):
    """Generator of complete solutions (move indices, phase-1 length), each of length <= limit["max"] at the time it is
    found. The consumer may lower limit["max"] between yields. Raises _Timeout at the deadline."""
    tmv, fmv, smv = T.twist_mv, T.flip_mv, T.slice_mv
    cmv, umv, spv = T.cperm_mv, T.udep_mv, T.sperm_mv
    P1a, P1b, P2a, P2b = T.p1_twist_slice, T.p1_flip_slice, T.p2_cperm_sperm, T.p2_udep_sperm
    tw0, fl0, sl0 = twist_coord(cube), flip_coord(cube), slice_coord(cube)
    path1: list[int] = []
    path2: list[int] = []

    def tick():
        counter["nodes"] += 1
        if counter["nodes"] & 1023 == 0 and time.perf_counter() > deadline:
            raise _Timeout

    def p2(c, u, s, togo, last):
        """Depth-limited phase-2 search; True when path2 reaches the solved state with exactly `togo` moves left."""
        tick()
        if togo == 0:
            return c == 0 and u == 0 and s == 0
        for m in PHASE2_MOVES:
            if not _allowed_after(last, m):
                continue
            c2, u2, s2 = cmv[c * 18 + m], umv[u * 18 + m], spv[s * 18 + m]
            h = P2a[c2 * 24 + s2]
            h2 = P2b[u2 * 24 + s2]
            if h2 > h:
                h = h2
            if h >= togo:
                continue
            path2.append(m)
            if p2(c2, u2, s2, togo - 1, m):
                return True
            path2.pop()
        return False

    def phase2_from_path1():
        c = cube.apply_all([index_to_move(m) for m in path1])
        cp, ud, sp = phase2_coords(c)
        h0 = max(P2a[cp * 24 + sp], P2b[ud * 24 + sp])
        last = path1[-1] if path1 else -1
        for d2 in range(h0, limit["max"] - len(path1) + 1):
            path2.clear()
            if p2(cp, ud, sp, d2, last):
                return path1 + path2, len(path1)
        return None

    def p1(t, f, s, togo, last):
        tick()
        if togo == 0:
            if t == 0 and f == 0 and s == _SLICE_GOAL:
                # A phase-1 solution ending in a G1 move is a longer copy of a shorter one: skip it.
                if path1 and path1[-1] in PHASE2_MOVES:
                    return
                if len(path1) > limit["max"]:
                    return
                sol = phase2_from_path1()
                if sol is not None:
                    yield sol
            return
        for m in range(N_MOVES):
            if not _allowed_after(last, m):
                continue
            t2, f2, s2 = tmv[t * 18 + m], fmv[f * 18 + m], smv[s * 18 + m]
            h = P1a[t2 * N_SLICE + s2]
            h2 = P1b[f2 * N_SLICE + s2]
            if h2 > h:
                h = h2
            if h > togo - 1:
                continue
            path1.append(m)
            yield from p1(t2, f2, s2, togo - 1, m)
            path1.pop()

    h1 = max(P1a[tw0 * N_SLICE + sl0], P1b[fl0 * N_SLICE + sl0])
    for d1 in range(h1, max_phase1_depth + 1):
        if d1 > limit["max"]:
            return
        path1.clear()
        yield from p1(tw0, fl0, sl0, d1, -1)


def solve(cube: CubieCube, max_length: int = 30, timeout_s: float = 10.0, target_length: int | None = None,
          max_phase1_depth: int = 12) -> SolveResult:
    """Shortest solution found within the bounds (two-phase: not guaranteed optimal).

    The search keeps improving (each new solution shorter than the last) until a solution of length <=
    ``target_length`` is found, the phase-1 depth bound is exhausted, or ``timeout_s`` elapses. With the default
    ``target_length=None`` it stops at the first solution of length <= ``max_length``. Raises ValueError for an
    unreachable cube and TypeError for a non-CubieCube."""
    _check_input(cube)
    if max_length < 0 or timeout_s <= 0 or max_phase1_depth < 0:
        raise ValueError("bounds must be non-negative (timeout positive)")
    t0 = time.perf_counter()
    T = tables()
    deadline = t0 + timeout_s
    target = max_length if target_length is None else target_length
    if cube.is_solved():
        return SolveResult("solved", [], 0, time.perf_counter() - t0, False, 1, 0, 0, "already solved")
    limit = {"max": max_length}
    counter = {"nodes": 0}
    best, best_p1, n, timed_out = None, None, 0, False
    gen = _search(cube, limit, deadline, max_phase1_depth, counter, T)
    try:
        for sol, p1len in gen:
            if best is None or len(sol) < len(best):
                best, n, best_p1 = sol, n + 1, p1len
                if len(best) <= target:
                    break
                limit["max"] = len(best) - 1
    except _Timeout:
        timed_out = True
    finally:
        gen.close()
    el = time.perf_counter() - t0
    if best is None:
        why = "time bound reached" if timed_out else "no solution within max_length / max_phase1_depth"
        return SolveResult("not_found", None, None, el, timed_out, 0, None, counter["nodes"], why)
    return SolveResult("solved", [index_to_move(m) for m in best], len(best), el, timed_out, n, best_p1,
                       counter["nodes"], "target reached" if len(best) <= target else
                       ("time bound reached" if timed_out else "search exhausted"))


def solve_many(cube: CubieCube, max_length: int, max_solutions: int = 10, timeout_s: float = 10.0,
               max_phase1_depth: int = 12) -> list[list[Move]]:
    """Distinct solutions of length <= ``max_length`` in search order (one per phase-1 solution), up to
    ``max_solutions`` or ``timeout_s``. For choosing among alternatives with an external cost (e.g. robot handoffs)."""
    _check_input(cube)
    if cube.is_solved():
        return [[]]
    T = tables()
    t0 = time.perf_counter()
    out, seen = [], set()
    gen = _search(cube, {"max": max_length}, t0 + timeout_s, max_phase1_depth, {"nodes": 0}, T)
    try:
        for sol, _ in gen:
            key = tuple(sol)
            if key not in seen:
                seen.add(key)
                out.append([index_to_move(m) for m in sol])
                if len(out) >= max_solutions:
                    break
    except _Timeout:
        pass
    finally:
        gen.close()
    return out

