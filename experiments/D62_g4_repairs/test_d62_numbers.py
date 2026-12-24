"""D62: the numbers behind the repair draft. MuJoCo is blocked. The last test needs the records (D61_PR3_ROOT)."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import os  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repair_numbers as N  # noqa: E402

ROOT = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))


@pytest.mark.parametrize("share", [(1.0, 1.0), (0.6, 0.6), (0.3, 0.6), (0.2, 0.9)])
@pytest.mark.parametrize("axis", [[1, 0, 0], [0, 1, 0], [0.6, 0.8, 0]])
def test_two_quarter_turns_twist_as_much_as_one_half_turn(share, axis):
    start = N.about(axis, np.radians(1))
    one, both = N.roll(start, -180, share), N.roll(N.roll(start, -90, share), -90, share)
    assert abs(N.between(start, one) - N.between(start, both)) < 0.02


def test_other_direction_twists_as_much():
    start = N.about([0, 1, 0], np.radians(1))
    assert abs(N.between(start, N.roll(start, 180, (0.6, 0.6))) - N.between(start, N.roll(start, -180, (0.6, 0.6)))) < 0.02


@pytest.mark.skipif(not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3").is_dir(), reason="the records are not here")
def test_records():
    c1 = [r for r in N.C.turns(ROOT) if r["hold"] == "c1"]
    r = N.split(c1)
    assert r["records_c1"]["ratio"] == 2.0 and r["chance_20_tours_Rayleigh"] == {"today": 0.38, "each part judged alone": 0.03, "both parts together": 0.38}
