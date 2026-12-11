"""Facelet (sticker-colour) level of the logical cube: 54 facelets <-> ``CubieCube``.

Location: this module answers open question 11 of
``experiments/PHASE_5_G5_PLAN_DRAFT.md`` (validator location) *provisionally*;
it may be moved (e.g. to an experiment folder) at the user's decision. It is
written from ``cube_logic``'s own conventions and does not import or copy the
D27 colour reader (``experiments/D27_colour_reader``).

Facelet layout (the convention used everywhere in this module)
---------------------------------------------------------------
54 facelets in face order U, R, F, D, L, B (``notation.FACES``); face ``X``
owns indices ``9*k .. 9*k+8`` where ``k = FACES.index(X)``, so U = 0-8,
R = 9-17, F = 18-26, D = 27-35, L = 36-44, B = 45-53. Within a face the nine
facelets are numbered row by row, left to right, ``X1 .. X9`` (index
``9*k + 3*row + col``), as seen on this unfolded net::

                 U1 U2 U3
                 U4 U5 U6
                 U7 U8 U9
       L1 L2 L3  F1 F2 F3  R1 R2 R3  B1 B2 B3
       L4 L5 L6  F4 F5 F6  R4 R5 R6  B4 B5 B6
       L7 L8 L9  F7 F8 F9  R7 R8 R9  B7 B8 B9
                 D1 D2 D3
                 D4 D5 D6
                 D7 D8 D9

This is the facelet layout and URFDLB string order of H. Kociemba's two-phase
solver as documented in the README ("Cube string notation") of
https://github.com/muodov/kociemba (accessed 2026-12-10; GPL-2.0 -- only the
*convention* is used here, no code is taken from it). The solved cube is the
string ``"U"*9 + "R"*9 + "F"*9 + "D"*9 + "L"*9 + "B"*9``.

Geometrically, in the cube frame of ``notation.py`` (+x = R, +y = B, +z = U),
facelet ``(row, col)`` of face X sits at lattice slot
``n_X + (col-1)*right_X + (row-1)*down_X`` where (``_NET_AXES``):

    U: right +x, down -y (toward F)      D: right +x, down +y (toward B)
    F: right +x, down -z                 B: right -x, down -z
    R: right +y, down -z                 L: right -y, down -z

Every face is therefore seen from outside the cube (``right x down = -n``;
checked at import). So U1 = ULB corner, U9 = URF corner, D1 = DLF corner.
``FACELET_POSITION[i]`` gives ``(face, slot position)`` for every index.

Mapping to D27's ordering (documented, not imported): D27 uses the same face
order, but within a face lists slots in lexicographic (x, y, z) order of the
slot position. The D27 index of facelet ``i`` here is therefore its rank in
``sorted(range(54), key=lambda i: (FACES.index(face_i), pos_i))``.

Cubie conventions (identical to ``convert.py`` / ``cubie.py``)
---------------------------------------------------------------
Corner slot ``CORNERS[i]`` (e.g. "URF") owns the facelets of its letters in
name order (U9, R1, F3 for URF); edge slot ``EDGES[i]`` likewise (U6, R2 for
UR). A corner's twist ``co`` is the index, in that name-ordered list, of the
facelet showing the cubie's U/D colour; an edge's flip ``eo`` is 0 iff the
cubie's first-letter colour is on the slot's first-letter facelet. This is the
rule ``convert.geometric_to_cubie`` uses, and the test suite checks that both
converters agree on states produced by the geometric model.

Colours and whole-cube orientation
----------------------------------
Input facelets are arbitrary hashable colour labels (e.g. "white" or "U"), or
``None`` for UNKNOWN. Faces are named by the centre colours: the colour shown
by the centre at cube-frame face X *is* face X's colour. Hence the cube may sit
in any of the 24 whole-cube orientations relative to a reference colour scheme;
the reading is always the state relative to the current centres (the usual
"centres define faces" convention). The caller must supply the facelets in the
layout above, i.e. know which physical face is at cube-frame +z (U), etc.
Centre colours come from the centre facelets, or from ``centre_colours`` (a
face -> colour mapping, e.g. implied by the robot's knowledge of the core
orientation), which is then cross-checked against the observed centres. With an
optional ``reference_scheme`` (face -> colour of a solved cube in its home
orientation), the observed centre arrangement must be one of the 24 proper
rotations of the scheme; the rotation is reported and a mirror image or
swapped-centre arrangement is rejected.

``facelets_to_cubie`` never raises on bad input; it returns a
:class:`FaceletReading` whose ``status`` is one of ``"legal"``, ``"illegal"``,
``"incomplete"`` or ``"malformed"`` with explicit :class:`Problem` reasons.
"""

