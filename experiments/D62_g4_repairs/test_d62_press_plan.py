"""D62, design version 3: the fixed rules and the stored numbers. MuJoCo is blocked; made-up values only."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import press_rule as P  # noqa: E402

OK = {"press_deg": 0.3, "shift_mm": 0.4, "phase_failures": []}


def row(cell, place="a", side="-y", before=(0.4, -0.8, 0.1), after=(0.0, 0.1, 0.1), **kw):
    return {**OK, "cell": cell, "place": place, "side": side, "before": before, "after": after, **kw}


def test_the_axis_that_does_not_matter_is_not_asked_for():
    assert P.left("-y", (0, 0, 3.0)) == 0 and P.left("+y", (0, 0, 3.0)) == 0 and P.left("+x", (3.0, 0, 0)) == 0
    assert P.left("+x", (0, 0.3, 0.4)) == pytest.approx(0.5) and P.left("-y", (0.3, 0.4, 0)) == pytest.approx(0.5)


@pytest.mark.parametrize("change, word", [({}, None), ({"press_deg": 2.01}, "pressing"), ({"shift_mm": 1.01}, "1.0 mm"), ({"shift_mm": None}, "missing"), ({"press_deg": float("nan")}, "missing"),
                                          ({"phase_failures": ["5.3 support"]}, "support"), ({"phase_failures": None}, "missing"), ({"turn_deg": 2.01, "turn_failures": []}, "above 2.0"),
                                          ({"turn_deg": 1.0}, "missing"), ({"turn_deg": 1.0, "turn_failures": ["drift"]}, "drift"), ({"turn_deg": 2.0, "turn_failures": []}, None)])
def test_faults(change, word):
    f = P.faults({**OK, **change})
    assert (f == []) if word is None else any(word in x for x in f)


def test_settings_straightest_then_firmer_grip_then_smaller_push():
    rows = [row(c, after=(0, 0.10 if c[0] == 4 else 0.13, 0)) for c in P.CELLS]
    assert P.choose(rows)["chosen"] == (16.0, 0.5)                                       # 0.03 apart counts as equal
    rows = [row(c, after=(0, 0.10 if c == (4.0, 1.0) else 0.30, 0)) for c in P.CELLS]
    assert P.choose(rows)["chosen"] == (4.0, 1.0)
    rows = [r if r["cell"] != (4.0, 1.0) else {**r, "phase_failures": ["5.3 support"]} for r in rows]
    assert P.choose(rows)["chosen"] == (16.0, 0.5)                                       # one drop puts a cell out, however straight


def test_settings_stop_or_incomplete():
    assert P.choose([row(c, after=(0.4, -0.5, 0)) for c in P.CELLS])["word"].startswith("STOP")          # less than half of the crookedness gone
    assert P.choose([row(c) for c in P.CELLS[1:]])["word"] == "INCOMPLETE" and P.choose([])["word"] == "INCOMPLETE"
    assert P.choose([row(c) for c in P.CELLS] + [row(P.CELLS[0], place="b")])["word"] == "INCOMPLETE"


HALF = [[(1.5, 1.0), (1.2, 0.9)], [(1.0, 0.6)], [(1.4, 1.1), (0.8, 0.7)]]


@pytest.mark.parametrize("half, quarter, stops, last, word", [
    (HALF, [[(0.7, 0.7)]], [], True, "HELPS ENOUGH"), (HALF, [[(0.7, 0.7)]], [], False, "NOT DECIDED"), (HALF, [[(0.7, 0.9)]], [], True, "NOT DECIDED"), (HALF, [], ["drop"], True, "STOP"),
    ([[(1.0, 0.98)]] * 5, [], [], False, "GIVE UP"), ([[(1.0, 1.1)], [(1.0, 0.7)], [(1.0, 1.3)]], [], [], True, "GIVE UP"), ([], [], [], True, "NOT DECIDED"),
    ([[(1.5, 0.5)], [(1.0, 1.3)], [(0.9, 1.2)]], [], [], True, "NOT DECIDED")])
def test_one_word_for_every_result(half, quarter, stops, last, word):
    assert P.verdict(half, quarter, stops, last)["word"] == word


def test_the_estimate_is_exact_without_scatter():
    est, lo, hi = P.gone([[(1.0, np.sqrt(0.6))], [(1.4, 1.4 * np.sqrt(0.6))], []])
    assert est == pytest.approx(0.4) and lo == pytest.approx(0.4) and hi == pytest.approx(0.4)


def test_no_job_can_pass_the_cap():
    assert P.may_start(0, 60 * 180) and not P.may_start(0, 60 * 180 + 1) and not P.may_start(59.9, 100)


def test_the_page_quotes_the_stored_numbers():
    d = json.loads((HERE / "results/press_plan_numbers_2026-12-24.json").read_bytes())
    room = json.loads((HERE / "results/press_room_2026-12-24.json").read_bytes())
    page = " ".join((HERE / "DESIGN_V3.md").read_text(encoding="utf-8").split())
    h, p, s = d["plan"]["hours"], d["plan"], d["P-233"]
    for k in h:
        assert f"| {h[k]['usual']} | {h[k]['slow machine']} |" in page, k
    for k, v in d["rule_percent"].items():
        if isinstance(v, dict):
            assert f"| {k} | {v['HELPS ENOUGH']} | {v['NOT DECIDED']} | {v['GIVE UP']} | {v['STOP']} |" in page, k
    for k, v in s.items():
        if "_t" in k and isinstance(v, dict) and "side" in v:
            assert f"| {k.replace('_', ' ')} | {v['move']} | {v['side']} | {v['record_deg']} | {v['straight_copy_deg']} | {v['share']} | {v['share_that_P_reaches']} | {v['expected_with_P_deg']} |" in page, k
    assert ", ".join(x["tour"] for x in p["order"]) in page
    assert f"{p['half_turns']['all']} half turns" in page and f"{p['quarter_turns']} quarter turns" in page
    assert str(room["by_side"]["-y"]["least_between_the_arms_mm"])[:3] in page
    assert h["together"]["slow machine"] <= P.CAP_H
    for f in (P.G_WANTED, P.SHIFT_MAX, P.QUARTER_WORSE):
        assert str(f) in page
