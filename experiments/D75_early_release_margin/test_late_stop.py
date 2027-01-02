"""D75: the reckoning on made-up loads and touches, and the numbers the page names."""
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("d75_late_stop", HERE / "late_stop.py")
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)
RES = json.loads((HERE / "results/late_stop.json").read_text(encoding="utf-8"))
ROW = {r["trial"]: r for r in RES["rows"]}


def test_last_touch_needs_a_tenth_of_a_second():
    t = np.arange(0, 1, 0.005)
    f = np.zeros((len(t), 4))
    f[(t < 0.2) | ((t > 0.24) & (t < 0.26)), 0] = 1.0
    assert abs(L.last_touch(t, f, 0.0) - 0.26) < 0.006 and max(L.pauses(t, f, 0.0, 0.5))[0] < 0.05
    f[:, 1] = 1.0
    assert L.last_touch(t, f, 0.0) is None


def test_a_load_that_ends_early_still_reads_ok_and_the_stop_is_late():
    heavy, none_ = np.full(30, 1.0), np.zeros(30)
    assert L.stop_if_left_at(0.05, heavy) == 0.3 and L.stop_if_left_at(0.005, heavy) == 0.15 and L.stop_if_left_at(0.15, none_) == 0.15
    a, b = L.late_if(heavy)
    assert 0.01 <= a <= 0.02 and abs(b - 0.095) < 1e-6 and L.late_if(none_) is None


def test_the_numbers_of_the_page():
    a = ROW["A06"]
    assert (a["stopped by"], a["stop_s"], a["left_s"], a["after_s"]) == ("watch", 0.3, 0.125, 0.175)
    assert a["without the final touch"] == {"left_s": 0.085, "after_s": 0.215, "the touch lasted, s": 0.01, "pause before it, s": 0.03}
    score = {x["id"]: x["options"]["a"] for x in json.loads((HERE.parent / "D45_drop_injection/results_stage0/score_options.json").read_text(encoding="utf-8"))["trials"] if "a" in x["options"]}
    for k, r in ROW.items():
        if k in score:
            v = score[k].get("watch_after_last_contact_s" if r["stopped by"] == "watch" else "after_last_contact_s")
            assert (v is None) == (r["after_s"] is None) and (v is None or abs(v - r["after_s"]) < 0.0006), k
    assert [ROW[k]["after_s"] for k in ("28134", "28143", "28144")] == [-1.745, 0.04, -0.05]
    assert max(r["longest pause without touch before the stop, s"] for r in ROW.values() if r["grip"] == "one layer" and r["held from above"]) == 0.04
    c = RES["chance"]
    assert (c["one-layer early releases, held from above"], c["stopped too late"], c["slid off within the first look"]) == (6, 0, 1)
    assert [round(100 * v) for k, v in c.items() if isinstance(v, float)] == [39, 63, 31]
    assert all(r["arm B's opening at the first look, mm"] > 86 for r in ROW.values() if "arm B's opening at the first look, mm" in r)