from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Hashable, Mapping, Sequence

import numpy as np

from ..cube_logic.cubie import CORNERS, EDGES, CubieCube
from ..cube_logic.notation import FACE_NORMAL, FACES

# ------------------------------------------------------------------ layout

_NET_AXES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    "U": ((1, 0, 0), (0, -1, 0)),
    "R": ((0, 1, 0), (0, 0, -1)),
    "F": ((1, 0, 0), (0, 0, -1)),
    "D": ((1, 0, 0), (0, 1, 0)),
    "L": ((0, -1, 0), (0, 0, -1)),
    "B": ((-1, 0, 0), (0, 0, -1)),
}


def _build_layout() -> tuple[tuple[str, tuple[int, int, int]], ...]:
    out = []
    for f in FACES:
        n = np.array(FACE_NORMAL[f], dtype=int)
        r, d = (np.array(v, dtype=int) for v in _NET_AXES[f])
        # each face drawn as seen from outside, axes in the face plane
        assert r @ n == 0 and d @ n == 0 and np.array_equal(np.cross(r, d), -n), f
        for row in range(3):
            for col in range(3):
                p = n + (col - 1) * r + (row - 1) * d
                out.append((f, tuple(int(v) for v in p)))
    assert len(set(out)) == 54
    return tuple(out)


#: index -> (face letter, lattice slot position in the cube frame)
FACELET_POSITION: tuple[tuple[str, tuple[int, int, int]], ...] = _build_layout()
#: (face letter, slot position) -> index
FACELET_INDEX: dict[tuple[str, tuple[int, int, int]], int] = {
    fp: i for i, fp in enumerate(FACELET_POSITION)
}
#: face letter -> index of its centre facelet (U5, R5, ...: 4, 13, 22, 31, 40, 49)
CENTRE_FACELET: dict[str, int] = {f: FACELET_INDEX[(f, FACE_NORMAL[f])] for f in FACES}


def _slot_pos(name: str) -> tuple[int, int, int]:
    return tuple(int(v) for v in sum(np.array(FACE_NORMAL[c], dtype=int) for c in name))


#: CORNER_FACELETS[i] = facelet indices of corner slot CORNERS[i], in name order
CORNER_FACELETS: tuple[tuple[int, int, int], ...] = tuple(
    tuple(FACELET_INDEX[(c, _slot_pos(name))] for c in name) for name in CORNERS
)
#: EDGE_FACELETS[i] = facelet indices of edge slot EDGES[i], in name order
EDGE_FACELETS: tuple[tuple[int, int], ...] = tuple(
    tuple(FACELET_INDEX[(c, _slot_pos(name))] for c in name) for name in EDGES
)
assert sorted(
    [i for t in CORNER_FACELETS for i in t]
    + [i for t in EDGE_FACELETS for i in t]
    + list(CENTRE_FACELET.values())
) == list(range(54))

SOLVED_FACELETS: tuple[str, ...] = tuple(f for f, _ in FACELET_POSITION)

# ------------------------------------------------------------ cubie -> facelets


def cubie_to_facelets(
    cube: CubieCube, colours: Mapping[str, Hashable] | None = None
) -> tuple[Hashable, ...]:
    """54 facelet labels (layout above) shown by ``cube``.

    Labels are face letters unless ``colours`` (face letter -> label) is given.
    Any well-formed ``CubieCube`` renders, including illegal ones (useful for
    building test inputs); a malformed one (``cp``/``ep`` not permutations,
    orientations out of range) raises ``ValueError``.
    """
    if sorted(cube.cp) != list(range(8)) or sorted(cube.ep) != list(range(12)):
        raise ValueError("cp/ep are not permutations")
    if any(o not in (0, 1, 2) for o in cube.co) or any(o not in (0, 1) for o in cube.eo):
        raise ValueError("orientation out of range")
    out: list[str] = list(SOLVED_FACELETS)  # centres (and placeholders)
    for i in range(8):
        name, o = CORNERS[cube.cp[i]], cube.co[i]
        for n in range(3):
            out[CORNER_FACELETS[i][(n + o) % 3]] = name[n]
    for i in range(12):
        name, o = EDGES[cube.ep[i]], cube.eo[i]
        for n in range(2):
            out[EDGE_FACELETS[i][(n + o) % 2]] = name[n]
    if colours is None:
        return tuple(out)
    return tuple(colours[f] for f in out)


