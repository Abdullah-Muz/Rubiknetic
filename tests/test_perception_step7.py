"""Unit tests for the D47 step-7 additions to rubiknetic.perception (UNSCORED G5 groundwork, 2026-12-19): pair-restricted
legality completion (``facelets.legal_completions(domains=...)``), resolution of saturated orange/yellow facelets by
legality (``EstimatorConfig.sat_resolve``) and the relative layer-offset test (``hypothesis.layer_offsets``). Pure
numpy + cube_logic; synthetic flat-shaded images only (no simulator)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

import test_perception_g5 as TG
import test_perception_step6 as T6
from rubiknetic.perception.estimator import align_cameras, estimate
from rubiknetic.perception.facelets import CENTRE_INDICES, UNKNOWN, legal_completions
from rubiknetic.perception.hypothesis import layer_offsets

NONC = [i for i in range(54) if i not in CENTRE_INDICES]


# ---- pair-restricted completion ------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(6))
def test_domains_restrict_completion(seed):
    rng = np.random.default_rng(seed)
    f = TG._state(700 + seed)
    hide = [int(i) for i in rng.choice(NONC, 7, replace=False)]
    masked = [UNKNOWN if i in hide else c for i, c in enumerate(f)]
    free = set(legal_completions(masked, limit=1000))
    assert f in free
    others = "URFDLB"
    dom = {i: {f[i], others[(others.index(f[i]) + 1) % 6]} for i in hide[:4]}
    restricted = set(legal_completions(masked, limit=1000, domains=dom))
    assert f in restricted and restricted <= free
    assert all(s[i] in dom[i] for s in restricted for i in dom)
    bad = dict(dom)
    bad[hide[0]] = set(sorted(c for c in others if c != f[hide[0]])[:2])    # truth excluded
    assert f not in set(legal_completions(masked, limit=1000, domains=bad))


def test_domains_none_is_unchanged():
    f = TG._state(711)
    masked = [UNKNOWN if i in NONC[:6] else c for i, c in enumerate(f)]
    assert legal_completions(masked, limit=50) == legal_completions(masked, limit=50, domains=None) \
        == legal_completions(masked, limit=50, domains={})


# ---- saturated orange / yellow resolved by legality ----------------------------------------------------------------
def _sat_cfg(mode):
    return replace(T6.STEP6, min_area_px=4.0, sat_resolve=mode)


@pytest.mark.parametrize("seed", [52, 53, 54, 55, 56, 57, 58])
def test_pair_domain_never_confident_wrong(seed):
    """Two over-exposed faces (orange renders as yellow): the pair-restricted completion may report a state only if it
    is the true one; the hue-only variant never reports a state that needs a facelet against its hue reading."""
    f = T6._state(seed)
    cams = T6._rig()
    imgs = T6._paint(f, cams, gain=0.5, face_gain={"U": 2.3, "F": 2.0})
    for mode in ("none", "pair_domain", "pair_domain_hue"):
        e = estimate(imgs, cams, T6.DESIGN, T6.R0, T6.T0, T6.MODEL, _sat_cfg(mode))
        assert not T6._confident_wrong(e, f), (mode, e.state_reason)
        if e.label == "KNOWN" and mode == "pair_domain_hue":
            pair = [i for i in range(54) if e.reason[i] == "saturated_pair"]
            names = list(T6.MODEL.names)
            assert all(e.state[i] == names[int(np.argmax(e.loglik[i]))] for i in pair)


def test_pair_domain_counts_pair_facelets_separately():
    """More unknowns than max_unknown, but the extra ones are pair-restricted: "none" abstains (too many unknowns),
    "pair_domain" may still complete, and never wrongly."""
    f = T6._state(55)
    cams = T6._rig()
    imgs = T6._paint(f, cams, gain=0.5, face_gain={"U": 2.3, "F": 2.0})
    tight_none = replace(_sat_cfg("none"), max_unknown=2)
    tight_pair = replace(_sat_cfg("pair_domain"), max_unknown=2)
    a = estimate(imgs, cams, T6.DESIGN, T6.R0, T6.T0, T6.MODEL, tight_none)
    b = estimate(imgs, cams, T6.DESIGN, T6.R0, T6.T0, T6.MODEL, tight_pair)
    n_pair = sum(r == "saturated_pair" for r in b.reason)
    assert n_pair > 2 and a.label == "UNKNOWN" and a.reason_code == "too_many_unknown"
    assert b.label == "KNOWN" and b.state == f and "pair-restricted" in b.state_reason


def test_pair_domain_inactive_without_clipping():
    f = T6._state(52)
    cams = T6._rig()
    imgs = T6._paint(f, cams, gain=0.8)
    a = estimate(imgs, cams, T6.DESIGN, T6.R0, T6.T0, T6.MODEL, _sat_cfg("none"))
    b = estimate(imgs, cams, T6.DESIGN, T6.R0, T6.T0, T6.MODEL, _sat_cfg("pair_domain"))
    assert a.facelets == b.facelets and a.state == b.state == f and a.state_reason == b.state_reason


# ---- relative layer offset -----------------------------------------------------------------------------------------
def _offset_case(seed, layer, deg, rot_err_deg):
    f = TG._state(seed)
    rng = np.random.default_rng(seed)
    ax = rng.normal(size=3)
    cams = TG._cams()
    imgs = TG._paint(f, cams, R=TG._rot(ax / np.linalg.norm(ax), rot_err_deg), layer=layer, layer_deg=deg)
    ac, _ = align_cameras(imgs, cams, TG.DESIGN, TG.R0, TG.T0, replace(T6.STEP4, min_area_px=4.0))
    return layer_offsets(imgs, ac, TG.DESIGN, TG.R0, TG.T0)


@pytest.mark.parametrize("seed,layer,deg", [(41, "U", 5.0), (42, "R", 5.0), (43, "F", -5.0), (45, "D", 4.0)])
def test_layer_offsets_flags_small_offset_under_cube_rotation_error(seed, layer, deg):
    lo = _offset_case(seed, layer, deg, 1.5)
    assert lo["misaligned"] == [layer], lo
    # sign: layer_offsets turns every layer about the axis U, R or F; the painter about the layer's own normal
    assert abs(abs(lo["layers"][layer]["rel_deg"]) - abs(deg)) <= 1.0, lo["layers"][layer]


@pytest.mark.parametrize("seed,rot", [(41, 2.0), (44, 1.0), (46, 2.0)])
def test_layer_offsets_no_flag_on_lattice_cube_with_rotation_error(seed, rot):
    lo = _offset_case(seed, None, 0.0, rot)
    assert lo["misaligned"] == [], lo
    assert max(abs(v["rel_deg"]) for v in lo["layers"].values() if v.get("rel_deg") is not None) < 1.5
