"""Independent review of g6_go.py (2ef2ce41): attack tests, not part of the suite. MuJoCo blocked, FAKE executor, no process is crashed.
A strict expected failure states the behaviour asked for; the other tests record what the code does. See REVIEW_V31_CODE.md."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_go_rule as RULE  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_rerun as RR  # noqa: E402
import test_d49_go as TG  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_go import prep  # noqa: E402,F401
from test_d49_interruptions import case, fixture_list  # noqa: E402,F401

LONG = {"kind": "uniform_state"}


def open_(what):
    return pytest.mark.xfail(strict=True, reason=f"REVIEW_V31_CODE go review, finding {what}")


def scored(sha, rule=LONG):
    return {"mode": "scored", "config": {"interruption_rule": "v3.1", "go_result_sha256": sha}, "trials": [{"draw_rule": rule}]}


def decided(prep):
    a, b, c = TG.good(prep)
    prep.run_list(a), prep.run_list(b)
    r = prep.go()
    return r, GO.write(r, prep.reg, "now")[1], c if c is not None else ({0, 1, 2} - {a, b}).pop()


@open_("W1")
def test_W1_a_second_set_in_a_new_registry_after_a_stop(prep, monkeypatch):
    a, b, _ = TG.good(prep)
    prep.run_list(a), prep.run_list(b)
    with monkeypatch.context() as m:
        m.setattr(RULE, "MIN_OPS", 10 ** 6)
        r = prep.go()
    assert r["decision"] == "stop"
    GO.write(r, prep.reg, "now")
    (prep.tmp / "second").mkdir()
    prep.reg = prep.tmp / "second/reg.jsonl"
    prep.docs.clear()
    prep.run_list(a, "again_a"), prep.run_list(b, "again_b")
    r = prep.go()
    sha = GO.write(r, prep.reg, "now")[1]
    assert r["decision"] == "go"
    assert X.go_start_problems(scored(sha), prep.reg, {"base": str(prep.tmp)})      # not the registry of record


@open_("W2")
def test_W2_solves_ended_by_signal_15_are_not_replaced_for_free(prep):
    a, b, _ = TG.good(prep)
    prep.signal = 15
    c = ({0, 1, 2} - {a, b}).pop()
    prep.boom = {prep.tids[c]: [prep.error(T.BrokenProcessPool("gone"))]}
    prep.run_list(c)
    prep.signal = None
    prep.run_list(a), prep.run_list(b)
    r = prep.go()
    assert r["solves_without_record"] == 1 and r["crashes"]["unproven"] == 1
    assert r["failures"] >= 1


@open_("W3")
def test_W3_after_a_stop_long_scrambles_cannot_be_registered_as_short(prep, monkeypatch):
    a, b, _ = TG.good(prep)
    prep.run_list(a), prep.run_list(b)
    monkeypatch.setattr(RULE, "MIN_OPS", 10 ** 6)
    sha = GO.write(prep.go(), prep.reg, "now")[1]
    assert GO.start_problems(scored(sha, {"kind": "random_moves", "length": 25}), prep.reg)


@open_("W4")
def test_W4_the_result_names_the_code_and_settings_of_the_solves(prep):
    r, _sha, _c = decided(prep)
    text = json.dumps({k: v for k, v in r.items() if k not in ("solves", "repeats_not_counted")})
    assert "commit" in text and "g6_exec.py" in text


@open_("W4")
def test_W4_solves_with_another_hold_are_refused(prep):
    a, b, _ = TG.good(prep)
    full = prep.doc
    other = "straddle"
    assert X.RN.DECLARED_HOLD != other
    t = full["trials"][a]
    old, t["hold"] = t["hold"], other
    try:
        prep.run_list(a), prep.run_list(b)
        with pytest.raises(GO.Refused):
            prep.go()
    finally:
        t["hold"] = old


@open_("W5")
def test_W5_failed_preparation_solves_after_the_go_are_seen_at_the_start(prep):
    _r, sha, c = decided(prep)
    prep.boom = {prep.tids[c]: [prep.error(MemoryError("ours"))]}
    prep.run_list(c)
    assert GO.start_problems(scored(sha), prep.reg)


# ---- honest sets ---------------------------------------------------------------------------------------------------------
def test_V1_FACT_any_change_of_the_code_during_preparation_ends_the_decision(prep):
    """The first list ran on the code before a repair, the second after it. Neither may be left out: no decision is ever possible."""
    a, b, _ = TG.good(prep)
    prep.run_list(a), prep.run_list(b)
    changed = {next(iter(T.CODE)): "1" * 64}
    with pytest.raises(GO.Refused, match="INVALID"):
        GO.evaluate(list(prep.docs.values()), prep.reg, prep.d, code=changed, git=lambda *x: "")


@open_("V2")
def test_V2_killed_between_the_result_file_and_the_registry_line(prep, monkeypatch):
    a, b, _ = TG.good(prep)
    prep.run_list(a), prep.run_list(b)
    r = prep.go()
    with monkeypatch.context() as m:
        m.setattr(GI, "_append_registry", lambda *x: (_ for _ in ()).throw(T.Gone()))
        with pytest.raises(T.Gone):
            GO.write(r, prep.reg, "now")
    GO.write(prep.go(), prep.reg, "now")


def test_V3_an_honest_set_with_an_outside_crash_and_a_restart_gets_its_decision(prep):
    a, b, _ = TG.good(prep)
    prep.boom = {prep.tids[a]: [prep.outside()]}
    prep.run_list(a), prep.run_list(b)
    r = prep.go()
    assert r["decision"] == "go" and r["crashes"]["outside"] == 1


# ---- the re-run and G-24 (iv) ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("rule", ["rerun_required", "next_in_stage_ranking"])
@pytest.mark.parametrize("where", ["original", "re-run"])
def test_R_FACT_a_crash_of_the_selected_solve(case, monkeypatch, rule, where):
    """Crash of our own in the original (rule b helps) or in the re-run itself (neither rule helps)."""
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
    sel = RR.select_subset(case.doc)["tids"][0]
    if where == "original":
        case.boom = {sel: [case.error(MemoryError("ours"))]}
        with pytest.raises(X.Interrupted):
            case.run()
    case.run()
    aid = GI.read_registry(case.reg)[0]["attempt_id"]
    if where == "original":
        GI.declare_stop(case.reg, case.out, aid, "abandoned", "now")
    kw = dict(executor=F.FakeExecutor(case.src), base=case.d, env=T.ENV, head="c", k=1, code=T.CODE, log=lambda s: None, in_process=True,
              check_git=False, mem_available=lambda: 10.0, find_workers=lambda o: [], job=case.job, attempt_registry=case.reg,
              sleep=lambda s: case.t.__setitem__(0, case.t[0] + s), clock=lambda: case.t[0])
    rr = case.tmp / "rr"
    if where == "re-run":
        case.boom = {sel: [case.error(MemoryError("ours"))]}
        with pytest.raises(X.Interrupted):
            RR.run_rerun(case.out, case.doc, rr, **kw)
    elif rule == "rerun_required":
        try:
            RR.run_rerun(case.out, case.doc, rr, **kw)
        except (X.Refusal, ValueError):
            pass
    else:
        RR.run_rerun(case.out, case.doc, rr, **kw)
    v = case.verdict(rerun_out=rr)
    ok = v["rerun_status"] == "REPRODUCED"
    assert ok is (where == "original" and rule == "next_in_stage_ranking"), (v["rerun_status"], v["combined_status"])
    assert ok is not any("R10" in u for u in v["unresolved"])
    print(where, rule, v["rerun_status"], v["combined_status"])
