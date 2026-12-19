"""Unit tests for the D47 step-6 additions to rubiknetic.perception (UNSCORED G5 groundwork, 2026-12-19): the robot
occlusion mask from forward kinematics (``occlusion``), the camera-alignment alias check and the saturated
orange/yellow rule (``estimator``). Pure numpy + cube_logic; synthetic flat-shaded images only (no simulator)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from rubiknetic.cube_logic import GeometricCube, random_scramble
from rubiknetic.perception import colour as C
from rubiknetic.perception import occlusion as OC
from rubiknetic.perception.camera import Camera, free_camera
from rubiknetic.perception.cube_model import CubeDesign
from rubiknetic.perception.estimator import EstimatorConfig, align_cameras, estimate
from rubiknetic.perception.facelets import SLOTS, from_geometric

SCHEME = {"U": [1, 1, 1], "D": [1, 0.85, 0], "R": [0.8, 0.05, 0.05], "L": [1, 0.45, 0], "F": [0, 0.6, 0.15],
          "B": [0, 0.25, 0.8]}
MODEL = C.ColourModel(tuple(SCHEME), np.array(list(SCHEME.values()), float))
DESIGN = CubeDesign(0.019, 0.00005, 0.0065, 0.0002)
R0, T0 = np.eye(3), np.array([0.5, 0.0, 0.3])
STEP4 = EstimatorConfig(align_px=7, max_unknown=8)
STEP6 = replace(STEP4, align_alias_check=True, align_alias_gap=0.0, sat_level=0.97, sat_gain_tol=1.0, sat_profile="full",
                occlusion_margin_px=2.0, occlusion_max_frac=0.7)


def _state(seed: int) -> str:
    return "".join(from_geometric(GeometricCube().apply_all(random_scramble(25, seed))))


def _rig(w=320, h=240, dist=0.35):
    return [free_camera(f"c{k}", T0, dist, az, el, w, h, 45.0)
            for k, (az, el) in enumerate([(45, -35), (225, -35), (135, 40), (315, 40)])]


def _quad_fill(img, uv, col):
    vv, uu = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    P = np.stack([uu + 0.5, vv + 0.5], -1)
    hull = OC.convex_hull_2d(uv)
    img[OC.inside_convex(hull, P)] = np.asarray(col, np.uint8)


def _paint(facelets, cams, gain=0.8, face_gain=None, render_cams=None, occluders=()):
    """Flat-shaded render: grey background, black cubie faces, sticker quads coloured clip(gain * albedo); per-face
    gains in ``face_gain`` (face letter -> gain) override ``gain``. ``render_cams`` (default ``cams``) are the cameras
    actually used to draw (a bumped camera). ``occluders``: (points (n, 3), rgb) drawn last as filled hulls (robot
    parts in front of the cube)."""
    cen, nor, a1, a2 = DESIGN.facelet_frames()
    cen, nor, a1, a2 = cen @ R0.T + T0, nor @ R0.T, a1 @ R0.T, a2 @ R0.T
    h = (DESIGN.pitch - DESIGN.gap) / 2
    imgs = []
    for cam in (render_cams or cams):
        img = np.full((cam.height, cam.width, 3), 90, np.uint8)
        dist = ((cen - cam.pos) ** 2).sum(1)
        for i in np.argsort(-dist):
            if (nor[i] * (cam.pos - cen[i])).sum() <= 0:
                continue
            g = (face_gain or {}).get(SLOTS[i][0], gain)
            col = np.clip(g * MODEL.albedo[MODEL.names.index(facelets[i])], 0, 1) * 255
            for size, c in ((h, np.zeros(3)), (DESIGN.sticker_half, col)):
                q = np.stack([cen[i] + size * (x * a1[i] + y * a2[i]) for x, y in [(1, 1), (-1, 1), (-1, -1), (1, -1)]])
                _quad_fill(img, cam.project(q)[0], c)
        for pts, rgb in occluders:
            _quad_fill(img, cam.project(pts)[0], rgb)
        imgs.append(img)
    return imgs


def _box(centre, half):
    c, hx = np.asarray(centre, float), np.asarray(half, float)
    return np.array([c + hx * [x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])


def _confident_wrong(est, truth):
    return est.label == "KNOWN" and est.state != truth


# ---- occlusion geometry ----------------------------------------------------------------------------------------------
def test_hull_and_inside():
    pts = np.array([[0, 0], [10, 0], [10, 10], [0, 10], [5, 5], [2, 8]], float)
    hull = OC.convex_hull_2d(pts)
    assert len(hull) == 4
    q = np.array([[5, 5], [11, 5], [12.5, 5], [-0.5, -0.5]])
    assert OC.inside_convex(hull, q).tolist() == [True, False, False, False]
    assert OC.inside_convex(hull, q, margin=2.0).tolist() == [True, True, False, True]
    assert OC.inside_convex(hull[::-1], q).tolist() == [True, False, False, False]      # winding independent


def test_occluded_depth_order():
    cam = free_camera("c", T0, 0.4, 0, 0, 320, 240, 45.0)           # looks along +x at the cube centre
    near = _box(T0 - [0.1, 0, 0], [0.005, 0.01, 0.01])               # between camera and cube
    far = _box(T0 + [0.1, 0, 0], [0.005, 0.01, 0.01])                # behind the cube
    p = np.array([T0 - [0.0285, 0, 0], T0 - [0.0285, 0.025, 0]])     # on the cube face toward the camera
    z = cam.project(p)[1]
    assert OC.occluded(cam, [near], p, z, 0.0).tolist() == [True, False]
    assert OC.occluded(cam, [far], p, z, 0.0).tolist() == [False, False]
    assert OC.occluded(cam, None, p, z).tolist() == [False, False]


def test_robot_part_over_sticker_is_masked_not_read():
    """A grey robot part (rendered almost white) just in front of a non-white sticker, small enough that the sticker's
    black border ring stays visible: in the one camera that sees it, without the mask it is read confidently as white
    (the D47 step-5 hazard); with the robot part from FK it is unread ("robot_occluded")."""
    f = _state(31)
    cen, nor, a1, a2 = DESIGN.facelet_frames()
    target = next(i for i in range(54) if SLOTS[i][0] == "R" and f[i] not in "UD")
    cam = free_camera("c0", T0, 0.30, *{"R": (180, -10)}["R"], 320, 240, 45.0)
    assert (nor[target] * (cam.pos - (cen[target] + T0))).sum() > 0           # the camera sees the sticker
    c = cen[target] + T0 + 0.002 * nor[target]                                 # 2 mm in front of the sticker
    part = np.array([c + d * nor[target] + 0.0042 * (x * a1[target] + y * a2[target])
                     for d in (0.0, 0.002) for x in (-1, 1) for y in (-1, 1)])
    imgs = _paint(f, [cam], occluders=[(part, (205, 205, 205))])
    cfg = replace(STEP4, min_area_px=4.0)
    e0 = estimate(imgs, [cam], DESIGN, R0, T0, MODEL, cfg)
    assert e0.facelets[target] == "U"                                          # the hazard is reproduced
    e1 = estimate(imgs, [cam], DESIGN, R0, T0, MODEL, replace(STEP6, min_area_px=4.0), robot_parts=[part])
    assert e1.facelets[target] == "?" and e1.reason[target] == "robot_occluded"
    assert not _confident_wrong(e1, f)
    others = [i for i in range(54) if i != target and e0.facelets[i] != "?"]
    assert others and all(e1.facelets[i] == e0.facelets[i] for i in others)   # the rest of the view is unchanged


def test_no_robot_parts_changes_nothing():
    f = _state(32)
    cams = _rig()
    imgs = _paint(f, cams)
    cfg = replace(STEP4, min_area_px=4.0)
    far = [_box([2.0, 2.0, 2.0], [0.05, 0.05, 0.05])]                # a part nowhere near the cube's image
    a = estimate(imgs, cams, DESIGN, R0, T0, MODEL, cfg)
    b = estimate(imgs, cams, DESIGN, R0, T0, MODEL, cfg, robot_parts=far)
    assert a.facelets == b.facelets and a.state == b.state == f


# ---- alignment alias check -----------------------------------------------------------------------------------------
def _rotated(cam: Camera, axis, deg) -> Camera:
    a = np.radians(deg)
    n = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    Rm = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
    return Camera(cam.name, cam.pos, Rm @ cam.right, Rm @ cam.up, Rm @ cam.forward, cam.f, cam.cx, cam.cy,
                  cam.width, cam.height)


@pytest.fixture(scope="module")
def rig640():
    return [free_camera(f"c{k}", T0, 0.6, az, el, 640, 480, 45.0)
            for k, (az, el) in enumerate([(60, -30), (240, -60), (150, 25), (330, 25)])]


@pytest.mark.parametrize("deg", [2.0, 1.0])
def test_bumped_camera_is_flagged(rig640, deg):
    """A camera rotated by ``deg`` while its calibration is unchanged (at 0.6 m, 2 deg ~ 20 px ~ one sticker pitch,
    the D47 step-5 case): with the alias check it is faulted and dropped; no confident-wrong state."""
    f = _state(41)
    bumped = [_rotated(rig640[0], rig640[0].up, deg)] + rig640[1:]
    imgs = _paint(f, rig640, render_cams=bumped)
    e = estimate(imgs, rig640, DESIGN, R0, T0, MODEL, STEP6)
    assert e.camera_faults.get("c0") in ("alignment_alias", "alignment_at_bound"), e.camera_faults
    assert set(e.camera_faults) == {"c0"}
    assert not _confident_wrong(e, f)


def test_alias_found_where_range_search_aliases(rig640):
    """An image shift of exactly one projected sticker pitch: the +-7 px search alone lands on the shifted grid
    (no fault) but the alias check sees the better out-of-range match."""
    f = _state(42)
    cam = rig640[0]
    _, info = align_cameras(_paint(f, [cam]), [cam], DESIGN, R0, T0, STEP6)
    p = info[0]["alias"]["pitch_px"]
    shifted = Camera(cam.name, cam.pos, cam.right, cam.up, cam.forward, cam.f, cam.cx + round(p), cam.cy,
                     cam.width, cam.height)
    img = _paint(f, [cam], render_cams=[shifted])
    _, i4 = align_cameras(img, [cam], DESIGN, R0, T0, STEP4)
    _, i6 = align_cameras(img, [cam], DESIGN, R0, T0, STEP6)
    assert i6[0]["fault"] in ("alignment_alias", "alignment_at_bound")
    if i4[0]["fault"] is None:                                       # the step-4 hazard: silently re-aligned
        assert i6[0]["fault"] == "alignment_alias"


@pytest.mark.parametrize("seed", [43, 44])
def test_alias_check_no_false_flag_on_clean_and_small_shift(rig640, seed):
    f = _state(seed)
    for sh in ((0.0, 0.0), (3.0, -2.0)):
        shifted = [Camera(c.name, c.pos, c.right, c.up, c.forward, c.f, c.cx + sh[0], c.cy + sh[1], c.width, c.height)
                   for c in rig640]
        e = estimate(_paint(f, rig640, render_cams=shifted), rig640, DESIGN, R0, T0, MODEL, STEP6)
        assert e.camera_faults == {}, (sh, e.camera_faults)
        assert e.label == "KNOWN" and e.state == f


# ---- saturated orange / yellow -------------------------------------------------------------------------------------
def test_saturated_orange_not_read_as_yellow():
    """One face plane over-exposed (gain 2.3: orange renders (255, 255, 0) like yellow) while the camera's other faces
    are dim (so the per-face gain band, centred on the camera gain, cannot reach 2.3): without the rule orange on that
    face is read confidently as yellow; with it the facelet is never a confident yellow."""
    f = _state(51)
    cams = _rig()
    bright = "U"
    imgs = _paint(f, cams, gain=0.5, face_gain={bright: 2.3})
    cfg4, cfg6 = replace(STEP4, min_area_px=4.0), replace(STEP6, min_area_px=4.0)
    e4 = estimate(imgs, cams, DESIGN, R0, T0, MODEL, cfg4)
    e6 = estimate(imgs, cams, DESIGN, R0, T0, MODEL, cfg6)
    oranges = [i for i in range(54) if SLOTS[i][0] == bright and f[i] == "L"]
    assert oranges
    assert any(e4.facelets[i] == "D" for i in oranges)                # the hazard is reproduced
    assert all(e6.facelets[i] in ("L", "?") for i in oranges)
    assert any(e6.reason[i] == "saturated_pair" for i in oranges)
    assert not _confident_wrong(e6, f)


def test_saturation_rule_inactive_without_clipping():
    f = _state(52)
    cams = _rig()
    imgs = _paint(f, cams, gain=0.8)
    a = estimate(imgs, cams, DESIGN, R0, T0, MODEL, replace(STEP4, min_area_px=4.0))
    b = estimate(imgs, cams, DESIGN, R0, T0, MODEL, replace(STEP6, min_area_px=4.0))
    assert a.facelets == b.facelets and b.state == f
    assert all(pc.get("saturated", 0) == 0 for pc in b.per_camera)


def test_saturated_yellow_with_identified_gain_still_read():
    """Clipped yellow on a face whose gain is pinned by unclipped stickers (gain 1.25: yellow (255, 255, 0), orange
    (255, 143, 0)): orange stays separable, so the rule keeps the yellow readings."""
    f = _state(53)
    cams = _rig()
    imgs = _paint(f, cams, gain=1.25)
    e = estimate(imgs, cams, DESIGN, R0, T0, MODEL, replace(STEP6, min_area_px=4.0))
    ys = [i for i in range(54) if f[i] == "D" and e.n_samples[i] > 0]
    assert ys and sum(e.facelets[i] == "D" for i in ys) >= 0.8 * len(ys)
    assert not _confident_wrong(e, f)
