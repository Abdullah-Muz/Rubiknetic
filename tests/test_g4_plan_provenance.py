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


I3 = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
# per operation what the reckoning of the aiming angles reads (aim_check.py, P-277); nothing here is aimed
READ = {"turn": {"move": "U", "side": "+x"}, "b_receive": {"A_gid": "g:n-x:y+y"}, "a_receive": {"A_gid": "g:n+y:y+z"}, "carry": {}}


def plan_bytes(draw_seed: int, kinds, fail=None, x: float = 0.25) -> bytes:
    out = {"meta": {"moves": f"U{draw_seed % 7}", "allowed": ARGS["allowed_tag"], "seed": draw_seed,
                    "note": ARGS["note"]},
           "plan_cost": [len(kinds), 1], "steps": [], "unrun_edges": [],
           "ops": [{"op": k, "plan": {"x": x, "chosen": {"R_grasp": I3}, "Qc": I3}, **READ[k]} for k in kinds], "fail": fail,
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


# ---- path_touches and the gap result (P-278) ----------------------------------------------------------------------------
PROGRAMS = {"gap_check.py": "59275bdcec68accd0812a3507b4bf3ffd1381b8d35ca8d28850496639124a935",
            "gap_measure.py": "ace167e27877ab0b38344f874e6c5b0cc93fdd71b46d393db7173560272734c4",
            "plan_table.py": "b8865d1993e7b5e5b79ea5d2059cc571474040e6597deb2ac09907082c97353f"}


def _with_touching(doc, sha=None):
    """The clean trial's draw r = 0 touches instead of being unplannable."""
    doc = copy.deepcopy(doc)
    BEHAVIOUR[533000] = ("ok", CLEAN_KINDS)
    doc["skipped_draws"][0].update(reason="path_touches", evidence={
        "result": "path_touches", "plan_sha256": sha or _sha(plan_bytes(533000, CLEAN_KINDS)), "gap_result_sha256": "e" * 64})
    return doc


def _gaps(root, doc, near=(), go_on_row=None):
    """The gap result of the list's plans at its registered place, named by the list, and the log rows it needs."""
    row = {"path": "transit", "op": 1, "grip_depth": "c1", "word": "free", "start_jump_rad": 0.0,
           "below_5_mm": [{"gap": "arm_arm", "mm": m} for m in near]}
    (root / "reach.py").write_text("x = 1")

    def rows(rel):                                                                   # complete, and nothing in these plans is aimed
        need = SL.must_have(json.loads((root / rel).read_bytes())["ops"], set())
        return [row] + [{**row, "path": w, "op": i, "below_5_mm": []} for i, w, _ in sorted(need, key=str)]
    body = {"kind": "G4 gap check, version 2", "commit": "c1", "inputs": {"programs": PROGRAMS, "aim_numbers_sha256": SL._aim_check().REGISTERED, "scene_sha256": "s", "planner_files": {"reach.py": _sha(b"x = 1")}},
            "settings": {"jump_named_from_rad": 0.2, "shown_below_mm": 5.0, "aim": True, "grip_depths": "both", "planner_view": True},
            "plans": {t["plan"]: {"draw": t["draw_seed"], "plan_sha256": _sha((root / t["plan"]).read_bytes()), "aimed_receives": {}, "paths": rows(t["plan"])}
                      for t in doc["trials"]}}
    f = root / SL.GAP_RESULT_FILE
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"sha256": _sha(SL._canonical(body)), "body": body}))
    doc["gap_check"] = {"result_sha256": _sha(f.read_bytes()), "programs_sha256": SL.GAP_PROGRAMS["sha256"],
                        "below_5_mm": SL.gaps_below(body, doc["trials"]), "go_on_row": go_on_row}
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs" / "DECISION_LOG.md").write_text(f"| {SL.GAP_PROGRAMS['row']} | {SL.GAP_PROGRAMS['sha256']} | RECORDED |\n")
    return body


