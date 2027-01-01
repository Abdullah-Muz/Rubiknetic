"""D47 step 18 (DEVELOPMENT; UNSCORED): SYNTHETIC images for the stage S1 fit. A numpy ray caster of a solved, stickered cube held
between two plain finger boxes and a palm box. Not a simulator image: no MuJoCo, no mesh, no cast shadow. Pass results on these
images show only that the code works on its own assumptions (STEP18_PROTOCOL.md section 6).
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

import sensor_noise as SN
from rubiknetic.perception.camera import Camera, look_at
from rubiknetic.perception.cube_model import CubeDesign
from rubiknetic.perception.edge_pose import exp_so3, move_camera
from rubiknetic.perception.facelets import SLOTS

DESIGN = CubeDesign(pitch=0.019, gap=5e-5, sticker_half=0.0065, sticker_t=0.0002)
COLOURS = {"U": (1.0, 1.0, 1.0), "R": (0.8, 0.05, 0.05), "F": (0.0, 0.6, 0.15), "D": (1.0, 0.85, 0.0),
           "L": (1.0, 0.45, 0.0), "B": (0.0, 0.25, 0.8)}
T0 = np.array([0.5, 0.0, 0.3])
W, H = 640, 480
# nominal grasp: gripper z = world +x = cube +z, gripper y (pad normal) = world +y = cube +x
RG0 = np.array([[0.0, 0, 1], [0, 1, 0], [-1, 0, 0]])
R_CUBE0 = np.array([[0.0, 0, 1], [1, 0, 0], [0, 1, 0]])
R_GT0, T_GT0 = RG0.T @ R_CUBE0, np.array([0.0, 0.0, 0.1715])
RIG = [(0.24, -0.45, 0.6), (0.5, 0.58, 0.145), (0.65, 0.26, 0.82), (-0.002, -0.29, 0.145)]
# occluders in the nominal cube frame, fixed to the gripper: (low corner, high corner)
S = 0.0287
FINGERS = [((S, -0.010, -0.075), (S + 0.012, 0.010, 0.0015)), ((-S - 0.012, -0.010, -0.075), (-S, 0.010, 0.0015)),
           ((-0.05, -0.035, -0.120), (0.05, 0.035, -0.075))]


def random_rotation(rng, deg: float) -> np.ndarray:
    ax = rng.normal(size=3)
    return exp_so3(ax / np.linalg.norm(ax) * np.radians(deg))


def true_rig(rng) -> list[Camera]:
    out = []
    for i, p in enumerate(RIG):
        c = look_at(f"cam{i}", np.array(p) + rng.uniform(-0.03, 0.03, 3), T0 + rng.uniform(-0.01, 0.01, 3), W, H, 45.0)
        c = move_camera(c, np.r_[0, 0, np.radians(rng.uniform(-3, 3)), 0, 0, 0, rng.uniform(-0.03, 0.03)])
        out.append(replace(c, cx=W / 2 + rng.uniform(-5, 5), cy=H / 2 + rng.uniform(-5, 5)))
    return out


def gripper_poses(rng, n: int = 20, move: float = 0.06, tilt: float = 25.0) -> list[tuple]:
    """Gripper poses whose nominal cube centre lies within +-``move`` of T0 on every axis, tilted up to ``tilt`` deg."""
    out = []
    for _ in range(n):
        dR = random_rotation(rng, tilt * rng.uniform(0.3, 1.0))
        Rg = dR @ RG0
        out.append((Rg, T0 + rng.uniform(-move, move, 3) - Rg @ T_GT0))
    return out


def _box(o, d, lo, hi):
    """Entry distance (inf: missed) of rays o + s d into an axis-aligned box, and the entry axis."""
    with np.errstate(divide="ignore", invalid="ignore"):
        a, b = (np.asarray(lo) - o) / d, (np.asarray(hi) - o) / d
    n, f = np.minimum(a, b), np.maximum(a, b)
    k = n.argmax(-1)
    s = n.max(-1)
    return np.where((s <= f.min(-1)) & (s > 0), s, np.inf), k


def cast(cam: Camera, R, t, Rgc, tgc, light, cover=None, cube: bool = True, ss: int = 3, size=None,
         shade: bool = True, fingers: bool = True, gain: float = 1.0) -> np.ndarray:
    """uint8 image. ``R, t``: true cube pose; ``Rgc, tgc``: pose of the occluder frame (the nominal cube place in the gripper);
    ``cover``: extra covered box in cube coordinates (failure case F1); ``size``: (H, W) of a cut-out whose camera is given; ``gain``:
    exposure."""
    H, W = size or (globals()["H"], globals()["W"])
    R, t, Rgc, tgc = (np.asarray(x, float) for x in (R, t, Rgc, tgc))
    img = np.full((H, W, 3), 0.62) + 0.12 * (np.arange(H)[:, None, None] / H)
    c, z = cam.project(t[None])
    r = int(np.ceil(0.056 * cam.f / z[0])) + 6
    u0, v0 = max(int(c[0, 0]) - r, 0), max(int(c[0, 1]) - r, 0)
    u1, v1 = min(int(c[0, 0]) + r, W), min(int(c[0, 1]) + r, H)
    if not cube or u1 <= u0 or v1 <= v0:
        return np.rint(img * 255).astype(np.uint8)
    uu, vv = np.meshgrid(u0 + (np.arange((u1 - u0) * ss) + 0.5) / ss, v0 + (np.arange((v1 - v0) * ss) + 0.5) / ss)
    dirs = cam.forward + ((uu - cam.cx) / cam.f)[..., None] * cam.right - ((vv - cam.cy) / cam.f)[..., None] * cam.up
    sub = np.repeat(np.repeat(img[v0:v1, u0:u1], ss, 0), ss, 1)
    h = DESIGN.pitch + (DESIGN.pitch - DESIGN.gap) / 2 + DESIGN.sticker_t
    d, o = dirs @ R, (cam.pos - t) @ R
    s, k = _box(o, d, [-h] * 3, [h] * 3)
    depth = s.copy()
    hit = np.isfinite(s)
    sub[hit] = 0.05
    p = o + np.where(hit, s, 0)[..., None] * d
    cen, nor, _, _ = DESIGN.facelet_frames()
    for i, (f, _) in enumerate(SLOTS):
        a = int(np.argmax(np.abs(nor[i])))
        j = [x for x in range(3) if x != a]
        m = hit & (k == a) & (np.sign(p[..., a]) == np.sign(nor[i, a]))
        m &= (np.abs(p[..., j] - cen[i, j]) <= DESIGN.sticker_half).all(-1)
        sub[m] = np.array(COLOURS[f]) * (0.5 + 0.42 * max(0.0, float((R @ nor[i]) @ light)) if shade else 0.9)
    dg, og = dirs @ Rgc, (cam.pos - tgc) @ Rgc
    for lo, hi in FINGERS if fingers else ():
        s, kb = _box(og, dg, lo, hi)
        m = s < depth
        sub[m] = (0.30 + 0.05 * kb[m])[:, None]
        depth = np.where(m, s, depth)
    if cover is not None:
        s, _ = _box(o, d, *cover)
        sub[s < depth] = 0.45
    img[v0:v1, u0:u1] = sub.reshape(v1 - v0, ss, u1 - u0, ss, 3).mean((1, 3))
    return np.rint(np.clip(gain * img, 0, 1) * 255).astype(np.uint8)


def s1_set(seed: int, case: str = "ok", level: str = "nominal", n_pose: int = 20, ss: int = 3) -> dict:
    """One synthetic S1 run: {"input": images [pose][camera], recorded gripper poses, start pose of the cube in the gripper;
    "truth": cameras, cube in gripper}. ``case``: ok or F1-F10 of the protocol; a leading W (added after the tuning runs, not in the
    protocol) means a wide target set: 40 poses (WW: 80), +-120 mm, tilts up to 35 deg."""
    wide, case = case.count("W"), case.lstrip("W") or "ok"
    rng = np.random.default_rng([47, seed, 18, 0])
    cams = true_rig(rng)
    n = 6 if case == "F4" else 40 * wide if wide else n_pose
    move, tilt = {"F5": (0.06, 2.0), "F7": (0.003, 25.0)}.get(case, (0.12, 35.0) if wide else (0.06, 25.0))
    grippers = gripper_poses(rng, n, move, tilt)
    if case == "F6":
        grippers = [grippers[0]] * n
    w = random_rotation(rng, float(rng.uniform(0.5, 2.0)))
    Rgt, tgt = w @ R_GT0, T_GT0 + rng.uniform(-1.5e-3, 1.5e-3, 3)
    slip = rng.normal(size=3)
    slip *= 0.002 / np.linalg.norm(slip)
    light = rng.normal(size=3) * [0.6, 0.6, 0.3] + [0, 0, 1.0]
    light /= np.linalg.norm(light)
    cover = ((-0.035, -0.035, -0.035), (0.035, 0.0, 0.035)) if case == "F1" else None      # the half y < 0 of the cube
    cfg = None if level == "none" else SN.LEVELS[level]
    maps = [None if cfg is None else SN.pattern_maps(cfg, (H, W, 3), np.random.default_rng([47, seed, 18, 1, i]))
            for i in range(4)]
    images = []
    for k, (Rg, tg) in enumerate(grippers):
        tt = tgt + (slip if case == "F8" and k >= n // 2 else 0)
        R, t = Rg @ Rgt, Rg @ tt + tg
        row = []
        for i, c in enumerate(cams):
            im = cast(c, R, t, Rg @ R_GT0, Rg @ T_GT0 + tg, light, cover, cube=not (case == "F9" and i == 2), ss=ss)
            if cfg is not None:
                im = SN.apply(im, cfg, np.random.default_rng([47, seed, 18, 2, k, i]), maps[i])
            row.append(im)
        images.append(row)
    rec = list(grippers)
    if case == "F10":
        for k in range(0, 10, 2):
            v = rng.normal(size=3)
            rec[k] = (rec[k][0], rec[k][1] + 0.005 * v / np.linalg.norm(v))
    start = {"F2": exp_so3([np.pi / 2, 0, 0]) @ R_GT0, "F3": random_rotation(rng, 15.0) @ R_GT0}.get(case, R_GT0)
    return {"input": {"images": images, "grippers": rec, "R_gt0": start, "t_gt0": T_GT0.copy()},
            "truth": {"cams": cams, "R_gt": Rgt, "t_gt": tgt}}
