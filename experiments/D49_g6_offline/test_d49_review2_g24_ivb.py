"""INDEPENDENT RE-REVIEW of G-24 (iv) b after the author's fixes (b092a2c1), 2026-12-22. See REVIEW2_G24_IVB.md.

ADOPTED into the D49 suite on 2026-12-22 (moved from review_tests/test_review2_g24_ivb.py; RESPONSE_REVIEW2_G24_IVB.md).
No assertion, set-up line or helper was changed. Markers only: the strict xfails R2-1, R2-3 (both rules) and R2-7 were
removed because C1-C3 changed the behaviour; four tests that asserted the behaviour BEFORE the changes (R2-1 facts,
R2-1 control, R2-6, R2-9) now carry ``xfail(strict=True, raises=...)`` with the reason, because the change they
describe is the one REVIEW2 asked for (C1, R2-6, R2-9); the new behaviour is pinned in test_d49_review2_changes.py.

(Original note) NOT PART OF THE D49 SUITE unless the author adopts them (``review_tests/`` is not globbed by the D49 count check; the
repository's pytest testpaths is ``tests``). Synthetic folders and the FAKE executor only (committed D10 records
replayed); no MuJoCo: ``mujoco`` is blocked in sys.modules, so any import fails loudly.

Conventions: ``xfail(strict=True)`` = the test asserts the property the design SHOULD have and the finding is
confirmed (an unexpected pass fails the run, so a fix is noticed); ``test_LIMIT_*`` asserts an outcome that is
undetectable by files alone under BOTH rules (a general limit, not specific to b); other tests assert what holds.
Run (WSL, worktree root):
  PYTHONPATH=src:experiments/D49_g6_offline python -B -m pytest -p no:cacheprovider -q -rxX \
      experiments/D49_g6_offline/review_tests/test_review2_g24_ivb.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.modules.setdefault("mujoco", None)                # no MuJoCo in this review (import raises ImportError)

import pytest  # noqa: E402

import g6_combined as GC  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_rerun as RR  # noqa: E402
import test_d49_rerun_no_record_b as T  # noqa: E402  (the author's helpers, reused read-only)

R4 = X.R4
B, A = T.B, "rerun_required"
ENV, KW = T.ENV, T.KW


def _key(doc, tid):
    return T._key(doc, tid)


def _rr(out, d, doc, rr, ex, reg, **kw):
    return T._rr(out, d, doc, rr, ex, reg, **kw)


def _cmb(out, doc, d, rr, reg, rreg=None):
    return GC.combined_verdict(out, doc, d, rerun_out=rr, rerun_attempt_registry=rreg or reg, attempt_registry=reg,
                               **KW)


def _truncate_registry(reg: Path, n_keep: int) -> None:
    """Keep the first ``n_keep`` registry lines and the first ``n_keep`` heads lines (a consistent tail cut)."""
    for p in (reg, GI.heads_path(reg)):
        lines = p.read_bytes().splitlines(keepends=True)
        p.write_bytes(b"".join(lines[:n_keep]))


def _mismatching_first_rerun(out, d, doc, src, reg, tmp_path, **kw):
    rr1 = tmp_path / "r1"
    _rr(out, d, doc, rr1, F.NondeterministicFakeExecutor(src), reg, **kw)
    c1 = RR.compare_runs(out, rr1, doc, d, attempt_registry=reg, **KW)
    assert c1["status"] == "NOT_REPRODUCED" and c1["mismatches"]
    RR.record_comparison(reg, rr1, c1, out, c1["selection"])
    return rr1


# ============================================================ R2-1: fabricated "no record" in the original (b-specific)
def _fabricate_no_record(out, doc, tid):
    """Delete a trial's record, its array files and its LEDGER line, as if the trial had begun and never written a
    record. The LEDGER is not hash-chained; the record was written at the LAST start, so no STARTS line lists it."""
    k = _key(doc, tid)
    rec = json.loads(R4.record_path(out, k).read_text())
    for n in (rec.get("array_files") or {}):
        ap = R4.array_path(out, k, n)
        if ap.exists():
            ap.unlink()
    R4.record_path(out, k).unlink()
    lp = out / R4.LEDGER
    keep = [x for x in lp.read_text().splitlines(keepends=True)
            if x.strip() and (json.loads(x).get("exp"), json.loads(x).get("tid")) != k]
    lp.write_text("".join(keep))


def test_R2_1_fabricated_no_record_moves_r10_under_b(tmp_path, monkeypatch):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    assert R4.record_path(out, _key(doc, top)).exists()
    _fabricate_no_record(out, doc, top)
    outcome = None
    try:
        rr = tmp_path / "r"
        sel = _rr(out, d, doc, rr, F.FakeExecutor(src), reg)["selection"]
        v = _cmb(out, doc, d, rr, reg)
        outcome = (v["combined_status"], sel["tids"], v["primary"]["integrity_status"])
    except X.Refusal as e:
        outcome = ("REFUSED", str(e)[:120])
    assert outcome[0] in ("REFUSED", "INVALID"), outcome     # desired: detected


@pytest.mark.xfail(strict=True, raises=X.Refusal, reason="ADOPTION NOTE: asserts the facts BEFORE C1; the original's "
                   "records are now logged in the attempt registry, so after the fabrication the re-run is refused "
                   "(original bookkeeping, REVIEW2 C1) at the set-up step; see test_d49_review2_changes")
def test_R2_1_facts_fabrication_is_clean_and_b_reports(tmp_path, monkeypatch):
    """The facts behind R2-1 (holds today): after the fabrication the original's bookkeeping is clean, its primary
    verdict looks exactly like that of an HONEST run whose top trial never wrote a record (same integrity status, same
    trial status), R10 re-runs the other trial and the combined verdict is REPORTED; the registry holds no line about
    the original's trials."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    hdir = tmp_path / "honest"
    hdir.mkdir()
    hd, hdoc, _hs, hout, hreg, hlost, _ho = T._lost_original(hdir)          # honest: top interrupted at all 6 starts
    hv = X.run_verdict(hout, hdoc, hd, attempt_registry=hreg, **KW)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    _fabricate_no_record(out, doc, top)
    assert RR.original_record_problems(out) == []
    rr = tmp_path / "r"
    assert _rr(out, d, doc, rr, F.FakeExecutor(src), reg)["selection"]["tids"] == [other]
    v = _cmb(out, doc, d, rr, reg)
    p = v["primary"]
    assert (p["integrity_status"], p["integrity_problems"], p["trials"][top]["status"]) == (
        hv["integrity_status"], hv["integrity_problems"], hv["trials"][hlost]["status"]) == ("INCOMPLETE", [], "NO_RECORD")
    assert v["combined_status"] == "REPORTED" and v["rerun_status"] == "REPRODUCED"
    assert not any(x.get("tid") == top for x in GI.read_registry(reg))    # no registry evidence of the original's trials


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="ADOPTION NOTE: asserts rule a BEFORE C1 "
                   "(RERUN_REQUIRED); the verdict now checks the logged records, so the deletion makes the run INVALID "
                   "under rule a too (the reviewer's 'side benefit'); see test_d49_review2_changes")
