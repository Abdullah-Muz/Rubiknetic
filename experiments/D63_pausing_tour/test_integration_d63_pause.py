"""D63: pauses that only take pictures, as G5's monitor and the end of a tour need them (2027-01-01). Toy only; no MuJoCo, no planner."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pause as P  # noqa: E402
import toy_world as W  # noqa: E402
from test_d63_pausing import G4, PAUSING, pauser, same, tour  # noqa: E402

KINDS = "tbactybat"


def with_pauses(at):
    """The whole plan with a pause in front of each of these operations."""
    p = W.plan(KINDS)
    ops = []
    for i, o in enumerate(p["ops"]):
        ops += [*([{**P.pause_op(W.QA0), "nomA": o["nomA"]}] * at.count(i)), o]
    return {**p, "ops": ops}


def test_five_pauses_for_pictures_with_operations_between_them_do_not_end_the_tour(tmp_path):
    """Before, only a pause that brought operations began the count anew, so the fourth pause for pictures ended a tour that had flown between all of them."""
    got = tour(tmp_path, with_pauses([0, 1, 4, 5, 8]), PAUSING, pauser(lambda _m: []))
    assert got[0]["safe_stop"] is None and [e["outcome"] for e in got[0]["pauses"]] == [P.PICTURES_ONLY] * 5
    same(tour(tmp_path, W.plan(KINDS), G4), got)


def test_four_at_the_same_place_still_end_it(tmp_path):
    rec, *_ = tour(tmp_path, with_pauses([1, 1, 1, 1]), PAUSING, pauser(lambda _m: []))
    assert [e["outcome"] for e in rec["pauses"]] == [P.PICTURES_ONLY] * 3 + [P.TOO_MANY] and rec["safe_stop"]["op"] == 1
