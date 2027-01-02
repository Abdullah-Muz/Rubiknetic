"""INDEPENDENT REVIEW of G-24 (iv) b (``g6_rerun.select_for_rerun``, rule "next_in_stage_ranking"), 2026-12-22.

ADOPTED INTO THE D49 SUITE by the author on 2026-12-22 (moved from ``review_tests/test_review_g24_ivb.py``; the
review's own text is ``REVIEW_G24_IVB.md``, the answer ``RESPONSE_REVIEW_G24_IVB.md``). The reviewer's tests are kept
as written; only the xfail markers changed: F2 (x2) and F3 are now ordinary tests (the behaviour changed). F1a and F1b
keep their text and stay strict xfails, now with ``raises=Refusal``: their set-up step (a resume after a stated stop;
a re-run started while a record is withheld) is itself refused by the required F1 fix (parts 4 and 3), so they can
no longer reach their final assertion. For the same reason F1c (passing on f04ce41c) is now a strict xfail with
``raises=Refusal``: its first re-run, with a record withheld, is refused. The author's companion tests in ``test_d49_rerun_no_record_b.py``
(``test_F1a_*`` / ``test_F1b_*``) show both refusals and that, with those two guards switched off, the per-original
accounting (part 1) alone makes the final verdict INVALID as the reviewer asked. Synthetic folders and the FAKE
executor only (committed D10 records replayed); no MuJoCo: ``mujoco`` is blocked in sys.modules below.
"""
from __future__ import annotations

import builtins
import random
import shutil
import sys
from pathlib import Path

sys.modules.setdefault("mujoco", None)                # no MuJoCo in this review (import raises ImportError)

import pytest  # noqa: E402

import g6_combined as GC  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_rerun as RR  # noqa: E402
import g6_verdict as V  # noqa: E402
import test_d49_rerun_no_record_b as T  # noqa: E402  (the author's helpers, reused read-only)

R4 = X.R4
B = T.B
SIX, ENV, KW = T.SIX, T.ENV, T.KW


def _key(doc, tid):
    t = next(t for t in doc["trials"] if t["tid"] == tid)
    return (t["exp"], t["tid"])


def _three_stage_list(n_per=5):
    kinds = ("inverse_of_g4_draw", "uniform_random_state", "third_kind")
    ts = [{"exp": "G6x", "tid": f"{k[:2]}{i}", "seed": 52000 + 10 * j + i, "draw_rule": {"kind": k}}
          for j, k in enumerate(kinds) for i in range(n_per)]
    return {"trials": ts}, kinds


