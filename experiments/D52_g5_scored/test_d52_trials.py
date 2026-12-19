"""D52 item 1: seed / draw registry and trial-list builder (S2, S8). No render, no simulation."""
from __future__ import annotations

import copy
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

import d52_testkit as K
from rubiknetic.cube_logic import GeometricCube, random_scramble
from rubiknetic.g5_scoring import placeholders as P
from rubiknetic.g5_scoring import rescore as RS
from rubiknetic.g5_scoring import trials as T
from rubiknetic.g5_scoring import truth as TR
from rubiknetic.perception import facelets as FL

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def test_orientations_are_the_24_proper_lattice_rotations():
    mats = [np.array(m) for m in T.ORIENTATIONS]
    assert len(mats) == 24 and len({m.tobytes() for m in mats}) == 24
    assert (mats[0] == np.eye(3, dtype=int)).all()
    for m in mats:
        assert (m.T @ m == np.eye(3, dtype=int)).all() and round(np.linalg.det(m)) == 1


def test_truth_routes_agree_geometric_cubie_perception_d27():
    """Verdict truth (geometric + own net), re-scorer truth (cubie + Kociemba tables), perception's from_geometric and
    D27's logical_facelets agree on 300 seeds (and the net layouts are the same)."""
    import importlib.util
    import sys
    assert TR.SLOTS == FL.SLOTS
    d = REPO / "experiments" / "D27_colour_reader"
    saved = sys.modules.get("common")
    spec = importlib.util.spec_from_file_location("common", d / "common.py")
    c27 = importlib.util.module_from_spec(spec)
    sys.modules["common"] = c27
    try:
        spec.loader.exec_module(c27)
    finally:
        sys.modules.pop("common", None) if saved is None else sys.modules.__setitem__("common", saved)
    to27 = [TR.SLOTS.index(s) for s in c27.FACELETS]
    for s in list(range(990000, 990200)) + list(range(1, 101)):
        g = GeometricCube().apply_all(random_scramble(25, s))
        a = TR.truth_facelets(s, 25)
        assert a == "".join(FL.from_geometric(g)) == RS.state_of_seed(s, 25)
        assert [a[i] for i in to27] == list(c27.logical_facelets(g))


def test_small_smoke_list_builds_deterministically_and_verifies():
    a, b = K.small_doc(), K.small_doc()
    assert a == b
    assert T.verify_list(a) == []
    assert a["registered_list_sha256"] == T.registered_list_sha256(a)
    assert [t["tid"] for t in a["trials"]] == [f"S2-{i:04d}" for i in range(12)]
    assert Counter(t["cell"] for t in a["trials"]) == {"non_bright": 6, "bright": 3, "bump": 3}
    nb = [t["condition"] for t in a["trials"] if t["cell"] == "non_bright"]
    assert Counter(nb) == {"clean": 2, "light_shade": 2, "pose_jitter": 2}
    for t in a["trials"]:
        assert t["scramble"] == TR.scramble_string(t["draw_seed"], 25)
        assert 0 <= t["orientation"] < 24 and t["arm_b"] in P.PLACEHOLDERS["PH-13"].proposal
        assert t["visual_stream"] == [52, t["draw_seed"], T.VISUAL_STREAM_S2]
        if t["cell"] == "bump":
            b = t["bump"]
            assert b["camera"] in P.CAMERAS and 1.0 <= b["deg"] <= 3.0 and b["axis"] in ("pan", "tilt")
            assert b["sign"] in (-1, 1)
        else:
            assert t["bump"] is None
    assert a["status"].startswith("DRAFT; NOT IN FORCE; SMOKE")


def test_cells_interleaved_so_a_cut_run_holds_every_cell():
    doc = K.small_doc()
    first4 = Counter(t["cell"] for t in doc["trials"][:4])
    assert set(first4) == {"non_bright", "bright", "bump"}


def test_default_s2_smoke_list_has_the_draft_sizes():
    doc, probs, _ = T.build_s2("smoke", block={"lo": 990000, "hi": 990299})
    assert doc is not None, probs
    c = Counter(t["cell"] for t in doc["trials"])
    assert c == {"non_bright": 100, "bright": 30, "bump": 20}           # PH-8, PH-12, S2_N_BUMP proposals
    assert len({t["draw_seed"] for t in doc["trials"]}) == 150
    assert doc["placeholders"]["PH-8"]["basis"] == "proposal_smoke_only"


@pytest.mark.parametrize("field,value", [("condition", "bright"), ("draw_seed", 990049), ("orientation", 5),
                                         ("cell", "bright"), ("arm_b", "B_away"), ("scramble", "U")])
def test_edited_trial_is_detected(field, value):
    doc = K.small_doc()
    t = doc["trials"][1]
    if t[field] == value:
        value = "x" if isinstance(value, str) else value + 1
    t[field] = value
    probs = T.verify_list(doc)
    assert any("edited" in p for p in probs)
    doc["registered_list_sha256"] = T.registered_list_sha256(doc)      # even with a recomputed SHA-256
    assert any("deterministic rebuild" in p for p in T.verify_list(doc))


