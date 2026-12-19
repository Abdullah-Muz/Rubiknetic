"""Robot occlusion mask from the robot's own forward kinematics (UNSCORED; D47 step 6, 2026-12-19). numpy only.

Input: a list of robot parts in world coordinates (arm links, gripper, fingers, pads, stand), each either
  * a triangle mesh ``(V (n, 3), F (m, 3) int)`` (exact silhouette; the default from ``robot_fk``), or
  * an (n, 3) point array whose convex hull contains the part (coarser, more conservative).
The caller obtains them from the robot's joint encoders and its own geometry (forward kinematics of the robot
self-model; ``experiments/D47_g5_perception/robot_fk.py``), never from the cube's simulated state.

A query point at depth z (along the optical axis) is occluded when its projection lies inside the image footprint
of a mesh triangle grown by ``margin_px`` and the triangle's (perspective-correct) depth there is smaller than z by
0.5 mm; for point-set hulls the hull's nearest vertex depth is used (conservative). The margin covers small
calibration / kinematic errors. Triangles crossing the near plane are clipped to it.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .camera import Camera


def convex_hull_2d(p: np.ndarray) -> np.ndarray:
    """Convex hull of 2-D points (Andrew's monotone chain), vertices in order; (k, 2)."""
    p = np.unique(np.asarray(p, float), axis=0)
    if len(p) < 3:
        return p
    p = p[np.lexsort((p[:, 1], p[:, 0]))]

    def half(pts):
        h = []
        for q in pts:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h

    lower, upper = half(p), half(p[::-1])
    return np.array(lower[:-1] + upper[:-1])


def _in_polys(P: np.ndarray, polys: np.ndarray, margin: float) -> np.ndarray:
    """(N, t): point P[n] inside convex polygon polys[t] (ordered vertices, (t, k, 2); repeated vertices allowed) or
    within ``margin`` of its boundary (the Minkowski sum with a disc, so slivers do not grow spikes)."""
    a = polys
    e = np.roll(polys, -1, 1) - polys                       # (t, k, 2)
    n2 = (e ** 2).sum(-1)                                   # (t, k)
    c = polys.mean(1)
    sc = e[..., 0] * (c[:, None, 1] - a[..., 1]) - e[..., 1] * (c[:, None, 0] - a[..., 0])
    sgn = np.where(sc >= 0, 1.0, -1.0)
    rel = P[:, None, None, :] - a[None]                     # (N, t, k, 2)
    cross = (e[None, ..., 0] * rel[..., 1] - e[None, ..., 1] * rel[..., 0]) * sgn[None]
    area = np.abs(np.sum(a[..., 0] * np.roll(a[..., 1], -1, 1) - np.roll(a[..., 0], -1, 1) * a[..., 1], 1)) / 2
    inside = np.all((cross >= 0) | (n2[None] == 0), -1) & (area > 1e-6)[None]
    if margin > 0:
        tpar = np.clip(np.einsum("ntkd,tkd->ntk", rel, e) / np.maximum(n2, 1e-12)[None], 0.0, 1.0)
        d2 = ((rel - tpar[..., None] * e[None]) ** 2).sum(-1).min(-1)
        inside |= d2 <= margin ** 2
    return inside


def inside_convex(hull: np.ndarray, pts: np.ndarray, margin: float = 0.0) -> np.ndarray:
    """Points (..., 2) inside the convex polygon ``hull`` (ordered vertices) or within ``margin`` pixels of it.
    Degenerate hulls (< 3 points) contain only points within ``margin`` of their points."""
    pts = np.asarray(pts, float)
    if len(hull) < 3:
        if len(hull) == 0:
            return np.zeros(pts.shape[:-1], bool)
        d = np.linalg.norm(pts[..., None, :] - hull, axis=-1).min(-1)
        return d <= margin
    flat = pts.reshape(-1, 2)
    out = np.zeros(len(flat), bool)
    for k in range(0, len(flat), 20000):
        out[k:k + 20000] = _in_polys(flat[k:k + 20000], np.asarray(hull, float)[None], margin)[:, 0]
    return out.reshape(pts.shape[:-1])


@dataclass
class Footprint:
    hull: np.ndarray          # (k, 2) pixel polygon
    z_near: float             # nearest depth of the part along the optical axis
    everywhere: bool = False  # part crosses the camera plane: treated as covering the whole image


def footprints(cam: Camera, parts: list[np.ndarray], max_depth: float | None = None) -> list[Footprint]:
    """Image footprints of the robot parts in ``cam``. Parts entirely behind the camera are skipped; parts with points
    behind the camera plane cover the whole image; parts whose nearest point is beyond ``max_depth`` are skipped (they
    cannot be in front of anything nearer)."""
    out = []
    for P in parts:
        uv, z = cam.project(P)
        if np.all(z <= 0):
            continue
        zn = float(z.min())
        if max_depth is not None and zn > max_depth:
            continue
        if np.any(z <= 1e-3):
            out.append(Footprint(np.zeros((0, 2)), zn, True))
            continue
        hull = convex_hull_2d(uv)
        bu = hull[:, 0]
        bv = hull[:, 1]
        if bu.max() < -50 or bv.max() < -50 or bu.min() > cam.width + 50 or bv.min() > cam.height + 50:
            continue
        out.append(Footprint(hull, zn))
    return out


NEAR = 0.01   # m: triangles are clipped to depth >= NEAR before projection


def _clip_near(Pc: np.ndarray, near: float) -> np.ndarray:
    """Sutherland-Hodgman clip of one triangle given in camera coordinates (3, 3: right, up, depth) to depth >= near;
    returns the clipped polygon padded to 4 vertices (or an empty array)."""
    out = []
    for i in range(3):
        p, q = Pc[i], Pc[(i + 1) % 3]
        pin, qin = p[2] >= near, q[2] >= near
        if pin:
            out.append(p)
        if pin != qin:
            s = (near - p[2]) / (q[2] - p[2])
            out.append(p + s * (q - p))
    if len(out) < 3:
        return np.zeros((0, 3))
    while len(out) < 4:
        out.append(out[-1])
    return np.array(out)


DEPTH_TOL = 0.0005   # m: a robot surface must be at least this much nearer than the query point to hide it


def _tri_occluded(cam: Camera, V: np.ndarray, F: np.ndarray, uv: np.ndarray, depth: np.ndarray,
                  margin: float) -> np.ndarray:
    """Points (N, 2) with depths (N,) hidden by a triangle of the mesh (V, F): the point lies inside the triangle
    grown by ``margin`` pixels and the triangle's depth there (perspective-correct interpolation at the nearest point
    of the triangle) is smaller than the point's depth by DEPTH_TOL. Triangles crossing the near plane are clipped
    there first and use the near-plane depth (conservative)."""
    res = np.zeros(len(uv), bool)
    if len(uv) == 0 or len(F) == 0:
        return res
    tuv, tz = cam.project(V)
    zt = tz[F]                                              # (T, 3)
    zn = zt.min(1)
    keep = (zt.max(1) > NEAR) & (zn < float(depth.max()))
    cross = keep & (zn < NEAR)
    ok = keep & ~cross
    polys = [np.concatenate([tuv[F[ok]], tuv[F[ok]][:, -1:]], 1)]   # (t, 4, 2), last vertex repeated
    zv = [np.concatenate([zt[ok], zt[ok][:, -1:]], 1)]
    if cross.any():
        rel = V - cam.pos
        Pc = np.stack([rel @ cam.right, rel @ cam.up, rel @ cam.forward], -1)
        cl = [_clip_near(Pc[f], NEAR) for f in F[cross]]
        cl = np.array([c for c in cl if len(c)])
        if len(cl):
            u = cam.cx + cam.f * cl[..., 0] / cl[..., 2]
            v = cam.cy - cam.f * cl[..., 1] / cl[..., 2]
            polys.append(np.stack([u, v], -1))
            zv.append(np.full((len(cl), 4), NEAR))
    T = np.concatenate(polys)
    Z = np.concatenate(zv)
    lo, hi = uv.min(0) - margin, uv.max(0) + margin
    sel = (T[..., 0].max(1) >= lo[0]) & (T[..., 0].min(1) <= hi[0]) & (T[..., 1].max(1) >= lo[1]) & (
        T[..., 1].min(1) <= hi[1]) & (Z.min(1) < float(depth.max()) - DEPTH_TOL)
    T, Z = T[sel], Z[sel]
    chunk = max(8, int(600_000 // len(uv)))                 # bounds the (N, t, 4, 2) work arrays
    for k in range(0, len(T), chunk):
        Tc, Zc = T[k:k + chunk], Z[k:k + chunk]
        inside = _in_polys(uv, Tc, margin)                  # (N, t)
        if not inside.any():
            continue
        # perspective-correct depth of the triangle (first three vertices) at the point's nearest triangle point
        x0, y0 = Tc[:, 0, 0], Tc[:, 0, 1]
        e1, e2 = Tc[:, 1] - Tc[:, 0], Tc[:, 2] - Tc[:, 0]
        den = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
        den = np.where(np.abs(den) < 1e-9, 1e-9, den)
        px, py = uv[:, 0:1] - x0[None], uv[:, 1:2] - y0[None]
        l1 = np.clip((px * e2[None, :, 1] - py * e2[None, :, 0]) / den[None], 0.0, 1.0)
        l2 = np.clip((e1[None, :, 0] * py - e1[None, :, 1] * px) / den[None], 0.0, 1.0)
        ssum = l1 + l2
        over = ssum > 1
        ssum = np.maximum(ssum, 1e-12)
        l1 = np.where(over, l1 / ssum, l1)
        l2 = np.where(over, l2 / ssum, l2)
        l0 = 1.0 - l1 - l2
        zp = 1.0 / (l0 / Zc[None, :, 0] + l1 / Zc[None, :, 1] + l2 / Zc[None, :, 2])
        res |= np.any(inside & (zp < depth[:, None] - DEPTH_TOL), 1)
    return res


def occluded(cam: Camera, parts: list | None, points: np.ndarray, depth: np.ndarray,
             margin_px: float = 3.0, fps: list[Footprint] | None = None) -> np.ndarray:
    """Boolean (...) for world points (..., 3) with the depth (...) at which each must be visible: True where a robot
    part (mesh triangle or point-set hull), grown by ``margin_px``, covers the point's projection and is nearer than
    ``depth``."""
    points = np.asarray(points, float)
    depth = np.asarray(depth, float)
    uv, _ = cam.project(points)
    res = np.zeros(points.shape[:-1], bool)
    if parts and fps is None:
        meshes = [p for p in parts if isinstance(p, tuple)]
        if meshes:
            flat_uv, flat_d = uv.reshape(-1, 2), depth.reshape(-1)
            r = np.zeros(len(flat_uv), bool)
            for V, F in meshes:
                r |= _tri_occluded(cam, np.asarray(V, float), np.asarray(F, int), flat_uv, flat_d, margin_px)
            res |= r.reshape(res.shape)
        parts = [p for p in parts if not isinstance(p, tuple)]
    if fps is None:
        fps = footprints(cam, parts or [], max_depth=float(np.max(depth)) if depth.size else None)
    for fp in fps:
        front = fp.z_near < depth
        if not front.any():
            continue
        if fp.everywhere:
            res |= front
        else:
            res |= front & inside_convex(fp.hull, uv, margin_px)
    return res


def mask_image(cam: Camera, parts: list, margin_px: float = 3.0, box=None) -> np.ndarray:
    """(H, W) boolean image of every robot footprint (no depth test; pixels in ``box`` = (u0, v0, u1, v1) only):
    for overlays and reports."""
    u0, v0, u1, v1 = box or (0, 0, cam.width, cam.height)
    vv, uu = np.mgrid[v0:v1, u0:u1]
    P = np.stack([uu + 0.5, vv + 0.5], -1).reshape(-1, 2)
    far = np.full(len(P), np.inf)
    hit = np.zeros(len(P), bool)
    for p in parts:
        if isinstance(p, tuple):
            hit |= _tri_occluded(cam, np.asarray(p[0], float), np.asarray(p[1], int), P, far, margin_px)
        else:
            for fp in footprints(cam, [p]):
                hit |= True if fp.everywhere else inside_convex(fp.hull, P, margin_px)
    out = np.zeros((cam.height, cam.width), bool)
    out[v0:v1, u0:u1] = hit.reshape(v1 - v0, u1 - u0)
    return out