# ------------------------------------------------------------ facelets -> cubie


@dataclass(frozen=True)
class Problem:
    """One reason a reading is not a legal state. ``code`` is machine-readable."""

    code: str
    message: str


#: every Problem.code this module can emit
PROBLEM_CODES = (
    "malformed_input",      # not a 54-sequence, or an unhashable label
    "bad_centre_colours",   # centre_colours / reference_scheme argument unusable
    "centre_unknown",       # a centre facelet is UNKNOWN and no centre_colours given
    "centre_duplicate",     # two centres show the same colour
    "centre_mismatch",      # observed centre differs from centre_colours
    "scheme_mismatch",      # centres are not a proper rotation of reference_scheme
    "unknown_colour",       # a facelet label that is no centre's colour
    "colour_count",         # a colour not shown exactly 9 times (>9 when UNKNOWNs remain)
    "impossible_corner",    # a corner slot's colours fit no corner cubie (incl. mirrored)
    "impossible_edge",      # an edge slot's colours fit no edge cubie
    "duplicate_corner",     # one corner cubie identified in two slots
    "duplicate_edge",       # one edge cubie identified in two slots
    "twist",                # corner twist sum != 0 mod 3
    "flip",                 # edge flip sum != 0 mod 2
    "parity",               # corner and edge permutation parities differ
    "no_legal_completion",  # UNKNOWNs present, but no assignment of them is legal
)


@dataclass(frozen=True)
class FaceletReading:
    """Result of :func:`facelets_to_cubie`.

    status:
      ``"legal"``      every non-centre facelet known (an UNKNOWN centre may be
                       supplied by ``centre_colours``), state in the reachable
                       group; ``state`` set.
      ``"illegal"``    a definite contradiction (see ``problems``).
      ``"incomplete"`` UNKNOWN facelets and no contradiction found. ``completions``
                       holds legal completions (at most ``max_completions``);
                       ``n_completions`` is the exact count when the bounded
                       search finished, else ``None``.
      ``"malformed"``  input unusable (wrong length, unhashable labels, bad arguments).
    """

    status: str
    state: CubieCube | None = None
    problems: tuple[Problem, ...] = ()
    colour_to_face: dict[Hashable, str] | None = None
    unknown_indices: tuple[int, ...] = ()
    completions: tuple[CubieCube, ...] = ()
    n_completions: int | None = None
    search_finished: bool = False
    #: well-formed (permutation) cubie reading even when illegal; diagnostics only
    diagnostic_cubie: CubieCube | None = None
    #: whole-cube rotation w.r.t. reference_scheme: home direction -> current direction
    whole_cube_rotation: tuple[tuple[int, int, int], ...] | None = None
    #: home face -> cube-frame face it now occupies (only with reference_scheme)
    home_face_now: dict[str, str] | None = None
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def codes(self) -> frozenset[str]:
        return frozenset(p.code for p in self.problems)

    @property
    def is_legal(self) -> bool:
        return self.status == "legal"

    @property
    def unique_completion(self) -> CubieCube | None:
        """The single legal completion when the search proved there is exactly one."""
        if self.status == "incomplete" and self.search_finished and self.n_completions == 1:
            return self.completions[0]
        return None


def _hashable(x: Any) -> bool:
    try:
        hash(x)
    except TypeError:
        return False
    return True


def _proper_rotations() -> list[np.ndarray]:
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            r = np.zeros((3, 3), dtype=int)
            for i, (j, s) in enumerate(zip(perm, signs)):
                r[i, j] = s
            if round(np.linalg.det(r)) == 1:
                out.append(r)
    assert len(out) == 24
    return out


_ROTATIONS = _proper_rotations()
_NORMAL_FACE = {v: k for k, v in FACE_NORMAL.items()}


def _match_scheme(centres: Mapping[str, Hashable], scheme: Mapping[str, Hashable]):
    """Proper rotation R with centre[face of R n_X] == scheme[X] for all X, or None."""
    for r in _ROTATIONS:
        now = {x: _NORMAL_FACE[tuple(int(v) for v in r @ np.array(FACE_NORMAL[x]))] for x in FACES}
        if all(centres[now[x]] == scheme[x] for x in FACES):
            return r, now
    return None


