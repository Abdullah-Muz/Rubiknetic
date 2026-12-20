"""Tests for the D47 step-14 reading selected from the camera's declared pixel format
(``EstimatorConfig.cfa_by_pixel_format``, ``estimator.config_for_pixel_format``; DEVELOPMENT, UNSCORED G5 groundwork,
2026-12-20). Pure numpy; no render, no MuJoCo."""
from __future__ import annotations

import inspect
import sys
from dataclasses import fields, replace
from pathlib import Path

import numpy as np
import pytest

from rubiknetic.perception import estimator as EST
from rubiknetic.perception.camera import free_camera
from rubiknetic.perception.cube_model import CubeDesign
from rubiknetic.perception.estimator import EstimatorConfig, config_for_pixel_format, estimate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "D47_g5_perception"))
sys.path.insert(0, str(ROOT / "tests"))
import sensor_noise as SN  # noqa: E402
from test_perception import MODEL, _scrambled, _synthetic  # noqa: E402

TEMPLATE = replace(EstimatorConfig(min_area_px=4.0), cfa="RGGB", cfa_margin_px=1.5, cfa_rule="own",
                   cfa_clean_px=1.0, noise_nsig=2.0, noise_k_dn_per_e=0.027, noise_read_e=2.2,
                   align_alias_strict_gates=True, cfa_by_pixel_format=True)


def _scene():
    design = CubeDesign(0.0193, 0.0003, 0.0065, 0.0002)
    R, t = np.eye(3), np.array([0.5, 0.0, 0.3])
    cams = [free_camera(f"c{k}", t, 0.45, az, el, 320, 240, 45.0)
            for k, (az, el) in enumerate([(45, -35), (225, -35), (135, 40), (315, 40)])]
    return design, R, t, cams


def test_default_off_and_format_ignored():
    c = EstimatorConfig()
    assert c.cfa_by_pixel_format is False
    for fmt in ("RGB8", "BayerRG8", "Mono8", None, ""):
        assert config_for_pixel_format(c, fmt) is c                  # off: unchanged, format ignored
    c13 = replace(c, cfa="RGGB")
    assert config_for_pixel_format(c13, "RGB8") is c13               # the step-13 config is not format-dependent


def test_bayer_format_gets_cfa_reading_and_three_channel_gets_full_pixel_reading():
    b = config_for_pixel_format(TEMPLATE, "BayerRG8")
    r = config_for_pixel_format(TEMPLATE, "RGB8")
    assert b == replace(TEMPLATE, cfa_by_pixel_format=False)
    assert r == replace(TEMPLATE, cfa="", cfa_by_pixel_format=False)
    diff = [f.name for f in fields(EstimatorConfig) if getattr(b, f.name) != getattr(r, f.name)]
    assert diff == ["cfa"]                                            # only the reading differs between formats


def test_unknown_or_missing_format_is_refused():
    for fmt in ("BayerGR8", "Mono8", "", None, 3):
        with pytest.raises(ValueError):
            config_for_pixel_format(TEMPLATE, fmt)


def test_resolver_depends_on_declared_format_only():
    assert list(inspect.signature(config_for_pixel_format).parameters) == ["cfg", "pixel_format"]


def test_estimate_refuses_unresolved_config():
    design, R, t, cams = _scene()
    imgs = _synthetic(_scrambled(3), cams, design, R, t)
    with pytest.raises(ValueError):
        estimate(imgs, cams, design, R, t, MODEL, TEMPLATE)


def test_three_channel_format_reads_like_full_pixel_config_and_bayer_like_cfa_config():
    design, R, t, cams = _scene()
    f = _scrambled(11)
    rgb = _synthetic(f, cams, design, R, t)
    e_r = estimate(rgb, cams, design, R, t, MODEL, config_for_pixel_format(TEMPLATE, "RGB8"))
    e_0 = estimate(rgb, cams, design, R, t, MODEL, replace(TEMPLATE, cfa="", cfa_by_pixel_format=False))
    assert e_r.facelets == e_0.facelets and e_r.label == e_0.label and e_r.reason == e_0.reason
    assert e_r.label == "KNOWN" and e_r.state == "".join(f)
    bay = [SN.apply(im, SN.SensorConfig("bayer_only", full_scale_e=1e12, read_noise_e=0.0, bayer=True),
                    np.random.default_rng(0), None) for im in rgb]
    e_b = estimate(bay, cams, design, R, t, MODEL, config_for_pixel_format(TEMPLATE, "BayerRG8"))
    e_c = estimate(bay, cams, design, R, t, MODEL, replace(TEMPLATE, cfa_by_pixel_format=False))
    assert e_b.facelets == e_c.facelets and e_b.label == e_c.label
    assert e_b.label == "UNKNOWN" or e_b.state == "".join(f)


def test_step14_harness_config_and_declared_formats():
    orig = EST.OC.occluded                      # evaluate_step9 (imported by the harness) installs an occlusion memo
    try:
        import evaluate_noise as EN
    finally:
        EST.OC.occluded = orig
    assert EN.CFG14 == replace(EN.CFG13, cfa_by_pixel_format=True)
    assert config_for_pixel_format(EN.CFG14, "BayerRG8") == EN.CFG13   # Bayer levels: exactly the step-13 config
    assert config_for_pixel_format(EN.CFG14, "RGB8") == replace(EN.CFG13, cfa="")
    assert [EN.pixel_format(lv) for lv in ("none", "low", "nominal", "pessimistic", "stress")] == \
        ["RGB8", "RGB8", "BayerRG8", "BayerRG8", "BayerRG8"]
    assert [SN.LEVELS[lv].bayer for lv in ("low", "nominal", "pessimistic", "stress")] == [False, True, True, True]
    assert EN.CFG12.cfa_by_pixel_format is False and EN.CFG13.cfa_by_pixel_format is False
