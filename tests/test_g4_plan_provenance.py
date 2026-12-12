"""Tests for experiments/E9_scored_g4/plan_provenance.py, the freeze-time recompile-and-compare check of the scored
G4 list (G4 review 1 NR2; UNSCORED tool). No MuJoCo and no compiling: a fake compiler stands in for
compile_batch._one_inner and writes plan bytes the way it does (json.dumps(out, default=float)); git is faked too.
Draw seeds and plans are synthetic test values, not registered draws.
"""
from __future__ import annotations

import ast
import copy
import importlib
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
PP = importlib.import_module("experiments.E9_scored_g4.plan_provenance")
SL = importlib.import_module("experiments.E9_scored_g4.scored_list")

COMMIT = "a" * 40
ARGS = {**SL.COMPILE_ARGS, "allowed_tag": "k8-x568-sg10", "note": "test compile"}
PROV = {"compiler_commit": COMMIT, "allowed_set": SL.ALLOWED_SET_LABEL, "args": ARGS}
CLEAN_KINDS = ["turn", "b_receive", "a_receive", "turn"]
NO_TURN_AFTER = ["turn", "b_receive", "a_receive"]           # TF3 (turn fault): no turn after the first turn
FAIL = {"step": 3, "kind": "carry", "why": "no carry above CARRY_STAND_GATE_MM"}

# draw seed -> what the fake compiler gives: ("ok", kinds) | ("graph",) | ("fail", kinds, fail) | ("harness",)
BEHAVIOUR: dict = {}
CALLS: list = []


def plan_bytes(draw_seed: int, kinds, fail=None, x: float = 0.25) -> bytes:
    out = {"meta": {"moves": f"U{draw_seed % 7}", "allowed": ARGS["allowed_tag"], "seed": draw_seed,
                    "note": ARGS["note"]},
           "plan_cost": [len(kinds), 1], "steps": [], "unrun_edges": [],
           "ops": [{"op": k, "plan": {"x": x}} for k in kinds], "fail": fail,
           "search": {"expansions": 3, "dead_ends": 0}, "carry_stand_gate_mm": ARGS["carry_stand_gate_mm"]}
    return json.dumps(out, default=float).encode()


def fake_compile(draw_seed: int, args: dict) -> dict:
    CALLS.append(draw_seed)
    b = BEHAVIOUR[draw_seed]
    base = {"moves": f"U{draw_seed % 7}", "loaded": ["experiments/D28_g4_planner/compile.py"], "wall_s": 0.0,
            "peak_rss_mb": 1.0}
    if b[0] == "harness":
        return {"harness": "RuntimeError('boom')", "wall_s": 0.0}
    if b[0] == "graph":
        return {**base, "plannable": False, "fail": {"kind": "graph"}, "bytes": None}
    if b[0] == "fail":
        return {**base, "plannable": True, "fail": b[2], "bytes": plan_bytes(draw_seed, b[1], b[2])}
    return {**base, "plannable": True, "fail": None, "bytes": plan_bytes(draw_seed, b[1])}


def git_ok(*args):
    if args[:1] == ("rev-parse",):
        return 0, "b" * 40
    return 0, ""


def _sha(b):
    import hashlib
    return hashlib.sha256(b).hexdigest()


