"""Unit tests for evidence fusion over a commanded reorientation (``perception.fusion``; D47 step 10, UNSCORED G5
groundwork, 2026-12-19). Pure numpy + cube_logic: synthetic per-facelet readings built from legal states (no images,
no simulator)."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from rubiknetic.cube_logic import ALL_MOVES, GeometricCube, random_scramble
from rubiknetic.perception.facelets import CENTRE_INDICES, UNKNOWN, from_geometric
from rubiknetic.perception.fusion import FusionConfig, _decide, fuse, reorient_check
from rubiknetic.perception.hypothesis import predict_after

NON_CENTRE = [i for i in range(54) if i not in CENTRE_INDICES]


def _truth(seed: int) -> str:
    return "".join(from_geometric(GeometricCube().apply_all(list(random_scramble(25, seed)))))


def _est(truth: str, read: set[int], misread: dict[int, str] | None = None, code: str | None = None):
    """Fake estimator output: confident ("ok") letters on ``read`` (+ centres), UNKNOWN elsewhere; the state decided
    exactly as the estimator's final step (cap 8)."""
    misread = misread or {}
    fac, reason = [], []
    for i in range(54):
        if i in read or i in CENTRE_INDICES:
            fac.append(misread.get(i, truth[i]))
            reason.append("ok")
        else:
            fac.append(UNKNOWN)
            reason.append("robot_occluded")
    state, why, _ = _decide(list(fac), 8)
    return SimpleNamespace(facelets=fac, reason=reason, label="KNOWN" if state else "UNKNOWN", state=state,
                           reason_code=code or why)


def test_identical_full_readings_are_verified_and_known():
    T = _truth(101)
    e = _est(T, set(NON_CENTRE))
    v = reorient_check(e, e)
    assert v["decision"] == "VERIFIED" and v["n_overlap"] == 48 and v["min_move_support"] >= 2
    f = fuse(e, e)
    assert f.label == "KNOWN" and f.state == T and f.reason_code == "all_facelets_read_legal"


def test_complementary_partial_views_identify_a_state_neither_view_can():
    T = _truth(102)
    rng = np.random.default_rng(5)
    hidden = rng.permutation(NON_CENTRE)
    h1, h2 = set(hidden[:12].tolist()), set(hidden[12:24].tolist())        # disjoint unread sets, 12 > cap each
    e1, e2 = _est(T, set(NON_CENTRE) - h1), _est(T, set(NON_CENTRE) - h2)
    assert e1.label == "UNKNOWN" and e2.label == "UNKNOWN"
    f = fuse(e1, e2)
    assert f.label == "KNOWN" and f.state == T and f.n_unknown == 0


def test_one_facelet_read_differently_makes_the_state_unknown():
    T = _truth(103)
    i = NON_CENTRE[7]
    other = next(c for c in "URFDLB" if c != T[i])
    e1, e2 = _est(T, set(NON_CENTRE)), _est(T, set(NON_CENTRE), misread={i: other})
    f = fuse(e1, e2)
    assert f.label == "UNKNOWN" and f.reason_code in ("fusion_conflict", "view_conflict")
    e2b = _est(T, set(NON_CENTRE) - {NON_CENTRE[0]}, misread={i: other}, code="completed_by_legality")
    f2 = fuse(e1, e2b)
    assert f2.label == "UNKNOWN" and f2.reason_code == "fusion_conflict" and f2.conflicts == [i]


def test_small_overlap_is_unverified_and_falls_back_to_view_two():
    T = _truth(104)
    e1 = _est(T, set(NON_CENTRE[:6]))
    e2 = _est(T, set(NON_CENTRE[6:]))
    v = reorient_check(e1, e2)
    assert v["decision"] == "UNVERIFIED"
    f = fuse(e1, e2)
    assert f.source == "view2_only" and f.label == e2.label


def test_view_level_conflict_blocks_fusion():
    T = _truth(105)
    e1 = _est(T, set(NON_CENTRE))
    e2 = _est(T, set(NON_CENTRE), code="centre_mismatch")
    f = fuse(e1, e2)
    assert f.label == "UNKNOWN" and f.reason_code == "view_conflict"


def test_layer_turn_between_views_is_never_fused_into_a_wrong_state():
    """Randomised: view 2 sees the state after a hidden single-layer move (or none); random unread sets in both views.
    A KNOWN decision must always equal the state at view 2 (the current state)."""
    rng = np.random.default_rng(10)
    n_known = n_fused_known = 0
    for k in range(120):
        T1 = _truth(200 + k)
        m = None if k % 3 == 0 else ALL_MOVES[int(rng.integers(18))]
        T2 = predict_after(T1, m)
        r1 = set(rng.choice(NON_CENTRE, int(rng.integers(20, 48)), replace=False).tolist())
        r2 = set(rng.choice(NON_CENTRE, int(rng.integers(20, 48)), replace=False).tolist())
        f = fuse(_est(T1, r1), _est(T2, r2))
        if f.label == "KNOWN":
            n_known += 1
            n_fused_known += f.source == "fused"
            assert f.state == T2, (k, m, f.summary()["reason_code"])
    assert n_known > 20 and n_fused_known > 10


