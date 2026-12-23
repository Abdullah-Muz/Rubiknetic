"""D47 step 19 (DEVELOPMENT, UNSCORED): the faster synthetic pictures and the test double. Synthetic; no MuJoCo."""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "D47_g5_perception"))
import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
import step19_rigs as R  # noqa: E402


def test_fast_pictures_equal_the_step18_pictures():
    rng = np.random.default_rng(4)
    cams = SY.true_rig(rng)
    light = np.array([0.3, -0.4, 0.87])
    for i, (Rg, tg) in enumerate(SY.gripper_poses(rng, 4, 0.1, 35)):
        c, Rc, tc = cams[i], Rg @ SY.random_rotation(rng, 2.0) @ SY.R_GT0, Rg @ SY.T_GT0 + tg + 1e-3
        u = c.project(tc[None])[0][0]
        x0, y0 = (2 * int((v - R.CROP / 2) / 2) for v in u)
        cut = replace(c, cx=c.cx - x0, cy=c.cy - y0, width=R.CROP, height=R.CROP)
        a = SY.cast(cut, Rc, tc, Rg @ SY.R_GT0, Rg @ SY.T_GT0 + tg, light, size=(R.CROP, R.CROP)).astype(int)
        b = np.rint(R.fast_cast(cut, Rc, tc, Rg @ SY.R_GT0, Rg @ SY.T_GT0 + tg, light, 3, True, True) * 255).astype(int)
        r = int(0.056 * c.f / c.project(tc[None])[1][0]) + 2               # step 18 draws nothing outside this window
        m = R.CROP // 2
        inner = np.abs(a - b)[m - r:m + r, m - r:m + r]
        assert (inner > 6).mean() < 2e-3


def test_exact_distances_vanish_at_the_truth():
    d = R.rig(0, exact=0.0, n=2)
    i, t = d["input"], d["truth"]
    _, g, info, rms = RF._edge_blocks(i["images"], t["cams"], i["grippers"], t["R_gt"], t["t_gt"], SY.DESIGN, R.scaled_edges(), 1.5, 0.7)
    assert rms < 1e-6 and np.abs(g).max() < 1e-3 and info[..., 1].sum() > 500


def test_a_cut_out_gives_the_same_distances_as_the_full_picture():
    rng = np.random.default_rng(5)
    c = SY.true_rig(rng)[0]
    im = SY.cast(c, SY.R_CUBE0, SY.T0, SY.R_CUBE0, SY.T0, np.array([0, 0, 1.0]))
    u = c.project(SY.T0[None])[0][0].astype(int) // 2 * 2 - 88
    crop = RF.Crop(im[u[1]:u[1] + 176, u[0]:u[0] + 176], int(u[0]), int(u[1]))
    out = []
    for x in (RF.Crop(im), crop):
        e = EP_points(x, c)
        out.append(x.measure(e, 4.0, R.scaled_edges(), None))
    assert (out[0][1] == out[1][1]).all() and np.allclose(out[0][0][out[0][1]], out[1][0][out[1][1]], atol=1e-3)


def EP_points(x, c):
    from rubiknetic.perception import edge_pose as EP
    return EP.edge_points(x.camera(c), SY.DESIGN, SY.R_CUBE0, SY.T0, R.scaled_edges())
