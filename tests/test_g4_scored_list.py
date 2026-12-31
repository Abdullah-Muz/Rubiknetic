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


I3 = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def _op(kind, **over) -> dict:
    """One operation with what the reckoning of the aiming angles reads (aim_check.py, P-277): nothing here is aimed."""
    return {"op": kind, **{"turn": {"move": "U", "side": "+x"}, "b_receive": {"A_gid": "g:n-x:y+y"},
                           "a_receive": {"A_gid": "g:n+y:y+z", "plan": {"chosen": {"R_grasp": I3}}},
                           "carry": {"plan": {"Qc": I3}}}[kind], **over}


def _plan_doc(kinds=KINDS, draw_seed=None, moves="U") -> dict:
    """A synthetic compiled plan: op kinds plus the meta and gate R10 reads (compile_batch writes the same keys)."""
    return {"meta": {"moves": moves, "allowed": TAG, "seed": draw_seed, "note": NOTE},
            "ops": [_op(k) for k in kinds], "fail": None, "carry_stand_gate_mm": 10.0}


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


# R11 gap check: the registered measuring programs (their SHA-256s; the sum over them is GAP_PROGRAMS) and a synthetic
# result in the form gap_check.py writes
PROGRAMS = {"gap_check.py": "59275bdcec68accd0812a3507b4bf3ffd1381b8d35ca8d28850496639124a935",
            "gap_measure.py": "ace167e27877ab0b38344f874e6c5b0cc93fdd71b46d393db7173560272734c4",
            "plan_table.py": "b8865d1993e7b5e5b79ea5d2059cc571474040e6597deb2ac09907082c97353f"}


def _gap_row(word="free", hold="c1", near=(), **over):
    return {"path": "transit", "op": 1, "grip_depth": hold, "word": word, "start_jump_rad": 0.0,
            "below_5_mm": [{"gap": "arm_arm", "mm": mm} for mm in near], **over}


def _complete(root, rel, hand=None):
    """A free row for every path that a complete result must have for this plan, with the plan's own angles."""
    ops = json.loads((root / rel).read_bytes())["ops"]
    want = {int(k): v for k, v in SL._aim_check().expected({"ops": ops}).items()}
    out, n, last = [], 0, None
    for i, o in enumerate(ops):
        n += o["op"] in ("a_receive", "b_receive")
        own = n if o["op"] == "a_receive" and n in want else last
        for _, path, where in sorted((x for x in SL.must_have(ops, set(want)) if x[0] == i), key=str):
            k = last if path in ("A leaves its old grasp", "B centres the cube") else own
            out.append(_gap_row(path=path, op=i, **({"aim": {"receive": k, "hand_deg": hand or want[k], "arm_A": where}} if where else {})))
        last = own
    return out


def _gaps(root, doc, rows=None, programs=None, draws=(), settings=None, angles=None, numbers=None, files=None, drop=None, hand=None):
    """Writes the gap result over the list's plans and names it in the list. rows {plan: [row, ...]}: further rows beside the
    complete set, an empty list: none at all; draws: further plans as (rel, draw); drop: rows left out; hand: another angle in
    the rows. The two-layer hold touches in every plan: it decides nothing."""
    (root / "planner.py").write_text("x = 1")
    own = {rel: SL._aim_check().expected(json.loads((root / rel).read_bytes())) for rel in [t["plan"] for t in doc["trials"]] + [d[0] for d in draws]}
    paths = lambda rel: [] if (rows or {}).get(rel) == [] else [x for x in _complete(root, rel, hand) if not (drop and drop(x))] + (rows or {}).get(rel, [])  # noqa: E731
    plans = {t["plan"]: t["draw_seed"] for t in doc["trials"]} | dict(draws)
    body = {"kind": "G4 gap check, version 2", "settings": {"jump_named_from_rad": 0.2, "shown_below_mm": 5.0, "aim": True, **(settings or {})},
            "inputs": {"programs": programs or PROGRAMS, "aim_numbers_sha256": numbers or SL._aim_check().REGISTERED,
                       "planner_files": {"planner.py": SL._sha256(b"x = 1")} if files is None else files}, "plans": {
                rel: {"draw": d, "plan_sha256": SL._sha256((root / rel).read_bytes()), "aimed_receives": (angles or own).get(rel, own[rel]),
                      "paths": paths(rel) + [_gap_row("touches", "straddle", near=(0.5,))]}
                for rel, d in plans.items()}}
    f = root / SL.GAP_RESULT_FILE
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"sha256": SL._sha256(SL._canonical(body)), "body": body}))
    doc["gap_check"] = {"result_sha256": SL._sha256(f.read_bytes()), "programs_sha256": SL.GAP_PROGRAMS["sha256"],
                        "below_5_mm": [], "go_on_row": None}
    return body


