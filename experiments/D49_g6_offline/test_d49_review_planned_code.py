"""Independent review of the planned code (5defc433..403f4cfe): the reviewer's attack tests. MuJoCo blocked, FAKE executor, no process is crashed or
killed. A strict expected failure states the behaviour asked for; FACT tests record what the code does. See REVIEW_PLANNED_CODE_2026-12-24.md."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import runpy  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_interruptions as IN  # noqa: E402
import g6_pose_rescore as PR  # noqa: E402
import g6_rerun as RR  # noqa: E402
import g6_verdict as V  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_interruptions import case, fixture_list  # noqa: E402,F401
from test_d49_planned_code import six, stage_r, stops  # noqa: E402,F401

D53 = Path(GO.HERE).parent / "D53_g6_s1_tools"


def open_(what):
    return pytest.mark.xfail(strict=True, reason=f"REVIEW_PLANNED_CODE_2026-12-24 finding {what}")


# ---- 1. the counts ---------------------------------------------------------------------------------------------------------
def test_F1_the_verdict_command_line_still_works(case, monkeypatch, capsys):
    """New functions stand below ``if __name__ == "__main__"``: run as a program, g6_exec.py does not know them yet."""
    case.run()
    lst = case.tmp / "list.json"
    lst.write_text(json.dumps(case.doc), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["g6_exec.py", "verdict", "--out", str(case.out), "--trials", str(lst), "--base", str(case.d),
                                      "--attempt-registry", str(case.reg)])
    with pytest.raises(SystemExit):                             # any verdict will do; today: NameError
        runpy.run_path(X.__file__, run_name="__main__")


def test_FACT_k1_never_exceeds_k_and_every_kind_of_solve_is_counted_once(case):
    a, b, c = case.tids
    case.boom = {a: [case.outside(1), case.outside(2)], b: [case.outside(3)]}       # a: failed for good; b: restarted once; c: untouched
    for _ in range(3):
        with pytest.raises(X.Interrupted):
            case.run()
    case.run()
    v = case.verdict()
    assert v["combined_status"] == "REPORTED", v["comparison"]
    (p,), (q,) = v["primary"]["aggregate"]["per_stage"].values(), v["rescore"]["per_stage"].values()
    f, o = p["first_attempt"], p["over_started"]
    passed = T.passed(v)
    assert f["k1"] <= p["k_success"] == len(passed) and f["tids"] == [t for t in passed if t == c] and b not in f["tids"] and a not in passed
    assert (o["started"], o["not_started"]) == (3, 0) and q["started"] == 3 and q["k1_in_scope"] == f["k1"]
    assert {t: x["attempts"] for t, x in v["primary"]["trials"].items()} == {a: 2, b: 2, c: 1}


# ---- 2. the stop of stage R ----------------------------------------------------------------------------------------------------
def test_FACT_it_is_the_first_ten_of_the_list_and_exactly_ten(tmp_path, monkeypatch):
    doc = {"mode": "scored", "trials": [{"exp": "R", "tid": f"t{i:02d}"} for i in range(30)]}
    passing: set = set()
    monkeypatch.setattr(PR, "run_failures", lambda out, d: {})
    monkeypatch.setattr(V, "evaluate_solve", lambda rec, t: {"pass": t["tid"] in passing, "failures": []})
    monkeypatch.setattr(X, "startable", lambda ts, *a: list(ts))
    (tmp_path / "R").mkdir()

    def ask(n, ok=()):
        passing.clear(), passing.update(ok)
        for i in range(n):
            (tmp_path / "R" / f"t{i:02d}.json").write_text("{}")
        return X.first_ten_failed(tmp_path, doc, tmp_path / "reg")
    assert ask(9) is None and ask(10) == [f"t{i:02d}" for i in range(10)]
    assert ask(10, {"t09"}) is None and ask(10, {"t00"}) is None and ask(12, {"t10"}) is not None


def edit(c, t, **kw):
    f = c.out / t["exp"] / f"{t['tid']}.json"
    old = f.read_bytes()
    f.chmod(0o644)
    f.write_text(json.dumps({**json.loads(old), **kw}))
    return f, old


def test_FACT_an_edited_record_cannot_cause_or_avoid_the_stop_for_good(stage_r):
    """A pass edited into a failure stops the run; put right afterwards, the verdict finds the false stop."""
    c = stage_r
    c.doc["trials"] = [*c.bad[:2], c.ok[0], c.bad[2], c.bad[3], c.ok[1]]
    with pytest.raises(X.Interrupted):
        c.run(stop_after=3)
    f, old = edit(c, c.ok[0], safe_stop={"op": 1, "reason": "edited"})
    try:
        c.run()
    except (X.Refusal, X.StageRStopped) as e:
        said = str(e)
    assert "refusing resume" in said and stops(c) == []         # the changed record is found before anything is stopped
    f.write_bytes(old)
    c.run()
    assert c.verdict()["combined_status"] == "REPORTED"


@pytest.mark.xfail(strict=True, raises=SystemExit, reason="the FACT recorded here was the defect (F5): the command no longer offers this reason")
def test_FACT_the_stop_can_be_recorded_by_hand_and_then_voids_an_honest_run(stage_r):
    """Draft §5.3: "nobody can state it by hand". g6_rerun.py stop offers the reason, before any check."""
    c = stage_r
    c.doc["trials"] = [c.ok[0], *c.bad[:3], c.ok[1], c.bad[3]]
    with pytest.raises(X.Interrupted):
        c.run(stop_after=1)
    RR.main(["stop", "--out", str(c.out), "--attempt-registry", str(c.reg), "--reason", X.STAGE_R_STOP])
    assert stops(c) == [X.STAGE_R_STOP]
    assert c.verdict()["combined_status"] == "INVALID"
    with pytest.raises(X.Refusal, match="never resumes"):
        c.run()


@pytest.mark.parametrize("rule,final", [("rerun_required", False), ("next_in_stage_ranking", True)])
def test_FACT_the_rerun_after_a_stop_needs_rule_b(stage_r, monkeypatch, rule, final):
    c = stage_r
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", rule)
    order = [*c.bad[:3], *c.ok, c.bad[3]]
    ranked = sorted(order, key=lambda t: RR.rank_key(RR.RERUN_SEED, t))
    if ranked[0] in order[:3]:                                  # let the re-run's first choice be a solve that will never run
        ran = [t for t in c.bad if t is not ranked[0]]
        order = [*ran[:3], *[t for t in order if t not in ran[:3]]]
    c.doc["trials"] = order
    with pytest.raises(X.StageRStopped):
        c.run()
    assert RR.select_subset(c.doc)["tids"][0] not in {t["tid"] for t in order[:3]}
    kw = dict(executor=F.FakeExecutor(c.src), base=c.d, env=T.ENV, head="c", k=1, code=T.CODE, log=lambda s: None, in_process=True, check_git=False,
              mem_available=lambda: 10.0, find_workers=lambda o: [], job=c.job, attempt_registry=c.reg,
              sleep=lambda s: c.t.__setitem__(0, c.t[0] + s), clock=lambda: c.t[0])
    try:
        RR.run_rerun(c.out, c.doc, c.tmp / "rr", **kw)
    except X.Refusal as e:
        print("re-run refused:", e)
    v = c.verdict(rerun_out=c.tmp / "rr")
    print(rule, v["combined_status"], v["rerun_status"])
    assert (v["rerun_status"] == "REPRODUCED") is final and (X.UNRESOLVED_R10 not in v["unresolved"]) is final
    assert v["stage_r_stop"]["stopped"]


def test_FACT_a_list_that_mixes_stages_or_holds_ten_is_treated_so():
    t = lambda k: {"draw_rule": {"kind": k}}  # noqa: E731
    d = {"mode": "scored", "config": {"interruption_rule": "v3.1"}}
    assert X.stage_r_stop_applies({**d, "trials": [t(X.STAGE_S)] * 10 + [t(X.STAGE_R)]})      # the first ten would be short solves
    assert not X.stage_r_stop_applies({**d, "trials": [t(X.STAGE_R)] * 10})                    # three lists of ten: no stop at all


# ---- 3. pinned files, seeds -------------------------------------------------------------------------------------------------------
def test_FACT_the_five_switches_of_the_freeze_are_no_change_of_the_code():
    import re
    now = GO.code_now()
    for f, names in GO.SWITCHES.items():
        rel = f"experiments/D49_g6_offline/{f}"
        text = (GI.REPO / rel).read_text(encoding="utf-8")
        for n in names:
            text, k = re.subn(rf"^({n}\b[^=\n]*=)[^#\n]*", r"\1 ('x',)  ", text, count=1, flags=re.M)
            assert k == 1
        assert GO.comparable(rel, text) == now[rel]


@open_("F2")
def test_F2_the_preparation_lists_of_the_draft_can_be_built_with_the_seed_rows_as_they_are():
    """Draft v3.1 §4.1: seeds 52000-52003 and 52100-52102. PLANNED says the status of the seeds is done."""
    sys.path.insert(0, str(D53))
    import s1_trial_list as L
    assert L.registry_problems([52000, 52001, 52002, 52003]) == [] and L.registry_problems([52100, 52101, 52102]) == []


# ---- 4. PLANNED ----------------------------------------------------------------------------------------------------------------
def test_FACT_four_items_are_open_and_the_first_list_is_refused(case):
    assert sum(not v for v in GO.PLANNED.values()) == 4
    with pytest.raises(GO.Refused, match="planned changes of the code are missing"):
        GO.announce(case.reg, case.doc, "now")


@open_("F3")
def test_F3_the_pinned_launcher_already_holds_the_two_long_plans():
    text = (Path(GO.HERE) / "s1_compile.sh").read_text(encoding="utf-8")
    assert "880020" in text and "880021" in text


# ---- 5. a time limit that ends the solve ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("what,facts", [("memory is short at that moment", {"free_log_gb": [4.0, 0.9], "paused_s": 0.0}),
                                        ("paused six hours in all, long before", {"free_log_gb": [9.0, 9.0], "paused_s": 6 * 3600.0})])
def test_F4_a_solve_ended_for_its_time_is_never_an_outside_crash(what, facts):
    """Option b with the means there are today: the runner ends its own solve (runner_stop). Those two would be started again."""
    m = {"boot_id": "a", "oom_kill": 0}
    assert IN.cause(m, m, runner_stop=True, killed=True, exit_signal=9, seen_by_runner=True, own_peak_gb=1.0, planned_peak_gb=1.0, **facts)[0] != "external"


def test_FACT_the_retry_table_and_what_the_ten_tours_allow():
    from scipy.stats import beta, binom
    for p, want in ((.005, (0, 0, 0, 0)), (.01, (0, .3, 0, 0)), (.02, (.3, 3.2, .1, 0)), (.03, (1.2, 10.6, .9, 0)), (.05, (6.1, 35.3, 7.9, 0))):
        got = [100 * binom.sf(b, n, p) for n, b in ((30, 3), (60, 3), (60, 5), (60, 10))]
        assert got == pytest.approx(want, abs=0.051), p
    rate, up = 1 / 149, beta.ppf(.95, 2, 148)                   # PR2: one retry in 75 + 74 handoffs
    print(f"seen {100 * rate:.2f} per 100, 95 % upper limit {100 * up:.2f}; long solve lost: {100 * binom.sf(3, 60, rate):.2f} % / {100 * binom.sf(3, 60, up):.1f} %")
    assert 100 * up == pytest.approx(3.14, abs=.02) and 100 * binom.sf(3, 60, up) > 10
