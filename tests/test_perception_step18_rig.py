"""D47 step 18 (DEVELOPMENT, UNSCORED): the stage S1 edge fit. Synthetic geometry and ray-cast images only; no MuJoCo.
The full rigs are run by experiments/D47_g5_perception/step18_s1_run.py (minutes); here are the parts and the refusals."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "D47_g5_perception"))
import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402

from rubiknetic.perception import edge_pose as EP  # noqa: E402

BLANK = np.full((SY.H, SY.W, 3), 160, np.uint8)


def test_face_centre_survives_missing_stickers_and_refuses_a_missing_row():
    g = np.array([(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)], float)
    p = np.array([200.0, 150.0]) + g @ np.array([[11.0, 3.0], [-4.0, 9.0]])
    keep = np.ones(9, bool)
    keep[[3, 4]] = False
    assert np.allclose(RF.face_centre(p[keep]), [200, 150], atol=1e-6)
    assert RF.face_centre(p[3:]) is None                                 # one row missing: the centre is not known
    assert RF.face_centre(p[:4]) is None


def test_colour_regions_find_the_right_colours():
    rng = np.random.default_rng([47, 18, 40])
    cam = SY.true_rig(rng)[0]
    im = SY.cast(cam, SY.R_CUBE0, SY.T0, SY.R_CUBE0, SY.T0, np.array([0, 0, 1.0]))
    reg = RF.colour_regions(im, SY.COLOURS)
    assert "U" not in reg and sum(len(b) for b in reg.values()) >= 9
    cen, nor, _, _ = EP.place(SY.DESIGN, SY.R_CUBE0, SY.T0)
    vis = np.flatnonzero((nor * (cam.pos - cen)).sum(1) > 0)
    dist = []
    for n, b in reg.items():
        for q in b:
            d = np.linalg.norm(cam.project(cen[vis])[0] - q[:2], axis=1)
            dist.append(d.min())
            assert RF.FACE[vis[d.argmin()]] == n
    assert np.mean(np.array(dist) < 1.5) > 0.7 and max(dist) < 7         # partly covered stickers have a shifted centre


def test_edge_jacobian_with_target_and_principal_point():
    """The normal equations point to the truth: from a start that is off in every unknown the fit returns to it."""
    d = SY.s1_set(3, level="none", n_pose=8, ss=2)
    ims = [[im.astype(np.float32) / 255 for im in row] for row in d["input"]["images"]]
    tr = d["truth"]
    w = np.r_[np.radians([0.05, -0.05, 0.05]), 2e-4, -2e-4, 3e-4, 1e-3]
    f = RF.fit_rig_edges(ims, [EP.move_camera(c, w) for c in tr["cams"]], d["input"]["grippers"], SY.DESIGN,
                         EP.exp_so3(np.radians([0.3, -0.2, 0.2])) @ tr["R_gt"], tr["t_gt"] + 3e-4, RF.RigConfig(sweeps=8))
    assert f["rms_px"] < 0.3 and np.linalg.norm(f["t_gt"] - tr["t_gt"]) < 4e-4


@pytest.mark.parametrize("n,move,tilt,word", [(6, 0.06, 25, "poses"), (20, 0.06, 2, "tilts"), (20, 0.003, 25, "close together")])
def test_too_little_motion_is_refused(n, move, tilt, word):
    g = SY.gripper_poses(np.random.default_rng(1), n, move, tilt)
    r = RF.calibrate({"images": [[BLANK] * 4] * n, "grippers": g, "R_gt0": SY.R_GT0, "t_gt0": SY.T_GT0}, SY.DESIGN, SY.COLOURS)
    assert r["status"] == "NOT_CALIBRATED" and r["cams"] is None and any(word in w for w in r["reasons"])


def test_gripper_that_stands_still_is_refused():
    g = SY.gripper_poses(np.random.default_rng(1), 1) * 20
    r = RF.calibrate({"images": [[BLANK] * 4] * 20, "grippers": g, "R_gt0": SY.R_GT0, "t_gt0": SY.T_GT0}, SY.DESIGN, SY.COLOURS)
    assert r["status"] == "NOT_CALIBRATED" and r["cams"] is None and len(r["reasons"]) == 2


def test_no_cube_and_missing_gripper_pose_are_refused():
    g = SY.gripper_poses(np.random.default_rng(1), 20)
    inp = {"images": [[BLANK] * 4] * 20, "grippers": g, "R_gt0": SY.R_GT0, "t_gt0": SY.T_GT0}
    r = RF.calibrate(inp, SY.DESIGN, SY.COLOURS)
    assert r["status"] == "NOT_CALIBRATED" and r["cams"] is None and "no start value" in r["reasons"][0]
    r = RF.calibrate({**inp, "grippers": g[:-1]}, SY.DESIGN, SY.COLOURS)
    assert r["status"] == "NOT_CALIBRATED" and r["cams"] is None


def test_rejected_cameras_are_not_handed_out():
    """Every return of ``calibrate`` other than the last one goes through ``refuse``, which hands out no camera."""
    import ast
    fn = next(n for n in ast.parse(Path(RF.__file__).read_text(encoding="utf-8")).body if getattr(n, "name", "") == "calibrate")
    rets = [ast.unparse(n.value) for n in ast.walk(fn) if isinstance(n, ast.Return)]
    assert sum("'CALIBRATED'" in r for r in rets) == 1
    assert all(r.startswith("refuse(") or "'CALIBRATED'" in r or "'cams': None" in r for r in rets)
