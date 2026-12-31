"""Tests for REVIEW_P202_P204_INDEPENDENT.md (independent review of the P-202 (3) / P-204 (4) G6 judging changes,
branch g6-offline-tools at 7089363). UNSCORED; fake executor only; no simulation, compile or rendering; no pilot_r2
file read; nothing outside pytest's tmp_path is written.

Each test was a strict-xfail probe while the code did not behave as P-202 (3), P-204 (4) and the G6 documents promise
(the probe ids match the finding ids). The fixes (2026-12-19) turned every probe into an ordinary test; each asserts
the outcome AND the reason (the problem text names the check that caught it), plus further attacks of the same kind.
Run: pytest -q -p no:cacheprovider -o addopts="" experiments/D49_g6_offline/probes
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

D49 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D49))

import g6_combined as GC  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_rerun as RR  # noqa: E402

from rubiknetic.cube_logic import SOLVED  # noqa: E402
from rubiknetic.g6 import recolour as RCL  # noqa: E402

R4 = X.R4
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
KW = {"code": CODE, "git": lambda *a: ""}
TWO = {"s28145": 28145, "s28147": 28147}            # s28145 replays a passing tour, s28147 a SAFE_STOP


def _exec_kw(**kw):
    for k, v in {"in_process": True, "check_git": False, "mem_available": lambda: 10.0, "find_workers": lambda o: [],
                 "load_retry_sleep_s": 0.0, "code": CODE, "log": lambda s: None}.items():
        kw.setdefault(k, v)
    return kw


def _run(out, d, doc, ex, **kw):
    doc2, info = X.load_g6_trials(doc, base=d)
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=ex, **_exec_kw(**kw))


@pytest.fixture
def p204(tmp_path):
    """A finished two-trial original run (one stage, so the registered R10 subset is one trial) and an R10 registry."""
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, TWO, 500000)
    o = tmp_path / "o"
    reg = tmp_path / "r10_attempts.jsonl"                     # REVIEW2 C2: the original and its re-runs, one registry
    assert _run(o, d, doc, F.FakeExecutor(src), attempt_registry=reg) == 2
    return {"d": d, "doc": doc, "src": src, "o": o, "reg": reg, "tmp": tmp_path}


def _rerun(c, name, ex=None):
    r = c["tmp"] / name
    RR.run_rerun(c["o"], c["doc"], r, executor=ex or F.FakeExecutor(c["src"]), base=c["d"], env=ENV, head="abc123",
                 attempt_registry=c["reg"], **_exec_kw())
    return r


def _reattempt(c, first, folder, causes):
    return RR.run_reattempt(c["o"], c["doc"], first, folder, list(causes), executor=F.FakeExecutor(c["src"]),
                            base=c["d"], env=ENV, head="abc123", attempt_registry=c["reg"], check_kw=KW, **_exec_kw())


def _cmb(c, folder):
    return GC.combined_verdict(c["o"], c["doc"], c["d"], rerun_out=folder, rerun_attempt_registry=c["reg"], **KW)


def _first_with_real_mismatch(c):
    """The first R10 re-run, by an executor that does NOT reproduce the original (a genuine record difference: under
    G-24 (iii), P-202, the run is INVALID). The comparison is computed read-only (not recorded): the attacks below
    start after someone has seen it."""
    r1 = _rerun(c, "r1", F.NondeterministicFakeExecutor(c["src"]))
    c1 = RR.compare_runs(c["o"], r1, c["doc"], c["d"], attempt_registry=c["reg"], **KW)
    assert c1["status"] == "NOT_REPRODUCED" and any(t["diffs"] for t in c1["trials"].values()), c1["mismatches"]
    assert _cmb(c, r1)["combined_status"] == "INVALID"
    return r1


def _writable(folder: Path):
    for p in [folder, *folder.rglob("*")]:
        os.chmod(p, 0o755 if p.is_dir() else 0o644)


def _decl(c):
    """Declarations over the R10 subset list (since REVIEW2 C2 the original is declared in the same registry)."""
    doc2, _info = X.load_g6_trials(RR.subset_document(c["doc"], RR.select_subset(c["doc"])), base=c["d"])
    return [x for x in GI.read_registry(c["reg"]) if x.get("registered_list_sha256") == GI.registered_list_sha256(doc2)]


def _force_reattempt(c, r1, name="r2"):
    """Declares the re-attempt by hand past every refusal and runs it: the VERDICT must still find the run INVALID."""
    r2 = c["tmp"] / name
    sub = RR.subset_document(c["doc"], RR.select_subset(c["doc"]))
    doc2, info = X.load_g6_trials(sub, base=c["d"])
    line = GI.declare_attempt(c["reg"], GI.registered_list_sha256(doc2), "smoke", r2, "t", extra={
        "kind": GI.REATTEMPT_KIND, "reattempt_of": _decl(c)[0]["attempt_id"], "causes": ["stray_or_partial_file"],
        "first_folder": str(r1.resolve()), "r10_log": True})
    X.execute(r2, doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(c["src"]),
              attempt_registry=c["reg"], reattempt=line, **_exec_kw())
    return r2


# ------------------------------------------------------------------------------------------------------------- F1
def test_F1a_mismatch_hidden_in_a_foreign_directory_is_not_a_procedural_cause(p204):
    c = p204
    r1 = _first_with_real_mismatch(c)
    exp, _tid = tuple(RR.select_subset(c["doc"])["keys"][0])
    _writable(r1)
    (r1 / exp).rename(r1 / f"{exp}.old")              # the differing record and arrays, kept, under another name
    (r1 / R4.LEDGER).write_text("")                    # LEDGER.txt carries no hash chain
    assert GI.begun_lines(r1)
    with pytest.raises(X.Refusal) as e:
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])
    msg = str(e.value)
    assert "began in the first re-run" in msg                     # registry R10_BEGUN evidence
    assert "logged in the registry when it was written" in msg     # registry R10_RECORD evidence
    assert "sealed at the end of start 1 and now missing" in msg   # registry R10_SEAL evidence
    assert f"{exp}.old/" in msg and "decodable leftover" in msg    # the renamed copy is opened and compared
    assert not (c["tmp"] / "r2").exists() and len(_decl(c)) == 1
    assert _cmb(c, c["tmp"] / "r2")["combined_status"] == "INVALID"
    v = _cmb(c, _force_reattempt(c, r1))                           # forced past the refusal: still INVALID
    assert v["combined_status"] == "INVALID" and v["rerun_reattempt"]["allowed"] is False


def test_F1b_deleted_first_rerun_folder_is_not_a_host_interruption(p204):
    c = p204
    r1 = _first_with_real_mismatch(c)
    _writable(r1)
    shutil.rmtree(r1)
    with pytest.raises(X.Refusal) as e:
        _reattempt(c, r1, c["tmp"] / "r2", ["host_interruption_before_first_record"])
    msg = str(e.value)
    assert "the registry shows that a trial began or a start ended" in msg and "is missing" in msg
    assert _cmb(c, c["tmp"] / "r2")["combined_status"] == "INVALID"
    v = _cmb(c, _force_reattempt(c, r1))
    assert v["combined_status"] == "INVALID" and v["rerun_reattempt"]["allowed"] is False


def test_F1c_begun_trial_without_record_blocks_the_reattempt(p204):
    c = p204
    r1 = _first_with_real_mismatch(c)
    exp, tid = tuple(RR.select_subset(c["doc"])["keys"][0])
    _writable(r1)
    for p in (r1 / exp).iterdir():                     # the trial's record and arrays are gone (cut or removed)
        p.unlink()
    (r1 / R4.LEDGER).write_text("")
    (r1 / "notes.txt").write_text("operator note")
    assert any((x.get("exp"), x.get("tid")) == (exp, tid) for x in GI.begun_lines(r1))
    c1 = RR.compare_runs(c["o"], r1, c["doc"], c["d"], attempt_registry=c["reg"], **KW)
    probs = RR.reattempt_problems(c1, ["stray_or_partial_file"], c["o"], r1, RR.select_subset(c["doc"]))
    assert any(f"selected trial {tid} began in the first re-run" in p for p in probs), probs
    with pytest.raises(X.Refusal, match="began in the first re-run"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])
    v = _cmb(c, _force_reattempt(c, r1))
    assert v["combined_status"] == "INVALID" and v["rerun_reattempt"]["allowed"] is False
    assert any("began in the first re-run" in m for m in v["rerun"]["mismatches"])


def test_F1_original_copied_over_the_differing_record_is_caught(p204):
    """The strongest hiding attempt: the differing re-run record and arrays are replaced by copies of the ORIGINAL's
    (so they compare equal) and the ledger is rewritten to match. The registry's R10_RECORD line still holds the
    SHA-256 written by the runner, so the re-attempt is refused and a forced one is INVALID."""
    c = p204
    r1 = _first_with_real_mismatch(c)
    exp, tid = tuple(RR.select_subset(c["doc"])["keys"][0])
    _writable(r1)
    for p in (c["o"] / exp).iterdir():
        if p.name.startswith(f"{tid}."):
            shutil.copyfile(p, r1 / exp / p.name)
    led = [x for x in GI.I._lines(r1 / R4.LEDGER, "L", [])]
    for x in led:
        if x.get("tid") == tid:
            x["sha256"] = hashlib.sha256((r1 / exp / f"{tid}.json").read_bytes()).hexdigest()
            x["arrays"] = {n: hashlib.sha256((r1 / exp / f"{tid}.{n}.npz").read_bytes()).hexdigest()
                           for n in x.get("arrays") or {}}
    (r1 / R4.LEDGER).write_text("".join(json.dumps(x) + "\n" for x in led))
    (r1 / "notes.txt").write_text("operator note")
    with pytest.raises(X.Refusal, match="logged in the registry when it was written"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])
    v = _cmb(c, _force_reattempt(c, r1))
    assert v["combined_status"] == "INVALID" and v["rerun_reattempt"]["allowed"] is False


def test_F1_recorded_difference_blocks_forever(p204):
    """A comparison recorded with a difference (g6_rerun.py compare records it) blocks any later re-attempt, even after
    the folder is made to look clean."""
    c = p204
    r1 = _rerun(c, "r1", F.NondeterministicFakeExecutor(c["src"]))
    sel = RR.select_subset(c["doc"])
    c1 = RR.compare_runs(c["o"], r1, c["doc"], c["d"], attempt_registry=c["reg"], **KW)
    line = RR.record_comparison(c["reg"], r1, c1, c["o"], sel)
    assert line["record_diffs"] and line["kind"] == GI.R10_COMPARISON
    with pytest.raises(X.Refusal, match="recorded comparison of the first re-run found a record"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])


def test_F1_undecodable_leftover_blocks_the_reattempt(p204):
    c = p204
    r1 = _rerun(c, "r1")
    exp, tid = tuple(RR.select_subset(c["doc"])["keys"][0])
    (r1 / exp / f".{tid}.json.tmp").write_bytes(b'{"trial_id": "cut')
    with pytest.raises(X.Refusal, match="cannot be compared with the original"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])


def test_F1_first_rerun_not_started_by_g6_rerun_cannot_be_reattempted(p204):
    """Without the runner's R10 evidence nothing outside the folder shows which trials began: refused."""
    c = p204
    r1 = c["tmp"] / "r1"
    sub = RR.subset_document(c["doc"], RR.select_subset(c["doc"]))
    doc2, info = X.load_g6_trials(sub, base=c["d"])
    X.execute(r1, doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(c["src"]),
              attempt_registry=c["reg"], **_exec_kw())               # r10_log not set
    (r1 / "notes.txt").write_text("operator note")
    with pytest.raises(X.Refusal, match="not started by g6_rerun"):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])


