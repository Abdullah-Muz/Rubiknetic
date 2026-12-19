"""54-facelet indexing and conversion to / validation by the independent cube oracle (``rubiknetic.cube_logic``).

Facelet order (URFDLB net order, the convention of the common "facelet string"): for each face in U, R, F, D, L, B,
nine facelets read row by row (top row first, left to right) as the face is seen from outside the cube in the
standard net:

  U: seen from above,  up = B (+y), right = R (+x)
  R: seen from +x,     up = U (+z), right = B (+y)
  F: seen from -y,     up = U (+z), right = R (+x)
  D: seen from below,  up = F (-y), right = R (+x)
  L: seen from -x,     up = U (+z), right = F (-y)
  B: seen from +y,     up = U (+z), right = L (-x)

Cube frame and face normals are ``cube_logic.notation.FACE_NORMAL`` (+x R, +y B, +z U). A facelet's value is a face
letter naming the HOME face of the colour shown there (the design scheme maps colour <-> face; in the cube frame the
centre facelets show their own face). The conversion to a ``GeometricCube`` is written here from cube_logic's public
geometry (positions in {-1,0,1}^3, integer rotations); legality is then judged only by cube_logic's own checks
(``check_legal_assembly``, ``geometric_to_cubie``, ``invariant_violations``).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

import numpy as np

from rubiknetic.cube_logic import HOME_POSITIONS, CubieCube, GeometricCube, geometric_to_cubie
from rubiknetic.cube_logic.notation import FACE_NORMAL, FACES

UNKNOWN = "?"

_UP_RIGHT = {
    "U": ((0, 1, 0), (1, 0, 0)),
    "R": ((0, 0, 1), (0, 1, 0)),
    "F": ((0, 0, 1), (1, 0, 0)),
    "D": ((0, -1, 0), (1, 0, 0)),
    "L": ((0, 0, 1), (0, -1, 0)),
    "B": ((0, 0, 1), (-1, 0, 0)),
}
_NORMAL_FACE = {v: k for k, v in FACE_NORMAL.items()}


def _slots() -> list[tuple[str, tuple[int, int, int]]]:
    out = []
    for f in FACES:
        n = np.array(FACE_NORMAL[f])
        up, right = (np.array(v) for v in _UP_RIGHT[f])
        for r in range(3):
            for c in range(3):
                p = n + (c - 1) * right + (1 - r) * up
                out.append((f, tuple(int(v) for v in p)))
    return out


#: (face, slot position in {-1,0,1}^3) for the 54 facelets, in URFDLB net order.
SLOTS: tuple[tuple[str, tuple[int, int, int]], ...] = tuple(_slots())
SLOT_INDEX = {s: i for i, s in enumerate(SLOTS)}
CENTRE_INDICES = tuple(i for i, (_, p) in enumerate(SLOTS) if np.count_nonzero(p) == 1)
SOLVED_FACELETS = tuple(f for f, _ in SLOTS)
assert len(SLOTS) == 54 and len(set(SLOTS)) == 54


def to_string(facelets) -> str:
    return "".join(facelets)


def from_geometric(g: GeometricCube) -> list[str]:
    """Facelets shown by a cube_logic GeometricCube (cube frame)."""
    at = {tuple(int(v) for v in g.positions[i]): i for i in range(26)}
    out = []
    for f, p in SLOTS:
        n_home = g.rotations[at[p]].T @ np.array(FACE_NORMAL[f])
        out.append(_NORMAL_FACE[tuple(int(v) for v in n_home)])
    return out


def _rot_from_pairs(src: list[np.ndarray], dst: list[np.ndarray]) -> np.ndarray:
    a = np.column_stack([src[0], src[1], np.cross(src[0], src[1])])
    b = np.column_stack([dst[0], dst[1], np.cross(dst[0], dst[1])])
    return (b @ a.T).astype(int)


def to_geometric(facelets) -> tuple[GeometricCube | None, list[str]]:
    """Assemble a GeometricCube from 54 facelet letters. Returns (cube or None, problems).

    Problems found here are structural (unknown facelet, a sticker set that is no cubie, a mirrored corner, a centre
    not showing its own face, a duplicated cubie). A returned cube is then judged by cube_logic in ``validate``."""
    f = list(facelets)
    problems: list[str] = []
    if len(f) != 54:
        return None, [f"expected 54 facelets, got {len(f)}"]
    if any(x not in FACES for x in f):
        return None, [f"{sum(x not in FACES for x in f)} facelet(s) unknown or not a face letter"]
    for i in CENTRE_INDICES:
        if f[i] != SLOTS[i][0]:
            problems.append(f"centre {SLOTS[i][0]} shows {f[i]} (cube pose / frame inconsistent)")
    if problems:
        return None, problems
    stickers: dict[tuple[int, int, int], list[tuple[np.ndarray, np.ndarray]]] = {}
    for i, (face, p) in enumerate(SLOTS):
        if np.count_nonzero(p) == 1:
            continue
        stickers.setdefault(p, []).append((np.array(FACE_NORMAL[face]), np.array(FACE_NORMAL[f[i]])))
    index = {h: k for k, h in enumerate(HOME_POSITIONS)}
    pos = np.array(HOME_POSITIONS, dtype=int)
    rot = np.repeat(np.eye(3, dtype=int)[None], 26, axis=0)
    placed: dict[int, tuple[int, int, int]] = {}
    for slot, st in stickers.items():
        cols = [c for _, c in st]
        home = tuple(int(v) for v in np.sum(cols, axis=0))
        axes = [int(np.argmax(np.abs(c))) for c in cols]
        if len(set(axes)) != len(cols) or home not in index:
            problems.append(f"slot {slot}: colours {[_NORMAL_FACE[tuple(c)] for c in cols]} are no cubie")
            continue
        r = _rot_from_pairs([cols[0], cols[1]], [st[0][0], st[1][0]])
        if any(not np.array_equal(r @ c, n) for n, c in st) or round(np.linalg.det(r)) != 1:
            problems.append(f"slot {slot}: mirrored / impossible sticker arrangement")
            continue
        k = index[home]
        if k in placed:
            problems.append(f"cubie {home} appears twice (slots {placed[k]} and {slot})")
            continue
        placed[k] = slot
        pos[k] = slot
        rot[k] = r
    if problems:
        return None, problems
    return GeometricCube(pos, rot), []


def _cubie_candidates():
    """For every non-centre slot position: the list of (home position, letters per sticker slot) placements of every
    cubie of the same kind in every proper orientation (a rotation mapping the home's sticker normals onto the slot's
    normals). Built from cube_logic's public geometry only."""
    normals_at: dict[tuple[int, int, int], list[tuple[int, np.ndarray]]] = {}
    for i, (face, p) in enumerate(SLOTS):
        if np.count_nonzero(p) > 1:
            normals_at.setdefault(p, []).append((i, np.array(FACE_NORMAL[face])))
    homes = [h for h in HOME_POSITIONS if np.count_nonzero(h) > 1]
    rots = []
    for perm in ((0, 1, 2), (1, 2, 0), (2, 0, 1), (0, 2, 1), (2, 1, 0), (1, 0, 2)):
        for sg in itertools.product((1, -1), repeat=3):
            r = np.zeros((3, 3), int)
            for row, (col, s) in enumerate(zip(perm, sg)):
                r[row, col] = s
            if round(np.linalg.det(r)) == 1:
                rots.append(r)
    out = {}
    for p, st in normals_at.items():
        cands = []
        for h in homes:
            if np.count_nonzero(h) != np.count_nonzero(p):
                continue
            for r in rots:
                if not np.array_equal(r @ np.array(h), np.array(p)):
                    continue
                letters = []
                for idx, n in st:
                    letters.append(_NORMAL_FACE[tuple(int(v) for v in r.T @ n)])
                cands.append((h, tuple(idx for idx, _ in st), tuple(letters)))
        out[p] = cands
    return out


