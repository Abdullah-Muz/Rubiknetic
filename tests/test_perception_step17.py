"""D47 step 17 (DEVELOPMENT, UNSCORED): cube pose from sticker edges, cameras from images, stage S1 point fit.
Synthetic geometry only (a small numpy ray caster); no render, no MuJoCo, no saved image. Isolation tests included."""
from __future__ import annotations

import ast
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from rubiknetic.perception import edge_pose as EP
from rubiknetic.perception.camera import look_at
from rubiknetic.perception.cube_model import CubeDesign, place
from rubiknetic.perception.facelets import SLOTS

ROOT = Path(__file__).resolve().parents[1]
D47 = ROOT / "experiments" / "D47_g5_perception"
DESIGN = CubeDesign(pitch=0.019, gap=5e-5, sticker_half=0.0065, sticker_t=0.0002)
COL = {"U": (1, 1, 1), "R": (.8, .05, .05), "F": (0, .6, .15), "D": (1, .85, 0), "L": (1, .45, 0), "B": (0, .25, .8)}
T0 = np.array([0.5, 0.0, 0.3])
SIZE = (480, 640)


def cast(cam, R, t, letters, cover=None, ss=4) -> np.ndarray:
    """Ray-cast image of the stickered cube on a light background (ss x ss samples per pixel; uint8)."""
    H, W = SIZE
    c, _ = cam.project(np.asarray(t)[None])
    r = 60
    u0, v0 = int(c[0, 0]) - r, int(c[0, 1]) - r
    g = (np.arange(2 * r * ss) + 0.5) / ss
    uu, vv = np.meshgrid(u0 + g, v0 + g)
    dirs = (cam.forward + ((uu - cam.cx) / cam.f)[..., None] * cam.right - ((vv - cam.cy) / cam.f)[..., None] * cam.up)
    d, o = dirs @ R, (cam.pos - t) @ R                                  # cube frame
    h = DESIGN.pitch + (DESIGN.pitch - DESIGN.gap) / 2 + DESIGN.sticker_t      # the stickers' outer surface
    img = np.full(d.shape, 0.8)
    depth = np.full(d.shape[:2], np.inf)
    cen, nor, _, _ = DESIGN.facelet_frames()
    for k in range(3):
        for sg in (-1, 1):
            if sg * o[k] <= h:
                continue
            lam = (sg * h - o[k]) / d[..., k]
            p = o + lam[..., None] * d
            j = [i for i in range(3) if i != k]
            hit = (np.abs(p[..., j]) <= h).all(-1) & (lam > 0) & (lam < depth)
            depth = np.where(hit, lam, depth)
            img[hit] = 0.05
            for i in np.flatnonzero(nor[:, k] == sg):
                m = hit & (np.abs(p[..., j] - cen[i, j]) <= DESIGN.sticker_half).all(-1)
                img[m] = COL[letters[i]]
    out = np.full((H, W, 3), 0.8)
    out[v0:v0 + 2 * r, u0:u0 + 2 * r] = img.reshape(2 * r, ss, 2 * r, ss, 3).mean((1, 3))
    if cover:
        out[cover] = 0.5
    return np.rint(out * 255).astype(np.uint8)


def _rig():
    pos = [(0.24, -0.45, 0.6), (0.5, 0.58, 0.145), (0.65, 0.26, 0.82), (0.05, -0.29, 0.14)]
    return [look_at(f"cam{i}", p, T0, SIZE[1], SIZE[0], 45.0) for i, p in enumerate(pos)]


def _letters(seed):
    s = [f for f, _ in SLOTS]
    L = list(np.random.default_rng([47, 17, seed]).permutation(s))
    for i in range(54):                                                  # face centres keep their own colour
        if np.count_nonzero(SLOTS[i][1]) == 1:
            L[i] = SLOTS[i][0]
    return L


def test_pose_recovers_a_known_offset_with_an_occluder():
    cams, letters = _rig(), _letters(0)
    dt, w = np.array([1.2, -0.9, 1.4]) * 1e-3, np.radians([1.0, -1.2, 0.6])
    R, t = EP.exp_so3(w), T0 + dt
    ims = [cast(c, R, t, letters) for c in cams]
    c0, _ = cams[0].project(T0[None])
    ims[0][int(c0[0, 1]) - 40:int(c0[0, 1]) + 40, int(c0[0, 0]) - 40:int(c0[0, 0]) - 8] = 128     # a grey part
    f = EP.fit_pose(ims, cams, DESIGN, np.eye(3), T0)
    assert f.ok and EP.displacement(DESIGN, f.R, f.t, R, t) < 0.15e-3
    assert EP.displacement(DESIGN, np.eye(3), T0, R, t) > 2e-3


