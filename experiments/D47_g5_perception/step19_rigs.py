"""D47 step 19 (DEVELOPMENT; UNSCORED; SYNTHETIC images only): the new R1 set (40 poses, +-120 mm, tilts to 35 deg, one exposure of
0.4, nominal sensor) as pictures cut out around the cube, with switches that take one possible cause of error away at a time, and with
disturbances that make a rig bad."""
from __future__ import annotations

import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataclasses import replace  # noqa: E402

import numpy as np  # noqa: E402

import sensor_noise as SN  # noqa: E402
import step17_score as S17  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

CROP = 176
GAIN = 0.4


class Exact(RF.Crop):
    """Test double: exact edge distances plus independent noise per sticker edge, no picture."""

    def __init__(self, im, x0, y0, cam, R, t, key, sigma: float):
        super().__init__(im, x0, y0)
        self.cam, self.R, self.t, self.sigma = cam, R, t, sigma
        self.noise = np.random.default_rng(key).normal(size=(54, 4))

    def measure(self, e, rng_px, cfg, points):
        uv = self.camera(self.cam).project(points @ self.R.T + self.t)[0]
        c = points - SY.DESIGN.facelet_frames()[0][e["facelet"]]
        side = np.abs(c).argmax(1) * 0 + (np.sign(c[np.arange(len(c)), np.abs(c).argmax(1)]) > 0) + 2 * (
            np.abs(c).argmax(1) == np.array([[j for j in range(3) if j != a][1] for a in np.abs(SY.DESIGN.facelet_frames()[1]).argmax(1)])[e["facelet"]])
        d = ((uv - e["uv"]) * e["n"]).sum(1) + self.sigma * self.noise[e["facelet"], side]
        return d, np.abs(d) <= rng_px


def _tables():
    """[axis][side][i][j] -> facelet index, for the 3 x 3 stickers of every face."""
    cen, nor, _, _ = SY.DESIGN.facelet_frames()
    out = np.zeros((3, 2, 3, 3), int)
    for f in range(54):
        a = int(np.abs(nor[f]).argmax())
        j = [x for x in range(3) if x != a]
        ij = np.round(cen[f, j] / SY.DESIGN.pitch).astype(int) + 1
        out[a, int(nor[f, a] > 0), ij[0], ij[1]] = f
    return out


TABLE = _tables()
ALBEDO = np.array([SY.COLOURS[f] for f in RF.FACE], np.float32)


def _hit(o, d, lo, hi):
    """Entry distance (inf: missed) and entry axis of the rays o + s d, d = (dx, dy, dz) arrays, into a box."""
    near, far, axis = None, None, None
    with np.errstate(divide="ignore", invalid="ignore"):
        for a in range(3):
            i = 1 / d[a]
            u, v = (lo[a] - o[a]) * i, (hi[a] - o[a]) * i
            n, f = np.minimum(u, v), np.maximum(u, v)
            if near is None:
                near, far, axis = n, f, np.zeros(n.shape, np.int8)
            else:
                m = n > near
                axis[m] = a
                near, far = np.maximum(near, n), np.minimum(far, f)
    near[(near > far) | (near <= 0)] = np.inf
    return near, axis


def fast_cast(cam, R, t, Rgc, tgc, light, ss: int, shade: bool, fingers: bool) -> np.ndarray:
    """The picture of ``step18_synth.cast`` for a cut-out camera, computed faster (compared in the tests)."""
    H, W = cam.height, cam.width
    D = SY.DESIGN
    uu = (((np.arange(W * ss) + 0.5) / ss - cam.cx) / cam.f).astype(np.float32)
    vv = (((np.arange(H * ss) + 0.5) / ss - cam.cy) / cam.f).astype(np.float32)
    h = D.pitch + (D.pitch - D.gap) / 2 + D.sticker_t

    def rays(Q, c):
        f, r, u = (np.float32(x @ Q) for x in (cam.forward, cam.right, cam.up))
        return np.float32((cam.pos - c) @ Q), [f[a] + uu[None] * r[a] - vv[:, None] * u[a] for a in range(3)]
    o, d = rays(R, t)
    depth, k = _hit(o, d, [-h] * 3, [h] * 3)
    img = np.repeat((0.62 + 0.12 * (np.arange(H) / H)), ss)[:, None, None] * np.ones((1, W * ss, 3), np.float32)
    y, x = np.nonzero(np.isfinite(depth))
    ax, s, rows = k[y, x], depth[y, x], np.arange(len(y))
    p = np.stack([o[a] + s * d[a][y, x] for a in range(3)], 1)
    J = np.array([[1, 2], [0, 2], [0, 1]])[ax]
    q = p[rows[:, None], J]
    ij = np.clip(np.round(q / D.pitch), -1, 1).astype(int)
    e = np.abs(q - ij * D.pitch) <= D.sticker_half
    f = TABLE[ax, (p[rows, ax] > 0).astype(int), ij[:, 0] + 1, ij[:, 1] + 1]
    lit = 0.5 + 0.42 * np.maximum(0.0, (D.facelet_frames()[1] @ R.T) @ light) if shade else np.full(54, 0.9)
    img[y, x] = np.where((e[:, 0] & e[:, 1])[:, None], ALBEDO[f] * lit[f][:, None], 0.05)
    if fingers:
        o, d = rays(Rgc, tgc)
        for lo, hi in SY.FINGERS:
            s, kb = _hit(o, d, lo, hi)
            m = s < depth
            img[m] = (0.30 + 0.05 * kb[m])[:, None]
            depth = np.minimum(depth, s)
    return img.reshape(H, ss, W, ss, 3).mean((1, 3))