class Program:
    """In place of gap_check.py: confirm finds nothing, measure writes `new` (the first body with another commit)."""

    def __init__(self, body, confirm=(0, "in order"), rc=0, change=None):
        self.new, self.confirm, self.rc, self.calls = json.loads(json.dumps({**body, "commit": "c2"})), confirm, rc, []
        if change:
            change(self.new)

    def __call__(self, *a):
        self.calls.append(a)
        if a[0] == "confirm":
            return self.confirm
        if self.rc == 0:
            Path(a[a.index("--out") + 1]).write_text(json.dumps({"sha256": "", "body": self.new}))
        return self.rc, "28 plans" if self.rc == 0 else "REFUSED: planner files differ from the commit"


def test_a_touching_draw_must_compile_again_to_the_same_file(lst):
    root, doc = lst
    d = _with_touching(doc)
    rep = _run(root, d)
    assert rep["ok"], rep["problems"]
    e = next(e for e in rep["results"] if e["key"] == "skipped/33000/r0")
    assert (e["expected"], e["got"], e["problems"]) == ("path_touches", "ok", [])
    assert _has(_run(root, _with_touching(doc, sha="0" * 64))["problems"], "recompiled plan SHA-256")
    BEHAVIOUR[533000] = ("graph",)
    assert _has(_run(root, d)["problems"], "recompile gives 'not_plannable', the list records 'path_touches'")
    BEHAVIOUR[533000] = ("fail", CLEAN_KINDS, FAIL)
    assert _has(_run(root, d)["problems"], "recompile gives 'compile_failure', the list records 'path_touches'")


def test_a_draw_out_of_reach_must_compile_again_to_the_same_file(lst):
    root, doc = lst
    d = _with_touching(doc)
    d["skipped_draws"][0]["reason"] = d["skipped_draws"][0]["evidence"]["result"] = "target_out_of_reach"            # Y2
    assert _run(root, d)["ok"]
    BEHAVIOUR[533000] = ("graph",)
    assert _has(_run(root, d)["problems"], "the list records 'target_out_of_reach'")


def test_no_other_reason_and_no_trial_profits_from_it(lst):
    """Only a draw listed as path_touches may compile "ok"; a trial with that word as its result is a mismatch."""
    root, doc = lst
    BEHAVIOUR[533504] = ("ok", CLEAN_KINDS)
    assert _has(_run(root, doc)["problems"], "recompile gives 'ok', the list records 'compile_failure'")
    t = {"key": "x", "kind": "trial", "draw_seed": 1, "fault": None, "expect": {"result": "path_touches", "plan": "plans/none", "sequence": "U"}}
    assert _has(PP.compare(t, fake_compile(534000, ARGS), root)["problems"], "the list records 'path_touches'")


def test_the_gap_result_is_confirmed_and_measured_again(lst):
    root, doc = lst
    body = _gaps(root, doc)
    p = Program(body)
    rep = PP.gap_check(doc, root / "l.json", root, root / "t.json", root / "docs", p)
    assert rep["problems"] == [] and rep["sha256"] == doc["gap_check"]["result_sha256"]
    assert p.calls[0][:1] == ("confirm",) and p.calls[0][-2:] == ("--pin", SL.GAP_PROGRAMS["sha256"])
    assert p.calls[1][0] == "measure" and p.calls[1][-3:] == ("--grip-depths", "both", "--planner-view")
    assert "--no-aim" not in p.calls[1]                                              # measured again at the turned targets (P-277)
    look = lambda **k: PP.gap_check(doc, root / "l.json", root, root / "t.json", root / "docs", Program(body, **k))["problems"]  # noqa: E731
    assert _has(look(confirm=(1, "NOT IN ORDER: trial x touches")), "trial x touches")
    assert _has(look(rc=2), "were not measured again")


@pytest.mark.parametrize("change, text", [
    (lambda b: b["plans"]["plans/seq_534000.json"]["paths"][0].update(word="touches"), "differs in ['plans'], plans ['plans/seq_534000.json']"),
    (lambda b: b["inputs"].update(scene_sha256="other"), "differs in ['inputs']"),
    (lambda b: b["inputs"]["planner_files"].update({"reach.py": "2"}), "differs in ['inputs']"),
    (lambda b: b["plans"].pop("plans/seq_534000.json"), "differs in ['plans']")])
