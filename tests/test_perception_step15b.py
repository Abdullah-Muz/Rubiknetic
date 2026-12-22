"""Unit tests for the D47 step-15b optics-aware ``poor_alignment`` floor (``estimator.floor_kappa``; DEVELOPMENT,
protocol experiments/D47_g5_perception/STEP15B_PROTOCOL.md, 2026-12-20). Pure numpy / scipy; synthetic flat-shaded
images from the step-6 painter; the camera optics reference is the simulator-side sensor model (no noise)."""
from __future__ import annotations

import inspect
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from scipy.ndimage import gaussian_filter

from rubiknetic.perception import estimator as EST
from rubiknetic.perception.cube_model import place
from rubiknetic.perception.estimator import EstimatorConfig, align_cameras, floor_kappa

from test_perception_step6 import DESIGN, R0, STEP6, T0, _paint, _rig, _state

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "D47_g5_perception"))
import sensor_noise as SN  # noqa: E402

WHITE = "U" * 54


def _geom(cam, cfg=STEP6):
    cen, nor, a1, a2 = place(DESIGN, R0, T0)
    v = cam.pos[None] - cen
    front = (nor * v).sum(1) / np.linalg.norm(v, axis=1) >= cfg.cos_min
    uv, z = cam.project(EST._grid_points(DESIGN, cen, a1, a2)[front])
    ok = np.all(z > 0, 1)
    fi = np.nonzero(front)[0][ok]
    return cen[fi], a1[fi], a2[fi], uv[ok]


def _kappa(cam, **kw):
    cfg = replace(STEP6, **{"align_floor_model": "white", "align_floor_kmin": 0.0, **kw})
    c, a1, a2, uv = _geom(cam, cfg)
    return floor_kappa(cam, c, a1, a2, DESIGN.sticker_half, uv, cfg.align_px, cfg)


def _measured(img, cam):
    """The frozen score at shift 0 (search radius align_px, the same stickers as floor_kappa)."""
    _, _, _, uv = _geom(cam)
    r = STEP6.align_px
    return float(EST.shift_scores(img, uv, r)[r, r])


def test_default_off_and_inert_fields():
    assert EstimatorConfig().align_floor_model == ""
    cams = _rig()
    imgs = _paint(_state(151), cams)
    _, a = align_cameras(imgs, cams, DESIGN, R0, T0, STEP6)
    _, b = align_cameras(imgs, cams, DESIGN, R0, T0, replace(STEP6, align_floor_psf_px=0.5, align_floor_kmin=0.2))
    assert a == b
    assert all("kappa" not in x and "floor_eff" not in x for x in a)


@pytest.mark.parametrize("model", ["white", "mono_rb"])
def test_no_psf_no_mosaic_gives_one(model):
    for cam in _rig():
        assert _kappa(cam, align_floor_model=model, align_floor_psf_px=0.0) == 1.0


def test_kappa_bounded_and_monotone_in_psf():
    for cam in _rig():
        ks = [_kappa(cam, align_floor_psf_px=s) for s in (0.0, 0.5, 1.0, 2.0)]
        assert all(0.0 < k <= 1.0 for k in ks)
        assert all(x >= y - 1e-12 for x, y in zip(ks, ks[1:])), ks
        assert ks[-1] < 0.95
        # the clip
        assert _kappa(cam, align_floor_psf_px=2.0, align_floor_kmin=0.97) == pytest.approx(max(ks[-1], 0.97))


def test_kappa_predicts_blur_loss_on_painted_white_stickers():
    """Independent check: blur a painted all-white cube with scipy and measure the frozen score ratio."""
    cams = _rig()
    imgs = _paint(WHITE, cams)
    for img, cam in zip(imgs, cams):
        s0 = _measured(img, cam)
        for sig in (0.5, 1.0):
            b = np.stack([gaussian_filter(img[..., c].astype(float), sig, mode="nearest") for c in range(3)], -1)
            ratio = _measured(np.clip(np.rint(b), 0, 255).astype(np.uint8), cam) / s0
            assert abs(_kappa(cam, align_floor_psf_px=sig) - ratio) < 0.06, (cam.name, sig, ratio)