def _evidence(reason, fault=None, kinds=None):
    """R10 evidence of a skip reason (synthetic hash and fail dict)."""
    return {"not_plannable": {"result": "not_plannable"},
            "compile_failure": {"result": "compile_failure", "fail": {"step": 2, "kind": "carry", "why": "x"},
                                "plan_sha256": "0" * 64},
            "no_eligible_fault_op": {"result": "no_eligible_fault_op", "fault": fault, "op_kinds": kinds,
                                     "plan_sha256": "1" * 64}}[reason]


@pytest.fixture
def lst(tmp_path):
    doc = _list(tmp_path)
    _gaps(tmp_path, doc)
    return tmp_path, doc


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
                                       "no_eligible_fault_op": "excluded",     # #13 a counted; P-188 X-1 a
                                       "path_touches": "separate",             # P-278
                                       "target_out_of_reach": "separate"}      # Y2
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
                                                       "separate": {"path_touches": 0, "target_out_of_reach": 0}, "d6_total": 2,
                                                       "not_counted": 0, "unknown_reasons": []}
    assert _has(_probs(root, d), "R8: 2 of 32 draws counted toward D6 (2 excluded, 0 compile failures, 0 path_touches, 0 target_out_of_reach; 6.")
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
    _gaps(root, d)
    assert _probs(root, d) == []
    assert SL.d6_counts(d["skipped_draws"]) == {"excluded": 1, "compile_failures": 0,
                                                "separate": {"path_touches": 0, "target_out_of_reach": 0}, "d6_total": 1,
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
    _gaps(tmp_path, sk)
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
    assert sorted(p.name for p in SL.HERE.iterdir()) == before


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
    assert c["separate"] == {"path_touches": 0, "target_out_of_reach": 0} and c["d6_total"] == 3                 # P-188 X-1 a: no_eligible_fault_op is excluded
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


# ---- path_touches and R11, the gap check (P-278) -----------------------------------------------------------------------
def _touching(sha="d" * 64, gap="e" * 64, seed=33004, **over):
    return {"seed": seed, "r": 0, "reason": "path_touches", "draw_seed": seed + 500000, "compile": copy.deepcopy(PROV),
            "evidence": {"result": "path_touches", "plan_sha256": sha, "gap_result_sha256": gap, **over}}


def test_r7_r8_path_touches_is_counted_on_its_own():
    c = SL.d6_counts([_touching()], RULES)
    assert c["separate"] == {"path_touches": 1, "target_out_of_reach": 0} and c["excluded"] == c["compile_failures"] == 0 and c["d6_total"] == 1


def test_r10_evidence_of_a_touching_path():
    assert SL.evidence_problems(_touching(), None, "x") == []
    assert _has(SL.evidence_problems(_touching(gap="e"), None, "x"), "R10 x: evidence gap_result_sha256 'e'")
    assert _has(SL.evidence_problems(_touching(sha=None), None, "x"), "R10 x: evidence plan_sha256 None")
    s = _touching()
    del s["evidence"]["gap_result_sha256"]
    assert _has(SL.evidence_problems(s, None, "x"), "R10 x: evidence fields")


def test_r11_the_registered_programs_and_their_log_row():
    """The measuring programs are fixed in this repository, not typed in: the constant, the three program files and the
    DECISION_LOG row that names the sum belong together."""
    assert SL._sha256(SL._canonical(PROGRAMS)) == SL.GAP_PROGRAMS["sha256"] == RULES["gap_check"]["programs_sha256"]
    d64 = REPO / "experiments" / "D64_scored_plan_checks"
    assert {f: SL._sha256((d64 / f).read_bytes().replace(b"\r\n", b"\n")) for f in PROGRAMS} == PROGRAMS
    assert SL.log_row_problems(REPO, SL.GAP_PROGRAMS["row"], (SL.GAP_PROGRAMS["sha256"],)) == []


def test_r11_start_opens_the_frozen_gap_result(lst):
    """What run.py asks before every scored start (R.scored_list_problems), and the verdict again."""
    root, doc = lst
    f = root / SL.GAP_RESULT_FILE
    assert R.scored_list_problems(doc, root) == []
    data = f.read_bytes()
    f.unlink()
    assert _has(R.scored_list_problems(doc, root), "R11:", "unreadable")
    f.write_bytes(data.replace(b'"free"', b'"touches"', 1))                       # edited by hand
    assert _has(R.scored_list_problems(doc, root), "R11: the list names gap result") and _has(
        R.scored_list_problems(doc, root), "R11: gap result", "was changed after it was written")
    other = copy.deepcopy(doc)                                                    # a sound result, but not the list's
    _gaps(root, other, rows={doc["trials"][0]["plan"]: [_gap_row(), _gap_row()]})
    assert _has(R.scored_list_problems(doc, root), "R11: the list names gap result")
    d = copy.deepcopy(doc)
    del d["gap_check"]
    assert _has(R.scored_list_problems(d, root), "R11: gap_check must give exactly")


def test_r11_a_result_of_other_programs_is_refused_even_with_their_own_checksum(lst):
    root, doc = lst
    other = {**PROGRAMS, "gap_measure.py": "0" * 64}
    _gaps(root, doc, programs=other)
    own = SL._sha256(SL._canonical(other))
    doc["gap_check"]["programs_sha256"] = own                                     # typing the new checksum in does not help
    assert _has(_probs(root, doc), "R11: gap result", f"made by programs {own}, registered are")
    _gaps(root, doc)
    doc["gap_check"]["programs_sha256"] = own
    assert _has(_probs(root, doc), "R11: the list names measuring programs")


@pytest.mark.parametrize("rows, text", [
    ([_gap_row("touches")], "touches at hold c1"), ([_gap_row("touches", None), _gap_row()], "touches at hold c1"),
    ([_gap_row("not measured")], "not measured at hold c1"), ([_gap_row(), _gap_row(start_jump_rad=6.28)], "not measured"),
    ([], "not measured"), ([_gap_row("looks fine")], "not measured")])
def test_r11_every_plan_in_use_was_measured_and_touches_nowhere(lst, rows, text):
    root, doc = lst
    t = doc["trials"][3]
    _gaps(root, doc, rows={t["plan"]: rows})
    probs = _probs(root, doc)
    assert len(probs) == 1 and _has(probs, f"R11 G4-1/tour_33003: plan {t['plan']}", text), probs
    _gaps(root, doc)
    (root / t["plan"]).write_bytes((root / t["plan"]).read_bytes() + b" ")
    assert _has(_probs(root, doc), "R11 G4-1/tour_33003", "is not a plan of the gap result")


def _aimed_plan(root, t):
    """The trial's plan with a half turn directly after arm A's receive 2; (plan path, its angles by the judge's reckoning)."""
    doc = _plan_doc(KINDS, t["draw_seed"])
    doc["ops"][3] = _op("turn", move="U2")
    (root / t["plan"]).write_text(json.dumps(doc))
    want = SL._aim_check().expected(doc)
    assert set(want) == {"2"} and any(want["2"])
    return t["plan"], want


def test_r11_the_gaps_were_measured_at_the_plans_own_turned_targets(lst):
    """P-277: a result without the angle, with another table of numbers, with an angle that is not the plan's, or without the
    paths of an aimed receive is refused at every scored start."""
    root, doc = lst
    rel, want = _aimed_plan(root, doc["trials"][3])
    a = want["2"]
    _gaps(root, doc)
    assert _probs(root, doc) == [] and R.scored_list_problems(doc, root) == []
    for how in ({"settings": {"aim": False}}, {"settings": {"aim": None}}, {"numbers": "0" * 64}):
        _gaps(root, doc, **how)
        assert _has(_probs(root, doc), "R11: gap result", "was not measured at arm A's turned targets")
    for angles in ({}, {"2": [a[0] + 0.001, a[1], a[2]]}, {"2": a, "4": [0.1, 0.1, 0.0]}, {"4": a}, None, {"2": None}):
        _gaps(root, doc, angles={rel: angles})
        assert _has(_probs(root, doc), "R11 G4-1/tour_33003", "the plan's own are"), angles
    need = SL.must_have(json.loads((root / rel).read_bytes())["ops"], {2})
    assert {w for _, _, w in need} == {None, "turned", "turned back", "still turned"} and len(need) == 31
    for i, path, where in sorted(need, key=str):                                                     # each single one, the hand-over and the planned ones too
        _gaps(root, doc, drop=lambda x: (x["op"], x["path"], (x.get("aim") or {}).get("arm_A")) == (i, path, where))
        assert _has(_probs(root, doc), "R11 G4-1/tour_33003", f"1 paths are missing, the first: step {i}, {path}" + (f" ({where})" if where else "")), (i, path, where)
    _gaps(root, doc, hand=[0.1, 0.1, 0.0])
    assert _has(_probs(root, doc), "R11 G4-1/tour_33003", "receive 2: a path was measured with another angle")
    _gaps(root, doc, rows={rel: [_gap_row("out of reach", None)]})
    probs = _probs(root, doc)
    assert probs == [f"R11 G4-1/tour_33003: plan {rel}: out of reach at hold c1"]                 # never "touches": no draw is replaced for it
    _gaps(root, doc, rows={rel: [_gap_row("out of reach", None), _gap_row("touches")]})
    assert _has(_probs(root, doc), "R11 G4-1/tour_33003", "touches at hold c1")


def test_r11_a_value_that_is_no_number_is_refused(lst):
    """The second reader got NaN as the second angle and as a start jump through: every comparison with it is false."""
    root, doc = lst
    rel, want = _aimed_plan(root, doc["trials"][3])
    f = root / SL.GAP_RESULT_FILE
    for how in (lambda p: p["aimed_receives"].update({"2": [want["2"][0], float("nan"), 0.0]}), lambda p: p["paths"][0].update(start_jump_rad=float("nan")),
                lambda p: p["paths"][0].update(start_jump_rad=float("inf")), lambda p: p["paths"][0]["below_5_mm"].append({"gap": "arm_arm", "mm": float("nan")})):
        body = _gaps(root, doc)
        how(body["plans"][rel])
        with pytest.raises(ValueError):
            SL._canonical(body)
        text = json.dumps({"sha256": SL._sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()), "body": body})        # a checksum as a program without the rule would make it
        f.write_text(text.replace("Infinity", "1e999"))
        doc["gap_check"]["result_sha256"] = SL._sha256(f.read_bytes())
        assert _has(_probs(root, doc), "R11: gap result", "a value in it is no number")