def test_an_edited_result_or_another_planner_or_scene_is_found_by_measuring_again(lst, change, text):
    """The first result is sound in itself (its checksums were made again after the edit)."""
    root, doc = lst
    body = _gaps(root, doc)
    assert _has(PP.gap_check(doc, root / "l.json", root, root / "t.json", root / "docs", Program(body, change=change))["problems"], text)


def test_the_log_rows_the_list_relies_on_are_read(lst):
    root, doc = lst
    body = _gaps(root, doc, near=(3.0,), go_on_row="P-900")
    look = lambda: PP.gap_check(doc, root / "l.json", root, root / "t.json", root / "docs", Program(body))["problems"]  # noqa: E731
    assert look() == ["DECISION_LOG has 0 rows P-900, not one"]
    log = root / "docs" / "DECISION_LOG.md"
    ok = log.read_text() + (f'| P-900 | Question, 2026-12-31: "Go on or stop?" Answer: "Go on" Gap result {doc["gap_check"]["result_sha256"]}. '
                            "Gaps below 5 mm: 2, smallest 3 mm. DECISION: GO ON WITH ALL 30 | **APPROVED (USER DECISION 2026-12-31)** |\n")
    log.write_text(ok)
    assert look() == []
    log.write_text(ok.replace("**APPROVED (USER DECISION 2026-12-31)**", "RECORDED"))
    assert _has(look(), "the status of row P-900")
    log.write_text(ok.replace("DECISION: GO ON WITH ALL 30", "DECISION: STOP THE FREEZE"))
    assert look() == ["row P-900: the user has stopped the freeze for this gap result"]
    log.write_text(ok.replace(SL.GAP_PROGRAMS["sha256"], "x"))
    assert _has(look(), f"row {SL.GAP_PROGRAMS['row']} does not hold")


def test_without_a_usable_gap_result_nothing_is_measured(lst):
    root, doc = lst
    body = _gaps(root, doc)
    (root / SL.GAP_RESULT_FILE).unlink()
    p = Program(body)
    assert _has(PP.gap_check(doc, root / "l.json", root, root / "t.json", root / "docs", p)["problems"], "unreadable") and p.calls == []


def test_main_writes_the_report_and_exit_codes(lst, monkeypatch, tmp_path):
    root, doc = lst
    prog = [Program(_gaps(root, doc))]
    monkeypatch.setattr(PP, "gap_program_real", lambda *a: prog[0](*a))
    G = ["--gap-table", str(root / "t.json")]
    monkeypatch.setattr(PP, "recompile_real", fake_compile)
    monkeypatch.setattr(PP, "git_real", git_ok)
    f = root / "scored_trials.json"
    f.write_text(json.dumps(doc))
    out = root / "rep" / "provenance.json"
    assert PP.main([str(f), "--plan-root", str(root), "--out", str(out), *G]) == 0
    rep = json.loads(out.read_text())
    assert rep["gaps"]["problems"] == [] and rep["gaps"]["confirm"] == "in order"
    good, prog[0] = prog[0], Program(prog[0].new, confirm=(1, "NOT IN ORDER"))
    assert PP.main([str(f), "--plan-root", str(root), "--out", str(out), *G]) == 1
    assert not json.loads(out.read_text())["ok"]
    prog[0] = good
    with pytest.raises(SystemExit):
        PP.main([str(f), "--plan-root", str(root)])                                  # the plan list is not optional
    assert PP.main([str(f), "--plan-root", str(root), *G, "--gap-work", str(root / "docs")]) == 2       # not empty
    assert rep["ok"] and rep["list"]["sha256"] == _sha(f.read_bytes()) and rep["n_match"] == 5
    BEHAVIOUR[533000] = ("ok", CLEAN_KINDS)
    assert PP.main([str(f), "--plan-root", str(root), "--out", str(out), *G]) == 1
    assert PP.main([str(f), "--plan-root", str(root), "--only", "nope", *G]) == 2
    assert PP.main([str(root / "missing.json"), *G]) == 2
    assert PP.main([str(f), "--workers", "0", *G]) == 2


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
