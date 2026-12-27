"""D66: the programs on made-up turns, and the page against the stored results. Offline; no MuJoCo."""
import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import swing as W  # noqa: E402
import tables as T  # noqa: E402

PAGE = (HERE / "RCA_G4.md").read_text(encoding="utf-8")
SW, AIM, REL, RISK, MAR, TWICE = (json.loads((HERE / f"results/{n}.json").read_bytes()) for n in ("swing", "aim", "releases", "risk", "margins", "margins_second"))
TRUE = np.array([0.7, 1.5, 0.75, 0.3, -0.3, 0.1, -0.5, -0.2, 0.25])
HAND = {"+x": np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float), "+y": np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float), "-y": np.array([[-1, 0, 0], [0, 0, -1], [0, -1, 0]], float)}


def rot(v):
    v = np.radians(np.asarray(v, float))
    a = np.linalg.norm(v)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]) / max(a, 1e-15)
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def made(n=120, noise=0.05, seed=1):
    g, out = np.random.default_rng(seed), []
    for i in range(n):
        side, q, c = W.SIDES[i % 3], (2, 1, -1)[(i // 3) % 3], g.normal(0, 0.5, 3)
        out.append({"tour": f"t{i % 12}", "q": q, "side": side, "W": HAND[side], "c0": c, "w": W.swing(TRUE, q, side, HAND[side], c) + W.P @ g.normal(0, noise, 3)})
    return out


def test_turning_vectors():
    v = np.array([0.4, -1.1, 0.7])
    assert np.allclose(T.vec(rot(v)), v) and all(np.allclose(T.crooked(rot(v) @ q), v) for q in T.Q24)


def test_arm_bs_axis_does_not_depend_on_the_cube():
    a, b = rot([0.3, 0.2, 5]), np.diag([1.0, -1.0, -1.0])
    f = lambda cube: T.axis_of_b({"A": {"R": a.T @ cube}, "B": {"R": b.T @ cube}})  # noqa: E731
    assert np.allclose(f(np.eye(3)), f(rot([10, -20, 30]))) and np.allclose(T.axis_of_b({"A": {"R": np.eye(3)}, "B": {"R": b.T}}), 0)


def test_the_swing_by_hand():
    """Full share and full swing, axis of the side straight: a half turn carries the cube to the other side; a clockwise quarter turn (minus 90 about z) moves x to minus y."""
    p, c = [1.0, 1.8, 0.9] + [0.0] * 6, np.array([1.0, 0, 0])
    assert np.allclose(W.swing(p, 2, "+x", HAND["+x"], c), [-2, 0, 0], atol=1e-9)
    assert np.allclose(W.swing(p, 1, "+x", HAND["+x"], c), [-1, -1, 0], atol=1e-9) and np.allclose(W.swing(p, -1, "+x", HAND["+x"], c), [-1, 1, 0], atol=1e-9)
    assert np.allclose(W.swing(TRUE, 1, "+y", HAND["+y"], W.P @ HAND["+y"].T @ W.side_axis(TRUE, "+y")), 0)                    # the cube along the axis: no twist


def test_the_fit_finds_made_up_numbers_and_the_old_rule_fails_on_quarter_turns():
    R = made()
    assert np.allclose(W.fit(R), TRUE, atol=0.06)
    Q = [r for r in R if r["q"] != 2]
    assert W.left_out(Q, W.fit, lambda m, r: W.swing(m, r["q"], r["side"], r["W"], r["c0"])) > 0.95 > 0.8 > W.left_out(Q, W.push_fit, lambda m, r: W.push_features(r) @ m)


def test_without_a_connection_nothing_is_explained():
    R, g = made(), np.random.default_rng(3)
    for r in R:
        r["w"] = W.P @ g.normal(0, 0.5, 3)
    assert W.left_out(R, W.fit, lambda m, r: W.swing(m, r["q"], r["side"], r["W"], r["c0"])) < 0.05


def test_half_turns_alone_cannot_tell_the_two_rules_apart():
    R = [r for r in made(noise=0.02) if r["q"] == 2]
    for r in R:
        r["w"] = W.swing(TRUE, 2, r["side"], r["W"], r["c0"], free=False)
    assert W.left_out(R, W.push_fit, lambda m, r: W.push_features(r) @ m) > 0.999


@pytest.mark.parametrize("text, value", [
    ("half turns", SW["left_out_tours_explained"]["half turns"]["fixed push per side"]), ("quarter turns", SW["left_out_tours_explained"]["quarter turns"]["swinging axis, full swing"]),
    ("all", SW["left_out_tours_explained"]["all"]["swinging axis, reached swing free"]), ("old numbers", SW["numbers from D10 and PR2 only, tested on PR3 and the aiming flights"]["swinging axis"]), ("two layers", SW["two-layer tours, nothing fitted on them"]),
    ("table's real rule", SW["left_out_tours_explained"]["all"]["the table's real rule, half and quarter turns apart"]), ("reader's rule", SW["left_out_tours_explained"]["all"]["answer in any direction, push per side and direction, 20 numbers"]), ("copies, table", SW["cube set by hand (P-233)"]["explained of the 20 states, their own tour left out of the fit"]["the table's rule"]),
    ("copies, axis", SW["cube set by hand (P-233)"]["explained of the 20 states, their own tour left out of the fit"]["swinging axis"]), ("measured axis", SW["arm B's axis as measured after the turn, only share and swings fitted"]), ("miss", AIM["forecast miss (deg2)"]["rule push"]), ("miss new", AIM["forecast miss (deg2)"]["rule axis"]), ("reckoned", AIM["POST HOC: with the new rule for turns, numbers from D10 and PR2 only"]["axis"]["mean square reckoned"]),
    ("risk ten", RISK["half turn, with the angle, ten tours"]["at least one in 10 ordinary tours"][0]), ("risk 24", RISK["half turn, with the angle, ten tours"]["at least one in 24 ordinary tours"][0]), ("quarter step", AIM["what one step adds to the error of the forecast: number, mean square (deg2)"]["push"]["PR3 and the ten tours"]["quarter turn"][1]),
    ("quarter step new", AIM["what one step adds to the error of the forecast: number, mean square (deg2)"]["axis"]["PR3 and the ten tours"]["quarter turn"][1])])
def test_the_page_has_the_stored_numbers(text, value):
    assert f"{value:.2f}" in PAGE or f"{value:g}" in PAGE or f"{round(100 * value)} %" in PAGE, (text, value)


def test_the_page_names_every_failed_tour():
    for f in MAR["failed or stopped"]:
        assert f["tour"].removeprefix("d") in PAGE, f["tour"]
    assert REL["cube turned in arm A's hand while nobody touches it: number, largest (deg, crooked before, tour, phase)"][1][0][3] in PAGE


@pytest.mark.parametrize("first, second, place", [("turn: twist of the cube (2.0 deg)", "twist of the cube, 2.0 deg", 1), ("release check: load at the deciding look (0.11 N at least)", "load at the release check, at least 0.11 N", 0), ("turn: drift of other layers (1.0 deg)", "drift of the other layers, 1.0 deg", 0),
                                                  ("turn: jam stop, wrist torque (1.0 Nm)", "jam stop, wrist torque with noise, 1.0 Nm", 0), ("handoff: turn (2.0 deg)", "turn in a handoff, 2.0 deg", 0), ("handoff: shift (1.0 mm)", "shift in a handoff, 1.0 mm", 0), ("turn: slip of the cube (1.0 mm)", "slip in a turn, 1.0 mm", 0), ("turn: angle error (2.0 deg)", "angle error of a turn, 2.0 deg", 0)])
def test_both_programs_find_the_same_margins(first, second, place):
    one = next(v for h, v in MAR["share of the limit"].items() if "one layer" in h)[first]["largest"][place]
    assert one[0] == pytest.approx(TWICE[second]["largest passing share"], abs=1e-3) and one[2] == TWICE[second]["three nearest"][0][2]
    assert f"{round(100 * one[0])} %" in PAGE
