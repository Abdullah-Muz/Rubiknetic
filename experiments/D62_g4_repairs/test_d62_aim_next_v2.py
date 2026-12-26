"""D62, version 2 of the draft after the review 82866a05: the rule, the look, the whole way, and what the pages say. No simulation, MuJoCo is blocked."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import aim_next_numbers as N  # noqa: E402
import aim_next_numbers_v2 as V  # noqa: E402

OUT = json.loads((HERE / "results/aim_next_numbers_v2_2026-12-26.json").read_bytes())
DRAFT, PAGE = ((HERE / f).read_text(encoding="utf-8") for f in ("DRAFT_AIM_V3_NEW_TOURS_V2.md", "AIM_NEXT_FOR_THE_USER_V2.md"))


def tours(large, part, n=10, small=0.3):
    """n tours with four pairs each, ``large`` of them at 1.4 degrees; the angle leaves ``part`` of every square."""
    a = np.array([1.4 ** 2] * large + [small] * (4 - large))
    return [np.c_[a * k, a * k * part] for k in np.linspace(1.0, 1.2, n)]


def test_the_words():
    assert V.word(tours(2, 0.5)) == "LESS TWIST IN NEW TOURS" and V.word(tours(2, 0.8)) == "NOT DECIDED" and V.word(tours(2, 1.2)) == "DOES NOT HELP"
    assert V.word(tours(0, 1.2)) == "NOT DECIDED: too few large turns" and V.word(tours(1, 1.2)) == "DOES NOT HELP"          # a quarter exactly is enough
    assert V.word(tours(0, 0.5)) == "LESS TWIST IN NEW TOURS"                                                               # a gain needs no large turns


def test_too_few_large_turns_does_not_hide_harm():
    small = lambda part: [np.array([[0.36, 0.36 * part]] * 3)] * 10  # noqa: E731
    assert V.word(small(1.5)) == "NOT DECIDED: too few large turns" and V.word(small(2.0)) == "DOES NOT HELP"                 # 0.54 and 0.72 degrees squared with the angle
    assert V.look(small(1.5)[:5]) == "go on" and V.look(small(2.0)[:5]) == "end"
    for p in OUT["chances of the words, ten tours, look after five"].values():
        assert p["every square doubled"].get("NOT DECIDED: too few large turns", 0) <= 1


def test_the_order_of_the_ends():
    good = tours(2, 0.5)
    assert V.word(good, hard_stop=True) == V.word(good, hard_stop=True, complete=False) == V.word(None, hard_stop=True) == "STOP"
    assert V.word(None, complete=False) == "NOT DECIDED: not complete" and V.word(good) == "LESS TWIST IN NEW TOURS"            # the values are not even needed
    pairs = [t[:2] for t in tours(2, 0.5)]
    assert V.word(pairs[:9]) == "LESS TWIST IN NEW TOURS" and V.word(pairs[:8]) == "NOT DECIDED: too few pairs"                 # 18 and 16 pairs


def test_the_check_after_the_third_tour():
    assert V.fits(3.4 + 0.6 + 7.9, 7.9, 1890, 4830) and not V.fits(4.5 + 0.8 + 11.6 + 5, 11.6, 1890, 4830)
    assert V.fits(14.0, 14.4, 1890, 7 * 630) and not V.fits(14.0, 14.4, 1890, 7 * 690)          # the first three are the lightest: by their mean ten would fit, by the seconds of the plans they do not


def test_the_look_ends_only_with_no_gain_and_enough_large_turns():
    assert V.look(tours(2, 1.0, 5)) == "end" and V.look(tours(2, 1.3, 5)) == "end" and V.look(tours(2, 0.99, 5)) == "go on" and V.look(tours(0, 1.3, 5)) == "go on"


def test_one_tour_alone_cannot_carry_the_word():
    rng, hits = np.random.default_rng(6), 0
    for _ in range(3000):
        M = np.c_[rng.exponential(1, 10) + 0.2, rng.exponential(0.6, 10) + 0.1]
        if N.word(M).startswith("LESS"):
            hits += 1
            assert min(1 - np.delete(M, i, 0)[:, 1].sum() / np.delete(M, i, 0)[:, 0].sum() for i in range(10)) > 0
    assert hits > 300 and all(c["successes in which G falls to 0 or below without one tour"] == 0 for p in OUT["chances of the words, ten tours, look after five"].values() for c in p.values())


def test_the_whole_way():
    w = V.way()
    assert w["today's robot"] == pytest.approx(0.5 * 0.77, abs=1e-6) and V.twist_ok(0.5, 0.0, 32, 1.85) == pytest.approx(0.5)
    sure = V.way(less=1.0, g=0.999999, alarm=0.0, repaired=0.0, allowed=0.0)
    assert sure["aiming"] == pytest.approx((1 - V.QUARTER) ** 1.5 + (1 - (1 - V.QUARTER) ** 0.5) * 0.5, abs=1e-6)              # only the quarter turns are left; a failed round falls back to today's robot
    assert V.way(less=0.0)["aiming"] == pytest.approx(w["today's robot"])
    c = OUT["whole way"]["chances"]
    assert [round(v, 2) for k, v in w.items() if k in c and isinstance(v, float)] == [v for v in c.values() if isinstance(v, float)]


def test_what_the_pages_must_say():
    for t in (DRAFT, PAGE):
        assert "The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot" in t and "NOT DECIDED" in t and "58 %" not in t and not re.search(r"38\s*(%|to|-|/)\s*5[78]", t)
    assert DRAFT.splitlines()[2].startswith("**DRAFT. NOT APPROVED.") and PAGE.index("P-209") < PAGE.index("Machine-hours") and PAGE.index("first question") < PAGE.index("whole way")
    assert all(f"| {k} | {v} |" in DRAFT for k, v in N.new_tours()["tours"].items())
    assert all("x of 10 whole tours would have passed G4's own rules" in t for t in (DRAFT, PAGE)) and "the angle did harm" not in PAGE and "55 to 57 hours" in PAGE and not re.search(r"P-(183|198|210|212)", PAGE)
    c = OUT["chances of the words, ten tours, look after five"]                                  # the table of made-up cases is the stored one
    for line, name in (("gain as on paper", "full gain"), ("only half of the turns answer",) * 2, ("every turn answers half as strongly",) * 2, ("**every turn answers a quarter more strongly**", "every turn answers a quarter more strongly"),
                       ("record and angle swapped by lot", "swapped by lot"), ("every twist 14 % larger",) * 2, ("every square doubled",) * 2):
        row = [x.replace("*", "").split("/") for x in next(q for q in DRAFT.splitlines() if q.startswith(f"| {line} |")).split("|")[2:5]]
        for i, p in enumerate(("round 3", "all 18 tours")):
            v = c[p][name]
            got = [sum(v.get(k, 0) for k in ks) for ks in (("LESS TWIST IN NEW TOURS",), ("NOT DECIDED", "NOT DECIDED: too few large turns"), ("DOES NOT HELP", "ended after five: does not help"))]
            assert all(abs(int(row[j][i]) - got[j]) <= 1 for j in range(3)), (line, p, got)
    h = OUT["hours"]
    assert f"| **together** | **{h['as in step 1']['together']}** | **{h['usual']['together']}** | **{h['slow']['together']}** |" in DRAFT
    for f, n in (("DRAFT_AIM_V3_NEW_TOURS.md", "DRAFT_AIM_V3_NEW_TOURS_V2.md"), ("AIM_STEP2_EXPLAINED_AND_NEXT.md", "AIM_NEXT_FOR_THE_USER_V2.md")):
        assert (HERE / f).read_text(encoding="utf-8").splitlines()[4].startswith(f"**REPLACED by `{n}`")