def test_R2_1_control_rule_a_gives_no_payoff(tmp_path):
    """Same fabrication under rule a: the deleted trial stays selected, a no-record case -> RERUN_REQUIRED (no payoff)."""
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    _fabricate_no_record(out, doc, top)
    rr = tmp_path / "r"
    assert _rr(out, d, doc, rr, F.FakeExecutor(src), reg)["selection"]["tids"] == [top]
    assert _cmb(out, doc, d, rr, reg)["combined_status"] == "RERUN_REQUIRED"


# ============================================================ R2-2: registry tail cut (general limit)
@pytest.mark.parametrize("rule", [A, B])
def test_LIMIT_registry_and_heads_tail_cut_buries_a_first_rerun(tmp_path, monkeypatch, rule):
    """Cut the registry AND its heads file back to just after the original's own lines (before any stop / R10 line):
    the recorded mismatch, the stop and the first R10 declaration vanish; nothing in the files shows it. Under b the
    original then resumes and a second re-run reports; under a a second re-run over the same subset reports."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=(rule == A))
    n_orig = len(GI.read_registry(reg))
    kw = {"original_stopped": "abandoned"} if rule == B else {}
    _mismatching_first_rerun(out, d, doc, src, reg, tmp_path, **kw)
    _truncate_registry(reg, n_orig)
    if rule == B:
        T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)     # no stop recorded any more: resumes
    rr2 = tmp_path / "r2"
    _rr(out, d, doc, rr2, F.FakeExecutor(src), reg)
    v = _cmb(out, doc, d, rr2, reg)
    assert v["combined_status"] == "REPORTED" and v["rerun_status"] == "REPRODUCED"


# ============================================================ R2-3: split registries through the API
@pytest.mark.parametrize("rule", [A, B])
def test_R2_3_split_registries_hide_the_first_rerun(tmp_path, monkeypatch, rule):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    reg2 = tmp_path / "copy.jsonl"
    shutil.copy(reg, reg2)
    shutil.copy(GI.heads_path(reg), GI.heads_path(reg2))
    _mismatching_first_rerun(out, d, doc, src, reg, tmp_path)
    rr2 = tmp_path / "r2"
    _rr(out, d, doc, rr2, F.FakeExecutor(src), reg2)
    v = _cmb(out, doc, d, rr2, reg, rreg=reg2)
    assert v["combined_status"] == "INVALID", (v["combined_status"], v["rerun_status"])


# ============================================================ R2-4: copied / renamed original
@pytest.mark.parametrize("how", ["copy", "rename"])
def test_R2_4_copied_or_renamed_original_is_counted(tmp_path, monkeypatch, how):
    """A second re-run against a copied or renamed original folder is the same original (attempt id): INVALID."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    _mismatching_first_rerun(out, d, doc, src, reg, tmp_path)
    o2 = tmp_path / "o2"
    (shutil.copytree if how == "copy" else shutil.move)(out, o2)
    rr2 = tmp_path / "r2"
    _rr(o2, d, doc, rr2, F.FakeExecutor(src), reg)
    v = _cmb(o2, doc, d, rr2, reg)
    assert v["combined_status"] == "INVALID"