def test_r11_the_planner_files_are_the_ones_measured_with(lst):
    root, doc = lst
    for files in ({}, {"planner.py": "0" * 64}, {"gone.py": "0" * 64}):
        _gaps(root, doc, files=files)
        assert _has(_probs(root, doc), "R11: gap result", "with other planner files than those here")
    _gaps(root, doc)
    (root / "planner.py").write_text("x = 2")                                                      # changed after the measurement
    assert _has(_probs(root, doc), "R11: gap result", "['planner.py']")


def test_r11_replaced_draws_must_touch_in_the_result(lst):
    root, doc = lst
    rel = _plan(root, "seq_33004_0", draw_seed=533004)
    doc["trials"][4] = _trial(root, "G4-1", 33004, r=1)
    _plan(root, "seq_33004_0", draw_seed=533004)
    _gaps(root, doc, rows={rel: [_gap_row("touches")]}, draws=[(rel, 533004)])
    sha = SL._sha256((root / rel).read_bytes())
    doc["skipped_draws"] = [_touching(sha, doc["gap_check"]["result_sha256"])]
    assert _probs(root, doc) == []
    doc["skipped_draws"][0]["evidence"]["plan_sha256"] = "0" * 64
    assert _has(_probs(root, doc), "R11 draw 533004: its evidence names another plan file")
    for r in ([_gap_row()], [_gap_row("not measured")]):                          # free or unmeasured: never a reason to replace
        _gaps(root, doc, rows={rel: r}, draws=[(rel, 533004)])
        doc["skipped_draws"] = [_touching(sha, doc["gap_check"]["result_sha256"])]
        assert _has(_probs(root, doc), "R11 draw 533004: listed as path_touches, but the gap result does not say so")
    _gaps(root, doc)
    assert _has(_probs(root, doc), "R11 draw 533004: listed as path_touches")     # not in the result at all