def test_F1_folder_changed_after_the_recorded_comparison_is_invalid(p204):
    c = p204
    r1 = _rerun(c, "r1")
    (r1 / "notes.txt").write_text("operator note")
    r2 = c["tmp"] / "r2"
    _reattempt(c, r1, r2, ["stray_or_partial_file"])
    assert _cmb(c, r2)["combined_status"] == "REPORTED"
    (r1 / "notes2.txt").write_text("added after the re-attempt was declared")
    v = _cmb(c, r2)
    assert v["combined_status"] == "INVALID" and any("changed after its last recorded comparison" in m
                                                     for m in v["rerun"]["mismatches"])


# ------------------------------------------------------------------------------------------------------------- F2
def _rewrite_registry_without(path: Path, folder: Path):
    """Drops every line naming ``folder`` and recomputes the self-contained hash chain (anyone can)."""
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    keep = [x for x in lines if Path(x["folder"]).resolve() != folder.resolve()]
    out = b""
    for i, x in enumerate(keep, 1):
        x = {**x, "seq": i, "prev_attempt_sha256": hashlib.sha256(out).hexdigest()}
        out += (json.dumps(x, sort_keys=True) + "\n").encode("utf-8")
    path.write_bytes(out)
    return keep


def test_F2_rewritten_registry_cannot_turn_a_second_rerun_into_the_first(p204):
    c = p204
    r1 = _first_with_real_mismatch(c)
    r2 = _rerun(c, "r2")                              # a plain second re-run (smoke: started with a warning)
    _rewrite_registry_without(c["reg"], r1)
    probs = []
    GI.read_registry(c["reg"], probs)
    assert probs == []                                 # the rewritten chain verifies by itself
    v = _cmb(c, r2)
    assert v["combined_status"] == "INVALID"
    mm = v["rerun"]["mismatches"]
    assert any("attempt registry rewritten" in m for m in mm), mm          # anchor 2: STARTS line 1 of r2
    assert any("heads" in m and "review F2" in m for m in mm), mm           # anchor 1: the heads file


