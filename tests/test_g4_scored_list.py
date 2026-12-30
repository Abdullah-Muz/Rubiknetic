"""Tests for experiments/E9_scored_g4/scored_list.py, the rules of the registered scored G4 list (pre-review B4; draft
§3.2-§4, §7.6; NOT IN FORCE). No simulation, no plan compiling: plans are small synthetic JSON files whose op kinds
are all the rules read. Seeds are in the decided block 33000-33999 (P-183 D3). RULES are the registered rules (every
parameter decided by P-187); variants passed as `rules` are synthetic test values, not decisions.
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
RULES = SL.current_rules()                      # the registered rules (P-187; R10 G4 review 1 NR2)
# R10 compile provenance: synthetic test values (not a real compile commit or note)
TAG, NOTE, COMMIT = "k8-x568-sg10", "test compile", "a" * 40
PROV = {"compiler_commit": COMMIT, "allowed_set": SL.ALLOWED_SET_LABEL,
        "args": {**SL.COMPILE_ARGS, "allowed_tag": TAG, "note": NOTE}}


def _rules(**over):
    return {**RULES, **over}


def _plan_doc(kinds=KINDS, draw_seed=None, moves="U") -> dict:
    """A synthetic compiled plan: op kinds plus the meta and gate R10 reads (compile_batch writes the same keys)."""
    return {"meta": {"moves": moves, "allowed": TAG, "seed": draw_seed, "note": NOTE},
            "ops": [{"op": k} for k in kinds], "fail": None, "carry_stand_gate_mm": 10.0}


def _plan(root: Path, name: str, kinds=KINDS, draw_seed=None) -> str:
    p = root / "plans" / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(_plan_doc(kinds, draw_seed)))
    return f"plans/{name}.json"


def _trial(root, exp, seed, fault=None, r=0):
    ds = seed + 500000 + 1000 * r
    return {"exp": exp, "tid": f"tour_{seed}", "seed": seed, "hold": "c1",
            "sequence": "U", "plan": _plan(root, f"seq_{seed}_{r}", draw_seed=ds), "fault": fault,
            "fault_op": FIRST[fault] if fault else None, "scored": True, "draw_seed": ds, "r": r}


def _list(root: Path) -> dict:
    trials = [_trial(root, "G4-1", 33000 + i) for i in range(20)]
    for i, f in enumerate(FAULTS):
        trials += [_trial(root, f"G4-{i + 2}", 33500 + 2 * i, f), _trial(root, f"G4-{i + 2}", 33501 + 2 * i, f)]
    return {"mode": "scored", "config": {}, "skipped_draws": [], "trials": trials,
            "selfcheck_rerun": ["G4-1/tour_33000", "G4-1/tour_33001"],
            "compile_provenance": {f"{t['exp']}/{t['tid']}": copy.deepcopy(PROV) for t in trials}}


def _evidence(reason, fault=None, kinds=None):
    """R10 evidence of a skip reason (synthetic hash and fail dict)."""
    return {"not_plannable": {"result": "not_plannable"},
            "compile_failure": {"result": "compile_failure", "fail": {"step": 2, "kind": "carry", "why": "x"},
                                "plan_sha256": "0" * 64},
            "no_eligible_fault_op": {"result": "no_eligible_fault_op", "fault": fault, "op_kinds": kinds,
                                     "plan_sha256": "1" * 64}}[reason]


@pytest.fixture
def lst(tmp_path):
    return tmp_path, _list(tmp_path)


def _probs(root, doc, **over):
    return SL.list_problems(doc, root, _rules(**over))


def test_valid_list_passes_with_every_rule_decided(lst):
    root, doc = lst
    assert SL.undecided(RULES) == []
    assert _probs(root, doc) == []


def test_registered_rules_are_the_p187_decisions():
    """P-187: #11 a, #12 a, #13 a, N-R3-8 a. Every rule R1-R9 is decidable: nothing is undecided."""
    assert SL.N_FAULT_PER_TF == C.N_FAULT_PER_TF == 2                                          # #11 a
    assert SL.HOLD_BY_SEED_PARITY == {"even": "c1", "odd": "c1"}                               # P-NEW-B (was #12 a)
    assert set(SL.HOLD_BY_SEED_PARITY.values()) == set(SL.SCORED_HOLDS) == set(C.SCORED_HOLDS) == {"c1"}
    assert set(SL.SCORED_HOLDS) <= set(SL.HOLDS) == set(R.HOLDS)                               # hold spelling
    assert SL.SEED_SUB_BLOCKS == {"G4-1": [33000, 33019], "G4-2": [33500, 33501], "G4-3": [33502, 33503],
                                  "G4-4": [33504, 33505], "G4-5": [33506, 33507], "G4-6": [33508, 33509]}
    assert SL.RERUN_SEEDS == [33000, 33001]
    assert SL.D6_COUNT_SOURCE == "manifest"                                                    # N-R3-8 a
    assert SL.SKIPPED_DRAW_REASONS == {"not_plannable": "excluded", "compile_failure": "compile_failure",
                                       "no_eligible_fault_op": "excluded"}    # #13 a counted; P-188 X-1 a
    assert SL.undecided() == [] and SL.rule_value_problems(RULES) == []
    # the sub-blocks hold exactly each block's size; fault sub-blocks follow the §4 order TF1..TF5
    for b, f in SL.SCORED_EXP_FAULT.items():
        lo, hi = SL.SEED_SUB_BLOCKS[b]
        assert hi - lo + 1 == (SL.N_CLEAN if f is None else SL.N_FAULT_PER_TF)
    assert [SL.SEED_SUB_BLOCKS[f"G4-{k + 1}"][0] for k in range(1, 6)] == [33500, 33502, 33504, 33506, 33508]
    # the rules' copy is a copy
    r = SL.current_rules()
    r["seed_sub_blocks"]["G4-1"][0] = 0
    assert SL.SEED_SUB_BLOCKS["G4-1"] == [33000, 33019]


