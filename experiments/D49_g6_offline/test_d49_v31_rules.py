"""Draft v3.1: camera lists (D2), the go rule (D4) and the interruption rule (D6). MuJoCo blocked; nothing is simulated."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import inspect  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src")]
import g6_camera_start as CS  # noqa: E402
import g6_go_rule as GO  # noqa: E402
import g6_interruptions as IN  # noqa: E402
import g6_runner as RN  # noqa: E402

from rubiknetic.cube_logic import SOLVED, invert, parse, random_scramble, to_string  # noqa: E402
from rubiknetic.g6.cube import cubie_from_record, cubie_record  # noqa: E402

PIPE = RN.PIPE


def trial(seed=52000, tid="g6s52000"):
    rule = PIPE.DrawRule("random_moves", offset=700000, length=10)
    draw = rule.draw_seed(seed, 0)
    return {"exp": "G6-S", "tid": tid, "seed": seed, "hold": "c1", "scored": False, "draw_rule": {
        "kind": rule.kind, "offset": 700000, "length": 10, "step": rule.step}, "draw_seed": draw, "r": 0,
        "scramble": PIPE.make_scramble(rule, draw), **{f: None for f in CS.AFTER_READING}}


def camera_doc(**kw):
    cfg = {k: 1.0 for k in RN.CONFIG_REQUIRED}
    cfg.update(seed_ranges=[[52000, 52099]], min_free_mem_gb=6.0, compute_cap_h=62.0, per_solve_wall_cap_h=13.0, pose_log=True)
    return {"mode": "smoke", "start_source": "camera", "config": cfg, "skipped_draws": [], "trials": [trial()], **kw}


def solves(state, solution):
    return cubie_from_record(state).apply_all(parse(solution)) == SOLVED


def reading_of(moves, label="KNOWN", legal=True):
    return {"label": label, "state": cubie_record(SOLVED.apply_all(moves)), "legal": legal}


def plan_for(solution):
    return {"fail": None, "g6": {"status": "COMPILED"}, "meta": {"moves": solution}, "ops": [{"op": "turn", "move": m} for m in solution.split()]}


# ---- D2: nothing that follows from the reading can refuse, redraw or drop a trial ------------------------------------
def test_the_runner_accepts_a_camera_list_without_solution_or_plan():
    v = RN.validate_trials(camera_doc())
    assert v["ok"], v["problems"]
    assert v["trials"][0]["estimate"]["ops"] == 59 and v["trials"][0]["plan"] == "made from the camera reading"
    doc = camera_doc()
    del doc["start_source"]                                        # the paper design still needs its plan
    assert not RN.validate_trials(doc)["ok"]


@pytest.mark.parametrize("change", [{"solution": "R U"}, {"plan": "p.json"}, {"r": 1}])
def test_a_camera_list_holds_no_solution_plan_or_redraw(change):
    doc = camera_doc()
    doc["trials"][0].update(change)
    assert not RN.validate_trials(doc)["ok"]
    assert not RN.validate_trials(camera_doc(skipped_draws=[{"draw_seed": 752000}]))["ok"]


def test_a_misreading_runs_and_ends_as_an_unsolved_cube():
    truth, wrong = random_scramble(10, 903000), random_scramble(10, 903001)
    solution = to_string(invert(wrong))
    assert CS.start_outcome(reading_of(wrong), solution, plan_for(solution), solves) == ("RUN", None)
    assert SOLVED.apply_all(truth).apply_all(parse(solution)) != SOLVED        # the verdict finds this, not the harness
    assert list(inspect.signature(CS.start_outcome).parameters) == ["reading", "solution", "plan", "solves"]


def test_every_other_start_is_run_or_a_counted_failure():
    moves = random_scramble(10, 903002)
    sol = to_string(invert(moves))
    ok = reading_of(moves)
    home = {"cp": list(range(8)), "co": [0] * 8, "ep": list(range(12)), "eo": [0] * 12}
    cases = {"start_read_as_solved": ({"label": "KNOWN", "state": home, "legal": True}, sol, plan_for(sol)), "start_not_read": (reading_of(moves, label="UNKNOWN"), sol, plan_for(sol)),
             "start_reading_illegal": (reading_of(moves, legal=False), sol, plan_for(sol)),
             "no_solution": (ok, None, None), "solution_does_not_solve_reading": (ok, "R", plan_for("R")),
             "no_plan": (ok, sol, None), "plan_not_compiled": (ok, sol, {"fail": "ik", "ops": []}),
             "plan_does_not_match_solution": (ok, sol, plan_for("R U"))}
    assert set(cases) == set(CS.FAILED_REASONS)
    for reason, args in cases.items():
        assert CS.start_outcome(*args, solves) == ("FAILED", reason)
    assert CS.start_outcome({}, sol, plan_for(sol), solves)[0] == "FAILED"


def test_a_wrong_scramble_in_the_list_changes_nothing_at_runtime():
    a, b = trial(), trial()
    b["scramble"] = {"cubie": cubie_record(SOLVED.apply_all(random_scramble(10, 903003))), "moves": "R U R"}
    sol = to_string(invert(random_scramble(10, 903002)))

    def runtime(_trial):                                           # the runtime side is given the request only
        req = CS.runtime_request("q7f3", ["view1.png"], "c" * 64, [0.1] * 14, [0.3, 0.0, 0.2])
        return req, CS.start_outcome(reading_of(random_scramble(10, 903002)), sol, plan_for(sol), solves)
    assert runtime(a) == runtime(b) and CS.leaks(runtime(a)[0], a) == []


def test_leaks_are_found():
    t = trial()
    t["solution"] = "R U2 F'"
    good = CS.runtime_request("q7f3", ["view1.png"], "c" * 64, [0.1] * 14, [0.3, 0.0, 0.2])
    assert CS.leaks(good, t) == []
    for bad in ({"seed": 52000}, {"file": f"img_{t['draw_seed']}.png"}, {"error": "no plan for " + t["scramble"]["moves"]},
                {"x": {"state": t["scramble"]["cubie"]["cp"]}}, {"fallback": "R U2 F'"}, {"views": ["g6s52000.png"]},
                {"g6s52000": 1}):
        assert CS.leaks({**good, **bad}, t), bad


# ---- no reset between the reading and the tour ------------------------------------------------------------------------
def tour_log(turns=2):
    n = 3 + 3 * turns
    t = [7.0, 7.0] + [30.0 + i for i in range(n - 2)]
    return {"t": t, "state_sha256": ["s0", "s0"] + [f"s{i}" for i in range(1, n - 1)]}


def views():
    return [{"time": 7.0, "steps": 14000, "state_before": "s0", "state_after": "s0"},
            {"time": 21.5, "steps": 43000, "state_before": "v2", "state_after": "v2"}]


@pytest.mark.parametrize("change,needle", [
    (lambda v, p: v[1].update(state_after="v3"), "changed while the camera was read"),
    (lambda v, p: v[1].update(steps=1000), "steps do not give"),
    (lambda v, p: v[0].update(state_before="zz", state_after="zz"), "not the tour's start state"),
    (lambda v, p: v[1].update(time=31.0, steps=62000), "after the first turn"),
    (lambda v, p: v[1].update(time=6.0, steps=12000), "earlier than view"),
    (lambda v, p: p["t"].__setitem__(5, 1.0), "back in time"),
    (lambda v, p: v.clear(), "no camera view"),
])
def test_a_reset_between_reading_and_tour_is_found(change, needle):
    v, p = views(), tour_log()
    assert CS.no_reset_problems(v, p) == []
    change(v, p)
    assert any(needle in x for x in CS.no_reset_problems(v, p))


# ---- D4: go rule ------------------------------------------------------------------------------------------------------
def test_go_rule_meets_both_targets_in_the_planned_preparation():
    lengths = [50] * 6 + [99]
    for ends in (0.0, 0.25, 1.0):                                  # share of failures that end the solve
        assert 1 - GO.pass_probability(lengths, 0.01, ends) <= 0.10
        assert GO.pass_probability(lengths, 0.04, ends) <= 0.05
    assert [GO.allowed_failures(n) for n in (100, 150, 200, 300, 350, 399)] == [2, 3, 4, 5, 6, 7]
    assert GO.go(399, 7) and not GO.go(399, 8) and not GO.go(0, 0) and not GO.go(199, 0) and GO.go(200, 4)


def test_a_minimum_of_300_operations_would_stop_good_robots():
    lengths = [50] * 6 + [99]
    assert 1 - GO.pass_probability(lengths, 0.01, 1.0, min_ops=300) > 0.45
    assert round(100 * (1 - GO.pass_probability(lengths, 0.01, 1.0))) == 9 and round(100 * GO.pass_probability(lengths, 0.04, 1.0)) == 4


def test_the_decision_needs_seven_records():
    ok = {"record": True, "ops": 57, "failed_ops": 0, "solved": True, "not_outside": False}
    lost = {"record": False, "ops": 0, "failed_ops": 0, "solved": False, "not_outside": True}
    assert GO.decide([ok] * 7)["go"]
    assert not GO.decide([lost] * 6 + [{**ok, "ops": 50}])["go"]                 # six crashes and one clean short solve
    assert not GO.decide([ok] * 6)["go"] and not GO.decide([{**ok, "ops": 20}] * 7)["go"]
    r = GO.decide([ok] * 7 + [lost] + [{**ok, "solved": False}])
    assert r["failures"] == 2 and r["without_record"] == 1 and r["go"]         # a crash of ours, and a failed solve without a failed step
    assert not GO.decide([{**ok, "failed_ops": 2}] * 7)["go"]


def test_one_passing_long_solve_in_m_attempts():
    s = {p: (1 - p) ** 99.35 for p in (0.01, 0.04)}
    wrong_stop = {m: round(100 * (1 - s[0.01]) ** m, 1) for m in (3, 5, 6)}
    poor_passes = {m: round(100 * (1 - (1 - s[0.04]) ** m), 1) for m in (3, 5, 6)}
    assert wrong_stop == {3: 25.2, 5: 10.0, 6: 6.3} and poor_passes == {3: 5.1, 5: 8.4, 6: 10.0}


# ---- D6: interruptions ------------------------------------------------------------------------------------------------
BEGUN = {"boot_id": "a", "oom_kill": 3, "free_gb": 9.0, "swap_free_gb": 4.0}


def seen(*free, oom=(), signal=9, own=0.8, **kw):
    """What a living runner logs: ``free`` = the readings of the last minute; ``oom`` = the kill counter at each of them."""
    oom = oom or [3] * len(free)
    return {"seen_by_runner": True, "killed": True, "exit_signal": signal, "free_log_gb": list(free), "own_peak_gb": own,
            "planned_peak_gb": 1.1, "paused_s": 0.0, "window": [
                {"age_s": 5.0 * (len(free) - i), "free_gb": x, "swap_free_gb": 2.0, "oom_kill": c, "own_gb": own, "act": "run"}
                for i, (x, c) in enumerate(zip(free, oom))], **kw}


KILLS = {**BEGUN, "oom_kill": 9}


@pytest.mark.parametrize("now,kw,want", [
    (KILLS, seen(1.2, 0.8, 0.34), "external"),                                  # PR3, 23 December: 1.2 to 0.34 GB in two minutes
    (KILLS, seen(1.2, 0.8, 0.34, oom=(9, 9, 9)), "unproven"),                   # the counter rose earlier
    (KILLS, seen(1.2, 1.9, 2.0), "unproven"),                                   # not low at the last reading
    (KILLS, seen(), "unproven"),                                                # no reading in the last minute
    (KILLS, seen(1.2, None), "unproven"),
    (KILLS, seen(1.2, 0.34, own=None), "unproven"),                             # size of our worker unknown
    (KILLS, seen(1.2, 0.34, own=2.5), "internal"),                              # our own leak
    (KILLS, seen(1.2, 0.34, signal=11), "internal"),
    (KILLS, seen(1.2, 0.34, signal=6), "internal"),
    (KILLS, seen(1.2, 0.34, signal=15), "unproven"),                            # ended by somebody
    (KILLS, seen(1.2, 0.34, signal=None), "unproven"),
    (KILLS, seen(1.2, 0.34, python_error="MemoryError: ours"), "internal"),
    (KILLS, seen(1.2, 0.34, verdict_was_run=True), "unproven"),
    (BEGUN, seen(1.2, 0.34), "unproven"),                                       # killed, but the system killed nobody
    ({**KILLS, "boot_id": "b"}, seen(1.2, 0.34), "unproven"),
    ({**BEGUN, "boot_id": "b"}, dict(), "unproven"),                            # a restarted machine proves nothing
    (KILLS, dict(killed=True, free_log_gb=[1.2, 0.3]), "unproven"),             # nobody saw it: only the file
    (BEGUN, seen(1.8, 0.9, runner_stop=True, stop_reason="memory"), "external"),
    (BEGUN, seen(0.9, 1.8, runner_stop=True, stop_reason="memory"), "unproven"),
    (BEGUN, {**seen(3.0, 3.0, runner_stop=True, stop_reason="pause"), "paused_s": 21600.0}, "external"),
    (BEGUN, {**seen(3.0, 3.0, runner_stop=True, stop_reason="pause"), "paused_s": 21599.0}, "unproven"),
    (BEGUN, seen(1.8, 0.9, runner_stop=True), "unproven"),                       # the runner did not say why (review F4)
    (KILLS, seen(1.8, 0.9, runner_stop=True, stop_reason="time"), "internal"),  # our own time limit: never outside, memory low or not ...
    (KILLS, {**seen(1.2, 0.34, runner_stop=True, stop_reason="time"), "paused_s": 30000.0}, "internal"),       # ... pauses long or not
    (BEGUN, {**seen(0.9, 0.9, runner_stop=True, stop_reason="memory"), "paused_s": 0.0, "own_peak_gb": 2.5}, "internal"),
])
def test_only_what_the_runner_saw_in_the_last_minute_counts(now, kw, want):
    import g6_rescore as RS
    assert IN.cause(BEGUN, now, **kw)[0] == want
    f = {**dict.fromkeys(IN.FACTS), "seen_by_runner": False, "runner_stop": False, "killed": False, "free_log_gb": [], **kw}
    assert RS._outside_cause({**f, "begun": BEGUN, "now": now}) is (want == "external")      # the second implementation


def test_one_restart_and_never_a_silent_one():
    ext, no = ("external", "restart of the machine"), ("unproven", "no proof")
    assert IN.next_step([ext])[0] == "restart" and "both reported" in IN.next_step([ext])[1]
    assert IN.next_step([no])[0] == "failed" == IN.next_step([ext, ext])[0] == IN.next_step([ext, no])[0]
    assert [IN.during_solve(x) for x in (6.0, 1.9, 0.9)] == ["run", "pause", "stop"]


def test_snapshot_reads_plain_files(tmp_path):
    (tmp_path / "sys/kernel/random").mkdir(parents=True)
    (tmp_path / "sys/kernel/random/boot_id").write_text("abc\n")
    (tmp_path / "vmstat").write_text("nr_free_pages 2093137\noom_kill 9\n")
    (tmp_path / "meminfo").write_text("MemTotal:       15179052 kB\nMemAvailable:    6291456 kB\nSwapFree:        4116496 kB\n")
    assert IN.snapshot(tmp_path) == {"boot_id": "abc", "oom_kill": 9, "free_gb": 6.0, "swap_free_gb": 3.926}
    (tmp_path / "7").mkdir()
    (tmp_path / "7/status").write_text("Name:\tpython\nState:\tT (stopped)\nVmSize:\t 3145728 kB\nVmRSS:\t  524288 kB\nVmSwap:\t  262144 kB\n")
    assert IN.own_state([7, 8], tmp_path) == {"size_gb": 3.0, "rss_gb": 0.5, "swap_gb": 0.25} and IN.own_memory_gb([7], tmp_path) == 0.75
    (tmp_path / "7/status").write_text("Name:\tpython\nState:\tZ (zombie)\n")
    assert IN.own_memory_gb([7], tmp_path) is None


def test_the_planning_counts_are_the_longest_planned_solves():
    import json
    st = json.loads((HERE / "results/cost_aware_solve_study_2026-12-20.json").read_text(encoding="utf-8"))["stages"]
    for kind, key in (("random_moves", "L10"), ("uniform_state", "uniform")):
        f = max((r["first"] for r in st[key]["records"]), key=lambda x: 15.05 * x["a_to_b"] + 25.36 * x["b_to_a"]
                + 9.04 * x["reorients"] + 28 * x["length"])
        assert copy.copy(CS.PLANNING_COUNTS[kind]) == {"a_to_b": f["a_to_b"], "b_to_a": f["b_to_a"], "carry": f["reorients"],
                                                       "turn": f["length"], "t0": 1}
