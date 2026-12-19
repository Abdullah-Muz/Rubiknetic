"""Probes for REVIEW_P202_P204_INDEPENDENT.md (independent review of the P-202 (3) / P-204 (4) G6 judging changes,
branch g6-offline-tools at 7089363). UNSCORED; fake executor only; no simulation, compile or rendering; no pilot_r2
file read; nothing outside pytest's tmp_path is written.

Each probe asserts the behaviour the decisions (P-202 (3), P-204 (4)) and the G6 documents promise, and is marked
``xfail(strict=True)`` with its finding id while the code does not behave that way. A probe that starts to pass
(XPASS) fails the suite, so a fix must remove the marker.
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
    assert _run(o, d, doc, F.FakeExecutor(src)) == 2
    return {"d": d, "doc": doc, "src": src, "o": o, "reg": tmp_path / "r10_attempts.jsonl", "tmp": tmp_path}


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
    G-24 (iii), P-202, the run is INVALID)."""
    r1 = _rerun(c, "r1", F.NondeterministicFakeExecutor(c["src"]))
    c1 = RR.compare_runs(c["o"], r1, c["doc"], c["d"], attempt_registry=c["reg"], **KW)
    assert c1["status"] == "NOT_REPRODUCED" and any(t["diffs"] for t in c1["trials"].values()), c1["mismatches"]
    assert _cmb(c, r1)["combined_status"] == "INVALID"
    return r1


def _writable(folder: Path):
    for p in [folder, *folder.rglob("*")]:
        os.chmod(p, 0o755 if p.is_dir() else 0o644)


# ------------------------------------------------------------------------------------------------------------- F1
@pytest.mark.xfail(strict=True, reason="F1 (High): a genuine R10 mismatch hidden by renaming the trial directory "
                                       "(one 'foreign directory' problem) and emptying the unchained ledger is "
                                       "accepted as stray_or_partial_file; the selected trial began but is never "
                                       "compared, and the run ends REPORTED instead of INVALID")
def test_F1a_mismatch_hidden_in_a_foreign_directory_is_not_a_procedural_cause(p204):
    c = p204
    r1 = _first_with_real_mismatch(c)
    exp, _tid = tuple(RR.select_subset(c["doc"])["keys"][0])
    _writable(r1)
    (r1 / exp).rename(r1 / f"{exp}.old")              # the differing record and arrays, kept, under another name
    (r1 / R4.LEDGER).write_text("")                    # LEDGER.txt carries no hash chain: its line goes unnoticed
    assert GI.begun_lines(r1)                          # the BEGUN line of the selected trial is still there
    with pytest.raises(X.Refusal):
        _reattempt(c, r1, c["tmp"] / "r2", ["stray_or_partial_file"])
    assert _cmb(c, c["tmp"] / "r2")["combined_status"] == "INVALID"


@pytest.mark.xfail(strict=True, reason="F1 (High): deleting the whole first re-run folder after a genuine mismatch "
                                       "makes it look like host_interruption_before_first_record (only 'no manifest' "
                                       "is reported, trial_activity of a missing folder is empty); the re-attempt is "
                                       "allowed and the run ends REPORTED instead of INVALID")
def test_F1b_deleted_first_rerun_folder_is_not_a_host_interruption(p204):
    c = p204
    r1 = _first_with_real_mismatch(c)
    _writable(r1)
    shutil.rmtree(r1)
    with pytest.raises(X.Refusal):
        _reattempt(c, r1, c["tmp"] / "r2", ["host_interruption_before_first_record"])
    assert _cmb(c, c["tmp"] / "r2")["combined_status"] == "INVALID"


@pytest.mark.xfail(strict=True, reason="F1 (High): a first re-run in which the selected trial BEGAN (BEGUN line) "
                                       "and left no record is not 'no selected trial lacked a record' (draft v1 "
                                       "§7.6), yet a stray file makes the re-attempt allowed")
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
    assert probs, "a begun selected trial without a record must block the re-attempt"


# ------------------------------------------------------------------------------------------------------------- F2
def _rewrite_registry_without(path: Path, folder: Path):
    """Drops the line declaring ``folder`` and recomputes the self-contained hash chain (anyone can)."""
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    keep = [x for x in lines if Path(x["folder"]).resolve() != folder.resolve()]
    out = b""
    for i, x in enumerate(keep, 1):
        x = {**x, "seq": i, "prev_attempt_sha256": hashlib.sha256(out).hexdigest()}
        out += (json.dumps(x, sort_keys=True) + "\n").encode("utf-8")
    path.write_bytes(out)


