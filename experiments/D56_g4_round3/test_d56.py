"""Tests for D56 (round-3 proposal helpers): pass_probability.py and b_paths_check.py. No simulation."""
from __future__ import annotations

import importlib.util
import json
import re
from math import comb
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PP = _load("pass_probability")
BC = _load("b_paths_check")


# ---- pass_probability ------------------------------------------------------------------------------------------------
def test_all_pass_probability_is_p_to_the_n():
    for p in (0.5, 0.7, 0.978):
        assert PP.p_pass(10, 0, p) == pytest.approx(p ** 10)
        assert PP.p_pass(20, 0, p) == pytest.approx(p ** 20)


def test_at_most_k_failures_matches_the_binomial_sum():
    p = 0.9
    want = p ** 20 + 20 * p ** 19 * 0.1 + comb(20, 2) * p ** 18 * 0.01
    assert PP.p_pass(20, 2, p) == pytest.approx(want)
    assert PP.p_pass(20, 20, 0.3) == pytest.approx(1.0)


def test_clopper_pearson_lower_bounds_known_values():
    # x = n: closed form alpha ** (1 / n)
    assert PP.cp_lower(10, 10) == pytest.approx(0.05 ** 0.1, abs=1e-9)          # 0.7411
    assert PP.cp_lower(20, 20) == pytest.approx(0.05 ** 0.05, abs=1e-9)         # 0.8609
    # x < n: the bound solves P(X >= x | p) = 0.05
    lb = PP.cp_lower(19, 20)
    tail = sum(comb(20, j) * lb ** j * (1 - lb) ** (20 - j) for j in range(19, 21))
    assert tail == pytest.approx(0.05, abs=1e-9) and 0.75 < lb < 0.80
    assert PP.cp_lower(0, 5) == 0.0


def test_table_has_every_rule_and_rate_and_is_monotone_in_p():
    t = PP.table()
    assert [(r["n"], r["max_fail"]) for r in t["rules"]] == PP.RULES
    for r in t["rules"]:
        vals = [r["p_pass"][k] for k, _ in sorted(PP.RATES.items(), key=lambda kv: kv[1])]
        assert vals == sorted(vals)
    lbs = {(r["n"], r["max_fail"]): r["lower95_one_sided_at_weakest_pass"] for r in t["rules"]}
    assert lbs[(20, 0)] > lbs[(10, 0)] > lbs[(20, 2)]           # 20/20 says most; 18 of 20 says less than 10/10


def test_pass_probability_writes_json(tmp_path):
    out = tmp_path / "p.json"
    assert PP.main(["--out", str(out)]) == 0
    assert json.loads(out.read_text())["rules"][0]["rule"] == "at least 10 of 10 pass"


def test_c1_lower_bounds_are_labelled_by_sidedness():
    """Revision 2 (review m3): 0.478 is the two-sided 5/5 bound, 0.549 the one-sided one (same side as the LB column)."""
    assert PP.RATES["c1_5of5_lower95_two_sided"] == pytest.approx(0.025 ** 0.2, abs=5e-4)
    assert PP.RATES["c1_5of5_lower95_one_sided"] == pytest.approx(0.05 ** 0.2, abs=5e-4)
    assert PP.RATES["c1_5of5_lower95_one_sided"] == pytest.approx(PP.cp_lower(5, 5), abs=5e-4)
    t = PP.table()
    assert "two-sided" in t["sidedness"]["c1_5of5_lower95_two_sided"]
    assert "one-sided" in t["sidedness"]["lower95_one_sided_at_weakest_pass"]
    assert "fault trials" in t["assumption"]


def test_each_cell_is_rounded_once_from_the_exact_value():
    """Revision 2 (review m3): revision 1 rounded to 4 decimals and printed 3, moving three cells by 0.001."""
    t = PP.table()
    for (n, k), r in zip(PP.RULES, t["rules"]):
        for name, p in PP.RATES.items():
            assert r["p_pass_3dp"][name] == round(PP.p_pass(n, k, p), 3)
    cell = {(r["n"], r["max_fail"]): r["p_pass_3dp"] for r in t["rules"]}
    assert cell[(20, 0)]["round_0.80"] == 0.012
    assert cell[(20, 2)]["round_0.95"] == 0.925
    assert cell[(20, 2)]["s6_c1_core_rotation"] == 0.982


def test_c1_predictive_matches_the_closed_forms():
    """Review M1: tour level Beta(6, 1) -> 6 / (6 + m); op level Beta(142, 1) per op -> 142 / (142 + 28.3 m)."""
    pr = PP.predictive()
    for key, m in (("R3_10of10", 10), ("20of20", 20), ("R3_10of10_and_scored_30of30", 40), ("scored_30of30", 30)):
        assert pr[key]["tour_level"] == pytest.approx(6 / (6 + m), abs=1e-6)
        assert pr[key]["op_level"] == pytest.approx(142 / (142 + 28.3 * m), abs=1e-6)
    assert 0.37 < pr["R3_10of10"]["tour_level"] < 0.38 and 0.33 < pr["R3_10of10"]["op_level"] < 0.34
    assert 0.11 < pr["R3_10of10_and_scored_30of30"]["op_level"] < pr["R3_10of10_and_scored_30of30"]["tour_level"] < 0.14
    assert pr["label"] == "INFERENCE" and "post hoc" in pr["prior"]