@pytest.fixture
def lst(tmp_path):
    """Two trials (G4-1 clean seed 33000 at r = 1, G4-4 TF3 seed 33504 at r = 2) and three skipped draws (33000 r 0
    not_plannable, 33504 r 0 compile_failure, 33504 r 1 no_eligible_fault_op); plan files as the fake compiler writes."""
    BEHAVIOUR.clear()
    CALLS.clear()
    d_clean, d_fault = 33000 + 500000 + 1000, 33504 + 500000 + 2000
    BEHAVIOUR.update({d_clean: ("ok", CLEAN_KINDS), d_fault: ("ok", CLEAN_KINDS),
                      533000: ("graph",), 533504: ("fail", CLEAN_KINDS, FAIL), 534504: ("ok", NO_TURN_AFTER)})
    trials = []
    for exp, seed, fault, ds, r in (("G4-1", 33000, None, d_clean, 1), ("G4-4", 33504, "TF3", d_fault, 2)):
        rel = f"plans/seq_{ds}.json"
        (tmp_path / "plans").mkdir(exist_ok=True)
        (tmp_path / rel).write_bytes(plan_bytes(ds, CLEAN_KINDS))
        trials.append({"exp": exp, "tid": f"s{seed}", "seed": seed, "hold": "c1", "sequence": f"U{ds % 7}",
                       "plan": rel, "fault": fault, "fault_op": 3 if fault else None, "scored": True,
                       "draw_seed": ds, "r": r})
    skipped = [
        {"seed": 33000, "r": 0, "reason": "not_plannable", "draw_seed": 533000, "compile": copy.deepcopy(PROV),
         "evidence": {"result": "not_plannable"}},
        {"seed": 33504, "r": 0, "reason": "compile_failure", "draw_seed": 533504, "compile": copy.deepcopy(PROV),
         "evidence": {"result": "compile_failure", "fail": dict(FAIL),
                      "plan_sha256": _sha(plan_bytes(533504, CLEAN_KINDS, FAIL))}},
        {"seed": 33504, "r": 1, "reason": "no_eligible_fault_op", "draw_seed": 534504, "compile": copy.deepcopy(PROV),
         "evidence": {"result": "no_eligible_fault_op", "fault": "TF3", "op_kinds": list(NO_TURN_AFTER),
                      "plan_sha256": _sha(plan_bytes(534504, NO_TURN_AFTER))}}]
    doc = {"mode": "scored", "config": {}, "skipped_draws": skipped, "trials": trials,
           "compile_provenance": {f"{t['exp']}/{t['tid']}": copy.deepcopy(PROV) for t in trials}}
    return tmp_path, doc


def _run(root, doc, **kw):
    return PP.run(doc, root, compile_fn=fake_compile, git=git_ok, **kw)


def _has(probs, text):
    return any(text in p for p in probs)


def test_identical_plans_and_reproduced_reasons_pass(lst):
    root, doc = lst
    rep = _run(root, doc)
    assert rep["ok"] and rep["problems"] == [] and rep["n_tasks"] == rep["n_recompiled"] == rep["n_match"] == 5
    got = {e["key"]: e["got"] for e in rep["results"]}
    assert got == {"G4-1/s33000": "ok", "G4-4/s33504": "ok", "skipped/33000/r0": "not_plannable",
                   "skipped/33504/r0": "compile_failure", "skipped/33504/r1": "no_eligible_fault_op"}
    t = rep["results"][0]["plan"]
    assert t["byte_identical"] and t["new_sha256"] == t["old_sha256"]
    assert rep["results"][1]["first_eligible_fault_op"] == 3
    assert rep["code"]["compiler_commit"] == COMMIT and rep["code"]["problems"] == []
    assert "experiments/D28_g4_planner/compile.py" in rep["code"]["files"]
    assert set(PP.COMPILER_DATA) <= set(rep["code"]["files"])


def test_differing_plan_bytes_are_a_mismatch_with_diagnostics(lst):
    root, doc = lst
    rel = doc["trials"][0]["plan"]
    ds = doc["trials"][0]["draw_seed"]
    (root / rel).write_bytes(plan_bytes(ds, CLEAN_KINDS, x=0.25000000000000006))     # last-bit float difference
    rep = _run(root, doc)
    e = rep["results"][0]
    assert not rep["ok"] and not e["plan"]["byte_identical"] and e["plan"]["canonical_equal"] is False
    assert e["plan"]["first_diff"] == "$.ops[0].plan.x"
    assert _has(e["problems"], "not byte-identical") and rep["n_match"] == 4
    # same JSON, other formatting: canonical equal is reported, but the bytes (what run.py hashes) still differ
    (root / rel).write_bytes(json.dumps(json.loads(plan_bytes(ds, CLEAN_KINDS)), indent=1).encode())
    e = _run(root, doc)["results"][0]
    assert e["plan"]["canonical_equal"] is True and e["plan"]["first_diff"] is None and e["problems"]
    (root / rel).unlink()
    assert _has(_run(root, doc)["problems"], "unreadable")


