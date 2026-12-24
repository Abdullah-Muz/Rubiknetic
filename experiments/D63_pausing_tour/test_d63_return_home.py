"""D63, W-14: the first part of a G5 tour ends exactly where a second plan begins. Checked with D61's independent check, which shares no code with the planner. No MuJoCo."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "D61_g6_long_plans")]
import arm_moves as A  # noqa: E402
import plan_check as PC  # noqa: E402
import return_home as RH  # noqa: E402

from rubiknetic.cube_logic import random_scramble  # noqa: E402

P, CHECK = RH.HomePlanner(), PC.PlanCheck()
START = PC.START


def followed(steps, moves):
    """Problems that the independent check finds in the steps, and the turns it worked out from the geometry."""
    return CHECK.follow({"start_grasp": START, "already_done": None, "steps": [{**s, "edge": list(s["edge"])} for s in steps], "turns": [str(m) for m in moves]})


@pytest.mark.parametrize("seed", range(886000, 886012))
def test_a_second_plan_from_the_start_continues_the_first(seed):
    first, second = random_scramble(3, seed), random_scramble(6, seed + 50)
    a, b = P.plan(first, unrolled=True), P.f.plan(second, START)                             # b: G4's own planner, as if nothing had been before
    both = [*a["steps"], *b["steps"]]
    assert followed(both, [*first, *second])[0] == []
    rolls = [total for _, _, total in A.rolls_of_b(both)]
    assert max(rolls) <= 180 and rolls[-len(A.rolls_of_b(b["steps"])):] == [t for *_, t in A.rolls_of_b(b["steps"])]     # arm B begins the second plan like a fresh one


def test_g4s_own_goal_does_not_end_there_and_the_check_sees_it():
    wrong = 0
    for seed in range(886000, 886012):
        first, second = random_scramble(3, seed), random_scramble(6, seed + 50)
        a, b = P.plan(first, home=False), P.f.plan(second, START)
        assert tuple(P.f.plan(first, START)["cost"]) == a["cost"] <= P.plan(first)["cost"] <= P.plan(first, unrolled=True)["cost"]
        wrong += followed([*a["steps"], *b["steps"]], [*first, *second])[0] != []
    assert wrong >= 10


def test_without_the_roll_the_joint_would_go_too_far_for_some_tour():
    """At the start grasp, but arm B still rolled: with the second plan the sum passes 180 degrees."""
    worst = 0
    for seed in range(886000, 886040):
        a, b = P.plan(random_scramble(3, seed)), P.f.plan(random_scramble(6, seed + 50), START)
        worst = max(worst, *[t for *_, t in A.rolls_of_b([*a["steps"], *b["steps"]])])
    assert worst > 180, worst


def test_the_same_plan_every_time():
    m = random_scramble(3, 886003)
    assert P.plan(m, unrolled=True) == RH.HomePlanner().plan(m, unrolled=True)
