"""Tests for D77: signs and reckoning on made-up turns, and the numbers of README.md against the result files."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyse as A  # noqa: E402
import table as X  # noqa: E402

R = json.loads((HERE / "results/analysis.json").read_bytes())
PAGE = (HERE / "README.md").read_text(encoding="utf-8")


def rot(v):
    v = np.radians(np.asarray(v, float))
    a = np.linalg.norm(v)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]) / (a or 1)
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def test_crooked_and_left():
    square = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
    assert np.allclose(X.crooked(rot([0.5, -0.3, 1.1]) @ square), [0.5, -0.3, 1.1], atol=1e-6)
    old, new = np.eye(3), np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # a tilt across the old grip is a roll in the new one
    p = {"TURN_t2": {"A": {"R": rot([0, 1.0, 0]) @ old}}, "TA_t4": {"A": {"R": new}}}
    assert X.left(p, "t4")["c"] == [0.0, 0.0, 1.0] and X.left(p, "t4")["turn"] == "t2"


def made_up(share, n=40):
    rng, out = np.random.default_rng(1), []
    for i in range(n):
        d = -1 if i % 3 else 1
        c, ax = rng.normal(0, 0.6, 2), rng.normal(0, 0.3, 2)
        g, path = complex(*c) - complex(*ax), [["before the grip", 0, *c, 0], ["gripped", 0, *c, 0]]
        for deg in (22.5, 45, 67.5, 90, 112.5, 135, 157.5, 180):
            z = complex(*c) + share * (np.exp(1j * d * np.radians(deg)) - 1) * g
            path.append([f"rolled {deg:g}", deg, z.real, z.imag, 0])
        out.append({"dir": d, "axis": list(ax), "path": path})
    return out


def test_swing_finds_a_swing_and_its_share():
    for v in A.swing(made_up(0.6)).values():
        assert v["share followed"] == 0.6 and v["explained, swing"] == 1.0 and abs(v["direction"] - v["swing says"]) < 0.2


def test_signs_of_lean_and_roll():
    t = next(t for t in A.turns() if (t["tour"], t["tag"]) == ("s28173", "t14"))
    assert t["dir"] == -1 and t["lean"] > 1.0 and t["rolled"] > 1.3                     # leant against the turn, moved with it


def test_numbers_of_the_page():
    t, a = R["tests"], R["afterwards"]
    say = lambda s: s in PAGE or (_ for _ in ()).throw(AssertionError(s))  # noqa: E731
    assert R["turns"] == {"all": 260, "one layer": 225, "tours": 38} and R["number of tests"] == 66
    lean = t["H1 lean against the turn, side +y"]["drift"]
    say(f"drift r {lean['r']:.2f}, chance x 66 {lean['p x tests']:.3f}; older tours {lean['r_old']:.2f}, newer {lean['r_new']:.2f}")
    say(f"explains {a['told in tours left out, +y, lean only where it is against the turn']:.2f} of the drift at +y in tours left out ({a['told in tours left out, +y, with the lean (half and quarter turns apart)']:.2f} if")
    say(f"r {a['H10, +y: lean left by the turn before and lean now']['r']:.2f} at +y and {a['H10, -y: lean left by the turn before and lean now']['r']:.2f} at -y; explains {a['lean told in tours left out, +y and -y: fixed per side / and the lean left by the turn before'][1]:.2f} of the lean")
    say(f"explains {a['told in tours left out, -y, with the first visit']:.2f} of the drift at -y")
    v = R["-y half turns, first visit and later"]
    say(f"drift of half turns {v['first']['drift']:.2f}, later {v['later']['drift']:.2f}")
    say(f"{sum(x['with the turn'] for x in R['roll in the turn'].values())} of {sum(x['turns'] for x in R['roll in the turn'].values())} turns")
    say(f"kind, lean, first visit, pieces out of line) {R['drift told in tours left out']['+ pieces out of line before']:.2f}")
    s = R["swinging axis, round 4's log"]
    say("| direction foretold / measured (degrees) | " + " | ".join(f"{s[k]['swing says'] + 1e-6:.0f} / {s[k]['direction'] + 1e-6:.0f}" for k in ("22.5", "45", "67.5", "90", "135", "180")) + " |")
    say("| explained by the swing | " + " | ".join(f"{s[k]['explained, swing']:.2f}" for k in ("22.5", "45", "67.5", "90", "135", "180")) + " |")
    h = R["H9"]
    say(f"+x {h['drift, half']['mean square +x']:.3f} (28 turns), elsewhere {h['drift, half']['elsewhere']:.3f} (63)")
    assert round(h["drift, half"]["p one-sided"] * 66, 2) == 0.12
    say(f"only {a['lean told in tours left out from the plan alone (share of the mean square; rms left)'][0]:.2f} of the lean can be foretold")


def test_the_corrections_after_the_independent_reading():
    c = json.loads((HERE / "results/review_check.json").read_bytes())
    told = c["2 told in tours left out, +y: lean / lean only against the turn; then without s28173 t14"]
    cube = c["3 hand against the CUBE and drift"]
    assert told[:3] == [0.25, 0.32, 0.21] and [cube[k]["r"] for k in ("+y half", "-y half")] == [0.58, 0.82] and c["3 -y half turns: hand against the cube within first and later visits"][0]["r"] == 0.24
    assert [round(cube[k]["degrees of drift per degree"], 2) for k in ("+y half", "-y half")] in ([0.13, 0.13], [0.14, 0.13])
    for w in ("gives 0.25, without s28173 t14 0.21", "r 0.58 at +y, 0.82 at -y", "**about 100,**", "~~established for side +y~~", "~~**established for side +y only**~~ **likely, side +y only**", "the free swing of the elbow", "**the drift, not the twist**", "79 mm (reckoned)"):
        assert w in PAGE, w
    top = PAGE[PAGE.index("## For the user"):PAGE.index("**Corrected on the same evening**")]
    assert "established" not in top and "Nothing of this is proven" in top


def test_the_four_turns():
    for name, drift, twist in (("s28173 t14", 0.97, 1.71), ("s28151 t18", 1.39, 2.19), ("d887114 t16", 0.29, 2.12), ("s28181 t18", 0.36, 1.78)):
        f = R["the four turns"][name]
        assert f["face, side, layers, before"][1] == "+y" and f["face, side, layers, before"][0].endswith("2")
        assert [round(x, 2) for x in f["drift, twist"]] == [drift, twist] or abs(f["drift, twist"][1] - twist) < 0.006
        assert -6.7 < f["arm B against arm A before"][2] < -6.4


def test_same_turns_as_d73():
    old = {(t["tour"], t["tag"]): t for t in json.loads((HERE.parent / "D73_drift_margin/results/turns.json").read_bytes())["turns"] if t["cell"] == "flown" and t["set"] != "DEV"}
    mine = A.turns()
    assert len(mine) == len(old) == 260
    for t in mine:
        o = old[t["tour"], t["tag"]]
        assert abs(t["drift"] - o["drift"]) < 1e-9 and abs(t["twist"] - o["twist"]) < 1e-9 and t["side"] == o["side"] and t["before"] == o["before"]
        assert abs((t["c1"][2] - t["c0"][2]) - o["w"][2]) < 0.03


def test_hand_roll():
    h = json.loads((HERE / "results/hand_roll.json").read_bytes())
    assert h["+y"] == [[-2.13, 2.18]] and h["-y"] == [[2.11, -2.17]]
