"""Tests for the G5 -> G6 interface adapter (``perception.g6_adapter``; D47 step 11 item 2, UNSCORED, 2026-12-19).

The G6 side is represented by ``tests/fixtures/g5_g6_interface_fixtures.json``, generated from the G6 offline tools'
own code (worktree ``Rubiknetic_wt_g6_offline_tools``, head recorded in the fixture; generator source embedded in the
fixture). No G6 module is imported here (no cross-branch import in committed code)."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from rubiknetic.cube_logic import GeometricCube, random_scramble
from rubiknetic.cube_logic.notation import parse
from rubiknetic.cube_solve.facelets import FACELET_POSITION
from rubiknetic.perception import g6_adapter as GA
from rubiknetic.perception.facelets import CENTRE_INDICES, UNKNOWN, from_geometric
from rubiknetic.perception.fusion import FusionConfig, _decide, fuse

FIX = json.loads((Path(__file__).parent / "fixtures" / "g5_g6_interface_fixtures.json").read_text())


def _reading(state, label="KNOWN", code="all_facelets_read_legal", source="fused", facelets=None):
    return SimpleNamespace(label=label, state=state, reason_code=code, source=source,
                           facelets=list(facelets or state or "?" * 54))


def _perception_state(moves: str) -> str:
    return "".join(from_geometric(GeometricCube().apply_all(list(parse(moves)))))


def test_own_g6_order_equals_the_g6_fixture_and_cube_solve_layout():
    assert [[f, list(p)] for f, p in GA.G6_FACELET_ORDER] == FIX["g6_facelet_position"]
    assert tuple(GA.G6_FACELET_ORDER) == tuple(FACELET_POSITION)
    assert FIX["g6_worktree_head"] and len(FIX["cases"]) == 12


def test_known_reading_maps_to_the_g6_cubie_and_facelet_representation():
    for c in FIX["cases"]:
        inp = GA.from_reading(_reading(_perception_state(c["moves"])))
        assert inp.status == "KNOWN"
        assert inp.cubie == c["physical_cubie"], c["seed"]
        assert inp.facelets_g6 == c["physical_facelets_g6"], c["seed"]
        assert GA.solve_gate(inp)["action"] == "SOLVE"
        assert inp.require_known() == c["physical_cubie"]


def test_recolouring_path_matches_g6_recolour_record():
    statuses = set()
    for c in FIX["cases"]:
        inp = GA.from_reading(_reading(_perception_state(c["moves"])))
        r = GA.recoloured_logical_state(inp, c["scramble_x"])
        assert r["status"] == c["recolour_status"], c["seed"]
        assert r["logical_state"] == c["logical_final"], c["seed"]
        assert r["colour_solved"] == c["colour_solved"]
        statuses.add(r["status"])
    assert statuses == {"COLOUR_SOLVED", "NOT_COLOUR_SOLVED"}


def test_unknown_reading_propagates_as_none_and_stops_the_solve():
    c = FIX["cases"][1]
    inp = GA.from_reading(_reading(None, label="UNKNOWN", code="too_many_unknown"))
    assert inp.status == "UNKNOWN" and inp.cubie is None and inp.facelets_g6 is None
    f = inp.record_fields()
    assert f["camera_observed_state"] is None and f["camera_status"] == "UNKNOWN"
    # G6's own recolouring treats a None final state as NOT_CHECKABLE (fixture from the G6 code), and so does the
    # adapter's recolouring path: an UNKNOWN never becomes a colour-solved / not-solved verdict
    assert c["recolour_status_if_final_unknown"] == "NOT_CHECKABLE"
    assert GA.recoloured_logical_state(inp, c["scramble_x"])["status"] == "NOT_CHECKABLE"
    assert GA.solve_gate(inp)["action"] == "STOP"
    with pytest.raises(GA.UnknownStateError):
        inp.require_known()


def test_adapter_never_completes_or_guesses():
    T = _perception_state(FIX["cases"][5]["moves"])
    one_unread = T[:7] + UNKNOWN + T[8:]
    st, why, _ = _decide(list(one_unread), 8)
    assert st == T and why == "completed_by_legality"       # the estimator could complete it uniquely ...
    for r in (_reading(None, label="UNKNOWN", code="ambiguous", facelets=one_unread),   # ... but if it said UNKNOWN
              _reading(one_unread, label="KNOWN"),                                    # or left a "?" in a KNOWN state
              _reading(T[:53], label="KNOWN"),                                        # or a malformed state
              _reading(T.replace("U", "X", 1), label="KNOWN")):                       # or a non-face letter
        inp = GA.from_reading(r)
        assert inp.status == "UNKNOWN" and inp.cubie is None and GA.solve_gate(inp)["action"] == "STOP"


def test_illegal_known_state_is_rejected():
    T = list(_perception_state(FIX["cases"][2]["moves"]))
    a, b = next((i, j) for i in range(54) for j in range(i + 1, 54)
                if i not in CENTRE_INDICES and j not in CENTRE_INDICES and T[i] != T[j])
    T[a], T[b] = T[b], T[a]                                   # two stickers swapped: not a legal cube
    inp = GA.from_reading(_reading("".join(T)))
    assert inp.status == "UNKNOWN" and inp.reason == "known_label_illegal_state"


def test_fusion_unknown_reaches_g6_as_unknown():
    T = "".join(from_geometric(GeometricCube().apply_all(list(random_scramble(25, 5300)))))
    W = "".join(from_geometric(GeometricCube().apply_all(list(random_scramble(25, 5301)))))

    def est(s, label="KNOWN", code="all_facelets_read_legal"):
        return SimpleNamespace(facelets=list(s), reason=["ok"] * 54, label=label, state=s, reason_code=code)

    fr = fuse(est(T), est(W), FusionConfig())                 # two views that disagree: fusion_conflict
    assert fr.label == "UNKNOWN"
    inp = GA.from_reading(fr)
    assert inp.status == "UNKNOWN" and inp.source == "none" and GA.solve_gate(inp)["action"] == "STOP"
    ok = GA.from_reading(fuse(est(T), est(T), FusionConfig()))
    assert ok.status == "KNOWN" and ok.source == "fused"


def test_real_pose_plumbing_reading_converts():
    """The fused KNOWN reading of the step-11 plumbing run (solved home assembly) converts to the solved record."""
    p = Path(__file__).resolve().parents[1] / "experiments" / "D47_g5_perception" / \
        "results_real_pose_tour28146_h1test.json"
    rec = json.loads(p.read_text())["handoffs"][0]
    assert rec["fused"]["outcome"] == "identified"
    inp = GA.from_reading(_reading(rec["view2"]["truth_facelets"], code=rec["fused"]["reason"]))
    assert inp.cubie == {"cp": list(range(8)), "co": [0] * 8, "ep": list(range(12)), "eo": [0] * 12}
    v2 = GA.from_reading(_reading(None, label="UNKNOWN", code=rec["view2"]["reason"], source="estimate"))
    assert GA.solve_gate(v2)["action"] == "STOP"
