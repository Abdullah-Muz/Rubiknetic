"""D47 step 15a (ENGINEERING; UNSCORED): the faster FK mesh occlusion test ``occlusion._tri_occluded`` returns exactly
what the reference ``occlusion._tri_occluded_ref`` (the af2ddc5 code) returns (protocol C3, STEP15A_PROTOCOL.md).
Pure numpy; no render, no MuJoCo."""
from __future__ import annotations

import numpy as np
import pytest

from rubiknetic.perception import occlusion as OC
from rubiknetic.perception.camera import free_camera

T0 = np.array([0.5, 0.0, 0.3])
CAM = free_camera("c", T0, 0.4, 30.0, -20.0, 640, 480, 45.0)


def _same(V, F, uv, depth, margin):
    r = OC._tri_occluded_ref(CAM, V, F, uv, depth, margin)
    n = OC._tri_occluded(CAM, V, F, uv, depth, margin)
    assert r.shape == n.shape and r.dtype == n.dtype
    assert np.array_equal(r, n), (int((r != n).sum()), np.nonzero(r != n)[0][:10])
    return r


def _cube_points(rng, n):
    p = T0 + rng.uniform(-0.03, 0.03, (n, 3))
    uv, z = CAM.project(p)
    return uv, z


def _random_mesh(rng, n_tri, centre, spread, size):
    c = centre + rng.uniform(-spread, spread, (n_tri, 1, 3))
    V = (c + rng.uniform(-size, size, (n_tri, 3, 3))).reshape(-1, 3)
    F = np.arange(3 * n_tri).reshape(-1, 3)
    return V, F


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("margin", [0.0, 2.0, 3.0])
def test_random_meshes_match_reference(seed, margin):
    rng = np.random.default_rng([1515, seed])
    uv, z = _cube_points(rng, 700)
    toward_cam = CAM.pos + 0.6 * (T0 - CAM.pos)                      # between the camera and the cube
    V, F = _random_mesh(rng, 400, toward_cam, 0.05, [0.002, 0.01, 0.03][seed % 3])
    r = _same(V, F, uv, z, margin)
    assert 0 < r.sum() < len(r) or seed % 3 != 1                     # the 1 cm triangles give both outcomes


def test_points_on_edges_vertices_and_at_margin_distance():
    rng = np.random.default_rng(7)
    toward_cam = CAM.pos + 0.5 * (T0 - CAM.pos)
    V, F = _random_mesh(rng, 60, toward_cam, 0.02, 0.01)
    tuv, _ = CAM.project(V)
    tri = tuv[F]                                                     # (t, 3, 2)
    pts = [tri.reshape(-1, 2)]                                       # vertices
    for s in (0.0, 0.25, 0.5, 1.0):                                  # on the edges
        pts.append((tri + s * (np.roll(tri, -1, 1) - tri)).reshape(-1, 2))
    e = np.roll(tri, -1, 1) - tri
    nrm = np.stack([-e[..., 1], e[..., 0]], -1) / np.maximum(np.linalg.norm(e, axis=-1, keepdims=True), 1e-12)
    mid = tri + 0.5 * e
    for m in (2.0, 3.0):
        pts += [(mid + m * nrm).reshape(-1, 2), (mid - m * nrm).reshape(-1, 2)]    # exactly at the margin distance
    uv = np.concatenate(pts)
    depth = np.full(len(uv), 10.0)
    for margin in (0.0, 2.0, 3.0):
        _same(V, F, uv, depth, margin)


def test_degenerate_thin_and_near_plane_triangles():
    rng = np.random.default_rng(11)
    uv, z = _cube_points(rng, 500)
    a = CAM.pos + 0.5 * (T0 - CAM.pos)
    d = CAM.right * 0.02
    Vs = [a, a + d, a + 2 * d,                                       # collinear: zero area
          a, a + 0.03 * CAM.up, a + 0.03 * CAM.up + 1e-7 * CAM.right,   # a sliver
          a, a + 0.03 * CAM.right, a + 0.03 * CAM.right + 2e-6 * CAM.up,
          a, a, a]                                                   # a point triangle
    pc = CAM.pos + 0.004 * CAM.forward                               # crosses the near plane (0.01 m)
    Vs += [pc + 0.05 * CAM.right, pc + 0.05 * CAM.forward - 0.05 * CAM.right, pc + 0.2 * CAM.forward + 0.05 * CAM.up]
    Vs += [CAM.pos - 0.05 * CAM.forward + 0.01 * CAM.right, CAM.pos - 0.06 * CAM.forward, CAM.pos - 0.05 * CAM.forward
           + 0.01 * CAM.up]                                          # entirely behind the camera
    V = np.array(Vs)
    F = np.arange(len(V)).reshape(-1, 3)
    for margin in (0.0, 2.0, 3.0):
        _same(V, F, uv, z, margin)
        _same(V, F, uv, np.full(len(uv), 0.005), margin)             # points nearer than the near plane


def test_empty_inputs_and_far_points():
    rng = np.random.default_rng(3)
    V, F = _random_mesh(rng, 20, T0 - 0.1 * CAM.forward, 0.01, 0.01)
    assert _same(V, F, np.zeros((0, 2)), np.zeros(0), 2.0).shape == (0,)
    assert _same(V, F[:0], np.array([[10.0, 10.0]]), np.array([1.0]), 2.0).tolist() == [False]
    far = np.array([[-1e4, 5.0], [1e5, 1e5], [np.nan, 3.0]])
    _same(V, F, far, np.full(3, 1.0), 3.0)


def test_large_pair_count_is_chunked(monkeypatch):
    monkeypatch.setattr(OC, "PAIR_CHUNK", 257)                       # forces many polygon blocks and pair blocks
    rng = np.random.default_rng(5)
    uv, z = _cube_points(rng, 900)
    V, F = _random_mesh(rng, 300, CAM.pos + 0.6 * (T0 - CAM.pos), 0.02, 0.02)
    _same(V, F, uv, z, 2.0)


def test_occluded_and_mask_image_use_the_new_test():
    rng = np.random.default_rng(9)
    V, F = _random_mesh(rng, 200, CAM.pos + 0.6 * (T0 - CAM.pos), 0.03, 0.01)
    p = T0 + rng.uniform(-0.03, 0.03, (300, 3))
    z = CAM.project(p)[1]
    got = OC.occluded(CAM, [(V, F)], p, z, 2.0)
    uv = CAM.project(p)[0]
    assert np.array_equal(got, OC._tri_occluded_ref(CAM, V, F, uv, z, 2.0))
    box = (200, 150, 330, 260)
    m = OC.mask_image(CAM, [(V, F)], 3.0, box)
    vv, uu = np.mgrid[box[1]:box[3], box[0]:box[2]]
    P = np.stack([uu + 0.5, vv + 0.5], -1).reshape(-1, 2)
    ref = OC._tri_occluded_ref(CAM, V, F, P, np.full(len(P), np.inf), 3.0).reshape(vv.shape)
    assert np.array_equal(m[box[1]:box[3], box[0]:box[2]], ref)
