"""D62, design version 4: the fixed rules, the force page and the stored numbers. MuJoCo is blocked; made-up values only."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import press_forces as N  # noqa: E402
import press_rule as P  # noqa: E402

GRID = json.loads((HERE / "press_grid.json").read_bytes())["cells"]
A, B = GRID[0], GRID[-1]
OK = {"press_deg": 0.3, "shift_mm": 0.4, "phase_failures": [], "contact": True, "smallest_force_n": 3.0}


def row(cell, place="a", side="-y", before=(0.4, -0.8, 0.1), after=(0.0, 0.1, 0.1), **kw):
    return {**OK, "cell": cell["name"], "place": place, "side": side, "before": before, "after": after, **kw}


def test_the_axis_that_does_not_matter_is_not_asked_for():
    assert P.left("-y", (0, 0, 3.0)) == 0 and P.left("+y", (0, 0, 3.0)) == 0 and P.left("+x", (3.0, 0, 0)) == 0
    assert P.left("+x", (0, 0.3, 0.4)) == pytest.approx(0.5) and P.left("-y", (0.3, 0.4, 0)) == pytest.approx(0.5)


@pytest.mark.parametrize("change, word", [({}, None), ({"press_deg": 2.01}, "pressing"), ({"shift_mm": 1.01}, "1.0 mm"), ({"shift_mm": None}, "missing"), ({"press_deg": float("nan")}, "missing"), ({"press_deg": True}, "missing"),
                                          ({"phase_failures": ["5.3 support"]}, "support"), ({"phase_failures": None}, "missing"), ({"turn_deg": 2.01, "turn_failures": []}, "above 2.0"), ({"failed": "x"}, "simulation"),
                                          ({"turn_deg": 1.0}, "missing"), ({"turn_deg": 1.0, "turn_failures": ["drift"]}, "drift"), ({"turn_deg": 2.0, "turn_failures": []}, None)])
def test_faults(change, word):
    f = P.faults({**OK, **change})
    assert (f == []) if word is None else any(word in x for x in f)


def test_settings_straightest_then_firmer_grip_then_shorter_way():
    rows = [row(c, after=(0, 0.10 if c["hold_n"] == 4 else 0.13, 0)) for c in GRID]
    r = P.choose(rows, GRID)
    assert r["chosen"] == "8N_0.4mm" and r["at_the_edge_of_the_grid"] == ["hold_n", "after_mm"]                                       # 0.03 apart counts as equal
    rows = [row(c, after=(0, 0.10 if c["name"] == "4N_0.7mm" else 0.30, 0)) for c in GRID]
    r = P.choose(rows, GRID)
    assert r["chosen"] == "4N_0.7mm" and r["at_the_edge_of_the_grid"] == ["hold_n"]
    rows = [x if x["cell"] != "4N_0.7mm" else {**x, "phase_failures": ["5.3 support"]} for x in rows]
    assert P.choose(rows, GRID)["chosen"] == "8N_0.4mm"                                                                              # one drop puts a setting out, however straight


def test_no_setting_and_what_that_is_an_answer_about():
    r = P.choose([row(c, after=(0.4, -0.5, 0)) for c in GRID], GRID)
    assert r["word"].startswith("STOP") and r["answer_about"].startswith("pressing with these fingertips")
    r = P.choose([row(c, after=(0.4, -0.8, 0), press_deg=0.01, shift_mm=0.02) for c in GRID], GRID)
    assert r["word"].startswith("STOP") and r["answer_about"].startswith("these settings only")
    assert P.choose([row(c) for c in GRID[1:]], GRID)["word"] == "INCOMPLETE" and P.choose([], GRID)["word"] == "INCOMPLETE"
    assert P.choose([row(c) for c in GRID] + [row(A, place="b")], GRID)["word"] == "INCOMPLETE"


def test_no_contact_counts_as_nothing_changed():
    r = P.choose([row(c, after=(0.4, -0.8, 0.1), contact=False, press_deg=0.0, shift_mm=0.0) if c is A else row(c) for c in GRID], GRID)
    assert r["cells"][A["name"]]["no_contact"] == 1 and r["cells"][A["name"]]["out"] == [] and r["chosen"] != A["name"]


HALF = [[(1.5, 1.0), (1.2, 0.9)], [(1.0, 0.6)], [(1.4, 1.1), (0.8, 0.7)]]


@pytest.mark.parametrize("half, quarter, stops, last, more, word", [
    (HALF, [[(0.7, 0.7)]], [], True, {}, P.LESS), (HALF, [[(0.7, 0.7)]], [], False, {}, "NOT DECIDED"), (HALF, [[(0.7, 0.9)]], [], True, {}, "NOT DECIDED"), (HALF, [], ["drop"], True, {}, "STOP"),
    ([[(1.0, 0.98)]] * 5, [], [], False, {}, "GIVE UP"), ([[(1.0, 1.1)], [(1.0, 0.7)], [(1.0, 1.3)]], [], [], True, {}, "GIVE UP"), ([], [], [], True, {}, "NOT DECIDED"),
    ([[(1.5, 0.5)], [(1.0, 1.3)], [(0.9, 1.2)]], [], [], True, {}, "NOT DECIDED"),
    (HALF, [], [], True, {"unknown": [[(1.0, 1.0)]]}, "NOT DECIDED"), (HALF, [], [], True, {"unknown": [[(1.0, 0.9)]]}, P.LESS), (HALF, [], [], True, {"unknown": []}, "NOT DECIDED"),
    (HALF, [], [], True, {"whole": [[(1.0, 1.0)], [(1.0, 1.0)]], "whole_wanted": 2}, "NOT DECIDED"), (HALF, [], [], True, {"whole": [[(1.0, 0.9)], [(1.0, 1.0)]], "whole_wanted": 2}, P.LESS),
    (HALF, [], [], True, {"whole": [[(1.0, 0.5)]], "whole_wanted": 2}, "NOT DECIDED"), (HALF, [], [], True, {"whole": [], "whole_wanted": 4}, "NOT DECIDED")])
def test_one_word_for_every_result(half, quarter, stops, last, more, word):
    assert P.verdict(half, quarter, stops, last, **more)["word"] == word


def test_the_estimate_is_exact_without_scatter_and_the_sentence():
    est, lo, hi = P.gone([[(1.0, np.sqrt(0.6))], [(1.4, 1.4 * np.sqrt(0.6))], []])
    assert est == pytest.approx(0.4) and lo == pytest.approx(0.4) and hi == pytest.approx(0.4)
    assert P.sentence(68) == "No drop in 68 pressings. One in 23 could still drop the cube; a scored run needs about 120."


def test_no_job_can_pass_the_cap():
    s = P.CAP_H * 3600 / P.SLOW
    assert P.SLOW == 22 and P.may_start(0, s) and not P.may_start(0, s + 1) and not P.may_start(59.9, 100)


# ---- the force page ----------------------------------------------------------------------------------------------------------------------------------------
def test_the_model_meets_the_hand_formulas():
    """Straight cube, push through the model until it slides: the force must be near the one that makes the whole cube slide or turn away from the near edge."""
    for side, w, weight in (("y", "palm", 0.0), ("+x", "down", -N.WEIGHT), ("+x", "up", N.WEIGHT)):
        f = N.needed(8.0, side)
        most = N.press(side, 8.0, np.zeros((1, 3)), (w,), after=1.5)["most"][0]
        assert f["makes crooked about the pad normal"] * 0.9 < most - weight < f["slides"] * 1.02, (side, w)


def test_the_model_keeps_a_held_cube_in_its_place():
    c = N.Held("+x", 4.0, np.array([[0.3, -0.6, 0.2], [0, 0, 0]]))
    assert np.abs(c.u[:, :3]).max() < 0.05 and np.abs(c.crooked()[1]).max() < 0.05 and c.left < 0.05


def test_a_push_that_is_too_weak_does_nothing_and_a_long_one_turns_a_straight_cube():
    s = np.zeros((1, 3))
    assert np.abs(N.press("y", 8.0, s, ("out",), beyond=0.02)["after"]).max() < 0.05
    assert abs(N.press("y", 8.0, s, ("out",), beyond=2.0)["after"][0, 1]) > 0.8


def test_the_lever_is_near_the_measured_one():
    assert 12.6 < N.LEVER < 16 and abs(N.TURN - 15.6) < 2                                   # P-167: 12.6 to 14.0 mm, 0.28 Nm at 18 N


# ---- the page -----------------------------------------------------------------------------------------------------------------------------------------------
def test_the_page_quotes_the_stored_numbers():
    d, f = (json.loads((HERE / "results" / n).read_bytes()) for n in ("press_plan_numbers_v4_2026-12-24.json", "press_forces_2026-12-24.json"))
    room = json.loads((HERE / "results/press_room_5mm_2026-12-24.json").read_bytes())["by_side"]
    page = " ".join((HERE / "DESIGN_V4.md").read_text(encoding="utf-8").split())
    assert "@@" not in page
    p = d["plan"]
    for k, h in p["hours"].items():
        assert f"| {h['usual']} | {h['slow machine']} |" in page, k
    for k, v in d["rule_percent"].items():
        if isinstance(v, dict):
            assert f"| {k} | {v[P.LESS]} | {v['NOT DECIDED']} | {v['GIVE UP']} | {v['STOP']} |" in page, k
    assert ", ".join(x["tour"] for x in p["order"]) in page and f"{p['half_turns']['all']} half turns" in page and f"{p['quarter_turns']} quarter turns" in page and p["sentence"] in page
    assert f"{round(100 * p['part_of_the_mean_square_in_the_four_known_turns'])} %" in page
    for s in ("+x", "y"):
        for n in ("4", "8"):
            v = f["needed"][f"{s}, {n} N"]
            assert f"| {n} N | {v['straightens about the pad normal']:.1f} | {v['straightens about the second axis']:.1f} | {v['makes crooked about the pad normal']:.1f} | {v['slides']:.1f} |" in page, (s, n)
        for c in GRID:
            v = f["new_push"][f"{s}, {c['name']}"]
            assert f"{v['before']:.2f} to {v['after']:.2f}" in page, (s, c)
    for c, v in f["forecast_for_the_settings"]["cells"].items():
        assert f"| {c.replace('N_', ' N, ').replace('mm', ' mm')} | {v['before']:.2f} | {v['after']:.2f} | {v['largest_shift_mm']:.1f} |" in page, c
    t = f["forecast_for_the_trial"]
    assert f"{t['largest_push_n']} N" in page and f"{t['refuted_outside_n'][0]} to {t['refuted_outside_n'][1]} N" in page
    for s in room.values():
        assert f"{s['least_between_the_arms_mm']:.1f} mm" in page and f"{s['between_the_arms_with_the_cube_3_mm_beside_mm']:.1f} mm" in page
    assert f["forecast_for_the_settings"]["chosen"] is None and p["hours"]["together"]["slow machine"] <= P.CAP_H
