"""Unit tests for the D47 step-9 helpers (``experiments/D47_g5_perception/step9_tools.py``; UNSCORED G5 groundwork,
2026-12-19): exact binomial intervals and the calibration-error model of the calibration-robustness check. Pure numpy
+ scipy + cube_logic; synthetic flat-shaded images from the step-6 painter (no simulator)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from rubiknetic.perception.estimator import estimate

from test_perception_step6 import DESIGN, MODEL, R0, STEP6, T0, _paint, _rig, _state

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "D47_g5_perception"))
from step9_tools import axis_rotation, cp, perturb, upper_one_sided  # noqa: E402


def test_clopper_pearson_reference_values():
    assert cp(0, 10) == [0.0, 0.3085]
    assert cp(10, 10) == [0.6915, 1.0]
    assert cp(5, 10) == [0.1871, 0.8129]
    assert upper_one_sided(0, 10) == round(1 - 0.05 ** 0.1, 4)
    assert cp(0, 0) is None and upper_one_sided(0, 0) is None


def test_zero_perturbation_is_identity():
    cam = _rig()[0]
    p = perturb(cam)
    X = T0 + np.random.default_rng(1).uniform(-0.03, 0.03, (20, 3))
    assert np.allclose(cam.project(X)[0], p.project(X)[0])


def test_rotation_keeps_frame_orthonormal_and_pan_shifts_horizontally():
    cam = _rig()[0]
    p = perturb(cam, rot_axis=(0, 1, 0), rot_deg=0.5)
    B = np.stack([p.right, p.up, p.forward])
    assert np.allclose(B @ B.T, np.eye(3), atol=1e-12)
    uv0, _ = cam.project(T0)
    uv1, _ = p.project(T0)
    d = uv1 - uv0
    assert abs(abs(d[0]) - cam.f * np.tan(np.radians(0.5))) < 0.05 * cam.f * np.tan(np.radians(0.5)) + 0.05
    assert abs(d[1]) < 0.05
    assert np.allclose(axis_rotation((0, 0, 1), 90) @ [1, 0, 0], [0, 1, 0], atol=1e-12)


def test_translation_focal_and_principal_point():
    cam = _rig()[0]
    z = float((T0 - cam.pos) @ cam.forward)
    uv0, _ = cam.project(T0)
    uv1, _ = perturb(cam, dt_cam_mm=(1.0, 0, 0)).project(T0)
    assert abs(abs(uv1[0] - uv0[0]) - cam.f * 1e-3 / z) < 1e-6           # 1 mm sideways: f * 1 mm / z pixels
    uv2, _ = perturb(cam, df=0.01).project(T0)
    off0 = uv0 - [cam.cx, cam.cy]
    assert np.allclose(uv2 - [cam.cx, cam.cy], 1.01 * off0)
    uv3, _ = perturb(cam, dpp=(2, -2)).project(T0)
    assert np.allclose(uv3 - uv0, [2, -2])


def test_estimator_never_reports_a_wrong_state_under_bounded_calibration_error():
    f = _state(91)
    cams = _rig()
    imgs = _paint(f, cams, gain=0.8)
    rng = np.random.default_rng([47, 9, 0])
    for _ in range(3):
        cal = [perturb(c, df=float(rng.uniform(-0.01, 0.01)), dpp=tuple(rng.uniform(-2, 2, 2)),
                       rot_axis=rng.normal(size=3), rot_deg=0.5, dt_cam_mm=tuple(rng.uniform(-0.6, 0.6, 3)))
               for c in cams]
        e = estimate(imgs, cal, DESIGN, R0, T0, MODEL, STEP6)
        assert e.label != "KNOWN" or e.state == f
        assert all(x == "?" or x == y for x, y in zip(e.facelets, f))
