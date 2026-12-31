"""Reviewer's own check of ``rubiknetic.g6.reading_solver`` (2026-12-24). Symbolic only, no MuJoCo. The cube model here is written from nothing: 54 stickers as
points in space, a turn is a rotation. No helper of the solver's author is used; the scrambles come from ``random.Random`` with a text, so no project seed is used.

  python -B reading_solver_check.py directions | walk10 N FROM | uniform N FROM | repeat
"""
from __future__ import annotations

import random
import sys
import time

sys.modules["mujoco"] = None

from rubiknetic.cube_logic import SOLVED, parse  # noqa: E402
from rubiknetic.g6 import reading_solver as RS  # noqa: E402

NORMAL = {"U": (0, 1, 0), "D": (0, -1, 0), "R": (1, 0, 0), "L": (-1, 0, 0), "F": (0, 0, 1), "B": (0, 0, -1)}
STICKERS = [((x, y, z), n) for n in NORMAL.values() for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x * n[0] + y * n[1] + z * n[2] == 1]


def rotate(v, n):
    """A quarter turn, clockwise seen from outside along ``n``."""
    dot = sum(a * b for a, b in zip(v, n))
    cross = (n[1] * v[2] - n[2] * v[1], n[2] * v[0] - n[0] * v[2], n[0] * v[1] - n[1] * v[0])
    return tuple(a * dot - c for a, c in zip(n, cross))


def undone(moves: str) -> bool:
    """Do these turns, made on a solved cube, give a solved cube?"""
    at = list(STICKERS)
    for m in moves.split():
        n = NORMAL[m[0]]
        for _ in range({"": 1, "2": 2, "'": 3}[m[1:]]):
            at = [(rotate(p, n), rotate(q, n)) if sum(a * b for a, b in zip(p, n)) == 1 else (p, q) for p, q in at]
    return at == STICKERS


def scramble(k: int, name: str) -> str:
    r, out = random.Random(f"g6 reviewer {name}"), []
    while len(out) < k:
        f = r.choice("URFDLB")
        if not (out and out[-1][0] == f or len(out) > 1 and out[-2][0] == f and "URFDLB".index(out[-1][0]) % 3 == "URFDLB".index(f) % 3):
            out.append(f + r.choice(("", "2", "'")))
    return " ".join(out)


def state(moves: str):
    return SOLVED.apply_all(parse(moves))


def text(moves) -> str:
    return " ".join(str(m) for m in moves)


def main(what: str, n: int = 0, first: int = 0) -> None:
    assert undone("R U R' U' " * 6) and undone("R L' F2 B2 R L' D R L' F2 B2 R L' U'") is not undone("R U") and not undone("R U R' U'")
    t0 = time.perf_counter()
    if what == "directions":
        found = [0] * 6
        for i in range(12):
            s = scramble(28, f"direction {i}")
            for d in range(6):
                moves, _ = RS._in_direction(state(s), d, 100_000)
                if moves is not None:
                    found[d] += 1
                    assert len(moves) <= 20 and undone(s + " " + text(moves)), (i, d)
        print("right solutions by direction:", found, "of 12 states each, none wrong")
    elif what == "repeat":
        """The old solver first (ordinary counter, real clock), then the new one, in one process, in two orders."""
        from rubiknetic.cube_solve.solver import solve
        ss = [scramble(28, f"repeat {i}") for i in range(4)] + [scramble(9, f"repeat {i}") for i in range(4)]
        a = [RS.solve_reading(state(s), 100_000, 300_000) for s in ss]
        for s in ss:
            solve(state(s), timeout_s=0.5, target_length=18)
        b = [RS.solve_reading(state(s), 100_000, 300_000) for s in reversed(ss)][::-1]
        print("same:", a == b, [x.steps for x in a])
    else:
        rows = []
        for i in range(first, first + n):
            if time.perf_counter() - t0 > 90:
                break
            s = scramble(10 if what == "walk10" else 60, f"{what} {i}")
            r = RS.solve_reading(state(s), 3_000_000, 6_000_000)
            assert r.moves is None or undone(s + " " + text(r.moves)), i
            rows.append((None if r.moves is None else len(r.moves), r.short_steps, r.long_steps, r.direction))
        ls = [x[0] for x in rows]
        print(what, "from", first, "states", len(rows), "without a solution", ls.count(None), "lengths", {k: ls.count(k) for k in sorted(set(ls), key=str)},
              "most first steps", max(x[1] for x in rows), "most second steps", max(x[2] for x in rows), "directions", {d: [x[3] for x in rows].count(d) for d in range(6)})
    print(round(time.perf_counter() - t0), "s")


if __name__ == "__main__":
    main(sys.argv[1], *(int(x) for x in sys.argv[2:]))
