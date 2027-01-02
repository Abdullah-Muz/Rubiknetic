"""D81 tests: the replay of the check and the words of DROPS_RULES.md. No simulation."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_drops as R  # noqa: E402
import replay as P  # noqa: E402

T = np.round(np.arange(0, 2.0, 0.005), 6)


def says(level, width, horizon):
    return P.decide(T, np.array([level(t) for t in T]), np.full(len(T), width), 0.0, horizon)


def test_the_false_alarm_of_28135_is_held_with_the_longer_look_only():
    f = lambda t: [-0.57, -0.20, -0.05, 0.09, 0.24][min(int(t / 0.15 + 1e-9), 4)]        # noqa: E731
    assert (says(f, 55.1, 0.6)["decision"], says(f, 55.1, 0.6)["after_s"]) == ("drop", 0.6)
    assert (says(f, 55.1, 1.2)["decision"], says(f, 55.1, 1.2)["after_s"]) == ("ok", 0.75)
    assert says(f, 60.0, 1.2) == says(f, 60.0, 0.6) and says(f, 60.0, 1.2)["decision"] == "drop"      # fingers open: as before


@pytest.mark.parametrize("width, horizon, after", [(55.1, 1.2, 1.2), (55.1, 0.6, 0.6), (60.0, 1.2, 0.15), (56.18, 1.2, 1.2), (56.19, 1.2, 0.15)])
def test_no_load_at_all_is_a_drop_in_the_end(width, horizon, after):
    assert says(lambda t: 0.0, width, horizon) == {"decision": "drop", "after_s": after, "means_N": [0.0] * round(after / 0.15)}


def row(label="dropped", old="drop", new="drop", **kw):
    return {"flight": "S1", "copy": "x", "label": label, "old": {"decision": old}, "new": {"decision": new}, **kw}


def test_the_words():
    w = lambda rows, want=None: R.word(rows, len(rows) if want is None else want)["word"]        # noqa: E731
    held, five = row("held", "ok", "ok"), [row() for _ in range(5)]
    assert w([held, *five]) == "STOPS THE SAME DROPS" and w([held, *five[:4]]) == "SAYS NOTHING"
    assert w([*five, row(new="ok")]) == w([*five, row("partial_load", new="ok")]) == w([*five, row("unclassified", new="ok")]) == "HARM"
    assert w([*five, row("slip_in_B", new="ok")]) == "STOPS THE SAME DROPS" and w([*five, row(old="ok", new="ok")]) == "STOPS THE SAME DROPS"
    assert w(five, 6) == w([*five, row(new="ok", error="x")]) == "PROGRAM ERROR"
