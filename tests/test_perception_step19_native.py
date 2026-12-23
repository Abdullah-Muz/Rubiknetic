"""D47 step 19 (DEVELOPMENT, UNSCORED): edges on native colour samples, the response of the edges, pose shifts. Synthetic; no MuJoCo."""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "D47_g5_perception"))
import sensor_noise as SN  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
import step19_native as NA  # noqa: E402
import step19_rigs as R  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

CFG = R.scaled_edges(per_edge=1, span=0.0)


def distances(cls, cfg, shift=0.0, n=3, seed=2, level="nominal", spoil=None):
    d = R.rig(seed, n=n, crop=cls, level=level)
    i, t = d["input"], d["truth"]
    x, ok = [], []
    for (Rg, tg), row in zip(i["grippers"], i["images"]):
        for c, im in zip(t["cams"], row):
            if spoil:
                im = spoil(im)
            e = EP.edge_points(im.camera(c), SY.DESIGN, Rg @ t["R_gt"], Rg @ t["t_gt"] + tg, cfg)
            a, b = im.measure({**e, "uv": e["uv"] + shift * e["n"]}, 1.5, cfg, None)
            x.append(a)
            ok.append(b)
    return np.concatenate(x), np.concatenate(ok)


def spread(x):
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def test_native_edges_scatter_less_and_sit_at_the_true_edge():
    x, ok = distances(NA.NativeCrop, CFG)
    y, k = distances(RF.Crop, R.scaled_edges())
    assert ok.mean() > 0.45 and spread(x[ok]) < 0.1 < 0.18 < spread(y[k])
    assert abs(np.median(x[ok])) < 0.05


@pytest.mark.parametrize("shift", [-0.4, 0.4])
def test_native_edges_do_not_follow_the_prediction(shift):
    (x, a), (y, b) = distances(NA.NativeCrop, CFG), distances(NA.NativeCrop, CFG, shift)
    m = a & b
    assert m.sum() > 200 and abs(np.median((x - y)[m]) - shift) < 0.03


def test_the_pattern_phase_of_a_cut_out_matters():
    """Red sits at even rows and columns of the FULL picture. A wrong phase uses interpolated values and must scatter more."""
    x, a = distances(NA.NativeCrop, CFG)
    y, b = distances(NA.NativeCrop, CFG, spoil=lambda im: _Wrong(im))
    assert spread(y[b]) > 1.5 * spread(x[a])


class _Wrong(NA.NativeCrop):
    def __init__(self, im):
        super().__init__(im.im, im.x0, im.y0)

    def measure(self, e, rng_px, cfg, points=None):
        self.x0 += 1                                                     # camera() is not asked again: only the colour phase changes
        out = super().measure(e, rng_px, cfg, points)
        self.x0 -= 1
        return out


def test_no_edges_on_a_flat_or_noisy_picture():
    c = SY.true_rig(np.random.default_rng(0))[0]
    e = EP.edge_points(c, SY.DESIGN, SY.R_CUBE0, SY.T0, CFG)
    noise = np.random.default_rng(1).integers(0, 90, (SY.H, SY.W, 3)).astype(np.uint8)
    for im in (np.full((SY.H, SY.W, 3), 60, np.uint8), noise):
        _, ok = NA.NativeCrop(im).measure(e, 1.5, CFG)
        assert ok.mean() < 0.02


def test_a_covered_sticker_edge_is_dropped_or_right():
    """A grey bar over a part of the picture must not make far wrong distances."""
    def bar(im):
        a = im.im.copy()
        a[:, 80:90] = 70
        return NA.NativeCrop(a, im.x0, im.y0)
    x, ok = distances(NA.NativeCrop, CFG, spoil=bar)
    assert np.mean(np.abs(x[ok]) > 0.7) < 0.06


@pytest.fixture(scope="module")
def exact():
    d = R.rig(1, exact=0.05, n=14)
    i, t = d["input"], d["truth"]
    cfg = RF.RigConfig(edges=R.scaled_edges(ranges_px=(2.5, 1.5), tukey_px=(9.0, 9.0)), sweeps=4, response=True)
    return i, t, cfg


def test_response_is_one_for_exact_distances_and_lower_with_a_tight_cut(exact):
    i, t, cfg = exact
    a = RF.edge_response(i["images"], t["cams"], i["grippers"], t["R_gt"], t["t_gt"], SY.DESIGN, cfg)
    assert np.allclose(a, 1.0, atol=0.02)
    tight = replace(cfg, edges=replace(cfg.edges, tukey_px=(0.2, 0.12)))
    b = RF.edge_response(i["images"], t["cams"], i["grippers"], t["R_gt"], t["t_gt"], SY.DESIGN, tight, h=0.02)
    assert (b[:, 0] < 0.8).all() and np.allclose(b[:, 1], 1.0, atol=0.02)


def test_lower_response_gives_a_larger_uncertainty(exact):
    i, t, cfg = exact
    f = RF.fit_rig_edges(i["images"], t["cams"], i["grippers"], SY.DESIGN, t["R_gt"], t["t_gt"], cfg)
    assert np.allclose(f["response"], 1.0, atol=0.02)
    sd = [np.array(RF.leave_one_out_sd({**f, "response": r}, SY.DESIGN, SY.R_CUBE0, SY.T0)["per_camera"]) for r in (None, np.full(4, 0.5))]
    assert np.allclose(sd[1] / sd[0], 2.0, rtol=0.05)


def test_pose_shifts_show_a_slip_and_a_wrong_gripper_pose(exact):
    i, t, cfg = exact
    fit = lambda g: RF.pose_shifts(RF.fit_rig_edges(i["images"], t["cams"], g, SY.DESIGN, t["R_gt"], t["t_gt"], cfg))  # noqa: E731
    good = fit(i["grippers"])
    assert np.linalg.norm(good, axis=1).max() < 0.1 and RF.largest_step(good) < 0.05
    wrong = [(Rg, tg + (Rg @ [0.0, 0.8e-3, 0.0] if k >= 6 else 0)) for k, (Rg, tg) in enumerate(i["grippers"])]
    assert 0.55 < RF.largest_step(fit(wrong)) < 1.0
    one = [(Rg, tg + (np.array([0, 0, 1e-3]) if k == 5 else 0)) for k, (Rg, tg) in enumerate(i["grippers"])]
    q = np.linalg.norm(fit(one), axis=1)
    assert q.argmax() == 5 and q[5] > 0.5 and q[5] > 2 * np.sort(q)[-2]          # with 14 poses the cameras take up a part of the 1 mm


def test_a_pose_without_edges_is_unknown_not_a_crash():
    H, g = np.zeros((9, 42, 42)), np.zeros((9, 42))
    H[:8] = np.eye(42) * 1e6
    x = RF.pose_shifts({"cams": [None] * 4, "Hk": H, "gk": g})
    assert np.isnan(x[8]).all() and np.allclose(x[:8], 0) and RF.largest_step(x) == 0
    assert RF.largest_step(np.full((9, 3), np.nan)) == float("inf")


def test_limits_on_pose_shifts_refuse():
    src = Path(RF.__file__).read_text(encoding="utf-8")
    assert "single > cfg.max_pose_mm" in src and "step > cfg.max_step_mm" in src
    assert SN.LEVELS["nominal"].bayer                                    # the sensor these tests are about
