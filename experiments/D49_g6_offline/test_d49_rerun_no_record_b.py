"""G-24 (iv) b (P-215): the record-aware R10 selection step ``g6_rerun.select_for_rerun``. If a selected trial has no
original record, the next trial in the same stage's SHA-256 ranking is re-run instead; the no-record trial stays a
failure in k/N. Synthetic folders and the FAKE executor only (committed D10 records replayed; no simulation, no MuJoCo,
no pilot_r2 file). UNSCORED. The active rule stays NO_RECORD_RERUN_RULE = "rerun_required" until (iv) b is reviewed
(P-215); these tests switch to "next_in_stage_ranking" by monkeypatch or argument."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import g6_combined as GC
import g6_exec as X
import g6_fake_executor as F
import g6_rerun as RR

R4 = X.R4
B = "next_in_stage_ranking"
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
SIX = {t: int(t[1:]) for t in F.D10_TIDS}
KW = {"code": CODE, "git": lambda *a: ""}


def _exec_kw(**kw):
    for k, v in {"in_process": True, "check_git": False, "mem_available": lambda: 10.0, "find_workers": lambda o: [],
                 "load_retry_sleep_s": 0.0, "code": CODE, "log": lambda s: None}.items():
        kw.setdefault(k, v)
    return kw


def _run(out, d, doc, ex, **kw):
    doc2, info = X.load_g6_trials(doc, base=d)
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=ex, **_exec_kw(**kw))


def _reg(rerun_out):
    return rerun_out.parent / f"{rerun_out.name}_attempts.jsonl"


def _two_stage_list(n=6) -> dict:
    """A bare registered list (no file of it exists): trials 0-2 stage S, 3-5 stage R."""
    ts = []
    for i in range(n):
        kind = "inverse_of_g4_draw" if i < n // 2 else "uniform_random_state"
        ts.append({"exp": "G6x", "tid": f"t{i}", "seed": 52000 + i, "draw_rule": {"kind": kind}})
    return {"trials": ts}


def _ranked(doc, stage):
    ts = [t for t in doc["trials"] if RR.stage_of(t) == stage]
    return [t["tid"] for t in sorted(ts, key=lambda t: (RR.rank_key(RR.RERUN_SEED, t), t["exp"], t["tid"]))]


def _touch(out: Path, doc, tids, content=b"not json at all"):
    """Record files by presence only: deliberately unparseable, so a selection that opened them would fail."""
    for t in doc["trials"]:
        if t["tid"] in tids:
            p = R4.record_path(out, (t["exp"], t["tid"]))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(content)


# ------------------------------------------------------------------------------------------------ rule constants
def test_rule_b_is_built_and_the_code_default_stays_a_until_reviewed():
    assert RR.NO_RECORD_RERUN_RULES == ("rerun_required", B)
    assert RR.NO_RECORD_RERUN_RULE == "rerun_required"            # P-215: until (iv) b is reviewed before the freeze
    with pytest.raises(ValueError):
        RR.select_for_rerun(_two_stage_list(), None, rule="something_else")
    with pytest.raises(ValueError):
        RR.select_for_rerun(_two_stage_list(), None, rule=B)       # b needs the original run folder


def test_rule_a_is_exactly_the_outcome_blind_subset(tmp_path):
    doc = _two_stage_list()
    assert RR.select_for_rerun(doc, tmp_path / "missing") == RR.select_subset(doc)   # no folder read under a
    assert RR.select_for_rerun(doc, None, k=2) == RR.select_subset(doc, k=2)


# ------------------------------------------------------------------------------------------------ rule b selection
def test_b_with_every_record_present_equals_the_subset(tmp_path):
    doc = _two_stage_list()
    _touch(tmp_path, doc, {t["tid"] for t in doc["trials"]})
    a, b = RR.select_subset(doc), RR.select_for_rerun(doc, tmp_path, rule=B)
    assert b["tids"] == a["tids"] and b["keys"] == a["keys"] and b["stages"] == a["stages"]
    assert b["no_record_rule"] == B and b["substitutions"] == [] and b["skipped_no_record"] == {}


def test_b_takes_the_next_ranked_trial_of_the_same_stage_only(tmp_path):
    doc = _two_stage_list()
    s_rank, r_rank = _ranked(doc, "inverse_of_g4_draw"), _ranked(doc, "uniform_random_state")
    # stage S: the first two ranked trials left no record; stage R: every record present
    _touch(tmp_path, doc, {s_rank[2]} | set(r_rank))
    sel = RR.select_for_rerun(doc, tmp_path, rule=B)
    assert sel["stages"] == {"inverse_of_g4_draw": [s_rank[2]], "uniform_random_state": [r_rank[0]]}
    assert sel["skipped_no_record"] == {"inverse_of_g4_draw": s_rank[:2]}
    assert sel["substitutions"] == [{"stage": "inverse_of_g4_draw", "skipped": s_rank[:2], "taken": [s_rank[2]]}]
    order = [t["tid"] for t in doc["trials"]]
    assert sel["tids"] == sorted(sel["tids"], key=order.index)    # registered order, as select_subset
    assert [k[1] for k in sel["keys"]] == sel["tids"]
    assert set(sel["ranking"]) == set(sel["tids"]) | set(s_rank[:2])
    # deterministic, and the record CONTENT is never read (the touched files are not JSON)
    assert RR.select_for_rerun(doc, tmp_path, rule=B) == sel
    sub = RR.subset_document(doc, sel)
    assert [t["tid"] for t in sub["trials"]] == sel["tids"]


def test_b_with_k_two_skips_only_the_missing_trials(tmp_path):
    doc = _two_stage_list(8)
    s_rank = _ranked(doc, "inverse_of_g4_draw")
    _touch(tmp_path, doc, {t["tid"] for t in doc["trials"]} - {s_rank[1]})
    sel = RR.select_for_rerun(doc, tmp_path, k=2, rule=B)
    assert sel["stages"]["inverse_of_g4_draw"] == [s_rank[0], s_rank[2]]
    assert sel["skipped_no_record"] == {"inverse_of_g4_draw": [s_rank[1]]}


def test_b_stage_without_any_record_keeps_rule_a_for_that_stage(tmp_path):
    """No recorded trial in a stage: nothing to reproduce there; the first-ranked trial stays selected and is a
    no-record case (RERUN_REQUIRED, never INVALID), as under rule a, and the selection says so."""
    doc = _two_stage_list()
    r_rank = _ranked(doc, "uniform_random_state")
    _touch(tmp_path, doc, set(r_rank))
    sel = RR.select_for_rerun(doc, tmp_path, rule=B)
    s_rank = _ranked(doc, "inverse_of_g4_draw")
    assert sel["stages"]["inverse_of_g4_draw"] == [s_rank[0]]
    assert sel["skipped_no_record"] == {} and sel["substitutions"] == []
    assert sel["stages_without_record"] == ["inverse_of_g4_draw"]


def test_b_refuses_a_substitution_while_the_original_can_resume(tmp_path):
    doc = _two_stage_list()
    s_rank = _ranked(doc, "inverse_of_g4_draw")
    _touch(tmp_path, doc, {t["tid"] for t in doc["trials"]} - {s_rank[0]})
    with pytest.raises(RR.Refusal, match="can still resume"):
        RR.select_for_rerun(doc, tmp_path, rule=B, require_ended=True)
    assert RR.select_for_rerun(doc, tmp_path, rule=B, require_ended=True, original_stopped="abandoned")["substitutions"]
    (tmp_path / R4.STARTS).write_text("".join(f"{{\"k\": {i}}}\n" for i in range(X.MAX_STARTS)))
    assert RR.select_for_rerun(doc, tmp_path, rule=B, require_ended=True)["substitutions"]
    with pytest.raises(ValueError):
        RR.select_for_rerun(doc, tmp_path, rule=B, require_ended=True, original_stopped="bored")
    # no substitution needed: nothing to refuse, even if the original could resume
    _touch(tmp_path, doc, {s_rank[0]})
    (tmp_path / R4.STARTS).unlink()
    assert RR.select_for_rerun(doc, tmp_path, rule=B, require_ended=True)["substitutions"] == []


# ------------------------------------------------------------------------------------- end to end, FAKE executor
def _lost_original(tmp_path):
    two = {t: SIX[t] for t in ("s28145", "s28146")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    out, reg = tmp_path / "o", tmp_path / "att.jsonl"
    lost = RR.select_subset(doc)["tids"][0]                             # the first-ranked trial (k = 1, one stage)
    for _ in range(X.MAX_STARTS):                                       # it never leaves a record; the run ends
        try:
            _run(out, d, doc, F.FakeExecutor(src, outcomes={lost: "interrupt"}), attempt_registry=reg)
        except X.Interrupted:
            pass
    other = next(t["tid"] for t in doc["trials"] if t["tid"] != lost)
    return d, doc, src, out, reg, lost, other


def test_b_end_to_end_reruns_the_next_trial_and_keeps_the_failure_in_k_over_n(tmp_path, monkeypatch):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    d, doc, src, out, reg, lost, other = _lost_original(tmp_path)
    rr = tmp_path / "r"
    r = RR.run_rerun(out, doc, rr, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123",
                     **_exec_kw(attempt_registry=_reg(rr)))
    assert r["written"] == 1 and r["selection"]["tids"] == [other]
    assert r["selection"]["substitutions"] == [{"stage": "inverse_of_g4_draw", "skipped": [lost], "taken": [other]}]
    c = RR.compare_runs(out, rr, doc, d, attempt_registry=_reg(rr), **KW)
    assert c["status"] == "REPRODUCED" and c["no_record_cases"] == [] and c["mismatches"] == [], c["mismatches"]
    assert c["no_record_rule"] == B and lost in c["substitution_statement"] and other in c["substitution_statement"]
    v = GC.combined_verdict(out, doc, d, rerun_out=rr, rerun_attempt_registry=_reg(rr), attempt_registry=reg, **KW)
    agg = v["primary"]["aggregate"]
    assert agg["status"] == "REPORTED" and lost in agg["failed_tids"]  # the no-record trial stays a failure in k/N
    assert v["rerun_status"] == "REPRODUCED" and v["combined_status"] == "REPORTED"
    assert not any("R10" in u for u in v["unresolved"])
    assert lost in v["rerun_substitution_statement"] and "failure in k/N" in v["rerun_substitution_statement"]


def test_rule_a_on_the_same_original_stays_rerun_required(tmp_path):
    """The code default (a, until review): the same lost trial is a no-record case, RERUN_REQUIRED, never INVALID."""
    d, doc, src, out, reg, lost, _other = _lost_original(tmp_path)
    rr = tmp_path / "r"
    RR.run_rerun(out, doc, rr, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123",
                 **_exec_kw(attempt_registry=_reg(rr)))
    v = GC.combined_verdict(out, doc, d, rerun_out=rr, rerun_attempt_registry=_reg(rr), attempt_registry=reg, **KW)
    assert v["combined_status"] == "RERUN_REQUIRED" and v["rerun_substitution_statement"] is None
    assert v["rerun"]["selection"]["tids"] == [lost]


def test_b_refuses_the_rerun_before_the_original_has_ended(tmp_path, monkeypatch):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    two = {t: SIX[t] for t in ("s28145", "s28146")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    out = tmp_path / "o"
    lost = RR.select_subset(doc)["tids"][0]
    with pytest.raises(X.Interrupted):                                  # one start only: the run can still resume
        _run(out, d, doc, F.FakeExecutor(src, outcomes={lost: "interrupt"}), attempt_registry=tmp_path / "a.jsonl")
    rr = tmp_path / "r"
    with pytest.raises(RR.Refusal, match="can still resume"):
        RR.run_rerun(out, doc, rr, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123",
                     **_exec_kw(attempt_registry=_reg(rr)))
    assert not rr.exists()                                              # nothing written


def test_b_rerun_that_ends_without_a_record_is_still_a_no_record_case(tmp_path, monkeypatch):
    """(iv) b only replaces a trial without an ORIGINAL record; a re-run that ends without one stays RERUN_REQUIRED."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    d, doc, src, out, reg, lost, other = _lost_original(tmp_path)
    rr = tmp_path / "r"
    with pytest.raises(X.Interrupted):
        RR.run_rerun(out, doc, rr, executor=F.FakeExecutor(src, outcomes={other: "interrupt"}), base=d, env=ENV,
                     head="abc123", **_exec_kw(attempt_registry=_reg(rr)))
    c = RR.compare_runs(out, rr, doc, d, attempt_registry=_reg(rr), rerun_stopped="abandoned", **KW)
    assert c["status"] == "NOT_REPRODUCED" and c["mismatches"] == [] and len(c["no_record_cases"]) == 1
    assert other in c["no_record_cases"][0]


