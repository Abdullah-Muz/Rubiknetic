"""Verdict-side exact binomial statistics (scipy.stats.beta; the D47 ``step9_tools`` definitions, own copy).

The re-scorer (``rescore.py``) computes the same quantities by bisection on the binomial CDF and imports nothing
from here; the combined verdict compares the two to 1e-4.
"""
from __future__ import annotations

from scipy.stats import beta


def cp_interval(k: int, n: int, conf: float = 0.95) -> list[float] | None:
    """Exact two-sided Clopper-Pearson interval for k successes in n trials."""
    if n <= 0:
        return None
    a = 1.0 - conf
    lo = 0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 1, n - k))
    return [round(lo, 6), round(hi, 6)]


def upper_one_sided(k: int, n: int, conf: float = 0.95) -> float | None:
    """Exact one-sided upper bound (k = 0: 1 - (1 - conf) ** (1 / n))."""
    if n <= 0:
        return None
    if k >= n:
        return 1.0
    return round(float(beta.ppf(conf, k + 1, n - k)), 6)
