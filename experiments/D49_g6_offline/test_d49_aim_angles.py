"""D49, robot of round 4 (P-277): the reader hands the expected aiming angles of each solve's plan to G4's judge.

Read in place, never changed: the ten records and plans of round 4 (PR4). No simulation, no planner."""
from __future__ import annotations

import copy
import hashlib
import json

import pytest

import d49_readonly as RO
import g6_verdict as V

RECORDS = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_r4" / "run" / "results" / "PR4"
PLANS = "experiments/D28_g4_planner/results/compiled/pilot_r4"
TIDS = tuple(f"s{n}" for n in range(28173, 28183))
NOT_COMPARED = "NOT_CHECKABLE: the angles were not compared"


def solve(tid: str) -> tuple[dict, dict]:
    """(a round 4 tour seen as a solve of the inverse scramble, its line of a trial list)."""
    rec = V.adapt_g4_record(json.loads((RECORDS / f"{tid}.json").read_text(encoding="utf-8")))
    plan = f"{PLANS}/seq_{rec['plan_meta']['seed']}.json"
    g6 = rec["g6"]
    return rec, {"exp": "G6", "tid": tid, "draw_seed": g6["draw_seed"], "scramble": {"cubie": g6["scramble"]["cubie"]}, "solution": g6["solution"],
                 "plan": plan, "plan_sha256": hashlib.sha256((RO.REPO / plan).read_bytes()).hexdigest()}


def judge(rec, t, root=RO.REPO) -> dict:
    return V.evaluate_solve(rec, V.with_angles(root, {"trials": [t]}, t, rec, root))


@pytest.mark.parametrize("tid", TIDS)
def test_a_tour_of_todays_robot_passes_with_the_angles_of_its_plan_and_never_without(tid):
    rec, t = solve(tid)
    r = judge(rec, t)
    assert r["pass"], r["failures"]
    for trial in (None, t, {**t, "aim_angles": rec["aim"]["angles_deg"]}):       # nobody can bring the angles along in a list
        r = V.evaluate_solve(rec, trial)
        assert not r["pass"] and len(r["failures"]) == 1 and NOT_COMPARED in r["failures"][0], r["failures"]


def test_a_plan_that_is_missing_altered_or_unreadable_gives_no_angles(tmp_path):
    rec, t = solve(TIDS[0])
    data = (RO.REPO / t["plan"]).read_bytes()
    f = tmp_path / t["plan"]
    f.parent.mkdir(parents=True)
    assert V.with_angles(tmp_path, {}, t, rec, tmp_path).aim_angles is None                                     # missing
    f.write_bytes(data)
    assert judge(rec, t, tmp_path)["pass"]
    f.write_bytes(data + b" ")
    assert V.with_angles(tmp_path, {}, t, rec, tmp_path).aim_angles is None                                     # same content, other bytes
    f.write_bytes(b"{")
    broken = {**t, "plan_sha256": hashlib.sha256(b"{").hexdigest()}
    for x in (t, broken, {**t, "plan": ""}, {**t, "plan": None}, {k: v for k, v in t.items() if k != "plan"}):
        r = judge(rec, x, tmp_path)
        assert not r["pass"] and any(NOT_COMPARED in y for y in r["failures"]), x


def test_other_angles_than_the_plans_fail():
    rec, t = solve(TIDS[0])
    _, other = solve(TIDS[1])
    assert any("from the plan and the fixed numbers" in x for x in judge(rec, other)["failures"])
    k = next(iter(rec["aim"]["angles_deg"]))
    turned = copy.deepcopy(rec)
    turned["aim"]["angles_deg"][k][0] += 0.0001
    assert any("from the plan and the fixed numbers" in x for x in judge(turned, t)["failures"])


@pytest.mark.parametrize("name", RO.criteria().A7D_FINGERS_BEFORE)
def test_a_solve_cannot_name_itself_after_a_round_that_flew_before_aiming(name):
    """G4 exempts D10, PR2 and PR3 by name. A record of G6 that takes such a name is judged as a solve of G6."""
    rec, t = solve(TIDS[0])
    old = copy.deepcopy(rec)
    old["experiment"] = name
    del old["aim"], old["online_rules"]["aim"], old["online_rules"]["A7d_fingers"]
    r = judge(old, t)
    assert not r["pass"] and sum("online_rules[" in x for x in r["failures"]) == 2, r["failures"]


def test_no_program_of_g6_names_an_old_round():
    """``flown_as`` is for the tests on the old records only."""
    d49 = RO.REPO / "experiments" / "D49_g6_offline"
    names = [f.name for f in (*d49.glob("g6_*.py"), *(RO.REPO / "src/rubiknetic/g6").glob("*.py"), *(RO.REPO / "experiments/D53_g6_s1_tools").glob("*.py"))
             if not f.name.startswith("test_") and "flown_as=" in f.read_text(encoding="utf-8")]
    assert names == []


def test_the_verdict_and_the_stop_of_stage_r_hand_the_angles_over():
    import inspect

    import g6_exec as X
    import g6_go as GO
    for f in (X.run_verdict, X.first_ten_failed, GO._solves, GO.earlier_set):
        assert "with_angles(" in inspect.getsource(f), f.__name__
