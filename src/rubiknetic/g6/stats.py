"""Exact binomial intervals for G6 reporting (D49; UNSCORED; DRAFT PROPOSAL).

D48 D-2 a recommends solve-level evidence: report k successes in N started solves with an exact (Clopper-Pearson)
interval. FACT (definition): the two-sided (1 - alpha) Clopper-Pearson interval is
[Beta(alpha/2; k, n-k+1), Beta(1-alpha/2; k+1, n-k)], with 0 / 1 at k = 0 / n; the one-sided (1 - alpha) lower bound
is Beta(alpha; k, n-k+1) and the upper bound Beta(1-alpha; k+1, n-k). scipy (already a pinned dependency) supplies
the Beta quantile; ``_bisect_cdf`` is an independent pure-Python check used by the tests.
"""
from __future__ import annotations

import math

from scipy.stats import beta


def _check(k: int, n: int) -> None:
    if not (isinstance(k, int) and isinstance(n, int)) or n <= 0 or not 0 <= k <= n:
        raise ValueError(f"need integers 0 <= k <= n, n > 0 (got k={k}, n={n})")


def clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Two-sided exact interval for a binomial proportion (k successes of n)."""
    _check(k, n)
    a = 1.0 - conf
    lo = 0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 1, n - k))
    return lo, hi


def lower_bound(k: int, n: int, conf: float = 0.95) -> float:
    """One-sided exact lower bound (e.g. 'S >= x at 95 %')."""
    _check(k, n)
    return 0.0 if k == 0 else float(beta.ppf(1 - conf, k, n - k + 1))


def upper_bound(k: int, n: int, conf: float = 0.95) -> float:
    """One-sided exact upper bound (e.g. per-op failure rate <= x at 95 %)."""
    _check(k, n)
    return 1.0 if k == n else float(beta.ppf(conf, k + 1, n - k))


def _binom_cdf(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def _bisect_cdf(k: int, n: int, target: float) -> float:
    """p with P(X <= k | n, p) = target (decreasing in p), by bisection (pure Python, for cross-checks)."""
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if _binom_cdf(k, n, mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def solves_needed_zero_failures(s_target: float, conf: float = 0.95) -> int:
    """Smallest N with N clean solves (k = N) giving a one-sided lower bound >= s_target: s_target^N <= 1 - conf."""
    if not 0 < s_target < 1:
        raise ValueError("s_target must be in (0, 1)")
    return math.ceil(math.log(1 - conf) / math.log(s_target))
