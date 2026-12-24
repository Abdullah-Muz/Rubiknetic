"""Solver for the G6 camera route (choice K; UNSCORED; PROPOSAL; pure Python, no MuJoCo; not connected to the runner).

Input: the cube state that was read, and two limits. Output: a solution or "no solution within the limit", and the steps used. The rule is the
same for every solve and is never told a stage, a seed or the length of a scramble:

  1. look for a solution of at most ``SHORT_TURNS`` = 10 turns, for at most ``short_limit`` search steps;
  2. if none was found, look for one of at most ``LONG_TURNS`` = 20 turns, for at most ``long_limit`` search steps. The same search is made in six
     directions, one after the other, each for at most one sixth of ``long_limit``: the cube as it is, turned once and twice about the corner URF
     (U -> R -> F -> U), and the same three for the inverse state. The search prefers one axis of the cube, so a state that is hard in one direction
     is often easy in another. A solution of a turned or inverse state is written back as a solution of the state that was read.

The first solution found is returned. It need not be the shortest.

**One search step** is one call of ``p1`` or ``p2`` inside ``cube_solve.solver._search``: one visit of one position of the search tree, in phase 1 or
phase 2. The starting position of every deepening round counts, and a position reached again in a later round counts again. A neighbour that the
distance tables or the move order rule out is not visited and does not count. This is exactly one increment of ``counter["nodes"]`` there. A
search with limit N makes at most N steps; the step N + 1 is refused before it does anything. So one search finds a solution if and only if it
would find it, run without a limit, within its first N steps.

Why the result depends on the state and the limits alone (``FACT``, code read): the tables and the search are those of ``cube_solve.solver``,
imported and not changed. The search walks lists and tuples in a fixed order, and uses no set. That file's search looks at the clock at every
1024th step and compares it with a deadline; here the deadline is infinite, so the comparison is always false. Its table builder also notes how
long it took; nothing reads that here. The tables are computed the same way in every process; no file holds them.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..cube_logic.cubie import CubieCube
from ..cube_logic.notation import Move, invert, to_string
from ..cube_solve.solver import _check_input, _search, index_to_move, tables
from .cube import inverse

SHORT_TURNS, LONG_TURNS = 10, 20
DIRECTIONS = 6                         # turned 0, 1, 2 times; then the same for the inverse state
SOLVED, NO_SOLUTION = "SOLVED", "NO_SOLUTION_WITHIN_LIMIT"
_NEVER = float("inf")

# The whole cube turned by 120 degrees about the corner URF, as a cubie state, and its inverse. For every face turn m:
# TURN^-1 * m * TURN is the same turn of the next face in U -> R -> F -> U, D -> L -> B -> D. The tests check this for all 18 turns.
_TURN = CubieCube((0, 4, 5, 1, 3, 7, 6, 2), (1, 2, 1, 2, 2, 1, 2, 1), (1, 8, 5, 9, 3, 11, 7, 10, 0, 4, 6, 2), (1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 1))
_TURN_BACK = inverse(_TURN)
_FACE_BACK = {"R": "U", "F": "R", "U": "F", "L": "D", "B": "L", "D": "B"}


class _LimitReached(Exception):
    pass


class _Steps(dict):
    """The step counter that ``_search`` increments; it refuses the step after the last allowed one."""

    def __init__(self, limit: int):
        super().__init__(nodes=0)
        self.limit = limit

    def __setitem__(self, key, value):
        if value > self.limit:
            raise _LimitReached
        super().__setitem__(key, value)


@dataclass(frozen=True)
class ReadingSolution:
    status: str                        # SOLVED or NO_SOLUTION
    moves: tuple[Move, ...] | None     # None if there is no solution; () for a cube that is already solved
    short_steps: int                   # steps used by the first search
    long_steps: int                    # steps used by the second search, all directions together (0 if it did not run)
    short_limit_reached: bool          # the first search was ended by its limit, not by having looked everywhere
    direction: int | None              # 0-5: the direction of the second search that found the solution

    @property
    def steps(self) -> int:
        return self.short_steps + self.long_steps

    def to_record(self) -> dict:
        """JSON-clean. ``solution`` is None without a solution and "" for a solved cube; the two are not the same."""
        return {"status": self.status, "solution": None if self.moves is None else to_string(list(self.moves)),
                "length": None if self.moves is None else len(self.moves), "steps": self.steps, "short_steps": self.short_steps,
                "long_steps": self.long_steps, "short_limit_reached": self.short_limit_reached, "direction": self.direction}


def _check_state(state: CubieCube) -> None:
    if not isinstance(state, CubieCube):
        raise TypeError("state must be a CubieCube")
    for part in (state.cp, state.co, state.ep, state.eo):
        if not isinstance(part, tuple) or any(type(v) is not int for v in part):
            raise TypeError("state must hold tuples of plain integers")
    _check_input(state)                # ValueError for a cube that cannot exist


def _first(state: CubieCube, turns: int, limit: int):
    """(moves or None, steps used, ended by the limit). The phase-1 depth is bounded by ``turns`` alone, so nothing but the limit cuts the search."""
    steps = _Steps(limit)
    search = _search(state, {"max": turns}, _NEVER, turns, steps, tables())
    try:
        found = next(search, None)
    except _LimitReached:
        return None, steps["nodes"], True
    finally:
        search.close()
    return None if found is None else [index_to_move(m) for m in found[0]], steps["nodes"], False


def _in_direction(state: CubieCube, direction: int, limit: int):
    """(solution of ``state`` or None, steps used) from the search in one direction."""
    turned, inverted = direction % 3, direction >= 3
    s = inverse(state) if inverted else state
    for _ in range(turned):
        s = _TURN_BACK.multiply(s).multiply(_TURN)
    moves, used, _cut = _first(s, LONG_TURNS, limit)
    if moves is None:
        return None, used
    for _ in range(turned):
        moves = [Move(_FACE_BACK[m.face], m.quarter_turns) for m in moves]
    return invert(moves) if inverted else moves, used


def solve_reading(state: CubieCube, short_limit: int, long_limit: int) -> ReadingSolution:
    """The solution of ``state`` under the rule in the module docstring. Raises for a state that cannot exist and for limits that are not
    positive integers (``long_limit``: a multiple of six); there are no default limits."""
    _check_state(state)
    if type(short_limit) is not int or short_limit < 1:
        raise ValueError("short_limit must be a positive integer")
    if type(long_limit) is not int or long_limit < DIRECTIONS or long_limit % DIRECTIONS:
        raise ValueError(f"long_limit must be a positive multiple of {DIRECTIONS}")
    moves, short, cut = _first(state, SHORT_TURNS, short_limit)
    if moves is not None:
        return ReadingSolution(SOLVED, tuple(moves), short, 0, False, None)
    total = 0
    for d in range(DIRECTIONS):
        moves, used = _in_direction(state, d, long_limit // DIRECTIONS)
        total += used
        if moves is not None:
            return ReadingSolution(SOLVED, tuple(moves), short, total, cut, d)
    return ReadingSolution(NO_SOLUTION, None, short, total, cut, None)