def _fixture(tmp_path):
    two = {t: SIX[t] for t in ("s28145", "s28146")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    top = RR.select_subset(doc)["tids"][0]                 # first-ranked trial (k = 1, one stage)
    other = next(t["tid"] for t in doc["trials"] if t["tid"] != top)
    return d, doc, src, top, other


def _resumable_original_without_top(tmp_path, reg):
    """Original: the first-ranked trial is interrupted (NO_RECORD), the other has a record, starts < MAX_STARTS."""
    d, doc, src, top, other = _fixture(tmp_path)
    out = tmp_path / "o"
    for _ in range(X.MAX_STARTS - 1):
        try:
            T._run(out, d, doc, F.FakeExecutor(src, outcomes={top: "interrupt"}), attempt_registry=reg)
        except X.Interrupted:
            pass
        if R4.record_path(out, _key(doc, other)).exists():
            break
    assert R4.record_path(out, _key(doc, other)).exists()
    assert not R4.record_path(out, _key(doc, top)).exists()
    assert len(R4.read_lines(out / R4.STARTS)) < X.MAX_STARTS
    return d, doc, src, out, top, other


def _ended_original_all_records(tmp_path, reg):
    """Original ended by the start cap (MAX_STARTS used) with every record present (top recorded at the last start)."""
    d, doc, src, top, other = _fixture(tmp_path)
    out = tmp_path / "o"
    for i in range(X.MAX_STARTS):
        oc = {top: "interrupt"} if i < X.MAX_STARTS - 1 else {}
        try:
            T._run(out, d, doc, F.FakeExecutor(src, outcomes=oc), attempt_registry=reg)
        except X.Interrupted:
            pass
    assert len(R4.read_lines(out / R4.STARTS)) == X.MAX_STARTS
    assert all(R4.record_path(out, _key(doc, t)).exists() for t in (top, other))
    return d, doc, src, out, top, other


# ============================================================ F1: the subset of record is not fixed by anything
@pytest.mark.xfail(strict=True, raises=RR.Refusal, reason="REVIEW F1, fixed: the stated stop is now recorded "
                   "(part 4) and the resume at the set-up step is refused, so the final assertion is not reached; see "
                   "test_d49_rerun_no_record_b.test_F1a_*")
def test_F1a_stated_stop_then_resume_buries_a_mismatching_rerun(tmp_path, monkeypatch):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"                           # ONE registry for every run, as in production
    d, doc, src, out, top, other = _resumable_original_without_top(tmp_path, reg)
    rr1 = tmp_path / "r1"
    r1 = RR.run_rerun(out, doc, rr1, executor=F.NondeterministicFakeExecutor(src), base=d, env=ENV, head="abc123",
                      original_stopped="abandoned", **T._exec_kw(attempt_registry=reg))
    assert r1["selection"]["tids"] == [other]               # substitution made on a stated (unrecorded) stop
    c1 = RR.compare_runs(out, rr1, doc, d, attempt_registry=reg, **KW)
    assert c1["status"] == "NOT_REPRODUCED" and c1["mismatches"]      # a GENUINE mismatch: the run is INVALID ...
    RR.record_comparison(reg, rr1, c1, out, c1["selection"])          # ... and it is recorded, as the CLI does
    T._run(out, d, doc, F.FakeExecutor(src), attempt_registry=reg)    # the "stopped" original resumes: allowed
    assert R4.record_path(out, _key(doc, top)).exists()
    rr2 = tmp_path / "r2"
    r2 = RR.run_rerun(out, doc, rr2, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123",
                      **T._exec_kw(attempt_registry=reg))            # no substitution now: nothing refuses it
    assert r2["selection"]["tids"] == [top]
    v = GC.combined_verdict(out, doc, d, rerun_out=rr2, rerun_attempt_registry=reg, attempt_registry=reg, **KW)
    # desired: the recorded first R10 mismatch over this original still makes the run INVALID (or at least is stated)
    assert v["combined_status"] == "INVALID", (v["combined_status"], v["rerun_status"])


@pytest.mark.xfail(strict=True, raises=RR.Refusal, reason="REVIEW F1, fixed: the original's ledger is now checked "
                   "against its files (part 3), so the first re-run with a withheld record is refused at the set-up "
                   "step; see test_d49_rerun_no_record_b.test_F1b_*")
def test_F1b_withheld_record_gives_an_unreported_second_r10_attempt(tmp_path, monkeypatch):
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _ended_original_all_records(tmp_path, reg)   # ended: no stated stop needed
    p = R4.record_path(out, _key(doc, top))
    hide = tmp_path / "hidden.json"
    shutil.move(p, hide)                                   # withhold
    rr1 = tmp_path / "r1"
    r1 = RR.run_rerun(out, doc, rr1, executor=F.NondeterministicFakeExecutor(src), base=d, env=ENV, head="abc123",
                      **T._exec_kw(attempt_registry=reg))
    assert r1["selection"]["tids"] == [other]              # the analyst chose which trial is re-run
    c1 = RR.compare_runs(out, rr1, doc, d, attempt_registry=reg, **KW)
    assert c1["mismatches"]
    RR.record_comparison(reg, rr1, c1, out, c1["selection"])
    shutil.move(hide, p)                                   # restore: the original is intact again
    rr2 = tmp_path / "r2"
    RR.run_rerun(out, doc, rr2, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123",
                 **T._exec_kw(attempt_registry=reg))
    v = GC.combined_verdict(out, doc, d, rerun_out=rr2, rerun_attempt_registry=reg, attempt_registry=reg, **KW)
    assert v["combined_status"] == "INVALID", (v["combined_status"], v["rerun_status"])


def test_F1d_control_rule_a_second_ordinary_attempt_over_the_same_subset(tmp_path):
    """Control (rule a, the code default): a second ordinary R10 re-run over the SAME subset list after a recorded
    mismatch. Records what happens today so F1 can be told apart from a pre-existing gap: the outcome is asserted in
    the review text, not here (this test only reports it)."""
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _ended_original_all_records(tmp_path, reg)
    rr1 = tmp_path / "r1"
    RR.run_rerun(out, doc, rr1, executor=F.NondeterministicFakeExecutor(src), base=d, env=ENV, head="abc123",
                 **T._exec_kw(attempt_registry=reg))
    c1 = RR.compare_runs(out, rr1, doc, d, attempt_registry=reg, **KW)
    assert c1["mismatches"]
    RR.record_comparison(reg, rr1, c1, out, c1["selection"])
    rr2 = tmp_path / "r2"
    try:
        RR.run_rerun(out, doc, rr2, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123",
                     **T._exec_kw(attempt_registry=reg))
    except RR.Refusal as e:
        print("CONTROL: second ordinary attempt REFUSED:", str(e)[:200])
        return
    v = GC.combined_verdict(out, doc, d, rerun_out=rr2, rerun_attempt_registry=reg, attempt_registry=reg, **KW)
    print("CONTROL: second ordinary attempt ran; combined", v["combined_status"], "rerun", v["rerun_status"],
          "mismatches", v["rerun"]["mismatches"][:3])
    assert v["combined_status"] == "INVALID"


@pytest.mark.xfail(strict=True, raises=RR.Refusal, reason="ADOPTION NOTE: passed on f04ce41c; the F1 fix (part 3) "
                   "now refuses the re-run started while a record is withheld, before what this test checks; see "
                   "test_d49_rerun_no_record_b.test_F1b_withheld_record_refuses_the_selection")
def test_F1c_withholding_is_caught_if_the_analyst_keeps_the_first_rerun(tmp_path, monkeypatch):
    """Holds today: comparing the first re-run after restoring the record is a manifest mismatch (INVALID), and
    keeping the record withheld makes the ORIGINAL INVALID (ledger key without a record)."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _ended_original_all_records(tmp_path, reg)
    p = R4.record_path(out, _key(doc, top))
    hide = tmp_path / "hidden.json"
    shutil.move(p, hide)
    rr1 = tmp_path / "r1"
    RR.run_rerun(out, doc, rr1, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123",
                 **T._exec_kw(attempt_registry=reg))
    v_hidden = GC.combined_verdict(out, doc, d, rerun_out=rr1, rerun_attempt_registry=reg, attempt_registry=reg, **KW)
    assert v_hidden["combined_status"] == "INVALID"         # original integrity: ledger key without its record
    shutil.move(hide, p)
    c = RR.compare_runs(out, rr1, doc, d, attempt_registry=reg, **KW)
    assert c["status"] == "NOT_REPRODUCED" and any("trial list" in m for m in c["mismatches"])
    v = GC.combined_verdict(out, doc, d, rerun_out=rr1, rerun_attempt_registry=reg, attempt_registry=reg, **KW)
    assert v["combined_status"] == "INVALID"


# ============================================================ F2: "stays a failure in k/N" is not enforced
@pytest.mark.parametrize("const,val", [("NO_RECORD_RULE", "exclude"),
                                       ("NEVER_STARTED_AT_END_RULE", "report_separately")])
def test_F2_rule_b_requires_the_skipped_trial_to_count_as_a_failure(tmp_path, monkeypatch, const, val):
    doc = T._two_stage_list()
    s_rank = T._ranked(doc, "inverse_of_g4_draw")
    T._touch(tmp_path, doc, {t["tid"] for t in doc["trials"]} - {s_rank[0]})
    monkeypatch.setattr(V, const, val)
    with pytest.raises((RR.Refusal, ValueError)):
        RR.select_for_rerun(doc, tmp_path, rule=B, require_ended=True, original_stopped="abandoned")


def test_F2b_skipped_trial_is_never_a_success_even_with_inconsistent_stop_statements(tmp_path, monkeypatch):
    """Holds today: re-run selected on a stated stop, verdict given WITHOUT that statement: the primary aggregate is
    INCOMPLETE (no rate), never REPORTED with the skipped trial passing; with the statement it is a failure."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", B)
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _resumable_original_without_top(tmp_path, reg)
    rr = tmp_path / "r"
    RR.run_rerun(out, doc, rr, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123",
                 original_stopped="abandoned", **T._exec_kw(attempt_registry=reg))
    for stopped in (None, "abandoned"):
        v = GC.combined_verdict(out, doc, d, run_stopped=stopped, rerun_out=rr, rerun_attempt_registry=reg,
                                attempt_registry=reg, **KW)
        agg = v["primary"]["aggregate"]
        passed = [tid for tid, p in v["primary"]["trials"].items() if p.get("pass")]
        assert top not in passed
        assert top in agg["no_record"] and top in agg["counted_without_record"]
        assert agg["k_success"] <= agg["n_started"] - 1