def test_undecided_parameters_are_named():
    """The mechanism stays: a parameter set back to None is named with the decision it waits for, never guessed."""
    none = dict(n_fault_per_tf=None, hold_by_seed_parity=None, seed_sub_blocks=None, rerun_seeds=None,
                d6_count_source=None, skipped_draw_reasons=None)
    und = SL.undecided(_rules(**none))
    assert [u.split(":")[0] for u in und] == ["n_fault_per_tf", "hold_by_seed_parity", "seed_sub_blocks",
                                              "rerun_seeds", "d6_count_source", "skipped_draw_reasons"]
    for u, ref in zip(und, ("brief #11", "brief #12", "brief #12", "brief #12", "N-R3-8", "N-R3-8")):
        assert ref in u
    assert SL.undecided(_rules(d6_count_source="cli", skipped_draw_reasons=None)) == []


def test_decided_values_and_copies():
    assert SL.SCORED_SEED_RANGE == C.SCORED_SEED_RANGE == (33000, 33999)          # P-183 D3
    assert SL.N_CLEAN == C.N_CLEAN == len(C.SCORED_HOLDS) * C.N_CLEAN_PER_HOLD == 20   # P-183 D2, P-NEW-B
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


def test_r3_scored_holds_and_r4_parity(lst):
    """P-NEW-B: every scored trial is c1; a straddle trial breaks R3 (not a scored hold) and R4 (parity maps to c1)."""
    root, doc = lst
    d = copy.deepcopy(doc)
    d["trials"][1]["hold"] = "straddle"                               # 19 c1 + 1 straddle
    probs = _probs(root, d)
    assert _has(probs, "R3: G4-1 holds {'c1': 19} of 20") and _has(probs, "R4 G4-1/tour_33001")
    assert _has(_probs(root, d, hold_by_seed_parity=None), "R3: G4-1")
    assert not _has(_probs(root, d, hold_by_seed_parity=None), "R4")
    assert _has(_probs(root, doc, hold_by_seed_parity={"even": "c1", "odd": "straddle"}),
                "rule R4: hold_by_seed_parity")                       # the old P-187 #12 a rule is refused
    assert _probs(root, doc) == []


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
    probs = _probs(root, d, compile_provenance=None)                  # R7/R8 only (R10: test_r10_*)
    assert len(probs) == 1 and _has(probs, "R8: 2 of 32 draws", "does not freeze")   # both count toward D6 (#13 a)
    assert _probs(root, d, skipped_draw_reasons={**RULES["skipped_draw_reasons"], "no_eligible_fault_op": None},
                  compile_provenance=None) == []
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
    assert _has(_probs(root, d), "R8: 2 of 32 draws", "does not freeze (P-183 D6, P-187 #13 a)")    # 6.25 % > 5 %
    d["skipped_draws"][1]["reason"] = "no_eligible_fault_op"                            # #13 a: counted too
    assert _has(_probs(root, d), "R8: 2 of 32 draws")
    assert SL.d6_counts(d["skipped_draws"], RULES) == {"excluded": 2, "compile_failures": 0,
                                                       "separate": {}, "d6_total": 2,
                                                       "not_counted": 0, "unknown_reasons": []}
    assert _has(_probs(root, d), "R8: 2 of 32 draws counted toward D6 (2 excluded, 0 compile failures; 6.")
    d["trials"][1]["r"] = 0
    d["skipped_draws"] = d["skipped_draws"][:1]
    assert _probs(root, d, compile_provenance=None) == []                                # 1 / 31 = 3.2 %
    nv = _rules(skipped_draw_reasons={**RULES["skipped_draw_reasons"], "no_eligible_fault_op": None})
    assert SL.d6_counts([{"seed": 1, "r": 0, "reason": "no_eligible_fault_op"}], nv)["not_counted"] == 1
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
    assert SL.main([str(f), "--plan-root", str(root)]) == 0           # every rule decided (P-187), no problem
    out = capsys.readouterr().out
    assert "undecided: none" in out and "problems: none" in out
    doc["trials"][0]["seed"] = 32999
    f.write_text(json.dumps(doc))
    assert SL.main([str(f), "--plan-root", str(root)]) == 1
    assert "R1 G4-1/tour_33000" in capsys.readouterr().out
    assert SL.main([str(root / "none.json")]) == 1