# ============================================================ R2-5: declaration written, never run (crash)
def _declare_only(out, d, doc, reg, rr0, original_stopped=None):
    sel, r10 = RR.guarded_selection(out, doc, reg, original_stopped=original_stopped)
    sub, _info = X.load_g6_trials(RR.subset_document(doc, sel), base=d)
    return GI.declare_attempt(reg, GI.registered_list_sha256(sub), sub["mode"], rr0, "t",
                              extra=X.r10_declaration_extra(r10))


@pytest.mark.parametrize("rule", [A, B])
def test_R2_5_crash_after_declaration_recovers_by_the_declared_reattempt(tmp_path, monkeypatch, rule):
    """Honest path after a crash between the declaration and the first start: the P-204 re-attempt with cause
    host_interruption_before_first_record is allowed and its comparison is the R10 result (both rules)."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=(rule == A))   # a: every record (no no-record case)
    rr0 = tmp_path / "r0"
    _declare_only(out, d, doc, reg, rr0, original_stopped="abandoned" if rule == B else None)
    assert not rr0.exists()
    rr1 = tmp_path / "r1"
    RR.run_reattempt(out, doc, rr0, rr1, ["host_interruption_before_first_record"], executor=F.FakeExecutor(src),
                     base=d, env=ENV, head="abc123", attempt_registry=reg, check_kw=KW, **T._exec_kw())
    v = _cmb(out, doc, d, rr1, reg)
    assert v["rerun_status"] == "REPRODUCED" and v["combined_status"] == "REPORTED", v["rerun"]["mismatches"][:3]


@pytest.mark.parametrize("rule", [A, B])
def test_R2_5b_crash_after_declaration_then_same_command_is_a_repeat(tmp_path, monkeypatch, rule):
    """Re-running the SAME command into the same (empty) folder declares a second attempt: INVALID under both rules
    (pre-existing G-30 behaviour, not specific to b; the documented recovery is the declared re-attempt above)."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    rr0 = tmp_path / "r0"
    _declare_only(out, d, doc, reg, rr0)
    _rr(out, d, doc, rr0, F.FakeExecutor(src), reg)
    v = _cmb(out, doc, d, rr0, reg)
    assert v["combined_status"] == "INVALID"


