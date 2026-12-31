"""Tests of the step-limited solver for the camera route (choice K; ``rubiknetic.g6.reading_solver``). Symbolic only, no MuJoCo.
Draws: 885900-885999, the test share of the development block of ``reading_solver_study.py``."""
from __future__ import annotations

import ast
import inspect
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import reading_solver_study as ST

from rubiknetic.cube_logic import SOLVED, CubieCube, Move, random_scramble
from rubiknetic.cube_logic.cubie import BASIC
from rubiknetic.cube_logic.notation import FACES
from rubiknetic.cube_solve import solver as OLD
from rubiknetic.g6 import reading_solver as RS
from rubiknetic.g6.cube import uniform_random_state

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results" / "reading_solver_study_10M_12M_2026-12-24.json"
LIMITS = (60_000, 120_000)                       # small, for speed; not the proposed limits
STATES = [uniform_random_state(885900 + i) for i in range(5)] + [SOLVED.apply_all(random_scramble(n, 885910 + n)) for n in (3, 7, 10, 14)]


def answers() -> list:
    return [RS.solve_reading(s, *LIMITS).to_record() for s in STATES]


@pytest.fixture(scope="module")
def first():
    return answers()


def test_every_solution_is_right_in_the_geometric_model(first):
    solved = [(s, r) for s, r in zip(STATES, first) if r["status"] == RS.SOLVED]
    assert len(solved) >= 6
    for s, r in solved:
        assert ST.check(s, r["solution"]) and r["length"] == len(r["solution"].split()) <= 20
    for n, s, r in zip((3, 7, 10), STATES[5:], first[5:]):
        assert r["length"] <= 10 and ST.check(s, r["solution"], random_scramble(n, 885910 + n))
    assert not ST.check(STATES[0], "R U") and not ST.check(STATES[5], "R U", random_scramble(3, 885913))      # the check can say no


def test_same_answer_again_and_with_new_tables(first, monkeypatch):
    assert answers() == first
    monkeypatch.setattr(OLD, "_TABLES", None)
    assert answers() == first


def test_same_answer_in_two_processes_with_other_hash_seeds(first):
    code = "import json, test_d49_reading_solver as T; print(json.dumps([T.answers(), hash('a')]))"
    seen = []
    for seed in ("1", "4242"):                   # one after the other
        env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": os.pathsep.join([str(HERE), str(HERE.parents[1] / "src")])}
        r = subprocess.run([sys.executable, "-B", "-c", code], env=env, capture_output=True, text=True, timeout=120, check=True)
        seen.append(json.loads(r.stdout))
    assert seen[0][1] != seen[1][1]              # the hash seed was really another one
    assert seen[0][0] == seen[1][0] == first


def test_the_committed_study_gives_the_same_answers_here():
    data = json.loads(RESULTS.read_text(encoding="utf-8"))
    assert data["proposed_limits"] == [ST.SHORT, ST.LONG]
    for part in ("uniform", "walk10", "walks"):
        rows = [r for r in data[part]["rows"] if r["steps"] < 40_000][:5]
        assert len(rows) == 5
        for r in rows:
            now = RS.solve_reading(ST.made(part, r["draw"])[0], ST.SHORT, ST.LONG).to_record()
            assert now == {k: r[k] for k in now}


def test_a_step_is_one_visit_and_the_limit_stops_the_search():
    state = STATES[7]                            # ten turns
    free = RS.solve_reading(state, 10**6, 6)
    assert free.status == RS.SOLVED and free.direction is None and free.short_steps > 100
    exact = RS.solve_reading(state, free.short_steps, 6)
    assert exact == free
    cut = RS.solve_reading(state, free.short_steps - 1, 6)
    assert cut.status == RS.NO_SOLUTION and cut.moves is None and cut.short_limit_reached
    assert cut.short_steps == free.short_steps - 1 and cut.long_steps <= 6

    visits = {"p1": 0, "p2": 0, "tick": 0}       # counted from outside, not with the solver's own counter

    def watch(frame, event, _arg):
        if event == "call" and frame.f_code.co_name in visits and frame.f_code.co_filename == OLD.__file__:
            visits[frame.f_code.co_name] += 1
    for limit, extra in ((free.short_steps, 0), (50, 1)):          # the refused step is asked for, and not made
        visits.update(p1=0, p2=0, tick=0)
        sys.setprofile(watch)
        try:
            _, used, stopped = RS._first(state, 10, limit)
        finally:
            sys.setprofile(None)
        assert visits["tick"] == used + extra and stopped is bool(extra) and used <= limit


def test_no_solution_is_said_and_never_more_steps_than_allowed():
    for s in STATES[:3]:
        r = RS.solve_reading(s, 100, 600)
        assert r.to_record() == {"status": "NO_SOLUTION_WITHIN_LIMIT", "solution": None, "length": None, "steps": 700, "short_steps": 100,
                                 "long_steps": 600, "short_limit_reached": True, "direction": None}


