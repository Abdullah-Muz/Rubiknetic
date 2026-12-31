"""Review IR-11: the record-format change (g6.execution_order) in the writer, both scorers and the R10 comparison.
FAKE executor only (replays tours of round 4 read-only; no simulation). Does not read any pilot_r2 file.
UNSCORED."""
from __future__ import annotations

import ast
import copy
import json
import os
import shutil

import pytest

import d49_readonly as RO
import d49_relog_testsupport as RELOG
import g6_combined as GC
import g6_exec as X
import g6_fake_executor as F
import g6_integrity as GI
import g6_rerun as RR
import g6_rescore as RS
import g6_verdict as V
from rubiknetic.g6 import record_order as RORD

R4 = X.R4
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
TWO = {"s28145": 28145, "s28147": 28147}
KW = {"code": CODE, "git": lambda *a: ""}


def _tour(tid="s28145"):
    return F.fixture_record(tid)


@pytest.fixture(scope="module")
def adapted():
    return V.adapt_g4_record(_tour())


def _sorted_copy(rec):
    return json.loads(json.dumps(rec, sort_keys=True))


# ------------------------------------------------------------------------------------------------- unit: the format
def test_writer_lists_every_ordered_field_in_object_order():
    rec = _tour()
    eo = RORD.execution_order(rec)
    assert eo["schema"] == RORD.ORDER_SCHEMA and set(eo) == {"schema", *RORD.ORDERED_FIELDS}
    for f in RORD.ORDERED_FIELDS:
        assert eo[f] == list(rec[f])
    assert eo["turn_logs"] == ["t2", "t8", "t10", "t12", "t14", "t16"]         # FACT (round 4, s28173): not sorted order
    assert sorted(eo["handoff_logs"]) != eo["handoff_logs"]                      # "10" sorts before "2"


def test_old_format_and_bad_lists_are_rejected_with_reasons(adapted):
    assert RORD.order_problems(adapted) == []
    old = copy.deepcopy(adapted)
    del old["g6"]["execution_order"]
    (p,) = RORD.order_problems(old)
    assert "g6.execution_order missing" in p and "IR-11" in p and "d49-g6-record-block-v1" in p
    assert RORD.order_problems(_tour())                                           # a G4 record: rejected
    # no ordered object (e.g. a harness-exception record): nothing to order, no block needed
    assert RORD.order_problems({"harness_exception": "x"}) == []
    cases = {
        "schema": lambda e: e.update(schema="v0"),
        "missing key": lambda e: e["phases"].pop(),
        "extra key": lambda e: e["turn_logs"].append("t99"),
        "duplicate": lambda e: e["turn_logs"].append(e["turn_logs"][0]),
        "not a list": lambda e: e.update(handoff_logs="1 2 3"),
        "unknown field": lambda e: e.update(carry_logs=[]),
        "list for absent field": None,
    }
    for name, fn in cases.items():
        r = copy.deepcopy(adapted)
        if fn is None:
            del r["phase_end_core_pose"]
        else:
            fn(r["g6"]["execution_order"])
        probs = RORD.order_problems(r)
        assert probs and all(x.startswith("record format") for x in probs), name
        assert RS.order_problems(r), name                                        # the re-scorer's copy agrees
        assert V.evaluate_solve(r)["failures"][0].startswith("[5.1 record-format]"), name
    assert RS.order_problems(old) and RS.order_problems(adapted) == []


def test_view_restores_execution_order_from_a_key_sorted_copy(adapted):
    canon = _sorted_copy(adapted)
    view, probs = RORD.ordered_view(canon)
    assert probs == []
    assert list(canon["turn_logs"]) != list(adapted["turn_logs"])
    assert list(canon["handoff_logs"]) != list(adapted["handoff_logs"])
    for f in RORD.ORDERED_FIELDS:
        assert list(view[f]) == list(adapted[f]), f
    assert RORD.ordered_view(view)[0] == view                                    # idempotent


def test_key_sorted_record_scores_the_same_in_both_scorers(adapted):
    """The primary verdict, per-op attribution, H3 and the re-scorer give the same result on the record and on a
    key-sorted copy (what IR-11's probe asked); a G4 criterion that reads order (turn_entries) is fed the view."""
    canon = _sorted_copy(adapted)
    t = V.JudgedTrial(draw_seed=adapted["g6"]["draw_seed"], scramble=adapted["g6"]["scramble"], solution=adapted["g6"]["solution"])
    t.aim_angles = RO.aim_check().expected_of_file(F.R4_PLANS / f"seq_{adapted['plan_meta']['seed']}.json")
    a, b = V.evaluate_solve(adapted, t), V.evaluate_solve(canon, t)
    assert a["pass"] is b["pass"] is True
    assert a["ops"] == b["ops"] and a["exposures"] == b["exposures"]
    assert GI.h3_problems(("e", "t"), canon) == [] and GI.state_discontinuities(canon) == []
    ra, rb = RS.score_record(adapted), RS.score_record(canon)
    assert ra == rb and ra["pass_in_scope"] and ra["colour_solved"]
    assert [x[2] for x in RS._turns(canon)] == list(adapted["turn_logs"])