@pytest.mark.parametrize("model", ["white", "mono_rb"])
def test_kappa_predicts_bayer_loss_against_sensor_model(model):
    """Independent check: the simulator-side RGGB mosaic + bilinear demosaic (sensor_noise.py, no noise) on a painted
    cube whose stickers carry signal in all channels (white) or in red only (mono_rb)."""
    cams = _rig()
    imgs = _paint(WHITE, cams)
    for img, cam in zip(imgs, cams):
        f = img.astype(float)
        if model == "mono_rb":
            f = f.copy()
            f[..., 1:] = np.where(f[..., :1] > 150, 0.0, f[..., 1:])      # red-only stickers, background kept
        s0 = _measured(np.clip(np.rint(f), 0, 255).astype(np.uint8), cam)
        b = np.stack([gaussian_filter(f[..., c], 0.5, mode="nearest") for c in range(3)], -1)
        m = SN.bayer_masks(*b.shape[:2])
        d = SN.demosaic_bilinear((b * m).sum(-1), m)
        ratio = _measured(np.clip(np.rint(d), 0, 255).astype(np.uint8), cam) / s0
        k = _kappa(cam, align_floor_model=model, align_floor_psf_px=0.5, cfa="RGGB")
        assert abs(k - ratio) < 0.07, (cam.name, model, k, ratio)


def test_mosaic_alone_and_worst_colour():
    for cam in _rig():
        kw = _kappa(cam, align_floor_psf_px=0.0, cfa="RGGB")
        kr = _kappa(cam, align_floor_model="mono_rb", align_floor_psf_px=0.0, cfa="RGGB")
        assert kw < 1.0 and kr <= kw + 1e-9


def test_kappa_reads_geometry_only():
    assert "img" not in inspect.signature(floor_kappa).parameters
    cams = _rig()
    cfg = replace(STEP6, align_floor_model="white", align_floor_psf_px=0.5, cfa="RGGB")
    _, a = align_cameras(_paint(_state(152), cams), cams, DESIGN, R0, T0, cfg)
    _, b = align_cameras(_paint(_state(153), cams, gain=0.5), cams, DESIGN, R0, T0, cfg)
    assert [x["kappa"] for x in a] == [x["kappa"] for x in b]
    for x in a:
        assert x["floor_eff"] == pytest.approx(cfg.align_min_score * x["kappa"], abs=1e-5)


def test_fault_rule_uses_effective_floor_and_black_still_faulted():
    cams = _rig()
    cfg = replace(STEP6, align_floor_model="mono_rb", align_floor_psf_px=0.5, cfa="RGGB")
    black = [np.zeros((c.height, c.width, 3), np.uint8) for c in cams]
    _, info = align_cameras(black, cams, DESIGN, R0, T0, cfg)
    assert all(x["fault"] is not None for x in info)
    for gain in (0.8, 0.12, 0.06):
        _, info = align_cameras(_paint(_state(154), cams, gain=gain), cams, DESIGN, R0, T0, cfg)
        for x in info:
            if x["fault"] in (None, "poor_alignment"):
                assert (x["fault"] == "poor_alignment") == (x["score_best"] < x["floor_eff"]), x


def test_unknown_model_or_phase_refused():
    cam = _rig()[0]
    with pytest.raises(ValueError):
        _kappa(cam, align_floor_model="grey")
    with pytest.raises(ValueError):
        _kappa(cam, cfa="BGGR")


def test_step15b_harness_config_differs_from_step14_only_in_floor_fields():
    orig = EST.OC.occluded                      # evaluate_step9 (imported by the harness) installs an occlusion memo
    try:
        import evaluate_noise as EN
    finally:
        EST.OC.occluded = orig
    diff = {k for k in EN.CFG14.__dict__ if getattr(EN.CFG14, k) != getattr(EN.CFG15B, k)}
    assert diff <= {"align_floor_model", "align_floor_psf_px", "align_floor_kmin"}
    assert EN.CFG15B.align_floor_model in ("white", "mono_rb") and EN.CFG15B.align_floor_kmin == 0.5
    assert EN.CFG15B.cfa_by_pixel_format
