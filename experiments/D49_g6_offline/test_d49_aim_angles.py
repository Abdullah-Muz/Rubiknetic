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
        assert not r["pass"] and [x.split("]")[0] for x in r["failures"]] == ["[8 thresholds", "[8 aim"] and NOT_COMPARED in r["failures"][0], r["failures"]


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


# ---- the second reckoning (g6_rescore) ------------------------------------------------------------------------------------------------
def test_three_reckonings_give_the_same_angles_on_every_stored_plan():
    """G4's judge, the robot's own program and the second scorer were written separately; on every compiled plan of the repository (rounds and
    batches) the first and the last agree to all four decimals."""
    import g6_rescore as RS
    N = json.loads(RS.AIM_NUMBERS.read_bytes())["fixed_numbers"]
    seen = angles = 0
    for f in sorted((RO.REPO / PLANS).parent.glob("*/seq_*.json")):
        plan = json.loads(f.read_text(encoding="utf-8"))
        if plan.get("fail") is not None or not plan.get("ops"):
            continue
        want = RO.aim_check().expected(plan)
        assert RS.aim_from_plan(plan, N) == want, f.name
        seen, angles = seen + 1, angles + len(want)
    assert seen >= 40 and angles >= 40, (seen, angles)
    for tid in TIDS:                                                              # and what the robot itself used in round 4
        rec, t = solve(tid)
        assert RS.aim_from_plan(json.loads((RO.REPO / t["plan"]).read_bytes()), N) == rec["aim"]["angles_deg"]


def test_the_second_reckoning_follows_every_fixed_number():
    """Change any fixed number that a plan uses: both reckonings must move together."""
    import g6_rescore as RS
    N = json.loads(RS.AIM_NUMBERS.read_bytes())["fixed_numbers"]
    plans = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((RO.REPO / PLANS).glob("seq_*.json"))]
    first, moved = [RO.aim_check().expected(p) for p in plans], 0

    def leaves(x, path=()):
        if isinstance(x, (dict, list)):
            for k, v in (x.items() if isinstance(x, dict) else enumerate(x)):
                yield from leaves(v, (*path, k))
        elif isinstance(x, float):
            yield path
    for path in leaves({k: v for k, v in N.items() if k not in ("start_direction_of_the_hand", "learnt_from")}):
        M = copy.deepcopy(N)
        box = M
        for k in path[:-1]:
            box = box[k]
        box[path[-1]] += 0.05
        a, b = [RO.aim_check().expected(p, M) for p in plans], [RS.aim_from_plan(p, M) for p in plans]
        assert a == b, path
        moved += a != first
    assert moved >= 20
    general = copy.deepcopy(N)                                                    # slopes as tables by side, as the file may hold them
    for q in ("half_turn", "quarter_turn"):
        general[q]["slope"] = {s: [[-1.1, 0.2, 0.1], [0.05, -0.9, 0.0], [0.1, 0.3, -0.7]] for s in ("+x", "+y", "-y")}
        general[q]["push"]["+x'"] = [0.0, -0.2, 0.3]
    assert [RO.aim_check().expected(p, general) for p in plans] == [RS.aim_from_plan(p, general) for p in plans]


def test_the_second_scorer_holds_the_registered_number_and_imports_nothing_of_the_first():
    import ast

    import g6_rescore as RS
    assert RS.AIM_NUMBERS_SHA256 == RO.criteria().AIM_NUMBERS_SHA256 == RO.aim_check().REGISTERED and "8 aim" in RS.RESCORE_SCOPE
    assert RS.AIM_MAX_DEG == RO.criteria().AIM_LIMIT_DEG
    tree = ast.parse((RO.HERE / "g6_rescore.py").read_text(encoding="utf-8"))
    names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not {x for x in names if "aim" in x or "criteria" in x}


