"""Tests for the D47 step-13 sensor-aware reading (``estimator.cfa_read``, ``estimator.noise_mad`` and the
``EstimatorConfig`` fields ``cfa`` / ``noise_*``; DEVELOPMENT, UNSCORED G5 groundwork, 2026-12-19). The Bayer images
come from the simulator-side sensor model (``sensor_noise.py``, imported here only to make test images; the estimator
never imports it). Pure numpy / scipy; no render, no MuJoCo."""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from rubiknetic.perception import colour as C
from rubiknetic.perception import estimator as EST
from rubiknetic.perception.camera import free_camera
from rubiknetic.perception.cube_model import CubeDesign, place
from rubiknetic.perception.estimator import EstimatorConfig, estimate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "D47_g5_perception"))
sys.path.insert(0, str(ROOT / "tests"))
import sensor_noise as SN  # noqa: E402
from test_perception import MODEL, _scrambled, _synthetic  # noqa: E402

BAYER_ONLY = SN.SensorConfig("bayer_only", full_scale_e=1e12, read_noise_e=0.0, bayer=True)
STICKER = np.array([200, 40, 30], float)


def _bayer(img):
    return SN.apply(img, BAYER_ONLY, np.random.default_rng(0), None)


def _stripe(rows=(10, 13), cols=(4, 40), bg=20):
    """Black-ish image with one 3-row sticker stripe; its outline quad and a larger 'cubie face' quad."""
    img = np.full((24, 48, 3), bg, np.uint8)
    img[rows[0]:rows[1], cols[0]:cols[1]] = STICKER.astype(np.uint8)
    q = np.array([[cols[0], rows[0]], [cols[1], rows[0]], [cols[1], rows[1]], [cols[0], rows[1]]], float)
    hq = q + np.array([[-3, -3], [3, -3], [3, 3], [-3, 3]], float)
    return img, q, hq


def _tile(a, n=54):
    return np.repeat(a[None], n, 0)


def test_defaults_are_off():
    c = EstimatorConfig()
    assert c.cfa == "" and c.noise_nsig == 0.0


def test_native_masks_rggb():
    rr, cc = np.mgrid[0:2, 0:2]
    r, g, b = EST._native_masks("RGGB", rr, cc)
    assert r.tolist() == [[True, False], [False, False]]
    assert b.tolist() == [[False, False], [False, True]]
    assert g.tolist() == [[False, True], [True, False]]


def test_signed_distance_to_quad():
    q = np.array([[[0, 0], [10, 0], [10, 4], [0, 4]]], float)
    for quad in (q, q[:, ::-1]):                                      # either winding
        n, o = EST._outline(quad)
        d = EST._sdist(np.array([[5.0, 2.0], [5.0, 5.0], [5.0, 0.5]]), n[0], o[0])
        assert np.allclose(d, [-2.0, 1.0, -0.5])


def test_cfa_read_recovers_thin_stripe_that_bilinear_demosaic_mixes():
    img, q, hq = _stripe()
    y = _bayer(img)
    pts = np.array([[[u, v] for u in (12.3, 18.7, 25.1) for v in (10.2, 11.5, 12.8)]], float)   # rows 10, 11, 12
    plain = y[pts[0, :, 1].astype(int), pts[0, :, 0].astype(int)].astype(float)
    dev = np.abs(C.chroma(plain) - C.chroma(STICKER[None])).sum(1)
    assert dev.max() > 0.04                                            # the edge rows are mixed by the demosaic
    patch, _ = EST.cfa_read(y, _tile(pts[0]), _tile(pts[0][:2]), _tile(q), _tile(hq), "RGGB")
    assert np.allclose(patch[0] * 255, STICKER)                        # only measured photosites, all inside


def test_cfa_read_on_three_channel_image_reads_the_same_uniform_colour():
    img, q, hq = _stripe(rows=(6, 18))
    pts = np.array([[u, v] for u in (10.5, 20.5, 30.5) for v in (9.5, 12.5, 15.5)], float)
    patch, _ = EST.cfa_read(img, _tile(pts), _tile(pts[:2]), _tile(q), _tile(hq), "RGGB")
    assert np.allclose(patch[0] * 255, STICKER)


def test_cfa_ring_reads_dark_border_and_stays_inside_cubie_face():
    img, q, hq = _stripe(rows=(8, 16))
    y = _bayer(img)
    ring = np.array([[20.5, 16.6], [20.5, 7.4]], float)               # 0.6 px outside the sticker edge
    plain = y[ring[:, 1].astype(int), ring[:, 0].astype(int)].astype(float).mean(1)
    _, rv = EST.cfa_read(y, _tile(ring), _tile(ring), _tile(q), _tile(hq), "RGGB")
    assert (rv[0].mean(1) * 255 < plain).all()
    assert np.allclose(rv[0] * 255, 20)                                # the black border's own photosites
    # a cubie face that ends at the sticker edge: no border photosite -> the demosaicked value (fallback)
    _, rv2 = EST.cfa_read(y, _tile(ring), _tile(ring), _tile(q), _tile(q), "RGGB")
    own = y[ring[:, 1].astype(int), ring[:, 0].astype(int)].astype(float)
    assert np.allclose(rv2[0] * 255, own)


