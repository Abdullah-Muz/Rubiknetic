"""Verdict-side ground truth: the 54 facelets of a posed S2 / S8 state, from the cube state alone (geometric route).

Never from estimator output, never from the executor's labels: the verdict re-derives the scramble from the trial's
``draw_seed`` (``cube_logic.random_scramble(SCRAMBLE_LEN, draw_seed)``), applies it to a solved
``cube_logic.GeometricCube`` (the exact-geometry model) and reads which home face's colour each facelet slot shows.

Facelet order: URFDLB net, row by row as each face is seen from outside (the ``perception.facelets`` /
Kociemba convention). This module carries its OWN copy of that layout (``_NET``); the tests check it against
``perception.facelets.SLOTS`` and the re-scorer's cubie route (``rescore.py``, a different algorithm) on many seeds.
In the cube frame (+x R, +y B, +z U) the whole-cube orientation of a posed state does not change the facelets: the
estimator reports the state in the cube frame of its commanded pose (D47 render scripts: label = cube_logic state).
"""
from __future__ import annotations

import numpy as np

from rubiknetic.cube_logic import GeometricCube, random_scramble, to_string

FACE_ORDER = "URFDLB"
# face: (outward normal, "up" direction of the net view, "right" direction of the net view)
_NET = {
    "U": ((0, 0, 1), (0, 1, 0), (1, 0, 0)),
    "R": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "F": ((0, -1, 0), (0, 0, 1), (1, 0, 0)),
    "D": ((0, 0, -1), (0, -1, 0), (1, 0, 0)),
    "L": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "B": ((0, 1, 0), (0, 0, 1), (-1, 0, 0)),
}
_FACE_OF_NORMAL = {v[0]: k for k, v in _NET.items()}


def slots() -> list[tuple[str, tuple[int, int, int]]]:
    out = []
    for f in FACE_ORDER:
        n, up, right = (np.array(v) for v in _NET[f])
        for row in (1, 0, -1):            # top row first
            for col in (-1, 0, 1):        # left to right
                out.append((f, tuple(int(x) for x in n + row * up + col * right)))
    return out


SLOTS = tuple(slots())
assert len(set(SLOTS)) == 54


def facelets_of(g: GeometricCube) -> str:
    where = {tuple(int(x) for x in g.positions[i]): i for i in range(26)}
    out = []
    for f, p in SLOTS:
        i = where[p]
        home_normal = g.rotations[i].T @ np.array(_NET[f][0])
        out.append(_FACE_OF_NORMAL[tuple(int(x) for x in home_normal)])
    return "".join(out)


def scramble(draw_seed: int, length: int) -> list:
    return random_scramble(length, int(draw_seed))


def scramble_string(draw_seed: int, length: int) -> str:
    return to_string(scramble(draw_seed, length))


def truth_facelets(draw_seed: int, length: int) -> str:
    """Ground truth of a posed state with scramble seed ``draw_seed``."""
    return facelets_of(GeometricCube().apply_all(scramble(draw_seed, length)))
