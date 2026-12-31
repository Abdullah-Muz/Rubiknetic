"""G-24 (iv) b (P-215): the record-aware R10 selection step ``g6_rerun.select_for_rerun``. If a selected trial has no
original record, the next trial in the same stage's SHA-256 ranking is re-run instead; the no-record trial stays a
failure in k/N. Synthetic folders and the FAKE executor only (committed D10 records replayed; no simulation, no MuJoCo,
no pilot_r2 file). UNSCORED. The active rule stays NO_RECORD_RERUN_RULE = "rerun_required" until (iv) b is reviewed
(P-215); these tests switch to "next_in_stage_ranking" by monkeypatch or argument."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import g6_combined as GC
import g6_exec as X
import g6_fake_executor as F
import g6_integrity as GI
import g6_rerun as RR
import g6_verdict as V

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
    """The ONE attempt registry of record, the original's (REVIEW2 C2: combined_verdict refuses a second one)."""
    return rerun_out.parent / "att.jsonl"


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
        _run(out, d, doc, F.FakeExecutor(src, outcomes={lost: "interrupt"}), attempt_registry=tmp_path / "att.jsonl")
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
    """run_rerun and run_reattempt select through guarded_selection (review F1: stop settled, bookkeeping checked,
    selection recorded), which calls select_for_rerun; compare_runs and the D53 real re-run gate call select_for_rerun;
    none calls select_subset directly."""
    import inspect
    for fn in (RR.run_rerun, RR.run_reattempt):
        src = inspect.getsource(fn)
        assert "guarded_selection(" in src and "select_subset(" not in src, fn.__name__
    for fn in (RR.compare_runs, RR.guarded_selection):
        src = inspect.getsource(fn)
        assert "select_for_rerun(" in src and "select_subset(" not in src, fn.__name__
    rs = (Path(RR.__file__).resolve().parents[1] / "D53_g6_s1_tools" / "real_start.py").read_text(encoding="utf-8")
    body = rs.split("def rerun_real_start", 1)[1]
    assert "GR.select_for_rerun(" in body and "GR.select_subset(" not in body


# ------------------------------------------- review REVIEW_G24_IVB.md F1-F3 (fixes of 2026-12-22, synthetic only)
def _key(doc, tid):
    t = next(t for t in doc["trials"] if t["tid"] == tid)
    return (t["exp"], t["tid"])