# ---- b_paths_check: classification and plan checks on synthetic inputs -----------------------------------------------
def test_patch_paths_and_classification():
    text = "+++ b/experiments/E9_scored_g4/scored_list.py\n+++ b/tests/x.py\n--- a/y\n+++ b/src/rubiknetic/cube_logic/a.py\n"
    paths = BC.patch_paths(text)
    assert paths == ["experiments/E9_scored_g4/scored_list.py", "src/rubiknetic/cube_logic/a.py", "tests/x.py"]
    r = BC.classify("src/rubiknetic/cube_logic/a.py", ["src/rubiknetic/cube_logic"], ["src/rubiknetic/cube_logic"])
    assert r["g4_frozen_pending"] and r["controller_path"]
    r = BC.classify("src/rubiknetic/cube_logic_x.py", ["src/rubiknetic/cube_logic"], [])
    assert not r["g4_frozen_pending"]                                  # prefix must end at a path separator


def _plan(ops):
    return {"plan_cost": [1, 0], "fail": None, "ops": ops}


GOOD_OPS = [
    {"op": "b_receive", "plan": {"line_min": {"c1": {}, "straddle": {}}, "thresholds": {}}},
    {"op": "a_receive", "plan": {"qB": {"c1": [], "straddle": []},
                                 "chosen": {"worst_class": {"c1": "x", "straddle": "x"}}}},
    {"op": "carry", "plan": {"chosen": {"stand_per_depth": {"c1": {}, "straddle": {}}}}},
    {"op": "turn", "plan": {}},
]


def test_plan_check_accepts_both_depth_plans_and_counts_ops():
    r = BC.check_plan(_plan(GOOD_OPS))
    assert r["problems"] == [] and r["ops"] == 4 and r["kinds"]["turn"] == 1


@pytest.mark.parametrize("i,key", [(0, "line_min"), (1, "qB"), (2, "chosen")])
def test_plan_check_flags_a_single_depth_result(i, key):
    ops = json.loads(json.dumps(GOOD_OPS))
    if key == "chosen":
        ops[i]["plan"]["chosen"]["stand_per_depth"].pop("straddle")
    else:
        ops[i]["plan"][key].pop("straddle")
    assert BC.check_plan(_plan(ops))["problems"]


def test_plan_check_counts_pre_stand_gate_carries_without_flagging():
    ops = json.loads(json.dumps(GOOD_OPS))
    del ops[2]["plan"]["chosen"]["stand_per_depth"]
    r = BC.check_plan(_plan(ops))
    assert r["problems"] == [] and r["carries_before_stand_gate"] == 1


def test_plan_check_flags_a_hold_field_but_not_thresholds():
    assert BC.check_plan({**_plan(GOOD_OPS), "meta": {"hold": "c1"}})["problems"]
    assert not BC.check_plan({**_plan(GOOD_OPS), "meta": {"thresholds": 1}})["problems"]


# ---- b_paths_check on the repository (static reads only) -------------------------------------------------------------
def test_repository_checks_hold():
    res = BC.run_all()
    assert res["paths"]["ok"] and res["paths"]["n_controller"] == 0
    assert res["planner"]["ok"]
    assert res["executor"]["ok"] and res["executor"]["kinds"].get("HO.HOLDS[hold]", 0) >= 2
    assert res["plans"]["ok"] and res["all_ok"]


PATCH_V2 = HERE / "patches" / "B01_c1_only_scoring_v2.patch"


@pytest.mark.parametrize("patch", [BC.PATCH, PATCH_V2], ids=["v1", "v2"])
def test_patch_touches_no_controller_or_compiler_file(patch):
    paths = BC.patch_paths(patch.read_text(encoding="utf-8"))
    assert paths and not any(re.search(r"seq_tour|handoff|signals|two_arm|compile|planner|graph\.py", p) for p in paths)
    assert "experiments/E9_scored_g4/pilot_r3/make_trials.py" in paths
    assert not any(p.startswith("experiments/E9_scored_g4/pilot_r2/") for p in paths)


@pytest.mark.parametrize("patch", [BC.PATCH, PATCH_V2], ids=["v1", "v2"])
def test_patch_is_lf_only(patch):
    assert b"\r\n" not in patch.read_bytes()


def test_v2_touches_v1_files_plus_the_verdict_test_only():
    """v2 adds tests/test_g4_verdict.py (scored fixtures made c1-only; G4-frozen test) and the D-3 builder's test (its
    assertion about the old parity rule); neither is a controller path."""
    v1 = BC.patch_paths(BC.PATCH.read_text(encoding="utf-8"))
    v2 = BC.patch_paths(PATCH_V2.read_text(encoding="utf-8"))
    assert v2 == sorted(v1 + ["tests/test_g4_verdict.py",
                              "experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py"])
    res = BC.check_paths(PATCH_V2.read_text(encoding="utf-8"))
    assert res["ok"] and res["n_controller"] == 0


def test_v2_uses_scored_holds_in_the_report_and_guards_the_r3_block():
    """Review m1 (criteria SCORED_HOLDS used by the per_hold report) and m2 (seed guard = P-208 (2) block only)."""
    text = PATCH_V2.read_text(encoding="utf-8")
    assert "+def hold_counts(" in text and '"per_hold": hold_counts(' in text
    assert "-                    \"per_hold\": {h: sum(r[\"info\"].get(\"hold\") == h for r in clean) for h in HOLDS}," in text
    assert "+R3_SEEDS = tuple(range(28163, 28173))" in text
