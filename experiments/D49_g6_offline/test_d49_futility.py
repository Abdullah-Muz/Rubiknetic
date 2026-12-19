"""D49 decision G-29 (DECIDED, P-202, 2026-12-19): futility rule for stage R. Stage R runs only if stage S has at
least one pass; the runner refuses a stage-R start otherwise, and an abandoned stage R is reported with its trials as
never-started failures (G-27), so the rule cannot raise any rate. FAKE executor only (replays committed D10 records);
no simulation, compile or rendering; does not read any pilot_r2 file. UNSCORED."""
from __future__ import annotations

import copy
import json
import os

import pytest

import g6_combined as GC
import g6_exec as X
import g6_fake_executor as F

ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
TWO = {"s28145": 28145, "s28147": 28147}            # s28145 replays a passing tour, s28147 a SAFE_STOP
SHA = "a" * 64


def _doc(kinds, mode="scored"):
    """A synthetic list; it names its block and stage-S list (review F3 tie fields)."""
    return {"mode": mode, "block": "B1", "stage_s_registered_list_sha256": SHA,
            "trials": [{"tid": f"t{i}", "draw_rule": {"kind": k}} for i, k in enumerate(kinds)]}


def _sv(status="REPORTED", k=1, stages=(X.STAGE_S,), sha=SHA, ordinal=1, final=True):
    """A synthetic stage-S combined verdict (only the fields the futility rule reads); final by default (review F3)."""
    return {"combined_status": status, "final": final, "unresolved": [] if final else [X.UNRESOLVED_R10],
            "rerun_status": "REPRODUCED" if final else None,
            "primary": {"block": "B1", "aggregate": {"status": status,
                                                     "per_stage": {s: {"k_success": k, "status": status} for s in stages}},
                        "run_attempts": {"registered_list_sha256": sha, "ordinal": ordinal}}}


def test_rule_constants_are_the_decided_values():
    assert X.FUTILITY_RULE == "stage_r_needs_stage_s_pass" and X.FUTILITY_MIN_STAGE_S_PASSES == 1
    assert (X.STAGE_S, X.STAGE_R) == ("random_moves", "uniform_state")
    assert X.FUTILITY_MODES == ("scored",)


def test_stage_s_list_is_never_held_back():
    assert X.futility_problems(_doc(["random_moves"] * 3), None) == []


@pytest.mark.parametrize("verdict, needle", [
    (None, "no stage-S combined verdict"),
    (_sv(k=0), "0 pass"),
    (_sv(status="INCOMPLETE"), "INCOMPLETE"),
    (_sv(status="INVALID", k=2), "INVALID"),
    (_sv(status="RERUN_REQUIRED", k=2), "RERUN_REQUIRED"),
    (_sv(stages=(X.STAGE_S, X.STAGE_R)), "only stage S"),
    (_sv(stages=("inverse_of_g4_draw",)), "only stage S"),
    (_sv(ordinal=2), "attempt 1"),
    (_sv(sha="b" * 64), "not a pinned registered list"),
    (_sv(final=False), "not final"),                   # review F3
    (_sv(final=False), "not REPRODUCED"),
])
def test_stage_r_start_refused_without_a_stage_s_pass(verdict, needle):
    probs = X.futility_problems(_doc(["uniform_state"] * 2), verdict, pinned_sha256=SHA)
    assert probs and all("G-29" in p for p in probs) and any(needle in p for p in probs), probs


def test_stage_r_start_allowed_after_a_stage_s_pass():
    assert X.futility_problems(_doc(["uniform_state"] * 2), _sv(k=1), pinned_sha256=SHA) == []
    assert X.futility_problems(_doc(["uniform_state"]), _sv(k=3), pinned_sha256=(SHA, "c" * 64)) == []


def test_scored_stage_r_needs_a_pinned_stage_s_list_by_default():
    """Nothing is frozen today (REGISTERED_LIST_SHA256 empty), so a scored stage-R start is refused on the pin too."""
    probs = X.futility_problems(_doc(["uniform_state"]), _sv(k=1))
    assert any("not a pinned registered list" in p for p in probs)


