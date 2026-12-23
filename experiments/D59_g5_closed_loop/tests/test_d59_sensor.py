"""W-9: white-balance error and corner darkening (made-up flat images; the held-out values of plan section 3.3 are not used)."""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "D47_g5_perception"))
import sensor_fixture as SF  # noqa: E402
import sensor_noise as SN  # noqa: E402

QUIET = SN.SensorConfig("quiet", full_scale_e=1e9, read_noise_e=0.0)
RNG = lambda: np.random.default_rng(34725)  # noqa: E731


def flat(v, h=121, w=161):
    return np.full((h, w, 3), v, np.uint8)


def test_defaults_are_byte_identical_to_the_model_before_the_change():
    old = json.loads((HERE / "results/sensor_model_71ecb71f.json").read_text())
    assert SF.table(SN) == old and len(old) == 17
    assert all(c.wb_error == (1.0, 1.0, 1.0) and c.corner_darkening == 0.0 and c.vignette_centre is None for c in SN.LEVELS.values())


def test_the_fixture_notices_a_change():
    old = json.loads((HERE / "results/sensor_model_71ecb71f.json").read_text())

    class Changed:
        LEVELS = {k: replace(c, wb_error=(1.004, 1.0, 1.0)) for k, c in SN.LEVELS.items()}
        apply, pattern_maps = staticmethod(SN.apply), staticmethod(SN.pattern_maps)
    new = SF.table(Changed)
    assert all(new[k][0] != old[k][0] for k in old if k != "noiseless")
    assert all(new[k][1] == old[k][1] for k in old)                       # same use of the random stream


def test_white_balance_error_scales_the_channels():
    c = replace(QUIET, wb_error=(1.04, 1.0, 0.96))
    y = SN.apply(flat(100), c, RNG(), None).astype(float).mean((0, 1))
    assert np.allclose(y, [104, 100, 96], atol=0.05)
    b = replace(SN.LEVELS["nominal"], wb_error=(1.04, 1.0, 0.96), dark_offset_dn=0.0)
    y = SN.apply(flat(100), b, RNG(), None).astype(float).mean((0, 1))
    assert np.allclose(y, [104, 100, 96], atol=0.5)


def test_a_full_pixel_is_clipped_before_the_gain():
    y = SN.apply(flat(255), replace(QUIET, wb_error=(1.04, 1.0, 0.96)), RNG(), None)
    assert (y[..., 0] == 255).all() and (y[..., 1] == 255).all() and (y[..., 2] == round(255 * 0.96)).all()


def test_corner_darkening_shape():
    c = replace(QUIET, corner_darkening=0.10)
    f = SN.light_factor(c, 121, 161)
    assert f[60, 80] == 1.0 and np.allclose([f[0, 0], f[0, -1], f[-1, 0], f[-1, -1]], 0.90) and f.min() >= 0.90 - 1e-12
    y = SN.apply(flat(200), c, RNG(), None)
    assert (y[60, 80] == 200).all() and (y[0, 0] == 180).all()
    off = SN.light_factor(replace(c, vignette_centre=(0.0, 0.0)), 121, 161)
    assert off[0, 0] == 1.0 and np.isclose(off[-1, -1], 0.90) and off[0, -1] > 0.90


def test_darkened_corner_is_noisier_as_photon_noise_demands():
    c = SN.SensorConfig("t", full_scale_e=9503.0, read_noise_e=0.0, corner_darkening=0.10)
    ys = np.stack([SN.apply(flat(200, 41, 41), c, np.random.default_rng([34725, k]), None)[:, :, 1] for k in range(1500)]).astype(float)
    m, s = ys.mean(0), ys.std(0)
    corner, centre = s[0, 0] / m[0, 0], s[20, 20] / m[20, 20]
    want = np.sqrt((180 * 255 / 9503 + 1 / 12) / 180 ** 2) / np.sqrt((200 * 255 / 9503 + 1 / 12) / 200 ** 2)
    assert abs(corner / centre / want - 1) < 0.08


def test_clipped_render_stays_clipped_in_a_dark_corner():
    assert (SN.apply(flat(255), replace(QUIET, corner_darkening=0.10), RNG(), None) == 255).all()


def test_colour_temperature_error_moves_red_and_blue_apart():
    assert np.allclose(SN.colour_temperature_error(0.04, 0.03, "warmer"), (1.04, 1.0, 0.97))
    assert np.allclose(SN.colour_temperature_error(0.04, 0.03, "colder"), (0.96, 1.0, 1.03))
    for bad in ((-0.04, 0.03, "warmer"), (0.04, 0.0, "warmer"), (0.04, 0.03, "green")):
        with pytest.raises(ValueError):
            SN.colour_temperature_error(*bad)


@pytest.mark.parametrize("bad", [{"wb_error": (1.0, 1.0)}, {"wb_error": (0.0, 1.0, 1.0)}, {"corner_darkening": 1.0}, {"corner_darkening": -0.1}])
def test_impossible_values_are_refused(bad):
    with pytest.raises(ValueError):
        replace(QUIET, **bad)