def test_runner_accepts_a_list_meeting_the_registered_rules(lst):
    root, doc = lst
    assert R.scored_list_problems(doc, root) == []
    d = copy.deepcopy(doc)
    d["trials"][21]["hold"] = "straddle"                              # P-NEW-B: a straddle fault trial
    probs = R.scored_list_problems(d, root)
    assert _has(probs, "R4 G4-2/tour_33501") and _has(probs, "R3: G4-2")


def test_no_eligible_fault_op_draw_is_a_counted_skip(lst):
    """P-187 #13 a: a fault draw without an operation of its kind after the first turn is skipped (r + 1), listed as
    no_eligible_fault_op, and counted toward D6's 5 %."""
    root, doc = lst
    d = copy.deepcopy(doc)
    t = d["trials"][24]                                               # G4-4 (TF3) seed 33504
    t["plan"] = _plan(root, "no_turn_after", ["turn", "b_receive", "a_receive"])
    assert _has(_probs(root, d), "R6 G4-4/tour_33504", "no_eligible_fault_op, take r + 1")
    t.update(plan=_plan(root, "seq_33504_1", draw_seed=33504 + 500000 + 1000), r=1, draw_seed=33504 + 500000 + 1000)
    d["skipped_draws"] = [{"seed": 33504, "r": 0, "reason": "no_eligible_fault_op", "draw_seed": 33504 + 500000,
                           "compile": copy.deepcopy(PROV),
                           "evidence": _evidence("no_eligible_fault_op", "TF3", ["turn", "b_receive", "a_receive"])}]
    assert _probs(root, d) == []
    assert SL.d6_counts(d["skipped_draws"]) == {"excluded": 1, "compile_failures": 0,
                                                "separate": {}, "d6_total": 1,
                                                "not_counted": 0, "unknown_reasons": []}


# ---- the expected list skeleton (input of the compile step) -----------------------------------------------------------
EXPECTED_TABLE = ([(33000 + i, "G4-1", None, "c1") for i in range(20)]                   # P-NEW-B: all c1
                  + [(33500 + 2 * k + j, f"G4-{k + 2}", f"TF{k + 1}", "c1")
                     for k in range(5) for j in range(2)])


