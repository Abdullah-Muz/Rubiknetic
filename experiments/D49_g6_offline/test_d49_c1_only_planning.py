"""D49: c1-only planning study (G4 option B). Planner and source text only; no MuJoCo, no compile, no pilot_r2 file."""
from __future__ import annotations

import json

import pytest

import c1_only_planning as C1
import g6_pipeline as PIPE

RESULT = C1.HERE / "results" / "c1_only_planning_2026-12-20.json"
REPORT = C1.HERE / "C1_ONLY_PLANNING_STUDY.md"


@pytest.fixture(scope="module")
def planners():
    return PIPE.Planner(), C1.C1Planner()


@pytest.fixture(scope="module")
def res():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_hold_enters_only_as_b_insertion_depth_and_g6_rule():
    h = C1.hold_sources()
    assert h["handoff_HOLDS_m"] == h["transit_DEPTHS_m"] == {"c1": 0.014, "straddle": 0.025}
    assert h["compile_TT_DEPTHS_uses"] >= 5 and all(h["compile_header_both_depths"])
    assert h["g6_DECLARED_HOLD"] == "c1"


def test_planner_has_no_hold_dimension(planners):
    cur, c1 = planners
    a = C1.planner_audit(cur)
    assert a["hold_word_in_signatures"] is False
    assert a["edge_element_types"] == ["int", "str"]
    assert a["turn_holders_in_graph"] == ["A"] and a["arm_tips"] == {"A": "p97", "B": "c1"}
    assert a["allowed_turn_hold_grasps_p97"] and a["allowed_turn_turner_grasps_c1_pads"]
    assert C1.hold_dependent_edges(cur.allowed) == set()
    assert c1.allowed == cur.allowed and c1.tag.endswith("-c1only")


def test_hold_dependent_edge_filter_flags_hold_keys_not_pad_family():
    pad = ("turn", "COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", 1)
    assert C1.hold_dependent_edges({pad}) == set()
    for bad in (("handoff", "A", "g", "B", "COAX-c1:straddle"), ("handoff", "A", "g", "B", 0.025),
                ("reorient", "A", "x", "y", "depth-25")):
        assert C1.hold_dependent_edges({pad, bad}) == {bad}
        assert C1.c1_only_allowed({pad, bad}) == {pad}


def test_committed_result_static_part_recomputes(res, planners):
    cur, _ = planners
    live, rec = dict(C1.hold_sources()), dict(res["hold_sources"])     # the committed result predates option B:
    assert rec.pop("g6_HOLD_BY_SEED_PARITY") == ["c1", "straddle"] and live.pop("g6_DECLARED_HOLD") == "c1"
    assert rec == live
    assert res["planner_audit"] == json.loads(json.dumps(C1.planner_audit(cur)))
    assert res["hold_dependent_edges"] == [] and res["c1_allowed_equals_current"] is True
    assert res["meta"]["cost_study_sha256"] == C1.sha256(C1.COST_STUDY)


def test_committed_result_every_solve_plannable_and_identical(res):
    assert list(res["stages"]) == list(C1.STAGES)
    for st, v in res["stages"].items():
        s = v["summary"]
        assert C1.DRAW_RANGE[0] <= s["draws"][0] <= s["draws"][1] <= C1.DRAW_RANGE[1]
        for which in ("first", "chosen"):
            a, b = s[f"{which}_current"], s[f"{which}_c1_only"]
            assert a == b and a["plannable"] == a["of"] == s["scrambles"]
            assert a["turns_all_held_by_A_p97"] and a["reorients_by_B"] == 0
            assert a["mean_a_to_b"] == pytest.approx(a["mean_b_to_a"])
            assert s[f"{which}_same_plan_all"] and s[f"{which}_matches_study_all"]
        p = s["pool"]
        assert p["candidates"] == p["plannable_current"] == p["counts_match_study"] > 0


def test_replan_sample_matches_committed_rows(res, planners):
    cur, c1 = planners
    for r in res["stages"]["L10"]["rows"][:2]:
        for which in ("first", "chosen"):
            row = r[which]
            for plan, pl in (("current", cur), ("c1_only", c1)):
                got = C1.step_profile(pl, row["moves"])
                got.pop("steps")
                assert got == row[plan]


def test_draw_range_is_enforced():
    with pytest.raises(ValueError):
        C1.check_draw({"draw_seed": 602000})
    C1.check_draw({"draw_seed": 880200})


def test_report_quotes_the_committed_numbers(res):
    text = REPORT.read_text(encoding="utf-8")
    for st in C1.STAGES:
        s = res["stages"][st]["summary"]
        for which in ("first", "chosen"):
            a = s[f"{which}_current"]
            assert f"{a['plannable']}/{a['of']}" in text and f"{a['mean_ops']:.2f}" in text
            assert f"{a['mean_a_to_b']:.2f}" in text
        assert f"{s['pool']['plannable_current']}/{s['pool']['candidates']}" in text
    for w in ("FACT", "INFERENCE", "PROPOSAL", "0.014", "0.025", "HOLD_BY_SEED_PARITY", "COAX-c1",
              "RELIABILITY_UPDATE_PR2_FINAL.md", "880000-880999"):
        assert w in text
