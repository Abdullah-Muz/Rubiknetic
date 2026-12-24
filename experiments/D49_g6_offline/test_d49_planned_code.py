"""Code planned in draft v3.1 §10 that needs no simulator: counts by attempt and over started trials, the stop of stage R after ten
failures, the wording, the pinned files, the seed rows. MuJoCo blocked; the FAKE executor replays D10 records; no process is crashed."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402

import pytest  # noqa: E402

import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_interruptions as IN  # noqa: E402
import g6_pipeline as P  # noqa: E402
import g6_rerun as RR  # noqa: E402
import g6_rescore as RS  # noqa: E402
import g6_verdict as V  # noqa: E402
import seed_audit as SA  # noqa: E402
from rubiknetic.g6 import recolour as RCL  # noqa: E402
from rubiknetic.g6 import stats  # noqa: E402
from test_d49_go import good  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_interruptions import Case, case, fixture_list  # noqa: E402,F401  (fixtures)


def block(v):
    (b,) = v["primary"]["aggregate"]["per_stage"].values()
    return b


# ---- passes on the first attempt ------------------------------------------------------------------------------------------------
def test_a_pass_after_a_restart_counts_in_k_and_not_in_k1(case):
    a, b, _ = good(case)
    case.out = case.tmp / "run"
    case.boom = {case.tids[a]: [case.outside()]}
    while True:                                                             # one proven outside crash, then the solve is begun again
        try:
            case.run()
            break
        except Exception as e:  # noqa: BLE001
            assert type(e).__name__ == "Interrupted"
    v = case.verdict()
    p, n = block(v), len(case.tids)
    f = p["first_attempt"]
    assert v["combined_status"] == "REPORTED" and (p["k_success"], f["k1"], f["of"]) == (2, 1, n) and f["tids"] == [case.tids[b]]
    assert "item 4" in f["note"] and v["primary"]["aggregate"]["first_attempt"] == f
    assert f["interval"]["cp95_two_sided"] == list(stats.clopper_pearson(1, n)) and f["interval"]["point"] == pytest.approx(1 / n)
    (q,) = v["rescore"]["per_stage"].values()
    assert (q["k_in_scope"], q["k1_in_scope"]) == (2, 1) and q["k1_interval_in_scope"]["two_sided"] == pytest.approx(f["interval"]["cp95_two_sided"])
    assert v["rescore"]["trials"][case.tids[a]]["attempts"] == 2
    st = next(iter(v["primary"]["aggregate"]["per_stage"]))
    for change in ({"k1": 2}, {"of": n - 1}, {"tids": [case.tids[a]]}, {"interval": None}, {"interval": {**f["interval"], "point": 0.9}}):
        wrong = copy.deepcopy(v["primary"])                                 # the second scorer finds a changed count
        wrong["aggregate"]["per_stage"][st]["first_attempt"].update(change)
        wrong["aggregate"]["first_attempt"].update(change)
        c = RS.compare(wrong, v["rescore"])
        assert c["combined_status"] == "RERUN_REQUIRED" and any("k1" in d or "first_attempt" in d for d in c["disagreements"]), change


def test_k1_is_given_only_where_the_attempts_are_known_and_has_no_rate_while_a_run_is_open():
    res = [{"tid": t, "pass": p, "attempts": n, "exposures": {}, "reason_g4_table": None, "reason_first_failed_op": None}
           for t, p, n in (("a", True, 1), ("b", True, 2), ("c", False, 1))]
    a = V.aggregate(res, n_registered=4, never_started=["d"], stages=dict.fromkeys("abcd", "s"))
    f = a["per_stage"]["s"]["first_attempt"]
    assert a["status"] == "INCOMPLETE" and f["k1"] == 1 and "interval" not in f
    a = V.aggregate(res, n_registered=4, never_started=["d"], stages=dict.fromkeys("abcd", "s"), run_ended=True)
    assert (a["first_attempt"]["k1"], a["first_attempt"]["of"], a["k_success"]) == (1, 4, 2) and a["first_attempt"]["interval"]["point"] == 0.25
    two = V.aggregate(res, stages={"a": "s", "b": "r", "c": "r"})
    assert "first_attempt" not in two and [b["first_attempt"]["k1"] for b in two["per_stage"].values()] == [1, 0]          # never pooled
    for r in res:
        r.pop("attempts")
    assert "first_attempt" not in V.aggregate(res)


# ---- passes over started trials ---------------------------------------------------------------------------------------------------
def test_passes_over_started_trials_stand_beside_k_of_n_without_a_rate(case):
    a, b, _ = good(case)
    case.out = case.tmp / "run"
    c = ({0, 1, 2} - {a, b}).pop()
    order = case.doc["trials"]
    case.doc["trials"] = [order[a], order[c], order[b]]                     # the third trial never starts
    with pytest.raises(X.Interrupted):
        case.run(stop_after=2)
    v = case.verdict()
    o = block(v)["over_started"]
    assert v["combined_status"] == "INCOMPLETE" and (o["k"], o["started"], o["not_started"], o["reason"]) == (1, 2, 1, "the run is still open")
    v = case.verdict(run_stopped="compute_cap")
    p = block(v)
    o = p["over_started"]
    assert v["combined_status"] == "REPORTED" and (p["k_success"], p["n_started"]) == (1, 3)                    # k of N is not touched
    assert (o["k"], o["started"], o["not_started"], o["reason"]) == (1, 2, 1, "machine time") and "k of N is the result" in o["note"]
    assert not {"point", "interval", "rate", "share"} & set(o) and v["primary"]["aggregate"]["over_started"] == o
    (q,) = v["rescore"]["per_stage"].values()
    assert q["started"] == 2
    st = next(iter(v["primary"]["aggregate"]["per_stage"]))
    for change in ({"k": 2}, {"started": 1}, {"not_started": 0}):
        wrong = copy.deepcopy(v["primary"])
        wrong["aggregate"]["per_stage"][st]["over_started"].update(change)
        wrong["aggregate"]["over_started"].update(change)
        c2 = RS.compare(wrong, v["rescore"])
        assert c2["combined_status"] == "RERUN_REQUIRED" and any("over_started" in d for d in c2["disagreements"]), change


# ---- the stop of stage R -------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def six(tmp_path_factory):
    d = tmp_path_factory.mktemp("g6six")
    doc, src = F.d10_fixture_trials(d, {t: int(t[1:]) for t in F.D10_TIDS}, 500000, interruption_rule="v3.1")
    return d, doc, src


@pytest.fixture
def stage_r(six, tmp_path, monkeypatch):
    """The six replayed tours as a stage-R list with the rule at three solves instead of ten; stage S is taken as passed."""
    d, doc, src = six
    c = Case(tmp_path, d, json.loads(json.dumps(doc)), src, monkeypatch)
    monkeypatch.setattr(X, "STAGE_R", "inverse_of_g4_draw")
    monkeypatch.setattr(X, "FUTILITY_MODES", ("smoke", "scored"))
    monkeypatch.setattr(X, "futility_problems", lambda *a, **k: [])
    monkeypatch.setattr(X, "futility_admission", lambda *a, **k: None)
    monkeypatch.setattr(X, "g29_recheck", lambda *a, **k: [])
    monkeypatch.setattr(X, "STAGE_R_STOP_AFTER", 3)
    monkeypatch.setattr(RS, "STAGE_R_FIRST", 3)
    c.bad = [t for t in c.doc["trials"] if t["seed"] in BAD]
    c.ok = [t for t in c.doc["trials"] if t["seed"] not in BAD]
    assert (len(c.ok), len(c.bad)) == (2, 4)
    return c


BAD = (28147, 28148, 28149, 28150)


def stops(c):
    return [x["reason"] for x in GI.read_registry(c.reg) if x.get("kind") == GI.RUN_STOP_KIND]


def test_the_numbers_of_the_rule():
    assert X.STAGE_R_STOP_AFTER == RS.STAGE_R_FIRST == 10 and X.RUN_STOP_REASONS == RS.RUN_STOP_REASONS and X.STAGE_R_STOP in X.RUN_STOP_REASONS
    assert issubclass(X.StageRStopped, X.CapReached)                        # the real start path handles it as a stop, not as a crash


def test_stage_r_stops_after_its_first_solves_all_failed(stage_r):
    c = stage_r
    c.doc["trials"] = [*c.bad[:3], *c.ok, c.bad[3]]
    with pytest.raises(X.StageRStopped, match="all failed"):
        c.run()
    assert len(c.ran) == 3 and stops(c) == [X.STAGE_R_STOP]                 # between two solves: the third has its record, the fourth never began
    v = c.verdict()
    p, r = block(v), v["stage_r_stop"]
    assert v["combined_status"] == "REPORTED" and (p["k_success"], p["n_started"]) == (0, 6) and len(p["never_started"]) == 3
    assert r["stopped"] and "3 run, all failed, 3 not run" in r["statement"] and "item 5 stays open" in r["statement"]
    assert v["primary"]["aggregate"]["run_end_reason"] == X.STAGE_R_STOP == p["over_started"]["reason"] and p["over_started"]["started"] == 3
    with pytest.raises(X.Refusal, match="never resumes"):
        c.run()


def test_one_pass_among_the_first_solves_keeps_stage_r_going(stage_r):
    c = stage_r
    c.doc["trials"] = [*c.bad[:2], c.ok[0], c.bad[2], c.bad[3], c.ok[1]]
    c.run()
    v = c.verdict()
    assert len(c.ran) == 6 and stops(c) == [] and v["combined_status"] == "REPORTED"
    assert v["stage_r_stop"]["applies"] and not v["stage_r_stop"]["stopped"] and v["stage_r_stop"]["first_ten_failed"] is None


def test_a_solve_without_a_record_counts_only_when_it_is_over(stage_r):
    c = stage_r
    c.doc["trials"] = [*c.bad[:3], *c.ok, c.bad[3]]
    third = c.bad[2]["tid"]
    c.boom = {third: [c.error(MemoryError("ours"))]}
    with pytest.raises(X.Interrupted):
        c.run()
    assert stops(c) == []
    with pytest.raises(X.StageRStopped):                                    # our own crash: that solve is failed for good
        c.run()
    assert stops(c) == [X.STAGE_R_STOP] and c.ran.count(third) == 1 and len(c.ran) == 3


def test_an_open_solve_among_the_first_does_not_stop_stage_r(stage_r):
    c = stage_r
    c.doc["trials"] = [*c.bad[:3], *c.ok, c.bad[3]]
    third = c.bad[2]["tid"]
    c.boom = {third: [c.outside()]}
    with pytest.raises(X.Interrupted):
        c.run()
    with pytest.raises(X.StageRStopped):                                    # it is run again first, then the rule is asked
        c.run()
    assert c.ran.count(third) == 2


def test_a_false_or_ignored_stop_makes_the_run_invalid(stage_r, monkeypatch):
    c = stage_r
    c.doc["trials"] = [*c.bad[:3], *c.ok, c.bad[3]]
    with monkeypatch.context() as m:                                        # a runner without the rule goes on
        m.setattr(X, "stage_r_stop_now", lambda *a: None)
        c.run()
    v = c.verdict()
    assert v["combined_status"] == "INVALID" and "begun although the first ten had all failed" in str(v["primary"]["integrity_problems"])
    with monkeypatch.context() as m:
        m.setattr(X, "STAGE_R_STOP_AFTER", 4)                               # now a pass is among the first: a stop would be false
        aid = GI.read_registry(c.reg)[0]["attempt_id"]
        GI.declare_stop(c.reg, c.out, aid, X.STAGE_R_STOP, "now")
        v = c.verdict()
        assert v["combined_status"] == "INVALID" and "did not all fail" in str(v["primary"]["integrity_problems"])


def test_the_stop_cannot_be_stated_by_hand_and_the_second_scorer_checks_it_too(stage_r):
    c = stage_r
    c.doc["trials"] = [*c.bad[:3], *c.ok, c.bad[3]]
    with pytest.raises(X.Interrupted):
        c.run(stop_after=2)
    v = c.verdict(run_stopped=X.STAGE_R_STOP)
    assert v["combined_status"] == "INVALID" and "only the runner records it" in str(v["primary"]["integrity_problems"])
    assert any("not the first 3 of the list" in p for p in RS.rescore(c.out, c.doc, run_stopped=X.STAGE_R_STOP, registry=c.reg)["problems"])


def test_the_rule_is_for_registered_lists_of_stage_r_only(six):
    _, doc, _ = six
    for mode, kind, n, want in (("scored", X.STAGE_R, 11, True), ("scored", X.STAGE_R, 10, False), ("smoke", X.STAGE_R, 11, False),
                                ("scored", X.STAGE_S, 11, False)):
        d = {**doc, "mode": mode, "trials": [{**doc["trials"][0], "draw_rule": {"kind": kind}}] * n}
        assert X.stage_r_stop_applies(d) is want, (mode, kind, n)
    assert not X.stage_r_stop_applies({**doc, "mode": "scored", "config": {}, "trials": [{"draw_rule": {"kind": X.STAGE_R}}] * 11})


def test_the_stop_also_holds_in_the_real_start_mode_with_a_worker_process(stage_r):
    """Killed between the third record and the stop line: the next start, with a worker pool as in a real run, stops before any worker exists."""
    c = stage_r
    c.doc["trials"] = [*c.bad[:3], *c.ok, c.bad[3]]
    with pytest.raises(X.Interrupted):
        c.run(stop_after=3)
    assert stops(c) == []
    doc, info = X.load_g6_trials(c.doc, base=c.d)
    said = []
    with pytest.raises(X.StageRStopped):
        X.execute(c.out, doc, info, "c+smoke", T.ENV, "c", executor=F.FakeExecutor(c.src), code=T.CODE, log=said.append, in_process=False, check_git=False,
                  mem_available=lambda: 10.0, find_workers=lambda o: [], attempt_registry=c.reg)
    assert stops(c) == [X.STAGE_R_STOP] and any("STAGE R STOPPED" in x for x in said) and len(GI.begun_lines(c.out)) == 3


# ---- wording: the executor never receives X ----------------------------------------------------------------------------------------------
def test_the_wording_says_what_the_code_does():
    import re
    w = RCL.REPORT_WORDING["gate_status"]
    assert "the executor never receives X" in w and "executor receives X" not in w and "does NOT meet the VALIDATION_PLAN G6 gate" in w
    j = {k: k for k in ("exp", "tid", "seed", "hold", "plan", "plan_path", "plan_sha256", "scramble", "solution", "draw_seed", "g6_block", "recolouring")}
    assert set(X.executor_view(j)) == {"exp", "tid", "seed", "hold", "plan", "plan_path", "plan_sha256"}
    tour = (GI.REPO / "experiments/D28_g4_planner/seq_tour.py").read_text(encoding="utf-8")
    assert not re.search(r"scramble|recolour|[\"']g6[\"']", tour)           # the plan file holds a note with X; the tour program never reads it
    assert set(re.findall(r"\bplan(?:\.get\(|\[)\"(\w+)\"", tour)) <= {"fail", "ops", "meta"}


# ---- pinned files -------------------------------------------------------------------------------------------------------------------------
THREE = ["experiments/D49_g6_offline/g6_compile.py", "experiments/D49_g6_offline/s1_compile.sh", "experiments/D49_g6_offline/run_logged.sh"]


def test_the_compile_driver_its_launcher_and_the_log_wrapper_are_pinned(tmp_path, monkeypatch):
    """On made-up files; nothing is compiled or started."""
    assert set(THREE) <= set(GI.PIN_WHEN_PRESENT) and set(THREE) <= set(GI.pinned_code_files()) and set(THREE) <= set(GI.code_hashes())
    for f in (*GI.CODE_FILES, *THREE):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_text("x = 1\n", encoding="utf-8")
    base = GI.code_hashes(tmp_path)
    assert set(THREE) <= set(base)
    for f in THREE:
        (tmp_path / f).write_text("x = 2\n", encoding="utf-8")              # changed
        assert {k for k, v in GI.code_hashes(tmp_path).items() if v != base[k]} == {f}
        (tmp_path / f).unlink()                                             # gone
        assert set(base) - set(GI.code_hashes(tmp_path)) == {f}
        (tmp_path / f).write_text("x = 1\n", encoding="utf-8")
    text = "echo a\n"                                                      # the go rule compares them too; a shell file by its whole text
    assert set(THREE) <= set(GO.solve_files()) and GO.comparable(THREE[1], text) != GO.comparable(THREE[1], "# note\n" + text)


def test_a_run_is_invalid_when_the_launcher_changed_after_its_start(case, monkeypatch):
    code = {**T.CODE, THREE[1]: "1" * 64}
    monkeypatch.setattr(T, "CODE", code)
    case.run()
    assert case.verdict()["combined_status"] == "REPORTED"
    monkeypatch.setattr(T, "CODE", {**code, THREE[1]: "2" * 64})
    v = case.verdict()
    assert v["combined_status"] == "INVALID" and "s1_compile.sh" in str(v["primary"]["integrity_problems"])


# ---- the seed rows --------------------------------------------------------------------------------------------------------------------------
def test_the_whole_g6_block_is_held_and_its_status_needs_no_edit_at_the_freeze():
    rows = [e for e in SA.REGISTRY if e.block.startswith(SA.G6_BLOCK_PREFIX)]
    assert {e.block: [(e.lo, e.hi)] for e in rows if e.space == "seed"} == {"G6-dev-52000": [(52000, 52099)], "G6-pilot-52100": [(52100, 52199)], "G6-registered-52200": [(52200, 52999)]}
    assert {e.status for e in rows} == {"reserved"}
    for s in (52000, 52099, 52100, 52199, 52200, 52999):                    # every seed and each of its six draws is held once, by one block
        (tag,) = SA.own_block_tags(s)
        for r in range(6):
            assert [e.block for e in SA.REGISTRY if e.space == "draw" and e.lo <= s + 700000 + 1000 * r <= e.hi] == [tag], (s, r)
            assert P.draw_collisions([s + 700000 + 1000 * r], trial_seed=s) == []      # a list may use its own draws, whatever the status ...
    assert P.draw_collisions([752200], trial_seed=52100) and P.draw_collisions([752100], trial_seed=52200) and P.draw_collisions([752200])   # ... others not
    assert all("approves no run" in e.use for e in rows if e.block != "G6-dev-52000")


# ---- the page for the user ----------------------------------------------------------------------------------------------------------------
def test_the_figures_of_the_two_open_decisions():
    import math
    import re
    from pathlib import Path
    text = (Path(GO.HERE) / "G6_TWO_DECISIONS_G32_G9.md").read_text(encoding="utf-8")

    def over(h, p, budget):
        return round(100 * (1 - math.fsum(math.comb(h, k) * p ** k * (1 - p) ** (h - k) for k in range(budget + 1))), 1)
    rows = re.findall(r"^\| ([\d.]+) \| ([\d.]+) % \| ([\d.]+) % \| ([\d.]+) % \| ([\d.]+) % \|$", text, flags=re.M)
    assert len(rows) == 7
    for rate, *cells in rows:
        p = float(rate) / 100
        assert [float(c) for c in cells] == [over(30, p, 3), over(60, p, 3), over(60, p, 5), abs(over(60, p, 10))], rate
    from scipy.stats import beta, binom
    up = beta.ppf(0.95, 2, 148)                                              # one retry in 149 handoffs
    assert (round(100 / 149, 2), round(100 * up, 1)) == (0.67, 3.1) and round(100 * binom.sf(3, 60, up)) == 12 and round(100 * binom.sf(3, 30, up)) == 1
    assert "1 retry in 149 handoffs" in text and "about 12 %" in text and "0.67 per 100" in text and "3.1 per 100" in text
    assert (math.ceil(3 * 6.2), math.ceil(3 * 12.2)) == (19, 37) and "19 h for a short solve, 37 h for a long one" in text
    assert "Recommendation: a, mark only" in text and 4.5 < 6 / 1.25 < 5 and "kill -TERM" in text and "Never use `kill -9`" in text
    assert sorted(k.split(":")[0].split(" ")[0] for k, v in GO.PLANNED.items() if not v) == ["G4", "camera", "retry", "time"]


# ---- repairs after REVIEW_PLANNED_CODE_2026-12-24.md ---------------------------------------------------------------------------------------
def test_F1_no_program_defines_anything_below_its_main_guard():
    """Such code is missing when the file runs as a program, and importing it hides that. Every command-line file of D49 and D53."""
    import ast
    n = 0
    for d in (GO.HERE, GO.HERE.parent / "D53_g6_s1_tools"):
        for f in sorted(d.rglob("*.py")):
            body = ast.parse(f.read_text(encoding="utf-8")).body
            at = [i for i, x in enumerate(body) if isinstance(x, ast.If) and "__main__" in ast.unparse(x.test)
                  and not (ast.unparse(x.test) == "__name__ != '__main__'" and len(x.body) == 1 and isinstance(x.body[0], ast.Raise) and not x.orelse)]     # a file that only refuses to be imported
            n += len(at)
            assert not at or at == [len(body) - 1], f"{f.name}: {ast.unparse(body[at[0] + 1])[:80]}"
    assert n > 20


def test_F1_the_verdict_runs_as_a_program_and_shows_the_stop(stage_r, monkeypatch, capsys):
    """Run the way a person runs it. The rule is off here (a program reads its own constants), so the shown verdict is about the list as it is."""
    import runpy
    c = stage_r
    c.doc["trials"] = [*c.ok]
    c.run()
    lst = c.tmp / "list.json"
    lst.write_text(json.dumps(c.doc), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["g6_exec.py", "verdict", "--out", str(c.out), "--trials", str(lst), "--base", str(c.d), "--attempt-registry", str(c.reg)])
    capsys.readouterr()
    with pytest.raises(SystemExit) as e:
        runpy.run_path(X.__file__, run_name="__main__")
    v = json.loads(capsys.readouterr().out)
    assert v["stage_r_stop"]["rule"].startswith("stage R stops when its first 10") and v["trials"]
    assert e.value.code == 4 and v["aggregate"]["status"] == "INVALID"      # the replayed run names made-up code: found, not crashed


def test_F4_a_solve_ended_at_our_own_time_limit_is_failed_and_never_begun_again(case):
    """The limit itself is not built (G-32 waits for the user). Here the made-up worker ends as if it were, at the worst moment: memory low, long pause."""
    def out_of_time(j):
        w = case.rule.watch
        w.stopped, w.stop_reason, w.pause_sum = True, IN.STOP_TIME, 7 * 3600.0
        case.readings((1.4, 0), (0.6, 1))                                    # the watch still reads once: it must not replace the reason
        case.signal = 9
        raise T.BrokenProcessPool("ended by the runner")
    a, *rest = case.tids
    case.boom = {a: [out_of_time]}
    with pytest.raises(X.Interrupted):
        case.run()
    case.signal = None
    case.run()
    assert case.ran == [a, *rest]                                            # not begun again
    v = case.verdict()
    (x,) = v["interruptions"]["attempts"]
    assert (x["tid"], x["cause"], x["decision"]) == (a, "internal", "failed") and "time limit" in x["reason"]
    assert v["combined_status"] == "REPORTED" and v["crashes"]["of_our_own"] == 1 and block(v)["n_started"] == len(case.tids)
    f = block(v)["failed_tids"]
    assert a in f and v["rescore"]["interruptions"] == [[a, 1, "internal", "failed"]]


def test_F4_the_watch_says_why_it_ended_a_solve(tmp_path):
    t, sent = [0.0], []
    w = T.watch(tmp_path, [8.0, 0.9], sent, t)
    w.tick(), w.tick()
    assert (w.stopped, w.facts()["stop_reason"]) == (True, "memory")
    w = T.watch(tmp_path, [1.5, 3.0], sent, t)
    w.tick()
    t[0] += IN.PAUSE_MAX_S
    w.tick()
    assert (w.stopped, w.facts()["stop_reason"]) == (True, "pause")
    w.begin("e", "u", 1)
    assert w.facts()["stop_reason"] is None and "stop_reason" in IN.FACTS


def test_F5_the_stop_of_stage_r_cannot_be_stated_by_hand(stage_r, capsys):
    c = stage_r
    c.doc["trials"] = [c.ok[0], *c.bad[:3], c.ok[1], c.bad[3]]
    with pytest.raises(X.Interrupted):
        c.run(stop_after=1)
    assert X.STATED_STOP_REASONS == ("compute_cap", "abandoned")
    with pytest.raises(SystemExit):
        RR.main(["stop", "--out", str(c.out), "--attempt-registry", str(c.reg), "--reason", X.STAGE_R_STOP])
    assert "invalid choice" in capsys.readouterr().err and stops(c) == []
    c.run()                                                                  # the honest run goes on to its end
    assert c.verdict()["combined_status"] == "REPORTED"
    RR.main(["stop", "--out", str(c.out), "--attempt-registry", str(c.reg), "--reason", "abandoned"])
    assert stops(c) == ["abandoned"]


def test_F6_a_registered_list_holds_one_stage_and_stage_r_all_its_solves():
    s, r = ({"draw_rule": {"kind": k}} for k in (X.STAGE_S, X.STAGE_R))
    ask = lambda trials, mode="scored": X.registered_list_problems({"mode": mode, "trials": trials})  # noqa: E731
    assert ask([s] * 10) == [] == ask([r] * 30) == ask([s, r], mode="smoke")
    assert "one stage" in ask([s] * 10 + [r] * 30)[0] and "one stage" in ask([])[0]
    for n in (1, 10, 11, 29, 31):
        assert "needs 30 solves" in ask([r] * n)[0], n
    cfg = {"pose_log": True, "interruption_rule": "v3.1", "go_result_sha256": "x"}
    assert X.missing_rule_items({"mode": "scored", "config": cfg, "trials": [r] * 30}) == []      # the verdict asks again
    assert "needs 30" in X.missing_rule_items({"mode": "scored", "config": cfg, "trials": [r] * 10})[0]


def test_F6_the_start_refuses_such_a_list_but_not_its_rerun(case):
    doc, info = X.load_g6_trials({**case.doc, "mode": "smoke"}, base=case.d)
    doc = {**doc, "mode": "scored", "trials": [dict(t) for t in doc["trials"]]}
    doc["trials"][0]["draw_rule"] = {"kind": X.STAGE_R}
    kw = dict(executor=F.FakeExecutor(case.src), code=T.CODE, log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
              find_workers=lambda o: [], attempt_registry=case.reg)
    for r10, want in ((False, True), (True, False)):                         # both are refused today (nothing is frozen); only the first for its stages
        with pytest.raises(X.Refusal) as e:
            X.execute(case.out, doc, info, "c", T.ENV, "c", r10_log=r10, **kw)
        assert ("registered list: exactly one stage" in str(e.value)) is want


def test_F3_the_two_long_plan_files_are_what_their_draws_give():
    """Rebuilt from the draw and planned again, without a simulator. No compile was started."""
    planner = P.Planner()
    for draw, ops in ((880020, 105), (880021, 96)):
        spec = json.loads((GO.HERE / "s0_dryrun" / "specs" / f"spec_{draw}.json").read_text(encoding="utf-8"))
        g = spec["g6"]
        assert P.verify_plan_spec(spec, planner=planner) == [] and g["draw_seed"] == draw and g["draw_rule"]["kind"] == X.STAGE_R
        assert (g["status"], g["counts"]["ops_incl_t0"]) == ("PLANNED_NOT_COMPILED", ops) and GO.LONG_TURNS[0] <= g["counts"]["turns"] <= GO.LONG_TURNS[1]
        assert "never to be reused" in g["label"] and SA.registry_rows(g["trial_seed"], g["trial_seed"], "seed")[0].status == "used"


# ---- G-32 a: a person ends a hanging solve ---------------------------------------------------------------------------------------------------
def by_hand(c, *readings):
    """``kill -TERM`` on the worker, as the runner sees it: signal 15. No real process is ended here."""
    def act(j):
        if readings:
            c.readings(*readings)
        c.signal = 15
        raise T.BrokenProcessPool("a worker was terminated abruptly")
    return act


@pytest.mark.parametrize("readings", [(), ((5.0, 0), (1.7, 0), (1.4, 1)), ((1.4, 0), (1.3, 3))])
def test_G32_a_solve_ended_by_a_person_is_failed_never_repeated_and_the_run_goes_on(case, readings):
    """Also when memory is short and the system kills something in that very minute: signal 15 never proves an outside cause."""
    a, *rest = case.tids
    case.boom = {a: [by_hand(case, *readings)]}
    with pytest.raises(X.Interrupted):
        case.run()
    case.signal = None
    case.run()                                                               # the same command again: the other solves run, this one never again
    assert case.ran == [a, *rest]
    v = case.verdict()
    (x,) = v["interruptions"]["attempts"]
    assert (x["tid"], x["cause"], x["decision"], x["exit_signal"]) == (a, "unproven", "failed", 15) and x["begun_at"] and x["written"]
    assert v["combined_status"] == "REPORTED" and block(v)["n_started"] == len(case.tids) and a in block(v)["failed_tids"]
    assert v["crashes"]["unproven"] == 1 and v["rescore"]["interruptions"] == [[a, 1, "unproven", "failed"]]


def test_G32_the_go_rule_counts_it_as_one_failure_and_asks_for_another_solve():
    import g6_go_rule as RULE
    ok = {"record": True, "ops": 50, "failed_ops": 0, "solved": True, "not_outside": False}
    ended = {"record": False, "ops": 0, "failed_ops": 0, "solved": False, "not_outside": True}
    d = RULE.decide([ok] * 6 + [ended])
    assert not d["go"] and d["failures"] == 1 and "6 of 7 solves have a record" in d["reasons"][0]
    assert RULE.decide([ok] * 7 + [ended])["go"] and RULE.decide([ok] * 7 + [ended])["failures"] == 1


def test_G32_the_stop_of_stage_r_counts_it(stage_r):
    c = stage_r
    c.doc["trials"] = [*c.bad[:3], *c.ok, c.bad[3]]
    third = c.bad[2]["tid"]
    c.boom = {third: [by_hand(c)]}
    with pytest.raises(X.Interrupted):
        c.run()
    c.signal = None
    with pytest.raises(X.StageRStopped):
        c.run()
    assert c.ran.count(third) == 1 and stops(c) == [X.STAGE_R_STOP]


def test_G32_the_memory_log_names_the_process_to_end(tmp_path):
    """A person finds the worker without looking at any result: the last line of the memory log beside the run folder."""
    w = T.watch(tmp_path, [8.0], [], [0.0])
    w.pids = lambda: [4242]
    w.tick()
    line = IN._lines(IN.folder(tmp_path / "run") / IN.MEMORY_LOG)[-1]
    assert line["pids"] == [4242] and line["tid"] == "t" and not {"pass", "ops", "safe_stop"} & set(line)
