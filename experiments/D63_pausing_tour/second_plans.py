"""D63, M3: how do the answers of the project's solver to a hidden part of three turns begin? No planner, no MuJoCo (UNSCORED; 2027-01-01, after REVIEW_REPAIRS_2027-01-01.md, R4).

  python -B second_plans.py [N]      prints JSON

The second plan of a G5 tour undoes the hidden turns, so its first turn is no free draw: it mostly undoes the last hidden one. Hidden rows: ``random_scramble(3, 886000 + n)``, the development draws of
``return_home.py``. Solver and its rising limit as in D59 ``camera_planner.py`` (``_solve``). Where the robot makes a turn, and with what the first part ends, is the planner's business and is NOT seen here.
"""
from __future__ import annotations

import json
import sys
from collections import Counter

from rubiknetic.cube_logic import CubieCube, random_scramble, to_string
from rubiknetic.cube_solve.solver import solve

SEED, MAX_CAP = 886000, 6


def answer(cube) -> list:
    for cap in range(MAX_CAP + 1):
        r = solve(cube, max_length=cap, timeout_s=20)
        if r.status == "solved":
            return r.moves
    raise RuntimeError("no answer")


def count(n: int) -> dict:
    first, last, swap, which = Counter(), Counter(), 0, []
    for i in range(n):
        hidden = random_scramble(3, SEED + i)
        cube = CubieCube().apply_all(hidden)
        got = answer(cube)
        first[to_string(got[:1])] += 1
        if to_string(got[:1]) == "U2":
            which.append(i)
            last[hidden[-1].face] += 1
            if hidden[-1].face != "U":                       # does the answer still solve the cube if its first two turns change places?
                swap += len(got) > 1 and cube.apply_all([got[1], got[0], *got[2:]]).is_solved()
    return {"rows": n, "hidden": f"random_scramble(3, {SEED} + n)", "begin_with_U2": len(which), "of_these_last_hidden_turn": dict(sorted(last.items())), "the_two_turns_may_change_places": swap, "first_turn": dict(sorted(first.items())), "their_numbers": which}


if __name__ == "__main__":
    print(json.dumps(count(int(sys.argv[1]) if len(sys.argv) > 1 else 1000), indent=1))
