"""D47 step 22 (DEVELOPMENT; UNSCORED): checker d5 for the camera calibration S1 (STEP22_D5_PROTOCOL.md, version 2). Finder and fit are those of step 18/19, unchanged. ``judge`` takes d3's
finished joint fit of the 80 poses, drops d3's camera-by-camera uncertainty as a reason, and adds: quarters of every camera, the first poses shown again at the end, uncertainty at the cube, the plate for the
arms, and the size of the cube as a coarse alarm. Works on pictures and on the distance stand-ins of step 21. numpy only; imports no scoring and no label."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np

import step18_rig_fit as RF
from rubiknetic.perception import edge_pose as EP
from rubiknetic.perception.camera import Camera
from rubiknetic.perception.cube_model import CubeDesign

RADII_MM = (0, 60, 120)
DIRS = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] + [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
DIRS /= np.linalg.norm(DIRS, axis=1)[:, None]
PLACES = np.concatenate([np.zeros((1, 3)), *[1e-3 * r * DIRS for r in RADII_MM[1:]]])          # 29 places: the middle and 14 directions at 60 and 120 mm
REPEAT = 8
D3_ONLY = ("camera uncertainty above", "uncertainty at the cube")          # d3's reasons that d5 replaces


@dataclass(frozen=True)
class D5:
    quarter_px: float = 0.20
    repeat_px: float = 0.55                                               # 0.25 and 0.45 were tried on tuning rigs: undisturbed ones reach 0.52
    cube_mm: float = 0.15                                                 # two s.d.
    plate_pct: float = 0.04
    plate_mm: float = 0.3
    size_pct: float = 0.5
    stamp_mm: float = 0.10                                                # two s.d. of the difference between two places; refuses nothing


def key(e: dict, Rc, tc, design: CubeDesign) -> np.ndarray:
    """Number of the sticker edge of every point (facelet, axis, side)."""
    q = (e["X"] - tc) @ Rc - design.facelet_frames()[0][e["facelet"]]
    j = np.abs(q).argmax(1)
    return e["facelet"] * 6 + 2 * j + (q[np.arange(len(q)), j] > 0)


def one_picture(im, cam, Rg, tg, Rgt, tgt, design, ecfg, rng_px):
    """(edges, distances, found) of one picture at the fitted rig, or None."""
    im = RF.as_crop(im)
    e = EP.edge_points(im.camera(cam), design, Rg @ Rgt, Rg @ tgt + tg, ecfg)
    if e is None:
        return None
    d, ok = im.measure(e, rng_px, ecfg, ((e["X"] - tg) @ Rg - tgt) @ Rgt)
    return e, d, ok


# ------------------------------------------------------------------------------------------------- a camera that moves
def robust_shift(n: np.ndarray, d: np.ndarray, cut: float = 0.4) -> np.ndarray:
    """Common shift (px) of edges with outward normals ``n`` and distances ``d``; looks beyond the cut, because a moved camera lies there."""
    best = None
    for u in [np.zeros(2)] + [m * np.array([np.cos(t), np.sin(t)]) for m in (0.8, 1.6) for t in np.arange(8) * np.pi / 4]:
        for c in (3 * cut, 2 * cut, cut, cut, cut, cut):
            w = EP._tukey(d - n @ u, c)
            u = np.linalg.solve(n.T @ (w[:, None] * n) + 1e-6 * np.eye(2), n.T @ (w * d))
        s = EP._tukey(d - n @ u, cut).sum()
        if best is None or s > best[0]:
            best = (s, u)
    return best[1]


def quarters(images, cams, grippers, Rgt, tgt, design, ecfg, parts: int = 4) -> list[float]:
    """Per camera: largest difference (px) between the common shifts of its pictures in two quarters of the list; 99 if a quarter has too few edges."""
    rows = [[[] for _ in range(parts)] for _ in cams]
    for k, (Rg, tg) in enumerate(grippers):
        for i, c in enumerate(cams):
            x = one_picture(images[k][i], c, Rg, tg, Rgt, tgt, design, ecfg, 2.5)
            if x is not None:
                rows[i][k * parts // len(images)].append(np.c_[x[0]["n"][x[2]], x[1][x[2]]])
    out = []
    for a in rows:
        a = [np.concatenate(r) if r else np.zeros((0, 3)) for r in a]
        if min(map(len, a)) < 20:
            out.append(99.0)
            continue
        u = [robust_shift(r[:, :2], r[:, 2]) for r in a]
        out.append(max(float(np.linalg.norm(p - q)) for p, q in combinations(u, 2)))
    return out


def again(images, cams, grippers, late_images, late_grippers, Rgt, tgt, design, ecfg, middle, R_ref) -> list[float]:
    """Per camera: by how much (px) its movement between the first poses and the same poses shown again at the end would shift a corner of a cube within 120 mm. The movement (turn and
    shift, six values) is fitted to the differences of the same sticker edges. 99: too few edges, or less than half of them agree with one movement."""
    out = []
    X = np.concatenate([EP.cube_corners(design, R_ref, middle + p) for p in PLACES])
    for i, c in enumerate(cams):
        N, D, J = [], [], []
        for a, (Ra, ta), b, (Rb, tb) in zip(images, grippers, late_images, late_grippers):
            p, q = one_picture(a[i], c, Ra, ta, Rgt, tgt, design, ecfg, 2.5), one_picture(b[i], c, Rb, tb, Rgt, tgt, design, ecfg, 2.5)
            if p is None or q is None:
                continue
            kp, kq = key(p[0], Ra @ Rgt, Ra @ tgt + ta, design)[p[2]], key(q[0], Rb @ Rgt, Rb @ tgt + tb, design)[q[2]]
            _, x, y = np.intersect1d(kp, kq, return_indices=True)
            N.append(p[0]["n"][p[2]][x])
            D.append(q[1][q[2]][y] - p[1][p[2]][x])
            J.append(EP._cam_jac(c, p[0]["X"][p[2]][x], N[-1])[:, :6])
        n, d = (np.concatenate(v) if v else np.zeros((0, 2)) for v in (N, D))
        if len(d) < 30:
            out.append(99.0)
            continue
        J = np.concatenate(J)
        prior = np.diag(1 / np.array([0.01] * 3 + [0.005] * 3) ** 2) * 0.2 ** 2                       # 0.6 degrees and 5 mm; only for what the pictures leave open
        w = EP._tukey(d - n @ robust_shift(n, d, 0.5), 0.8)
        for _ in range(8):
            x = np.linalg.solve(J.T @ (w[:, None] * J) + prior, J.T @ (w * d))
            w = EP._tukey(d - J @ x, 0.5)
        if (w > 0.05).mean() < 0.5:
            out.append(99.0)
            continue
        s = np.stack([EP._cam_jac(c, X, np.repeat(E, len(X), 0))[:, :6] @ x for E in (RF.E1, RF.E2)], 1)
        out.append(float(np.linalg.norm(s, axis=1).max()))
    return out


# ------------------------------------------------------------------------------------------------- uncertainty at the cube, size of the cube
def pulls(images, cams, grippers, Rgt, tgt, design, ecfg):
    """Per pose the normal equations of the last pass of the fit, with five more unknowns: size of the cube (relative) and one outward shift of all edges per camera (px)."""
    D = 47
    Hk, gk = np.zeros((len(grippers), D, D)), np.zeros((len(grippers), D))
    for k, (Rg, tg) in enumerate(grippers):
        for i, c in enumerate(cams):
            x = one_picture(images[k][i], c, Rg, tg, Rgt, tgt, design, ecfg, ecfg.ranges_px[-1])
            if x is None or x[2].sum() < 8:
                continue
            e, d, ok = x
            X, n, d = e["X"][ok], e["n"][ok], d[ok]
            w = EP._tukey(d, ecfg.tukey_px[-1])
            cc = RF.as_crop(images[k][i]).camera(c)
            J = np.zeros((len(d), D))
            J[:, 9 * i:9 * i + 7], J[:, 9 * i + 7:9 * i + 9] = EP._cam_jac(cc, X, n), n
            Jp = EP._point_jac(cc, X, n)
            J[:, 36:39], J[:, 39:42] = Jp @ Rg, np.cross((X - tg) @ Rg - tgt, Jp @ Rg)
            J[:, 42], J[:, 43 + i] = (Jp * (X - (Rg @ tgt + tg))).sum(1), 1.0
            Hk[k] += J.T @ (w[:, None] * J)
            gk[k] += J.T @ (w * d)
    return Hk, gk


def size_pct(Hk, gk, resp) -> float:
    """Size of the cube against the lengths of the arm, one step from the finished fit (%)."""
    r = np.sqrt(np.r_[np.repeat(resp, 9), np.full(7, np.mean(resp)), resp])
    H, g = Hk.sum(0) * r[:, None] * r[None], gk.sum(0)
    s = 1 / np.sqrt(np.maximum(np.diag(H), 1e-9))
    return 100 * float((s * (np.linalg.pinv(H * s[:, None] * s[None], rcond=1e-12, hermitian=True) @ (s * g)))[42])


def at_the_cube(Hk, gk, resp, cams, design, R_ref, middle) -> tuple[list[float], float]:
    """(two s.d. of the place of the cube at every radius, two s.d. of the difference between two places), mm; one pose left out at a time, as in ``leave_one_out_sd``."""
    Hk, gk = Hk[:, :42, :42], gk[:, :42]
    r = np.sqrt(np.r_[np.repeat(resp, 9), np.full(6, np.mean(resp))])
    Hk = Hk * r[:, None] * r[None]
    K, Hs, g = len(Hk), Hk.sum(0), gk.sum(0)
    s = 1 / np.sqrt(np.maximum(np.diag(Hs), 1e-9))
    dl = np.array([s * (np.linalg.pinv((Hs - H) * s[:, None] * s[None], rcond=1e-13, hermitian=True) @ (s * (g - b))) for H, b in zip(Hk, gk)])
    dl = (dl - dl.mean(0)) * np.sqrt((K - 1) / K)
    worst, mids = [], []
    for p in PLACES:
        c0 = middle + p
        X = EP.cube_corners(design, R_ref, c0)
        A, B = [], []
        for i, c in enumerate(cams):
            for E in (RF.E1, RF.E2):
                nn = np.repeat(E, 8, 0)
                J = EP._point_jac(c, X, nn)
                A.append(np.concatenate([J, np.cross(X - c0, J)], 1))
                b = np.zeros((8, 36))
                b[:, 9 * i:9 * i + 7], b[:, 9 * i + 7:9 * i + 9] = EP._cam_jac(c, X, nn), nn
                B.append(b)
        x = -np.linalg.lstsq(np.concatenate(A), np.concatenate(B) @ dl[:, :36].T, rcond=None)[0]
        disp = x[:3].T[:, None] + np.cross(x[3:].T[:, None], (X - c0)[None])
        worst.append(2e3 * float(np.sqrt((disp ** 2).sum((0, 2))).max()))
        mids.append(x[:3].T)
    m = len(DIRS)
    two = max(2e3 * float(np.sqrt(((a - b) ** 2).sum())) for a, b in combinations(mids, 2))
    return [worst[0], max(worst[1:1 + m]), max(worst[1 + m:])], two


# ------------------------------------------------------------------------------------------------- the plate for the arms
def plate(marks: np.ndarray, told: np.ndarray) -> dict:
    """``marks``: (4, 3) measured places of the marks on the plate; ``told``: (4, touches, 3) places that the arm reports. One common factor from the six distances, and the largest rest."""
    t = told.mean(1)
    a, b = (np.array([np.linalg.norm(v[i] - v[j]) for i, j in combinations(range(4), 2)]) for v in (marks, t))
    f = float(a @ b / (a @ a))
    return {"factor_pct": 100 * (f - 1), "rest_mm": 1e3 * float(np.abs(b - f * a).max()), "largest_mm": 1e3 * float(np.abs(b - a).max())}


# ------------------------------------------------------------------------------------------------- the verdict
def judge(inp: dict, late: dict, d3: dict, design: CubeDesign, ecfg, arm: dict | None, cfg: D5 = D5()) -> dict:
    """``d3``: result of ``RF.calibrate`` on the 80 poses of ``inp``. ``late``: images and grippers of the first poses shown again. ``arm``: result of ``plate``, the text "exact in the
    simulation", or None (not measured)."""
    why = [x for x in d3["reasons"] if not x.startswith(D3_ONLY)]
    g, out = d3["diagnostics"], {}
    if arm is None:
        why.append("arms not measured")
    elif isinstance(arm, dict):
        out["plate"] = {k: round(v, 4) for k, v in arm.items()}
        if abs(arm["factor_pct"]) > cfg.plate_pct or arm["largest_mm"] > cfg.plate_mm:
            why.append(f"arm lengths wrong by {arm['factor_pct']:+.3f} %, largest distance {arm['largest_mm']:.2f} mm")
    out["arms"] = "measured" if isinstance(arm, dict) else "not measured, exact in the simulation" if arm else "not measured"
    cams = d3["cams"] or [Camera.from_dict(c) for c in g.get("rejected_cams", [])]
    if cams:
        Rgt, tgt, resp = np.array(g["target"]["R"]), np.array(g["target"]["t"]), np.array(g["response"])
        im, gr = inp["images"], inp["grippers"]
        middle, R_ref = np.mean([R @ tgt + t for R, t in gr], 0), gr[0][0] @ Rgt
        Hk, gk = pulls(im, cams, gr, Rgt, tgt, design, ecfg)
        sd, two = at_the_cube(Hk, gk, resp, cams, design, R_ref, middle)
        q = quarters(im, cams, gr, Rgt, tgt, design, ecfg)
        a = again(im, cams, gr, late["images"], late["grippers"], Rgt, tgt, design, ecfg, middle, R_ref)
        z = size_pct(Hk, gk, resp)
        out.update(quarters_px=np.round(q, 3).tolist(), again_px=np.round(a, 3).tolist(), two_sd_cube_mm=np.round(sd, 4).tolist(), two_sd_between_places_mm=round(two, 4), size_pct=round(z, 4),
                   stamp_slip_across_places=bool(two <= cfg.stamp_mm), middle=middle.tolist(), valid_radius_mm=RADII_MM[-1])
        # written so that a value that is no number refuses
        if not max(q) <= cfg.quarter_px:
            why.append(f"camera {int(np.argmax(q))} moved between quarters ({max(q):.2f} px)")
        if not max(a) <= cfg.repeat_px:
            why.append(f"camera {int(np.argmax(a))} moved between the first poses and their repeat ({max(a):.2f} px)")
        if not max(sd) <= cfg.cube_mm:
            why.append(f"uncertainty at the cube {max(sd):.2f} mm")
        if not abs(z) <= cfg.size_pct:
            why.append(f"cube looks {z:+.2f} % off its size")
    elif not why:
        why.append("no fit")
    return {"status": "NOT_CALIBRATED" if why else "CALIBRATED", "reasons": why, "cams": None if why else cams, "values": out}