def test_rescore_format_copies_match_the_primary_by_static_parse():
    """The re-scorer does not import record_order; its copies of the format constants equal the primary's."""
    src = (RO.REPO / "src" / "rubiknetic" / "g6" / "record_order.py").read_text(encoding="utf-8")
    consts = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                consts[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    assert (RS.ORDER_SCHEMA, RS.ORDERED_FIELDS) == (consts["ORDER_SCHEMA"], consts["ORDERED_FIELDS"])
    assert "5.1 record-format" in RS.RESCORE_SCOPE and RORD.FAILURE_ID == "5.1 record-format"
    assert "record_order" not in (RO.HERE / "g6_rescore.py").read_text(encoding="utf-8")


def test_strict_defaults_are_named_constants():
    assert RORD.OLD_FORMAT_RULE == "reject" and GI.RECORD_FORMAT_RULE == "invalid_run"
    assert RR.KEY_ORDER_COMPARED is True and X.RECORD_BLOCK_SCHEMA == "d49-g6-record-block-v2"
    assert "src/rubiknetic/g6/record_order.py" in GI.CODE_FILES


# ---------------------------------------------------------------------------------------- run folders (fake executor)
def _exec_kw(**kw):
    for k, v in {"in_process": True, "check_git": False, "mem_available": lambda: 10.0, "find_workers": lambda o: [],
                 "load_retry_sleep_s": 0.0, "code": CODE, "log": lambda s: None}.items():
        kw.setdefault(k, v)
    return kw


def _run(out, d, doc, ex, **kw):
    doc2, info = X.load_g6_trials(doc, base=d)
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=ex, **_exec_kw(**kw))


def _rewrite(out, tid, fn, sort_keys=False, exp="G6fake", registry=None):
    p = out / exp / f"{tid}.json"
    rec = json.loads(p.read_text())
    fn(rec)
    data = json.dumps(rec, sort_keys=sort_keys).encode()
    os.chmod(p, 0o644)
    p.write_bytes(data)
    lp = out / R4.LEDGER
    lines = R4.read_lines(lp)
    for x in lines:
        if x["tid"] == tid:
            x["sha256"] = R4._sha(data)
    os.chmod(lp, 0o644)
    lp.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))
    RELOG.relog(out, registry)          # REVIEW2 C1: the registry's record line too (TEST SUPPORT, d49_relog_testsupport)


@pytest.fixture(scope="module")
def two(tmp_path_factory):
    d = tmp_path_factory.mktemp("ro2")
    doc, src = F.d10_fixture_trials(d / "plans", TWO, 500000)
    out = d / "run"
    assert _run(out, d / "plans", doc, F.FakeExecutor(src)) == 2
    return d / "plans", doc, src, out


@pytest.fixture
def two_copy(two, tmp_path):
    """A private copy of the run folder and of the plans with their attempt registry (REVIEW2 C1: a rewritten record
    is re-logged in the copy's registry, never in the shared one)."""
    plans, doc, src, out = two
    shutil.copytree(out, tmp_path / "run")
    shutil.copytree(plans, tmp_path / "plans")
    return tmp_path / "plans", json.loads(json.dumps(doc)), tmp_path / "run"


def test_key_sorted_run_folder_gives_the_same_combined_verdict(two, two_copy):
    plans, doc, _src, out = two
    _p, _d, out2 = two_copy
    for t in doc["trials"]:
        _rewrite(out2, t["tid"], lambda r: None, sort_keys=True)
    v1 = GC.combined_verdict(out, doc, plans, **KW)
    v2 = GC.combined_verdict(out2, doc, _p, **KW)
    assert v1["comparison"]["combined_status"] == v2["comparison"]["combined_status"] == "REPORTED"
    for tid in (t["tid"] for t in doc["trials"]):
        a, b = v1["primary"]["trials"][tid], v2["primary"]["trials"][tid]
        assert (a["pass"], a.get("failure_ids")) == (b["pass"], b.get("failure_ids")), tid
    assert v1["primary"]["aggregate"]["k_success"] == v2["primary"]["aggregate"]["k_success"] == 1


def test_old_format_record_in_a_folder_is_invalid_for_both_scorers(two_copy):
    plans, doc, out = two_copy
    tid = doc["trials"][0]["tid"]
    _rewrite(out, tid, lambda r: r["g6"].pop("execution_order"))
    v = GC.combined_verdict(out, doc, plans, **KW)
    assert v["primary"]["aggregate"]["status"] == "INVALID" and v["rescore"]["status"] == "INVALID"
    assert any("g6.execution_order missing" in str(p) for p in v["primary"]["integrity_problems"])
    assert any("record format" in p for p in v["rescore"]["problems"])
    assert v["comparison"]["combined_status"] == "INVALID" and v["comparison"]["agree"]


def test_r10_flags_an_old_format_record_with_the_format_reason(two, tmp_path):
    plans, doc, src, out = two
    rr = tmp_path / "rerun"
    reg = tmp_path / "attempts.jsonl"
    RR.run_rerun(out, doc, rr, executor=F.FakeExecutor(src), base=plans, env=ENV, head="abc123", k=1,
                 **_exec_kw(attempt_registry=reg))
    c = RR.compare_runs(out, rr, doc, plans, k=1, attempt_registry=reg, **KW)
    assert c["status"] == "REPRODUCED", c["mismatches"]
    tid = c["selection"]["tids"][0]
    _rewrite(rr, tid, lambda r: r["g6"].pop("execution_order"), registry=reg)
    c = RR.compare_runs(out, rr, doc, plans, k=1, attempt_registry=reg, **KW)
    assert c["status"] == "NOT_REPRODUCED"
    assert any("re-run record: record format" in m for m in c["mismatches"])
    assert any("g6.execution_order: only in original" in m for m in c["mismatches"])
