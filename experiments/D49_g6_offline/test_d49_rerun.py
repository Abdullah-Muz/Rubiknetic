"""D49 review R10 / decision G-24: the G6 reproducibility re-run (g6_rerun.py) and its effect on the combined verdict.
FAKE executor only (replays committed D10 records; no simulation), plus a deliberately non-deterministic fake.
Does not read any pilot_r2 file. UNSCORED."""
from __future__ import annotations

import io
import json
import shutil
import os

import numpy as np
import pytest

import d49_readonly as RO
import g6_combined as GC
import g6_exec as X
import g6_fake_executor as F
import g6_integrity as GI
import g6_rerun as RR

R4 = X.R4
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


def _reg(rerun_out, d=None):
    """Each test's re-run folder declares its attempt in its own registry (review IR-2): the module fixture's original
    run is shared, and several tests re-run the same subset; test_repeat_rerun_* checks the shared default.
    REVIEW2 C2 (one registry of record for the original and its re-run): the test's registry starts as a copy of the
    original's (plan root ``d``), heads file included, so each test's re-run is the first R10 attempt over it. A
    re-run whose subset is the WHOLE list (k = 2 of a two-trial list) has the original's registered-list SHA-256, so
    in the original's registry it is a G-30 repeat; those tests pass ``attempt_registry=_reg(rr)`` (no copy)."""
    p = rerun_out.parent / f"{rerun_out.name}_attempts.jsonl"
    src = GI.registry_path(d) if d is not None else None
    if not p.exists() and src is not None and src.exists():
        shutil.copy(src, p)
        shutil.copy(GI.heads_path(src), GI.heads_path(p))
    return p


def _rerun(out, d, doc, rerun_out, ex, k=2, **kw):
    if "attempt_registry" not in kw:
        kw["attempt_registry"] = _reg(rerun_out, d)
    return RR.run_rerun(out, doc, rerun_out, executor=ex, base=d, env=ENV, head="abc123", k=k, **_exec_kw(**kw))


def _cmp(out, d, doc, rerun_out, k=2):
    return RR.compare_runs(out, rerun_out, doc, d, k=k, attempt_registry=_reg(rerun_out), **KW)


@pytest.fixture(scope="module")
def six(tmp_path_factory):
    d = tmp_path_factory.mktemp("rr6")
    doc, src = F.d10_fixture_trials(d, SIX, 500000)
    out = d / "run"
    assert _run(out, d, doc, F.FakeExecutor(src)) == 6
    return d, doc, src, out


# ------------------------------------------------------------------------------------------------ 1 the subset rule
def test_subset_rule_is_fixed_outcome_blind_and_per_stage(six):
    d, doc, _, _ = six
    assert (RR.RERUN_SUBSET_RULE, RR.RERUN_K_PER_STAGE, RR.MISSING_ORIGINAL_RULE) == (
        "sha256_rank_per_stage", 1, "not_reproduced") and RR.TOLERANCES == {}
    a = RR.select_subset(doc)
    assert a == RR.select_subset(json.loads(json.dumps(doc)))             # a pure function of the list
    assert len(a["tids"]) == 1 and list(a["stages"]) == ["inverse_of_g4_draw"]  # one stage in the fixture: 1 trial
    # outcome-blind: the selection reads no record (a list whose files do not exist gives the same subset)
    bare = {"trials": [{k: t[k] for k in ("exp", "tid", "draw_rule")} for t in doc["trials"]]}
    assert RR.select_subset(bare)["tids"] == a["tids"]
    # ranking = SHA-256(seed|exp|tid); another seed gives (in general) another subset; k >= group size takes all
    keys = sorted(doc["trials"], key=lambda t: RR.rank_key(RR.RERUN_SEED, t))
    assert a["tids"] == [keys[0]["tid"]]
    assert {RR.select_subset(doc, seed=f"s{i}")["tids"][0] for i in range(40)} == {t["tid"] for t in doc["trials"]}
    assert RR.select_subset(doc, k=10)["tids"] == [t["tid"] for t in doc["trials"]]
    # two stages: one trial from each, returned in registered order
    two = json.loads(json.dumps(doc))
    for t in two["trials"][3:]:
        t["draw_rule"]["kind"] = "uniform_random_state"
    b = RR.select_subset(two)
    assert len(b["tids"]) == 2 and set(b["stages"]) == {"inverse_of_g4_draw", "uniform_random_state"}
    order = [t["tid"] for t in two["trials"]]
    assert b["tids"] == sorted(b["tids"], key=order.index)
    with pytest.raises(ValueError):
        RR.select_subset(doc, k=0)


def test_rerun_module_is_pinned_in_the_manifest_code_list():
    assert "experiments/D49_g6_offline/g6_rerun.py" in GI.CODE_FILES
    assert "R10" in X.UNRESOLVED_R10 and X.UNRESOLVED == (X.UNRESOLVED_R10,)