def test_skeleton_from_the_registered_constants():
    sk = SL.skeleton()
    assert [(t["seed"], t["exp"], t["fault"], t["hold"]) for t in sk["trials"]] == EXPECTED_TABLE
    assert len(sk["trials"]) == 30 and sk["skipped_draws"] == [] and sk["mode"] == "scored"
    assert sk["selfcheck_rerun"] == ["G4-1/s33000", "G4-1/s33001"]
    for t in sk["trials"]:
        assert set(t) == set(R.TRIAL_FIELDS) and t["tid"] == f"s{t['seed']}" and t["scored"] is True
        assert (t["r"], t["draw_seed"]) == (0, t["seed"] + 500000)
        assert all(t[k] is None for k in SL.SKELETON_FILL)
    cfg = sk["config"]
    assert cfg["workers"] == R.SCORED_WORKERS == 1 and cfg["void_policy"] == "fail"
    assert cfg["failure_reason_map"] == {k: R.RUNNER_FAILURE_REASON for k in R.RUNNER_FAILURES}
    assert cfg["seed_ranges"] == [[33000, 33999]]
    assert cfg["min_free_disk_gb"] == 5.0                                               # P-189
    assert cfg["min_free_mem_gb"] == 2.0                                                # P-193 (P-186 (2) rule)
    assert [p for p in R.config_problems(cfg)] == []
    assert SL.skeleton() == sk and SL.skeleton() is not sk           # built afresh each time
    # R10: one provenance entry per trial, registered label and args, the compile step's fields None
    prov = sk["compile_provenance"]
    assert sorted(prov) == sorted(f"{t['exp']}/{t['tid']}" for t in sk["trials"])
    for e in prov.values():
        assert e == {"compiler_commit": None, "allowed_set": SL.ALLOWED_SET_LABEL,
                     "args": {**SL.COMPILE_ARGS, "allowed_tag": None, "note": None}}
    assert SL.SKELETON_PROVENANCE_FILL == ("compiler_commit", "args.allowed_tag", "args.note")


def test_filled_skeleton_meets_every_rule_and_the_runner_checks(tmp_path):
    """The compile step's job, simulated with synthetic plans: fill sequence, plan, fault_op (and config values);
    the result meets R1-R9 and run.load_trials (scramble check off: no rubiknetic sequences here)."""
    sk = SL.skeleton()
    sk["config"].update(min_free_mem_gb=1.0, min_free_disk_gb=1.0)   # test values, not decisions
    for t in sk["trials"]:
        rel = f"plans/seq_{t['draw_seed']}.json"
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(_plan_doc(KINDS, t["draw_seed"])))
        t.update(sequence="U", plan=rel, fault_op=FIRST[t["fault"]] if t["fault"] else None)
    probs = SL.list_problems(sk, tmp_path)
    assert probs and all(p.startswith("R10 ") for p in probs)        # provenance not filled yet
    for e in sk["compile_provenance"].values():
        e["compiler_commit"] = COMMIT
        e["args"].update(allowed_tag=TAG, note=NOTE)
    assert SL.list_problems(sk, tmp_path) == [] and R.scored_list_problems(sk, tmp_path) == []
    doc = R.load_trials(sk, plan_root=tmp_path, check_scramble=False)
    assert len(doc["plan_hashes"]) == 30


def test_skeleton_refuses_undecided_or_inconsistent_rules():
    with pytest.raises(ValueError, match="undecided"):
        SL.skeleton(_rules(n_fault_per_tf=None))
    with pytest.raises(ValueError, match="G4-2 33500-33501 holds 2 seeds; the block has 3"):
        SL.skeleton(_rules(n_fault_per_tf=3))
    with pytest.raises(ValueError, match="re-run seeds"):
        SL.skeleton(_rules(rerun_seeds=[33020]))


def test_skeleton_cli_prints_json_and_writes_nothing(capsys):
    before = sorted(p.name for p in SL.HERE.iterdir())
    assert SL.main(["--skeleton"]) == 0
    assert json.loads(capsys.readouterr().out) == SL.skeleton()
    assert sorted(p.name for p in SL.HERE.iterdir()) == before and not SL.SCORED_TRIALS_FILE.exists()


