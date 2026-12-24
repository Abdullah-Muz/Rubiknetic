"""D61: the wrapper for G6, with MADE-UP readings and a STAND-IN solver. MuJoCo is blocked."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import copy  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g6_wrapper as W  # noqa: E402
import made_up as M  # noqa: E402
import plan_check as PC  # noqa: E402

from rubiknetic.cube_logic import GeometricCube, geometric_to_cubie, parse  # noqa: E402

RL, CHECK = M.RL, PC.PlanCheck()
SCRAMBLE, SOLUTION = M.case(20, 886000)
STATE = M.state_of(SCRAMBLE)


class Answer:
    def __init__(self, solution):
        self.solution = solution

    def to_record(self) -> dict:
        n = None if self.solution is None else len(self.solution.split())
        return {"status": "SOLVED" if n is not None else "NO_SOLUTION_WITHIN_LIMIT", "solution": self.solution, "length": n, "steps": 7}


class StandInSolver:
    """Knows the made-up solutions by the state it is given; notes everything it is given."""

    def __init__(self, answer="by state"):
        self.answer, self.got = answer, []
        self.book = {geometric_to_cubie(GeometricCube().apply_all(s)): sol for s, sol in (M.case(n, 886000 + n % 20) for n in range(1, 21))}

    def __call__(self, state, short_limit, long_limit):
        self.got.append((state, short_limit, long_limit))
        return Answer(self.book.get(state) if self.answer == "by state" else self.answer)


@pytest.fixture(scope="module")
def planner():
    return M.LP.LongPlanner()


def record(d: dict, **change) -> bytes:
    """G6's record of a logged reading, as ``g6_camera_run`` writes it."""
    c = RL.choose(d)
    g = c.gate if c.gate is not None else RL.gate(d["view1"], 2)
    return RL.canonical({"schema": "g6-start-reading-v1", "pictures": ["ab" * 32], "fields": g.record_fields(), "raw": d, **change})


def run(planner, raw, answer="by state"):
    s = StandInSolver(answer)
    return W.ReadingToPlan(s, 60, 600, planner).plan_from_reading(raw), s


@pytest.mark.parametrize("turns", [1, 2, 5, 9, 12, 17, 20])
def test_from_g6_record_to_checked_plan(planner, turns):
    scramble, solution = M.case(turns, 886000 + turns % 20)
    d = M.reading(M.state_of(scramble))
    r, s = run(planner, record(d))
    assert (r["action"], r["reason"], r["solver"]["solution"]) == ("PLAN", "planned_from_reading", solution)
    assert CHECK.check(r["plan"]) == [] and r["plan"]["hold"] == "c1"
    assert GeometricCube().apply_all(scramble).apply_all(parse(" ".join(CHECK.turned_faces(r["plan"])))).is_solved()
    assert s.got == [(geometric_to_cubie(GeometricCube().apply_all(scramble)), 60, 600)]             # the state read and the two limits, once
    assert (r["solver"]["steps"], r["solver"]["short_limit"], r["solver"]["long_limit"]) == (7, 60, 600)
    assert r["g6_reading_sha256"] == RL.sha256(record(d)) != r["logged_reading_sha256"] == RL.sha256(RL.canonical(d))
    assert r["plan"] == planner.plan(RL.canonical(d), solution)["plan"]


def test_same_bytes_again_and_the_pictures_change_only_the_hash(planner):
    a, b = (run(planner, record(M.reading(STATE)))[0] for _ in range(2))
    assert RL.canonical(a) == RL.canonical(b)
    c = run(planner, record(M.reading(STATE), pictures=[]))[0]
    assert {k for k in a if a[k] != c[k]} == {"g6_reading_sha256"}


def spoilt(change) -> bytes:
    g = json.loads(record(M.reading(STATE)))
    change(g)
    return RL.canonical(g)