# ------------------------------------------------------------------------------------- 2 a deterministic re-run
def test_deterministic_rerun_reproduces_and_clears_r10(six, tmp_path):
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    r = _rerun(out, d, doc, rr, F.FakeExecutor(src))
    assert r["written"] == 2 and r["selection"]["tids"] == RR.select_subset(doc, k=2)["tids"]
    c = _cmp(out, d, doc, rr)
    assert c["status"] == "REPRODUCED" and c["mismatches"] == [] and c["rerun_integrity"] is None, c["mismatches"]
    for tid in r["selection"]["tids"]:
        row = c["trials"][tid]
        assert row["fields_compared"] > 40 and row["arrays_compared"] == 2 and row["diffs"] == []
    # the host fields really differ between the two executions and are excluded, nothing else
    tid = r["selection"]["tids"][0]
    a = json.loads((out / "G6fake" / f"{tid}.json").read_text())
    b = json.loads((rr / "G6fake" / f"{tid}.json").read_text())
    assert a["wall_s"] != b["wall_s"] and set(RR.HOST_FIELDS) <= set(a)
    v = GC.combined_verdict(out, doc, d, **KW)                         # no re-run folder given: R10 stays open
    assert v["rerun"] is None and any("R10" in u for u in v["unresolved"]) and v["final"] is False


def test_combined_verdict_with_reproduced_rerun(six, tmp_path):
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    _rerun(out, d, doc, rr, F.FakeExecutor(src), k=1)
    v = GC.combined_verdict(out, doc, d, rerun_out=rr, rerun_attempt_registry=_reg(rr), **KW)
    assert v["rerun_status"] == "REPRODUCED" and v["combined_status"] == "REPORTED"
    assert not any("R10" in u for u in v["unresolved"])
    assert v["final"] is False and any("G6_FROZEN" in u for u in v["unresolved"])   # still no frozen pre-reg


