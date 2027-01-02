"""D76: the replay on made-up loads, and the numbers of the page against the results."""
import importlib.util
import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("d76_watch_memory", HERE / "watch_memory.py")
W = importlib.util.module_from_spec(_s)
_s.loader.exec_module(W)
TEXT = (HERE / "README.md").read_text(encoding="utf-8")
M, C, S = (json.loads((HERE / f"results/{n}.json").read_text(encoding="utf-8")) for n in ("watch_memory", "chance", "second_reading"))
EXP = HERE.parent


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


def flat(p):
    return re.sub(r"\s+", " ", re.sub(r"\n> ?", "\n", p.read_text(encoding="utf-8")).replace("**", ""))


def test_the_statement_is_short_and_its_numbers_are_those_of_the_results():
    s = re.search(r"^## For the user.*?\n(.*?)(?=^## )", TEXT, re.M | re.S)[1]
    s = " ".join(re.sub(r"[>*]", "", s).split())
    assert len(s.split()) <= 200
    t = S["turns"]
    assert round(10 * t["at least one, 20 clean tours"]) == round(10 * t["at least one, with the turns of the planned-fault tours"]) == 4 and "about 4 in 10" in s
    p = [v["as it is"] for k, q in S.items() if "planned-fault tours" in k for v in q.values()]
    assert len(p) == 6 and 0.25 <= min(p) and max(p) <= 0.5 and 1 / 3 < (min(p) + max(p)) / 2 < 0.4 and "a little above 1 in 3 (1 in 4 to 1 in 2 is fair)" in s
    assert abs(S["a practice round and then the scored run, repaired"] - C["chance to pass"]["and anything else in the tours without a fault"]["mean"]) < 0.03 and "stays about the same" in s
    for w in ("45 to 67 computing hours", "80 to 85 hours", "0.175, with luck", "within 0.15 seconds", "You can decide otherwise"):
        assert w in s, w


def test_the_rows_by_grip_are_those_of_the_second_reading():
    a, b = (next(q for k, q in S.items() if k.startswith(n)) for n in ("chance to pass", "the same with all"))
    for row, key in (("both tours", "both"), ("one", "one"), ("neither", "none")):
        v = [x[f"arm A from above in {key}"][k] for x in (a, b) for k in ("as it is", "with the repair")]
        assert f"| {row} | " + " | ".join(f"{100 * x:.0f} %" for x in v) + " |" in TEXT, row
    assert "**37 %**" in TEXT and S["a practice round and then the scored run, repaired"] == 0.37 and S["the scored run, once the practice round has passed"] == 0.52
    parts = (2 * 7.7 + 5.9 + 6 + 54, 2 * 7.7 + 5.9 + 10 + 54)
    assert 80 <= parts[0] and parts[1] <= 85.5


def test_one_set_of_numbers_on_every_page():
    """What the user reads about the chances is the same everywhere."""
    sheet, block, readme, report = (flat(p) for p in (EXP / "D70_before_d3/SCORED_START_SHEET.md", EXP / "D71_g4_result_texts/RESULT_REPORT_TEMPLATES.md", EXP.parent / "README.md", EXP.parent / "docs/G7_TECH_REPORT_DRAFT.md"))
    for text in (sheet, block, readme, report):
        assert "a little above 1 in 3" in text and "1 in 4 " in text and re.search(r"38 %.{0,40}43 %", text)
        assert not re.search(r"about 4 in 10 (for|to) (a )?pass|75 to 80 hours", text)
    assert "80 to 85 hours" in sheet and "45 to 67 hours" in sheet
    for text in (sheet, block, report, flat(EXP / "D75_early_release_margin/README.md")):
        assert "from above" in text and "looked up" in text and re.search("decision|decided", text)
