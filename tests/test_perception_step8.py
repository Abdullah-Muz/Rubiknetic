"""Unit tests for the D47 step-8 auto-exposure emulation (``rubiknetic.perception.exposure``; UNSCORED G5 groundwork,
2026-12-19). Pure numpy + cube_logic; synthetic flat-shaded images from the step-6 painter (no simulator)."""
from __future__ import annotations

import ast
import inspect
from dataclasses import replace

import numpy as np

from rubiknetic.perception import exposure as X
from rubiknetic.perception.estimator import estimate

from test_perception_step6 import DESIGN, MODEL, R0, STEP6, T0, _paint, _rig, _state

STEP7 = replace(STEP6, sat_resolve="pair_domain_hue")


def test_extended_gains_keeps_grid_and_reaches_low():
    m2 = X.extended_gains(MODEL)
    g, g2 = np.array(MODEL.gains), np.array(m2.gains)
    assert np.allclose(g2[-len(g):], g)                       # original points unchanged
    assert g2[0] <= 0.0601 and g2[0] > 0.05
    assert np.all(np.diff(g2) > 0)
    r = g[1] / g[0]
    assert np.allclose(g2[1:len(g2) - len(g) + 1] / g2[:len(g2) - len(g)], r, rtol=2e-3)


def test_unclipped_frame_keeps_exposure():
    f = _state(81)
    cams = _rig()
    imgs = _paint(f, cams, gain=0.8)                          # white at 204: nothing clipped
    for img, cam in zip(imgs, cams):
        e, info = X.choose_exposure(img, cam, DESIGN, R0, T0, MODEL)
        assert e == 1.0 and info["note"] == "not over-exposed"
        e, _ = X.choose_exposure(img, cam, DESIGN, R0, T0, MODEL, e0=0.5)
        assert e == 0.5                                       # never raised above the current exposure


def test_overexposed_frame_lowers_exposure_to_target():
    f = _state(82)
    cams = _rig()
    for gain in (1.6, 2.4):
        imgs = _paint(f, cams, gain=gain)
        for img, cam in zip(imgs, cams):
            e, info = X.choose_exposure(img, cam, DESIGN, R0, T0, MODEL)
            assert info["f_clip"] > 0.01
            assert abs(e * gain - 0.8) < 0.12, (gain, e, info)    # brightest white lands near the target


def test_fully_white_frame_goes_to_floor():
    cams = _rig()
    imgs = [np.full((c.height, c.width, 3), 255, np.uint8) for c in cams]
    e, info = X.choose_exposure(imgs[0], cams[0], DESIGN, R0, T0, MODEL)
    assert e == X.ExposureConfig().e_min and info["peak"] >= 5.0


def test_estimator_reads_the_exposed_frame():
    """Bright scene (gain 2.6: orange clips toward yellow); after the exposure rule the frame is re-taken at e and the
    step-7 estimator with the extended gain grid reads it with no wrong facelet; the over-exposed frame is never read
    confidently wrong."""
    f = _state(83)
    cams = _rig()
    bright = _paint(f, cams, gain=2.6)
    es = [X.choose_exposure(img, cam, DESIGN, R0, T0, MODEL)[0] for img, cam in zip(bright, cams)]
    assert all(e < 0.5 for e in es)
    exposed = [_paint(f, [cam], gain=2.6 * e)[0] for cam, e in zip(cams, es)]
    m2 = X.extended_gains(MODEL)
    est = estimate(exposed, cams, DESIGN, R0, T0, m2, STEP7)
    assert all(est.facelets[i] in ("?", f[i]) for i in range(54))
    assert est.label == "UNKNOWN" or est.state == f
    est0 = estimate(bright, cams, DESIGN, R0, T0, MODEL, STEP7)
    assert est0.label == "UNKNOWN" or est0.state == f


def test_extended_grid_same_reading_on_normal_frames():
    f = _state(84)
    cams = _rig()
    imgs = _paint(f, cams, gain=0.8)
    a = estimate(imgs, cams, DESIGN, R0, T0, MODEL, STEP7)
    b = estimate(imgs, cams, DESIGN, R0, T0, X.extended_gains(MODEL), STEP7)
    assert a.facelets == b.facelets and a.label == b.label and a.state == b.state


def test_exposure_module_reads_no_simulator():
    tree = ast.parse(inspect.getsource(X))
    mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any("mujoco" in m or "cube_logic" in m or "cube_physics" in m for m in mods), mods
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    names |= {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not names & {"qpos", "xpos", "xmat", "geom_xpos", "labels", "truth"}


def test_exposure_cfg_scales_absolute_thresholds_only():
    from rubiknetic.perception.estimator import exposure_cfg
    assert exposure_cfg(STEP7, 1.0) is STEP7
    c = exposure_cfg(STEP7, 0.4)
    assert np.isclose(c.align_min_score, 0.4 * STEP7.align_min_score)
    assert np.isclose(c.ring_abs, 0.4 * STEP7.ring_abs) and np.isclose(c.min_intensity, 0.4 * STEP7.min_intensity)
    same = {k for k in STEP7.__dict__ if k not in ("align_min_score", "ring_abs", "min_intensity")}
    assert all(getattr(c, k) == getattr(STEP7, k) for k in same)


def test_dark_frame_with_exposure_metadata_is_not_faulted():
    """A frame taken at a low exposure has a proportionally lower alignment score; with the exposure factor passed
    the camera is not faulted as poor_alignment and the reading stays correct or UNKNOWN."""
    f = _state(85)
    cams = _rig()
    e = 0.3
    imgs = _paint(f, cams, gain=0.5 * e)
    m2 = X.extended_gains(MODEL)
    est = estimate(imgs, cams, DESIGN, R0, T0, m2, STEP7, exposures=[e] * len(cams))
    assert not any(v == "poor_alignment" for v in est.camera_faults.values())
    assert all(est.facelets[i] in ("?", f[i]) for i in range(54))
    assert est.label == "UNKNOWN" or est.state == f