def test_harness_error_and_safe_stop_records_reproduce(tmp_path):
    two = {t: SIX[t] for t in ("s28147", "s28148")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    tids = [t["tid"] for t in doc["trials"]]
    out = tmp_path / "o"
    assert _run(out, d, doc, F.FakeExecutor(src, outcomes={tids[0]: "harness_error"})) == 2
    rr = tmp_path / "r"
    # the subset is the whole list (k = 2 of 2), so each re-run keeps a registry of its own (see _reg)
    _rerun(out, d, doc, rr, F.FakeExecutor(src, outcomes={tids[0]: "harness_error"}), attempt_registry=_reg(rr))
    c = _cmp(out, d, doc, rr)
    assert c["status"] == "REPRODUCED", c["mismatches"]
    # a different outcome on the re-run (the tour now runs) is a mismatch
    rr2 = tmp_path / "r2"
    _rerun(out, d, doc, rr2, F.FakeExecutor(src), attempt_registry=_reg(rr2))
    c2 = _cmp(out, d, doc, rr2)
    assert c2["status"] == "NOT_REPRODUCED" and any("harness_exception" in m for m in c2["mismatches"])


# --------------------------------------------------------------------------------- 3 non-deterministic executors
@pytest.mark.parametrize("perturb, needle", [("record_float", "sim_time_s"), ("array", "array trace")])
def test_nondeterministic_fake_is_not_reproduced(six, tmp_path, perturb, needle):
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    _rerun(out, d, doc, rr, F.NondeterministicFakeExecutor(src, perturb=perturb), k=1)
    c = _cmp(out, d, doc, rr, k=1)
    assert c["status"] == "NOT_REPRODUCED" and c["rerun_integrity"] is None
    assert all(any(needle in x for x in c["trials"][t]["diffs"]) for t in c["selection"]["tids"]), c["mismatches"]
    v = GC.combined_verdict(out, doc, d, rerun_out=rr, rerun_attempt_registry=_reg(rr), **KW)            # registered k = RERUN_K_PER_STAGE = 1
    assert v["rerun"]["mismatches"] == c["mismatches"]
    # G-24 (iii) DECIDED (P-202, as G4 P-188 X-2 b): a non-identical re-run makes the run INVALID
    assert v["rerun_status"] == "NOT_REPRODUCED" and v["combined_status"] == "INVALID"
    assert any("R10" in u for u in v["unresolved"])
    assert "INVALID" in v["rerun_statement"] and "P-202" in v["rerun_statement"]


def test_nondeterministic_fake_differs_from_itself(six, tmp_path):
    """The non-deterministic fake is genuinely non-deterministic: two of its own runs are not bitwise equal (or, in
    the 1-in-3 case of equal ulp steps, still differ from the deterministic original)."""
    d, doc, src, out = six
    ex = F.NondeterministicFakeExecutor(src, perturb="record_float")
    vals = set()
    for i in range(12):                                                 # P(all equal) = 3 * 3**-12
        rr = tmp_path / f"r{i}"
        _rerun(out, d, doc, rr, ex, k=1)
        tid = RR.select_subset(doc, k=1)["tids"][0]
        vals.add(json.loads((rr / "G6fake" / f"{tid}.json").read_text())["sim_time_s"])
    orig = json.loads((out / "G6fake" / f"{tid}.json").read_text())["sim_time_s"]
    assert orig not in vals and len(vals) >= 2


def test_host_only_perturbation_still_reproduces(six, tmp_path):
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    _rerun(out, d, doc, rr, F.NondeterministicFakeExecutor(src, perturb="host_only"))
    assert _cmp(out, d, doc, rr)["status"] == "REPRODUCED"


def test_mismatch_rule_decided_invalid_run(six, tmp_path, monkeypatch):
    """G-24 (iii) DECIDED (P-202, 2026-12-19): a non-identical reproducibility re-run makes the run INVALID, as the G4
    precedent P-188 X-2 b. The superseded placeholder 'rerun_required' stays selectable as a named alternative."""
    d, doc, src, out = six
    assert RR.RERUN_MISMATCH_RULE == "invalid_run" and RR.RERUN_MISMATCH_RULES == ("rerun_required", "invalid_run")
    rr = tmp_path / "rerun"
    _rerun(out, d, doc, rr, F.NondeterministicFakeExecutor(src), k=1)
    assert GC.combined_verdict(out, doc, d, rerun_out=rr, rerun_attempt_registry=_reg(rr), **KW)["combined_status"] == "INVALID"
    monkeypatch.setattr(RR, "RERUN_MISMATCH_RULE", "rerun_required")
    assert GC.combined_verdict(out, doc, d, rerun_out=rr, rerun_attempt_registry=_reg(rr), **KW)["combined_status"] == "RERUN_REQUIRED"


# ------------------------------------------------------------------------------------- 4 folders and bookkeeping
def test_refusals(six, tmp_path):
    d, doc, src, out = six
    for bad in (out, out / "inner", out.parent):
        with pytest.raises(X.Refusal):
            _rerun(out, d, doc, bad, F.FakeExecutor(src))
    with pytest.raises(X.Refusal, match="no manifest"):
        _rerun(tmp_path / "nothing", d, doc, tmp_path / "r", F.FakeExecutor(src))
    assert RR.main(["run", "--out", str(out), "--rerun-out", str(tmp_path / "r"), "--trials", "x.json"]) == 2


def test_rerun_of_another_subset_is_not_reproduced(six, tmp_path):
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    sel = RR.select_subset(doc, k=1)["tids"]
    other = next(s for s in (f"s{i}" for i in range(50)) if RR.select_subset(doc, seed=s, k=1)["tids"] != sel)
    RR.run_rerun(out, doc, rr, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123", seed=other, k=1,
                 attempt_registry=_reg(rr),
                 **_exec_kw())
    c = _cmp(out, d, doc, rr, k=1)
    assert c["status"] == "NOT_REPRODUCED"
    assert any("re-run folder integrity INVALID" in m for m in c["mismatches"])
    assert any("trial list != the selected subset" in m for m in c["mismatches"])


def test_environment_or_commit_change_is_not_reproduced(six, tmp_path):
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    RR.run_rerun(out, doc, rr, executor=F.FakeExecutor(src), base=d, env={**ENV, "mujoco": "other"}, head="abc123",
                 attempt_registry=_reg(rr),
                 k=2, **_exec_kw())
    c = _cmp(out, d, doc, rr)
    assert c["status"] == "NOT_REPRODUCED" and any("environment.mujoco" in m for m in c["mismatches"])


def test_tampered_rerun_record_is_not_reproduced(six, tmp_path):
    """A re-run record edited with its ledger line kept consistent: the field-by-field comparison catches it, and
    (REVIEW2 C1, 2026-12-22) so does the folder integrity now, through the record SHA-256 logged in the registry."""
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    _rerun(out, d, doc, rr, F.FakeExecutor(src))
    tid = RR.select_subset(doc, k=2)["tids"][1]
    p = rr / "G6fake" / f"{tid}.json"
    rec = json.loads(p.read_text())
    rec["residual_end_max_deg"] = float(np.nextafter(rec["residual_end_max_deg"], np.inf))
    data = json.dumps(rec, indent=1).encode()
    os.chmod(p, 0o644)
    p.write_bytes(data)
    lp = rr / R4.LEDGER
    lines = R4.read_lines(lp)
    for x in lines:
        if x["tid"] == tid:
            x["sha256"] = R4._sha(data)
    os.chmod(lp, 0o644)
    lp.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))
    c = _cmp(out, d, doc, rr)
    assert c["status"] == "NOT_REPRODUCED" and c["rerun_integrity"] == "INVALID"            # REVIEW2 C1
    assert any("REVIEW2 C1" in m for m in c["mismatches"])
    assert c["trials"][tid]["diffs"] and "residual_end_max_deg" in c["trials"][tid]["diffs"][0]


def test_incomplete_rerun_keeps_r10_open(six, tmp_path):
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    sel = RR.select_subset(doc, k=2)["tids"]
    with pytest.raises(X.Interrupted):
        _rerun(out, d, doc, rr, F.FakeExecutor(src, outcomes={sel[1]: "interrupt"}))
    c = _cmp(out, d, doc, rr)
    assert c["status"] == "INCOMPLETE" and c["rerun_integrity"] == "INCOMPLETE" and not c["mismatches"]


