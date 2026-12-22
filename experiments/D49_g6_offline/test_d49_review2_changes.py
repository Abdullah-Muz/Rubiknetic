"""Changes C1-C3, R2-6 and R2-9 of the second review of G-24 (iv) b (REVIEW2_G24_IVB.md; answered in
RESPONSE_REVIEW2_G24_IVB.md). Synthetic folders and the FAKE executor only (committed D10 records replayed; no
simulation, no MuJoCo, no pilot_r2 file). UNSCORED. NO_RECORD_RERUN_RULE stays "rerun_required"; rule b is switched on
by monkeypatch where a test needs it.

C1: every G6 run logs its records in the attempt registry and the verdict, a resume and rule b's selection check them.
    Crash at every point between linking a record, its LEDGER line and its registry line: the honest resume logs the
    record once and the run stays valid.
C2: combined_verdict refuses a second attempt registry (INVALID, both rules).
C3: a stated stop is written only after every check, immediately before the declaration; ``g6_rerun stop`` records a
    stop with no re-run.
R2-6: a resume checks the registry chain and heads. R2-9: under b an R10 folder must carry r10_of / r10_selection."""
from __future__ import annotations

import json

import pytest

import g6_combined as GC
import g6_exec as X
import g6_fake_executor as F
import g6_integrity as GI
import g6_rerun as RR
import test_d49_rerun_no_record_b as T

R4 = X.R4
A, B = "rerun_required", T.B
KW = T.KW


class Killed(Exception):
    pass


def _kill():
    raise Killed()


def _two(tmp_path):
    two = {t: T.SIX[t] for t in ("s28145", "s28146")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    return d, doc, src, tmp_path / "o", tmp_path / "att.jsonl"


def _aid(out):
    return R4.read_lines(out / R4.STARTS)[0]["attempt_id"]


def _record_lines(reg, out):
    return GI.logged_records(GI.read_registry(reg), _aid(out))


# ------------------------------------------------------------------------------------------------------------ C1
def test_C1_every_run_logs_each_record_with_its_sha256s(tmp_path):
    d, doc, src, out, reg = _two(tmp_path)
    T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)
    lines = _record_lines(reg, out)
    ledger = R4.read_lines(out / R4.LEDGER)
    assert len(lines) == len(doc["trials"]) == len(ledger)
    assert all(x["kind"] == GI.RUN_RECORD and not x.get("late") for x in lines)
    assert {(x["exp"], x["tid"], x["record_sha256"]) for x in lines} == {(x["exp"], x["tid"], x["sha256"]) for x in ledger}
    assert GI.logged_record_problems(out, GI.read_registry(reg), _aid(out)) == []
    assert GI.registry_problems(reg) == []
    v = X.run_verdict(out, doc, d, attempt_registry=reg, **KW)
    assert v["integrity_status"] is None, v["integrity_problems"]
    assert v["run_attempts"]["count"] == 1                    # record lines are never counted as attempts


@pytest.mark.parametrize("rule", [A, B])
def test_C1_consistent_deletion_is_invalid_and_refused_under_both_rules(tmp_path, monkeypatch, rule):
    """The R2-1 fabrication (record, arrays and LEDGER line deleted): the verdict is INVALID under both rules, a resume
    is refused, and under b the re-run is refused before anything is written."""
    import test_d49_review2_g24_ivb as R2
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    R2._fabricate_no_record(out, doc, top)
    v = X.run_verdict(out, doc, d, attempt_registry=reg, **KW)
    assert v["integrity_status"] == "INVALID"
    assert any("REVIEW2 C1" in p and "missing" in p for p in v["integrity_problems"])
    probs = RR.original_record_problems(out, reg)
    assert probs and all(p.startswith("original bookkeeping") for p in probs)
    if rule == B:
        with pytest.raises(X.Refusal, match="REVIEW2 C1"):
            T._rr(out, d, doc, tmp_path / "r", F.FakeExecutor(src), reg)
        assert not (tmp_path / "r").exists()