# ---- the verdict's D6 counts come from the manifest (P-187 N-R3-8 a); the command line is a cross-check -------------
def test_verdict_d6_counts_from_the_manifest_cli_cross_check_only():
    V = importlib.import_module("experiments.E9_scored_g4.verdict")
    man = {"skipped_draws": [{"seed": 33003, "r": 0, "reason": "not_plannable"},
                             {"seed": 33504, "r": 0, "reason": "no_eligible_fault_op"},
                             {"seed": 33005, "r": 0, "reason": "compile_failure"}]}

    def pend(excluded=None, compile_failures=None, manifest=man, rules=RULES):
        p, c = V.pending_inputs("scored", rules, None, manifest, [], [], excluded, compile_failures)
        return p.get("plan_counts"), c
    p, c = pend()                                                     # no flags: derived from the manifest
    assert p is None and (c["excluded"], c["compile_failures"], c["source"]) == (2, 1, "manifest")
    assert c["separate"] == {} and c["d6_total"] == 3                 # P-188 X-1 a: no_eligible_fault_op is excluded
    assert c["cross_check"] is None
    p, c = pend(2, 1)                                                 # flags agree
    assert p is None and c["cross_check"] is True and "note" not in c
    p, c = pend(1, 1)                                                 # flags differ: reported, counts stay derived
    assert "cross-check failed" in p and (c["excluded"], c["compile_failures"]) == (2, 1) and c["cross_check"] is False
    p, c = pend(2, None)                                              # one flag only
    assert "cross-check incomplete" in p and (c["excluded"], c["compile_failures"]) == (2, 1)
    bad = {"skipped_draws": man["skipped_draws"] + [{"seed": 1, "r": 0, "reason": "too_hard"}]}
    p, c = pend(3, 1, manifest=bad)                                   # typed counts are never used instead
    assert "reasons outside the vocabulary" in p and (c["excluded"], c["compile_failures"]) == (None, None)
    assert "cross-check only" in V.UNRESOLVED_INPUTS["plan_counts"]


def test_scored_path_modules_use_no_assert_statements():
    """python -O strips assert statements: the list rules, runner and integrity checks must not rely on them."""
    import ast
    for name in ("scored_list.py", "run.py", "integrity.py"):
        tree = ast.parse((SL.HERE / name).read_text(encoding="utf-8"))
        assert not [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Assert)], name



# ---- R10 compile provenance (G4 review 1 NR2; the recompile itself is plan_provenance.py's) -------------------------
def test_r10_registered_values():
    assert SL.SEQ_LEN == R.SEQ_LEN == SL.COMPILE_ARGS["length"] == 6
    assert SL.COMPILE_ARGS == {"k": 8, "exclude_ranks": [5, 6, 8], "length": 6, "carry_stand_gate_mm": 10.0}
    assert SL.ALLOWED_SET_LABEL == "P-184(1) k8 minus ranks 5,6,8; carry stand gate 10 mm (P-188 G-1 c)"
    assert RULES["compile_provenance"] == {"allowed_set": SL.ALLOWED_SET_LABEL, "args": SL.COMPILE_ARGS}
    assert set(SL.EVIDENCE_FIELDS) == set(SL.SKIPPED_DRAW_REASONS)              # every registered reason has one
    assert _has(SL.rule_value_problems(_rules(compile_provenance={"allowed_set": "", "args": {}})), "rule R10")
    assert _has(SL.rule_value_problems(_rules(compile_provenance={"allowed_set": "x", "args": {"note": "n"}})),
                "rule R10")