def test_all_six_directions_give_right_solutions():
    """States and steps of the study's part ``six`` (draws 885007, 885015): the quickest find of each direction."""
    for draw, d, steps in ((885015, 0, 22954), (885015, 1, 15433), (885015, 2, 26170), (885015, 3, 1396), (885007, 4, 1425), (885015, 5, 249)):
        s = uniform_random_state(draw)
        moves, used = RS._in_direction(s, d, steps)
        assert used == steps and ST.check(s, " ".join(map(str, moves)))
        assert RS._in_direction(s, d, steps - 1) == (None, steps - 1)


def test_the_turned_cube_is_the_same_cube():
    for f in FACES:
        for q in (1, 2, 3):
            back = Move(RS._FACE_BACK[f], q)
            assert RS._TURN_BACK.multiply(SOLVED.apply(back)).multiply(RS._TURN) == SOLVED.apply(Move(f, q))
    assert RS._TURN.multiply(RS._TURN).multiply(RS._TURN) == SOLVED != RS._TURN and set(BASIC) == set(RS._FACE_BACK)


def test_solved_cube_and_single_turns():
    """The first solution of at most ten turns is taken, not the shortest: a cube one turn from solved can get more than one turn."""
    r = RS.solve_reading(SOLVED, 10, 6)
    assert r.status == RS.SOLVED and r.moves == () and r.to_record()["solution"] == ""
    for f in FACES:
        for q in (1, 2, 3):
            r = RS.solve_reading(SOLVED.apply(Move(f, q)), 10_000, 6)
            assert r.direction is None and 1 <= len(r.moves) <= 10 and ST.check(SOLVED.apply(Move(f, q)), r.to_record()["solution"])


def test_impossible_states_and_bad_limits_are_refused():
    ok = STATES[0]
    parts = {k: getattr(ok, k) for k in ("cp", "co", "ep", "eo")}
    swap = lambda t: (t[1], t[0], *t[2:])  # noqa: E731
    bad = [{"co": ((ok.co[0] + 1) % 3, *ok.co[1:])}, {"eo": (1 - ok.eo[0], *ok.eo[1:])}, {"cp": swap(ok.cp)}, {"ep": swap(ok.ep)},
           {"cp": (ok.cp[1], *ok.cp[1:])}, {"ep": ok.ep[:11]}, {"co": (3, *ok.co[1:])}, {"eo": (-1, *ok.eo[1:])}]
    for b in bad:
        with pytest.raises(ValueError):
            RS.solve_reading(CubieCube(**{**parts, **b}), *LIMITS)
    for wrong in (None, parts, "U R", CubieCube(**{**parts, "cp": list(ok.cp)}), CubieCube(**{**parts, "co": tuple(np.array(ok.co))}),
                  CubieCube(**{**parts, "eo": tuple(bool(v) for v in ok.eo)}), CubieCube(**{**parts, "cp": tuple(float(v) for v in ok.cp)})):
        with pytest.raises(TypeError):
            RS.solve_reading(wrong, *LIMITS)
    for a, b in ((0, 6), (-1, 6), (1.5, 6), (True, 6), (None, 6), (1, 0), (1, 7), (1, 6.0), (1, None), (float("inf"), 6)):
        with pytest.raises(ValueError):
            RS.solve_reading(ok, a, b)


def test_only_state_and_limits_go_in():
    p = inspect.signature(RS.solve_reading).parameters
    assert list(p) == ["state", "short_limit", "long_limit"] and all(v.default is inspect.Parameter.empty for v in p.values())


def test_no_clock_and_no_chance_in_the_source():
    tree = ast.parse(Path(RS.__file__).read_text(encoding="utf-8"))
    imported = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imported |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            imported.add("." * n.level + (n.module or ""))
    assert imported == {"__future__", "dataclasses", "..cube_logic.cubie", "..cube_logic.notation", "..cube_solve.solver", ".cube"}
    words = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not words & {"time", "random", "perf_counter", "monotonic", "environ", "getenv", "open", "hash", "id", "set", "eval", "exec", "__import__"}
    old = ast.parse(Path(OLD.__file__).read_text(encoding="utf-8"))
    assert not {a.name for n in ast.walk(old) if isinstance(n, ast.Import) for a in n.names} & {"random", "secrets", "os", "threading"}
    assert not any(isinstance(n, ast.Attribute) and n.attr == "random" for n in ast.walk(old))


@pytest.mark.parametrize("clock", [lambda: 1e300, lambda: float("inf"), lambda: float("nan"), lambda: -1e300])
def test_a_wild_clock_changes_nothing(clock, first, monkeypatch):
    """The imported search looks at the clock at every 1024th step. Whatever it says, the answer is the same."""
    class Clock:
        perf_counter = staticmethod(clock)
    monkeypatch.setattr(OLD, "time", Clock)
    assert [RS.solve_reading(s, *LIMITS).to_record() for s in STATES[:4]] == first[:4]


def test_not_connected_yet():
    """The runner and its interface do not name the module: connecting it is a separate, later step. It is on the pinned list already (review, part B)."""
    for f in ("g6_camera_g5.py", "g6_camera_run.py", "g6_camera_start.py", "g6_exec.py", "g6_go.py"):
        assert "reading_solver" not in (HERE / f).read_text(encoding="utf-8")
    assert "\"src/rubiknetic/g6/reading_solver.py\"" in (HERE / "g6_integrity.py").read_text(encoding="utf-8")
