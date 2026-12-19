"""Tests for the D47 step-12 camera sensor model (``experiments/D47_g5_perception/sensor_noise.py``; UNSCORED G5
groundwork, 2026-12-19): EMVA 1288 mean / variance relations, exposure scaling of shot noise, fixed-pattern noise,
clipping, Bayer demosaic and determinism. Pure numpy / scipy; no render, no MuJoCo."""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "D47_g5_perception"))
import sensor_noise as SN  # noqa: E402

FLAT = (200, 200, 3)


def _flat(v):
    return np.full(FLAT, v, np.uint8)


def test_mean_and_variance_follow_emva_eq14():
    cfg = SN.SensorConfig("t", full_scale_e=9503.0, read_noise_e=2.2)
    for v in (20, 100, 200):
        y = SN.apply(_flat(v), cfg, np.random.default_rng(1), None).astype(float)[..., 1]
        assert abs(y.mean() - v) < 0.05
        assert abs(y.std() / SN.predicted_sigma_dn(v, cfg) - 1) < 0.03


def test_shot_noise_rises_relative_to_signal_at_shorter_exposure():
    cfg = SN.LEVELS["low"]
    a = SN.apply(_flat(200), cfg, np.random.default_rng(2), None).astype(float)
    b = SN.apply(_flat(200), cfg, np.random.default_rng(2), None, exposure_scale=0.25).astype(float)
    assert abs(b.mean() - 50) < 0.1
    assert b.std() / b.mean() > 1.8 * a.std() / a.mean()            # ~ sqrt(4) = 2


def test_gain_scales_noise():
    nom, pes = SN.LEVELS["nominal"], SN.LEVELS["pessimistic"]
    assert abs(nom.n_fs / pes.n_fs - 10 ** 0.6) < 1e-9
    cn = replace(nom, blur_px=0.0, bayer=False, prnu=0.0, dsnu_e=0.0, dark_offset_dn=0.0)
    cp = replace(pes, blur_px=0.0, bayer=False, prnu=0.0, dsnu_e=0.0, dark_offset_dn=0.0)
    sn = SN.apply(_flat(150), cn, np.random.default_rng(3), None).astype(float)[..., 1].std()
    sp = SN.apply(_flat(150), cp, np.random.default_rng(3), None).astype(float)[..., 1].std()
    assert 1.8 < sp / sn < 2.2                                         # 12 dB -> 4x fewer electrons -> ~2x noise


def test_none_is_identity_and_clipped_pixels_stay_clipped():
    img = np.random.default_rng(4).integers(0, 256, FLAT).astype(np.uint8)
    assert np.array_equal(SN.apply(img, None, np.random.default_rng(0), None), img)
    y = SN.apply(_flat(255), SN.LEVELS["pessimistic"], np.random.default_rng(5), None)
    assert (y == 255).mean() > 0.99


def test_fixed_pattern_is_fixed_and_temporal_noise_is_not():
    cfg = replace(SN.LEVELS["low"], prnu=0.05)
    pat = SN.pattern_maps(cfg, FLAT, np.random.default_rng(6))
    a = SN.apply(_flat(150), cfg, np.random.default_rng(7), pat).astype(float)
    b = SN.apply(_flat(150), cfg, np.random.default_rng(8), pat).astype(float)
    assert not np.array_equal(a, b)
    assert np.corrcoef(a.ravel(), b.ravel())[0, 1] > 0.5               # shared PRNU pattern dominates


def test_deterministic_for_same_keys():
    cfg = SN.LEVELS["nominal"]
    img = np.random.default_rng(9).integers(0, 256, (48, 64, 3)).astype(np.uint8)
    p1 = SN.pattern_maps(cfg, img.shape, np.random.default_rng([4713, 2, 0, 999, 1]))
    p2 = SN.pattern_maps(cfg, img.shape, np.random.default_rng([4713, 2, 0, 999, 1]))
    a = SN.apply(img, cfg, np.random.default_rng([4713, 2, 0, 1, 1, 1, 0]), p1)
    b = SN.apply(img, cfg, np.random.default_rng([4713, 2, 0, 1, 1, 1, 0]), p2)
    assert np.array_equal(a, b)


def test_bayer_demosaic_preserves_flat_colour_and_mean():
    masks = SN.bayer_masks(40, 60)
    col = np.array([30.0, 120.0, 210.0])
    mosaic = (np.broadcast_to(col, (40, 60, 3)) * masks).sum(-1)
    out = SN.demosaic_bilinear(mosaic, masks)
    assert np.allclose(out, col, atol=1e-9)
    cfg = replace(SN.LEVELS["nominal"], dark_offset_dn=0.0)
    y = SN.apply(np.broadcast_to(col, FLAT).astype(np.uint8), cfg, np.random.default_rng(10), None).astype(float)
    assert np.all(np.abs(y.reshape(-1, 3).mean(0) - col) < 0.3)


def test_dark_offset_added():
    cfg = replace(SN.LEVELS["low"], dark_offset_dn=3.0, prnu=0.0, dsnu_e=0.0)
    y = SN.apply(_flat(50), cfg, np.random.default_rng(11), None).astype(float)
    assert abs(y.mean() - 53) < 0.1


def test_sources_and_levels_documented():
    assert set(SN.LEVELS) == {"low", "nominal", "pessimistic", "stress"}
    for s in SN.SOURCES.values():
        assert s["url"].startswith("https://") and s["accessed"] == "2026-12-19"