def test_trial_that_no_longer_compiles_or_changes_sequence_or_fault_op(lst):
    root, doc = lst
    ds = doc["trials"][0]["draw_seed"]
    BEHAVIOUR[ds] = ("fail", CLEAN_KINDS, FAIL)
    assert _has(_run(root, doc)["problems"], "recompile gives 'compile_failure', the list records 'ok'")
    BEHAVIOUR[ds] = ("ok", CLEAN_KINDS)
    doc["trials"][0]["sequence"] = "R"
    assert _has(_run(root, doc)["problems"], "recompiled moves 'U")
    doc["trials"][0]["sequence"] = f"U{ds % 7}"
    doc["trials"][1]["fault_op"] = 0
    assert _has(_run(root, doc)["problems"], "first eligible fault op 3 != fault_op 0")


def test_skipped_reasons_not_reproduced(lst):
    root, doc = lst
    BEHAVIOUR[533000] = ("ok", CLEAN_KINDS)                                # listed not_plannable, but plans
    rep = _run(root, doc)
    assert _has(rep["problems"], "skipped/33000/r0: recompile gives 'ok', the list records 'not_plannable'")
    BEHAVIOUR[533000] = ("graph",)
    BEHAVIOUR[533504] = ("fail", CLEAN_KINDS, {**FAIL, "why": "other"})   # same reason, other fail dict and plan
    probs = _run(root, doc)["problems"]
    assert _has(probs, "skipped/33504/r0: compile fail") and _has(probs, "skipped/33504/r0: recompiled plan SHA-256")
    BEHAVIOUR[533504] = ("fail", CLEAN_KINDS, FAIL)
    BEHAVIOUR[534504] = ("ok", CLEAN_KINDS)                                # an eligible turn exists after all
    assert _has(_run(root, doc)["problems"], "skipped/33504/r1: recompile gives 'ok', the list records "
                                             "'no_eligible_fault_op'")
    BEHAVIOUR[534504] = ("ok", NO_TURN_AFTER)
    doc["skipped_draws"][2]["evidence"]["op_kinds"] = ["turn"]
    assert _has(_run(root, doc)["problems"], "skipped/33504/r1: recompiled op kinds differ")
    BEHAVIOUR[533000] = ("harness",)                                       # an exception is never a reason
    rep = _run(root, doc)
    assert rep["results"][2]["got"] == "harness_exception" and "harness" in rep["results"][2]


def test_missing_or_malformed_provenance_is_reported_and_not_compiled(lst):
    root, doc = lst
    del doc["compile_provenance"]["G4-1/s33000"]
    del doc["skipped_draws"][0]["compile"]
    doc["skipped_draws"][1]["compile"]["args"] = {**ARGS, "k": 7}
    rep = _run(root, doc)
    assert _has(rep["problems"], "R10 G4-1/s33000: no compile provenance")
    assert _has(rep["problems"], "R10 skipped/33000/r0: no compile provenance")
    assert _has(rep["problems"], "R10 skipped/33504/r0: args k 7 != the registered 8")
    assert rep["n_recompiled"] == 2 and sorted(CALLS) == sorted([doc["trials"][1]["draw_seed"], 534504])
    assert {e["key"]: e["got"] for e in rep["results"]}["G4-1/s33000"] is None
    doc["skipped_draws"][2]["draw_seed"] += 1
    assert _has(_run(root, doc)["problems"], "skipped/33504/r1: draw_seed 534505 != seed + 500000 + 1000 r")


def test_one_compiler_commit_and_code_unchanged(lst):
    root, doc = lst
    doc["compile_provenance"]["G4-4/s33504"]["compiler_commit"] = "c" * 40
    rep = _run(root, doc)
    assert _has(rep["problems"], "2 compiler commits") and rep["code"] is None
    doc["compile_provenance"]["G4-4/s33504"]["compiler_commit"] = COMMIT

    def git_changed(*args):
        if args[0] == "diff":
            return 0, "experiments/D28_g4_planner/compile.py"
        return git_ok(*args)

    rep = PP.run(doc, root, compile_fn=fake_compile, git=git_changed)
    assert _has(rep["problems"], "compiler files differ between compiler_commit") and not rep["ok"]

    def git_unknown(*args):
        return (1, "bad") if args[:2] == ("rev-parse", "--verify") else git_ok(*args)

    assert _has(PP.run(doc, root, compile_fn=fake_compile, git=git_unknown)["problems"], "is not a commit")

    def git_dirty(*args):
        return (0, " M experiments/D28_g4_planner/compile.py") if args[0] == "status" else git_ok(*args)

    assert _has(PP.run(doc, root, compile_fn=fake_compile, git=git_dirty)["problems"], "not clean in the work tree")