def test_missing_original_record_is_not_reproduced(tmp_path):
    two = {t: SIX[t] for t in ("s28145", "s28146")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    tids = [t["tid"] for t in doc["trials"]]
    out = tmp_path / "o"
    with pytest.raises(X.Interrupted):                                  # the original loses trial 2 (NO_RECORD)
        _run(out, d, doc, F.FakeExecutor(src, outcomes={tids[1]: "interrupt"}))
    rr = tmp_path / "r"
    _rerun(out, d, doc, rr, F.FakeExecutor(src), attempt_registry=_reg(rr))   # whole list (k = 2 of 2), see _reg
    c = _cmp(out, d, doc, rr)
    assert c["status"] == "NOT_REPRODUCED" and c["mismatches"] == [] and len(c["no_record_cases"]) == 1
    assert c["trials"][tids[1]]["original"] is False and "cannot be reproduced" in c["trials"][tids[1]]["diffs"][0]


@pytest.mark.parametrize("rule", ["rerun_required", "invalid_run"])
def test_no_record_case_is_rerun_required_never_invalid_and_stated(tmp_path, monkeypatch, rule):
    """Review IR-10: a selected trial without an original record makes the combined verdict RERUN_REQUIRED under
    either RERUN_MISMATCH_RULE (never INVALID), with a statement saying why; the run's status therefore does not
    swing between INVALID and REPORTED on that trial's outcome. G-24 (iii) is decided "invalid_run" (P-202) for
    genuine mismatches; the no-record case (G-24 (iv)) stays open and keeps this code default, as the brief states."""
    monkeypatch.setattr(RR, "RERUN_MISMATCH_RULE", rule)
    two = {t: SIX[t] for t in ("s28145", "s28146")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    out = tmp_path / "o"
    reg = tmp_path / "att.jsonl"
    lost = RR.select_subset(doc)["tids"][0]                             # the registered subset (k = 1, one stage)
    for _ in range(X.MAX_STARTS):                                       # the selected trial never leaves a record
        try:
            _run(out, d, doc, F.FakeExecutor(src, outcomes={lost: "interrupt"}), attempt_registry=reg)
        except X.Interrupted:
            pass
    rr = tmp_path / "r"
    _rerun(out, d, doc, rr, F.FakeExecutor(src), k=1, attempt_registry=reg)              # REVIEW2 C2: one registry
    v = GC.combined_verdict(out, doc, d, rerun_out=rr, attempt_registry=reg, **KW)
    assert v["primary"]["aggregate"]["status"] == "REPORTED" and lost in v["primary"]["aggregate"]["failed_tids"]
    assert v["rerun_status"] == "NOT_REPRODUCED" and v["rerun"]["mismatches"] == [], v["rerun"]["mismatches"]
    assert v["combined_status"] == "RERUN_REQUIRED"                     # not INVALID, even under "invalid_run"
    assert "never INVALID" in v["rerun_statement"] and lost in v["rerun_statement"]


def test_rerun_that_ended_without_a_record_is_a_no_record_case(six, tmp_path):
    """IR-10: a selected trial whose re-run left no record is INCOMPLETE while the re-run can resume, and a
    no-record case (not reproduced) once the re-run is stated ended."""
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    sel = RR.select_subset(doc, k=2)["tids"]
    with pytest.raises(X.Interrupted):
        _rerun(out, d, doc, rr, F.FakeExecutor(src, outcomes={sel[1]: "interrupt"}))
    assert _cmp(out, d, doc, rr)["status"] == "INCOMPLETE"
    c = RR.compare_runs(out, rr, doc, d, k=2, attempt_registry=_reg(rr), rerun_stopped="abandoned", **KW)
    assert c["status"] == "NOT_REPRODUCED" and c["mismatches"] == [] and c["no_record_cases"]
    assert c["rerun_ended"] is True


def test_harness_exception_traceback_compared_on_its_last_line():
    """IR-10: the traceback's host paths do not enter the comparison; its exception line does."""
    a = {"harness_exception": 'Traceback:\n  File "/a/x.py", line 3\nValueError: boom\n', "x": 1}
    b = {"harness_exception": 'Traceback:\n  File "/b/x.py", line 3\nValueError: boom\n', "x": 1}
    c = {"harness_exception": 'Traceback:\n  File "/a/x.py", line 3\nKeyError: boom\n', "x": 1}
    assert RR.leaf_diffs(RR.comparable(a), RR.comparable(b)) == []
    assert RR.leaf_diffs(RR.comparable(a), RR.comparable(c))


def test_primary_invalid_stands_with_any_rerun(six, tmp_path):
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    _rerun(out, d, doc, rr, F.FakeExecutor(src), k=1)
    bad = json.loads(json.dumps(doc))
    bad["config"]["compute_cap_h"] = 99.0                               # registered list != manifest: INVALID
    v = GC.combined_verdict(out, bad, d, rerun_out=rr, rerun_attempt_registry=_reg(rr), **KW)
    assert v["combined_status"] == "INVALID"


# ------------------------------------------------------------------------------------------------- 5 unit helpers
def _npz(compressed: bool, x) -> bytes:
    buf = io.BytesIO()
    (np.savez_compressed if compressed else np.savez)(buf, tr=x)
    return buf.getvalue()


def test_array_comparison_is_bitwise_on_bytes_and_content():
    x = np.arange(6.0).reshape(2, 3)
    assert RR.array_diffs(_npz(True, x), _npz(True, x.copy()), "a") == []
    same_content = RR.array_diffs(_npz(True, x), _npz(False, x), "a")    # equal arrays, different container bytes
    assert same_content == ["a: file SHA-256 differs"]
    y = x.copy()
    y[1, 2] = np.nextafter(y[1, 2], np.inf)
    d = RR.array_diffs(_npz(True, x), _npz(True, y), "a")
    assert "a: array tr differs (bytes)" in d
    assert any("dtype" in m for m in RR.array_diffs(_npz(True, x), _npz(True, x.astype(np.float32)), "a"))


def test_a_damaged_array_is_a_difference_or_not_comparable_and_never_the_end_of_the_comparison(tmp_path):
    """Until 2027-01-01 a cut array file ended the comparison with an error of the zip format: no word on the repeat run, and no re-attempt could be judged."""
    from test_d49_camera_run import DAMAGE, damaged
    good = _npz(True, np.arange(600.0))
    for how in DAMAGE:
        bad = damaged(good, how)
        assert RR.npz_content(bad)[0] is None, how
        for a, b in ((good, bad), (bad, good)):
            assert any("bytes differ" in x for x in RR.array_diffs(a, b, "a")), how
        first = tmp_path / how
        (first / "_interrupted").mkdir(parents=True)
        (first / "_interrupted/t1.trace.npz").write_bytes(bad)
        diffs, no = RR.leftover_diffs(tmp_path / "original", first, {"keys": [["E", "t1"]]})
        assert diffs == [] and no == ["_interrupted/t1.trace.npz: cut array file (does not decode), not comparable"], how


def test_bytes_that_are_no_text_in_the_first_repeat_run_hide_no_sign_of_it(tmp_path):
    """The signs that a solve had begun are still found beside a spoilt line; G4's own reader ends with an error there."""
    line = json.dumps({"exp": "E", "tid": "t1", "start": 1}).encode() + b"\n"
    for name in (GI.BEGUN, "LEDGER.txt"):
        (tmp_path / name).write_bytes(line + b"\xff\xfe\n")
    signs = RR.first_rerun_evidence(tmp_path, {"keys": [["E", "t1"]]}, [], None)["trials"]["t1"]["signs"]
    assert signs == [f"{GI.BEGUN} line (start 1)", "LEDGER.txt line"]


def test_leaf_diffs_distinguish_nan_negative_zero_and_ulps():
    assert RR.leaf_diffs({"a": [1.0, {"b": float("nan")}]}, {"a": [1.0, {"b": float("nan")}]}) == []
    assert RR.leaf_diffs({"a": 0.0}, {"a": -0.0}) != []
    assert RR.leaf_diffs({"a": 1.0}, {"a": float(np.nextafter(1.0, 2.0))}) != []
    assert RR.leaf_diffs({"a": 1}, {"b": 1}) == ["a: only in original", "b: only in re-run"]
    assert RR.comparable({"wall_s": 1, "g6": {"over_per_solve_wall_cap": True, "x": 1}, "y": 2}) == {
        "g6": {"x": 1}, "y": 2}


def test_compare_cli_exit_codes(six, tmp_path, capsys):
    d, doc, src, out = six
    rr = tmp_path / "rerun"
    _rerun(out, d, doc, rr, F.FakeExecutor(src), k=1)
    tf = tmp_path / "trials.json"
    tf.write_text(json.dumps(doc))
    # the CLI uses the real git / code hashes, so the fixture re-run folder fails its integrity check: never 0
    assert RR.main(["compare", "--out", str(out), "--rerun-out", str(rr), "--trials", str(tf), "--base", str(d)]) == 4
    assert json.loads(capsys.readouterr().out)["status"] == "NOT_REPRODUCED"
    assert RR.main(["select", "--trials", str(tf)]) == 0
    assert json.loads(capsys.readouterr().out)["tids"] == RR.select_subset(doc)["tids"]


def test_evidence_citations_hold():
    """The determinism evidence the module docstring cites still says what it is cited for (read-only)."""
    d46 = (RO.REPO / "experiments" / "D46_c2c_check" / "README.md").read_text(encoding="utf-8").splitlines()
    assert "Bit-identical" in d46[7] and "407 arrays" in d46[7]
    d28 = (RO.REPO / "experiments" / "D28_g4_planner" / "README.md").read_text(encoding="utf-8").splitlines()
    assert "bit for bit" in d28[82] and "409 signal arrays" in d28[82]
    assert "bitwise equal" in d28[185]
    d42 = (RO.REPO / "experiments" / "D42_carry_fixes" / "README.md").read_text(encoding="utf-8").splitlines()
    assert "bitwise prefix regression" in d42[43]
    src = (RO.HERE / "g6_rerun.py").read_text(encoding="utf-8")
    for cite in ("D46_c2c_check/README.md:8", "D28_g4_planner/README.md:83", "D42_carry_fixes/README.md:44-62"):
        assert cite in src


def test_repeat_rerun_into_the_shared_registry_is_not_reproduced(tmp_path):
    """Review IR-2 applies to R10 re-run folders too: a second re-run of the same subset declared in the same (default)
    registry is a repeat attempt; its folder is INVALID, so the comparison is NOT_REPRODUCED (no best-of re-run)."""
    two = {t: SIX[t] for t in ("s28145", "s28147")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    o = tmp_path / "o"
    assert _run(o, d, doc, F.FakeExecutor(src)) == 2
    for name in ("r1", "r2"):
        RR.run_rerun(o, doc, tmp_path / name, executor=F.FakeExecutor(src), base=d, env=ENV, head="abc123", k=1,
                     **_exec_kw())
    c1 = RR.compare_runs(o, tmp_path / "r1", doc, d, k=1, **KW)
    assert c1["status"] == "REPRODUCED", c1["mismatches"]
    c2 = RR.compare_runs(o, tmp_path / "r2", doc, d, k=1, **KW)
    assert c2["status"] == "NOT_REPRODUCED" and any("repeat attempt 2 of 2" in m for m in c2["mismatches"])


def test_key_order_difference_is_a_mismatch_ir11():
    """Review IR-11 (partial fix): execution order is read from JSON key order (phases, turn_logs), so R10 treats a
    different key order as a difference."""
    a = {"turn_logs": {"t1": 1, "t2": 2}}
    b = {"turn_logs": {"t2": 2, "t1": 1}}
    assert any("key order differs" in x for x in RR.leaf_diffs(a, b)) and RR.leaf_diffs(a, json.loads(json.dumps(a))) == []


# ------------------------------------------------------------- 6 P-204 (4)(b): one declared re-attempt of an R10 re-run
P204_CAUSES = ("stray_or_partial_file", "wrong_launch_argument", "host_interruption_before_first_record")


class _HostDown(Exception):
    """Stands for the host stopping the process (a kill between declaring the attempt and writing the manifest)."""


@pytest.fixture
def p204(tmp_path):
    """A finished two-trial original run (one stage, so the registered subset is one trial) and an R10 registry."""
    two = {t: SIX[t] for t in ("s28145", "s28147")}
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, two, 500000)
    o = tmp_path / "o"
    reg = tmp_path / "r10_attempts.jsonl"                     # REVIEW2 C2: the original and its re-runs, one registry
    assert _run(o, d, doc, F.FakeExecutor(src), attempt_registry=reg) == 2
    return {"d": d, "doc": doc, "src": src, "o": o, "reg": reg, "tmp": tmp_path}


def _first(c, ex=None, **kw):
    """The first R10 re-run of the registered subset, declared in the R10 registry."""
    r1 = c["tmp"] / "r1"
    RR.run_rerun(c["o"], c["doc"], r1, executor=ex or F.FakeExecutor(c["src"]), base=c["d"], env=kw.pop("env", ENV),
                 head="abc123", attempt_registry=c["reg"], **_exec_kw(**kw))
    return r1


def _cmb(c, folder):
    return GC.combined_verdict(c["o"], c["doc"], c["d"], rerun_out=folder, rerun_attempt_registry=c["reg"], **KW)


def _reattempt(c, first, folder, causes, ex=None):
    return RR.run_reattempt(c["o"], c["doc"], first, folder, list(causes), executor=ex or F.FakeExecutor(c["src"]),
                            base=c["d"], env=ENV, head="abc123", attempt_registry=c["reg"], check_kw=KW, **_exec_kw())


def _sub_sha(c):
    doc2, _info = X.load_g6_trials(RR.subset_document(c["doc"], RR.select_subset(c["doc"])), base=c["d"])
    return GI.registered_list_sha256(doc2)


def _sel_key(c):
    return tuple(RR.select_subset(c["doc"])["keys"][0])


def _stray(c, r1):
    (r1 / "notes.txt").write_text("operator note left in the re-run folder")


def _decl(c):
    """The attempt declarations over the R10 subset list in the R10 registry (R10 evidence lines, review F1, are not
    attempts; since REVIEW2 C2 the original run is declared in the same registry, over its own list)."""
    return [x for x in GI.read_registry(c["reg"]) if x.get("registered_list_sha256") == _sub_sha(c)]


def _partial(c, r1):
    """A leftover temporary file of the selected trial that still decodes and equals the original (an undecodable one
    blocks the re-attempt under review F1's strict option: test_f1_undecodable_leftover_blocks_the_reattempt)."""
    exp, tid = _sel_key(c)
    (r1 / exp / f".{tid}.json.tmp").write_bytes((r1 / exp / f"{tid}.json").read_bytes())


def _make_first(c, cause, monkeypatch):
    if cause == "stray_or_partial_file":
        r1 = _first(c)
        _stray(c, r1)
        _partial(c, r1)
    elif cause == "wrong_launch_argument":              # launched in another environment (e.g. the wrong venv)
        r1 = _first(c, env={**ENV, "numpy": "other"})
    else:                                               # host stops the first start before the manifest is written
        def down(out, body):
            raise _HostDown("host stopped")
        monkeypatch.setattr(X.R4, "write_manifest", down)
        with pytest.raises(_HostDown):
            r1 = _first(c)
        monkeypatch.undo()
        r1 = c["tmp"] / "r1"
    return r1


def test_p204_reattempt_constants_are_the_decided_list():
    assert tuple(RR.RERUN_REATTEMPT_CAUSES) == P204_CAUSES
    assert RR.REATTEMPT_RULE == "one_declared_reattempt_for_listed_procedural_causes" and GI.REATTEMPT_MAX == 1
    assert GI.REATTEMPT_KIND == "rerun_reattempt"
    for what, pats in RR.RERUN_REATTEMPT_CAUSES.values():
        assert what and pats
    # nothing that could hide a difference or follow from an outcome is listed
    for p in ("record ('G6fake', 's1'): ledger SHA-256 differs", "ledger key ('G6fake', 's1') has no record",
              "record ('G6fake', 's1'): array trace SHA-256 differs from the record",
              "attempt registry line 2: hash chain broken or unparsable (a line changed, removed or inserted)",
              "repeat attempt 2 of 2 over registered list abc", "integrity checks did not reproduce",
              "LEDGER.txt line 3 does not parse", "manifest commit differs",
              "run attempt abc was declared over registered list 7f3ad38c9c5e, not this list 3b65d393af7c",
              "manifest trial list differs from the registered list", "re-run trial list != the selected subset"):
        assert RR.classify_problem(p) is None, p


@pytest.mark.parametrize("cause", P204_CAUSES)
def test_p204_each_allowed_cause_permits_one_declared_reattempt(p204, cause, monkeypatch):
    c = p204
    r1 = _make_first(c, cause, monkeypatch)
    c1 = RR.compare_runs(c["o"], r1, c["doc"], c["d"], attempt_registry=c["reg"], **KW)
    assert c1["status"] == "NOT_REPRODUCED" and c1["reattempt"] is None
    assert c1["rerun_integrity"] == (None if cause == "wrong_launch_argument" else "INVALID")
    assert set(RR.classify_problems(c1)[0]) == {cause} and RR.classify_problems(c1)[1] == [], c1["mismatches"]
    assert _cmb(c, r1)["combined_status"] == "INVALID"          # before the re-attempt: G-24 (iii) as decided
    r2 = c["tmp"] / "r2"
    res = _reattempt(c, r1, r2, [cause])
    assert res["written"] == 1 and res["reattempt"]["kind"] == GI.REATTEMPT_KIND
    probs = []
    GI.read_registry(c["reg"], probs)
    lines = _decl(c)
    assert probs == [] and len(lines) == 2                     # hash-chained, declared before the start
    assert GI.heads_problems(c["reg"]) == []                   # review F2: the heads file matches
    assert lines[1]["reattempt_of"] == lines[0]["attempt_id"] and lines[1]["causes"] == [cause]
    assert R4.read_lines(r2 / R4.STARTS)[0]["attempt_id"] == lines[1]["attempt_id"]
    for given in (r2, r1):                                     # the registry, not the caller, picks the folders
        v = _cmb(c, given)
        assert v["combined_status"] == "REPORTED" and v["rerun_status"] == "REPRODUCED", v["rerun"]["mismatches"]
        assert v["comparison"]["agree"] is True                # both scorers agree
        ra = v["rerun_reattempt"]
        assert ra["allowed"] is True and ra["declared"]["causes"] == [cause] and ra["first_status"] == "NOT_REPRODUCED"
        assert "P-204 (4)(b)" in v["rerun_reattempt_statement"] and str(r1) in v["rerun_reattempt_statement"]
        assert not any("R10" in u for u in v["unresolved"])
    v0 = GC.combined_verdict(c["o"], c["doc"], c["d"], attempt_registry=c["reg"], **KW)   # the original run's own verdict
    assert v0["rerun_reattempt"] is None and v0["combined_status"] == "REPORTED"


def test_p204_disallowed_cause_names_and_problems_are_refused(p204):
    c = p204
    r1 = _first(c)
    _stray(c, r1)
    with pytest.raises(X.Refusal, match="pre-listed procedural causes"):
        _reattempt(c, r1, c["tmp"] / "r2", ["operator_judgement"])
    with pytest.raises(X.Refusal, match="not the cause"):      # declared causes must be exactly those found
        _reattempt(c, r1, c["tmp"] / "r2", ["wrong_launch_argument"])
    with pytest.raises(X.Refusal, match="not the cause"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file", "host_interruption_before_first_record"])
    lp = r1 / R4.LEDGER                                        # a problem outside the list (a damaged ledger)
    os.chmod(lp, 0o644)
    with open(lp, "a") as f:
        f.write("not json\n")
    with pytest.raises(X.Refusal, match="outside the pre-listed"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])
    assert not (c["tmp"] / "r2").exists() and len(_decl(c)) == 1     # nothing declared or written
    # review F1: every refused attempt still recorded the comparison it was refused on
    assert len([x for x in GI.read_registry(c["reg"]) if x.get("kind") == GI.R10_COMPARISON]) == 4


def test_p204_interruption_cause_needs_a_folder_where_no_trial_began(p204):
    """A folder that lost its manifest AFTER trials ran shows the interruption problem text, but a trial began there:
    an interruption during or after a trial could follow from that trial, so it is not the listed cause."""
    c = p204
    r1 = _first(c)
    os.chmod(r1 / R4.MANIFEST, 0o644)
    (r1 / R4.MANIFEST).unlink()
    c1 = RR.compare_runs(c["o"], r1, c["doc"], c["d"], attempt_registry=c["reg"], **KW)
    assert set(RR.classify_problems(c1)[0]) == {"host_interruption_before_first_record"}
    assert RR.trial_activity(r1)
    with pytest.raises(X.Refusal, match="no trial began"):
        _reattempt(c, r1, c["tmp"] / "r2", ["host_interruption_before_first_record"])


def test_p204_reattempt_refused_when_nothing_failed(p204):
    c = p204
    r1 = _first(c)                                             # a clean, REPRODUCED first re-run
    with pytest.raises(X.Refusal, match="not NOT_REPRODUCED"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])


def test_p204_differing_record_is_still_invalid(p204):
    c = p204
    r1 = _first(c, F.NondeterministicFakeExecutor(c["src"]))
    _stray(c, r1)
    with pytest.raises(X.Refusal, match="differed from the original"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])
    # forced past the refusal (declared by hand): the verdict re-checks the first re-run and stays INVALID
    reg_lines = _decl(c)
    r2 = c["tmp"] / "r2"
    line = GI.declare_attempt(c["reg"], _sub_sha(c), "smoke", r2, "t", extra={
        "kind": GI.REATTEMPT_KIND, "reattempt_of": reg_lines[0]["attempt_id"], "causes": ["stray_or_partial_file"],
        "first_folder": str(r1.resolve())})
    doc2, info = X.load_g6_trials(RR.subset_document(c["doc"], RR.select_subset(c["doc"])), base=c["d"])
    X.execute(r2, doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(c["src"]),
              attempt_registry=c["reg"], reattempt=line, **_exec_kw())
    v = _cmb(c, r2)
    assert v["combined_status"] == "INVALID" and v["rerun_reattempt"]["allowed"] is False
    assert any("differed from the original" in m for m in v["rerun"]["mismatches"])
    assert "NOT allowed" in v["rerun_reattempt_statement"]


