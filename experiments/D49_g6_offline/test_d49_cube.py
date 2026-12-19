"""D49: uniform sampler, inverse, two-model records and the recolouring representation (pure Python)."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

import numpy as np
import pytest

import rubiknetic.g6 as g6pkg
from rubiknetic.cube_logic import SOLVED, CubieCube, geometric_to_cubie, invert, parse, random_scramble, to_string
from rubiknetic.cube_logic.cubie import _parity
from rubiknetic.g6.cube import (Recolouring, colour_solved_geometric, cubie_from_record, cubie_record,
                                geometric_after, geometric_from_record, geometric_record, inverse,
                                paint_from_facelets, paint_from_geometric, state_record, uniform_random_state)

DRAWS = range(880000, 880040)          # D49 test draws (README: 880000-880999, symbolic only)
HERE = Path(__file__).resolve().parent


def test_package_resolves_inside_this_tree():
    assert Path(g6pkg.__file__).resolve().parents[2] == HERE.parents[1] / "src" or \
        Path(g6pkg.__file__).resolve().is_relative_to(HERE.parents[1])


def test_uniform_sampler_reachable_and_deterministic():
    for d in DRAWS:
        c = uniform_random_state(d)
        assert c.invariant_violations() == []
        assert c == uniform_random_state(d)
    assert len({uniform_random_state(d) for d in DRAWS}) == len(DRAWS)


def test_uniform_sampler_marginals_roughly_uniform():
    """Light statistical sanity (not a proof): corner-0 slot occupancy, twist of slot 7 (the derived one) and edge
    parity over 6,000 draws (seeds 880000 + j; the sampler RNG is keyed by the seed only)."""
    n = 6000
    cps, co7, par = Counter(), Counter(), Counter()
    for j in range(n):
        c = uniform_random_state(880000 + j)
        cps[c.cp[0]] += 1
        co7[c.co[7]] += 1
        par[_parity(c.ep)] += 1
    for cnt, k in ((cps, 8), (co7, 3), (par, 2)):
        exp = n / k
        chi2 = sum((cnt[i] - exp) ** 2 / exp for i in range(k))
        assert len(cnt) == k
        assert chi2 < {8: 24.3, 3: 13.8, 2: 10.8}[k]          # chi-square 99.9 % quantiles (df 7, 2, 1)


def test_inverse():
    for d in DRAWS:
        c = uniform_random_state(d)
        assert c.multiply(inverse(c)) == SOLVED and inverse(c).multiply(c) == SOLVED
        mv = random_scramble(12, d)
        assert inverse(SOLVED.apply_all(mv)) == SOLVED.apply_all(invert(mv))


def test_records_round_trip_and_models_agree():
    for d in list(DRAWS)[:10]:
        mv = random_scramble(25, d)
        rec = state_record(mv)
        assert rec["models_agree"] is True and rec["moves"] == to_string(mv)
        assert cubie_from_record(rec["cubie"]) == SOLVED.apply_all(mv)
        g = geometric_from_record(rec["geometric"])
        assert geometric_to_cubie(g) == SOLVED.apply_all(mv)
        assert geometric_record(g) == rec["geometric"]
    with pytest.raises(ValueError):
        state_record(parse("R U"), state=SOLVED)
    with pytest.raises(ValueError):
        state_record(None)
    assert state_record(None, SOLVED)["geometric"] is None


def test_cubie_record_rejects_unreachable_or_malformed():
    bad = cubie_record(SOLVED)
    bad["co"][0] = 1
    with pytest.raises(ValueError):
        cubie_from_record(bad)
    with pytest.raises(ValueError):
        cubie_from_record({"cp": [0]})
    swap = cubie_record(SOLVED)
    swap["ep"][0], swap["ep"][1] = 1, 0
    with pytest.raises(ValueError):
        cubie_from_record(swap)


def test_geometric_record_rejects_broken_assembly():
    g = geometric_record(geometric_after("R U"))
    g["positions"][0] = g["positions"][1]
    with pytest.raises(ValueError):
        geometric_from_record(g)


def test_paint_two_constructions_agree():
    """Sticker paint from the geometric realisation of X (model A) equals the paint from cube_solve.facelets
    (cubie-table path) for random-walk and uniform states."""
    for d in list(DRAWS)[:20]:
        mv = random_scramble(25, d)
        x = SOLVED.apply_all(mv)
        assert paint_from_geometric(geometric_after(mv)) == paint_from_facelets(x)
    for d in list(DRAWS)[:5]:
        x = uniform_random_state(d)
        from rubiknetic.cube_solve.solver import solve
        r = solve(x, max_length=30, timeout_s=30.0)
        assert paint_from_geometric(geometric_after(invert(r.moves))) == paint_from_facelets(x)


def test_paint_of_solved_is_standard():
    p = paint_from_geometric(geometric_after([]))
    assert all(c == f for faces in p.values() for f, c in faces.items())


def test_recolouring_colour_solved_iff_physical_is_inverse():
    for d in list(DRAWS)[:10]:
        sc = random_scramble(20, d)
        rc = Recolouring(SOLVED.apply_all(sc), to_string(sc))
        sol = invert(sc)
        r = rc.colour_solved_after(sol)
        assert r == {"cubie": True, "geometric": True, "physical_models_agree": True}
        assert SOLVED.apply_all(sol) == rc.expected_physical_final()
        # one move short, one extra move, a wrong last move: not colour-solved by either check
        for wrong in (sol[:-1], sol + [parse("U")[0]], sol[:-1] + [sol[-1].inverse()]):
            if SOLVED.apply_all(wrong) == rc.expected_physical_final():
                continue
            r = rc.colour_solved_after(wrong)
            assert r["cubie"] is False and r["geometric"] is False


def test_recolouring_checks_agree_on_random_physical_states():
    """The cubie check (X * P == SOLVED) and the geometric sticker check agree on random physical move sequences,
    including the correct one."""
    rng = np.random.default_rng(880100)
    for d in list(DRAWS)[:6]:
        sc = random_scramble(8, d)
        rc = Recolouring(SOLVED.apply_all(sc), to_string(sc))
        paint = rc.paint()
        seqs = [invert(sc)] + [random_scramble(int(rng.integers(1, 10)), 880200 + d - 880000 + 50 * k)
                               for k in range(10)]
        for mv in seqs:
            p = SOLVED.apply_all(mv)
            assert rc.colour_solved(p) == colour_solved_geometric(geometric_after(mv), paint)


def test_recolouring_identity_and_record_round_trip():
    rc = Recolouring(SOLVED, "")
    assert rc.colour_solved(SOLVED)
    x = uniform_random_state(880003)
    rc2 = Recolouring(x)                                    # no move sequence: facelet paint path
    rec = rc2.to_record()
    assert Recolouring.from_record(rec) == rc2
    assert "colour-solved" in rec["claim"]
    rec["expected_physical_final"] = cubie_record(SOLVED)
    with pytest.raises(ValueError):
        Recolouring.from_record(rec)
    with pytest.raises(ValueError):
        Recolouring(x, "R U")                               # moves do not realise X
    bad = CubieCube(co=(1, 0, 0, 0, 0, 0, 0, 0))
    with pytest.raises(ValueError):
        Recolouring(bad)


def test_colour_solved_needs_more_than_one_face():
    """A state with one face's colours right but the cube not solved is not colour-solved."""
    sc = parse("R U R' U'")
    rc = Recolouring(SOLVED.apply_all(sc), to_string(sc))
    assert rc.colour_solved_after(parse("U R U' R'")) == {"cubie": True, "geometric": True,
                                                         "physical_models_agree": True}
    assert rc.colour_solved_after(parse("U R U'"))["geometric"] is False
