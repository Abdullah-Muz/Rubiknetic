"""Cube pose from sticker edges, and cameras from images of the cube (DEVELOPMENT, UNSCORED; D47 step 17, 2026-12-22;
protocol experiments/D47_g5_perception/STEP17_PROTOCOL.md). numpy and scipy only; nothing in the package imports this module, so
the estimator's behaviour is unchanged.

Inputs are images, the cube's design sizes and the COMMANDED cube pose. The simulator's own camera definition is never
an input: cameras are either results of ``fit_cameras`` / ``coarse_camera`` here, or hypotheses made from them.

Edge measurement (``edge_points`` / ``measure``): each sticker is a bright patch on a black border. Points are placed
along its four projected edges (corners left out). Along the outward image normal the brightness of one colour channel
(the sticker's brightest) is sampled; the edge is where it crosses half way between the level inside the sticker and the
level on the border. The signed distance from the projected edge to that crossing is one residual. Points are dropped when
the contrast is too low, the border is not dark, or no crossing lies in the search range (covered or saturated edges).

Pose (``fit_pose``): Gauss-Newton on all residuals of all cameras with a Tukey weight, search range shrinking; the
unknowns are a world translation and a small world rotation about the cube centre.

Cameras (``fit_cameras``): the same residuals for many scenes; unknowns per camera (rotation, position, log focal length)
and per scene (six pose corrections with a weak prior around the commanded pose), alternating linearisations of one joint
least-squares problem.

General target fit (``fit_rig_points``): cameras + the unknown target-in-gripper transform from point observations of a
target moved by a gripper whose poses are known from joint angles (stage S1 of the G5 draft; tested on synthetic geometry
only, no such images exist yet).
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from scipy.ndimage import center_of_mass, find_objects, label, maximum_filter

from .camera import Camera
from .cube_model import CubeDesign, place


@dataclass(frozen=True)
class EdgeConfig:
    cos_min: float = 0.25           # faces seen at a flatter angle are not used
    per_edge: int = 5               # points per sticker edge
    span: float = 0.7               # part of the edge covered (corners left out)
    min_width_px: float = 3.0       # sticker thinner than this across the edge -> edge not used
    border_px: float = 1.2          # the border must be at least this wide in the image across the edge
    step_px: float = 0.25           # sampling along the normal
    contrast_min: float = 0.12      # inside level minus border level
    border_ratio: float = 0.6       # border level must be below this x inside level
    ranges_px: tuple = (4.0, 2.5, 1.5, 1.5)    # search half-range of the successive iterations
    tukey_px: tuple = (4.0, 2.0, 1.0, 0.7)     # Tukey cut-off of the successive iterations
    min_points: int = 40
    prior_mm: float = 1.5           # calibration only: prior s.d. of a scene's pose correction
    prior_deg: float = 1.5
    sigma_px: float = 0.15          # assumed s.d. of one residual (weights the prior)


# ------------------------------------------------------------------------------------------------------- small helpers
def exp_so3(w) -> np.ndarray:
    w = np.asarray(w, float)
    a = float(np.linalg.norm(w))
    K = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
    if a < 1e-12:
        return np.eye(3) + K
    return np.eye(3) + np.sin(a) / a * K + (1 - np.cos(a)) / a ** 2 * K @ K


def move_camera(c: Camera, d: np.ndarray) -> Camera:
    """Camera changed by d = (rotation about right / up / forward [rad], translation in camera axes [m], log f)."""
    B = np.stack([c.right, c.up, c.forward], 1)
    B2 = B @ exp_so3(d[:3])
    return replace(c, right=B2[:, 0], up=B2[:, 1], forward=B2[:, 2], pos=c.pos + B @ np.asarray(d[3:6]),
                   f=float(c.f * np.exp(d[6])))


def cube_corners(design: CubeDesign, R, t) -> np.ndarray:
    h = 1.5 * design.pitch
    s = np.array([(x, y, z) for x in (-h, h) for y in (-h, h) for z in (-h, h)])
    return s @ np.asarray(R, float).T + np.asarray(t, float)


def displacement(design: CubeDesign, Ra, ta, Rb, tb) -> float:
    """Largest distance (m) of any of the cube's 8 corners between two poses."""
    return float(np.linalg.norm(cube_corners(design, Ra, ta) - cube_corners(design, Rb, tb), axis=1).max())