def test_p204_decodable_leftover_that_differs_blocks_the_reattempt(p204):
    c = p204
    r1 = _first(c)
    exp, tid = _sel_key(c)
    rec = json.loads((c["o"] / exp / f"{tid}.json").read_text())
    rec["sim_time_s"] = float(np.nextafter(rec["sim_time_s"], np.inf))
    (r1 / exp / f".{tid}.json.tmp").write_text(json.dumps(rec))
    with pytest.raises(X.Refusal, match="decodable leftover"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])


def test_p204_undeclared_reattempt_is_invalid(p204):
    c = p204
    r1 = _first(c)
    _stray(c, r1)
    r2 = c["tmp"] / "r2"
    RR.run_rerun(c["o"], c["doc"], r2, executor=F.FakeExecutor(c["src"]), base=c["d"], env=ENV, head="abc123",
                 attempt_registry=c["reg"], **_exec_kw())     # a plain second re-run (smoke: started with a warning)
    for given in (r2, r1):
        v = _cmb(c, given)
        assert v["combined_status"] == "INVALID" and v["rerun_reattempt"] is None
    assert any("repeat attempt 2 of 2" in m for m in _cmb(c, r2)["rerun"]["mismatches"])
    # a re-attempt line that is not in the registry cannot start
    fake = {"kind": GI.REATTEMPT_KIND, "attempt_id": "0" * 32, "registered_list_sha256": _sub_sha(c),
            "folder": str((c["tmp"] / "r3").resolve())}
    doc2, info = X.load_g6_trials(RR.subset_document(c["doc"], RR.select_subset(c["doc"])), base=c["d"])
    with pytest.raises(X.Refusal, match="declared before it starts"):
        X.execute(c["tmp"] / "r3", doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(c["src"]),
                  attempt_registry=c["reg"], reattempt=fake, **_exec_kw())