def test_F2_rewriting_the_heads_file_too_is_caught_by_the_folder_anchor(p204):
    c = p204
    r1 = _first_with_real_mismatch(c)
    r2 = _rerun(c, "r2")
    keep = _rewrite_registry_without(c["reg"], r1)
    hp, raw, hb = GI.heads_path(c["reg"]), b"", b""
    for i, x in enumerate(keep, 1):                    # a consistent new heads file
        raw += (json.dumps({**x, "seq": i, "prev_attempt_sha256": hashlib.sha256(raw).hexdigest()},
                           sort_keys=True) + "\n").encode()
        h = {"n_lines": i, "registry_sha256": hashlib.sha256(raw).hexdigest(), "line_sha256": "",
             "prev_head_sha256": hashlib.sha256(hb).hexdigest()}
        hb += (json.dumps(h, sort_keys=True) + "\n").encode()
    assert raw == c["reg"].read_bytes()
    hp.write_bytes(hb)
    assert GI.heads_problems(c["reg"]) == []
    v = _cmb(c, r2)
    assert v["combined_status"] == "INVALID"
    assert any("attempt registry rewritten" in m for m in v["rerun"]["mismatches"])


def test_F2_registry_head_is_stated_in_every_verdict(p204):
    c = p204
    v = GC.combined_verdict(c["o"], c["doc"], c["d"], attempt_registry=c["reg"], **KW)   # REVIEW2 C2: one registry
    ra = v["primary"]["run_attempts"]
    reg = c["reg"]
    assert ra["registry_head"]["registry_sha256"] == hashlib.sha256(reg.read_bytes()).hexdigest()
    assert "attempt registry head" in ra["statement"]