def test_pose_has_no_bias_at_zero_offset():
    cams, letters = _rig(), _letters(1)
    f = EP.fit_pose([cast(c, np.eye(3), T0, letters) for c in cams], cams, DESIGN, np.eye(3), T0)
    assert f.ok and EP.displacement(DESIGN, f.R, f.t, np.eye(3), T0) < 0.1e-3


def test_no_cube_gives_no_pose():
    cams = _rig()
    f = EP.fit_pose([np.full((*SIZE, 3), 200, np.uint8)] * 4, cams, DESIGN, np.eye(3), T0)
    assert not f.ok


def test_jacobians_match_finite_differences():
    cam = _rig()[0]
    X = place(DESIGN, np.eye(3), T0)[0][:6]
    n = np.tile([[0.6, 0.8]], (6, 1))
    J = EP._cam_jac(cam, X, n)
    for k in range(7):
        d = np.zeros(7); d[k] = 1e-6
        num = ((EP.move_camera(cam, d).project(X)[0] - EP.move_camera(cam, -d).project(X)[0]) * n).sum(1) / 2e-6
        assert np.allclose(J[:, k], num, rtol=1e-4, atol=1e-2)


def test_coarse_camera_and_joint_fit_from_images_only():
    """Start values come from the images; the joint fit then places the cube correctly although one target place cannot
    fix every camera parameter."""
    true = _rig()[:2]
    rng = np.random.default_rng([47, 17, 99])
    from rubiknetic.perception.edge_pose import exp_so3
    Rs = [np.eye(3), np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]]), np.diag([-1., 1, -1]),
          np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])]
    scenes, truth = [], []
    for i in range(8):
        dt, w = (rng.uniform(-1, 1, 3) * 1e-3, np.radians(rng.uniform(-.8, .8, 3))) if i % 2 else (np.zeros(3),) * 2
        R, t = exp_so3(w) @ Rs[i % 4], T0 + dt
        L = _letters(i)
        scenes.append({"images": [cast(c, R, t, L, ss=3) for c in true], "R": Rs[i % 4], "t": T0})
        truth.append((R, t))
    cams = []
    for ci in range(2):
        blobs = EP.sticker_blobs([s["images"][ci] for s in scenes])
        hyp = EP.coarse_camera(f"cam{ci}", blobs, np.eye(3), T0, DESIGN, 600.0, 640, 480)
        assert hyp, "no start value"
        cams.append(hyp[0][1])
    cams, _ = EP.resolve_symmetry(cams, scenes, DESIGN, COL)
    for ci, c in enumerate(cams):
        a, b = c.pos - T0, true[ci].pos - T0                             # viewing direction; aim and shift are confounded
        assert np.degrees(np.arccos(a @ b / np.linalg.norm(a) / np.linalg.norm(b))) < 8
    out = EP.fit_cameras(scenes, cams, DESIGN)
    assert out["rms_px"] < 0.3
    f = EP.fit_pose(scenes[1]["images"], out["cams"], DESIGN, scenes[1]["R"], T0)
    assert f.ok and EP.displacement(DESIGN, f.R, f.t, *truth[1]) < 0.7e-3


def _rig_points(noise, seed=0, n_pose=20, n_cam=4):
    rng = np.random.default_rng([47, 17, 5, seed])
    cams = _rig()[:n_cam]
    pts = place(DESIGN, np.eye(3), np.zeros(3))[0]
    nor = place(DESIGN, np.eye(3), np.zeros(3))[1]
    Rgt, tgt = EP.exp_so3(np.radians([1.0, -1.5, 0.7])), np.array([0.001, -0.0012, 0.171])
    gr, obs = [], []
    for k in range(n_pose):
        Rg = EP.exp_so3(np.radians(rng.uniform(-25, 25, 3)))
        tg = T0 + rng.uniform(-0.06, 0.06, 3) - Rg @ np.array([0, 0, 0.17])
        gr.append((Rg, tg))
        for i, c in enumerate(cams):
            X = (pts @ Rgt.T + tgt) @ Rg.T + tg
            N = nor @ Rgt.T @ Rg.T
            v = np.flatnonzero((N * (c.pos - X)).sum(1) / np.linalg.norm(c.pos - X, axis=1) > 0.25)
            obs.append({"cam": i, "pose": k, "idx": v, "uv": c.project(X[v])[0] + rng.normal(0, noise, (len(v), 2))})
    start = [replace(EP.move_camera(c, np.r_[np.radians([2, -2, 1]), 0.01, -0.01, 0.02, 0.05]), cx=c.cx, cy=c.cy)
             for c in cams]
    return cams, pts, gr, obs, start, Rgt, tgt


