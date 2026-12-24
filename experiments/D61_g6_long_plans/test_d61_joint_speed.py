"""D61: speeds against R2-17. MuJoCo is blocked. The last test needs the records (D61_PR3_ROOT)."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import os  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import joint_speed_study as V  # noqa: E402

ROOT = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))


def test_peak_of_half_a_cosine():
    s, n = V.Speeds(), 20000
    s.add("x", [0, 0, 0, 0, 0, 0, np.pi], 1.0)
    q = 180 * (0.5 - 0.5 * np.cos(np.pi * np.arange(n + 1) / n))
    assert abs(s.top["x"][6] - np.diff(q).max() * n) < 1e-3 and abs(s.top["x"][6] - 282.7) < 0.1


def test_joint_follows_the_way_back_in_the_model():
    m = V.model()
    assert all(0 <= v["joint_peak_deg_s"] - v["commanded_peak_deg_s"] < 2 for v in m.values())


def test_torque_bound():
    assert V.at_least(2.2) == 0 and abs(V.at_least(2.2 + 0.4 * np.pi) - 180) < 1e-9


@pytest.mark.skipif(not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3").is_dir(), reason="the records are not here")
def test_records():
    g = V.g2(ROOT / "experiments")
    assert (g["scored"]["trials"], g["scored"]["trials_with_a_half_turn"], g["scored"]["half_turns"]) == (128, 59, 101)
    c = V.commands(ROOT)
    assert [k for k, v in c["movements"].items() if v["above_180"]] == ["B way back after a turn"]
    assert c["way_back"]["by_angle"] == {"half turn, back 180 degrees": 11, "half turn, back 360 degrees": 9, "quarter turn, back 270 degrees": 9, "quarter turn, back 90 degrees": 31}