_CANDIDATES = None


def legal_completions(facelets, limit: int = 2, domains: dict | None = None) -> list[str]:
    """Legal 54-letter states agreeing with every known facelet ("?" = unknown), at most ``limit`` of them.

    Candidates are enumerated at cubie level (each slot position takes a not-yet-used cubie of its kind in a proper
    orientation consistent with its known stickers; backtracking), and every candidate is judged by ``validate``
    (cube_logic's checks). Centres must be known or are set to their own face. Exact: no candidate is skipped.
    ``domains`` (D47 step 7): optional {facelet index: allowed letters} restricting some unknown facelets to a subset
    of colours (e.g. a clipped sample that can only be orange or yellow); other unknowns may take any colour."""
    global _CANDIDATES
    if _CANDIDATES is None:
        _CANDIDATES = _cubie_candidates()
    f = list(facelets)
    for i in CENTRE_INDICES:
        if f[i] == UNKNOWN:
            f[i] = SLOTS[i][0]
        elif f[i] != SLOTS[i][0]:
            return []
    options = []
    for p, cands in _CANDIDATES.items():
        ok = [c for c in cands if all(f[i] == L or (f[i] == UNKNOWN and (not domains or i not in domains
                                                                      or L in domains[i]))
                                      for i, L in zip(c[1], c[2]))]
        if not ok:
            return []
        options.append(ok)
    options.sort(key=len)                     # most constrained positions first
    found: list[str] = []
    used: set = set()
    cur = list(f)

    def rec(k: int) -> bool:
        if k == len(options):
            if validate(cur).legal:
                found.append("".join(cur))
                return len(found) >= limit
            return False
        for h, idxs, letters in options[k]:
            if h in used:
                continue
            used.add(h)
            saved = [cur[i] for i in idxs]
            for i, L in zip(idxs, letters):
                cur[i] = L
            stop = rec(k + 1)
            for i, s in zip(idxs, saved):
                cur[i] = s
            used.discard(h)
            if stop:
                return True
        return False

    rec(0)
    return found


@dataclass
class Validation:
    legal: bool
    state: CubieCube | None
    problems: list[str] = field(default_factory=list)


def validate(facelets) -> Validation:
    """Independent legality judgement of 54 facelets by cube_logic (assembly, then group invariants)."""
    g, problems = to_geometric(facelets)
    if g is None:
        return Validation(False, None, problems)
    problems = list(g.check_legal_assembly())
    if problems:
        return Validation(False, None, problems)
    state = geometric_to_cubie(g)
    problems = list(state.invariant_violations())
    return Validation(not problems, state if not problems else None, problems)
