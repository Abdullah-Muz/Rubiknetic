"""D61: core rotation. MuJoCo is blocked. The last two tests need the records (D61_PR3_ROOT)."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import os  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core_rotation_study as C  # noqa: E402

ROOT = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))
needs = pytest.mark.skipif(not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3").is_dir(), reason="the records are not here")


@pytest.mark.parametrize("a,factor", [(90, 2 ** 0.5), (-90, 2 ** 0.5), (180, 2.0)])
def test_tilted_axis_forces_two_sine_half_the_angle(a, factor):
    z = np.array([0, 0, 1.0])
    v = C.forced(C.about([1, 0, 0], np.radians(1)) @ z, z, np.radians(a))
    assert abs(np.linalg.norm(v) - factor) < 1e-3 and np.linalg.norm(C.forced(z, z, np.radians(a))) < 1e-9


def test_crooked_position_is_found_from_every_straight_one():
    for m in C.RIGHT[::17]:
        assert np.allclose(C.crooked(C.about([0, 1, 0], np.radians(1.5)) @ m), [0, 1.5, 0], atol=1e-6)


def test_tails_with_known_numbers():
    rng, sides = np.random.default_rng(1), {(True, "+x"): 40, (False, "+x"): 80}
    tours = [[(h, "+x", float(r)) for h, r in zip([True, False] * 3, rng.rayleigh(0.6, 6))] for _ in range(3000)]
    p = float(np.exp(-4 / (2 * 0.36)))
    t = C.tails(tours, sides)
    assert abs(t["Rayleigh"] - (1 - (1 - p) ** 120)) < 0.03 and abs(t["Weibull"] - t["Rayleigh"]) < 0.06


@needs
def test_records():
    R = C.turns(ROOT)
    c1 = [r for r in R if r["hold"] == "c1"]
    assert (len(R), len(c1), len({(r["set"], r["tour"]) for r in c1})) == (140, 105, 18)
    assert round(max(r["rot"] for r in c1), 3) == 1.817 and sum(r["rot"] > 1.5 for r in c1) == 4 and sum(r["rot"] > 2 for r in R) == 3


@needs
def test_seeds():
    s = C.seeds(ROOT)
    assert s["same_seed_again"]["identical"] and s["c1"]["sd_between_seeds"] < 0.1 < s["c1"]["sd_between_turns"]