def test_noise_mad_tracks_monte_carlo_and_grows_with_gain():
    med = np.array([0.55, 0.18, 0.12])
    k0 = 255.0 / 9503.0
    cfg = replace(EstimatorConfig(), noise_nsig=1.0, noise_k_dn_per_e=4 * k0, noise_read_e=2.2,
                  noise_wb=(1.3, 1.0, 1.22))
    pc, pl = EST.noise_mad(med, cfg)
    y = med * 255
    sd = np.sqrt(np.array(cfg.noise_wb) * cfg.noise_k_dn_per_e * y + (np.array(cfg.noise_wb) * cfg.noise_k_dn_per_e
                                                                      * 2.2) ** 2 + 1 / 12)
    rng = np.random.default_rng(3)
    mc_c, mc_l = [], []
    for _ in range(400):
        p = (y + rng.standard_normal((25, 3)) * sd) / 255
        ch = C.chroma(p)
        mc_c.append(np.median(np.abs(ch - np.median(ch, 0)).sum(1)))
        li = np.log(p.mean(1))
        mc_l.append(np.median(np.abs(li - np.median(li))))
    assert 0.6 < pc / np.mean(mc_c) < 1.6 and 0.6 < pl / np.mean(mc_l) < 1.6
    pc1, _ = EST.noise_mad(med, replace(cfg, noise_k_dn_per_e=k0))
    assert pc1 < pc


def _gate(patch_rgb, cfg):
    """Run the uniformity gates of _sample_camera's inner logic on one patch (same formulas)."""
    med = np.median(patch_rgb, 0)
    thr_c, thr_l = cfg.max_chroma_mad, cfg.max_logi_mad
    if cfg.noise_nsig > 0:
        pc, pl = EST.noise_mad(med, cfg)
        thr_c, thr_l = np.hypot(thr_c, cfg.noise_nsig * pc), np.hypot(thr_l, cfg.noise_nsig * pl)
    ch = C.chroma(patch_rgb)
    li = np.log(np.maximum(patch_rgb.mean(1), C.EPS))
    return (np.median(np.abs(ch - np.median(ch, 0)).sum(1)) <= thr_c
            and np.median(np.abs(li - np.median(li))) <= thr_l)


def test_noise_scaled_threshold_accepts_noisy_uniform_patch_but_not_two_colours():
    k = 16 * 255.0 / 9503.0                                            # +24 dB: very noisy
    on = replace(EstimatorConfig(), noise_nsig=2.0, noise_k_dn_per_e=k, noise_read_e=2.2)
    off = EstimatorConfig()
    rng = np.random.default_rng(5)
    y = np.array([60.0, 25.0, 15.0])
    sd = np.sqrt(k * y + (k * 2.2) ** 2)
    acc_off = acc_on = 0
    for _ in range(50):
        p = np.clip((y + rng.standard_normal((25, 3)) * sd) / 255, 0, 1)
        acc_off += _gate(p, off)
        acc_on += _gate(p, on)
    assert acc_on > acc_off and acc_on >= 45
    # a patch straddling a red / yellow edge (blurred: an even spread between the two colours): still rejected
    w = np.linspace(0, 1, 25)[:, None]
    two = (1 - w) * np.array([0.6, 0.1, 0.05]) + w * np.array([0.6, 0.55, 0.05])
    assert not _gate(two, off) and not _gate(two, on)


def test_estimator_with_cfa_reads_bayer_synthetic_and_stays_safe():
    design = CubeDesign(0.0193, 0.0003, 0.0065, 0.0002)
    R, t = np.eye(3), np.array([0.5, 0.0, 0.3])
    cams = [free_camera(f"c{k}", t, 0.45, az, el, 320, 240, 45.0)
            for k, (az, el) in enumerate([(45, -35), (225, -35), (135, 40), (315, 40)])]
    f = _scrambled(11)
    imgs = [_bayer(im) for im in _synthetic(f, cams, design, R, t)]
    base = EstimatorConfig(min_area_px=4.0)
    cfa = replace(base, cfa="RGGB")
    cen, nor, a1, a2 = place(design, R, t)
    n_base = sum(EST._sample_camera(im, c, design, cen, nor, a1, a2, base)[0].sum() for im, c in zip(imgs, cams))
    n_cfa = sum(EST._sample_camera(im, c, design, cen, nor, a1, a2, cfa)[0].sum() for im, c in zip(imgs, cams))
    assert n_cfa >= n_base
    est = estimate(imgs, cams, design, R, t, MODEL, cfa)
    assert est.label == "UNKNOWN" or est.state == "".join(f), est.summary()
    assert est.label == "KNOWN", est.summary()
    Rz = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])               # wrong assumed pose: still UNKNOWN
    est3 = estimate(imgs, cams, design, Rz, t, MODEL, cfa)
    assert est3.label == "UNKNOWN"