def _orig(tmp_path, reg, ended: bool):
    """Two-trial original in registry ``reg``; the first-ranked trial ``top`` interrupted. ended=False: stops as soon
    as ``other`` has a record (resumable); ended=True: MAX_STARTS used and ``top`` recorded at the last start."""
    two = {t: SIX[t] for t in ("s28145", "s28146")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    top = RR.select_subset(doc)["tids"][0]
    other = next(t["tid"] for t in doc["trials"] if t["tid"] != top)
    out = tmp_path / "o"
    for i in range(X.MAX_STARTS if ended else X.MAX_STARTS - 1):
        oc = {} if (ended and i == X.MAX_STARTS - 1) else {top: "interrupt"}
        try:
            _run(out, d, doc, F.FakeExecutor(src, outcomes=oc), attempt_registry=reg)
        except X.Interrupted:
            pass
        if not ended and R4.record_path(out, _key(doc, other)).exists():
            break
    return d, doc, src, out, top, other


def _rr(out, d, doc, rr, ex, reg, **kw):
    return RR.run_rerun(out, doc, rr, executor=ex, base=d, env=ENV, head="abc123", **_exec_kw(attempt_registry=reg),
                        **kw)


def test_F1a_stated_stop_is_recorded_and_the_original_never_resumes(tmp_path, monkeypatch):
    """F1 part 4: the stop stated to the re-run step is written to the registry; the original's resume is refused; the
    verdicts use the recorded stop (a contradicting statement is refused); the recorded R10 mismatch stands."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _orig(tmp_path, reg, ended=False)
    rr1 = tmp_path / "r1"
    r1 = _rr(out, d, doc, rr1, F.NondeterministicFakeExecutor(src), reg, original_stopped="abandoned")
    assert r1["selection"]["tids"] == [other]
    stop = RR.recorded_original_stop(reg, out)
    assert stop["reason"] == "abandoned" and stop["kind"] == GI.RUN_STOP_KIND
    with pytest.raises(X.Refusal, match="never resumes"):
        _run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)
    v0 = X.run_verdict(out, doc, d, attempt_registry=reg, **KW)            # no run_stopped argument given
    assert v0["run_stop_recorded"]["reason"] == "abandoned" and v0["aggregate"]["status"] == "REPORTED"
    assert top in v0["aggregate"]["counted_without_record"]
    with pytest.raises(ValueError, match="contradicts"):
        X.run_verdict(out, doc, d, run_stopped="compute_cap", attempt_registry=reg, **KW)
    with pytest.raises(X.Refusal, match="recorded as"):
        _rr(out, d, doc, tmp_path / "rx", F.FakeExecutor(src), reg, original_stopped="compute_cap")
    v = GC.combined_verdict(out, doc, d, rerun_out=rr1, rerun_attempt_registry=reg, attempt_registry=reg, **KW)
    assert v["combined_status"] == "INVALID"


def test_F1a_per_original_accounting_alone_makes_a_later_attempt_invalid(tmp_path, monkeypatch):
    """F1 part 1 as a second line of defence: with the durable-stop refusal switched off, the reviewer's F1a scenario
    (resume, then a second re-run over another subset) still ends INVALID: the second R10 attempt over the same
    original is a repeat, whatever subset it re-ran."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    monkeypatch.setattr(GI, "stop_resume_problems", lambda lines, aid: [])
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _orig(tmp_path, reg, ended=False)
    rr1 = tmp_path / "r1"
    _rr(out, d, doc, rr1, F.NondeterministicFakeExecutor(src), reg, original_stopped="abandoned")
    c1 = RR.compare_runs(out, rr1, doc, d, attempt_registry=reg, **KW)
    RR.record_comparison(reg, rr1, c1, out, c1["selection"])
    _run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)          # allowed only because the guard is off
    rr2 = tmp_path / "r2"
    assert _rr(out, d, doc, rr2, F.FakeExecutor(src), reg)["selection"]["tids"] == [top]
    v = GC.combined_verdict(out, doc, d, rerun_out=rr2, rerun_attempt_registry=reg, attempt_registry=reg, **KW)
    assert v["combined_status"] == "INVALID"
    assert any("counted per original run" in m for m in v["rerun"]["mismatches"])


def test_F1b_withheld_record_refuses_the_selection(tmp_path, monkeypatch):
    """F1 part 3: presence must agree with the original's ledger; a withheld record (and a record without a ledger
    line, and a record whose bytes differ from the ledger) refuses the re-run before anything is written."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _orig(tmp_path, reg, ended=True)
    p = R4.record_path(out, _key(doc, top))
    hide = tmp_path / "hidden.json"
    shutil.move(p, hide)
    with pytest.raises(X.Refusal, match="bookkeeping"):
        _rr(out, d, doc, tmp_path / "r1", F.FakeExecutor(src), reg)
    assert not (tmp_path / "r1").exists()
    shutil.move(hide, p)
    raw = p.read_bytes()
    p.write_bytes(raw + b" ")
    assert any("differs from the ledger" in x for x in RR.original_record_problems(out))
    p.write_bytes(raw)
    assert RR.original_record_problems(out) == []
    (out / R4.STARTS).write_text((out / R4.STARTS).read_text() + "{}\n")   # review F5: padding breaks the chain
    assert RR.original_record_problems(out)


def test_F1b_per_original_accounting_alone_makes_a_later_attempt_invalid(tmp_path, monkeypatch):
    """F1 part 1 as a second line of defence: with the ledger check switched off, the reviewer's F1b scenario (withheld
    record, first re-run, record restored, second re-run) still ends INVALID."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    monkeypatch.setattr(RR, "original_record_problems", lambda out, *a, **kw: [])
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _orig(tmp_path, reg, ended=True)
    p = R4.record_path(out, _key(doc, top))
    hide = tmp_path / "hidden.json"
    shutil.move(p, hide)
    rr1 = tmp_path / "r1"
    assert _rr(out, d, doc, rr1, F.NondeterministicFakeExecutor(src), reg)["selection"]["tids"] == [other]
    c1 = RR.compare_runs(out, rr1, doc, d, attempt_registry=reg, **KW)
    RR.record_comparison(reg, rr1, c1, out, c1["selection"])
    shutil.move(hide, p)
    rr2 = tmp_path / "r2"
    _rr(out, d, doc, rr2, F.FakeExecutor(src), reg)
    v = GC.combined_verdict(out, doc, d, rerun_out=rr2, rerun_attempt_registry=reg, attempt_registry=reg, **KW)
    assert v["combined_status"] == "INVALID"
    assert any("counted per original run" in m for m in v["rerun"]["mismatches"])