def test_r11_a_draw_out_of_reach_is_replaced_like_a_touching_one(lst):
    """User decision (Y2). The reason must be the one the gap result gives: a touching plan is not "out of reach" and the other way round."""
    root, doc = lst
    rel = _plan(root, "seq_33004_0", draw_seed=533004)
    doc["trials"][4] = _trial(root, "G4-1", 33004, r=1)
    _plan(root, "seq_33004_0", draw_seed=533004)
    sha = SL._sha256((root / rel).read_bytes())
    for word, reason, good in (("out of reach", "target_out_of_reach", True), ("touches", "target_out_of_reach", False), ("out of reach", "path_touches", False), ("not measured", "target_out_of_reach", False)):
        _gaps(root, doc, rows={rel: [_gap_row(word, None)]}, draws=[(rel, 533004)])
        s = {**_touching(sha, doc["gap_check"]["result_sha256"]), "reason": reason}
        s["evidence"]["result"] = reason
        doc["skipped_draws"] = [s]
        assert (_probs(root, doc) == []) is good and (good or _has(_probs(root, doc), f"R11 draw 533004: listed as {reason}")), (word, reason)
    c = SL.d6_counts([{**_touching(), "reason": "target_out_of_reach"}], RULES)
    assert c["separate"] == {"path_touches": 0, "target_out_of_reach": 1} and c["d6_total"] == 1