def test_both_scorers_say_the_same_about_the_angles(tmp_path):
    import g6_rescore as RS
    rec, t = solve(TIDS[0])
    _, other = solve(TIDS[1])
    k = next(iter(rec["aim"]["angles_deg"]))

    def change(f):
        r = copy.deepcopy(rec)
        f(r)
        return r
    cases = [(rec, t, RO.REPO, False), (rec, {**t, **{q: other[q] for q in ("plan", "plan_sha256")}}, RO.REPO, True), (rec, t, tmp_path, True), (rec, {**t, "plan_sha256": "0" * 64}, RO.REPO, True),
             (change(lambda r: r["aim"]["angles_deg"][k].__setitem__(1, 0.5)), t, RO.REPO, True), (change(lambda r: r["aim"]["angles_deg"].pop(k)), t, RO.REPO, True),
             (change(lambda r: r.pop("aim")), t, RO.REPO, True), (change(lambda r: r["online_rules"].pop("aim")), t, RO.REPO, True),
             (change(lambda r: r["online_rules"].update(aim="0" * 64)), t, RO.REPO, True), (change(lambda r: r.update(void=True)), t, RO.REPO, False)]
    for i, (r, trial, root, bad) in enumerate(cases):
        first = [x for x in judge(r, trial, root)["failures"] if x.startswith("[8 aim]")]
        second = RS.aim_problem(tmp_path, {}, trial, r, root)
        assert (bool(first), second is not None) == (bad, bad), (i, first, second)
    assert RS.aim_problem(tmp_path, {}, t, rec, None).startswith("NOT_CHECKABLE")                    # no root: nothing compared, never good


# ---- a plan file that cannot be read just now (second reading, finding 3) ----------------------------------------------------------------
@pytest.fixture
def locked(monkeypatch):
    """Plan files whose reading fails, as with a file that another program holds. A set of names."""
    names, real = set(), RO.Path.read_bytes

    def read(self):
        if self.name in names and self.exists():
            raise PermissionError(13, "locked", str(self))
        return real(self)
    monkeypatch.setattr(RO.Path, "read_bytes", read)
    return names


def test_a_plan_that_cannot_be_read_now_is_neither_missing_nor_altered(tmp_path, locked):
    rec, t = solve(TIDS[0])
    good = V.with_angles(RO.REPO, {}, t, rec, RO.REPO)
    assert good.unreadable is None and good.aim_angles
    locked.add(RO.Path(t["plan"]).name)
    j = V.with_angles(RO.REPO, {}, t, rec, RO.REPO)
    assert j.aim_angles is None and "PermissionError" in j.unreadable
    e = V.evaluate_solve(rec, j)
    assert not e["pass"] and V.only_angles_missing(e)
    worse = copy.deepcopy(rec)
    worse["residual_end_max_deg"] = 9.0
    assert not V.only_angles_missing(V.evaluate_solve(worse, j))
    missing = V.with_angles(tmp_path, {}, t, rec, tmp_path)
    altered = V.with_angles(RO.REPO, {}, {**solve(TIDS[1])[1], "plan_sha256": "0" * 64}, rec, RO.REPO)
    assert missing.unreadable is None and altered.unreadable is None and missing.aim_angles is None and altered.aim_angles is None


