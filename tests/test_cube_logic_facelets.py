"""Facelet layer of the logical cube (``cube_logic.facelets``).

Independence: the reference facelets in these tests are rendered from the
*geometric* model (``GeometricCube``: integer positions and rotations, no move
tables) by ``_geometric_facelets`` below, and compared with the cubie-table path
(``CubieCube`` -> ``cubie_to_facelets``) and with ``convert.geometric_to_cubie``.
The facelet index tables are also compared with Kociemba's corner/edge facelet
tables typed in by hand from the published net (module docstring).

Fixed test seeds: scrambles use ``random_scramble(25, seed)`` with seeds
``SEED0 .. SEED0 + 299``; random perturbations use ``np.random.default_rng(SEED0)``.
"""

from __future__ import annotations

import itertools

import numpy as np
import pytest

from rubiknetic.cube_logic import (
    ALL_MOVES,
    SOLVED,
    CubieCube,
    GeometricCube,
    Move,
    geometric_to_cubie,
    random_scramble,
)
from rubiknetic.cube_logic.cubie import CORNERS, EDGES
from rubiknetic.cube_logic.facelets import (
    CENTRE_FACELET,
    CORNER_FACELETS,
    EDGE_FACELETS,
    FACELET_POSITION,
    PROBLEM_CODES,
    SOLVED_FACELETS,
    cubie_to_facelets,
    facelets_to_cubie,
)
from rubiknetic.cube_logic.notation import FACE_NORMAL, FACES

SEED0 = 900000  # test-only symbolic seed block (900000-900399); outside every simulation seed range (40000-43099 is G3-reserved)
NORMAL_FACE = {v: k for k, v in FACE_NORMAL.items()}
SCHEME = {"U": "white", "R": "red", "F": "green", "D": "yellow", "L": "orange", "B": "blue"}
STATUSES = {"legal", "illegal", "incomplete", "malformed"}


# ----------------------------------------------------------------- helpers


def _geometric_facelets(g: GeometricCube, scheme=None) -> list:
    """Colour at every facelet slot, read from cubie poses (no cubie tables):
    the sticker showing at outward normal n of the cubie at slot p is the one
    whose home normal is R^T n."""
    at = {tuple(int(v) for v in g.positions[i]): i for i in range(26)}
    out = []
    for face, p in FACELET_POSITION:
        n_home = g.rotations[at[p]].T @ np.array(FACE_NORMAL[face])
        home_face = NORMAL_FACE[tuple(int(v) for v in n_home)]
        out.append(home_face if scheme is None else scheme[home_face])
    return out


def _rotate_whole(g: GeometricCube, r: np.ndarray) -> GeometricCube:
    """Rotate the whole cube (all 26 cubies, centres included) by r."""
    return GeometricCube(g.positions @ r.T, np.einsum("ij,njk->nik", r, g.rotations))


def _relabel(moves, r):
    return [Move(NORMAL_FACE[tuple(int(v) for v in r @ np.array(FACE_NORMAL[m.face]))], m.quarter_turns)
            for m in moves]


def _rotations():
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            r = np.zeros((3, 3), dtype=int)
            for i, (j, s) in enumerate(zip(perm, signs)):
                r[i, j] = s
            if round(np.linalg.det(r)) == 1:
                out.append(r)
    return out


ROTATIONS = _rotations()


def _scrambles(n=300):
    return [random_scramble(25, SEED0 + k) for k in range(n)]


# ----------------------------------------------------------------- layout


# Kociemba's tables, typed by hand from the README net (U1=0 .. U9=8, R1=9, F1=18,
# D1=27, L1=36, B1=45); not derived from the module's geometry.
U1, R1, F1, D1, L1, B1 = 0, 9, 18, 27, 36, 45
KOCIEMBA_CORNER = (
    (U1 + 8, R1 + 0, F1 + 2), (U1 + 6, F1 + 0, L1 + 2), (U1 + 0, L1 + 0, B1 + 2), (U1 + 2, B1 + 0, R1 + 2),
    (D1 + 2, F1 + 8, R1 + 6), (D1 + 0, L1 + 8, F1 + 6), (D1 + 6, B1 + 8, L1 + 6), (D1 + 8, R1 + 8, B1 + 6),
)
KOCIEMBA_EDGE = (
    (U1 + 5, R1 + 1), (U1 + 7, F1 + 1), (U1 + 3, L1 + 1), (U1 + 1, B1 + 1),
    (D1 + 5, R1 + 7), (D1 + 1, F1 + 7), (D1 + 3, L1 + 7), (D1 + 7, B1 + 7),
    (F1 + 5, R1 + 3), (F1 + 3, L1 + 5), (B1 + 5, L1 + 3), (B1 + 3, R1 + 5),
)