def test_r11_gaps_below_5_mm_need_the_users_row(lst):
    root, doc = lst
    t = doc["trials"][3]
    _gaps(root, doc, rows={t["plan"]: [_gap_row(near=(0.1, 4.9)), _gap_row(hold=None, near=(3.0,))]})
    assert _has(_probs(root, doc), "R11: the list names 0 gaps below 5.0 mm, the gap result has 3")
    near = SL.gaps_below(SL.read_gap_result(root, RULES["gap_check"])[0], doc["trials"])
    assert [g["mm"] for g in near] == [0.1, 3.0, 4.9] and set(near[0]) == {"plan", "step", "path", "gap", "mm"}
    doc["gap_check"]["below_5_mm"] = near
    for row in (None, "yes", "P-", 278):
        doc["gap_check"]["go_on_row"] = row
        assert _probs(root, doc) == ["R11: 3 gaps below 5.0 mm and no DECISION_LOG row with the user's decision to go on"]
    doc["gap_check"]["go_on_row"] = "P-999"
    assert _probs(root, doc) == []
    _gaps(root, doc)
    doc["gap_check"]["go_on_row"] = "P-999"
    assert _has(_probs(root, doc), "R11: go_on_row 'P-999', but no gap is below")


def test_r11_an_older_result_that_does_not_note_small_gaps_is_refused(lst):
    root, doc = lst
    _gaps(root, doc, settings={"shown_below_mm": None})
    assert _has(_probs(root, doc), "R11: gap result", "does not note the gaps below 5.0 mm")
    r = _gap_row()
    del r["below_5_mm"]
    _gaps(root, doc, rows={doc["trials"][0]["plan"]: [r]})
    assert _has(_probs(root, doc), "R11: plans/seq_33000_0.json step 1: the gap result does not note")


def _write_log(root, *rows):
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs" / "DECISION_LOG.md").write_text("".join(x + "\n" for x in rows), encoding="utf-8")


GAP = "c" * 64
NEAR = [{"mm": 0.1}, {"mm": 3.0}]
GO, HALT = SL.DECISIONS


def _user_row(decision=GO, n="P-900", q="Shall all 30 go ahead, or shall the freeze stop?", answer="Go on", gap=GAP,
              shown="Gaps below 5 mm: 2, smallest 0.1 mm.", status="**APPROVED (USER DECISION 2026-12-31)**", more=""):
    return f'| {n} | **Gaps.** {more}Question, 2026-12-31: "{q}" Answer: "{answer}" Gap result {gap}. {shown} {decision} | {status} |'