def _valid_face_map(m: Any) -> bool:
    if not isinstance(m, Mapping) or any(f not in m for f in FACES):
        return False
    vals = [m[f] for f in FACES]
    return all(v is not None and _hashable(v) for v in vals) and len(set(vals)) == 6


def _slot_candidates(letters: Sequence[str | None], names: Sequence[str]) -> list[tuple[int, int]]:
    """(cubie, orientation) options whose stickers agree with every known letter."""
    k = len(letters)
    return [
        (j, o)
        for j, name in enumerate(names)
        for o in range(k)
        if all(letters[(n + o) % k] in (None, name[n]) for n in range(k))
    ]


def _parity(p: Sequence[int]) -> int:
    # Same cycle-count parity as cubie._parity; used only inside the completion
    # search on partial permutations before a CubieCube exists. Completed states
    # are re-checked with CubieCube.invariant_violations().
    seen = [False] * len(p)
    swaps = 0
    for i in range(len(p)):
        j, length = i, 0
        while not seen[j]:
            seen[j] = True
            j = p[j]
            length += 1
        if length:
            swaps += length - 1
    return swaps % 2


def _assignments(cands: list[list[tuple[int, int]]], mod: int, budget: list[int]):
    """All cubie assignments (one cubie per slot, each once) with orientation sum
    0 mod ``mod``, grouped by permutation parity. ``budget[0]`` counts down search
    nodes; returns (by_parity, finished)."""
    n = len(cands)
    order = sorted(range(n), key=lambda s: len(cands[s]))
    perm: list[int] = [0] * n
    ori: list[int] = [0] * n
    used: set[int] = set()
    out: dict[int, list[tuple[tuple[int, ...], tuple[int, ...]]]] = {0: [], 1: []}

    def rec(k: int) -> bool:
        if k == n:
            if sum(ori) % mod == 0:
                out[_parity(perm)].append((tuple(perm), tuple(ori)))
            return True
        s = order[k]
        for j, o in cands[s]:
            if j in used:
                continue
            budget[0] -= 1
            if budget[0] < 0:
                return False
            perm[s], ori[s] = j, o
            used.add(j)
            ok = rec(k + 1)
            used.discard(j)
            if not ok:
                return False
        return True

    finished = rec(0)
    return out, finished


