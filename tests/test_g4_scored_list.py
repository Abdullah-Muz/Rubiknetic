"""Tests for experiments/E9_scored_g4/scored_list.py, the rules of the registered scored G4 list (pre-review B4; draft
§3.2-§4, §7.6; NOT IN FORCE). No simulation, no plan compiling: plans are small synthetic JSON files whose op kinds
are all the rules read. Seeds are in the decided block 33000-33999 (P-183 D3); every other rule parameter used here is
a synthetic test value passed as `rules`, not a decision.
"""
from __future__ import annotations

import copy
import importlib
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
SL = importlib.import_module("experiments.E9_scored_g4.scored_list")
R = importlib.import_module("experiments.E9_scored_g4.run")
C = importlib.import_module("experiments.E9_scored_g4.criteria")

# plan op kinds: 0 turn, 1 b_receive, 2 a_receive, 3 turn, 4 b_receive, 5 a_receive, 6 turn
KINDS = ["turn", "b_receive", "a_receive", "turn", "b_receive", "a_receive", "turn"]
FIRST = {"TF1": 1, "TF2": 1, "TF3": 3, "TF4": 3, "TF5": 1}      # D7: first op of the kind after the first turn
FAULTS = ["TF1", "TF2", "TF3", "TF4", "TF5"]
RULES = {**SL.current_rules(), "n_fault_per_tf": 2, "hold_by_seed_parity": {"even": "c1", "odd": "straddle"},
         "seed_sub_blocks": {"G4-1": [33000, 33019], **{f"G4-{i + 2}": [33500 + 2 * i, 33501 + 2 * i]
                                                         for i in range(5)}},
         "rerun_seeds": [33000, 33001], "d6_count_source": "manifest",
         "skipped_draw_reasons": {"not_plannable": "excluded", "compile_failure": "compile_failure",
                                  "no_eligible_fault_op": None}}


def _rules(**over):
    return {**RULES, **over}


def _plan(root: Path, name: str, kinds=KINDS) -> str:
    p = root / "plans" / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"meta": {}, "ops": [{"op": k} for k in kinds], "fail": None}))
    return f"plans/{name}.json"


def _trial(root, exp, seed, fault=None, r=0):
    return {"exp": exp, "tid": f"tour_{seed}", "seed": seed, "hold": "c1" if seed % 2 == 0 else "straddle",
            "sequence": "U", "plan": _plan(root, f"seq_{seed}_{r}"), "fault": fault,
            "fault_op": FIRST[fault] if fault else None, "scored": True, "draw_seed": seed + 500000 + 1000 * r,
            "r": r}


def _list(root: Path) -> dict:
    trials = [_trial(root, "G4-1", 33000 + i) for i in range(20)]
    for i, f in enumerate(FAULTS):
        trials += [_trial(root, f"G4-{i + 2}", 33500 + 2 * i, f), _trial(root, f"G4-{i + 2}", 33501 + 2 * i, f)]
    return {"mode": "scored", "config": {}, "skipped_draws": [], "trials": trials,
            "selfcheck_rerun": ["G4-1/tour_33000", "G4-1/tour_33001"]}


@pytest.fixture
def lst(tmp_path):
    return tmp_path, _list(tmp_path)


def _probs(root, doc, **over):
    return SL.list_problems(doc, root, _rules(**over))


def test_valid_list_passes_with_every_rule_decided(lst):
    root, doc = lst
    assert SL.undecided(RULES) == []
    assert _probs(root, doc) == []


def test_registered_rules_are_undecided_and_named():
    """Nothing is guessed: each undecided parameter is None and names the decision it waits for."""
    for k in ("N_FAULT_PER_TF", "HOLD_BY_SEED_PARITY", "SEED_SUB_BLOCKS", "RERUN_SEEDS", "D6_COUNT_SOURCE",
              "SKIPPED_DRAW_REASONS"):
        assert getattr(SL, k) is None, k
    und = SL.undecided()
    assert [u.split(":")[0] for u in und] == ["n_fault_per_tf", "hold_by_seed_parity", "seed_sub_blocks",
                                              "rerun_seeds", "d6_count_source", "skipped_draw_reasons"]
    for u, ref in zip(und, ("brief #11", "brief #12", "brief #12", "brief #12", "N-R3-8", "N-R3-8")):
        assert ref in u
    assert SL.undecided(_rules(d6_count_source="cli", skipped_draw_reasons=None)) == []


