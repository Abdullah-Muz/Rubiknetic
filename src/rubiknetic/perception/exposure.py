"""Per-camera auto-exposure emulation (UNSCORED; D47 step 8, 2026-12-19; design §10 row 24, outline Q-T).

A real camera sets its exposure from the light it measures (metering) before the frame that is used. This module is
the camera side of that loop for the simulated cameras: from ONE metering frame of a camera (an RGB uint8 image taken
at a known exposure factor ``e0``), it chooses the exposure factor ``e`` for the frame the estimator will read. The
renderer then applies ``e`` as a sensor exposure (in the D47 renders: every light's diffuse/ambient/specular and the
headlight scaled by ``e``; MuJoCo's fixed-function lighting is linear in light colour before 8-bit clipping, so this
equals a shorter exposure for every lit surface; the unlit skybox is not scaled).

Inputs (all runtime-legal under design §5): the metering image, the camera's calibration, the cube design and design
colours, and the ASSUMED cube pose (commanded, from robot state and plan). No simulator state, label, segmentation or
depth is read. The pose is used only to place the metering region (the stickers' sample grid), as a camera's
region-of-interest metering would.

Rule (``choose_exposure``), per camera:
 1. Metering region: the sample grid points (as the estimator's) of the front-facing stickers at the assumed pose.
 2. Clipped fraction f = share of region pixels whose brightest channel is >= ``clip_level``. If f <= ``max_clip_frac``
    the frame is not over-exposed: e = e0 (the exposure is never raised above the design exposure; nothing in D47
    shows under-exposure, and raising it would create the clipping this rule removes).
 3. Otherwise the clipped pixels hide how bright the scene is, so the over-exposure is estimated from what is not
    clipped: the estimator's colour model (design colours, clipped prediction clip(g * c_k)) is fitted per face
    plane to the region's per-sticker median colours over an extended gain grid (0.06-``peak_max``); because clipped
    samples bound the gain only from below, each face's gain is the LARGEST grid gain whose summed robust cost is
    within ``peak_tol`` of the best; peak = the largest face-plane gain (white has albedo 1, so a face of gain g
    renders white at g x full scale). Then e = clip(e0 * target_peak / peak, e_min, e0).
    A fully clipped face (every channel of every sample clipped) does not bound its gain; it then sits at the top of
    the metering grid (``peak_max``), which gives the strongest reduction.

A frame taken at the chosen exposure can contain more dark pixels; the estimator then needs a gain grid that reaches
low enough (``extended_gains``).
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from . import colour as C
from .camera import Camera
from .cube_model import CubeDesign, place
from .facelets import SLOTS


@dataclass(frozen=True)
class ExposureConfig:
    clip_level: int = 250            # 8-bit level counted as clipped
    max_clip_frac: float = 0.01      # clipped share of the metering region tolerated without a change
    target_peak: float = 0.80        # aim: the brightest face's white at this fraction of full scale
    e_min: float = 0.25              # lowest exposure factor (relative to the design exposure)
    peak_max: float = 6.0            # top of the metering gain grid
    cos_min: float = 0.20
    grid: int = 5
    grid_extent: float = 0.55
    min_samples_face: int = 3        # face planes with fewer sticker samples are not used for the peak
    peak_tol: float = 1.0            # face gain = the LARGEST grid gain whose summed robust cost is within peak_tol
                                     # of the best (clipped samples only bound the gain from below; take the top)


def extended_gains(model: C.ColourModel, low: float = 0.06) -> C.ColourModel:
    """The model with its geometric gain grid continued downward (same ratio) to ``low``, so a frame darkened by the
    exposure rule is still inside the grid. The original grid points are kept unchanged."""
    g = np.array(model.gains, float)
    r = g[1] / g[0]
    k = int(np.ceil(np.log(g[0] / low) / np.log(r)))
    lower = g[0] / r ** np.arange(k, 0, -1)
    return replace(model, gains=tuple(np.round(lower, 4)) + tuple(model.gains))


def metering_points(cam: Camera, design: CubeDesign, R, t, cfg: ExposureConfig = ExposureConfig()):
    """(uv (n, 25, 2) int, face letters (n,)) of the front-facing stickers' sample grids that lie inside the image."""
    cen, nor, a1, a2 = place(design, R, t)
    v = cam.pos[None] - cen
    front = np.nonzero((nor * v).sum(1) / np.linalg.norm(v, axis=1) >= cfg.cos_min)[0]
    g = np.linspace(-cfg.grid_extent, cfg.grid_extent, cfg.grid) * design.sticker_half
    du, dv = np.meshgrid(g, g)
    P = (cen[front, None] + du.reshape(1, -1, 1) * a1[front, None] + dv.reshape(1, -1, 1) * a2[front, None])
    uv, z = cam.project(P)
    ok = np.all(z > 0, 1) & np.all((uv[..., 0] >= 0) & (uv[..., 0] < cam.width - 1) & (uv[..., 1] >= 0)
                                   & (uv[..., 1] < cam.height - 1), 1)
    return uv[ok].astype(int), np.array([SLOTS[i][0] for i in front[ok]])


def choose_exposure(img: np.ndarray, cam: Camera, design: CubeDesign, R, t, model: C.ColourModel, e0: float = 1.0,
                    cfg: ExposureConfig = ExposureConfig()) -> tuple[float, dict]:
    """Exposure factor for the next frame of this camera from its metering frame ``img`` (taken at ``e0``)."""
    uv, faces = metering_points(cam, design, R, t, cfg)
    if len(uv) == 0:
        return e0, {"f_clip": None, "peak": None, "e": e0, "note": "no sticker in view; exposure unchanged"}
    px = img[uv[..., 1], uv[..., 0]]                         # (n, 25, 3)
    f_clip = float((px.max(-1) >= cfg.clip_level).mean())
    info = {"f_clip": round(f_clip, 4), "n_stickers": int(len(uv))}
    if f_clip <= cfg.max_clip_frac:
        return e0, {**info, "peak": None, "e": e0, "note": "not over-exposed"}
    x = np.median(px.astype(float) / 255.0, axis=1)          # per-sticker median RGB (robust to edge pixels)
    gains = tuple(np.round(np.geomspace(0.06, cfg.peak_max, 80), 4))
    peaks = {}
    for f in np.unique(faces):
        m = faces == f
        if m.sum() < cfg.min_samples_face:
            continue
        tot, _ = C.gain_profile(model, x[m], np.ones(3), gains)
        peaks[str(f)] = round(float(max(g for g, c in zip(gains, tot) if c <= tot.min() + cfg.peak_tol)), 3)
    if not peaks:
        return e0, {**info, "peak": None, "e": e0, "note": "no face plane with enough stickers; exposure unchanged"}
    peak = max(peaks.values())
    e = float(np.clip(e0 * cfg.target_peak / peak, cfg.e_min, e0))
    return round(e, 4), {**info, "peak": peak, "face_peaks": peaks, "e": round(e, 4)}