def test_mispaired_states_are_never_confident():
    rng = np.random.default_rng(11)
    for k in range(40):
        T1, T2 = _truth(300 + k), _truth(400 + k)
        r1 = set(rng.choice(NON_CENTRE, 40, replace=False).tolist())
        r2 = set(rng.choice(NON_CENTRE, 40, replace=False).tolist())
        f = fuse(_est(T1, r1), _est(T2, r2), FusionConfig())
        assert f.label == "UNKNOWN" or f.state == T2


# ---- step-10 alias check with a margin ("edge" mode) ----------------------------------------------------------------
from dataclasses import replace  # noqa: E402

import pytest  # noqa: E402

from rubiknetic.perception.camera import Camera, free_camera  # noqa: E402
from rubiknetic.perception.estimator import align_cameras, estimate, shift_scores, shift_scores_fast  # noqa: E402

from test_perception_step6 import DESIGN, MODEL, R0, STEP6, T0, _confident_wrong, _paint, _rotated  # noqa: E402
from test_perception_step6 import _state as _state6  # noqa: E402

EDGE = replace(STEP6, align_alias_mode="edge", align_alias_lambda=0.5, align_alias_margin=0.0, align_alias_ncand=8,
               align_alias_min_rel=0.25, align_alias_pitches=2.0, align_alias_max_px=40)


@pytest.fixture(scope="module")
def rig640e():
    return [free_camera(f"c{k}", T0, 0.6, az, el, 640, 480, 45.0)
            for k, (az, el) in enumerate([(60, -30), (240, -60), (150, 25), (330, 25)])]


def test_fast_shift_scores_equal_the_loop(rig640e):
    f = _state6(51)
    cam = rig640e[0]
    img = _paint(f, [cam])[0]
    _, info = align_cameras([img], [cam], DESIGN, R0, T0, EDGE)
    from rubiknetic.perception.cube_model import place
    from rubiknetic.perception.estimator import _grid_points
    cen, nor, a1, a2 = place(DESIGN, R0, T0)
    P = _grid_points(DESIGN, cen, a1, a2)
    v = cam.pos[None] - cen
    fr = (nor * v).sum(1) / np.linalg.norm(v, axis=1) >= EDGE.cos_min
    uv, _ = cam.project(P[fr])
    assert np.allclose(shift_scores(img, uv, 20), shift_scores_fast(img, uv, 20), atol=1e-12)
    assert info[0]["alias"]["mode"] == "edge" and info[0]["fault"] is None


@pytest.mark.parametrize("seed", [43, 44])
def test_edge_alias_no_false_flag_and_positive_margin(rig640e, seed):
    f = _state6(seed)
    for sh in ((0.0, 0.0), (3.0, -2.0)):
        shifted = [Camera(c.name, c.pos, c.right, c.up, c.forward, c.f, c.cx + sh[0], c.cy + sh[1], c.width, c.height)
                   for c in rig640e]
        e = estimate(_paint(f, rig640e, render_cams=shifted), rig640e, DESIGN, R0, T0, MODEL, EDGE)
        assert e.camera_faults == {}, (sh, e.camera_faults)
        assert e.label == "KNOWN" and e.state == f
        for pc in e.per_camera:
            assert pc["alignment"]["alias"]["m"] > 0.1


@pytest.mark.parametrize("deg", [2.0, 1.75, 1.0])
def test_edge_alias_flags_bumped_camera(rig640e, deg):
    f = _state6(41)
    bumped = [_rotated(rig640e[0], rig640e[0].up, deg)] + rig640e[1:]
    e = estimate(_paint(f, rig640e, render_cams=bumped), rig640e, DESIGN, R0, T0, MODEL, EDGE)
    assert e.camera_faults.get("c0") in ("alignment_alias", "alignment_at_bound"), e.camera_faults
    assert set(e.camera_faults) == {"c0"}
    assert not _confident_wrong(e, f)


def test_edge_alias_catches_exact_one_pitch_shift(rig640e):
    f = _state6(42)
    cam = rig640e[0]
    _, info = align_cameras(_paint(f, [cam]), [cam], DESIGN, R0, T0, EDGE)
    p = info[0]["alias"]["pitch_px"]
    for sgn in (1, -1):
        sh = Camera(cam.name, cam.pos, cam.right, cam.up, cam.forward, cam.f, cam.cx + sgn * round(p), cam.cy,
                    cam.width, cam.height)
        _, i10 = align_cameras(_paint(f, [cam], render_cams=[sh]), [cam], DESIGN, R0, T0, EDGE)
        assert i10[0]["fault"] in ("alignment_alias", "alignment_at_bound"), i10[0]