def test_only_and_workers(lst):
    root, doc = lst
    rep = _run(root, doc, only=["skipped/33504/r1"])
    assert rep["ok"] and [e["key"] for e in rep["results"]] == ["skipped/33504/r1"] and CALLS == [534504]
    with pytest.raises(KeyError):
        _run(root, doc, only=["G4-9/s1"])
    one = _run(root, doc)
    two = _run(root, doc, workers=2)                                       # a fork pool; same results in list order
    strip = lambda r: [{k: v for k, v in e.items() if k != "wall_s"} for e in r["results"]]   # noqa: E731
    assert two["ok"] and strip(one) == strip(two) and two["workers"] == 2


def test_main_writes_the_report_and_exit_codes(lst, monkeypatch, tmp_path):
    root, doc = lst
    monkeypatch.setattr(PP, "recompile_real", fake_compile)
    monkeypatch.setattr(PP, "git_real", git_ok)
    f = root / "scored_trials.json"
    f.write_text(json.dumps(doc))
    out = root / "rep" / "provenance.json"
    assert PP.main([str(f), "--plan-root", str(root), "--out", str(out)]) == 0
    rep = json.loads(out.read_text())
    assert rep["ok"] and rep["list"]["sha256"] == _sha(f.read_bytes()) and rep["n_match"] == 5
    BEHAVIOUR[533000] = ("ok", CLEAN_KINDS)
    assert PP.main([str(f), "--plan-root", str(root), "--out", str(out)]) == 1
    assert PP.main([str(f), "--plan-root", str(root), "--only", "nope"]) == 2
    assert PP.main([str(root / "missing.json")]) == 2
    assert PP.main([str(f), "--workers", "0"]) == 2


def test_classify_and_first_diff():
    assert PP.classify({"refused": "gate"}, None) == "refused"
    assert PP.classify({"plannable": True, "fail": None, "bytes": plan_bytes(1, NO_TURN_AFTER)}, None) == "ok"
    assert PP.classify({"plannable": True, "fail": None, "bytes": plan_bytes(1, NO_TURN_AFTER)}, "TF3") \
        == "no_eligible_fault_op"
    assert PP.classify({"plannable": True, "fail": None, "bytes": plan_bytes(1, NO_TURN_AFTER)}, "TF1") == "ok"
    assert PP.first_diff({"a": [1, 2]}, {"a": [1, 2, 3]}) == "$.a[2]"
    assert PP.first_diff({"a": 1}, {"b": 1}) == "$.a" and PP.first_diff({"a": 1.0}, {"a": 1}) == "$.a"


def test_recompile_calls_compile_batch_as_it_compiles():
    """recompile_real makes compile_batch's per-sequence call (as D39 compile_one.py): _init(k, exclude_ranks) and
    _one_inner((j, L, seed, keep, tag, note)); a source-shape check, without importing MuJoCo."""
    cb = (REPO / "experiments" / "D28_g4_planner" / "compile_batch.py").read_text(encoding="utf-8")
    assert "def _init(k, exclude_ranks=()):" in cb and "j, L, seed, keep, tag, note = args" in cb
    assert 'W["C"] = CP.Compiler()' in cb                                   # default gate: CARRY_STAND_GATE_MM
    assert '(Path(keep) / f"seq_{seed}.json").write_text(json.dumps(out, default=float)' in cb
    src = (REPO / "experiments" / "E9_scored_g4" / "plan_provenance.py").read_text(encoding="utf-8")
    assert 'CB._one_inner((0, args["length"], draw_seed, td, args["allowed_tag"], args["note"]))' in src
    cp = (REPO / "experiments" / "D28_g4_planner" / "compile.py").read_text(encoding="utf-8")
    assert f"CARRY_STAND_GATE_MM = {SL.COMPILE_ARGS['carry_stand_gate_mm']}" in cp


def test_tool_uses_no_assert_statements():
    tree = ast.parse((REPO / "experiments" / "E9_scored_g4" / "plan_provenance.py").read_text(encoding="utf-8"))
    assert not [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Assert)]
