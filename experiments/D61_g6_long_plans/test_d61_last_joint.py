"""D61: the analysis of arm B's last joint. MuJoCo is blocked. The records of D10, PR2 and PR3 are read from another checkout (D61_PR3_ROOT); without them that test is skipped."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import os  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arm_b_last_joint as L  # noqa: E402
import arm_b_limit_model as J  # noqa: E402

ROOT = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))


def test_worst_case_over_all_cheapest_ways():
    b = L.between_turns()
    assert all(w["rolls"] == [0, 180] for w in b["ways"].values())                # never 270 or 360 between two turns
    h = b["half_turn_on_x_after_180"]
    assert (h["room_deg"], h["most_receives_before_it"], h["worst_deg"], h["worst_with_retries_deg"]) == (3.43, 3, 369.32, 382.07)


def test_every_plan_stays_within_the_ways_found():
    """30 registered six-turn draws and one plan of 20 turns: receives and rolls before each turn are among those of ``between_turns``."""
    ways, P = L.between_turns()["ways"], L.M.LP.FrozenPlanner()
    for moves in [L.random_scramble(6, s + 500000) for s in L.SCORED] + [L.random_scramble(20, 886000)]:
        steps = P.plan(moves, L.M.RL.START_GRASP)["steps"]
        n, rolled = 0, {i: t for i, _, t in L.rolls_of_b(steps)}
        for i, s in enumerate(steps):
            n += s["kind"] == "handoff" and s["edge"][1] == "A"
            if s["kind"] == "turn":
                w = ways[f"{s['face_dir']}, {'half' if s['edge'][3] == 2 else 'quarter'}"]
                assert n in w["receives"] and rolled[i] in w["rolls"]
                n = 0


@pytest.mark.parametrize("past,short,stops", [(-3.43, 0, False), (0.0, 0, False), (1.0, 1.0, False), (3.0, 3.0, True), (9.32, 9.3, True)])
def test_model_of_the_joint(past, short, stops):
    r = J.turn(J.ARM + 0.002, L.PRE + 180 + 3.4263 + past, 180, L.PRE)
    assert abs(r["short_by_deg"] - short) < 0.05 and (r["stall_stop_at_s"] is not None) == stops


@pytest.mark.skipif(not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3").is_dir(), reason="the records are not here")
def test_records():
    r = L.records(ROOT)
    g = r["groups"]["+x, half, rolled 180"]
    assert r["turns"] == 140 and r["roll_sign"] == [-1.0]
    assert (g["by_round"], g["end_deg"], g["stopped"]) == ({"D10": 3, "PR2": 6, "PR3": 9}, [356.57, 357.76], 0)
    assert max(v["lag"]["max"] for v in r["groups"].values()) < 0.08
