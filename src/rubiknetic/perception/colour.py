"""Colour model: per (camera, face-plane) group light gain with clipping, per-camera tint, chromaticity + intensity cost,
and a constant-cost "other" class for anything that is not a sticker (robot parts, background, shadow).

Model (an ASSUMPTION about a Lambertian-like renderer, checked only empirically on the D47 probe images): a sticker of
design albedo c_k (RGB in [0,1]) on a face plane lit with gain g under a light tint t renders approximately as
clip(g * t * c_k, 0, 1), up to a per-sample brightness factor (shading, specular). Clipping matters: an over-exposed
orange sticker is pushed toward yellow (D27 finding), and the fitted gain reproduces that.

Cost of sample x for class k: |chroma(x) - chroma(pred_k)|^2 / s_c^2 + (log I(x) - log I(pred_k))^2 / s_i^2, where
chroma = rgb / sum(rgb) and I = mean(rgb). The intensity term separates white stickers from grey robot parts of the
same chromaticity. Cost is converted to a log-likelihood -cost/2; the "other" class has a constant log-likelihood.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

EPS = 1e-6


@dataclass(frozen=True)
class ColourModel:
    names: tuple[str, ...]           # class names (face letters of the design scheme)
    albedo: np.ndarray               # (K, 3) design RGB in [0, 1]
    sigma_chroma: float = 0.035
    sigma_logi: float = 0.45
    other_cost: float = 9.0          # a sample costing more than this under every class is "other"
    gains: tuple[float, ...] = tuple(np.round(np.geomspace(0.25, 3.0, 40), 4))


def chroma(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, float)
    return x / np.maximum(x.sum(-1, keepdims=True), EPS)


def predict(model: ColourModel, gain: float, tint: np.ndarray) -> np.ndarray:
    return np.clip(gain * np.asarray(tint, float)[None] * model.albedo, 0.0, 1.0)


def costs(model: ColourModel, x: np.ndarray, gain: float, tint: np.ndarray) -> np.ndarray:
    """Cost (N, K) of samples x (N, 3) under every class for one gain and tint."""
    pred = predict(model, gain, tint)
    dc = chroma(x)[:, None, :] - chroma(pred)[None]
    li = np.log(np.maximum(x.mean(-1), EPS))[:, None] - np.log(np.maximum(pred.mean(-1), EPS))[None]
    return (dc ** 2).sum(-1) / model.sigma_chroma ** 2 + li ** 2 / model.sigma_logi ** 2


def fit_gain(model: ColourModel, x: np.ndarray, tint: np.ndarray, gains=None) -> tuple[float, np.ndarray]:
    """Gain (from ``gains``, default the model's grid) minimising the summed robust (capped at other_cost) best-class
    cost of a group's samples."""
    best = (np.inf, 1.0, None)
    for g in (gains if gains else model.gains):
        c = costs(model, x, g, tint)
        tot = np.minimum(c.min(1), model.other_cost).sum()
        if tot < best[0]:
            best = (tot, float(g), c)
    return best[1], best[2]


def gain_profile(model: ColourModel, x: np.ndarray, tint: np.ndarray, gains) -> tuple[np.ndarray, np.ndarray]:
    """For every gain in ``gains``: the group's summed robust best-class cost (G,) and the per-sample class costs
    (G, N, K). Used to find the range of gains a face-plane group cannot rule out (D47 step 6 saturation rule)."""
    cs = np.stack([costs(model, x, g, tint) for g in gains])
    return np.minimum(cs.min(2), model.other_cost).sum(1), cs


def log_likelihoods(model: ColourModel, c: np.ndarray) -> np.ndarray:
    """(N, K+1) log-likelihoods: K colour classes then "other"."""
    ll = -0.5 * c
    return np.concatenate([ll, np.full((c.shape[0], 1), -0.5 * model.other_cost)], 1)


def estimate_tint(model: ColourModel, x: np.ndarray, white_index: int, labels: np.ndarray,
                  prev: np.ndarray) -> np.ndarray:
    """Light tint from samples currently labelled white (chromaticity mean, normalised to mean 1); else ``prev``."""
    w = labels == white_index
    if w.sum() < 3:
        return prev
    ch = np.median(chroma(x[w]), 0) / np.maximum(chroma(model.albedo[white_index][None])[0], EPS)
    return ch / ch.mean()