OTHER = json.loads(record(M.reading(M.state_of(M.case(20, 886001)[0]))))
BEFORE_THE_SOLVER = {
    "not_json": (b"{", "malformed_g6_record"),
    "a_list": (b"[]\n", "malformed_g6_record"),
    "logged_reading_alone": (M.raw(STATE), "malformed_g6_record"),
    "scramble_in_the_record": (spoilt(lambda g: g.update(scramble="R U")), "malformed_g6_record"),
    "other_schema": (spoilt(lambda g: g.update(schema="g6-start-reading-v2")), "malformed_g6_record"),
    "other_layout": (json.dumps(json.loads(record(M.reading(STATE)))).encode(), "malformed_g6_record"),
    "field_twice": (record(M.reading(STATE)).replace(b'"pictures":', b'"pictures":[],"pictures":'), "malformed_g6_record"),
    "no_reading": (spoilt(lambda g: g.update(raw=None)), "malformed_reading"),
    "seed_in_the_reading": (spoilt(lambda g: g["raw"].update(seed=1)), "malformed_reading"),
    "unknown": (record(M.reading(STATE, "unknown")), "state_unknown"),
    "fields_of_another_cube": (spoilt(lambda g: g.update(fields=OTHER["fields"])), "fields_differ_from_logged_reading"),
    "reading_of_another_cube": (spoilt(lambda g: g.update(raw=OTHER["raw"])), "fields_differ_from_logged_reading"),
    "fields_say_unknown": (spoilt(lambda g: g["fields"].update(camera_status="UNKNOWN")), "fields_differ_from_logged_reading"),
    "one_facelet_in_the_fields": (spoilt(lambda g: g["fields"].update(camera_facelets_g6="U" * 54)), "fields_differ_from_logged_reading"),
    "one_field_missing": (spoilt(lambda g: g["fields"].pop("camera_reason")), "fields_differ_from_logged_reading"),
    "second_view": (record(M.reading(STATE, "fused")), "start_after_second_view_not_supported"),
    "solved": (record(M.reading(M.state_of([]))), "cube_read_as_solved"),
}


@pytest.mark.parametrize("name", BEFORE_THE_SOLVER)
def test_stops_before_the_solver_is_asked(planner, name):
    raw, why = BEFORE_THE_SOLVER[name]
    r, s = run(planner, raw)
    assert (r["action"], r["plan"], r["solver"], s.got) == ("SAFE_STOP", None, {"solution": None}, [])
    assert r["reason"].startswith(why)


@pytest.mark.parametrize("answer,why", [(None, "no_solution_within_limit"), (M.case(20, 886001)[1], "solution_does_not_solve_reading"),
                                        (SOLUTION + " U", "solution_longer_than_20_turns"), ("", "solution_does_not_solve_reading"), ("R3", "malformed_solution")])
def test_an_answer_that_is_no_solution_stops_and_stays_visible(planner, answer, why):
    r, s = run(planner, record(M.reading(STATE)), answer)
    assert (r["action"], r["plan"], r["reason"], len(s.got)) == ("SAFE_STOP", None, why, 1)
    assert r["solver"]["solution"] == answer and r["solver"]["steps"] == 7


def test_a_stop_of_the_planner_keeps_its_reason_and_the_solution(planner):
    class NoPlan:
        files = planner.planner.files

        def plan(self, *a):
            return None
    r, _ = run(M.LP.LongPlanner(NoPlan()), record(M.reading(STATE)))
    assert (r["reason"], r["solver"]["solution"], r["plan"]) == ("no_plan", SOLUTION, None)


def test_an_error_of_the_solver_is_not_hidden(planner):
    def broken(*a):
        raise ValueError("limits")
    with pytest.raises(ValueError, match="limits"):
        W.ReadingToPlan(broken, 0, 0, planner).plan_from_reading(record(M.reading(STATE)))


def test_the_limits_have_no_default_and_the_solver_is_not_copied():
    with pytest.raises(TypeError):
        W.ReadingToPlan(StandInSolver())
    src = Path(W.__file__).read_text(encoding="utf-8")
    assert "import reading_solver" not in src and "_search" not in src and "cube_solve" not in src


def test_the_input_is_not_changed(planner):
    raw = record(M.reading(STATE))
    keep = copy.deepcopy(raw)
    run(planner, raw)
    assert raw == keep


def test_changed_planner_files_stop_before_the_solver(monkeypatch):
    PF = M.LP.PF
    disk = {**PF.on_disk(), next(iter(PF.PINNED)): "0" * 64}
    monkeypatch.setattr(PF, "on_disk", lambda: disk)
    r = W.ReadingToPlan(lambda *a: pytest.fail("the solver was asked"), 1, 2).plan_from_reading(record(M.reading(STATE)))
    assert r["action"] == "SAFE_STOP" and r["reason"].startswith("planner_files_changed: ") and r["plan"] is None and r["solver"] == {"solution": None}