# ============================================================ F3: k >= 2 short stage: silent substitution
def test_F3_short_stage_with_k2_states_and_guards_its_substitution(tmp_path):
    doc = T._two_stage_list(8)
    s_rank = T._ranked(doc, "inverse_of_g4_draw")
    rest = {t["tid"] for t in doc["trials"]} - set(s_rank)
    T._touch(tmp_path, doc, rest | {s_rank[2]})            # stage S: ranks 0, 1, 3 without a record; rank 2 recorded
    sel = RR.select_for_rerun(doc, tmp_path, k=2, rule=B)
    taken = set(sel["stages"]["inverse_of_g4_draw"])
    passed_over = [t for t in s_rank[:max(s_rank.index(x) for x in taken) + 1] if t not in taken]
    assert passed_over == [s_rank[1]]                       # the fact: rank 1 is passed over
    assert sel["skipped_no_record"].get("inverse_of_g4_draw") == passed_over      # desired: listed
    with pytest.raises(RR.Refusal):                         # desired: refused while the original can resume
        RR.select_for_rerun(doc, tmp_path, k=2, rule=B, require_ended=True)


# ============================================================ properties that hold
def test_P1_random_presence_k1_three_stages(tmp_path):
    """200 random presence patterns: substitutes stay in their stage; taken = first recorded in the ranking (or the
    first-ranked if none); every skipped trial is unrecorded and ranked above the taken one; a substitution is
    always stated; the result depends on presence only (record bytes changed -> same selection)."""
    doc, kinds = _three_stage_list()
    rng = random.Random(20261222)
    ranks = {k: T._ranked(doc, k) for k in kinds}
    stage_of = {t["tid"]: RR.stage_of(t) for t in doc["trials"]}
    for i in range(200):
        out = tmp_path / f"o{i}"
        out.mkdir()
        present = {t["tid"] for t in doc["trials"] if rng.random() < 0.5}
        T._touch(out, doc, present, content=bytes([rng.randrange(256)]) * rng.randrange(0, 3))
        sel = RR.select_for_rerun(doc, out, rule=B)
        for k in kinds:
            taken = sel["stages"][k]
            assert len(taken) == 1 and stage_of[taken[0]] == k
            rec = [t for t in ranks[k] if t in present]
            want = rec[0] if rec else ranks[k][0]
            assert taken[0] == want
            sk = sel["skipped_no_record"].get(k, [])
            assert all(t not in present and stage_of[t] == k for t in sk)
            assert sk == ranks[k][:ranks[k].index(want)] if rec else sk == []
        assert bool(sel["substitutions"]) == bool(sel["skipped_no_record"])
        if sel["substitutions"]:
            assert RR.substitution_statement(sel)
        T._touch(out, doc, present, content=b'{"pass": true, "different": "content"}')
        assert RR.select_for_rerun(doc, out, rule=B) == sel