def test_layout_matches_hand_typed_kociemba_tables():
    assert CORNER_FACELETS == KOCIEMBA_CORNER
    assert EDGE_FACELETS == KOCIEMBA_EDGE
    assert [CENTRE_FACELET[f] for f in FACES] == [4, 13, 22, 31, 40, 49]
    assert "".join(SOLVED_FACELETS) == "".join(f * 9 for f in "URFDLB")


def test_layout_geometry():
    assert len(set(FACELET_POSITION)) == 54
    for i, (face, p) in enumerate(FACELET_POSITION):
        assert face == FACES[i // 9]
        assert np.dot(p, FACE_NORMAL[face]) == 1  # facelet lies on its face
    # every corner slot's name order has the same handedness, so cyclic sticker
    # order is preserved by any rotation that carries one corner slot to another
    dets = {round(np.linalg.det(np.array([FACE_NORMAL[c] for c in name]))) for name in CORNERS}
    assert len(dets) == 1


# ----------------------------------------------------------------- round trips


def test_solved_round_trip():
    assert cubie_to_facelets(SOLVED) == SOLVED_FACELETS
    r = facelets_to_cubie(SOLVED_FACELETS)
    assert r.status == "legal" and r.state == SOLVED and not r.problems


@pytest.mark.parametrize("move", ALL_MOVES, ids=str)
def test_single_face_turn_round_trip_and_geometric_agreement(move):
    c = SOLVED.apply(move)
    g = GeometricCube().apply(move)
    fac = cubie_to_facelets(c)
    assert list(fac) == _geometric_facelets(g)          # table path == geometric path
    r = facelets_to_cubie(fac)
    assert r.status == "legal" and r.state == c == geometric_to_cubie(g)


def test_random_scrambles_round_trip_and_agree_with_geometric_model():
    for seq in _scrambles(300):
        c = SOLVED.apply_all(seq)
        g = GeometricCube().apply_all(seq)
        geo = _geometric_facelets(g, SCHEME)
        assert list(cubie_to_facelets(c, SCHEME)) == geo
        r = facelets_to_cubie(geo)
        assert r.status == "legal", r.problems
        assert r.state == c == geometric_to_cubie(g)


def test_cubie_to_facelets_rejects_malformed_cubie():
    with pytest.raises(ValueError):
        cubie_to_facelets(CubieCube(cp=(0,) * 8))
    with pytest.raises(ValueError):
        cubie_to_facelets(CubieCube(co=(3,) + (0,) * 7))


# ----------------------------------------------------------------- illegal classes


def _base():
    return list(_geometric_facelets(GeometricCube().apply_all(random_scramble(25, SEED0)), SCHEME))


def test_single_corner_twist_detected():
    for s in range(8):
        fac = _base()
        idx = CORNER_FACELETS[s]
        old = [fac[k] for k in idx]
        for k in range(3):
            fac[idx[k]] = old[(k + 1) % 3]
        r = facelets_to_cubie(fac)
        assert r.status == "illegal" and r.codes == {"twist"}, r.problems


def test_single_edge_flip_detected():
    for s in range(12):
        fac = _base()
        a, b = EDGE_FACELETS[s]
        fac[a], fac[b] = fac[b], fac[a]
        r = facelets_to_cubie(fac)
        assert r.status == "illegal" and r.codes == {"flip"}, r.problems


@pytest.mark.parametrize("kind", ["edge", "corner"])
def test_two_swapped_cubies_detected_as_parity(kind):
    table = EDGE_FACELETS if kind == "edge" else CORNER_FACELETS
    for a, b in [(0, 1), (2, 5), (3, len(table) - 1)]:
        fac = _base()
        ia, ib = table[a], table[b]
        va, vb = [fac[k] for k in ia], [fac[k] for k in ib]
        for k in range(len(ia)):
            fac[ia[k]], fac[ib[k]] = vb[k], va[k]
        r = facelets_to_cubie(fac)
        assert r.status == "illegal" and r.codes == {"parity"}, r.problems


def test_mirrored_corner_is_impossible():
    fac = _base()
    i, j, _ = CORNER_FACELETS[4]
    fac[i], fac[j] = fac[j], fac[i]
    r = facelets_to_cubie(fac)
    assert r.status == "illegal" and r.codes == {"impossible_corner"}, r.problems


def test_impossible_corner_with_opposite_colours():
    fac = list(cubie_to_facelets(SOLVED, SCHEME))
    fac[CORNER_FACELETS[0][1]] = SCHEME["L"]  # URF corner now shows white, orange, green
    r = facelets_to_cubie(fac)
    assert r.status == "illegal"
    assert {"impossible_corner", "colour_count"} <= r.codes


def test_impossible_edge():
    fac = list(cubie_to_facelets(SOLVED, SCHEME))
    fac[EDGE_FACELETS[0][1]] = SCHEME["U"]  # UR edge shows white, white
    r = facelets_to_cubie(fac)
    assert {"impossible_edge", "colour_count"} <= r.codes


def test_wrong_colour_counts():
    fac = list(cubie_to_facelets(SOLVED, SCHEME))
    fac[EDGE_FACELETS[1][0]] = SCHEME["R"]  # UF edge reads R,F (an FR cubie): counts U=8, R=10
    r = facelets_to_cubie(fac)
    assert r.status == "illegal"
    msgs = [p.message for p in r.problems if p.code == "colour_count"]
    assert len(msgs) == 2 and any("8 times" in m for m in msgs) and any("10 times" in m for m in msgs)
    assert "duplicate_edge" in r.codes


def test_duplicate_corner_and_edge():
    fac = list(cubie_to_facelets(SOLVED))
    for k, n in zip(CORNER_FACELETS[4], "URF"):  # URF cubie (twist 0) also in slot DFR
        fac[k] = n
    for k, n in zip(EDGE_FACELETS[4], "UR"):     # UR cubie also in slot DR
        fac[k] = n
    r = facelets_to_cubie(fac)
    assert r.status == "illegal"
    assert {"duplicate_corner", "duplicate_edge", "colour_count"} <= r.codes


def test_swapped_centre_colours():
    fac = list(cubie_to_facelets(SOLVED, SCHEME))
    u, f = CENTRE_FACELET["U"], CENTRE_FACELET["F"]
    fac[u], fac[f] = fac[f], fac[u]
    # centres alone: the faces are relabelled, so corners read in mirrored order
    r = facelets_to_cubie(fac)
    assert r.status == "illegal" and "impossible_corner" in r.codes
    # against the reference scheme: not a rotation
    r = facelets_to_cubie(fac, reference_scheme=SCHEME)
    assert r.status == "illegal" and "scheme_mismatch" in r.codes
    # against known centre colours (e.g. from the core orientation)
    r = facelets_to_cubie(fac, centre_colours=SCHEME)
    assert r.status == "illegal" and "centre_mismatch" in r.codes


def test_duplicate_centre_colour():
    fac = list(cubie_to_facelets(SOLVED, SCHEME))
    fac[CENTRE_FACELET["D"]] = SCHEME["U"]
    r = facelets_to_cubie(fac)
    assert r.status == "illegal" and r.codes == {"centre_duplicate"}


def test_mirror_colour_scheme_needs_reference_to_be_rejected():
    mirror = dict(SCHEME, R=SCHEME["L"], L=SCHEME["R"])
    fac = cubie_to_facelets(SOLVED, mirror)
    assert facelets_to_cubie(fac).status == "legal"  # a consistent cube with another scheme
    r = facelets_to_cubie(fac, reference_scheme=SCHEME)
    assert r.status == "illegal" and r.codes == {"scheme_mismatch"}


def test_illegal_cubie_cubes_render_and_are_detected():
    """Same illegal states as test_cube_logic.test_illegal_states_are_detected."""
    for bad, code in [
        (CubieCube(co=(1, 0, 0, 0, 0, 0, 0, 0)), "twist"),
        (CubieCube(eo=(1,) + (0,) * 11), "flip"),
        (CubieCube(ep=(1, 0) + tuple(range(2, 12))), "parity"),
        (CubieCube(cp=(1, 0) + tuple(range(2, 8))), "parity"),
    ]:
        r = facelets_to_cubie(cubie_to_facelets(bad))
        assert r.status == "illegal" and r.codes == {code}
        assert r.diagnostic_cubie == bad and r.state is None


def test_twist_flip_and_parity_all_reported_together():
    bad = CubieCube(co=(1,) + (0,) * 7, eo=(1,) + (0,) * 11, ep=(1, 0) + tuple(range(2, 12)))
    r = facelets_to_cubie(cubie_to_facelets(bad))
    assert r.codes == {"twist", "flip", "parity"}


# ----------------------------------------------------------------- malformed input


@pytest.mark.parametrize(
    "fac, code",
    [
        (list(SOLVED_FACELETS)[:53], "malformed_input"),
        (list(SOLVED_FACELETS) + ["U"], "malformed_input"),
        (list(SOLVED_FACELETS[:53]) + [["U"]], "malformed_input"),
        (42, "malformed_input"),
    ],
)
def test_malformed_input(fac, code):
    r = facelets_to_cubie(fac)
    assert r.status == "malformed" and r.codes == {code}


def test_bad_centre_arguments():
    assert facelets_to_cubie(SOLVED_FACELETS, centre_colours={"U": "x"}).codes == {"bad_centre_colours"}
    dup = dict(SCHEME, D="white")
    assert facelets_to_cubie(SOLVED_FACELETS, reference_scheme=dup).status == "malformed"


def test_unknown_colour_label():
    fac = list(cubie_to_facelets(SOLVED, SCHEME))
    fac[0] = "purple"
    r = facelets_to_cubie(fac)
    # the resulting count deficit is explained by the foreign label, so only unknown_colour
    assert r.status == "illegal" and r.codes == {"unknown_colour"}


def test_never_raises_on_random_input():
    rng = np.random.default_rng(SEED0)
    labels = list(SCHEME.values()) + [None]
    for _ in range(300):
        fac = [labels[int(k)] for k in rng.integers(0, 7, 54)]
        r = facelets_to_cubie(fac, max_search_nodes=2000)
        assert r.status in STATUSES and r.codes <= set(PROBLEM_CODES)
    # sticker permutations of a legal cube (right counts, mostly illegal)
    base = _base()
    for _ in range(300):
        fac = list(np.array(base, dtype=object)[rng.permutation(54)])
        r = facelets_to_cubie(fac)
        assert r.status in {"legal", "illegal"} and r.codes <= set(PROBLEM_CODES)
        if r.status == "legal":
            centres = {f: fac[CENTRE_FACELET[f]] for f in FACES}
            assert list(cubie_to_facelets(r.state, centres)) == fac


# ----------------------------------------------------------------- whole-cube orientation


def test_all_24_whole_cube_orientations():
    seqs = [[]] + _scrambles(5)
    for r in ROTATIONS:
        for seq in seqs:
            g = _rotate_whole(GeometricCube().apply_all(seq), r)
            fac = _geometric_facelets(g, SCHEME)
            res = facelets_to_cubie(fac, reference_scheme=SCHEME)
            assert res.status == "legal", res.problems
            # reading is relative to the centres: the same physical turns, renamed by r
            assert res.state == SOLVED.apply_all(_relabel(seq, r))
            assert np.array_equal(np.array(res.whole_cube_rotation), r)
            # centres given explicitly (e.g. from the core orientation) agree too
            centres = {f: fac[CENTRE_FACELET[f]] for f in FACES}
            assert facelets_to_cubie(fac, centre_colours=centres).state == res.state


# ----------------------------------------------------------------- UNKNOWN facelets


def test_one_unknown_facelet_has_unique_completion():
    seq = random_scramble(25, SEED0 + 1)
    truth = SOLVED.apply_all(seq)
    fac = list(cubie_to_facelets(truth, SCHEME))
    for k in (0, 7, 20, 50):  # corner and edge facelets
        f2 = list(fac)
        f2[k] = None
        r = facelets_to_cubie(f2)
        assert r.status == "incomplete" and r.unknown_indices == (k,)
        assert r.search_finished and r.n_completions == 1 and r.unique_completion == truth


def test_whole_unknown_cubies():
    truth = SOLVED.apply_all(random_scramble(25, SEED0 + 2))
    full = list(cubie_to_facelets(truth, SCHEME))
    # one whole corner + one whole edge: elimination, then twist / flip sums -> unique
    fac = list(full)
    for k in CORNER_FACELETS[3] + EDGE_FACELETS[2]:
        fac[k] = None
    r = facelets_to_cubie(fac)
    assert r.status == "incomplete" and r.unique_completion == truth
    # two whole edges: 2 placements x 4 flips; parity fixes the placement and the
    # flip sum one bit, so exactly 2 legal completions (both flipped or neither)
    fac = list(full)
    for k in EDGE_FACELETS[2] + EDGE_FACELETS[9]:
        fac[k] = None
    r = facelets_to_cubie(fac)
    assert r.status == "incomplete" and r.n_completions == 2 and truth in r.completions
    assert r.unique_completion is None


def test_random_unknowns_completions_contain_truth_and_are_consistent():
    rng = np.random.default_rng(SEED0)
    noncentre = [i for i in range(54) if i not in CENTRE_FACELET.values()]
    for k in range(20):
        truth = SOLVED.apply_all(random_scramble(25, SEED0 + 10 + k))
        fac = list(cubie_to_facelets(truth, SCHEME))
        blank = rng.choice(noncentre, 8, replace=False)
        for b in blank:
            fac[int(b)] = None
        r = facelets_to_cubie(fac, max_completions=100_000)
        assert r.status == "incomplete" and r.search_finished
        assert r.n_completions == len(r.completions) >= 1
        assert truth in r.completions
        for c in r.completions:
            assert not c.invariant_violations()
            shown = cubie_to_facelets(c, SCHEME)
            assert all(x is None or x == y for x, y in zip(fac, shown))


def test_too_many_unknowns_is_bounded():
    fac = [x if i in CENTRE_FACELET.values() else None for i, x in enumerate(SOLVED_FACELETS)]
    r = facelets_to_cubie(fac, max_search_nodes=5000)
    assert r.status == "incomplete" and not r.search_finished and r.n_completions is None
    assert r.notes


def test_unknown_centre():
    fac = list(cubie_to_facelets(SOLVED, SCHEME))
    fac[CENTRE_FACELET["D"]] = None
    r = facelets_to_cubie(fac)
    assert r.status == "incomplete" and r.codes == {"centre_unknown"}
    r = facelets_to_cubie(fac, centre_colours=SCHEME)
    assert r.status == "legal" and r.state == SOLVED


def test_known_contradiction_beats_unknowns():
    fac = _base()
    idx = CORNER_FACELETS[0]
    old = [fac[k] for k in idx]
    for k in range(3):
        fac[idx[k]] = old[(k + 1) % 3]   # twist one corner (all corners still known)
    fac[EDGE_FACELETS[5][0]] = None      # one edge facelet unknown
    r = facelets_to_cubie(fac)
    assert r.status == "illegal" and r.codes == {"twist"}


def test_no_legal_completion():
    # swap two edges (parity), then blank one sticker of an unrelated edge: every
    # completion keeps the odd edge permutation, so none is legal
    fac = _base()
    ia, ib = EDGE_FACELETS[0], EDGE_FACELETS[1]
    va, vb = [fac[k] for k in ia], [fac[k] for k in ib]
    for k in range(2):
        fac[ia[k]], fac[ib[k]] = vb[k], va[k]
    fac[EDGE_FACELETS[7][0]] = None
    r = facelets_to_cubie(fac)
    assert r.status == "illegal" and r.codes == {"no_legal_completion"} and r.n_completions == 0