def test_r10_every_trial_carries_provenance(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    del d["compile_provenance"]["G4-1/tour_33005"]
    d["compile_provenance"]["G4-1/tour_39999"] = copy.deepcopy(PROV)
    probs = _probs(root, d)
    assert _has(probs, "R10 G4-1/tour_33005: no compile provenance")
    assert _has(probs, "R10: compile_provenance names G4-1/tour_39999, not a trial")
    del d["compile_provenance"]
    assert _has(_probs(root, d), "R10: compile_provenance NoneType is not a dict")
    assert not _has(_probs(root, d, compile_provenance=None), "R10")             # rule sets without R10 skip it
    d = copy.deepcopy(doc)
    e = d["compile_provenance"]["G4-1/tour_33000"]
    e.update(compiler_commit="abc123", allowed_set="k8", extra=1)
    e["args"]["k"] = 9
    e["args"]["note"] = ""
    probs = _probs(root, d)
    for text in ("not a full 40-hex commit", "allowed_set 'k8' != the registered", "provenance fields",
                 "args k 9 != the registered 8", "args note must be a non-empty string"):
        assert _has(probs, "R10 G4-1/tour_33000", text), text


def test_r10_one_compiler_commit_one_args(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    d["compile_provenance"]["G4-6/tour_33509"]["compiler_commit"] = "b" * 40
    assert _has(_probs(root, d), "R10: 2 compiler commits")
    d = copy.deepcopy(doc)
    d["compile_provenance"]["G4-6/tour_33509"]["args"]["allowed_tag"] = "other"
    probs = _probs(root, d)
    assert _has(probs, "R10: 2 different compile args")
    assert _has(probs, "R10 G4-6/tour_33509: plan meta.allowed 'k8-x568-sg10' != 'other'")


def test_r10_plan_records_the_same_compile(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    t = d["trials"][2]
    pd = _plan_doc(KINDS, t["draw_seed"] + 1)
    pd["meta"]["note"] = "other note"
    pd["carry_stand_gate_mm"] = None                              # a pre-P-188 compile
    (root / t["plan"]).write_text(json.dumps(pd))
    probs = _probs(root, d)
    for text in ("plan meta.seed", "plan meta.note", "plan carry_stand_gate_mm None != 10.0"):
        assert _has(probs, "R10 G4-1/tour_33002", text), text
    t["sequence"] = "R"
    assert _has(_probs(root, d), "R10 G4-1/tour_33002: plan meta.moves 'U' != 'R'")


def test_r10_skipped_draw_evidence(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    d["trials"][0].update(r=3, draw_seed=33000 + 500000 + 3000,
                          plan=_plan(root, "seq_33000_3", draw_seed=33000 + 500000 + 3000))
    d["skipped_draws"] = [{"seed": 33000, "r": i, "reason": rsn, "compile": copy.deepcopy(PROV),
                           "evidence": _evidence(rsn)} for i, rsn in enumerate(("not_plannable", "compile_failure"))]
    d["skipped_draws"].append({"seed": 33000, "r": 2, "reason": "not_plannable"})
    probs = _probs(root, d, stop_fraction=1.0)                    # R8 not under test here
    assert _has(probs, "R10 skipped draw 2 (seed 33000, r 2): no compile provenance")
    assert _has(probs, "R10 skipped draw 2 (seed 33000, r 2): no evidence of its reason 'not_plannable'")
    assert not _has(probs, "skipped draw 0") and not _has(probs, "skipped draw 1")
    d["skipped_draws"][2].update(compile=copy.deepcopy(PROV), evidence=_evidence("compile_failure"))
    assert _has(_probs(root, d, stop_fraction=1.0), "R10", "evidence result 'compile_failure' != reason 'not_plannable'")
    d["skipped_draws"][2].update(reason="compile_failure", evidence={**_evidence("compile_failure"), "fail": None,
                                                                     "plan_sha256": "xyz"})
    probs = _probs(root, d, stop_fraction=1.0)
    assert _has(probs, "R10", "needs the compile's fail dict") and _has(probs, "R10", "plan_sha256 'xyz' is not a SHA-256")
    d["skipped_draws"][2]["compile"]["compiler_commit"] = "c" * 40
    assert _has(_probs(root, d, stop_fraction=1.0), "R10: 2 compiler commits")


def test_r10_no_eligible_fault_op_evidence_must_show_no_eligible_op(lst):
    root, doc = lst
    d = copy.deepcopy(doc)
    t = d["trials"][24]                                           # G4-4 (TF3) seed 33504
    t.update(plan=_plan(root, "seq_33504_1", draw_seed=534504), r=1, draw_seed=534504)
    d["skipped_draws"] = [{"seed": 33504, "r": 0, "reason": "no_eligible_fault_op", "compile": copy.deepcopy(PROV),
                           "evidence": _evidence("no_eligible_fault_op", "TF3", list(KINDS))}]
    assert _has(_probs(root, d), "R10", "evidence op_kinds have an eligible turn operation (index 3)")
    d["skipped_draws"][0]["evidence"] = _evidence("no_eligible_fault_op", "TF1", ["turn"])
    assert _has(_probs(root, d), "R10", "evidence fault 'TF1' != the seed's trial fault 'TF3'")
