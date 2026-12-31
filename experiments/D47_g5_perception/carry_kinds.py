"""D47 (DEVELOPMENT; 2026-12-31): which kinds of carry stand in stored PLANS (hand directions before and after). Opens no record and no slide; standard library only.

  python -B carry_kinds.py FOLDER_WITH_seq_PLANS AIM_NUMBERS_JSON      prints JSON (source of BLIND_TEST_SLIDE_CHOICE_DRAFT.md section 2)

A kind = approach axis and pad axis of arm A's hand in the room, before and after, as D59 expected_slide.py names it. ``after_an_aimed_receive``: carries in a grasp that arm A received for a half turn (aim.py)."""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def whole(R):
    return [[round(x) for x in row] for row in R]


def times(A, B):
    return [[sum(a * B[k][j] for k, a in enumerate(row)) for j in range(3)] for row in A]


def direction(W) -> str:
    def axis(c):
        v = [row[c] for row in W]
        i = max(range(3), key=lambda n: abs(v[n]))
        return ("-" if v[i] < 0 else "+") + "xyz"[i]
    return f"{axis(2)} {axis(1)}"


def count(plans: list[tuple[str, list]], start) -> dict:
    n, tours, aimed_n = Counter(), defaultdict(set), 0
    for name, ops in plans:
        W, aimed = start, False
        for o, after in zip(ops, [*ops[1:], None]):
            if o["op"] == "a_receive":
                W = whole(o["plan"]["chosen"]["R_grasp"])
                aimed = after is not None and after["op"] == "turn" and after["move"].endswith("2")
            elif o["op"] == "carry":
                new = times(whole(o["plan"]["Qc"]), W)
                kind = f"{direction(W)} to {direction(new)}"
                n[kind] += 1
                tours[kind].add(name)
                aimed_n += aimed
                W = new
    return {"carries": sum(n.values()), "after_an_aimed_receive": aimed_n, "kinds": {k: {"carries": v, "tours": len(tours[k])} for k, v in n.most_common()}}


if __name__ == "__main__":
    files = sorted(Path(sys.argv[1]).glob("seq_*.json"))
    first = json.loads(Path(sys.argv[2]).read_bytes())["fixed_numbers"]["start_direction_of_the_hand"]
    print(json.dumps(count([(f.name, json.loads(f.read_bytes())["ops"]) for f in files], first), indent=1))