def test_P2_selection_never_opens_a_record_file(tmp_path, monkeypatch):
    """Every open / read under the original folder except STARTS.txt fails during selection (require_ended path too)."""
    doc = T._two_stage_list()
    s_rank = T._ranked(doc, "inverse_of_g4_draw")
    T._touch(tmp_path, doc, {t["tid"] for t in doc["trials"]} - {s_rank[0]})
    (tmp_path / R4.STARTS).write_text("".join(f'{{"k": {i}}}\n' for i in range(X.MAX_STARTS)))
    import io
    import os
    root = str(tmp_path.resolve())
    opened = []

    def check(f):
        s = str(Path(os.fsdecode(f)).resolve()) if isinstance(f, (str, bytes, Path)) else ""
        if s.startswith(root):
            opened.append(s)
            if not s.endswith(R4.STARTS):
                raise AssertionError(f"selection opened {s}")

    def wrap(fn):
        def g(f, *a, **kw):
            check(f)
            return fn(f, *a, **kw)
        return g
    for mod, name in ((builtins, "open"), (io, "open"), (os, "open")):
        monkeypatch.setattr(mod, name, wrap(getattr(mod, name)))
    for name in ("open", "read_bytes", "read_text"):
        orig = getattr(Path, name)
        monkeypatch.setattr(Path, name, (lambda o: lambda self, *a, **kw: (check(self), o(self, *a, **kw))[1])(orig))
    sel = RR.select_for_rerun(doc, tmp_path, rule=B, require_ended=True)
    assert sel["substitutions"]
    assert opened and all(s.endswith(R4.STARTS) for s in opened)   # the guard saw the STARTS read: it is live


