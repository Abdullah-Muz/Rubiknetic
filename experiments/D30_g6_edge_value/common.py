"""D30 shared helpers: load solution pools (gen_pools.py output) and per-scramble policy evaluation."""
import json
import math

from fastplan import wall_h
from rubiknetic.cube_logic.notation import parse

SINGLE = ("first", "t22", "t20")
POOLS = ("k20", "short", "big")


def load_pools(path):
    """List of scrambles; each: seed, sols (deduplicated list of (moves string, parsed moves)), index of every named
    solution / pool member in sols, and solver times."""
    d = json.load(open(path))
    out = []
    for row in d["rows"]:
        idx, sols, named = {}, [], {}

        def add(m):
            if m not in idx:
                idx[m] = len(sols)
                sols.append((m, parse(m)))
            return idx[m]
        for k in SINGLE:
            named[k] = [add(row[k]["moves"])]
        for k in POOLS:
            named[k] = [add(m) for m in row[k]["moves"]]
        out.append({"seed": row["seed"], "sols": sols, "named": named,
                    "solve_s": {k: row[k]["solve_s"] for k in SINGLE + POOLS}})
    return d["meta"], out


def best(F, sc, members, allowed):
    """Least modelled wall time over solution indices `members` under edge set `allowed`.
    Returns (wall_h, (handoffs, reorients), length, index) or None if none is plannable. Ties: fewer handoffs,
    then fewer moves, then lower index (deterministic)."""
    b = None
    for i in members:
        mv = sc["sols"][i][1]
        c = F.cost(mv, allowed)
        if c is None:
            continue
        key = (round(wall_h(c, len(mv)), 9), c[0], len(mv), i)
        if b is None or key < b[0]:
            b = (key, c)
    if b is None:
        return None
    (w, _, L, i), c = b
    return w, c, L, i


def mean_obj(F, scs, members_of, allowed):
    """Mean over scrambles of the best modelled wall time (inf if any scramble has no plannable member)."""
    tot = 0.0
    for sc in scs:
        r = best(F, sc, members_of(sc), allowed)
        if r is None:
            return math.inf
        tot += r[0]
    return tot / len(scs)


def policy_members(sc, policy):
    """Solution indices of a policy: a named single solution, a named pool, 'pool_all' (every solution found),
    or 'big_firstK' (the first K of the big pool, in search order)."""
    if policy == "pool_all":
        return range(len(sc["sols"]))
    if policy.startswith("big_first"):
        return sc["named"]["big"][:int(policy[len("big_first"):])]
    if policy == "k20_plus_t20":
        return sc["named"]["k20"] + sc["named"]["t20"]
    return sc["named"][policy]