def test_F1_recorded_selection_and_rule_are_checked_at_compare(tmp_path, monkeypatch):
    """F1 part 2: the declaration carries the original's identity and the selection with its rule; a comparison under
    another rule (an in-process override) or another subset is a mismatch, so the run is INVALID."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _orig(tmp_path, reg, ended=False)
    rr = tmp_path / "r"
    _rr(out, d, doc, rr, F.FakeExecutor(src), reg, original_stopped="abandoned")
    decl = RR.attempt_line_of(GI.read_registry(reg), rr)
    assert decl["r10_selection"]["no_record_rule"] == B and decl["r10_selection"]["tids"] == [other]
    assert decl["r10_of"]["original_attempt_id"] == RR.original_attempt_id(out)
    assert decl["r10_selection"]["original_stopped"] == "abandoned"
    assert RR.compare_runs(out, rr, doc, d, attempt_registry=reg, **KW)["status"] == "REPRODUCED"
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", "rerun_required")
    c = RR.compare_runs(out, rr, doc, d, attempt_registry=reg, **KW)
    assert c["status"] == "NOT_REPRODUCED" and any("recorded at the re-run's declaration" in m for m in c["mismatches"])


def test_F2_rule_b_refused_unless_both_g27_rules_count_as_failure(tmp_path, monkeypatch):
    doc = _two_stage_list()
    assert RR.g27_problems() == []
    for const, alts in (("NO_RECORD_RULE", ("exclude", "report_separately")),
                        ("NEVER_STARTED_AT_END_RULE", ("exclude", "report_separately"))):
        for val in alts:
            monkeypatch.setattr(V, const, val)
            with pytest.raises(ValueError, match="F2"):
                RR.select_for_rerun(doc, tmp_path, rule=B)
            monkeypatch.undo()
    assert RR.select_for_rerun(doc, tmp_path)["tids"] == RR.select_subset(doc)["tids"]    # rule a: not affected


def test_F3_short_stage_lists_states_and_guards_what_it_passes_over(tmp_path):
    doc = _two_stage_list(8)
    s_rank = _ranked(doc, "inverse_of_g4_draw")
    _touch(tmp_path, doc, ({t["tid"] for t in doc["trials"]} - set(s_rank)) | {s_rank[2]})
    sel = RR.select_for_rerun(doc, tmp_path, k=2, rule=B)
    assert sel["stages"]["inverse_of_g4_draw"] == [s_rank[0], s_rank[2]]
    assert sel["skipped_no_record"] == {"inverse_of_g4_draw": [s_rank[1]]}
    assert sel["stages_without_record"] == ["inverse_of_g4_draw"]
    st = RR.substitution_statement(sel)
    assert s_rank[1] in st and "fewer than k = 2" in st
    with pytest.raises(RR.Refusal, match="can still resume"):
        RR.select_for_rerun(doc, tmp_path, k=2, rule=B, require_ended=True)
