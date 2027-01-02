"""Tests for D79: the swing on a made-up arm, the recorded postures, the numbers of README.md. No MuJoCo."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import swing as W  # noqa: E402
import roll_check as R  # noqa: E402
import page  # noqa: E402
import summary  # noqa: E402

S = json.loads((HERE / "results/summary.json").read_bytes())
REC = json.loads((HERE / "results/from_records.json").read_bytes())
PAGE = (HERE / "README.md").read_text(encoding="utf-8")


class Arm:
    """Seven joints with the xArm7's published link lengths."""
    links = None

    def __new__(cls):
        a = object.__new__(R.Arm)
        h = np.sqrt(0.5)

        def q(w, x):
            return np.array([[1, 0, 0], [0, w * w - x * x, -2 * w * x], [0, 2 * w * x, w * w - x * x]], float)
        up, dn = q(h, h), q(h, -h)
        a.links = [(np.array(p, float), r, j) for p, r, j in (((0, 0, 0.267), np.eye(3), True), ((0, 0, 0), dn, True), ((0, -0.293, 0), up, True), ((0.0525, 0, 0), up, True), ((0.0775, -0.3425, 0), up, True), ((0, 0, 0), up, True), ((0.076, 0.097, 0), dn, True), ((0, 0, 0.035), np.eye(3), False))]
        return a


Q = np.radians([-37.2, 48.4, 2.7, 93.9, 62.4, 113.2, 40.4])


@pytest.mark.parametrize("s", [-20, -3, 0, 8, 30])
def test_the_swing_moves_neither_place_nor_axis(s):
    arm = Arm()
    p, r, *_ = arm(Q)
    x = W.swung(arm, Q, np.radians(s))
    p2, r2, *_ = arm(x)
    assert np.linalg.norm(p2 - p) < 1e-7 and np.allclose(r2[:, 2], r[:, 2], atol=1e-7) and x[6] == Q[6]
    assert np.sign(W.roll(r2, r)) == np.sign(s) and np.allclose(W.swung(arm, x, -np.radians(s)), Q, atol=2e-3)


@pytest.mark.parametrize("roll", [-3.0, 1.0, 4.5])
def test_the_roll_gives_the_posture_back(roll):
    arm = Arm()
    r = arm(Q)[1]
    s, x = W.find(arm, Q, r, roll)
    assert abs(W.roll(arm(x)[1], r) - roll) < 0.02 and np.sign(s) == np.sign(roll)


def test_roll_of_B_drops_the_cube_out():
    square = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1]], float)
    cube = W.M.turn([0.01, -0.03, 0.02])
    A, B = np.eye(3), square @ W.M.turn([0, 0, np.radians(6.5)])
    assert W.roll_of_B({"A": {"R": A.T @ cube}, "B": {"R": B.T @ cube}}) == pytest.approx(6.5)


def test_records():
    T = REC["turns"]
    y = [t["at the grip"]["elbow off the plan, mm"] for t in T if t["side"] == "+y"]
    m = [t["at the grip"]["elbow off the plan, mm"] for t in T if t["side"] == "-y"]
    assert len(y) == 67 and len(m) == 45 and 63 <= min(y) and max(y) < 86.5 and max(m) <= 20
    assert f"**{min(y):.0f} to {max(y):.0f} mm**" in PAGE
    a = REC["arm A's hand, own kinematics (D41)"]
    assert len(a) == 5 and max(x["arm A's hand off square, deg"] for x in a.values()) < 0.06
    assert max(x["arm B's hand from its joints against the stored hand, deg and mm"][0] for x in a.values()) < 1e-3
    torque = json.loads((HERE.parent / "D78_square_hand/results/posture_from_torque.json").read_bytes())["s28154 t6"]["postures that fit the torques"][0]["elbow away from the plan, mm"]
    mine = next(t for t in T if (t["tour"], t["tag"]) == ("s28154", "t6"))["at the grip"]["elbow off the plan, mm"]
    assert abs(torque - mine) < 10


def test_numbers_of_the_page():
    assert json.loads(json.dumps(summary.main())) == S
    side, other = page.tables()
    assert side in PAGE and other in PAGE
    assert min(r[c]["real"] for k, r in S["table"].items() for c in summary.CLASSES if "open hand" not in k) > 5


def test_every_side_turn_of_round_4_is_measured():
    have = {(t["tour"], t["tag"]) for t in json.loads((HERE / "results/gaps_round4.json").read_bytes())["turns"]}
    want = {(t["tour"], t["tag"]) for t in REC["turns"] if t["set"] == "PR4"}
    assert have == want


def test_everything_else_stays_above_5_mm_but_the_open_fingertip():
    for kind, v in page.waiting().items():
        for c, (_, real) in v.items():
            assert real > 5 or (kind, c) == ("open hand at +x", "robot_cube") and real >= 2.2


def test_the_scored_plans_are_not_touched():
    for f in HERE.glob("*.py"):
        assert "compiled/scored" not in f.read_text(encoding="utf-8") or f.name.startswith("test_")
