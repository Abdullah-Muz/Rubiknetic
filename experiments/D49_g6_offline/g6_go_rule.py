"""Go / no-go rule before the long registered solves (draft v3.1, V3-4; UNSCORED; PROPOSAL). Standard library only.

All preparation solves together give ``n`` operations begun and ``f`` operations failed. The long stage is registered only
if ``f`` is at most ``allowed_failures(n)``: the smallest limit that a robot failing 1 % of its operations keeps with a
probability of at least 90 %. ``pass_probability`` gives the exact chance of a robot with another rate, also when a share
of the failures ends the solve early (which lowers ``n``). ``ASSUMPTION``: operations fail independently at one rate."""
from __future__ import annotations

import math
from collections import defaultdict

GOOD_RATE, MAX_WRONG_STOP = 0.01, 0.10


def binom_cdf(c: int, n: int, p: float) -> float:
    return math.fsum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(c + 1))


def allowed_failures(n: int, good: float = GOOD_RATE, wrong_stop: float = MAX_WRONG_STOP) -> int:
    if n < 1:
        raise ValueError("no operation was begun")
    c = 0
    while binom_cdf(c, n, good) < 1 - wrong_stop:
        c += 1
    return c


def go(n: int, f: int) -> bool:
    return n >= 1 and f <= allowed_failures(n)


def pass_probability(lengths: list[int], p: float, ends: float = 0.0) -> float:
    """``lengths``: planned operations of each solve; ``ends``: share of failures that end the solve."""
    total = {(0, 0): 1.0}
    for length in lengths:
        one, live = defaultdict(float), {0: 1.0}
        for i in range(1, length + 1):
            nxt = defaultdict(float)
            for f, q in live.items():
                nxt[f] += q * (1 - p)
                one[(i, f + 1)] += q * p * ends
                nxt[f + 1] += q * p * (1 - ends)
            live = {f: q for f, q in nxt.items() if q > 1e-12}
        for f, q in live.items():
            one[(length, f)] += q
        new = defaultdict(float)
        for (a, b), q in total.items():
            for (c, d), r in one.items():
                if q * r > 1e-12:
                    new[(a + c, b + d)] += q * r
        total = new
    limit = {n: allowed_failures(n) for n in {k[0] for k in total}}
    return math.fsum(q for (n, f), q in total.items() if f <= limit[n])