def test_stage_s1_fit_recovers_cameras_and_the_unknown_target_position():
    cams, pts, gr, obs, start, Rgt, tgt = _rig_points(0.1)
    out = EP.fit_rig_points(obs, start, pts, gr, np.eye(3), np.array([0, 0, 0.17]))
    assert out["rms_px"] < 0.12
    assert np.linalg.norm(out["t_target"] - tgt) < 0.2e-3
    for a, b in zip(out["cams"], cams):
        assert np.linalg.norm(a.pos - b.pos) < 1e-3
        assert np.degrees(np.arccos(np.clip(a.forward @ b.forward, -1, 1))) < 0.25
        assert abs(a.f / b.f - 1) < 0.005


def test_one_target_place_cannot_fix_the_cameras():
    """The reason why the saved images are not enough for stage S1: without motion the covariance blows up."""
    def spread(move):
        err = []
        for s in range(4):
            cams, pts, gr, obs, start, _, _ = _rig_points(0.1, seed=s)
            if not move:
                X0 = [gr[0]] * len(gr)
                obs = [dict(o, uv=cams[o["cam"]].project((pts[o["idx"]] @ EP.exp_so3(np.radians([1.0, -1.5, 0.7])).T
                            + np.array([0.001, -0.0012, 0.171])) @ gr[0][0].T + gr[0][1])[0]
                            + np.random.default_rng([s, o["cam"], o["pose"]]).normal(0, 0.1, (len(o["idx"]), 2)))
                       for o in obs if o["pose"] >= 0]
                gr = X0
            out = EP.fit_rig_points(obs, start, pts, gr, np.eye(3), np.array([0, 0, 0.17]))
            err += [np.linalg.norm(a.pos - b.pos) for a, b in zip(out["cams"], cams)]
        return float(np.median(err))
    assert spread(False) > 5 * spread(True)


# ---------------------------------------------------------------------------------------------------- isolation
FORBIDDEN = ("free_camera", "free_camera_params", "look_at", "load_calibration", "mujoco", "calibration.json", "labels",
             "FIXED", "LOOKAT", "fovy", "render_probe", "robot_fk")


def _names(src: str) -> set[str]:
    out = set()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.alias):
            out |= set(n.name.split("."))
        elif isinstance(n, ast.arg):
            out.add(n.arg)
    return out


def test_module_names_no_simulator_camera_definition():
    src = (ROOT / "src/rubiknetic/perception/edge_pose.py").read_text(encoding="utf-8")
    assert not _names(src) & set(FORBIDDEN)
    assert _names(src + "\nfrom rubiknetic.perception.camera import free_camera\n") & set(FORBIDDEN)     # planted name


def test_estimation_process_cannot_open_labels_or_the_calibration_file():
    code = (f"import sys; sys.path.insert(0, {str(D47)!r}); import step17_estimate as S; S.install_guard()\n"
            "import pathlib\n"
            "for f in ('calibration.json', 'out/step9_labels.json', 'step9_manifest.json'):\n"
            f"    try: open(pathlib.Path({str(D47)!r}) / f).read(); print('OPENED', f)\n"
            "    except PermissionError: print('blocked')\n"
            "try:\n    import mujoco; print('IMPORTED')\nexcept ImportError: print('blocked')\n")
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd=ROOT,
                       env={"PYTHONPATH": str(ROOT / "src"), "OMP_NUM_THREADS": "1"})
    assert r.stdout.split() == ["blocked"] * 4, r.stdout + r.stderr


def test_nothing_in_the_package_imports_the_new_module():
    for p in (ROOT / "src/rubiknetic").rglob("*.py"):
        if p.name != "edge_pose.py":
            assert "edge_pose" not in p.read_text(encoding="utf-8"), p


@pytest.mark.parametrize("bad", ["rig_az60_el-30", "az270"])
def test_loader_hides_camera_names(bad):
    src = (D47 / "step17_estimate.py").read_text(encoding="utf-8")
    assert bad not in src
