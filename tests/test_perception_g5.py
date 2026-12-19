"""Unit tests for the D47 step-4 additions to rubiknetic.perception (UNSCORED G5 groundwork, 2026-12-19):
the UNKNOWN contract, exact cubie-level legality completion, per-camera image-shift alignment, the post-turn
hypothesis test and the layer-alignment (misaligned layer) check. Pure numpy + cube_logic; synthetic images only."""
from __future__ import annotations

import itertools
from collections import Counter

import numpy as np
import pytest

from rubiknetic.cube_logic import ALL_MOVES, GeometricCube, random_scramble
from rubiknetic.cube_logic.notation import FACE_NORMAL
from rubiknetic.perception import colour as C
from rubiknetic.perception.camera import Camera, free_camera
from rubiknetic.perception.contract import (KNOWN, UNKNOWN_LABEL, ContractViolation, CubeObservation,
                                            UnknownStateError, abstention_summary, observe)
from rubiknetic.perception.cube_model import CubeDesign
from rubiknetic.perception.estimator import EstimatorConfig, align_cameras, estimate
from rubiknetic.perception.facelets import (CENTRE_INDICES, SLOTS, SOLVED_FACELETS, UNKNOWN, from_geometric,
                                            legal_completions, validate)
from rubiknetic.perception.hypothesis import (HYPOTHESES, facelet_permutation, layer_alignment, post_turn_test,
                                              predict_after)

SCHEME = {"U": [1, 1, 1], "D": [1, 0.85, 0], "R": [0.8, 0.05, 0.05], "L": [1, 0.45, 0], "F": [0, 0.6, 0.15],
          "B": [0, 0.25, 0.8]}
MODEL = C.ColourModel(tuple(SCHEME), np.array(list(SCHEME.values()), float))
DESIGN = CubeDesign(0.0193, 0.0003, 0.0065, 0.0002)
R0, T0 = np.eye(3), np.array([0.5, 0.0, 0.3])
CFG = EstimatorConfig(min_area_px=4.0)
NONC = [i for i in range(54) if i not in CENTRE_INDICES]


def _state(seed: int) -> str:
    return "".join(from_geometric(GeometricCube().apply_all(random_scramble(25, seed))))


def _cams(n=4):
    return [free_camera(f"c{k}", T0, 0.35, az, el, 320, 240, 45.0)
            for k, (az, el) in enumerate([(45, -35), (225, -35), (135, 40), (315, 40)][:n])]


def _rot(n, deg):
    a = np.radians(deg)
    n = np.asarray(n, float)
    K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def _paint(facelets, cams, design=DESIGN, R=R0, t=T0, layer=None, layer_deg=0.0, gain=0.8, shift=(0.0, 0.0)):
    """Flat-shaded synthetic render: grey background, black cubie faces, coloured sticker quads. ``layer`` (a face
    letter) is rotated by ``layer_deg`` about its normal (a misaligned layer); ``shift`` moves every camera's image
    content by (du, dv) pixels (a bumped camera / pose error seen as an image shift)."""
    cen, nor, a1, a2 = design.facelet_frames()
    if layer is not None:
        n = np.array(FACE_NORMAL[layer], float)
        sel = np.array([np.dot(p, n) == 1 for _, p in SLOTS])
        Rl = _rot(n, layer_deg)
        cen, nor, a1, a2 = (np.where(sel[:, None], x @ Rl.T, x) for x in (cen, nor, a1, a2))
    cen, nor, a1, a2 = cen @ R.T + t, nor @ R.T, a1 @ R.T, a2 @ R.T
    h = (design.pitch - design.gap) / 2
    imgs = []
    for cam in cams:
        c2 = Camera(cam.name, cam.pos, cam.right, cam.up, cam.forward, cam.f, cam.cx + shift[0], cam.cy + shift[1],
                    cam.width, cam.height)
        img = np.full((cam.height, cam.width, 3), 90, np.uint8)
        vv, uu = np.mgrid[0:cam.height, 0:cam.width]
        P = np.stack([uu + 0.5, vv + 0.5], -1)
        dist = ((cen - cam.pos) ** 2).sum(1)
        for i in np.argsort(-dist):                         # far to near (painter's order)
            if (nor[i] * (cam.pos - cen[i])).sum() <= 0:
                continue
            for size, col in ((h, np.zeros(3)), (design.sticker_half, np.clip(gain * MODEL.albedo[
                    MODEL.names.index(facelets[i])], 0, 1) * 255)):
                q = np.stack([cen[i] + size * (x * a1[i] + y * a2[i]) for x, y in [(1, 1), (-1, 1), (-1, -1), (1, -1)]])
                uv, _ = c2.project(q)
                inside = np.ones(P.shape[:2], bool)
                sgn = None
                for k in range(4):
                    e = uv[(k + 1) % 4] - uv[k]
                    s = np.sign(e[0] * (P[..., 1] - uv[k, 1]) - e[1] * (P[..., 0] - uv[k, 0]))
                    sgn = s if sgn is None else sgn
                    inside &= s == sgn
                img[inside] = col.astype(np.uint8)
        imgs.append(img)
    return imgs