# ------------------------------------------------------------------------------------------------------------- F3
SHA = "a" * 64


def test_F3_stage_r_needs_a_final_stage_s_verdict():
    doc_r = {"mode": "scored", "block": "B1", "stage_s_registered_list_sha256": SHA,
             "trials": [{"tid": f"t{i}", "draw_rule": {"kind": X.STAGE_R}} for i in range(2)]}
    v = {"combined_status": "REPORTED", "final": False, "unresolved": [X.UNRESOLVED_R10], "rerun_status": None,
         "primary": {"block": "B1", "aggregate": {"status": "REPORTED",
                                                  "per_stage": {X.STAGE_S: {"k_success": 1, "status": "REPORTED"}}},
                     "run_attempts": {"registered_list_sha256": SHA, "ordinal": 1}}}
    probs = X.futility_problems(doc_r, v, pinned_sha256=SHA)
    assert any("not final" in p for p in probs) and any("not REPRODUCED" in p for p in probs), probs
    ok = {**v, "final": True, "unresolved": [], "rerun_status": "REPRODUCED"}
    assert X.futility_problems(doc_r, ok, pinned_sha256=SHA) == []
    other_block = {**ok, "primary": {**ok["primary"], "block": "B2"}}
    assert any("of block 'B2'" in p for p in X.futility_problems(doc_r, other_block, pinned_sha256=SHA))
    other_list = {**ok, "primary": {**ok["primary"], "run_attempts": {"registered_list_sha256": "c" * 64,
                                                                       "ordinal": 1}}}
    assert any("not the stage-S list" in p for p in X.futility_problems(doc_r, other_list, pinned_sha256=("c" * 64,)))
    untied = {k: v for k, v in doc_r.items() if k not in ("block", "stage_s_registered_list_sha256")}
    assert any("names no block" in p for p in X.futility_problems(untied, ok, pinned_sha256=SHA))