def test_decided_values_and_copies():
    assert SL.SCORED_SEED_RANGE == C.SCORED_SEED_RANGE == (33000, 33999)          # P-183 D3
    assert SL.N_CLEAN == C.N_CLEAN == 2 * C.N_CLEAN_PER_HOLD == 20                 # P-183 D2
    assert SL.EXCLUSION_STOP_FRACTION == C.EXCLUSION_STOP_FRACTION == 0.05         # P-183 D6
    assert SL.N_FAULT_MIN == C.N_FAULT_MIN and SL.N_FAULT_PER_TF == C.N_FAULT_PER_TF
    assert SL.FAULT_OP_KIND == C.FAULT_OP_KIND == R.FAULT_OP_KIND and SL.HOLDS == C.HOLDS == R.HOLDS
    assert SL.SCORED_EXP_FAULT == R.SCORED_EXP_FAULT
    assert {b: f for b, f in SL.SCORED_EXP_FAULT.items() if f} == {v: k for k, v in C.FAULT_BLOCK.items()}
    assert (SL.DRAW_OFFSET, SL.DRAW_STEP) == (C.DRAW_OFFSET, C.DRAW_REPLACEMENT_STEP)


def test_first_eligible_op_agrees_with_criteria():
    rec = {"ops": [k + (":U" if k == "turn" else "") for k in KINDS]}
    for f in FAULTS:
        assert SL.first_eligible_fault_op(KINDS, f) == C.first_eligible_fault_op(rec, f) == FIRST[f]
    assert SL.first_eligible_fault_op(["b_receive", "turn"], "TF1") is None


def _has(probs, prefix, text=""):
    return any(p.startswith(prefix) and text in p for p in probs)


def test_r1_seed_range(lst):
    root, doc = lst
    doc["trials"][0]["seed"] = 32999
    assert _has(_probs(root, doc), "R1 G4-1/tour_33000", "outside the scored block 33000-33999")


