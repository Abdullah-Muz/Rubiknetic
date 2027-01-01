"""D47 step 18 (DEVELOPMENT; UNSCORED; protocol STEP18_PROTOCOL.md): stage S1, cameras from images of a solved cube that arm A
moves. Edge version of ``edge_pose.fit_rig_points`` with a colour detector for the start values and an acceptance test.

Inputs: images, gripper poses in the robot base frame (joint angles), the nominal place of the cube in the gripper, cube sizes
and the six colours. No camera value is an input. ``calibrate`` returns cameras only with status CALIBRATED; in every other
case ``cams`` is None, the reasons are listed, and the rejected values are kept under ``diagnostics`` for reports.

It imports ``rubiknetic.perception.edge_pose`` and stays outside the package (a step-17 test forbids that import inside it).
numpy and scipy only.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
from scipy.ndimage import center_of_mass, find_objects, label, uniform_filter
from scipy.spatial.transform import Rotation

from rubiknetic.perception import edge_pose as EP
from rubiknetic.perception.camera import Camera
from rubiknetic.perception.cube_model import CubeDesign, place
from rubiknetic.perception.facelets import SLOTS

class Crop:
    """A part of a picture: pixels ``im`` whose upper left corner is pixel (x0, y0) of the full picture."""

    def __init__(self, im: np.ndarray, x0: int = 0, y0: int = 0):
        self.im, self.x0, self.y0 = im, x0, y0

    def camera(self, c: Camera) -> Camera:
        return replace(c, cx=c.cx - self.x0, cy=c.cy - self.y0, width=self.im.shape[1], height=self.im.shape[0])

    def measure(self, e: dict, rng_px: float, cfg, points) -> tuple[np.ndarray, np.ndarray]:
        """Distances of the edges from the points ``e``. ``points`` (cube frame) is for test doubles only."""
        return EP.measure(self.im.astype(np.float32) / 255.0 if self.im.dtype == np.uint8 else self.im, e, rng_px, cfg)


def as_crop(im) -> Crop:
    return im if isinstance(im, Crop) else Crop(im)


FACE = np.array([s[0] for s in SLOTS])
F_START = 600.0                                     # generic focal length (px)
E1, E2 = np.array([[1.0, 0.0]]), np.array([[0.0, 1.0]])


@dataclass(frozen=True)
class RigConfig:
    edges: EP.EdgeConfig = field(default_factory=EP.EdgeConfig)
    sweeps: int = 12
    min_poses: int = 12                             # usable poses per camera
    min_start_poses: int = 12                       # poses per camera with matched coloured stickers, start only
    min_points: int = 40                            # edge points of a usable image
    min_tilt_deg: float = 5.0                       # s.d. of the tilts about the second strongest axis
    min_move_mm: float = 10.0                       # s.d. of the target positions on the weakest axis
    max_rms_px: float = 0.5
    min_share: float = 0.25                         # explained / visible edge points, every camera
    bad_share: float = 0.5                          # an image is bad below this x the camera's median share ...
    bad_shift_px: float = 0.75                      # ... or if its edges ask for a common shift above this
    max_bad: float = 0.10                           # tolerated part of bad images
    max_target_mm: float = 5.0
    max_target_deg: float = 5.0
    n_sd: float = 3.0                               # leave-one-pose-out s.d. x n_sd must be inside the lines (protocol: 2; made
                                                    # stricter after tuning, see STEP18_RESULTS.md)
    lines: tuple = (0.25, 0.5, 1.0, 2.0, 0.5, 0.35)  # deg across, deg roll, mm, px, % focal length, mm at the cube
    response: bool = False                          # STEP19: use the measured response of the edges in the steps and in the s.d.
    max_pose_mm: float = np.inf                     # STEP19: cube of a single pose against its place in the gripper, second largest
    max_step_mm: float = np.inf                     # STEP19: largest step of that place between earlier and later poses
    # colour detector
    sat_min: float = 0.45
    val_min: float = 0.12
    chroma_max: float = 0.20
    area_px: tuple = (20, 700)


CHECK_OFFSETS = np.array([(0, 0, 0)] + [(x, y, z) for x in (-.04, .04) for y in (-.04, .04) for z in (-.04, .04)])


# ----------------------------------------------------------------------------------------------- colour detector
def colour_regions(img: np.ndarray, colours: dict, cfg: RigConfig = RigConfig()) -> dict:
    """{face letter: (n, 3) array of centre u, v and area} of compact regions of the five saturated sticker colours. White
    stickers are left out: white is also the colour of the robot."""
    a = uniform_filter(img.astype(np.float32) / 255.0, size=(3, 3, 1))
    v = a.max(2)
    m = (v > cfg.val_min) & (v - a.min(2) > cfg.sat_min * v)
    names = [n for n, c in colours.items() if max(c) - min(c) > 0.3]
    pal = np.array([np.array(colours[n]) / sum(colours[n]) for n in names], np.float32)
    lab = np.zeros(m.shape, int)
    ys, xs = np.nonzero(m)
    if len(ys):
        px = a[ys, xs]
        d = np.linalg.norm((px / px.sum(1, keepdims=True))[:, None] - pal[None], axis=2)
        lab[ys, xs] = np.where(d.min(1) < cfg.chroma_max, d.argmin(1) + 1, 0)
    out = {}
    for k, n in enumerate(names):
        reg, cnt = label(lab == k + 1)
        if cnt == 0:
            out[n] = np.zeros((0, 3))
            continue
        ids = np.arange(1, cnt + 1)
        area = np.bincount(reg.ravel(), minlength=cnt + 1)[1:]
        cen = np.array(center_of_mass(reg > 0, reg, ids))[:, ::-1] + 0.5
        box = np.array([(b[0].stop - b[0].start) * (b[1].stop - b[1].start) for b in find_objects(reg)])
        ok = (area >= cfg.area_px[0]) & (area <= cfg.area_px[1]) & (area / box > 0.45)
        out[n] = np.c_[cen[ok], area[ok]]
    return out


# ------------------------------------------------------------------------------------------------- start values
def face_centre(b: np.ndarray) -> np.ndarray | None:
    """Image centre of a face from the centres of at least five of its nine stickers: the 3 x 3 grid that explains them all.
    None if a whole row or column is missing, because the centre is then not known."""
    if len(b) < 5:
        return None
    d = (b[:, None] - b[None]).reshape(-1, 2)
    d = d[(np.linalg.norm(d, axis=1) > 3) & ((d[:, 0] > 0) | ((d[:, 0] == 0) & (d[:, 1] > 0)))]
    d = d[np.argsort(np.linalg.norm(d, axis=1))][:14]
    best = None
    for i in range(len(d)):
        for j in range(i + 1, len(d)):
            B = np.stack([d[i], d[j]], 1)
            det = B[0, 0] * B[1, 1] - B[0, 1] * B[1, 0]
            if abs(det) < 0.2 * np.linalg.norm(d[i]) * np.linalg.norm(d[j]):
                continue
            q = (b - b[0]) @ np.linalg.inv(B).T
            g = np.round(q)
            g -= g.min(0)
            if (g.max(0) != 2).any() or np.abs(q - np.round(q)).max() > 0.25 or len(np.unique(g @ [3, 1])) != len(b):
                continue
            A = np.c_[np.ones(len(b)), g - 1]
            x = np.linalg.lstsq(A, b, rcond=None)[0]
            r = float(np.abs(A @ x - b).max())
            if best is None or r < best[0]:
                best = (r, x[0])
    return best[1] if best and best[0] < 3.0 else None


def start_camera(ci: int, regions: list[dict], grippers, Rgt, tgt, design: CubeDesign, WH, thr: float = 6.0):
    """Camera start from the centres of the coloured faces (``face_centre``), or (None, why). Grid over azimuth, elevation and
    distance of an upright camera (within about 10 deg, 0.3-1.2 m; the assumption of step 17), then a robust fit."""
    cen, _, _, _ = design.facelet_frames()
    X, uv = [], []
    for k, reg in enumerate(regions):
        for n, b in reg.items():
            if len(b):
                b = b[np.linalg.norm(b[:, :2] - np.median(b[:, :2], 0), axis=1) < 60]
            q = face_centre(b[:, :2]) if len(b) <= 9 else None
            if q is None:
                continue
            Rg, tg = grippers[k]
            X.append(Rg @ (Rgt @ cen[FACE == n].mean(0) + tgt) + tg)
            uv.append(q)
    if len(X) < 6:
        return None, f"cam{ci}: only {len(X)} faces located"
    X, uv, c0 = np.array(X), np.array(uv), np.mean(X, 0)
    hyp = []
    for el in np.arange(-78, 79, 6.0):
        for az in np.arange(0, 360, 6.0):
            for dist in np.geomspace(0.3, 1.2, 8):
                c = EP.camera_from_angles(f"cam{ci}", c0, dist, az, el, F_START, (0.0, 0.0), *WH)
                r = uv - c.project(X)[0]
                sh = np.median(r, 0)
                hyp.append((float(np.minimum(np.linalg.norm(r - sh, axis=1), 40).mean()), az, el, dist, *sh))
    hyp.sort()
    cand = []
    for _, az, el, dist, du, dv in hyp[:12]:
        c = EP.camera_from_angles(f"cam{ci}", c0, dist, az, el, F_START, (du, dv), *WH)
        for it in range(40):                                             # rotation, position, focal length; weight falls off
            r = uv - c.project(X)[0]
            w = np.repeat(1 / (1 + (np.linalg.norm(r, axis=1) / max(3.0, 30.0 * 0.8 ** it)) ** 2), 2)
            J = np.stack([EP._cam_jac(c, X, np.repeat(E, len(X), 0)) for E in (E1, E2)], 1).reshape(-1, 7)
            s = 1 / np.maximum(np.linalg.norm(J, axis=0), 1e-9)
            Js = J * s
            x = s * np.linalg.solve(Js.T @ (w[:, None] * Js) + 1e-5 * np.eye(7), Js.T @ (w * r.ravel()))
            x *= min(1.0, 1.0 / max(np.max(np.abs(x) / np.array([.1, .1, .1, .05, .05, .05, .05])), 1e-9))
            c = EP.move_camera(c, x)
            if not 250 < c.f < 1500:
                c = replace(c, f=float(np.clip(c.f, 250, 1500)))
        e = np.linalg.norm(uv - c.project(X)[0], axis=1)
        if np.isfinite(e).all():
            cand.append((float(np.minimum(e, thr).mean()), int((e < thr).sum()), c))
    if not cand:
        return None, f"cam{ci}: no camera fits the faces found"
    _, n, c = min(cand, key=lambda q: q[0])
    if n < max(6, 0.6 * len(X)):
        return None, f"cam{ci}: {n} of {len(X)} faces agree with one camera"
    return c, ""


def match_stickers(regions: list[list[dict]], cams, grippers, Rgt, tgt, design: CubeDesign, gate: float) -> list[dict]:
    """Observations for ``fit_rig_points``: region centres matched to stickers of the same colour, both ways nearest."""
    obs = []
    s = design.sticker_half
    for k, (Rg, tg) in enumerate(grippers):
        ce, no, a1, a2 = place(design, Rg @ Rgt, Rg @ tgt + tg)
        for i, c in enumerate(cams):
            ray = c.pos - ce
            vis = np.flatnonzero((no * ray).sum(1) / np.linalg.norm(ray, axis=1) > 0.25)
            uv = c.project(ce)[0]
            du, dv = c.project(ce + s * a1)[0] - uv, c.project(ce + s * a2)[0] - uv
            area = 4 * np.abs(du[:, 0] * dv[:, 1] - du[:, 1] * dv[:, 0])
            idx, q = [], []
            for n, b in regions[k][i].items():
                v = vis[FACE[vis] == n]
                if not len(v) or not len(b):
                    continue
                D = np.linalg.norm(uv[v][:, None] - b[None, :, :2], axis=2)
                for a, j in enumerate(D.argmin(1)):
                    if D[a, j] < gate and D[:, j].argmin() == a and 0.7 < b[j, 2] / max(area[v[a]], 1) < 1.35:
                        idx.append(v[a])
                        q.append(b[j, :2])
            if idx:
                obs.append({"cam": i, "pose": k, "idx": np.array(idx), "uv": np.array(q)})
    return obs


# ----------------------------------------------------------------------------------------------------- edge fit
def _edge_blocks(images, cams, grippers, Rgt, tgt, design, ecfg, rng_px, cut):
    """Normal equations per pose (unknowns: 9 per camera, then target translation and rotation in the gripper), and per image
    (visible points, explained points, common shift in px)."""
    D = 9 * len(cams) + 6
    Hk, gk = np.zeros((len(grippers), D, D)), np.zeros((len(grippers), D))
    info = np.zeros((len(grippers), len(cams), 3))
    sse = sw = 0.0
    for k, (Rg, tg) in enumerate(grippers):
        for i, c in enumerate(cams):
            im = as_crop(images[k][i])
            c = im.camera(c)
            e = EP.edge_points(c, design, Rg @ Rgt, Rg @ tgt + tg, ecfg)
            if e is None:
                continue
            d, ok = im.measure(e, rng_px, ecfg, ((e["X"] - tg) @ Rg - tgt) @ Rgt)
            info[k, i, 0] = len(d)
            if ok.sum() < 8:
                continue
            X, n, d = e["X"][ok], e["n"][ok], d[ok]
            w = EP._tukey(d, cut)
            J = np.zeros((len(d), D))
            J[:, 9 * i:9 * i + 7] = EP._cam_jac(c, X, n)
            J[:, 9 * i + 7:9 * i + 9] = n
            Jg = EP._point_jac(c, X, n) @ Rg
            J[:, -6:-3] = Jg
            J[:, -3:] = np.cross((X - tg) @ Rg - tgt, Jg)
            Hk[k] += J.T @ (w[:, None] * J)
            gk[k] += J.T @ (w * d)
            sse += float((w * d ** 2).sum())
            sw += float(w.sum())
            info[k, i, 1] = (w > 0.05).sum()
            M = n.T @ (w[:, None] * n) + 1e-6 * np.eye(2)
            info[k, i, 2] = np.linalg.norm(np.linalg.solve(M, n.T @ (w * d)))
    return Hk, gk, info, float(np.sqrt(sse / max(sw, 1e-9)))


def fit_rig_edges(images, cams, grippers, design, Rgt, tgt, cfg: RigConfig) -> dict:
    """Joint Gauss-Newton fit of all cameras and the target's place in the gripper on the edge distances."""
    cams, Rgt, tgt = list(cams), np.array(Rgt, float), np.array(tgt, float)
    e = cfg.edges
    sched = list(zip(e.ranges_px, e.tukey_px))
    resp = None
    lim = np.array([.05, .05, .05, .03, .03, .03, .05, 10, 10] * len(cams) + [.003] * 3 + [.05] * 3)
    for it in range(cfg.sweeps + 1):
        rng_px, cut = sched[min(it // 2, len(sched) - 1)]
        Hk, gk, info, rms = _edge_blocks(images, cams, grippers, Rgt, tgt, design, e, rng_px, cut)
        if it == cfg.sweeps:
            break
        Hs, g = Hk.sum(0), gk.sum(0)
        s = 1 / np.sqrt(np.maximum(np.diag(Hs), 1e-9))
        x = s * np.linalg.solve(Hs * s[:, None] * s[None] + 1e-8 * np.eye(len(lim)), s * g)
        if cfg.response and rng_px == sched[-1][0]:
            if resp is None:
                resp = edge_response(images, cams, grippers, Rgt, tgt, design, cfg)[:, 0].clip(0.2, 1.0)
            x = x / np.r_[np.repeat(resp, 9), np.full(6, resp.mean())]
        x *= min(1.0, 1.0 / max(np.max(np.abs(x) / lim), 1e-12))
        for i, c in enumerate(cams):
            v = x[9 * i:9 * i + 9]
            cams[i] = replace(EP.move_camera(c, v[:7]), cx=c.cx + v[7], cy=c.cy + v[8])
        U, _, Vt = np.linalg.svd(EP.exp_so3(x[-3:]) @ Rgt)
        Rgt, tgt = U @ Vt, tgt + x[-6:-3]
    return {"cams": cams, "R_gt": Rgt, "t_gt": tgt, "rms_px": rms, "Hk": Hk, "gk": gk, "info": info, "response": resp}


def edge_response(images, cams, grippers, Rgt, tgt, design, cfg: RigConfig, h: float = 0.1) -> np.ndarray:
    """Per camera: by how much the sum of the weighted edge distances really changes when all edges are predicted ``h`` px further out,
    divided by what the fit assumes (sum of the weights). 1 = the fit's own linearisation holds. Below 1 the data hold the cameras
    less firmly than the normal equations say: points beyond the robust cut stop pulling, and the edge finder partly follows the
    prediction. Columns: weighted distance (all effects), distance alone (edge finder)."""
    rng_px, cut = cfg.edges.ranges_px[-1], cfg.edges.tukey_px[-1]
    num, den = np.zeros((len(cams), 2)), np.zeros((len(cams), 2))
    for k, (Rg, tg) in enumerate(grippers):
        for i, c0 in enumerate(cams):
            im = as_crop(images[k][i])
            e = EP.edge_points(im.camera(c0), design, Rg @ Rgt, Rg @ tgt + tg, cfg.edges)
            if e is None:
                continue
            pts = ((e["X"] - tg) @ Rg - tgt) @ Rgt
            (d0, k0), (dm, km), (dp, kp) = (im.measure({**e, "uv": e["uv"] + s * h * e["n"]}, rng_px, cfg.edges, pts) for s in (0, -1, 1))
            psi = lambda d, ok: d * EP._tukey(d, cut) * ok  # noqa: E731
            num[i, 0] += (psi(dm, km) - psi(dp, kp)).sum()
            den[i, 0] += 2 * h * (EP._tukey(d0, cut) * k0).sum()
            b = km & kp & k0
            num[i, 1] += (dm - dp)[b].sum()
            den[i, 1] += 2 * h * b.sum()
    return num / np.maximum(den, 1e-9)


def pose_shifts(fit: dict) -> np.ndarray:
    """(K, 3) mm: by how much the cube of each pose, taken alone with the fitted cameras, sits off its common place in the gripper. A cube
    that slipped, or a wrongly recorded gripper pose, shows here although the common fit hides it. NaN: too few edges fit in that pose."""
    n = 9 * len(fit["cams"])
    r = 1.0 if fit.get("response") is None else float(np.mean(fit["response"]))
    S = np.diag([1.0] * 3 + [30.0] * 3)                                   # 1 mm ~ 1/30 rad at the cube's corner
    out = []
    for H, g in zip(fit["Hk"][:, n:n + 6, n:n + 6], fit["gk"][:, n:n + 6]):
        A = S @ H @ S
        if np.linalg.eigvalsh(A)[0] < 1e-6 * max(np.trace(A), 1e-3):
            out.append(np.full(3, np.nan))
            continue
        out.append((S @ np.linalg.solve(A + 1e-6 * np.trace(A) * np.eye(6), S @ g))[:3] / r)
    return 1e3 * np.array(out)


def largest_step(x: np.ndarray, side: int = 4) -> float:
    """Largest distance between the medians of the poses before and after any point of the sequence; poses without a value left out."""
    x = x[np.isfinite(x).all(1)]
    if len(x) < 2 * side:
        return float("inf")
    return max(float(np.linalg.norm(np.median(x[:k], 0) - np.median(x[k:], 0)))
               for k in range(side, len(x) - side + 1))


def leave_one_out_sd(fit: dict, design: CubeDesign, R_ref, t_ref) -> dict:
    """s.d. from leaving out one pose at a time (linearised), per camera and for the place of the cube seen by all cameras.
    Errors that a whole pose has in common are included; an error common to all poses is not."""
    Hk, gk = fit["Hk"], fit["gk"]
    if fit.get("response") is not None:                                  # the data hold the cameras less firmly than the weights say
        r = np.sqrt(np.r_[np.repeat(fit["response"], 9), np.full(6, fit["response"].mean())])
        Hk = Hk * r[:, None] * r[None]
    K, Hs, g = len(Hk), Hk.sum(0), gk.sum(0)
    s = 1 / np.sqrt(np.maximum(np.diag(Hs), 1e-9))
    dl = []
    for k in range(K):
        A = (Hs - Hk[k]) * s[:, None] * s[None]
        dl.append(s * (np.linalg.pinv(A, rcond=1e-13, hermitian=True) @ (s * (g - gk[k]))))
    dl = np.array(dl)
    dl = (dl - dl.mean(0)) * np.sqrt((K - 1) / K)
    n = len(fit["cams"])
    per = []
    for i in range(n):
        q = np.sqrt((dl[:, 9 * i:9 * i + 9] ** 2).sum(0))
        per.append([np.degrees(np.hypot(q[0], q[1])), np.degrees(q[2]), 1e3 * np.linalg.norm(q[3:6]),
                    float(np.hypot(q[7], q[8])), 100 * q[6]])
    worst = 0.0
    for off in CHECK_OFFSETS:
        c0 = t_ref + off
        X = EP.cube_corners(design, R_ref, c0)
        A, B = [], []
        for i, c in enumerate(fit["cams"]):
            for E in (E1, E2):
                nn = np.repeat(E, 8, 0)
                J = EP._point_jac(c, X, nn)
                A.append(np.concatenate([J, np.cross(X - c0, J)], 1))
                b = np.zeros((8, 9 * n))
                b[:, 9 * i:9 * i + 7], b[:, 9 * i + 7:9 * i + 9] = EP._cam_jac(c, X, nn), nn
                B.append(b)
        x = -np.linalg.lstsq(np.concatenate(A), np.concatenate(B) @ dl[:, :9 * n].T, rcond=None)[0]     # (6, K)
        disp = x[:3].T[:, None] + np.cross(x[3:].T[:, None], (X - c0)[None])                          # (K, 8, 3)
        worst = max(worst, float(np.sqrt((disp ** 2).sum((0, 2))).max()))
    return {"per_camera": np.array(per).round(5).tolist(), "cube_mm": worst * 1e3}


# ------------------------------------------------------------------------------------------------------- driver
def motion_spread(grippers, tgt) -> tuple[float, float]:
    """(s.d. of tilts about the second strongest axis [deg], s.d. of target positions on the weakest axis [mm])."""
    R0 = grippers[0][0]
    U, _, Vt = np.linalg.svd(np.mean([Rg @ R0.T for Rg, _ in grippers], 0))
    Rm = U @ Vt @ R0
    v = np.array([Rotation.from_matrix(Rg @ Rm.T).as_rotvec() for Rg, _ in grippers])
    p = np.array([Rg @ tgt + tg for Rg, tg in grippers])
    n = np.sqrt(len(grippers))
    return (float(np.degrees(np.linalg.svd(v - v.mean(0))[1][1] / n)), float(1e3 * np.linalg.svd(p - p.mean(0))[1][2] / n))


def calibrate(inp: dict, design: CubeDesign, colours: dict, cfg: RigConfig = RigConfig()) -> dict:
    """Stage S1. ``inp``: {"images": [pose][camera] uint8, "grippers": [(R, t)], "R_gt0", "t_gt0"}."""
    images, grippers = inp["images"], [(np.asarray(R, float), np.asarray(t, float)) for R, t in inp["grippers"]]
    Rgt, tgt = np.array(inp["R_gt0"], float), np.array(inp["t_gt0"], float)
    diag: dict = {}

    def refuse(*why):
        return {"status": "NOT_CALIBRATED", "cams": None, "reasons": list(why), "diagnostics": diag}
    if len(grippers) != len(images) or not all(np.isfinite(R).all() and np.isfinite(t).all() for R, t in grippers):
        return refuse("gripper poses missing")
    if len(images) < cfg.min_poses:
        return refuse(f"{len(images)} poses, at least {cfg.min_poses} needed")
    nc = len(images[0])
    tilt, move = motion_spread(grippers, tgt)
    diag.update(tilt_sd_deg=round(tilt, 3), move_sd_mm=round(move, 3))
    why = []
    if tilt < cfg.min_tilt_deg:
        why.append(f"tilts too small ({tilt:.1f} deg)")
    if move < cfg.min_move_mm:
        why.append(f"gripper positions too close together ({move:.1f} mm)")
    if why:
        return refuse(*why)
    # start values
    WH = inp.get("size") or (images[0][0].shape[1], images[0][0].shape[0])
    regions = []
    for row in images:
        regions.append([])
        for im in map(as_crop, row):
            reg = colour_regions(im.im, colours, cfg)
            regions[-1].append({n: b + [im.x0, im.y0, 0] for n, b in reg.items()})
    cams = []
    for i in range(nc):
        c, msg = start_camera(i, [r[i] for r in regions], grippers, Rgt, tgt, design, WH)
        if c is None:
            why.append("no start value: " + msg)
        cams.append(c)
    if why:
        return refuse(*why)
    pts = design.facelet_frames()[0]
    for gate, pp in ((8.0, False), (5.0, False), (3.0, True)):
        obs = match_stickers(regions, cams, grippers, Rgt, tgt, design, gate)
        seen = np.array([len({o["pose"] for o in obs if o["cam"] == i}) for i in range(nc)])
        if (seen < cfg.min_start_poses).any():
            return refuse(f"stickers matched in too few poses per camera ({seen.tolist()})")
        p = EP.fit_rig_points(obs, cams, pts, grippers, Rgt, tgt, iters=25, fit_pp=pp)
        cams, Rgt, tgt = p["cams"], p["R_target"], p["t_target"]
    diag["point_fit_rms_px"] = round(p["rms_px"], 3)
    if not all(np.isfinite(c.pos).all() and 200 < c.f < 2000 for c in cams):
        return refuse("point fit diverged")
    # edges
    f = fit_rig_edges(images, cams, grippers, design, Rgt, tgt, cfg)
    info = f["info"]
    share = info[..., 1] / np.maximum(info[..., 0], 1)
    med = np.median(share, 0)
    bad = (share < cfg.bad_share * med) | (info[..., 2] > cfg.bad_shift_px)
    usable = ((info[..., 1] >= cfg.min_points) & ~bad).sum(0)
    t_ref = np.mean([Rg @ f["t_gt"] + tg for Rg, tg in grippers], 0)
    sd = leave_one_out_sd(f, design, grippers[0][0] @ f["R_gt"], t_ref)
    ps = pose_shifts(f)
    single, step = float(np.sort(np.nan_to_num(np.linalg.norm(ps, axis=1), nan=np.inf))[-2]), largest_step(ps)
    diag.update(pose_mm=round(min(single, 99.0), 3), step_mm=round(min(step, 99.0), 3), response=None if f["response"] is None else f["response"].round(3).tolist())
    dt = 1e3 * float(np.linalg.norm(f["t_gt"] - np.asarray(inp["t_gt0"])))
    dr = float(np.degrees(np.arccos(np.clip((np.trace(f["R_gt"] @ np.asarray(inp["R_gt0"]).T) - 1) / 2, -1, 1))))
    diag.update(rms_px=round(f["rms_px"], 4), share=med.round(3).tolist(), bad_images=int(bad.sum()), usable=usable.tolist(),
                n_points=int(info[..., 1].sum()), sd_per_camera=sd["per_camera"], sd_cube_mm=round(sd["cube_mm"], 4),
                target_from_nominal=[round(dt, 3), round(dr, 3)], rejected_cams=[c.to_dict() for c in f["cams"]],
                # for the report only (STEP20): not used by any test below
                rms_px_unrounded=float(f["rms_px"]),
                target={"R": f["R_gt"].tolist(), "t": f["t_gt"].tolist()}, pose_shift_mm=ps.round(4).tolist(), image_share=share.round(3).tolist(),
                image_shift_px=info[..., 2].round(3).tolist())
    if not f["rms_px"] <= cfg.max_rms_px:
        why.append(f"edge residual {f['rms_px']:.2f} px")
    if (med < cfg.min_share).any():
        why.append(f"too few edges explained ({med.round(2).tolist()})")
    if (usable < cfg.min_poses).any():
        why.append(f"too few usable poses per camera ({usable.tolist()})")
    if bad.mean() > cfg.max_bad:
        why.append(f"{int(bad.sum())} of {bad.size} images disagree with the rest")
    if single > cfg.max_pose_mm:
        why.append(f"cube of single poses {single:.2f} mm off its place in the gripper")
    if step > cfg.max_step_mm:
        why.append(f"cube moved in the gripper by {step:.2f} mm")
    if not (dt <= cfg.max_target_mm and dr <= cfg.max_target_deg):
        why.append(f"cube {dt:.1f} mm, {dr:.1f} deg from its nominal place in the gripper")
    if not (cfg.n_sd * np.array(sd["per_camera"]) <= np.array(cfg.lines[:5])).all():
        why.append("camera uncertainty above the S1 lines")
    if not cfg.n_sd * sd["cube_mm"] <= cfg.lines[5]:
        why.append(f"uncertainty at the cube {cfg.n_sd * sd['cube_mm']:.2f} mm")
    if why:
        return refuse(*why)
    diag.pop("rejected_cams")
    return {"status": "CALIBRATED", "cams": f["cams"], "reasons": [], "R_gt": f["R_gt"], "t_gt": f["t_gt"],
            "diagnostics": diag}
