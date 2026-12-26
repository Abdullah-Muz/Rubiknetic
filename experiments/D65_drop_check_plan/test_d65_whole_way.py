"""D65: version 2 of the plan against its stored numbers, and the reckoning of the whole way. Offline."""
import json
import re
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import read_ten_tours as T  # noqa: E402
import whole_way as W  # noqa: E402

OUT = json.loads((HERE / "results/whole_way_2026-12-26.json").read_bytes())
PAGE = (HERE / "DROP_CHECK_PLAN_V2.md").read_text(encoding="utf-8")


def test_the_reckoning():
    assert [round(W.ways()[k], 2) for k in ("1 leave it", "2 allow one", "aiming, 1 leave it", "aiming and 4 in one round")] == [0.32, 0.40, 0.48, 0.60] and round(W.ways(back=False)["4 alone, with a round"], 2) == 0.28      # the reviewer's own values, c8142bf4
    assert W.twist_ok(0.5, 0.0, 20) == pytest.approx(0.5, abs=1e-6) and W.twist_ok(0.5, 0.0, 10) == pytest.approx(0.5 ** 0.5, abs=1e-6)
    assert W.ways(fault=0)["1 leave it"] == pytest.approx(0.5 * 0.77, abs=0.002)                          # the aiming page: 0.39; it rounds 23 %
    w = W.ways()
    assert w["2 allow one"] < W.ways(fault=0)["2 allow one"] and w["4 alone, with a round"] > W.ways(back=False)["4 alone, with a round"]
    assert W.ways(back=False)["4 alone, with a round"] < w["1 leave it"]                                  # no gain
    for k, name in (("with the fault tours", {}), ("20 clean tours only", {"fault": 0}), ("with the fault tours, a failed round ends it", {"back": False})):
        assert OUT["chances"][k] == {a: round(b, 2) for a, b in W.ways(**name).items()}


def row(start):
    return [c.strip().strip("*") for c in next(x for x in PAGE.splitlines() if x.replace("*", "").startswith(f"| {start}")).split("|")[2:-1]]


def test_the_page_has_the_stored_numbers():
    c, f = OUT["chances"]["20 clean tours only"], OUT["chances"]["with the fault tours"]
    for start, key in (("today's robot |", "1 leave it"), ("today's robot, one", "2 allow one"), ("aiming, the check left", "aiming, 1 leave it"), ("aiming and way 4 in one round |", "aiming and 4 in one round")):
        assert row(start) == [f"{c[key]:.2f}", f"{f[key]:.2f}"], start
    e = "4 alone, with a round"
    assert row("way 4 alone, with") == [f"{OUT['chances']['20 clean tours only, a failed round ends it'][e]:.2f}", f"{OUT['chances']['with the fault tours, a failed round ends it'][e]:.2f}"]
    n = OUT["chances"]["with the fault tours, a failed round ends it"]
    assert f"they read {n['aiming, 1 leave it']:.2f} and {n['aiming and 4 in one round']:.2f}" in PAGE
    for start, key in (("0.75 times", "0.75"), ("0.9 times", "0.9"), ("as recorded", "1"), ("1.1 times", "1.1"), ("1.25 times", "1.25")):
        s = OUT["longer or shorter"][key]
        assert all(abs(float(c.removesuffix(" %")) - 100 * v) <= 0.51 for c, v in zip(row(start), s.values(), strict=True)), start
    a = OUT["at least one false alarm"]
    assert [round(100 * v) for v in a.values()] == [23, 27, 33] and "about 27 %" in PAGE and "up to 18 % of tours" in PAGE and "1.3 to 2.2 s" in PAGE and "55.03 to 55.40 mm" in PAGE


def test_the_page_says_what_was_asked():
    assert T.checksum() == "471b97c9240b8f46"                                                                # the programs named in P-269 are untouched
    assert all(x in PAGE for x in ("P-201 (3), P-210 (3) and P-212 (6)", "P-269", "not a rate", "s28149", "-0.3 and +0.75 mm", "not separable", "A false alarm in a fault tour still fails", "No answer exists", "Tours in which a cube was lost end the aiming test and are not read here.", "among them three of the six we know", "0.32 against 0.40"))
    assert [PAGE.index(f"**{q}. ") for q in "ABCD"] == sorted(PAGE.index(f"**{q}. ") for q in "ABCD") and not re.search(r"38\s*(%|to|-|/)\s*58", PAGE)
    assert "REPLACED by `DROP_CHECK_PLAN_V2.md`" in (HERE / "DROP_CHECK_PLAN.md").read_text(encoding="utf-8")