def test_stage_r_is_not_stopped_for_good_by_a_plan_that_cannot_be_read_now(tmp_path, monkeypatch, locked):
    """Nine of ten failed, the tenth passed, and its plan is locked for a moment: no stop is written, no solve begun, no verdict given."""
    import g6_exec as X
    import g6_pose_rescore as PR
    trials, last = [], TIDS[9]
    (tmp_path / "G6").mkdir()
    for tid in TIDS:
        rec, t = solve(tid)
        if tid != last:
            rec["residual_end_max_deg"] = 9.0
        (tmp_path / "G6" / f"{tid}.json").write_text(json.dumps(rec), encoding="utf-8")
        trials.append(t)
    doc, written = {"mode": "scored", "trials": trials}, []
    monkeypatch.setattr(PR, "run_failures", lambda out, d: {})
    monkeypatch.setattr(X, "startable", lambda ts, *a: list(ts))
    monkeypatch.setattr(X, "stage_r_stop_applies", lambda d: True)
    monkeypatch.setattr(X.GI, "declare_stop", lambda *a: written.append(a))
    ask = lambda: X.stage_r_stop_now(tmp_path, doc, tmp_path / "reg", "a", [], lambda s: None, RO.REPO)  # noqa: E731
    ask()                                                                                       # readable: the tenth passed, no stop
    locked.add(RO.Path(trials[9]["plan"]).name)
    with pytest.raises(X.Interrupted, match="not decided"):
        ask()
    with pytest.raises(X.Refusal, match="nothing is decided"):
        X.first_ten_failed(tmp_path, doc, tmp_path / "reg", RO.REPO)
    assert written == []
    locked.clear()
    locked.add(RO.Path(trials[0]["plan"]).name)                                                  # a solve that failed anyway needs no plan to be failed
    ask()
    trials[9]["plan_sha256"] = "0" * 64                                                          # altered stays failed: now all ten are
    with pytest.raises(X.StageRStopped):
        ask()
    assert len(written) == 1


def test_the_verdict_and_the_go_rule_refuse_instead_of_counting_a_failure(tmp_path):
    import inspect

    import g6_exec as X
    import g6_go as GO
    j = V.JudgedTrial(tid="x")
    assert X.readable(j) is j
    j.unreadable = "PermissionError"
    with pytest.raises(X.Refusal, match="ask again"):
        X.readable(j)
    assert "readable(V.with_angles(" in inspect.getsource(X.run_verdict) and "X.readable(V.with_angles(" in inspect.getsource(GO._solves)
    assert "if j.unreadable" in inspect.getsource(GO.earlier_set)


# ---- steps that the table does not know (second reading, finding 4) ----------------------------------------------------------------------
def test_a_step_the_table_does_not_know_is_named_and_the_angles_stay_the_judges(monkeypatch):
    """FACT: eight of the ten plans of round 4 hold a carry that the table does not know (it counts as zero). Then one handoff pair is taken out as well."""
    names = {tid: V.with_angles(RO.REPO, {}, solve(tid)[1], solve(tid)[0], RO.REPO).unknown_steps for tid in TIDS}
    assert names["s28173"] == ["carry +y+z > -z-y"] and names["s28176"] == names["s28177"] == [] and sum(map(bool, names.values())) == 8
    A, (rec, t) = RO.aim_check(), solve("s28176")
    N = A.fixed_numbers()
    plan = json.loads((RO.REPO / t["plan"]).read_bytes())
    noted: list = []
    A.expected(plan, {**N, "added_by_a_pair": V._Noting({}, "handoff pair", noted)})
    pair = noted[0].removeprefix("handoff pair ")
    less = {**N, "added_by_a_pair": {k: v for k, v in N["added_by_a_pair"].items() if k != pair}}
    monkeypatch.setattr(A, "fixed_numbers", lambda: copy.deepcopy(less))
    j = V.with_angles(RO.REPO, {}, t, rec, RO.REPO)
    assert j.unknown_steps == [f"handoff pair {pair}"] and j.aim_angles == A.expected(plan, less)
    r = V.unknown_steps_report({"a": {"aim_steps_not_in_table": j.unknown_steps}, "b": {"aim_steps_not_in_table": []}, "c": {"status": "NOT_STARTED"}})
    assert set(r["solves"]) == {"a"} and "open question to the user" in r["statement"] and V.unknown_steps_report({})["statement"] is None


def test_an_unknown_step_does_not_change_the_result_of_a_solve():
    rec, t = solve(TIDS[0])
    j = V.with_angles(RO.REPO, {}, t, rec, RO.REPO)
    j.unknown_steps = ["carry +x+y > -z+y"]
    assert V.evaluate_solve(rec, j)["pass"] is True
