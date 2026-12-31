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


def test_the_stop_cannot_be_recorded_by_hand(stage_r, capsys):
    """Rewritten 2026-12-24 by the reviewer: it recorded the defect F5, now repaired."""
    c = stage_r
    c.doc["trials"] = [c.ok[0], *c.bad[:3], c.ok[1], c.bad[3]]
    with pytest.raises(X.Interrupted):
        c.run(stop_after=1)
    for a in (["stop", "--out", str(c.out), "--reason", X.STAGE_R_STOP],
              ["run", "--out", str(c.out), "--rerun-out", str(c.tmp / "rr"), "--trials", "x.json", "--original-stopped", X.STAGE_R_STOP]):
        with pytest.raises(SystemExit):
            RR.main([*a, "--attempt-registry", str(c.reg)])
        assert "invalid choice" in capsys.readouterr().err
    assert stops(c) == []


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


# ================================================== closing check of the repairs (63715152..37ac9aa9) =====================================
def ask_seeds(row, seeds=(52000, 52001, 52002), more=()):
    sys.path.insert(0, str(D53))
    import s1_trial_list as L
    return L.seed_decision_problems(list(seeds), "P-950", [("test", "\n".join((row, *more)) + "\n")])


GOOD = "| P-950 | **G6: preparation seeds 52000, 52001, 52002 approved** | **APPROVED (USER DECISION 2027-01-01)** |"


def test_F2_wrong_missing_and_partial_rows_are_refused():
    assert ask_seeds(GOOD) == []
    for bad in ("", GOOD.replace("P-950", "P-951"), GOOD.replace(", 52002", ""), GOOD.replace("52000, 52001", "52001, 52000"), GOOD.replace("52002", "52003"),
                "  " + GOOD.replace("|", "", 1), GOOD.replace("APPROVED", "WITHDRAWN")):
        assert ask_seeds(bad), bad


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="the FACT recorded here was the defect; since the closing repairs all three rows are refused")
@pytest.mark.parametrize("what,row,more", [
    ("an open row", "| P-950 | **G6: preparation seeds 52000, 52001, 52002**, to be approved by the user | **OPEN** |", ()),
    ("one seed more, joined by and", GOOD.replace("52002 approved", "52002 and 52003 approved"), ()),
    ("the same number again, refused", GOOD, ("| P-950 | **G6: preparation seeds 52000, 52001, 52002** | **REFUSED** |",))])
def test_F2_FACT_loose_rows_that_still_pass(what, row, more):
    """Low: the real start asks for its own row with the SHA-256 of the list. Recorded, not asked to change."""
    print(what, ask_seeds(row, more=more))
    assert ask_seeds(row, more=more) == []


def test_C1_the_one_allowed_second_rerun_of_stage_r_is_not_refused_for_its_length(case):
    """g6_rerun.run_reattempt calls execute without r10_log, after it has written the declaration: the only second try would be used up."""
    doc, info = X.load_g6_trials(case.doc, base=case.d)
    doc = {**doc, "mode": "scored", "trials": [{**doc["trials"][0], "draw_rule": {"kind": X.STAGE_R}}]}
    src = Path(RR.__file__).read_text(encoding="utf-8")
    call = src[src.index("n = X.execute(rerun_out, doc, info, manifest[\"commit\"], env, head, executor=executor, attempt_registry=registry"):][:220]
    kw = {"r10_log": True} if "r10_log" in call else {}
    line = {"kind": GI.REATTEMPT_KIND, "r10_log": True}
    with pytest.raises(X.Refusal) as e:                         # refused today in any case: nothing is frozen
        X.execute(case.out, doc, info, "c", T.ENV, "c", executor=F.FakeExecutor(case.src), code=T.CODE, log=lambda s: None, in_process=True, check_git=False,
                  mem_available=lambda: 10.0, find_workers=lambda o: [], attempt_registry=case.reg, reattempt=line, **kw)
    assert "registered list:" not in str(e.value)


def test_F6_preparation_lists_are_never_asked_and_a_mixed_or_short_registered_list_is():
    s, r = ({"draw_rule": {"kind": k}} for k in (X.STAGE_S, X.STAGE_R))
    assert X.registered_list_problems({"mode": "smoke", "trials": [s, r]}) == [] == X.registered_list_problems({"mode": "scored", "trials": [s] * 10})
    assert X.registered_list_problems({"mode": "scored", "trials": [r] * 10}) and X.registered_list_problems({"mode": "scored", "trials": [s] * 9 + [r]})


def test_F4_the_first_reason_stays_and_other_endings_are_told_apart():
    m, n = {"boot_id": "a", "oom_kill": 0}, {"boot_id": "a", "oom_kill": 1}
    low = {"free_gb": 0.9, "swap_free_gb": 1.0, "own_gb": 1.0, "act": "stop", "age_s": 5.0}
    base = dict(killed=True, seen_by_runner=True, own_peak_gb=1.0, planned_peak_gb=1.0, free_log_gb=[4.0, 0.9], paused_s=0.0,
                window=[{**low, "oom_kill": 0}, {**low, "oom_kill": 1}])
    ask = lambda **k: IN.cause(m, n, **{**base, **k})[0]  # noqa: E731
    assert ask(exit_signal=9, runner_stop=False) == "external"                                  # a real memory kill from outside, no stop by us
    assert ask(exit_signal=9, runner_stop=True, stop_reason="memory") == "external"
    assert ask(exit_signal=9, runner_stop=True, stop_reason="time") == "internal"               # both at once: the strict side
    assert ask(exit_signal=11, runner_stop=True, stop_reason="memory") == "internal"            # it broke by itself while we stopped it
    assert ask(exit_signal=9, runner_stop=True, stop_reason=None) == "unproven"
    assert ask(exit_signal=9, runner_stop=True, stop_reason="pause") == "unproven"              # a pause that was not six hours long


def test_FACT_the_list_builder_is_not_pinned_code():
    assert not any("s1_trial_list" in f for f in GO.solve_files())


def test_FACT_planned_work_between_two_turns_stays_far_below_six_hours():
    """The twelve planned solves, every handoff at the longer of its two times: hours between two finished turns at 1.9 times slower."""
    longest = 0.0
    for f in sorted((Path(GO.HERE) / "s0_dryrun/specs").glob("spec_*.json")):
        gap = 6.9
        for s in json.loads(f.read_text(encoding="utf-8"))["steps"]:
            gap += {"handoff": 25.36, "reorient": 9.04, "turn": 28.0}[s["kind"]]
            longest = max(longest, gap)
            gap = 0.0 if s["kind"] == "turn" else gap
    hours = longest / (0.0837 / 1.9) / 3600
    print(f"seen longest gap: {longest:.0f} simulated s = {hours:.2f} h")
    assert 1.0 < hours < 1.5


def test_C2_a_command_can_hand_the_stage_s_verdict_to_a_stage_r_start():
    """G-29 refuses stage R without the combined verdict of stage S. No command line and no real start path passes one on."""
    real = (D53 / "real_start.py").read_text(encoding="utf-8")
    text = Path(X.__file__).read_text(encoding="utf-8")
    cli = text[text.index("\ndef main("):text.index("\ndef stop_problems(")]
    assert X.futility_problems({"mode": "scored", "trials": [{"draw_rule": {"kind": X.STAGE_R}}]}, None)      # refused without it
    assert "stage_s_verdict" in real or "stage_s" in cli