def test_skipped_draw_rule_takes_the_next_reserve_seed(monkeypatch):
    real = T.state_key
    lo = K.SMOKE_BLOCK["lo"]
    # seed lo+2 is made a duplicate of seed lo, and seed lo+5 a development state (via dev_keys)
    monkeypatch.setattr(T, "state_key", lambda s, n: real(lo if s == lo + 2 else s, n))
    dev = {real(lo + 5, 25)}
    doc, probs, warns = T.build_list("S2", {"lo": lo, "hi": lo + 49, "source": "smoke_unregistered"}, K.SMALL_CELLS,
                                     "smoke", T.default_config("smoke"), T.VISUAL_STREAM_S2, dev_keys=dev)
    assert doc is not None, probs
    sk = doc["skipped_draws"]
    assert [(s["seed"], s["r"], s["reason"]) for s in sk] == [(lo + 2, 0, "duplicate_state"),
                                                             (lo + 5, 0, "development_state")]
    reserve = lo + 12
    by_seed = {t["seed"]: t for t in doc["trials"]}
    assert by_seed[lo + 2]["draw_seed"] == reserve and by_seed[lo + 2]["r"] == 1
    assert by_seed[lo + 5]["draw_seed"] == reserve + 1 and by_seed[lo + 5]["r"] == 1
    assert warns and "skipped" in warns[0]            # 2 / 14 > 5 %: a warning in smoke (a problem in scored)
    doc2, probs2, _ = T.build_list("S2", {"lo": lo, "hi": lo + 49, "source": "smoke_unregistered"}, K.SMALL_CELLS,
                                   "scored", T.default_config("smoke"), T.VISUAL_STREAM_S2, dev_keys=dev)
    assert doc2 is None and any("does not qualify" in p for p in probs2)


def test_hand_removed_skip_is_detected(monkeypatch):
    doc = K.small_doc()
    doc["skipped_draws"].append({"tid": "S2-0001", "seed": 990001, "r": 0, "draw_seed": 990001,
                                 "reason": "duplicate_state"})
    doc["registered_list_sha256"] = T.registered_list_sha256(doc)
    assert any("skipped draws equal: False" in p for p in T.verify_list(doc))


def test_reserve_exhaustion_and_block_problems(monkeypatch):
    lo = K.SMOKE_BLOCK["lo"]
    monkeypatch.setattr(T, "state_key", lambda s, n: ("same",))
    doc, probs, _ = T.build_list("S2", {"lo": lo, "hi": lo + 12, "source": "smoke_unregistered"}, K.SMALL_CELLS,
                                 "smoke", T.default_config("smoke"), T.VISUAL_STREAM_S2, dev_keys=set())
    assert doc is None and any("exhausted" in p or "MAX_R" in p for p in probs)
    for blk, word in (({"lo": 34700, "hi": 34800}, "overlaps"), ({"lo": 990000, "hi": 990005}, "seeds <"),
                      ({"lo": 5, "hi": 1}, "lo <= hi")):
        d, p, _ = T.build_s2("smoke", block=blk, cells=K.SMALL_CELLS)
        assert d is None and any(word in x for x in p), p


def test_scored_lists_refused_while_placeholders_undecided():
    d, p, _ = T.build_s2("scored")
    assert d is None and "placeholders undecided" in p[0] and "PH-5a" in p[0]
    d, p, _ = T.build_s2("scored", cells=K.SMALL_CELLS)
    assert d is None
    d, p, _ = T.build_s8("scored")
    assert d is None and any("G4 is not signed off" in x for x in p) and any("PH-5c" in x for x in p)
    d, p, _ = T.build_s2("smoke")
    assert d is None and "explicit" in p[0]


def test_s8_smoke_list_uses_heldout_cells_and_stream():
    doc, probs, _ = T.build_s8("smoke", block={"lo": 991000, "hi": 991040})
    assert doc is not None, probs
    assert set(doc["cells"]) == set(T.SMOKE_S8_CELLS)
    assert all(t["visual_stream"][2] == T.SMOKE_VISUAL_STREAM_S8 for t in doc["trials"])
    assert T.verify_list(doc) == []


def test_placeholder_change_after_build_is_detected(monkeypatch):
    doc = K.small_doc()
    ph = P.PLACEHOLDERS["PH-7"]
    monkeypatch.setitem(P.PLACEHOLDERS, "PH-7", P.Placeholder(ph.pid, ph.text, ph.brief, 0.6))
    assert any("placeholder snapshot" in p for p in T.verify_list(doc))


def test_list_json_round_trip_keeps_the_sha():
    doc = K.small_doc()
    back = json.loads(json.dumps(doc, indent=1, sort_keys=True))
    assert T.verify_list(back) == [] and T.registered_list_sha256(back) == doc["registered_list_sha256"]


def test_placeholder_constants_match_their_sources():
    """CAMERAS copy = render_probe.FIXED (static parse, no mujoco import); every decided flag False today."""
    txt = (REPO / "experiments" / "D47_g5_perception" / "render_probe.py").read_text()
    m = re.search(r"FIXED = \{(.*?)\}", txt, re.S)
    assert tuple(re.findall(r'"([^"]+)": \(', m.group(1))) == P.CAMERAS
    assert not any(p.decided for p in P.PLACEHOLDERS.values())
    assert P.G5_FROZEN is False and P.G4_SIGNED_OFF is False
    assert P.resolve("PH-6", "scored") == (None, "undecided") and P.resolve("PH-6", "smoke")[0] == 300
    assert copy.deepcopy(P.snapshot("smoke")) == P.snapshot("smoke")