def test_p204_second_reattempt_is_refused_and_invalid(p204):
    c = p204
    r1 = _first(c)
    _stray(c, r1)
    r2 = c["tmp"] / "r2"
    _reattempt(c, r1, r2, ["stray_or_partial_file"])
    (r2 / "notes.txt").write_text("again")
    for first in (r2, r1):
        with pytest.raises(X.Refusal, match="second re-attempt is refused"):
            _reattempt(c, first, c["tmp"] / "r3", ["stray_or_partial_file"])
    (r2 / "notes.txt").unlink()
    assert _cmb(c, r2)["combined_status"] == "REPORTED"
    lines = _decl(c)                                           # a third line declared by hand
    GI.declare_attempt(c["reg"], _sub_sha(c), "smoke", c["tmp"] / "r3", "t", extra={
        "kind": GI.REATTEMPT_KIND, "reattempt_of": lines[0]["attempt_id"], "causes": ["stray_or_partial_file"],
        "first_folder": str(r1.resolve())})
    v = _cmb(c, r2)
    assert v["combined_status"] == "INVALID" and any("second re-attempt is refused" in m
                                                     for m in v["rerun"]["mismatches"])


def test_p204_reattempt_line_is_a_repeat_outside_the_r10_comparison(p204):
    c = p204
    r1 = _first(c)
    _stray(c, r1)
    r2 = c["tmp"] / "r2"
    _reattempt(c, r1, r2, ["stray_or_partial_file"])
    sub = RR.subset_document(c["doc"], RR.select_subset(c["doc"]))
    plain = GI.check_reproduced(r2, registered=sub, plan_root=c["d"], attempt_registry=c["reg"], **KW)
    assert plain["status"] == "INVALID" and any("R10 re-attempt" in p and "repeat attempt 2 of 2" in p
                                                for p in plain["problems"])
    ok = GI.check_reproduced(r2, registered=sub, plan_root=c["d"], attempt_registry=c["reg"], reattempt_ok=True, **KW)
    assert ok["status"] is None and ok["run_attempts"]["reattempt"]["causes"] == ["stray_or_partial_file"]
    assert "R10 re-attempt" in ok["run_attempts"]["statement"]