# ============================================================ R2-6: edited / removed stop line
@pytest.mark.xfail(strict=True, raises=X.Refusal, reason="ADOPTION NOTE: asserts the resume BEFORE R2-6; a resume "
                   "now checks the registry chain and heads, so the resume at the set-up step is refused; see "
                   "test_d49_review2_changes")
def test_R2_6_blanked_stop_line_lets_the_original_resume_but_the_verdict_is_invalid(tmp_path, monkeypatch):
    """The stop line blanked in place (chain broken): execute's RESUME path does not check the registry chain, so the
    original resumes; the verdict's attempt check (chain + heads) then makes the original INVALID. Detected, late."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=False)
    rr1 = tmp_path / "r1"
    _rr(out, d, doc, rr1, F.FakeExecutor(src), reg, original_stopped="abandoned")
    raw = reg.read_bytes().splitlines(keepends=True)
    i = next(j for j, x in enumerate(raw) if x.strip() and json.loads(x).get("kind") == GI.RUN_STOP_KIND)
    raw[i] = b" " * (len(raw[i]) - 1) + b"\n"
    reg.write_bytes(b"".join(raw))
    assert RR.recorded_original_stop(reg, out) is None
    T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)         # resume NOT refused
    assert R4.record_path(out, _key(doc, top)).exists()
    v = _cmb(out, doc, d, rr1, reg)
    assert v["combined_status"] == "INVALID" and v["primary"]["integrity_status"] == "INVALID"


def test_R2_6b_edited_stop_reason_is_invalid(tmp_path, monkeypatch):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=False)
    rr1 = tmp_path / "r1"
    _rr(out, d, doc, rr1, F.FakeExecutor(src), reg, original_stopped="abandoned")
    reg.write_bytes(reg.read_bytes().replace(b'"reason": "abandoned"', b'"reason": "compute_cap"'))
    v = _cmb(out, doc, d, rr1, reg)
    assert v["combined_status"] == "INVALID"


# ============================================================ R2-7: refusal after the stop is recorded (honest block)
def test_R2_7_a_refused_rerun_does_not_end_the_original(tmp_path, monkeypatch):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=False)
    k = _key(doc, other)
    p = R4.record_path(out, k)
    p.write_bytes(p.read_bytes() + b" ")                               # one byte off its ledger SHA-256
    with pytest.raises(X.Refusal, match="bookkeeping"):
        _rr(out, d, doc, tmp_path / "r1", F.FakeExecutor(src), reg, original_stopped="abandoned")
    assert RR.recorded_original_stop(reg, out) is None                 # desired: nothing recorded on a refusal


def test_R2_7b_crash_between_record_and_ledger_on_a_resumable_original(tmp_path, monkeypatch):
    """A crash after the record is linked and before its LEDGER line (stop_point after_link) on a start that is not the
    last: rule b refuses the re-run (bookkeeping); without a stated stop nothing is recorded and the honest resume
    reconciles, after which the re-run proceeds."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    two = {t: T.SIX[t] for t in ("s28145", "s28146")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    out = tmp_path / "o"
    class Killed(Exception):
        pass

    def _kill():
        raise Killed()
    with pytest.raises(Killed):                                        # in-process "crash" (the suite's pattern)
        T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg, stop_after=1, stop_point="after_link",
               kill=_kill)
    assert RR.original_record_problems(out)                            # out of step: refused under b
    with pytest.raises(X.Refusal):
        _rr(out, d, doc, tmp_path / "r1", F.FakeExecutor(src), reg)
    assert RR.recorded_original_stop(reg, out) is None
    T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)     # honest resume reconciles
    assert RR.original_record_problems(out) == []
    rr = tmp_path / "r2"
    _rr(out, d, doc, rr, F.FakeExecutor(src), reg)
    assert _cmb(out, doc, d, rr, reg)["combined_status"] == "REPORTED"


