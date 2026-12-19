"""D47 step 9 helpers (UNSCORED; 2026-12-19), numpy + scipy only, no simulator: exact binomial intervals and the
calibration-error model used by ``evaluate_step9.py`` Part C (a test tool, not runtime perception code)."""
from __future__ import annotations

import numpy as np
from scipy.stats import beta

from rubiknetic.perception.camera import Camera


def cp(k: int, n: int, a: float = 0.05) -> list[float] | None:
    """Exact two-sided (Clopper-Pearson) 1 - a interval for k successes in n trials."""
    if n == 0:
        return None
    lo = 0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 1, n - k))
    return [round(lo, 4), round(hi, 4)]


def upper_one_sided(k: int, n: int, a: float = 0.05) -> float | None:
    """Exact one-sided 1 - a upper bound for k successes in n trials (k = 0: 1 - a ** (1 / n))."""
    if n == 0:
        return None
    return 1.0 if k == n else round(float(beta.ppf(1 - a, k + 1, n - k)), 4)


def axis_rotation(axis, deg: float) -> np.ndarray:
    """Rotation matrix (Rodrigues) about ``axis`` by ``deg`` degrees."""
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    th = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def perturb(cam: Camera, df: float = 0.0, dpp=(0.0, 0.0), rot_axis=None, rot_deg: float = 0.0,
            dt_cam_mm=(0.0, 0.0, 0.0)) -> Camera:
    """A calibration error: focal length x (1 + df); principal point + dpp (px); the camera frame rotated by
    ``rot_deg`` about ``rot_axis`` given in camera axes (right, up, forward: (0, 1, 0) = pan, (1, 0, 0) = tilt,
    (0, 0, 1) = roll); position moved by ``dt_cam_mm`` (mm, camera axes). Image size unchanged."""
    B = np.stack([cam.right, cam.up, cam.forward], 1)        # camera axes as columns (world frame)
    Rw = B @ axis_rotation(rot_axis, rot_deg) @ B.T if rot_axis is not None and rot_deg else np.eye(3)
    pos = cam.pos + B @ (np.asarray(dt_cam_mm, float) * 1e-3)
    return Camera(cam.name, pos, Rw @ cam.right, Rw @ cam.up, Rw @ cam.forward, cam.f * (1 + df),
                  cam.cx + float(dpp[0]), cam.cy + float(dpp[1]), cam.width, cam.height)