def test_cfa_own_rule_never_moves_a_sample_nearer_the_edge():
    img, q, hq = _stripe(rows=(6, 18))
    rng = np.random.default_rng(9)
    pts = np.stack([rng.uniform(4.2, 39.8, 40), rng.uniform(6.2, 17.8, 40)], -1)    # inside the sticker
    n, o = EST._outline(q[None])
    own_depth = -EST._sdist(np.floor(pts) + 0.5, n[0], o[0])
    # mark every pixel with its own coordinates so the read site can be recovered from the value
    yy, xx = np.mgrid[0:24, 0:48]
    coded = np.stack([yy, xx, yy], -1).astype(np.uint8)                # R: row, G: column, B: row
    patch, _, dmin, _ = EST.cfa_read(coded, _tile(pts), _tile(pts[:2]), _tile(q), _tile(hq), "RGGB", margin=1.5,
                                  rule="own", return_depth=True)
    deep = own_depth >= 2.5                                             # every channel has a photosite >= 1.5 deep
    assert deep.sum() >= 10 and (dmin[0][deep] >= 1.5 - 1e-9).all()
    assert (dmin[0] > 0).all()                                          # never a photosite outside the sticker
    r_rows, g_cols, b_rows = (np.rint(patch[0, :, c] * 255).astype(int) for c in range(3))
    assert (np.abs(r_rows - np.floor(pts[:, 1])) <= 1).all() and (np.abs(g_cols - np.floor(pts[:, 0])) <= 1).all()
    assert (r_rows % 2 == 0).all() and (b_rows % 2 == 1).all()          # R / B read on R / B photosite rows


def test_cfa_ring_both_keeps_ring_off_the_cubie_edge():
    img, q, hq = _stripe(rows=(8, 16))
    hq = q + np.array([[-3, -2], [3, -2], [3, 2], [-3, 2]], float)   # cubie edge 2 px beyond the sticker edge
    img[18:20] = 250                                                    # a lit bevel / gap beyond the cubie edge
    img[17] = 120                                                       # half-lit pixel row just inside it
    ring = np.array([[20.5, 16.9]], float)
    _, r_any = EST.cfa_read(img, _tile(ring), _tile(ring), _tile(q), _tile(hq), "RGGB", 1.5, "own")
    _, r_both = EST.cfa_read(img, _tile(ring), _tile(ring), _tile(q), _tile(hq), "RGGB", 1.5, "own",
                             ring_both=True)
    assert r_both[0].max() * 255 <= 20 + 1e-9 < r_any[0].max() * 255


def test_clean_subset_used_only_when_enough_points():
    design = CubeDesign(0.0193, 0.0003, 0.0065, 0.0002)
    R, t = np.eye(3), np.array([0.5, 0.0, 0.3])
    cams = [free_camera("c0", t, 0.45, 45, -35, 320, 240, 45.0)]
    f = _scrambled(5)
    img = _bayer(_synthetic(f, cams, design, R, t)[0])
    cen, nor, a1, a2 = place(design, R, t)
    base = replace(EstimatorConfig(min_area_px=4.0), cfa="RGGB", cfa_margin_px=1.5, cfa_rule="own")
    a0, rgb0, _, c0 = EST._sample_camera(img, cams[0], design, cen, nor, a1, a2, base)
    a1_, rgb1, _, c1 = EST._sample_camera(img, cams[0], design, cen, nor, a1, a2,
                                          replace(base, cfa_clean_px=1.0, cfa_min_clean=3))
    assert a1_.sum() >= a0.sum()
    both = a0 & a1_
    assert np.abs(rgb1[both] - rgb0[both]).max() < 0.1                  # same colours where both read


def test_step13_config_equals_tuning_candidate_c8():
    orig = EST.OC.occluded                      # evaluate_step9 (imported by the harness) installs an occlusion memo
    try:
        import evaluate_noise as EN
        import noise_dev as ND
    finally:
        EST.OC.occluded = orig
    assert EN.CFG13 == replace(EN.CFG12, **ND.CANDIDATES["c8_c7_strict_alias"])
    assert EN.CFG12.cfa == "" and EN.CFG12.noise_nsig == 0.0          # step-12 pipeline unchanged