def _bilinear(img: np.ndarray, uv: np.ndarray) -> np.ndarray:
    """img (H, W, 3) float at pixel coordinates uv (..., 2) (pixel centres at integer + 0.5), clamped to the image."""
    H, W = img.shape[:2]
    x = np.clip(uv[..., 0] - 0.5, 0, W - 1.001)
    y = np.clip(uv[..., 1] - 0.5, 0, H - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    return ((img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx) * (1 - fy)
            + (img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx) * fy)


# -------------------------------------------------------------------------------------------------- edge measurement
def edge_points(cam: Camera, design: CubeDesign, R, t, cfg: EdgeConfig) -> dict | None:
    """World points on the edges of the stickers facing the camera, their image positions, image normals (outward) and
    the widths of sticker and border across each edge (px)."""
    cen, nor, a1, a2 = place(design, R, t)
    ray = cam.pos - cen
    ok = (nor * ray).sum(1) / np.linalg.norm(ray, axis=1) >= cfg.cos_min
    if not ok.any():
        return None
    s = design.sticker_half
    border = (design.pitch - design.gap) / 2 - s
    lam = np.linspace(-cfg.span, cfg.span, cfg.per_edge) * s
    X, O, T, F = [], [], [], []
    for i in np.flatnonzero(ok):
        for n_, e_ in ((a1[i], a2[i]), (-a1[i], a2[i]), (a2[i], a1[i]), (-a2[i], a1[i])):
            X.append(cen[i] + s * n_ + lam[:, None] * e_)
            O.append(np.repeat(n_[None], len(lam), 0))
            T.append(np.repeat(e_[None], len(lam), 0))
            F.append(np.full(len(lam), i))
    X, O, T, F = np.concatenate(X), np.concatenate(O), np.concatenate(T), np.concatenate(F)
    uv, z = cam.project(X)
    eps = 1e-4
    tan = (cam.project(X + eps * T)[0] - uv) / eps
    out = (cam.project(X + eps * O)[0] - uv) / eps                    # px per metre, outward in the sticker plane
    n = np.stack([-tan[:, 1], tan[:, 0]], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    along = (n * out).sum(1)
    n *= np.sign(along)[:, None]
    w = np.abs(along)
    H, W = cam.height, cam.width
    keep = ((z > 0) & (w * 2 * s >= cfg.min_width_px) & (w * border >= cfg.border_px)
            & (uv[:, 0] > 12) & (uv[:, 1] > 12) & (uv[:, 0] < W - 12) & (uv[:, 1] < H - 12))
    if not keep.any():
        return None
    return {"X": X[keep], "uv": uv[keep], "n": n[keep], "inside_px": (w * 2 * s)[keep], "border_px": (w * border)[keep],
            "facelet": F[keep]}


def measure(img: np.ndarray, e: dict, rng_px: float, cfg: EdgeConfig) -> tuple[np.ndarray, np.ndarray]:
    """Signed distance (px, outward positive) from each projected edge point to the image edge, and a validity mask."""
    back = np.minimum(0.45 * e["inside_px"], 3.0)
    fwd = np.minimum(e["border_px"], 3.0)
    r = float(rng_px)
    lo, hi = r + 3.0, r + 3.0
    d = np.arange(-lo, hi + 1e-9, cfg.step_px)
    prof = _bilinear(img, e["uv"][:, None] + d[None, :, None] * e["n"][:, None])            # (N, D, 3)
    N = len(d)
    idx = np.arange(N)[None]
    best_s, best_d = np.full(len(back), -np.inf), np.zeros(len(back))
    ok = np.zeros(len(back), bool)
    # candidate edge position c: level inside = mean over [c - back, c - 0.5], border = min over [c + 0.5, c + fwd]
    cs = np.cumsum(np.concatenate([np.zeros((len(back), 1, 3)), prof], 1), 1)
    for c in np.arange(-r, r + 1e-9, cfg.step_px):
        i0 = np.clip(np.ceil((c - back + lo) / cfg.step_px).astype(int), 0, N - 2)
        i1 = np.clip(int(np.floor((c - 0.5 + lo) / cfg.step_px)), 0, N - 1)
        i1 = np.maximum(i1, i0)
        j0 = int(np.clip(np.ceil((c + 0.5 + lo) / cfg.step_px), 0, N - 1))
        j1 = np.clip(np.floor((c + np.maximum(fwd * 0.6, 0.75) + lo) / cfg.step_px).astype(int), j0, N - 1)
        rows = np.arange(len(back))
        ins = (cs[rows, i1 + 1] - cs[rows, i0]) / (i1 + 1 - i0)[:, None]
        brd = (cs[rows, j1 + 1] - cs[rows, np.full(len(back), j0)]) / (j1 + 1 - j0)[:, None]
        ch = ins.argmax(1)
        a, b = ins[rows, ch], brd[rows, ch]
        contrast = a - b
        good = (contrast >= cfg.contrast_min) & (b <= cfg.border_ratio * a)
        # crossing of the half level nearest to c, by linear interpolation
        p = prof[rows, :, ch] - ((a + b) / 2)[:, None]
        sg = (p[:, :-1] >= 0) & (p[:, 1:] < 0) & (np.abs(d[None, :-1] - c) <= 0.75)
        has = sg.any(1)
        k = np.where(sg, -np.abs(d[None, :-1] - c), -np.inf).argmax(1)
        p0, p1 = p[rows, k], p[rows, k + 1]
        x = d[k] + cfg.step_px * p0 / np.where(np.abs(p0 - p1) < 1e-9, 1.0, p0 - p1)
        g = good & has & (np.abs(x) <= r)
        score = np.where(g, contrast - 0.02 * np.abs(x), -np.inf)     # equal contrasts: the nearer edge
        better = score > best_s
        best_s, best_d, ok = np.where(better, score, best_s), np.where(better, x, best_d), ok | g
    del idx
    return best_d, ok


def _tukey(r: np.ndarray, c: float) -> np.ndarray:
    u = np.clip(np.abs(r) / c, 0, 1)
    return (1 - u ** 2) ** 2


def _point_jac(cam: Camera, X: np.ndarray, n: np.ndarray) -> np.ndarray:
    """d(n . uv)/dX (N, 3) for world points X."""
    r = X - cam.pos
    z = r @ cam.forward
    x, y = r @ cam.right, r @ cam.up
    du = cam.f * (cam.right[None] / z[:, None] - (x / z ** 2)[:, None] * cam.forward[None])
    dv = -cam.f * (cam.up[None] / z[:, None] - (y / z ** 2)[:, None] * cam.forward[None])
    return n[:, :1] * du + n[:, 1:] * dv


# -------------------------------------------------------------------------------------------------------------- pose
@dataclass
class PoseFit:
    ok: bool
    R: np.ndarray
    t: np.ndarray
    n_points: int
    rms_px: float
    per_camera: list
    why: str = ""


def fit_pose(images: list[np.ndarray], cams: list[Camera], design: CubeDesign, R, t, cfg: EdgeConfig = EdgeConfig(),
             max_shift: float = 0.006, max_deg: float = 6.0) -> PoseFit:
    """Cube pose from the sticker edges of all images (uint8 or float in [0, 1]), started at the commanded pose."""
    ims = [im.astype(float) / 255.0 if im.dtype == np.uint8 else im for im in images]
    R0, t0 = np.asarray(R, float), np.asarray(t, float)
    R1, t1 = R0.copy(), t0.copy()
    n_used, rms, per = 0, float("nan"), []
    for rng_px, cut in zip(cfg.ranges_px, cfg.tukey_px):
        for _ in range(3):
            A, b, w, per = [], [], [], []
            for im, cam in zip(ims, cams):
                e = edge_points(cam, design, R1, t1, cfg)
                if e is None:
                    per.append(0)
                    continue
                d, ok = measure(im, e, rng_px, cfg)
                J = _point_jac(cam, e["X"], e["n"])[ok]
                X = e["X"][ok] - t1
                A.append(np.concatenate([J, np.cross(X, J)], 1))          # d/d(translation), d/d(rotation vector)
                b.append(d[ok])
                w.append(_tukey(d[ok], cut))
                per.append(int((np.abs(d[ok]) < cut).sum()))
            if not A:
                return PoseFit(False, R1, t1, 0, float("nan"), per, "no edges")
            A, b, w = np.concatenate(A), np.concatenate(b), np.concatenate(w)
            n_used = int((w > 0).sum())
            if n_used < cfg.min_points:
                return PoseFit(False, R1, t1, n_used, float("nan"), per, "too few edge points")
            M = A.T @ (w[:, None] * A)
            S = np.diag([1e3, 1e3, 1e3, 40.0, 40.0, 40.0])               # scale: 1 mm ~ 1 mm at 25 mm radius
            x = np.linalg.solve(S @ M @ S / 1e6 + 1e-9 * np.eye(6), S @ (A.T @ (w * b)) / 1e6)
            x = S @ x
            t1 = t1 + x[:3]
            U, _, Vt = np.linalg.svd(exp_so3(x[3:]) @ R1)
            R1 = U @ Vt
            rms = float(np.sqrt((w * b ** 2).sum() / max(w.sum(), 1e-9)))
            if np.linalg.norm(x[:3]) < 2e-6 and np.linalg.norm(x[3:]) < 1e-5:
                break
    ang = np.degrees(np.arccos(np.clip((np.trace(R1 @ R0.T) - 1) / 2, -1, 1)))
    if np.linalg.norm(t1 - t0) > max_shift or ang > max_deg:
        return PoseFit(False, R1, t1, n_used, rms, per, "left the allowed range")
    return PoseFit(True, R1, t1, n_used, rms, per)


# ----------------------------------------------------------------------------------------- cameras from many scenes
def _cam_jac(cam: Camera, X: np.ndarray, n: np.ndarray) -> np.ndarray:
    """d(n . uv)/d(camera change d of ``move_camera``) (N, 7)."""
    B = np.stack([cam.right, cam.up, cam.forward], 1)
    Jx = _point_jac(cam, X, n) @ B                                        # derivative in camera axes
    q = (X - cam.pos) @ B
    # camera rotated by exp(w): point coordinates change by -w x q; camera moved by v: by -v
    uv, _ = cam.project(X)
    ctr = np.array([cam.cx, cam.cy])
    return np.concatenate([np.cross(Jx, q), -Jx, ((uv - ctr) * n).sum(1, keepdims=True)], 1)


def fit_cameras(scenes: list[dict], cams: list[Camera], design: CubeDesign, cfg: EdgeConfig = EdgeConfig(),
                sweeps: int = 12, fix_f: bool = False) -> dict:
    """Joint fit. ``scenes``: [{"images": [H x W x 3 per camera], "R": commanded R, "t": commanded t}]. Returns the
    cameras, the scene pose corrections, residual rms, point counts and the conditioning of the camera blocks."""
    nc, ns = len(cams), len(scenes)
    cams = list(cams)
    ims = [[im.astype(float) / 255.0 if im.dtype == np.uint8 else im for im in s["images"]] for s in scenes]
    T = [(np.asarray(s["R"], float).copy(), np.asarray(s["t"], float).copy()) for s in scenes]
    corr = [np.zeros(6) for _ in scenes]                                  # accumulated (translation, rotation vector)
    P = np.array([1 / (cfg.prior_mm * 1e-3)] * 3 + [1 / np.radians(cfg.prior_deg)] * 3) * cfg.sigma_px
    sched = list(zip(cfg.ranges_px, cfg.tukey_px))
    rms, npts, H = float("nan"), 0, None
    for it in range(sweeps):
        rng_px, cut = sched[min(it // 2, len(sched) - 1)]
        D = 7 * nc + 6 * ns
        H, g = np.zeros((D, D)), np.zeros(D)
        sse, sw, npts = 0.0, 0.0, 0
        for si in range(ns):
            R1, t1 = T[si]
            js = slice(7 * nc + 6 * si, 7 * nc + 6 * si + 6)
            for ci, cam in enumerate(cams):
                e = edge_points(cam, design, R1, t1, cfg)
                if e is None:
                    continue
                d, ok = measure(ims[si][ci], e, rng_px, cfg)
                if ok.sum() < 8:
                    continue
                X, n, d = e["X"][ok], e["n"][ok], d[ok]
                w = _tukey(d, cut)
                Jp = _point_jac(cam, X, n)
                Js = np.concatenate([Jp, np.cross(X - t1, Jp)], 1)
                Jc = _cam_jac(cam, X, n)
                if fix_f:
                    Jc[:, 6] = 0
                jc = slice(7 * ci, 7 * ci + 7)
                H[jc, jc] += Jc.T @ (w[:, None] * Jc)
                H[js, js] += Js.T @ (w[:, None] * Js)
                C = Jc.T @ (w[:, None] * Js)
                H[jc, js] += C
                H[js, jc] += C.T
                g[jc] += Jc.T @ (w * d)
                g[js] += Js.T @ (w * d)
                sse += float((w * d ** 2).sum())
                sw += float(w.sum())
                npts += int((w > 0).sum())
            H[js, js] += np.diag(P ** 2)
            g[js] -= P ** 2 * corr[si]
        s = 1 / np.sqrt(np.maximum(np.diag(H), 1e-9))
        x = s * np.linalg.solve(H * s[:, None] * s[None] + 1e-7 * np.eye(D), s * g)
        lim = np.array([0.05, 0.05, 0.05, 0.03, 0.03, 0.03, 0.05])
        for ci in range(nc):
            v = x[7 * ci:7 * ci + 7]
            v = v * min(1.0, 1.0 / max(np.max(np.abs(v) / lim), 1e-12))
            cams[ci] = move_camera(cams[ci], v)
        for si in range(ns):
            v = x[7 * nc + 6 * si:7 * nc + 6 * si + 6]
            R1, t1 = T[si]
            U, _, Vt = np.linalg.svd(exp_so3(v[3:]) @ R1)
            T[si] = (U @ Vt, t1 + v[:3])
            corr[si] = corr[si] + v
        rms = float(np.sqrt(sse / max(sw, 1e-9)))
    cov = np.linalg.pinv(H) * cfg.sigma_px ** 2
    sd = [np.sqrt(np.maximum(np.diag(cov)[7 * c:7 * c + 7], 0)).tolist() for c in range(nc)]
    return {"cams": cams, "scene_poses": T, "corrections": corr, "rms_px": rms, "n_points": npts, "camera_sd": sd}


# ------------------------------------------------------------------------------------- start values from images only
def lattice_rotations() -> list[np.ndarray]:
    out = []
    for i in range(3):
        for j in range(3):
            if j != i:
                for a in (1, -1):
                    for b in (1, -1):
                        x, y = np.zeros(3), np.zeros(3)
                        x[i], y[j] = a, b
                        out.append(np.stack([x, y, np.cross(x, y)], 1))
    return out


def resolve_symmetry(cams: list[Camera], scenes: list[dict], design: CubeDesign, centre_colours: dict,
                     match: float = 0.10) -> tuple[list[Camera], dict]:
    """The sticker lattice looks the same from 24 camera positions. Chooses, for all cameras together, the upright
    combination in which (a) the face centres have their known colours under the commanded orientation and (b) stickers seen
    by two cameras in the same scene have the same hue. Uses hues only, no scramble."""
    from .facelets import CENTRE_INDICES, SLOTS
    pal = {n: np.asarray(v, float) / np.sum(v) for n, v in centre_colours.items()}
    want = np.array([pal[SLOTS[ci][0]] for ci in CENTRE_INDICES])
    cand, hue = [], []
    for c_i, c in enumerate(cams):
        t0 = np.asarray(scenes[0]["t"], float)
        ks, hs = [], []
        for S in lattice_rotations():
            k = replace(c, pos=t0 + S @ (c.pos - t0), right=S @ c.right, up=S @ c.up, forward=S @ c.forward)
            if k.up[2] < 0.1:
                continue
            h = np.full((len(scenes), 54, 3), np.nan)
            for si, s in enumerate(scenes):
                im = s["images"][c_i]
                a = im.astype(float) / 255.0 if im.dtype == np.uint8 else im
                ce, no, a1, a2 = place(design, s["R"], s["t"])
                ray = k.pos - ce
                vis = np.flatnonzero((no * ray).sum(1) / np.linalg.norm(ray, axis=1) > 0.25)
                g = np.stack([ce[vis] + 0.35 * design.sticker_half * (x * a1[vis] + y * a2[vis])
                              for x in (-1, 0, 1) for y in (-1, 0, 1)], 1)
                px = _bilinear(a, k.project(g)[0])
                m = np.median(px, 1)
                ok = (m.max(1) > 0.15) & (np.ptp(px, 1).max(1) < 0.2)
                h[si, vis[ok]] = m[ok] / m[ok].sum(1, keepdims=True)
            ks.append(k)
            hs.append(h)
        cand.append(ks)
        hue.append(hs)

    def votes(d):                                                        # +1 same hue, -1 different, 0 unseen
        x = np.linalg.norm(d, axis=-1)
        return float((x < match).sum() - (x >= match).sum())
    one = [np.array([votes(h[:, list(CENTRE_INDICES)] - want[None]) for h in hs]) for hs in hue]
    tot = one[0].reshape(-1, *[1] * (len(cams) - 1)).astype(float)
    for i in range(1, len(cams)):
        tot = tot + one[i].reshape(*[-1 if k == i else 1 for k in range(len(cams))])
    for i in range(len(cams)):
        for j in range(i + 1, len(cams)):
            P = np.array([[votes(a - b) for b in hue[j]] for a in hue[i]])
            tot = tot + P.reshape(*[P.shape[0] if k == i else P.shape[1] if k == j else 1 for k in range(len(cams))])
    best = np.unravel_index(int(tot.argmax()), tot.shape)
    top = np.sort(tot.ravel())[::-1][:2]
    return [cand[i][b] for i, b in enumerate(best)], {"votes_best_two": [float(v) for v in top]}


def rescale_focal(c: Camera, target, f: float) -> Camera:
    """The camera with focal length ``f`` moved along the line to ``target`` so that the target keeps its image size."""
    t = np.asarray(target, float)
    return replace(c, f=float(f), pos=t + (c.pos - t) * (f / c.f))


def sticker_blobs(images: list[np.ndarray], var_min: float = 0.06, rel: float = 0.62, min_px: int = 10,
                  max_px: int = 900) -> np.ndarray:
    """Centres (n, 2) of the stickers seen by one fixed camera, from images of differently scrambled cubes at about the same
    place. Only stickers change their hue from scene to scene (robot, background and black plastic are neutral or constant),
    so the spread of the chromaticity marks them; the dark borders separate them. Sensor noise averages out."""
    A = np.stack([im.astype(np.float32) / 255.0 if im.dtype == np.uint8 else im.astype(np.float32) for im in images])
    v = np.median(A.max(3), 0)
    spread = (A / np.maximum(A.sum(3, keepdims=True), 0.15)).std(0).max(2)
    m = spread > var_min
    top = maximum_filter(np.where(m, v, 0.0), size=13)
    lab, n = label(m & (v > rel * top))
    if n == 0:
        return np.zeros((0, 2))
    k = np.arange(1, n + 1)
    area = np.bincount(lab.ravel(), minlength=n + 1)[1:]
    cen = np.array(center_of_mass(lab > 0, lab, k))[:, ::-1] + 0.5
    box = find_objects(lab)
    fill = np.array([a / ((b[0].stop - b[0].start) * (b[1].stop - b[1].start)) for a, b in zip(area, box)])
    keep = (area >= min_px) & (area <= max_px) & (fill > 0.4)
    # the cube is the largest accumulation of such regions
    c0 = np.average(cen[keep], 0, np.minimum(area[keep], 100)) if keep.any() else np.zeros(2)
    return cen[keep & (np.linalg.norm(cen - c0, axis=1) < 90)]


def camera_from_angles(name: str, target, dist: float, az: float, el: float, f: float, shift, W: int, H: int) -> Camera:
    """Upright camera whose optical axis has azimuth ``az`` and elevation ``el`` (deg), aimed so that ``target`` appears
    at image centre + ``shift`` (px)."""
    a, e = np.radians(az), np.radians(el)
    fwd = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([fwd[1], -fwd[0], 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    offs = (shift[0] / f) * right - (shift[1] / f) * up
    return Camera(name, np.asarray(target, float) - dist * (fwd + offs), right, up, fwd, float(f), W / 2, H / 2, W, H)


def coarse_camera(name: str, blobs: np.ndarray, R0, t0, design: CubeDesign, f: float, W: int, H: int,
                  n_best: int = 6) -> list[tuple[float, Camera]]:
    """Camera hypotheses (score, camera), best first, whose projected sticker lattice matches the blob centres (n, 2). Lattice
    orientations of the cube map its sticker positions onto each other, so the pattern does not depend on the scene; the 24
    equivalent cameras are told apart by ``resolve_symmetry``."""
    cl = np.asarray(blobs, float)
    if len(cl) < 6:
        return []
    cen, nor, _, _ = place(design, R0, t0)
    t0, Rl = np.asarray(t0, float), np.asarray(R0, float)
    hyp = []
    for el in np.arange(-78, 79, 6.0):
        for az in np.arange(0, 90, 6.0):                                  # the lattice repeats every 90 deg
            for dist in np.geomspace(0.3, 1.2, 14):
                c = camera_from_angles(name, t0, dist, az, el, f, (0.0, 0.0), W, H)
                vis = (nor * (c.pos - cen)).sum(1) / np.linalg.norm(c.pos - cen, axis=1) >= 0.25
                p, _ = c.project(cen[vis])
                dif = (cl[None] - p[:, None]).reshape(-1, 2)
                b = np.round(dif / 4.0).astype(int)
                key = b[:, 0] * 10007 + b[:, 1]
                u, inv = np.unique(key, return_inverse=True)
                v = np.bincount(inv)
                k = int(v.argmax())
                hyp.append((v[k] / np.sqrt(len(p)), az, el, dist, *np.median(dif[inv == k], 0)))
    hyp.sort(key=lambda h: -h[0])
    out = []
    for s, az, el, dist, du, dv in hyp[:400]:
        c = camera_from_angles(name, t0, dist, az, el, f, (du, dv), W, H)
        # inliers after the shift, one blob per sticker
        vis = (nor * (c.pos - cen)).sum(1) / np.linalg.norm(c.pos - cen, axis=1) >= 0.25
        p, _ = c.project(cen[vis])
        dd = np.linalg.norm(p[:, None] - cl[None], axis=2)
        inl = float((dd.min(0) < 2.5).sum()) - 0.3 * float((dd.min(1) >= 2.5).sum()) - 0.5 * dd.min(0).clip(0, 6).mean()
        out.append((inl, c))
    out.sort(key=lambda h: -h[0])
    kept: list[tuple[float, Camera]] = []
    shape = []                                                            # viewing direction up to the lattice symmetry
    for s, c in out:
        v = np.sort(np.abs(Rl.T @ (c.pos - t0)))
        if all(np.linalg.norm(v / np.linalg.norm(v) - w / np.linalg.norm(w)) > 0.12 for w in shape):
            shape.append(v)
            kept.append((s, c))
        if len(kept) >= n_best:
            break
    return kept


# ------------------------------------------------------------- stage S1 fit: target moved by a gripper (points)
def fit_rig_points(obs: list[dict], cams: list[Camera], target_pts: np.ndarray, grippers: list[tuple], Rgt, tgt,
                   iters: int = 40, fit_pp: bool = True) -> dict:
    """Cameras and the unknown target-in-gripper transform from point observations.

    ``obs``: [{"cam": i, "pose": k, "idx": point indices, "uv": (n, 2)}]; ``grippers``: [(R, t)] of the gripper in the robot
    base frame, from joint angles; ``Rgt, tgt``: start value of the target in the gripper (unknown to a few mm / deg).
    Unknowns per camera: rotation, position, log f and (``fit_pp``) the principal point. Levenberg-Marquardt."""
    cams = list(cams)
    Rgt, tgt = np.asarray(Rgt, float).copy(), np.asarray(tgt, float).copy()
    k = 9 if fit_pp else 7
    D = k * len(cams) + 6
    E1, E2 = np.array([[1.0, 0.0]]), np.array([[0.0, 1.0]])

    def residual(cs, Rt, tt):
        out = []
        for o in obs:
            Rg, tg = grippers[o["pose"]]
            X = (target_pts[o["idx"]] @ Rt.T + tt) @ np.asarray(Rg).T + tg
            out.append((o["uv"] - cs[o["cam"]].project(X)[0]).ravel())
        return np.concatenate(out)

    def step(cs, Rt, tt, x):
        cs2 = []
        for i, c in enumerate(cs):
            c2 = move_camera(c, x[k * i:k * i + 7])
            cs2.append(replace(c2, cx=c.cx + x[k * i + 7], cy=c.cy + x[k * i + 8]) if fit_pp else c2)
        v = x[-6:]
        return cs2, exp_so3(v[3:]) @ Rt, tt + v[:3]

    r = residual(cams, Rgt, tgt)
    lam = 1e-3
    H = np.eye(D)
    for _ in range(iters):
        H, g, a = np.zeros((D, D)), np.zeros(D), 0
        for o in obs:
            Rg, tg = grippers[o["pose"]]
            P = target_pts[o["idx"]] @ Rgt.T
            X = (P + tgt) @ np.asarray(Rg).T + tg
            c = cams[o["cam"]]
            m = len(X)
            rows = []
            for E in (E1, E2):
                n = np.repeat(E, m, 0)
                Jx = _point_jac(c, X, n) @ np.asarray(Rg)
                J = np.zeros((m, D))
                i = k * o["cam"]
                J[:, i:i + 7] = _cam_jac(c, X, n)
                if fit_pp:
                    J[:, i + 7:i + 9] = E
                J[:, -6:-3] = Jx
                J[:, -3:] = np.cross(P, Jx)
                rows.append(J)
            J = np.stack(rows, 1).reshape(2 * m, D)
            e = r[a:a + 2 * m]
            a += 2 * m
            H += J.T @ J
            g += J.T @ e
        s = 1 / np.sqrt(np.maximum(np.diag(H), 1e-12))
        while True:
            x = s * np.linalg.solve(H * s[:, None] * s[None] + lam * np.eye(D), s * g)
            new = step(cams, Rgt, tgt, x)
            r2 = residual(*new)
            if r2 @ r2 <= r @ r or lam > 1e6:
                break
            lam *= 10
        done = abs(r @ r - r2 @ r2) <= 1e-12 * max(r @ r, 1e-12)
        if r2 @ r2 <= r @ r:
            cams, Rgt, tgt = new
            r = r2
        lam = max(lam / 10, 1e-9)
        if done:
            break
    return {"cams": cams, "R_target": Rgt, "t_target": tgt, "rms_px": float(np.sqrt(np.mean(r ** 2)))}
