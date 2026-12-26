"""D65: the forms of the release check against the robot's own log, the published numbers and made-up releases. Offline."""
import json
import os
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drop_rules as D  # noqa: E402

ROOT = Path(os.environ.get("RUBIKNETIC_ROOT", "/mnt/c/dev/Rubiknetic"))
OUT = json.loads((HERE / "results/drop_rules_2026-12-26.json").read_bytes())
PAGE = (HERE / "DROP_CHECK_PLAN.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def R():
    if not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28163.json").is_file():
        pytest.skip("the records are not here")
    return D.releases(ROOT)


def mean(q):
    return float((D.W * q).sum())


def made(load, apB=55.5, n=400):
    """A release whose load after the fingers part is ``load(seconds)``."""
    t = np.arange(n) * 0.005
    return {"t": t, "load": np.array([load(max(0.0, x - 0.5)) for x in t]), "apB": np.full(n, apB), "start": 100}


def test_the_published_chances_come_out_again(R):
    """RELEASE_CHECK_RISK_2026-12-24.md: 16.5, 2.9 and 0.24 per cent; 23 per cent (0 to 53) for 20 tours; PR3 alone 33."""
    q = {(r["tour"], r["k"]): mean(D.false_stop(r)) for r in R}
    assert q[("s28166", 13)] == pytest.approx(0.165, abs=6e-4) and q[("s28170", 7)] == pytest.approx(0.029, abs=6e-4) and q[("s28170", 5)] == pytest.approx(0.0024, abs=1e-4)
    p = OUT["forms"]["present"]
    assert p["PR2 and PR3"]["in 20"] == pytest.approx(0.23, abs=0.005) and p["PR2 and PR3"]["range_95_in_20"][1] == pytest.approx(0.53, abs=0.01) and p["PR3 alone"]["in 20"] == pytest.approx(0.33, abs=0.005)
    assert len(R) == 140 and all(r["recorded"] == "ok" for r in R if r["set"] != "D10")


def test_a_cube_that_is_held_and_one_that_is_gone():
    held, gone = made(lambda s: 0.884), made(lambda s: 0.0, apB=86.8)
    for form in D.FORMS.values():
        assert mean(D.false_stop(held, **form)) < 1e-6 and mean(D.false_stop(gone, **form)) > 0.999


def test_a_cube_that_is_gone_while_the_fingers_stand_at_its_width_is_still_stopped_at_the_end():
    """The form "fingers" only waits; it never says ok to an empty load."""
    assert mean(D.false_stop(made(lambda s: 0.0, apB=55.5), fingers=True)) > 0.99


def test_what_each_form_waits_for():
    slow = made(lambda s: 0.0 if s < 0.2 else 0.884)                                      # flat and empty for a moment, then the weight comes
    assert mean(D.false_stop(slow)) > 0.9 and mean(D.false_stop(slow, fingers=True)) < 1e-3
    assert mean(D.false_stop({**slow, "apB": np.full(400, 86.8)}, fingers=True)) == pytest.approx(mean(D.false_stop(slow)))      # fingers open: exactly the present rule
    longer = made(lambda s: 0.0 if s < 0.4 else 0.884)
    assert mean(D.false_stop(longer, flat=2)) > 0.9 and mean(D.false_stop(longer, fingers=True)) < 1e-3


def test_no_form_stops_more_often_than_the_present_rule(R):
    for r in R:
        now = D.false_stop(r)
        for form in ({"flat": 2}, {"fingers": True}, {"slope": 1.5}):
            assert (D.false_stop(r, **form) <= now + 1e-9).all(), (r["tour"], r["k"])


def test_worse_releases(R):
    r = next(r for r in R if (r["tour"], r["k"]) == ("s28166", 13))
    assert np.allclose(D.worse(r)["load"], r["load"]) and mean(D.false_stop(D.worse(r, 1.25))) > mean(D.false_stop(r))
    assert D.worse(r, 1.0, 1.5)["load"][r["start"]] == pytest.approx(D.WEIGHT_N - 1.5 * (D.WEIGHT_N - r["load"][r["start"]]))


def test_in_every_recorded_drop_arm_bs_fingers_were_open():
    """So the form "fingers" decides in all six as the present rule does."""
    E, n = ROOT / "experiments", 0
    for path, tag in (("D26_handoff_pilot/dev_runs3", "29887_F5"), ("D26_handoff_pilot/pilot_runs", "29873_F5_F5"), ("D26_handoff_pilot/pilot_runs", "29874_F5_F5"), ("D28_g4_planner/seq_dev/faults", "28134_c1_TF5"), ("D28_g4_planner/seq_dev/p184/faults", "28143_c1_TF5"),
                      ("D28_g4_planner/seq_dev/p184/faults", "28144_straddle_TF5")):
        f = E / path / f"signals_{tag}.npz"
        if not f.is_file():
            pytest.skip(f"{tag} is not here")
        with np.load(f) as z:
            ph = sorted((k.split("|")[0] for k in z.files if k.startswith("H4")), key=lambda p: int((p.split("_") + ["0"])[1]))[-1]
            assert z[f"{ph}|apB"].min() > D.BAND[1] + 10, tag
            n += 1
    assert n == 6


def test_the_page_has_the_stored_numbers():
    f = OUT["forms"]
    for line, name in (("Leave it", "present"), ("One more look", "two looks"), ("Ask arm B's fingers", "fingers")):
        row = next(x for x in PAGE.splitlines() if x.startswith("| **") and line in x)
        want = f"{round(100 * f[name]['PR2 and PR3']['in 20'])} %"
        assert want in row, (line, want)
    for line in (x for x in PAGE.splitlines() if x.startswith("| times as long, as deep:")):
        key, cells = line.split("|")[1].split(":")[1].strip(), [c.strip() for c in line.split("|")[2:5]]
        a, b = key.split(", ")
        w = OUT["worse"][f"{a} times as long, {b} times as deep"]
        assert cells == [f"{round(100 * w[k])} %" for k in ("present", "two looks", "fingers")], key
    assert sum(x.startswith("| times as long, as deep:") for x in PAGE.splitlines()) == 6
    assert "0 to 53 %" in PAGE and "SEEN" in PAGE and "38 to 58" not in PAGE and "38 / 58" not in PAGE