def test_R2_7c_crash_between_record_and_ledger_on_the_LAST_start(tmp_path, monkeypatch):
    """The same crash on start 6 of 6 (no resume left). Records what each rule gives, so the review can say whether b
    blocks an honest run that a does not: the outcomes are printed and the rule-b outcome is compared with rule a's."""
    reg = tmp_path / "att.jsonl"
    two = {t: T.SIX[t] for t in ("s28145", "s28146")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    top = RR.select_subset(doc)["tids"][0]
    out = tmp_path / "o"

    class Killed(Exception):
        pass

    def _kill():
        raise Killed()
    for i in range(X.MAX_STARTS):
        last = i == X.MAX_STARTS - 1
        try:
            T._run(out, d, doc, F.FakeExecutor(src, outcomes={} if last else {top: "interrupt"}), attempt_registry=reg,
                   **({"stop_after": 1, "stop_point": "after_link", "kill": _kill} if last else {}))
        except (X.Interrupted, Killed):
            pass
    assert len(R4.read_lines(out / R4.STARTS)) == X.MAX_STARTS
    res = {}
    for rule in (A, B):
        monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
        prim = X.run_verdict(out, doc, d, attempt_registry=reg, **KW)
        try:
            rr = tmp_path / f"r_{rule}"
            _rr(out, d, doc, rr, F.FakeExecutor(src), reg)
            v = _cmb(out, doc, d, rr, reg)
            res[rule] = (prim["integrity_status"], prim["aggregate"]["status"], v["combined_status"])
        except X.Refusal as e:
            res[rule] = (prim["integrity_status"], prim["aggregate"]["status"], "REFUSED: " + str(e)[:100])
    print("R2-7c outcomes:", res)
    assert res[A][0] == res[B][0]                                      # the primary does not depend on the rule
    if res[A][0] != "INVALID":                                         # the original itself is not lost ...
        assert not res[B][2].startswith("REFUSED"), res                # ... so b must not lose it either


# ============================================================ R2-8: change of rule between declaration and compare
@pytest.mark.parametrize("decl,cmp", [(A, B), (B, A)])
def test_R2_8_rule_change_between_declaration_and_compare_is_a_mismatch(tmp_path, monkeypatch, decl, cmp):
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", decl)
    rr = tmp_path / "r"
    _rr(out, d, doc, rr, F.FakeExecutor(src), reg)
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", cmp)
    v = _cmb(out, doc, d, rr, reg)
    assert v["combined_status"] == "INVALID"
    assert any("recorded at the re-run's declaration" in m for m in v["rerun"]["mismatches"])


# ============================================================ R2-9: a re-run started outside run_rerun
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="ADOPTION NOTE: asserts the guard BEFORE R2-9; under "
                   "b a re-run folder declared without r10_of / r10_selection is now a guard problem; see "
                   "test_d49_review2_changes")
def test_R2_9_rerun_without_r10_declaration_fields_is_not_checked_under_b(tmp_path, monkeypatch):
    """INFO: a re-run folder started with plain g6_exec.execute over the subset (no r10_of / r10_selection) is not an
    'R10 line' for the guard, so under b neither the per-original count nor the recorded-selection check applies to
    it; it still compares REPRODUCED. Harmless while presence is fixed (parts 3-4); the guard should require it."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = T._orig(tmp_path, reg, ended=True)
    sel = RR.select_for_rerun(doc, out)
    sub, info = X.load_g6_trials(RR.subset_document(doc, sel), base=d)
    man = json.loads((out / R4.MANIFEST).read_text())
    rr = tmp_path / "r"
    X.execute(rr, sub, info, man["commit"], ENV, "abc123", executor=F.FakeExecutor(src),
              **T._exec_kw(attempt_registry=reg))
    c = RR.compare_runs(out, rr, doc, d, attempt_registry=reg, **KW)
    assert c["status"] == "REPRODUCED" and c["r10_guard_problems"] == []
