"""Go / no-go rule before the long registered solves (draft v3.1, V3-4; UNSCORED; PROPOSAL). Standard library only.

All preparation solves together give ``n`` operations begun and ``f`` operations failed. The long stage is registered only
if ``f`` is at most ``allowed_failures(n)``: the smallest limit that a robot failing 1 % of its operations keeps with a
probability of at least 90 %. ``pass_probability`` gives the exact chance of a robot with another rate, also when a share
of the failures ends the solve early (which lowers ``n``). ``ASSUMPTION``: operations fail independently at one rate.

Minimum (review G1): all ``PLANNED_SOLVES`` preparation solves have a record, and together they began at least ``MIN_OPS`` operations.
200 and not 300: if every failure ends its solve, a robot failing 1 % of its operations has fewer than 300 operations in 47 % of the
cases and would be stopped for that alone; with 200 it is stopped in 9 % in all, and a robot failing 4 % passes in 4 %."""
from __future__ import annotations

import math
from collections import defaultdict

GOOD_RATE, MAX_WRONG_STOP = 0.01, 0.10
PLANNED_SOLVES, MIN_OPS = 7, 200
TWO_SETS_NOTE = ("Chance of a wrong go: a poor robot (4 % of its operations fail) gets 'go' in up to 4 % of cases with one set, and in up to about 8 % if a "
                 "second set is tried; if failures cluster in some solves, up to about 8 % and 16 %.")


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
    """The count alone; ``decide`` also asks for the seven records."""
    return n >= MIN_OPS and f <= allowed_failures(n)


def decide(solves: list[dict]) -> dict:
    """``solves``: every preparation solve that was begun, {"record": bool, "ops": begun, "failed_ops": failed, "solved": bool,
    "not_outside": bool}. A failed solve without a failed operation, and a solve that ended without a record for any cause that is not a proven
    outside crash (our own crash, an unproven end, a stop by somebody), count as one failure each. A solve
    without a record is not evidence for the robot: it has to be replaced by another preparation solve, and is reported."""
    rec = [s for s in solves if s["record"]]
    n = sum(s["ops"] for s in rec)
    f = sum(max(s["failed_ops"], 0 if s["solved"] else 1) for s in rec) + sum(1 for s in solves if not s["record"] and s["not_outside"])
    why = []
    if len(rec) < PLANNED_SOLVES:
        why.append(f"{len(rec)} of {PLANNED_SOLVES} solves have a record")
    if n < MIN_OPS:
        why.append(f"{n} operations, at least {MIN_OPS} are needed")
    if n and f > allowed_failures(n):
        why.append(f"{f} failures in {n} operations, {allowed_failures(n)} are allowed")
    return {"go": not why, "operations": n, "failures": f, "without_record": len(solves) - len(rec), "reasons": why}


def pass_probability(lengths: list[int], p: float, ends: float = 0.0, min_ops: int = MIN_OPS) -> float:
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
    return math.fsum(q for (n, f), q in total.items() if n >= min_ops and f <= limit[n])
