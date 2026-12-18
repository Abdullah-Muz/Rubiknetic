"""Unit tests for the pure-numpy parts of rubiknetic.perception (D47, UNSCORED G5 groundwork)."""
from __future__ import annotations

import numpy as np
import pytest

from rubiknetic.cube_logic import GeometricCube, parse, random_scramble
from rubiknetic.perception import colour as C
from rubiknetic.perception.camera import Camera, free_camera, free_camera_params, look_at
from rubiknetic.perception.cube_model import CubeDesign, place
from rubiknetic.perception.estimator import EstimatorConfig, estimate
from rubiknetic.perception.facelets import (CENTRE_INDICES, SLOTS, SOLVED_FACELETS, UNKNOWN, from_geometric,
                                            to_geometric, validate)

SCHEME = {"U": [1, 1, 1], "D": [1, 0.85, 0], "R": [0.8, 0.05, 0.05], "L": [1, 0.45, 0], "F": [0, 0.6, 0.15],
          "B": [0, 0.25, 0.8]}
MODEL = C.ColourModel(tuple(SCHEME), np.array(list(SCHEME.values()), float))


# ---- facelets -------------------------------------------------------------------------------------------------------
def test_slot_layout():
    assert len(SLOTS) == 54 and len(set(SLOTS)) == 54
    assert [SLOTS[i][0] for i in CENTRE_INDICES] == list("URFDLB")
    assert all(SLOTS[9 * k + 4][1] == tuple(np.array(p)) for k, p in
               enumerate([(0, 0, 1), (1, 0, 0), (0, -1, 0), (0, 0, -1), (-1, 0, 0), (0, 1, 0)]))
    # URF corner: U9 (last of U), R1 (first of R), F3
    assert SLOTS[8][1] == SLOTS[9][1] == SLOTS[20][1] == (1, -1, 1)


def test_solved_round_trip():
    assert from_geometric(GeometricCube()) == list(SOLVED_FACELETS)
    v = validate(SOLVED_FACELETS)
    assert v.legal and v.state.is_solved()


def test_known_move_facelets():
    # after U (clockwise from above), the F face's top row shows R's colour
    f = from_geometric(GeometricCube().apply(parse("U")[0]))
    assert f[18:21] == ["R", "R", "R"] and f[9:12] == ["B", "B", "B"]


@pytest.mark.parametrize("seed", range(40))
def test_scramble_round_trip(seed):
    g = GeometricCube().apply_all(random_scramble(25, seed))
    f = from_geometric(g)
    g2, problems = to_geometric(f)
    assert not problems
    assert np.array_equal(g2.positions, g.positions)
    nz = np.count_nonzero(g.positions, axis=1) >= 2        # centre rotations are invisible
    assert np.array_equal(g2.rotations[nz], g.rotations[nz])
    v = validate(f)
    assert v.legal
    from rubiknetic.cube_logic import geometric_to_cubie
    assert v.state == geometric_to_cubie(g)


def _scrambled(seed=3):
    return from_geometric(GeometricCube().apply_all(random_scramble(25, seed)))


def test_rejects_twisted_corner():
    f = _scrambled()
    i, j, k = 8, 9, 20                     # URF corner stickers: rotate colours in place (a twist)
    f[i], f[j], f[k] = f[j], f[k], f[i]
    v = validate(f)
    assert not v.legal and v.problems


def test_rejects_flipped_edge():
    f = _scrambled()
    a, b = 7, 19                            # UF edge: U8 and F2
    assert SLOTS[a][1] == SLOTS[b][1]
    f[a], f[b] = f[b], f[a]
    assert not validate(f).legal


def test_rejects_parity_swap():
    f = from_geometric(GeometricCube())
    # swap two edges' stickers consistently (UF <-> UR): a single transposition -> parity violation
    uf, ur = (7, 19), (5, 10)
    f[uf[0]], f[ur[0]] = f[ur[0]], f[uf[0]]
    f[uf[1]], f[ur[1]] = f[ur[1]], f[uf[1]]
    v = validate(f)
    assert not v.legal and v.problems


def test_rejects_mirrored_corner_and_bad_centre_and_unknown():
    f = list(SOLVED_FACELETS)
    f[8], f[9] = f[9], f[8]                 # URF: swap two stickers -> mirrored corner
    assert not validate(f).legal
    g = list(SOLVED_FACELETS)
    g[4] = "R"                              # U centre shows R
    v = validate(g)
    assert not v.legal and "centre" in v.problems[0]
    h = list(SOLVED_FACELETS)
    h[0] = UNKNOWN
    assert not validate(h).legal


def test_rejects_duplicate_cubie():
    f = list(SOLVED_FACELETS)
    # put a second URF cubie at UFL, rotated -90 deg about z (a proper rotation): U7 <- U, F1 <- R, L3 <- F
    assert SLOTS[6][1] == SLOTS[18][1] == SLOTS[38][1] == (-1, -1, 1)
    f[6], f[18], f[38] = "U", "R", "F"
    assert not validate(f).legal


