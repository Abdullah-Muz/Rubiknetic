"""D47 step 22: parts of checker d5 and the counting rules. Synthetic numbers only; no picture, no MuJoCo, no counted rig is opened."""
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1] / "experiments/D47_g5_perception"
sys.path.insert(0, str(HERE))
import step22_d5 as D5  # noqa: E402
import step22_test as T  # noqa: E402


@pytest.mark.parametrize("shift", [(0, 0), (0.3, -0.2), (1.1, 0.7), (-2.0, 0.4)])
def test_a_common_shift_is_found_beyond_the_cut(shift):
    rng = np.random.default_rng(1)
    a = rng.uniform(0, 2 * np.pi, 200)
    n = np.stack([np.cos(a), np.sin(a)], 1)
    d = n @ np.array(shift) + rng.normal(0, 0.1, 200)
    d[:20] += rng.normal(0, 1.0, 20)
    assert np.linalg.norm(D5.robust_shift(n, d) - shift) < 0.05


def test_plate_finds_the_common_factor():
    m = np.array([(x, y, 0.3) for x in (0.4, 0.7) for y in (-0.15, 0.15)])
    r = D5.plate(m, np.repeat(m[:, None] * 1.001, 4, 1))
    assert r["factor_pct"] == pytest.approx(0.1) and r["rest_mm"] < 1e-9 and r["largest_mm"] == pytest.approx(0.3 * np.sqrt(2))


def test_without_a_word_about_the_arms_nothing_is_accepted():
    d3 = {"status": "CALIBRATED", "reasons": [], "cams": None, "diagnostics": {}}
    for arm, word in ((None, "not measured"), ("exact in the simulation", "not measured, exact in the simulation")):
        r = D5.judge({}, {}, d3, None, None, arm)
        assert r["status"] == "NOT_CALIBRATED" and r["values"]["arms"] == word
        assert ("arms not measured" in r["reasons"]) is (arm is None)


def row(kind="slip", worst=1.2, d5="CALIBRATED", seed=1):
    return {"kind": kind, "d5": d5, "seed": seed, "note": "", "truth": None if worst is None else {"worst": worst}}


@pytest.mark.parametrize("rows, met", [
    ([], False), ([row()], False), ([row(), row()], True), ([row(worst=1.51)], True), ([row(worst=0.99)] * 9, False), ([row(kind=k, worst=9) for k in T.ARMS], False), ([row(d5="NOT_CALIBRATED", worst=9)] * 9, False),
    ([row("ok", 0.2, "NOT_CALIBRATED")] * 3, False), ([row("ok", 0.2, "NOT_CALIBRATED")] * 4, True), ([row(worst=None)] * 5, False)])
def test_stop_rule(rows, met):
    assert bool(T.stop(rows)) is met


def test_order_does_not_look_at_verdicts_and_ends_when_enough_are_near():
    for verdict in ("CALIBRATED", "NOT_CALIBRATED"):
        rows, n = [], 0
        while (x := T.plan(rows)) is not None:
            rows.append(row(x[1], 1.2 if x[0] % 3 == 0 else 0.5, verdict, x[0]))
            n += 1
        assert n == len({(r["seed"], r["kind"]) for r in rows}) and sum(r["kind"] == "ok" for r in rows) == 60 and all(sum(r["kind"] == k for r in rows) == 20 for k in T.ARMS)
        near = [r for r in rows if r["kind"] in T.COUNTED and T.near(r)]
        assert len(near) >= 59 and sum(r["kind"] in T.GROUP_A for r in near) >= 30 and min(r["seed"] for r in rows) == T.FIRST
    assert T.FIRST > max(T.TUNING)


def test_limits():
    assert T.upper(1, 59) == pytest.approx(0.0779, abs=1e-3) and T.upper(0, 59) == pytest.approx(0.0495, abs=1e-3) and T.upper(3, 60) == pytest.approx(0.1242, abs=1e-3)


def test_the_checker_knows_no_label_and_no_scoring():
    text = (HERE / "step22_d5.py").read_text(encoding="utf-8")
    assert not any(w in text for w in ("step20_score", "step22_test", "import json", "open("))