def test_mixed_stage_list_is_refused():
    probs = X.futility_problems(_doc(["random_moves", "uniform_state"]), _sv(k=1), pinned_sha256=SHA)
    assert any("own list" in p for p in probs)


def test_preparation_lists_are_outside_the_rule():
    """Scope (PROPOSAL, stated in the docs): the rule governs the registered block; smoke (preparation) lists are not
    stages of it."""
    assert X.futility_problems(_doc(["uniform_state"], mode="smoke"), None) == []


def test_abandoned_stage_r_counts_every_trial_as_a_never_started_failure():
    doc = _doc(["uniform_state"] * 3)
    rep = X.futility_abandonment(doc, _sv(k=0))
    agg = rep["aggregate"]
    assert rep["rule"] == X.FUTILITY_RULE and "G-29" in rep["statement"]
    assert agg["status"] == "REPORTED" and agg["k_success"] == 0 and agg["n_started"] == 3
    assert agg["never_started"] == ["t0", "t1", "t2"] and agg["run_ended"] is True
    assert "G-29" in agg["run_end_reason"] and agg["solve_success"]["point"] == 0.0
    with pytest.raises(ValueError):                    # stage S had a pass: stage R is not abandoned
        X.futility_abandonment(doc, _sv(k=1), pinned_sha256=SHA)


# ------------------------------------------------------------------------------------------ through the runner
def _start(out, doc2, info, reg, **kw):
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=kw.pop("executor"), code=CODE,
                     log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
                     find_workers=lambda o: [], load_retry_sleep_s=0.0, attempt_registry=reg, **kw)


@pytest.fixture
def stage_s_run(tmp_path):
    """A finished two-trial fake run (one PASS) and its combined verdict, playing the part of stage S."""
    d = tmp_path / "plans"
    doc, src = F.d10_fixture_trials(d, TWO, 500000)
    doc2, info = X.load_g6_trials(doc, base=d)
    out = tmp_path / "stage_s"
    assert _start(out, doc2, info, tmp_path / "att_s.jsonl", executor=F.FakeExecutor(src)) == 2
    v = GC.combined_verdict(out, doc, d, code=CODE, git=lambda *a: "", attempt_registry=tmp_path / "att_s.jsonl")
    assert v["combined_status"] == "REPORTED" and v["primary"]["aggregate"]["k_success"] == 1
    return d, doc, src, v


def _as_stage_r(doc, d, stage_s_sha=None):
    doc2, info = X.load_g6_trials(copy.deepcopy(doc), base=d)
    doc2 = copy.deepcopy(doc2)
    for t in doc2["trials"]:
        t["draw_rule"] = {**t["draw_rule"], "kind": X.STAGE_R}
    if stage_s_sha is not None:                       # review F3: the stage-R list names its block and stage-S list
        doc2["block"], doc2["stage_s_registered_list_sha256"] = "B1", stage_s_sha
    return doc2, info


def _final(v, block="B1"):
    """The stage-S combined verdict once final (its R10 re-run REPRODUCED and nothing unresolved; review F3). Today no
    verdict can be final (G6_FROZEN = False), so the runner path is exercised with this stand-in."""
    return {**v, "final": True, "unresolved": [], "rerun_status": "REPRODUCED",
            "primary": {**v["primary"], "block": block}}


