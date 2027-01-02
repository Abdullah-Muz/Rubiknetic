"""D76: the replay on made-up loads, and the numbers of the page against the results."""
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("d76_watch_memory", HERE / "watch_memory.py")
W = importlib.util.module_from_spec(_s)
_s.loader.exec_module(W)
TEXT = (HERE / "README.md").read_text(encoding="utf-8")
M, C = (json.loads((HERE / f"results/{n}.json").read_text(encoding="utf-8")) for n in ("watch_memory", "chance"))


def load_until(x):
    t = np.arange(0, 1, 0.005)
    return t, np.where(t < x - 1e-9, 1.0, 0.0)


def test_the_empty_memory_costs_a_fixed_time_and_the_full_one_does_not():
    t, f = load_until(0.05)
    assert abs(W.watch(t, f, 0.15, 1.0, False) - 0.30) < 0.006 and abs(W.watch(t, f, 0.15, 1.0, True) - 0.185) < 0.006
    t, f = load_until(0.6)                                   # a slow slide: both have a full memory by then
    assert W.watch(t, f, 0.15, 1.0, False) == W.watch(t, f, 0.15, 1.0, True) < 0.6 + 0.15


def test_a_steady_load_never_stops():
    t = np.arange(0, 1, 0.005)
    assert all(W.watch(t, np.full(len(t), 0.2), 0.15, 1.0, m) is None for m in (False, True))


def test_the_numbers_of_the_page():
    d = {r["trial"]: r for r in M["drops"]}
    assert (d["A06"]["today"]["after the last touch"], d["A06"]["memory"]["after the last touch"]) == (0.175, 0.065)
    assert sum(r["stopped by"] == "watch" for r in d.values()) == 9 and all(r["today"] == r["memory"] for k, r in d.items() if "today" in r and k != "A06")
    w = [r["latest stop after the last touch, had the cube left for good at any time within the first look"] for r in d.values() if "today" in r and r["grip"] == "one layer"]
    assert (min(x["today"] for x in w), max(x["today"] for x in w), {x["memory"] for x in w}) == (0.275, 0.29, {0.15})
    g = M["good releases"]
    assert [g[k]["good releases replayed"] for k in ("D10", "PR2", "PR3", "PR4", "aiming tours", "development", "all")] == [30, 74, 82, 83, 86, 40, 395]
    assert g["all"]["would stop if armed, with memory"] == g["all"]["would stop if armed, today's watch"] == 0 and g["all"]["of them looked at more than once"] == 12 and "watch armed" not in g["all"]
    p = C["chance to pass"]
    for a, b in (("known dangers only (turns, late stop)", "the same with the longer memory"), ("and anything else in the tours without a fault", "that with the longer memory"), ("and the other planned faults by their few flights", "that, with the longer memory")):
        for k in (a, b):
            lo, hi = p[k]["8 of 10 lie between"]
            assert f"{100 * p[k]['mean']:.0f} % ({100 * lo:.0f} to {100 * hi:.0f})" in TEXT, k
    assert round(C["a practice round of ten tours passes"]["mean"], 2) == 0.71 and "71 %" in TEXT