def test_F3_tie_fields_are_part_of_the_registered_list_sha256():
    base = {"mode": "scored", "trials": []}
    a = GI.registered_list_sha256(base)
    assert GI.registered_list_sha256({**base, "block": "B1"}) != a
    assert GI.registered_list_sha256({**base, "block": "B1", "stage_s_registered_list_sha256": SHA}) != \
        GI.registered_list_sha256({**base, "block": "B1", "stage_s_registered_list_sha256": "b" * 64})


def test_F3_verdict_rechecks_g29_from_the_manifest():
    doc_r = {"mode": "scored", "block": "B1", "stage_s_registered_list_sha256": SHA,
             "trials": [{"tid": "t0", "draw_rule": {"kind": X.STAGE_R}}]}
    assert any("records no G-29 admission" in p for p in X.g29_recheck(doc_r, {}, pinned_sha256=SHA))
    v = {"combined_status": "REPORTED", "final": True, "unresolved": [], "rerun_status": "REPRODUCED",
         "primary": {"block": "B1", "aggregate": {"per_stage": {X.STAGE_S: {"k_success": 1}}},
                     "run_attempts": {"registered_list_sha256": SHA, "ordinal": 1}}}
    adm = X.futility_admission(doc_r, v)
    assert X.g29_recheck(doc_r, {"g29_admission": adm}, pinned_sha256=SHA) == []
    bad = {**adm, "final": False}
    assert any("re-checked at verdict time" in p and "not final" in p
               for p in X.g29_recheck(doc_r, {"g29_admission": bad}, pinned_sha256=SHA))
    assert X.g29_recheck({**doc_r, "mode": "smoke"}, {}) == []         # preparation lists: outside the rule


# ------------------------------------------------------------------------------------------------------------- F4
def test_F4_geometric_path_fault_is_not_a_physical_discontinuity(tmp_path, monkeypatch):
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, TWO, 500000)
    o = tmp_path / "o"
    assert _run(o, d, doc, F.FakeExecutor(src), attempt_registry=tmp_path / "reg.jsonl") == 2
    monkeypatch.setattr(RCL, "geometric_to_cubie", lambda g: SOLVED)   # a broken geometric path
    st, probs, _m, recs = GI.integrity(o, registered=doc, plan_root=d, attempt_registry=tmp_path / "reg.jsonl", **KW)
    assert GI.discontinuity_report(recs)["trials"] == []               # the physical replay sees no discontinuity
    assert st == "INVALID" and any("PATHS_DISAGREE" in p and "review F4" in p for p in probs), (st, probs)


# ------------------------------------------------------------------------------------------------------------- F5
def test_F5_combined_cli_prints_the_gate_statement_and_the_review_flag(monkeypatch, capsys):
    full = {"label": "L", "combined_status": "REPORTED", "comparison": {}, "rerun_status": None,
            "rerun_reattempt_statement": None, "unresolved": [], "final": False, "flagged_for_review": True,
            "review_flags": ["1 record(s) with a cube-state discontinuity"], "rerun_statement": "R10 statement",
            "g6_gate_statement": RCL.REPORT_WORDING["gate_status"]}
    monkeypatch.setattr(GC, "combined_verdict", lambda *a, **k: full)
    GC.main(["--out", "o", "--trials", "t.json"])
    printed = json.loads(capsys.readouterr().out)
    assert printed.get("g6_gate_statement") == RCL.REPORT_WORDING["gate_status"]
    assert printed.get("flagged_for_review") is True
    assert printed.get("review_flags") == full["review_flags"] and printed.get("rerun_statement") == "R10 statement"


# ------------------------------------------------------------------------------------------------------------- D3
def test_D3_gate_statement_in_the_rerun_comparison_and_the_abandonment_report(p204):
    c = p204
    r1 = _rerun(c, "r1")
    assert RR.compare_runs(c["o"], r1, c["doc"], c["d"], attempt_registry=c["reg"], **KW)["g6_gate_statement"] == \
        RCL.REPORT_WORDING["gate_status"]
    doc_r = {"mode": "scored", "trials": [{"tid": "t0", "draw_rule": {"kind": X.STAGE_R}}]}
    v0 = {"combined_status": "REPORTED", "primary": {"aggregate": {"per_stage": {X.STAGE_S: {"k_success": 0}}},
                                                     "run_attempts": {"ordinal": 1}}}
    assert X.futility_abandonment(doc_r, v0)["g6_gate_statement"] == RCL.REPORT_WORDING["gate_status"]