def test_P3_trial_list_order_and_ties(tmp_path, monkeypatch):
    """The selected set does not depend on the order of the registered list; with every SHA-256 key equal (a forced
    tie) the order is (exp, tid), still list-order independent."""
    doc, kinds = _three_stage_list(4)
    T._touch(tmp_path, doc, {t["tid"] for t in doc["trials"]} - {T._ranked(doc, kinds[0])[0]})
    want = RR.select_for_rerun(doc, tmp_path, rule=B)
    rng = random.Random(7)
    for _ in range(20):
        d2 = {"trials": rng.sample(doc["trials"], len(doc["trials"]))}
        got = RR.select_for_rerun(d2, tmp_path, rule=B)
        assert {k: set(v) for k, v in got["stages"].items()} == {k: set(v) for k, v in want["stages"].items()}
        assert got["skipped_no_record"] == want["skipped_no_record"]
    monkeypatch.setattr(RR, "rank_key", lambda seed, t: "0" * 64)
    tie = [RR.select_for_rerun({"trials": rng.sample(doc["trials"], len(doc["trials"]))}, tmp_path, rule=B)["stages"]
           for _ in range(10)]
    assert all(x == tie[0] for x in tie)


def test_P4_chain_of_unrecorded_substitutes_and_presence_semantics(tmp_path):
    """A chain: all but the last-ranked trial of a stage unrecorded -> the last is taken and every other is listed.
    Presence is file existence: a zero-byte file or a DIRECTORY at the record path counts as a record (INFO: such a
    trial is then selected and its comparison / the original's integrity check fails -> INVALID, not a bias route)."""
    doc = T._two_stage_list(10)
    s_rank = T._ranked(doc, "inverse_of_g4_draw")
    T._touch(tmp_path, doc, {s_rank[-1]})
    sel = RR.select_for_rerun(doc, tmp_path, rule=B)
    assert sel["stages"]["inverse_of_g4_draw"] == [s_rank[-1]]
    assert sel["skipped_no_record"]["inverse_of_g4_draw"] == s_rank[:-1]
    o2 = tmp_path / "o2"
    T._touch(o2, doc, set(), b"")
    t0 = next(t for t in doc["trials"] if t["tid"] == s_rank[0])
    R4.record_path(o2, (t0["exp"], t0["tid"])).mkdir(parents=True)
    assert RR.select_for_rerun(doc, o2, rule=B)["stages"]["inverse_of_g4_draw"] == [s_rank[0]]


def test_P5_stage_boundaries_are_the_verdicts(tmp_path):
    """A trial whose draw_rule.kind is missing or odd forms its own stage ('None' / the str), in the selection and in
    the verdict alike (one stage function): a substitute can never come from another stage."""
    doc = T._two_stage_list()
    doc["trials"].append({"exp": "G6x", "tid": "odd", "seed": 52099, "draw_rule": {}})
    T._touch(tmp_path, doc, {t["tid"] for t in doc["trials"]} - {"odd"})
    sel = RR.select_for_rerun(doc, tmp_path, rule=B)
    assert sel["stages"]["None"] == ["odd"] and sel["stages_without_record"] == ["None"]
    assert all(RR.stage_of(t) == V.stage_of(t) for t in doc["trials"])


def test_P6_original_ended_counts_lines_only(tmp_path):
    """INFO: original_ended counts STARTS.txt lines without the hash chain; padding the file makes a resumable run look
    ended (selection proceeds). Caught later only by the ORIGINAL's integrity check (STARTS chain -> INVALID)."""
    doc = T._two_stage_list()
    s_rank = T._ranked(doc, "inverse_of_g4_draw")
    T._touch(tmp_path, doc, {t["tid"] for t in doc["trials"]} - {s_rank[0]})
    (tmp_path / R4.STARTS).write_text("{}\n" * X.MAX_STARTS)
    assert RR.select_for_rerun(doc, tmp_path, rule=B, require_ended=True)["substitutions"]
    (tmp_path / R4.STARTS).write_text("not json\n")
    with pytest.raises(X.Refusal, match="does not parse"):  # a garbled STARTS: since G4's freeze its reader refuses (a JSONDecodeError before)
        RR.select_for_rerun(doc, tmp_path, rule=B, require_ended=True)


def test_P7_k_over_n_unchanged_by_the_rule(tmp_path, monkeypatch):
    """The primary verdict (k/N) of the same original is identical under rule a and rule b: b changes only R10."""
    reg = tmp_path / "att.jsonl"
    d, doc, src, out, top, other = _resumable_original_without_top(tmp_path, reg)
    aggs = []
    for rule in ("rerun_required", B):
        monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
        v = X.run_verdict(out, doc, d, run_stopped="abandoned", attempt_registry=reg, **KW)
        aggs.append({k: v["aggregate"].get(k) for k in ("n_started", "k_success", "counted_without_record", "status")})
    assert aggs[0] == aggs[1]
