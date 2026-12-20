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


def test_patch_touches_no_controller_or_compiler_file():
    paths = BC.patch_paths(BC.PATCH.read_text(encoding="utf-8"))
    assert paths and not any(re.search(r"seq_tour|handoff|signals|two_arm|compile|planner|graph\.py", p) for p in paths)
    assert "experiments/E9_scored_g4/pilot_r3/make_trials.py" in paths
    assert not any(p.startswith("experiments/E9_scored_g4/pilot_r2/") for p in paths)


def test_patch_is_lf_only():
    assert b"\r\n" not in BC.PATCH.read_bytes()