@pytest.mark.xfail(strict=True, reason="F2 (Medium): the attempt registry's hash chain has no external anchor; "
                                       "dropping the failed first re-run's line and recomputing the chain turns a "
                                       "best-of second re-run into 'attempt 1 of 1' and the run REPORTED (G-30, "
                                       "G-24 (iii))")
def test_F2_rewritten_registry_cannot_turn_a_second_rerun_into_the_first(p204):
    c = p204
    r1 = _first_with_real_mismatch(c)
    r2 = _rerun(c, "r2")                              # a plain second re-run (smoke: started with a warning)
    _rewrite_registry_without(c["reg"], r1)
    probs = []
    GI.read_registry(c["reg"], probs)
    assert probs == []                                 # the rewritten chain verifies
    assert _cmb(c, r2)["combined_status"] == "INVALID"


# ------------------------------------------------------------------------------------------------------------- F3
SHA = "a" * 64


@pytest.mark.xfail(strict=True, reason="F3 (Medium): G-29 admits a scored stage-R start on a stage-S combined "
                                       "verdict that is REPORTED but not final (its R10 re-run is still unresolved, "
                                       "so stage S can still become INVALID under G-24 (iii))")
def test_F3_stage_r_needs_a_final_stage_s_verdict():
    doc_r = {"mode": "scored", "trials": [{"tid": f"t{i}", "draw_rule": {"kind": X.STAGE_R}} for i in range(2)]}
    v = {"combined_status": "REPORTED", "final": False, "unresolved": [X.UNRESOLVED_R10], "rerun_status": None,
         "primary": {"aggregate": {"status": "REPORTED",
                                   "per_stage": {X.STAGE_S: {"k_success": 1, "status": "REPORTED"}}},
                     "run_attempts": {"registered_list_sha256": SHA, "ordinal": 1}}}
    assert X.futility_problems(doc_r, v, pinned_sha256=SHA), "an unfinished stage-S verdict must not admit stage R"


# ------------------------------------------------------------------------------------------------------------- F4
@pytest.mark.xfail(strict=True, reason="F4 (Low): a fault in the recolouring's geometric path (cube_logic replay "
                                       "of the same observed moves matches final_observed_state) is labelled "
                                       "STATE_DISCONTINUITY, a physical event: no INVALID (P-204 (4)(c)) and no "
                                       "review flag")
def test_F4_geometric_path_fault_is_not_a_physical_discontinuity(tmp_path, monkeypatch):
    d = tmp_path / "p"
    doc, src = F.d10_fixture_trials(d, TWO, 500000)
    o = tmp_path / "o"
    assert _run(o, d, doc, F.FakeExecutor(src), attempt_registry=tmp_path / "reg.jsonl") == 2
    monkeypatch.setattr(RCL, "geometric_to_cubie", lambda g: SOLVED)   # a broken geometric path
    st, probs, _m, recs = GI.integrity(o, registered=doc, plan_root=d, attempt_registry=tmp_path / "reg.jsonl", **KW)
    assert GI.discontinuity_report(recs)["trials"] == []               # the physical replay sees no discontinuity
    assert st == "INVALID" and any("PATHS_DISAGREE" in p for p in probs), (st, probs)


# ------------------------------------------------------------------------------------------------------------- F5
@pytest.mark.xfail(strict=True, reason="F5 (Low): the combined-verdict command line prints neither the G-31 gate "
                                       "statement nor the G-28 (c) review flag, although every verdict must state "
                                       "the first and the flag must start an RCA")
def test_F5_combined_cli_prints_the_gate_statement_and_the_review_flag(monkeypatch, capsys):
    full = {"label": "L", "combined_status": "REPORTED", "comparison": {}, "rerun_status": None,
            "rerun_reattempt_statement": None, "unresolved": [], "final": False, "flagged_for_review": True,
            "review_flags": ["1 record(s) with a cube-state discontinuity"],
            "g6_gate_statement": RCL.REPORT_WORDING["gate_status"]}
    monkeypatch.setattr(GC, "combined_verdict", lambda *a, **k: full)
    GC.main(["--out", "o", "--trials", "t.json"])
    printed = json.loads(capsys.readouterr().out)
    assert printed.get("g6_gate_statement") == RCL.REPORT_WORDING["gate_status"]
    assert printed.get("flagged_for_review") is True