def rig(seed: int, kind: str = "ok", level: str = "nominal", ss: int = 3, shade: bool = True, fingers: bool = True, sensor: dict | None = None,
        exact: float | None = None, n: int = 40, crop=RF.Crop) -> dict:
    """``kind``: ok, slip, poses or narrow (STEP19 section 5)."""
    rng = np.random.default_rng([47, seed, 19, 0])
    cams = SY.true_rig(rng)
    move, tilt = 0.12, 35.0
    if kind == "narrow":
        n, move, tilt = 20, float(rng.uniform(0.03, 0.06)), float(rng.uniform(15, 25))
    grip = SY.gripper_poses(rng, n, move, tilt)
    Rgt, tgt = SY.random_rotation(rng, float(rng.uniform(0.5, 2.0))) @ SY.R_GT0, SY.T_GT0 + rng.uniform(-1.5e-3, 1.5e-3, 3)
    light = rng.normal(size=3) * [0.6, 0.6, 0.3] + [0, 0, 1.0]
    light /= np.linalg.norm(light)
    rec, slip_at, slip, note = list(grip), n, np.zeros(3), ""
    v = lambda mm: (lambda x: x * mm * 1e-3 / np.linalg.norm(x))(rng.normal(size=3))  # noqa: E731
    if kind == "slip":
        slip_at, mm = int(rng.integers(4, n - 3)), float(rng.uniform(0.5, 2.0))
        slip, note = v(mm), f"slip {mm:.2f} mm at pose {slip_at}"
    if kind == "poses":
        w, mm = rng.choice(n, int(rng.integers(5, 21)), replace=False), float(rng.uniform(1, 5))
        for k in w:
            rec[k] = (rec[k][0], rec[k][1] + v(mm))
        note = f"{len(w)} poses {mm:.2f} mm wrong"
    cfg = None if level == "none" else SN.LEVELS[level]
    if cfg is not None and sensor:
        cfg = replace(cfg, **sensor)
    maps = [None if cfg is None else SN.pattern_maps(cfg, (SY.H, SY.W, 3), np.random.default_rng([47, seed, 19, 1, i])) for i in range(4)]
    images = []
    for k, (Rg, tg) in enumerate(grip):
        R, t = Rg @ Rgt, Rg @ (tgt + (slip if k >= slip_at else 0)) + tg
        row = []
        for i, c in enumerate(cams):
            u = c.project(t[None])[0][0]
            x0, y0 = (2 * int(np.clip(round((u[j] - CROP / 2) / 2), 0, (S - CROP) // 2)) for j, S in ((0, SY.W), (1, SY.H)))
            if exact is not None:
                row.append(Exact(np.zeros((CROP, CROP, 3), np.uint8), x0, y0, c, R, t, [47, seed, 19, 2, k, i], exact))
                continue
            im = fast_cast(replace(c, cx=c.cx - x0, cy=c.cy - y0, width=CROP, height=CROP), R, t, Rg @ SY.R_GT0, Rg @ SY.T_GT0 + tg, light, ss, shade,
                           fingers)
            im = np.rint(np.clip(GAIN * im, 0, 1) * 255).astype(np.uint8)
            if cfg is not None:
                m = {q: (w[y0:y0 + CROP, x0:x0 + CROP] if getattr(w, "ndim", 0) >= 2 else w) for q, w in maps[i].items()} if isinstance(
                    maps[i], dict) else tuple(w[y0:y0 + CROP, x0:x0 + CROP] for w in maps[i])
                im = SN.apply(im, cfg, np.random.default_rng([47, seed, 19, 3, k, i]), m)
            row.append(crop(im, x0, y0))
        images.append(row)
    return {"input": {"images": images, "grippers": rec, "R_gt0": SY.R_GT0, "t_gt0": SY.T_GT0.copy(), "size": (SY.W, SY.H)},
            "truth": {"cams": cams, "R_gt": Rgt, "t_gt": tgt}, "note": note}


def errors(cams, truth) -> dict:
    per = []
    for e, c in zip(cams, truth):
        q = S17.camera_errors(e, c)
        per.append([q["across_axis_deg"], abs(q["roll_deg"]), q["pos_mm"], round(float(np.hypot(e.cx - c.cx, e.cy - c.cy)), 3), abs(q["f_rel_pct"])])
    cube = [1e3 * S17.cube_shift_by_calibration(cams, truth, SY.R_CUBE0, SY.T0 + o)[0] for o in RF.CHECK_OFFSETS]
    lines = RF.RigConfig().lines
    return {"per_camera": per, "cube_mm": round(max(cube), 4), "good": bool((np.array(per) <= np.array(lines[:5])).all() and max(cube) <= lines[5])}


def scaled_edges(**kw):
    """Edge settings for the exposure of the pictures (STEP19 section 2)."""
    return EP.EdgeConfig(contrast_min=0.12 * GAIN, **kw)