def test_log_rows(tmp_path):
    _write_log(tmp_path, "| P-1 | abc | RECORDED |", "| P-3 | x | RECORDED |", "| P-3 | y | RECORDED |")
    assert SL.log_row_problems(tmp_path, "P-1", ("abc",)) == []
    assert "does not hold 'abd'" in SL.log_row_problems(tmp_path, "P-1", ("abd",))[0]
    assert "2 rows P-3" in SL.log_row_problems(tmp_path, "P-3", ())[0] and "0 rows None" in SL.log_row_problems(tmp_path, None, ())[0]
    assert "unreadable" in SL.log_row_problems(tmp_path / "x", "P-1", ())[0]


def test_the_users_decision_is_read_from_its_own_field(tmp_path):
    assert SL.gap_sentence(NEAR) == "Gaps below 5 mm: 2, smallest 0.1 mm."
    for words, what in ((GO, "go on"), (HALT, "stop")):
        _write_log(tmp_path, "| P-1 | x | RECORDED |", _user_row(words))
        assert SL.user_decision(tmp_path, "P-900", GAP, NEAR) == (what, [])


@pytest.mark.parametrize("row, why", [
    # the two rows of the second reading (2f6d9c0c): a "stop", and a "not", that hold the words "go on with all 30"
    (f'| P-900 | Question, 2026-12-31: "go on with all 30, or stop the freeze?" Answer: "Stop" {GAP} | **APPROVED (USER DECISION 2026-12-31)** |',
     "must end its text"),
    (f"| P-900 | the user does not want to go on with all 30, {GAP} | **APPROVED (USER DECISION 2026-12-31)** |", "must end its text"),
    (_user_row(f"The user does not want {GO}"), "must end its text"),                                 # negated, with the field's words
    (_user_row(f"NOT {GO}"), "must end its text"), (_user_row(f"{GO} is not what the user wants."), "must end its text"),
    (_user_row(""), "must end its text"), (_user_row(GO.lower()), "must end its text"),
    (_user_row(f"{GO}. {HALT}"), "must end its text"), (_user_row(f"{HALT}. {GO}"), "must end its text"),   # both
    (_user_row(q=f"{GO} or {HALT}?"), "must end its text"), (_user_row(answer=GO, decision=HALT), "must end its text"),
    (_user_row(f"{GO}. {GO}"), "must end its text"), (_user_row("DECISION: GO ON WITH 29"), "must end its text"),
    (_user_row(shown="Gaps below 5 mm: 3, smallest 0.1 mm."), "what the user was shown"),
    (_user_row(shown="Gaps below 5 mm: 2, smallest 0.2 mm."), "what the user was shown"),
    (_user_row(shown=""), "what the user was shown"),
    (_user_row(shown="Gaps below 5 mm: 2, smallest 0.1 mm. Gaps below 5 mm: 0, smallest 4.9 mm."), "what the user was shown"),
    (_user_row(gap="d" * 64), "does not hold"),
    (_user_row(q="", answer="Go on"), "does not quote"), (_user_row(answer=" "), "does not quote"),
    (_user_row().replace("Question, 2026-12-31", "Asked"), "does not quote"), (_user_row().replace("Answer: ", "He said "), "does not quote"),
    (_user_row(more="Covered by P-214. "), "standing approval"), (_user_row(more="By the Standing Approval of the user. "), "standing approval"),
    (_user_row(status="APPROVED (USER STANDING APPROVAL, P-214), 2026-12-31"), "the status of row"),
    (_user_row(status="RECORDED 2026-12-31"), "the status of row"), (_user_row(n="P-901"), "0 rows P-900")])
def test_a_row_that_does_not_say_go_on_is_refused(tmp_path, row, why):
    _write_log(tmp_path, row)
    what, probs = SL.user_decision(tmp_path, "P-900", GAP, NEAR)
    assert what is None and any(why in p for p in probs), probs


def test_rows_that_contradict_each_other_are_refused(tmp_path):
    a, b = _user_row(), _user_row(HALT, n="P-901", answer="Stop")
    _write_log(tmp_path, a, b)
    for n in ("P-900", "P-901"):
        what, probs = SL.user_decision(tmp_path, n, GAP, NEAR)
        assert what is None and probs == ["rows P-900, P-901 decide differently about the same gap result"]
    _write_log(tmp_path, a, _user_row(HALT, n="P-901", gap="d" * 64))                                 # about another gap result
    assert SL.user_decision(tmp_path, "P-900", GAP, NEAR) == ("go on", [])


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