def test_select_cli_takes_the_original_folder(tmp_path, monkeypatch, capsys):
    doc = _two_stage_list()
    s_rank = _ranked(doc, "inverse_of_g4_draw")
    _touch(tmp_path / "o", doc, {t["tid"] for t in doc["trials"]} - {s_rank[0]})
    tf = tmp_path / "trials.json"
    tf.write_text(json.dumps(doc))
    assert RR.main(["select", "--trials", str(tf)]) == 0                # rule a: the list alone
    assert json.loads(capsys.readouterr().out)["tids"] == RR.select_subset(doc)["tids"]
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    assert RR.main(["select", "--trials", str(tf), "--out", str(tmp_path / "o")]) == 0
    assert s_rank[1] in json.loads(capsys.readouterr().out)["stages"]["inverse_of_g4_draw"]
    assert RR.main(["select", "--trials", str(tf)]) == 2                # b without --out: refused
    assert "--out" in capsys.readouterr().err


def test_every_selection_site_uses_the_record_aware_step():
    """run_rerun, compare_runs, run_reattempt and the D53 real re-run gate select through select_for_rerun only."""
    import inspect
    for fn in (RR.run_rerun, RR.compare_runs, RR.run_reattempt):
        src = inspect.getsource(fn)
        assert "select_for_rerun(" in src and "select_subset(" not in src, fn.__name__
    rs = (Path(RR.__file__).resolve().parents[1] / "D53_g6_s1_tools" / "real_start.py").read_text(encoding="utf-8")
    body = rs.split("def rerun_real_start", 1)[1]
    assert "GR.select_for_rerun(" in body and "GR.select_subset(" not in body