def facelets_to_cubie(
    facelets: Sequence[Hashable | None],
    centre_colours: Mapping[str, Hashable] | None = None,
    *,
    reference_scheme: Mapping[str, Hashable] | None = None,
    max_completions: int = 64,
    max_search_nodes: int = 200_000,
) -> FaceletReading:
    """Read a cube state from 54 facelet labels (layout in the module docstring).

    ``None`` marks an UNKNOWN facelet. ``centre_colours`` (face -> colour), if
    given, names the faces' colours and is cross-checked against the observed
    centres (UNKNOWN centres are taken from it). ``reference_scheme`` (face ->
    colour of the solved cube in home orientation), if given, identifies the
    whole-cube rotation and rejects non-rotation centre arrangements.

    With UNKNOWN facelets and no contradiction among the known ones, a
    depth-first search enumerates legal completions: each slot's candidates are
    the (cubie, orientation) options agreeing with its known stickers; corners
    and edges are searched separately (twist / flip sums enforced) and joined by
    equal permutation parity. The search is bounded by ``max_search_nodes``
    (each tentative slot assignment is one node) and at most
    ``max_completions`` completions are returned. Never raises on bad input.
    """
    # ---- shape and hashability
    try:
        fac = tuple(facelets)
    except TypeError:
        return FaceletReading("malformed", problems=(Problem("malformed_input", "facelets is not iterable"),))
    if len(fac) != 54:
        return FaceletReading(
            "malformed", problems=(Problem("malformed_input", f"expected 54 facelets, got {len(fac)}"),)
        )
    bad = [i for i, x in enumerate(fac) if not _hashable(x)]
    if bad:
        return FaceletReading(
            "malformed", problems=(Problem("malformed_input", f"unhashable labels at facelets {bad}"),)
        )
    if centre_colours is not None and not _valid_face_map(centre_colours):
        return FaceletReading(
            "malformed",
            problems=(Problem("bad_centre_colours", "centre_colours must map U,R,F,D,L,B to 6 distinct labels"),),
        )
    if reference_scheme is not None and not _valid_face_map(reference_scheme):
        return FaceletReading(
            "malformed",
            problems=(Problem("bad_centre_colours", "reference_scheme must map U,R,F,D,L,B to 6 distinct labels"),),
        )

    unknown = tuple(i for i, x in enumerate(fac) if x is None)
    problems: list[Problem] = []

    # ---- centres -> colour/face map
    observed = {f: fac[CENTRE_FACELET[f]] for f in FACES}
    if centre_colours is not None:
        centres = {f: centre_colours[f] for f in FACES}
        for f in FACES:
            if observed[f] is not None and observed[f] != centres[f]:
                problems.append(
                    Problem("centre_mismatch", f"centre {f} shows {observed[f]!r}, expected {centres[f]!r}")
                )
    else:
        missing = [f for f in FACES if observed[f] is None]
        if missing:
            return FaceletReading(
                "incomplete",
                problems=(Problem("centre_unknown", f"centre facelets UNKNOWN for faces {missing}; "
                                  "supply centre_colours"),),
                unknown_indices=unknown,
            )
        groups: dict[Hashable, list[str]] = {}
        for f in FACES:
            groups.setdefault(observed[f], []).append(f)
        dup = {c: fs for c, fs in groups.items() if len(fs) > 1}
        if dup:
            return FaceletReading(
                "illegal",
                problems=tuple(Problem("centre_duplicate", f"centres {fs} all show {c!r}") for c, fs in dup.items()),
                unknown_indices=unknown,
            )
        centres = observed
    colour_to_face = {centres[f]: f for f in FACES}

    rot_out, now_out = None, None
    if reference_scheme is not None:
        m = _match_scheme(centres, reference_scheme)
        if m is None:
            problems.append(Problem(
                "scheme_mismatch",
                "centre colours are not any of the 24 proper rotations of the reference scheme "
                "(mirror image or swapped centres)"))
        else:
            rot_out = tuple(tuple(int(v) for v in row) for row in m[0])
            now_out = m[1]

    # ---- translate labels to face letters
    foreign = [i for i, x in enumerate(fac) if x is not None and x not in colour_to_face]
    if foreign:
        problems.append(Problem(
            "unknown_colour",
            f"labels at facelets {foreign} ({sorted({repr(fac[i]) for i in foreign})}) are no centre's colour"))
    lab: list[str | None] = [None if (x is None or i in foreign) else colour_to_face[x] for i, x in enumerate(fac)]
    for f in FACES:  # centres known by construction (from centre_colours when UNKNOWN)
        lab[CENTRE_FACELET[f]] = f
    noncentre_unknown = [i for i in unknown if i not in CENTRE_FACELET.values()]
    complete = not noncentre_unknown and not foreign

    # ---- colour counts (centres counted as their face's colour)
    counts = Counter(x for x in lab if x is not None)
    for f in FACES:
        c = counts.get(f, 0)
        if (complete and c != 9) or c > 9:
            problems.append(Problem("colour_count", f"colour of face {f} ({centres[f]!r}) appears {c} times"))

    # ---- per-slot cubie identification
    corner_cands: list[list[tuple[int, int]] | None] = []
    for i, idx in enumerate(CORNER_FACELETS):
        if any(k in foreign for k in idx):
            corner_cands.append(None)
            continue
        letters = [lab[k] for k in idx]
        cands = _slot_candidates(letters, CORNERS)
        if not cands:
            problems.append(Problem(
                "impossible_corner",
                f"corner slot {CORNERS[i]} shows {''.join(x or '?' for x in letters)}: no corner cubie fits "
                "(repeated/opposite colours or mirrored order)"))
        corner_cands.append(cands)
    edge_cands: list[list[tuple[int, int]] | None] = []
    for i, idx in enumerate(EDGE_FACELETS):
        if any(k in foreign for k in idx):
            edge_cands.append(None)
            continue
        letters = [lab[k] for k in idx]
        cands = _slot_candidates(letters, EDGES)
        if not cands:
            problems.append(Problem(
                "impossible_edge",
                f"edge slot {EDGES[i]} shows {''.join(x or '?' for x in letters)}: no edge cubie fits"))
        edge_cands.append(cands)

    for kind, names, slots, cands_list in (
        ("corner", CORNERS, CORNERS, corner_cands),
        ("edge", EDGES, EDGES, edge_cands),
    ):
        where: dict[int, list[str]] = {}
        for s, cands in enumerate(cands_list):
            if cands and len({j for j, _ in cands}) == 1:
                where.setdefault(cands[0][0], []).append(slots[s])
        for j, ss in where.items():
            if len(ss) > 1:
                problems.append(Problem(f"duplicate_{kind}", f"{kind} cubie {names[j]} found in slots {ss}"))

    def determined(cands_list) -> bool:
        return all(c is not None and len(c) == 1 for c in cands_list)

    corners_known, edges_known = determined(corner_cands), determined(edge_cands)
    has_dup = any(p.code.startswith("duplicate_") for p in problems)
    diag = None
    if corners_known and edges_known and not has_dup:
        cube = CubieCube(
            tuple(c[0][0] for c in corner_cands), tuple(c[0][1] for c in corner_cands),
            tuple(c[0][0] for c in edge_cands), tuple(c[0][1] for c in edge_cands),
        )
        diag = cube
        for v in cube.invariant_violations():  # the existing oracle check
            code = "twist" if "twist" in v else "flip" if "flip" in v else "parity" if "parit" in v else None
            if code is None:  # cannot happen for a permutation-valued reading
                code = "malformed_input"
            problems.append(Problem(code, v))
        # invariant_violations() reports parity only when twist/flip pass; report all classes
        codes_now = {p.code for p in problems}
        if ("twist" in codes_now or "flip" in codes_now) and cube.corner_parity() != cube.edge_parity():
            problems.append(Problem("parity", "corner and edge permutation parities differ"))
    else:
        # partial invariants on whichever kind is fully determined (and duplicate-free)
        if corners_known and not any(p.code == "duplicate_corner" for p in problems):
            tw = sum(c[0][1] for c in corner_cands) % 3
            if tw:
                problems.append(Problem("twist", f"corner twist sum {tw} != 0 mod 3 (all corners known)"))
        if edges_known and not any(p.code == "duplicate_edge" for p in problems):
            fl = sum(c[0][1] for c in edge_cands) % 2
            if fl:
                problems.append(Problem("flip", f"edge flip sum {fl} != 0 mod 2 (all edges known)"))

    common = dict(
        colour_to_face=colour_to_face, unknown_indices=unknown, diagnostic_cubie=diag,
        whole_cube_rotation=rot_out, home_face_now=now_out,
    )
    if problems:
        return FaceletReading("illegal", problems=tuple(problems), **common)
    if diag is not None and not noncentre_unknown:
        return FaceletReading("legal", state=diag, **common)
    if diag is not None:  # every slot forced by its known stickers: exactly one completion
        return FaceletReading(
            "incomplete", completions=(diag,), n_completions=1, search_finished=True, **common)

    # ---- UNKNOWNs remain, no contradiction among known facelets: bounded completion search
    budget = [max_search_nodes]
    cs, c_done = _assignments([c for c in corner_cands], 3, budget)  # type: ignore[misc]
    es, e_done = (_assignments([c for c in edge_cands], 2, budget) if c_done  # type: ignore[misc]
                  else ({0: [], 1: []}, False))
    finished = c_done and e_done
    n_total = sum(len(cs[p]) * len(es[p]) for p in (0, 1)) if finished else None
    comps: list[CubieCube] = []
    notes: list[str] = []
    for p in (0, 1):
        for (cp, co), (ep, eo) in itertools.product(cs[p], es[p]):
            if len(comps) >= max_completions:
                break
            c = CubieCube(cp, co, ep, eo)
            v = c.invariant_violations()  # re-check every completion with the existing oracle
            if v:  # unreachable unless the search and the oracle disagree; surfaced, not raised
                notes.append(f"internal: search completion rejected by oracle: {v}")
                continue
            comps.append(c)
    if not finished:
        notes.append(f"completion search stopped after {max_search_nodes} nodes; completions are a partial list")
    notes = tuple(notes)
    if finished and n_total == 0:
        return FaceletReading(
            "illegal",
            problems=(Problem("no_legal_completion", "no assignment of the UNKNOWN facelets gives a legal state"),),
            search_finished=True, n_completions=0, **common)
    return FaceletReading(
        "incomplete", completions=tuple(comps), n_completions=n_total, search_finished=finished,
        notes=notes, **common)


__all__ = [
    "CENTRE_FACELET",
    "CORNER_FACELETS",
    "EDGE_FACELETS",
    "FACELET_INDEX",
    "FACELET_POSITION",
    "FaceletReading",
    "PROBLEM_CODES",
    "Problem",
    "SOLVED_FACELETS",
    "cubie_to_facelets",
    "facelets_to_cubie",
]