def test_r2_block_sizes_and_conditions(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    d["trials"] = d["trials"][1:]
    assert _has(_probs(root, d), "R2: G4-1 has 19 trials, registered 20")
    assert _has(_probs(root, doc, n_fault_per_tf=3), "R2: G4-2 has 2 trials, registered 3")
    assert not _has(_probs(root, d, n_fault_per_tf=None), "R2: G4-2")    # undecided n: fault sizes not checked
    d = copy.deepcopy(doc)
    d["trials"][-1]["exp"] = "G4-9"
    assert _has(_probs(root, d), "R2: G4-9 is not a scored condition")
    d = copy.deepcopy(doc)
    d["trials"][20]["fault"] = "TF2"
    assert _has(_probs(root, d), "R2 G4-2/tour_33500", "registers 'TF1'")
    assert _has(_probs(root, doc, n_fault_per_tf=1), "rule R2: n_fault_per_tf 1")   # below the §4 floor


def test_r3_hold_balance_and_r4_parity(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    d["trials"][1]["hold"] = "c1"                                     # 11 c1 / 9 straddle; seed 33001 is odd
    probs = _probs(root, d)
    assert _has(probs, "R3: G4-1 holds {'c1': 11, 'straddle': 9}") and _has(probs, "R4 G4-1/tour_33001")
    assert _has(_probs(root, d, hold_by_seed_parity=None), "R3: G4-1")
    assert not _has(_probs(root, d, hold_by_seed_parity=None), "R4")
    probs = _probs(root, doc, hold_by_seed_parity={"even": "straddle", "odd": "c1"})
    assert sum(p.startswith("R4 ") for p in probs) == 30 and not _has(probs, "R3")


def test_r5_seed_sub_blocks(lst):
    root, doc = lst
    sub = copy.deepcopy(RULES["seed_sub_blocks"])
    sub["G4-1"] = [33000, 33018]
    assert _has(_probs(root, doc, seed_sub_blocks=sub), "R5 G4-1/tour_33019", "outside the G4-1 sub-block")
    sub["G4-1"] = [32000, 33019]
    assert _has(_probs(root, doc, seed_sub_blocks=sub), "rule R5: sub-block G4-1")


def test_r6_d7_first_eligible_fault_op(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    d["trials"][20]["fault_op"] = 4                                   # a later b_receive (TF1)
    assert _has(_probs(root, d), "R6 G4-2/tour_33500", "not the first eligible operation 1")
    d = copy.deepcopy(doc)
    d["trials"][24]["plan"] = _plan(root, "no_turn_after", ["turn", "b_receive", "a_receive"])   # TF3: no later turn
    assert _has(_probs(root, d), "R6 G4-4/tour_33504", "no turn operation after its first turn")
    d["trials"][24]["plan"] = "plans/missing.json"
    assert _has(_probs(root, d), "R6 G4-4/tour_33504", "unreadable")


def test_r7_skipped_draws_listed_exactly(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    d["trials"][3]["r"] = 2                                           # trial took its third draw
    assert _has(_probs(root, d), "R7: seed 33003: draws r=[0, 1] were skipped but are not listed")
    d["skipped_draws"] = [{"seed": 33003, "r": 0, "reason": "not_plannable"},
                          {"seed": 33003, "r": 1, "reason": "no_eligible_fault_op",
                           "draw_seed": 33003 + 500000 + 1000}]
    assert _probs(root, d) == []                                      # 1 D6-counted of 32 draws
    bad = copy.deepcopy(d)
    bad["skipped_draws"].append({"seed": 33004, "r": 0, "reason": "not_plannable"})   # trial 33004 took r = 0
    assert _has(_probs(root, bad), "R7: seed 33004", "not draws before a trial's draw r=0")
    bad = copy.deepcopy(d)
    bad["skipped_draws"][0]["reason"] = "too_hard"
    assert _has(_probs(root, bad), "R7: skipped-draw reasons ['too_hard'] are not in the registered vocabulary")
    assert not _has(_probs(root, bad, d6_count_source="cli", skipped_draw_reasons=None), "R7")   # N-R3-8 b
    bad = copy.deepcopy(d)
    bad["skipped_draws"][1]["draw_seed"] += 1
    assert _has(_probs(root, bad), "R7: skipped draw 1: draw_seed")
    bad["skipped_draws"] = [{"seed": 33003}]
    assert _has(_probs(root, bad), "R7: skipped draw 0")


def test_r8_d6_stop_rule(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    d["trials"][0]["r"] = d["trials"][1]["r"] = 1
    d["skipped_draws"] = [{"seed": 33000, "r": 0, "reason": "not_plannable"},
                          {"seed": 33001, "r": 0, "reason": "compile_failure"}]
    assert _has(_probs(root, d), "R8: 2 of 32 draws", "does not freeze (P-183 D6)")    # 6.25 % > 5 %
    d["skipped_draws"][1]["reason"] = "no_eligible_fault_op"                            # registered as not counted
    assert _probs(root, d) == []                                                         # 1 / 32 = 3.1 %
    assert SL.d6_counts(d["skipped_draws"], RULES) == {"excluded": 1, "compile_failures": 0, "not_counted": 1,
                                                       "unknown_reasons": []}
    assert SL.d6_counts(d["skipped_draws"], _rules(d6_count_source="cli")) is None


def test_r9_rerun_keys(lst):
    root, doc = lst
    assert SL.rerun_keys(doc) == ["G4-1/tour_33000", "G4-1/tour_33001"]
    d = copy.deepcopy(doc)
    del d["selfcheck_rerun"]
    assert SL.rerun_keys(d) is None and _has(_probs(root, d), "R9: selfcheck_rerun None")
    assert not _has(_probs(root, d, rerun_seeds=None), "R9")          # nothing registered, rule undecided
    d["selfcheck_rerun"] = ["G4-1/tour_33000", "G4-1/tour_33002"]
    assert _has(_probs(root, d), "R9: selfcheck_rerun seeds [33000, 33002] != the registered re-run seeds")
    d["selfcheck_rerun"] = ["G4-1/tour_39999"]
    assert _has(_probs(root, d), "R9: selfcheck_rerun names ['G4-1/tour_39999']")


def test_not_a_scored_list(lst):
    root, doc = lst
    assert _has(_probs(root, dict(doc, mode="smoke")), "the list is not a scored list")
    assert _has(_probs(root, dict(doc, trials=[])), "the list has no trials")


def test_main_reports_undecided_and_problems(lst, capsys):
    root, doc = lst
    f = root / "scored_trials.json"
    f.write_text(json.dumps(doc))
    assert SL.main([str(f), "--plan-root", str(root)]) == 1           # the registered rules are undecided
    out = capsys.readouterr().out
    assert "brief #11" in out and "problems: none" in out
    assert SL.main([str(root / "none.json")]) == 1


def test_runner_refuses_a_scored_list_with_undecided_rules(lst):
    root, doc = lst
    probs = R.scored_list_problems(doc, root)
    assert len([p for p in probs if p.startswith("undecided: ")]) == 6
    assert [p for p in probs if not p.startswith("undecided: ")] == []