def test_C1_changed_record_or_array_and_a_second_write_are_found(tmp_path):
    d, doc, src, out, reg = _two(tmp_path)
    T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)
    lines = GI.read_registry(reg)
    k = R4.key_of(doc["trials"][0])
    rec = json.loads(R4.record_path(out, k).read_text())
    name = sorted(rec["array_files"])[0]
    ap = R4.array_path(out, k, name)
    ap.write_bytes(ap.read_bytes() + b"\0")
    assert any("array" in p and "REVIEW2 C1" in p for p in GI.logged_record_problems(out, lines, _aid(out)))
    dup = [x for x in lines if x.get("kind") == GI.RUN_RECORD][0]
    lines2 = lines + [{**dup, "seq": 99}]
    assert any("logged twice" in p for p in GI.logged_record_problems(out, lines2, _aid(out)))


def test_C1_resume_is_refused_when_a_logged_record_is_gone(tmp_path):
    """A consistent deletion in a resumable run: the resume would write the record again; it is refused."""
    import test_d49_review2_g24_ivb as R2
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=False)
    R2._fabricate_no_record(out, doc, other)
    with pytest.raises(X.Refusal, match="REVIEW2 C1"):
        T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)


@pytest.mark.parametrize("point", ["after_array_tmp", "after_array_link", "after_tmp", "after_link", "after_ledger",
                                   "after_registry_line"])
def test_C1_crash_between_record_ledger_and_registry_line_resumes_honestly(tmp_path, monkeypatch, point):
    """A crash at every point of writing one record (arrays, record link, LEDGER line, registry line): the honest
    resume finishes the run, every record is logged exactly once (late when the crash came before its registry line),
    the verdict holds, and rule b's bookkeeping check is clean, so the R10 re-run proceeds and reports."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    d, doc, src, out, reg = _two(tmp_path)
    kw = {"stop_after": 1} if point == "after_registry_line" else {"stop_after": 1, "stop_point": point, "kill": _kill}
    with pytest.raises((Killed, X.Interrupted)):
        T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg, **kw)
    first_key = (R4.read_lines(out / GI.BEGUN)[0]["exp"], R4.read_lines(out / GI.BEGUN)[0]["tid"])
    logged_before = {(x["exp"], x["tid"]) for x in _record_lines(reg, out)}
    assert logged_before == ({first_key} if point == "after_registry_line" else set())
    T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)          # the honest resume
    lines = _record_lines(reg, out)
    keys = [(x["exp"], x["tid"]) for x in lines]
    assert sorted(keys) == sorted(R4.key_of(t) for t in doc["trials"]) and len(set(keys)) == len(keys)
    late = {(x["exp"], x["tid"]) for x in lines if x.get("late")}
    assert late == ({first_key} if point in ("after_link", "after_ledger") else set())
    assert all(x["logged_at_start"] == 2 for x in lines if x.get("late"))
    assert GI.logged_record_problems(out, GI.read_registry(reg), _aid(out)) == []
    v = X.run_verdict(out, doc, d, attempt_registry=reg, **KW)
    assert v["integrity_status"] is None, v["integrity_problems"]
    assert RR.original_record_problems(out, reg) == []
    rr = tmp_path / "r"
    T._rr(out, d, doc, rr, F.FakeExecutor(src), reg)
    assert GC.combined_verdict(out, doc, d, rerun_out=rr, attempt_registry=reg, **KW)["combined_status"] == "REPORTED"


# ------------------------------------------------------------------------------------------------------------ C2
@pytest.mark.parametrize("rule", [A, B])
def test_C2_a_second_registry_is_refused_and_the_same_one_is_accepted(tmp_path, monkeypatch, rule):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    rr = tmp_path / "r"
    T._rr(out, d, doc, rr, F.FakeExecutor(src), reg)
    ok = GC.combined_verdict(out, doc, d, rerun_out=rr, attempt_registry=reg,
                             rerun_attempt_registry=tmp_path / "." / "att.jsonl", **KW)
    assert ok["combined_status"] == "REPORTED" and ok["registry_problems"] == []
    default = GC.combined_verdict(out, doc, d, rerun_out=rr, attempt_registry=reg, **KW)   # default: the original's
    assert default["combined_status"] == "REPORTED"
    other_reg = tmp_path / "copy.jsonl"
    other_reg.write_bytes(reg.read_bytes())
    GI.heads_path(other_reg).write_bytes(GI.heads_path(reg).read_bytes())
    bad = GC.combined_verdict(out, doc, d, rerun_out=rr, attempt_registry=reg, rerun_attempt_registry=other_reg, **KW)
    assert bad["combined_status"] == "INVALID" and "REVIEW2 C2" in bad["registry_problems"][0]


# ------------------------------------------------------------------------------------------------------------ C3
def test_C3_a_rerun_refused_by_execute_records_no_stop(tmp_path, monkeypatch):
    """The selection passes, then execute refuses (memory below the floor): no stop and no declaration is written."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=False)
    before = reg.read_bytes()
    with pytest.raises(X.Refusal, match="refusing start"):
        RR.run_rerun(out, doc, tmp_path / "r", executor=F.FakeExecutor(src), base=d, env=T.ENV, head="abc123",
                     original_stopped="abandoned", **T._exec_kw(attempt_registry=reg, mem_available=lambda: 0.5))
    assert RR.recorded_original_stop(reg, out) is None and reg.read_bytes() == before