# ---- legality completion -------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(8))
def test_cubie_completion_equals_bruteforce(seed):
    rng = np.random.default_rng(seed)
    f = list(_state(500 + seed))
    unk = list(rng.choice(NONC, int(rng.integers(1, 6)), replace=False))
    g = list(f)
    for i in unk:
        g[i] = UNKNOWN
    a = legal_completions(g, limit=1000)
    counts = Counter(x for x in g if x != UNKNOWN)
    missing = [c for c in "URFDLB" for _ in range(9 - counts.get(c, 0))]
    b = set()
    for perm in set(itertools.permutations(missing)):
        cand = list(g)
        for i, x in zip(unk, perm):
            cand[i] = x
        if validate(cand).legal:
            b.add("".join(cand))
    assert sorted(a) == sorted(b) and "".join(f) in a


def test_completion_ambiguous_and_contradiction():
    f = list(_state(77))
    # hide all stickers of three edges: a 3-cycle of edges is even, so several legal completions exist
    edges = [p for p in {p for _, p in SLOTS} if np.count_nonzero(p) == 2][:3]
    g = [UNKNOWN if SLOTS[i][1] in edges else x for i, x in enumerate(f)]
    assert len(legal_completions(g, limit=2)) == 2
    g2 = list(f)
    g2[CENTRE_INDICES[0]] = "D"                          # a centre showing another face: no completion
    assert legal_completions(g2) == []


# ---- contract ------------------------------------------------------------------------------------------------------
def _obs(label, reason, state=None, facelets=None, fr=None):
    facelets = facelets or (state or "?" * 54)
    fr = fr or tuple("ok" if x != UNKNOWN else "unseen" for x in facelets)
    return CubeObservation(label, reason, "", facelets, (0.0,) * 54, (1,) * 54, fr, (), {}, (), 0.0, state)


def test_contract_unknown_has_no_state():
    o = _obs(UNKNOWN_LABEL, "ambiguous")
    with pytest.raises(UnknownStateError):
        _ = o.state
    assert o.state_or_none() is None and o.record()["state"] is None and not o.known


def test_contract_invariants():
    s = "".join(SOLVED_FACELETS)
    assert _obs(KNOWN, "all_facelets_read_legal", s).state == s
    bad = list(s)
    bad[8], bad[9] = bad[9], bad[8]                      # illegal (twisted / impossible corner)
    with pytest.raises(ContractViolation):
        _obs(KNOWN, "all_facelets_read_legal", "".join(bad), facelets="".join(bad))
    with pytest.raises(ContractViolation):                # KNOWN state contradicting a confident facelet
        _obs(KNOWN, "completed_by_legality", s, facelets="R" + s[1:])
    with pytest.raises(ContractViolation):
        _obs(UNKNOWN_LABEL, "ambiguous", s)
    with pytest.raises(ContractViolation):
        _obs(KNOWN, "ambiguous", s)
    with pytest.raises(ContractViolation):
        _obs(UNKNOWN_LABEL, "best_guess")


def test_observe_known_hashes_and_camera_fault():
    f = _state(7)
    cams = _cams()
    imgs = _paint(f, cams)
    o, est = observe(imgs, cams, DESIGN, R0, T0, MODEL, CFG)
    assert o.label == KNOWN and o.state == f and len(o.image_sha256) == 4 and est.loglik.shape == (54, 6)
    black = [np.zeros_like(i) for i in imgs]
    o2, _ = observe(black, cams, DESIGN, R0, T0, MODEL, CFG)
    assert o2.label == UNKNOWN_LABEL and o2.reason == "camera_fault" and set(o2.camera_faults) == {c.name for c in cams}
    # one camera dead: dropped, the rest still read without a wrong state
    o3, _ = observe([black[0]] + imgs[1:], cams, DESIGN, R0, T0, MODEL, CFG)
    assert o3.camera_faults == {"c0": "blank_image"} and (o3.label == UNKNOWN_LABEL or o3.state == f)
    summ = abstention_summary([o, o2, o3])
    assert summ["n"] == 3 and summ["by_reason"]["camera_fault"] == 1


# ---- per-camera alignment ------------------------------------------------------------------------------------------
def test_alignment_recovers_image_shift():
    f = _state(11)
    cams = _cams()
    imgs = _paint(f, cams, shift=(4.0, -3.0))
    cfg = EstimatorConfig(min_area_px=4.0, align_px=7)
    _, info = align_cameras(imgs, cams, DESIGN, R0, T0, cfg)
    for a in info:
        assert a["fault"] is None
        assert abs(a["shift_px"][0] - 4.0) <= 1.0 and abs(a["shift_px"][1] + 3.0) <= 1.0, a
    est = estimate(imgs, cams, DESIGN, R0, T0, MODEL, cfg)
    assert est.label == "KNOWN" and est.state == f
    # clean images: no shift
    _, info0 = align_cameras(_paint(f, cams), cams, DESIGN, R0, T0, cfg)
    assert all(max(abs(v) for v in a["shift_px"]) <= 0.6 for a in info0), info0