# ---- camera ---------------------------------------------------------------------------------------------------------
def test_camera_projects_principal_point_and_round_trips():
    cam = free_camera("c", (0.5, 0, 0.3), 0.6, 60, -30, 640, 480, 45.0)
    uv, z = cam.project(np.array([0.5, 0, 0.3]))
    assert np.allclose(uv, [320, 240]) and np.isclose(z, 0.6)
    assert np.allclose(np.cross(cam.right, cam.up), -cam.forward)
    p = free_camera_params(cam.pos, (0.5, 0, 0.3))
    assert np.isclose(p["azimuth"], 60) and np.isclose(p["elevation"], -30) and np.isclose(p["distance"], 0.6)
    assert Camera.from_dict(cam.to_dict()).to_dict() == cam.to_dict()


def test_camera_focal_and_up():
    cam = look_at("c", (0, 0, 0), (1, 0, 0), 640, 480, 90.0)
    assert np.isclose(cam.f, 240)
    uv, _ = cam.project(np.array([[1, 0, 0.5], [1, -0.5, 0]]))
    assert uv[0, 1] < 240 and np.isclose(uv[0, 0], 320)      # above the axis -> smaller row
    assert uv[1, 0] > 320                                      # -y is to the right when looking along +x


# ---- colour ---------------------------------------------------------------------------------------------------------
def test_colour_classifies_design_and_overexposed():
    x = np.clip(MODEL.albedo * 0.8, 0, 1)
    g, c = C.fit_gain(MODEL, x, np.ones(3))
    assert list(c.argmin(1)) == list(range(6))
    x2 = np.clip(MODEL.albedo * 1.8, 0, 1)                    # over-exposed: orange clips toward yellow
    g2, c2 = C.fit_gain(MODEL, x2, np.ones(3))
    assert list(c2.argmin(1)) == list(range(6)) and g2 > 1.4


def test_colour_other_class_for_grey():
    # a dark grey part (5x darker than the white stickers of the same face) is "other"; a mid grey one is NOT
    # separated by colour alone (it reads as a dim white), which is why the estimator also gates on the dark border
    x = np.vstack([np.clip(MODEL.albedo * 1.0, 0, 1), [[0.15, 0.15, 0.15]]])
    g, c = C.fit_gain(MODEL, x, np.ones(3))
    ll = C.log_likelihoods(MODEL, c)
    assert ll[-1].argmax() == 6


def test_tint_estimate():
    tint = np.array([1.1, 1.0, 0.9])
    x = np.clip(0.7 * tint[None] * MODEL.albedo[[0, 0, 0, 1, 2]], 0, 1)
    t = C.estimate_tint(MODEL, x, 0, np.array([0, 0, 0, 1, 2]), np.ones(3))
    assert np.allclose(t / t.mean(), tint / tint.mean(), atol=1e-6)


# ---- estimator on a synthetic flat-shaded render -------------------------------------------------------------------
def _synthetic(facelets, cams, design, R, t, gain=0.8):
    """Paint each camera's image: grey background, black cube silhouette, flat sticker quads (nearest pixel)."""
    imgs = []
    cen, nor, a1, a2 = place(design, R, t)
    for cam in cams:
        img = np.full((cam.height, cam.width, 3), 90, np.uint8)
        vv, uu = np.mgrid[0:cam.height, 0:cam.width]
        P = np.stack([uu + 0.5, vv + 0.5], -1)
        for i in range(54):
            if (nor[i] * (cam.pos - cen[i])).sum() <= 0:
                continue
            h = (design.pitch - design.gap) / 2
            for size, col in ((h, np.zeros(3)), (design.sticker_half, np.clip(gain * MODEL.albedo[
                    MODEL.names.index(facelets[i])], 0, 1) * 255)):
                q = np.stack([cen[i] + size * (x * a1[i] + y * a2[i]) for x, y in [(1, 1), (-1, 1), (-1, -1), (1, -1)]])
                uv, _ = cam.project(q)
                inside = np.ones(P.shape[:2], bool)
                sgn = None
                for k in range(4):
                    e = uv[(k + 1) % 4] - uv[k]
                    cr = e[0] * (P[..., 1] - uv[k, 1]) - e[1] * (P[..., 0] - uv[k, 0])
                    s = np.sign(cr)
                    sgn = s if sgn is None else sgn
                    inside &= s == sgn
                img[inside] = col.astype(np.uint8)
        imgs.append(img)
    return imgs


def test_estimator_synthetic_known_and_unknown():
    design = CubeDesign(0.0193, 0.0003, 0.0065, 0.0002)
    R, t = np.eye(3), np.array([0.5, 0.0, 0.3])
    cams = [free_camera(f"c{k}", t, 0.35, az, el, 320, 240, 45.0)
            for k, (az, el) in enumerate([(45, -35), (225, -35), (135, 40), (315, 40)])]
    f = _scrambled(7)
    imgs = _synthetic(f, cams, design, R, t)
    est = estimate(imgs, cams, design, R, t, MODEL, EstimatorConfig(min_area_px=4.0))
    assert est.label == "KNOWN" and est.state == "".join(f), est.summary()
    # blind two cameras: views lose faces -> must not report a wrong state
    est2 = estimate(imgs[:2], cams[:2], design, R, t, MODEL, EstimatorConfig(min_area_px=4.0))
    assert est2.label == "UNKNOWN" or est2.state == "".join(f)
    # wrong assumed pose (90 deg about z): centres disagree -> UNKNOWN, never a confident wrong state
    Rz = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])
    est3 = estimate(imgs, cams, design, Rz, t, MODEL, EstimatorConfig(min_area_px=4.0))
    assert est3.label == "UNKNOWN" and "centre" in est3.state_reason