def test_C3_the_stop_is_written_immediately_before_the_declaration(tmp_path, monkeypatch):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=False)
    n0 = len(GI.read_registry(reg))
    rr = tmp_path / "r"
    T._rr(out, d, doc, rr, F.FakeExecutor(src), reg, original_stopped="abandoned")
    new = GI.read_registry(reg)[n0:]
    assert new[0]["kind"] == GI.RUN_STOP_KIND and new[0]["reason"] == "abandoned"
    assert new[1].get("r10_log") and new[1]["r10_selection"]["original_stopped"] == "abandoned"
    with pytest.raises(X.Refusal, match="never resumes"):
        T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)


def test_C3_stop_command_records_a_stop_without_a_rerun(tmp_path, capsys):
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=False)
    assert RR.main(["stop", "--out", str(out), "--reason", "compute_cap", "--attempt-registry", str(reg)]) == 0
    assert RR.recorded_original_stop(reg, out)["reason"] == "compute_cap"
    assert RR.main(["stop", "--out", str(out), "--reason", "abandoned", "--attempt-registry", str(reg)]) \
        == X.EXIT_REFUSED
    assert "recorded as" in capsys.readouterr().err
    with pytest.raises(X.Refusal, match="never resumes"):
        T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)


# ---------------------------------------------------------------------------------------------------------- R2-6
@pytest.mark.parametrize("how", ["blank_stop_line", "cut_heads"])
def test_R2_6_resume_checks_the_registry_chain_and_heads(tmp_path, monkeypatch, how):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=False)
    if how == "blank_stop_line":
        T._rr(out, d, doc, tmp_path / "r1", F.FakeExecutor(src), reg, original_stopped="abandoned")
        raw = reg.read_bytes().splitlines(keepends=True)
        i = next(j for j, x in enumerate(raw) if x.strip() and json.loads(x).get("kind") == GI.RUN_STOP_KIND)
        raw[i] = b" " * (len(raw[i]) - 1) + b"\n"
        reg.write_bytes(b"".join(raw))
    else:
        hp = GI.heads_path(reg)
        hp.write_bytes(b"".join(hp.read_bytes().splitlines(keepends=True)[:-1]))
    with pytest.raises(X.Refusal, match="R2-6"):
        T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)


# ---------------------------------------------------------------------------------------------------------- R2-9
@pytest.mark.parametrize("rule", [A, B])
def test_R2_9_rerun_without_declaration_fields_is_a_guard_problem_under_b(tmp_path, monkeypatch, rule):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    sel = RR.select_for_rerun(doc, out)
    sub, info = X.load_g6_trials(RR.subset_document(doc, sel), base=d)
    man = json.loads((out / R4.MANIFEST).read_text())
    rr = tmp_path / "r"
    X.execute(rr, sub, info, man["commit"], T.ENV, "abc123", executor=F.FakeExecutor(src),
              **T._exec_kw(attempt_registry=reg))
    c = RR.compare_runs(out, rr, doc, d, attempt_registry=reg, **KW)
    if rule == B:
        assert c["status"] == "NOT_REPRODUCED" and any("R2-9" in p for p in c["r10_guard_problems"])
    else:
        assert c["status"] == "REPRODUCED" and c["r10_guard_problems"] == []