def test_alignment_beyond_range_is_flagged_not_trusted():
    f = _state(12)
    cams = _cams()
    imgs = _paint(f, cams, shift=(11.0, 0.0))
    est = estimate(imgs, cams, DESIGN, R0, T0, MODEL, EstimatorConfig(min_area_px=4.0, align_px=5))
    assert est.label == "UNKNOWN" or est.state == f
    assert any(v in ("alignment_at_bound", "poor_alignment") for v in est.camera_faults.values())


# ---- hypothesis test -----------------------------------------------------------------------------------------------
def test_predict_after_matches_permutation_and_inverts():
    s = _state(21)
    assert predict_after(s, "none") == s and len(HYPOTHESES) == 19
    for m in ALL_MOVES:
        p = predict_after(s, m)
        perm = facelet_permutation(m)
        assert p == "".join(s[j] for j in perm), str(m)
        assert predict_after(p, m.inverse()) == s
        assert validate(p).legal


@pytest.fixture(scope="module")
def turn_case():
    belief = _state(31)
    after_r = predict_after(belief, "R")
    cams = _cams()
    est_r = estimate(_paint(after_r, cams), cams, DESIGN, R0, T0, MODEL, CFG)
    est_none = estimate(_paint(belief, cams), cams, DESIGN, R0, T0, MODEL, CFG)
    return belief, after_r, est_r, est_none, cams


def test_turn_accept(turn_case):
    belief, after_r, est_r, _, _ = turn_case
    c = post_turn_test(belief, "R", est_r)
    assert c.decision == "ACCEPT" and c.label == "KNOWN" and c.state == after_r and c.winner == "R"


def test_turn_fault_detected(turn_case):
    belief, after_r, est_r, est_none, _ = turn_case
    c = post_turn_test(belief, "R", est_none)            # missed rotation (CF1)
    assert c.decision == "FAULT_DETECTED" and c.winner == "none" and c.state == belief
    for cmd in ("R2", "R'", "U", "L"):                    # executed R while another move was commanded
        c = post_turn_test(belief, cmd, est_r)
        assert c.decision == "FAULT_DETECTED" and c.winner == "R" and c.state == after_r, cmd


def test_turn_never_accepts_with_wrong_belief(turn_case):
    _, _, est_r, _, _ = turn_case
    for seed in range(5):
        wrong_belief = _state(900 + seed)
        c = post_turn_test(wrong_belief, "R", est_r)
        assert c.label == "UNKNOWN" and c.decision in ("INCONSISTENT", "UNDECIDED"), c.summary()


def test_turn_partial_view_never_confident_wrong(turn_case):
    belief, after_r, _, _, cams = turn_case
    for k in range(4):                                    # one camera only
        est = estimate(_paint(after_r, [cams[k]]), [cams[k]], DESIGN, R0, T0, MODEL, CFG)
        for cmd in ("R", "U", "none"):
            c = post_turn_test(belief, cmd, est)
            assert c.label == "UNKNOWN" or c.state == after_r, (k, cmd, c.summary())


def test_turn_no_belief_and_pose_mismatch(turn_case):
    belief, _, est_r, _, cams = turn_case
    assert post_turn_test(None, "R", est_r).decision == "NO_BELIEF"
    assert post_turn_test("?" * 54, "R", est_r).decision == "NO_BELIEF"
    Rz = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])
    est = estimate(_paint(predict_after(belief, "R"), cams), cams, DESIGN, Rz, T0, MODEL, CFG)
    c = post_turn_test(belief, "R", est)
    assert c.decision == "POSE_MISMATCH" and c.label == "UNKNOWN"


def test_layer_alignment_flags_misaligned_layer():
    f = _state(41)
    cams = _cams()
    ok = layer_alignment(_paint(f, cams), cams, DESIGN, R0, T0)
    assert ok["misaligned"] == [], ok
    bad = layer_alignment(_paint(f, cams, layer="U", layer_deg=20.0), cams, DESIGN, R0, T0)
    assert "U" in bad["misaligned"], bad
    assert abs(abs(bad["faces"]["U"]["angle_deg"]) - 20.0) <= 3.0, bad["faces"]["U"]
    est = estimate(_paint(f, cams, layer="U", layer_deg=20.0), cams, DESIGN, R0, T0, MODEL, CFG)
    c = post_turn_test(f, "none", est, alignment=bad)
    assert c.decision == "MISALIGNED" and c.label == "UNKNOWN"
