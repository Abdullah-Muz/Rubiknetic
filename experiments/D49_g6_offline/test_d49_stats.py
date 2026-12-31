"""D49: exact binomial intervals (scipy) against independent pure-Python bisection and the G4 criteria copy."""
from __future__ import annotations

import pytest

import d49_readonly as RO
from rubiknetic.g6 import stats


def test_against_bisection_and_g4_cp_upper():
    C = RO.criteria()
    for n in (1, 5, 6, 14, 30, 116):
        for k in sorted({0, 1, n // 3, n // 2, n - 1, n}):
            lo, hi = stats.clopper_pearson(k, n)
            if k > 0:                                        # lower: P(X >= k | p) = 0.025
                assert lo == pytest.approx(stats._bisect_cdf(k - 1, n, 1 - 0.025), abs=1e-9)
            else:
                assert lo == 0.0
            if k < n:
                assert hi == pytest.approx(stats._bisect_cdf(k, n, 0.025), abs=1e-9)
                assert stats.upper_bound(k, n) == pytest.approx(C.cp_upper(k, n), abs=1e-9)
            else:
                assert hi == 1.0


def test_d48_reliability_budget_numbers():
    """D48 §3.1: 5 / 14 / 59 clean solves show S >= 50 / 80 / 95 % (lower bound 54.9 % at 5)."""
    assert [stats.solves_needed_zero_failures(s) for s in (0.5, 0.8, 0.95)] == [5, 14, 59]
    assert stats.lower_bound(5, 5) == pytest.approx(0.549, abs=5e-4)
    assert stats.lower_bound(14, 14) >= 0.8 > stats.lower_bound(13, 13)
    # D48 §3.2: D10 6/116 per-op, 95 % upper 9.9 %
    assert stats.upper_bound(6, 116) == pytest.approx(0.0995, abs=5e-4)


def test_bad_inputs():
    for k, n in ((-1, 5), (6, 5), (0, 0), (1.0, 5)):
        with pytest.raises(ValueError):
            stats.clopper_pearson(k, n)
    with pytest.raises(ValueError):
        stats.solves_needed_zero_failures(1.0)