def test_runner_refuses_stage_r_without_stage_s_pass_and_starts_after_one(stage_s_run, tmp_path, monkeypatch):
    d, doc, src, v = stage_s_run
    monkeypatch.setattr(X, "FUTILITY_MODES", ("smoke", "scored"))     # exercise the full path on a smoke list
    monkeypatch.setattr(X, "STAGE_S", "inverse_of_g4_draw")           # the D10 fixture's stage plays stage S
    doc2, info = _as_stage_r(doc, d, v["primary"]["run_attempts"]["registered_list_sha256"])
    out = tmp_path / "stage_r"
    with pytest.raises(X.Refusal, match="G-29"):
        _start(out, doc2, info, tmp_path / "att_r.jsonl", executor=F.FakeExecutor(src))
    assert not out.exists() and not (tmp_path / "att_r.jsonl").exists()     # refused before anything is written
    zero = copy.deepcopy(_final(v))
    for st in zero["primary"]["aggregate"]["per_stage"].values():
        st["k_success"] = 0
    with pytest.raises(X.Refusal, match="0 pass"):
        _start(out, doc2, info, tmp_path / "att_r.jsonl", executor=F.FakeExecutor(src), stage_s_verdict=zero)
    with pytest.raises(X.Refusal, match="not final"):                        # review F3: R10 still unresolved
        _start(out, doc2, info, tmp_path / "att_r.jsonl", executor=F.FakeExecutor(src), stage_s_verdict=v)
    with pytest.raises(X.Refusal, match="of block 'B2'"):                    # review F3: another block's stage S
        _start(out, doc2, info, tmp_path / "att_r.jsonl", executor=F.FakeExecutor(src),
               stage_s_verdict=_final(v, "B2"))
    assert not out.exists()
    assert _start(out, doc2, info, tmp_path / "att_r.jsonl", executor=F.FakeExecutor(src),
                  stage_s_verdict=_final(v)) == 2
    man = json.loads((out / "MANIFEST.json").read_text())
    assert {t["draw_rule"]["kind"] for t in man["trials"]} == {X.STAGE_R}
    assert man["g29_admission"]["final"] is True and man["g29_admission"]["block"] == "B1"
    # review F3: the verdict re-checks G-29 from the recorded admission
    rv = X.run_verdict(out, doc2, d, code=CODE, git=lambda *a: "", attempt_registry=tmp_path / "att_r.jsonl")
    # (this synthetic folder is INVALID for another reason: its draw-rule kind was rewritten after compiling, so the
    # records' g6 blocks still name the old kind; only the G-29 part is checked here)
    assert rv["g29_recheck"] == [] and not any("G-29" in p for p in rv["integrity_problems"])
    os.chmod(out / "MANIFEST.json", 0o644)
    man["g29_admission"]["final"] = False                 # an admission that would not pass: the verdict voids the run
    (out / "MANIFEST.json").write_text(json.dumps(man))
    rv = X.run_verdict(out, doc2, d, code=CODE, git=lambda *a: "", attempt_registry=tmp_path / "att_r.jsonl")
    assert rv["integrity_status"] == "INVALID" and any("re-checked at verdict time" in p
                                                       for p in rv["integrity_problems"])


def test_scored_stage_r_refusal_names_the_futility_rule(stage_s_run, tmp_path):
    d, doc, src, _v = stage_s_run
    doc2, info = _as_stage_r(doc, d)
    doc2["mode"] = "scored"
    with pytest.raises(X.Refusal) as e:
        _start(tmp_path / "r", doc2, info, tmp_path / "att.jsonl", executor=F.FakeExecutor(src))
    assert "G-29" in str(e.value) and "G6_FROZEN" in str(e.value)


def test_p204_a_preparation_list_is_not_blocked_and_a_scored_list_is(stage_s_run, tmp_path):
    """P-204 (4)(a), 2026-12-19: the G-29 futility rule applies to scored lists only, so a preparation (smoke) list may
    measure stage R without any stage-S pass; the same list registered as scored is refused under G-29."""
    assert X.FUTILITY_MODES == ("scored",)
    d, doc, src, _v = stage_s_run
    doc2, info = _as_stage_r(doc, d)
    assert doc2["mode"] == "smoke" and {t["draw_rule"]["kind"] for t in doc2["trials"]} == {X.STAGE_R}
    assert X.futility_problems(doc2, None) == []
    out = tmp_path / "prep_r"
    assert _start(out, doc2, info, tmp_path / "att_p.jsonl", executor=F.FakeExecutor(src)) == 2   # no stage-S verdict
    scored = copy.deepcopy(doc2)
    scored["mode"] = "scored"
    probs = X.futility_problems(scored, None)
    assert probs and all("G-29" in p for p in probs) and any("no stage-S combined verdict" in p for p in probs)
    with pytest.raises(X.Refusal, match="G-29"):
        _start(tmp_path / "scored_r", scored, info, tmp_path / "att_s2.jsonl", executor=F.FakeExecutor(src))
    assert not (tmp_path / "scored_r").exists()
