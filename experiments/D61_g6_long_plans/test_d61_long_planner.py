"""D61 tests, on MADE-UP readings only. MuJoCo is blocked. Run (WSL): PYTHONPATH=src python -B -m pytest -p no:cacheprovider -o addopts="" THIS_FILE

The two-process check is ``check_two_processes.sh`` (one Python process at a time).
"""
import sys

sys.modules["mujoco"] = None                                         # any import of MuJoCo raises ImportError
sys.dont_write_bytecode = True

import ast  # noqa: E402
import copy  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import made_up as M  # noqa: E402
import plan_check as PC  # noqa: E402

from rubiknetic.cube_logic import SOLVED, GeometricCube, geometric_to_cubie, parse  # noqa: E402

RL = M.RL
CHECK = PC.PlanCheck()
CASES = [(n, 886000 + n % 20, how) for n in range(1, 21) for how in ("view1", "fused")]


@pytest.fixture(scope="module")
def planner():
    return M.LP.LongPlanner()


@pytest.fixture(scope="module")
def full(planner):
    """A plan of 20 turns: (scramble, solution, result)."""
    scramble, solution = M.case(20, 886000)
    r = planner.plan(M.raw(M.state_of(scramble)), solution)
    assert r["action"] == "PLAN"
    return scramble, solution, r


@pytest.mark.parametrize("turns,seed,how", CASES)
def test_plan_is_legal_and_solves_the_cube(planner, turns, seed, how):
    scramble, solution = M.case(turns, seed)
    r = planner.plan(M.raw(M.state_of(scramble), how), solution)
    assert (r["action"], r["used"]) == ("PLAN", how)
    assert CHECK.check(r["plan"]) == []
    moved = CHECK.turned_faces(r["plan"])
    assert len(moved) == turns
    done = parse(" ".join(moved))                                    # worked out from the geometry of the plan, not read from it
    end = GeometricCube().apply_all(scramble).apply_all(done)
    assert end.is_solved()
    assert geometric_to_cubie(GeometricCube().apply_all(scramble)).apply_all(done) == SOLVED
    assert r["plan"]["start_grasp"] == (RL.START_GRASP if how == "view1" else RL.VIEW2_GRASP)
    assert (r["plan"]["already_done"] is None) == (how == "view1")
    assert sum(r["plan"]["counts"].values()) == len(r["plan"]["steps"])


def test_allowed_set_is_the_17_edges_of_g4_round_2(planner):
    assert CHECK.allowed == planner.planner.allowed
    kinds = [e[0] for e in CHECK.allowed]
    assert [kinds.count(k) for k in ("handoff", "reorient", "turn")] == [6, 3, 8]


# ------------------------------------------------------------------------------------------------- the check finds planted errors
def test_check_finds_every_single_missing_step(full):
    plan = full[2]["plan"]
    for i in range(len(plan["steps"])):
        p = copy.deepcopy(plan)
        del p["steps"][i]
        assert CHECK.check(p), f"step {i} missing and not noticed"


def test_check_finds_every_exchange_of_two_neighbours(full):
    plan = full[2]["plan"]
    for i in range(len(plan["steps"]) - 1):
        p = copy.deepcopy(plan)
        p["steps"][i], p["steps"][i + 1] = p["steps"][i + 1], p["steps"][i]
        if p["steps"] != plan["steps"]:
            assert CHECK.check(p), f"steps {i} and {i + 1} exchanged and not noticed"


@pytest.mark.parametrize("what", ["move", "quarter", "side", "grasp", "turner", "carry", "start", "names", "edge"])
def test_check_finds_a_changed_plan(full, what):
    p = copy.deepcopy(full[2]["plan"])
    turn = next(s for s in p["steps"] if s["kind"] == "turn")
    hand = next(s for s in p["steps"] if s["kind"] == "handoff")
    carry = next(s for s in p["steps"] if s["kind"] == "reorient")
    if what == "move":                                               # another face, in the step and in the list of turns
        k = p["turns"].index(turn["move"])
        turn["move"] = p["turns"][k] = {"U": "R", "R": "F", "F": "D", "D": "L", "L": "B", "B": "U"}[turn["move"][0]] + turn["move"][1:]
    elif what == "quarter":
        turn["edge"][3] = turn["edge"][3] % 3 + 1
    elif what == "side":
        turn["face_dir"] = {"+": "-", "-": "+"}[turn["face_dir"][0]] + turn["face_dir"][1]
    elif what == "grasp":
        hand["edge"][4] = next(g for g in CHECK.grasps if g != hand["edge"][4] and CHECK.grasps[g]["tip"] == CHECK.grasps[hand["edge"][4]]["tip"])
    elif what == "turner":
        turn["edge"][2] = next(g for g in CHECK.grasps if CHECK.grasps[g]["tip"] == "p97")
    elif what == "carry":
        carry["R_after"] = carry["R_before"]
    elif what == "start":
        p["start_grasp"] = RL.VIEW2_GRASP
    elif what == "names":
        p["turns"] = p["turns"][:-1]
    else:
        CHECK_ALL = CHECK.handoffs - {e[1:] for e in CHECK.allowed if e[0] == "handoff"}
        hand["edge"] = ["handoff", *sorted(CHECK_ALL)[0]]
    assert CHECK.check(p)


def test_check_imports_no_planner_code():
    names = {a.name.split(".")[0] for n in ast.walk(ast.parse((HERE / "plan_check.py").read_text())) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module.split(".")[0] for n in ast.walk(ast.parse((HERE / "plan_check.py").read_text())) if isinstance(n, ast.ImportFrom)}
    assert names == {"__future__", "hashlib", "heapq", "json", "pathlib", "numpy", "pinned_files"}
    src = (HERE / "pinned_files.py").read_text()                     # only fixed hashes and names: no planner code comes in through it
    assert {n.module if isinstance(n, ast.ImportFrom) else n.names[0].name for n in ast.walk(ast.parse(src)) if isinstance(n, (ast.Import, ast.ImportFrom))} == {"__future__", "hashlib", "json", "pathlib"}


@pytest.mark.parametrize("change", [lambda m: [[v + 1e-9 for v in row] for row in m], lambda m: [[-v for v in row] for row in m], lambda m: m[:2], lambda m: None,
                                    lambda m: [["1", 0, 0], [0, 1, 0], [0, 0, 1]], lambda m: [m[0], m[0], m[2]]])
@pytest.mark.parametrize("which", ["R_before", "R_after"])
def test_check_takes_a_matrix_as_it_stands(full, change, which):
    p = copy.deepcopy(full[2]["plan"])
    carry = next(s for s in p["steps"] if s["kind"] == "reorient")
    carry[which] = change(carry[which])
    assert CHECK.check(p)


def test_cost_is_the_least_one_and_worked_out_without_the_planner(planner):
    for turns, seed in ((4, 886004), (13, 886013)):
        scramble, solution = M.case(turns, seed)
        p = planner.plan(M.raw(M.state_of(scramble)), solution)["plan"]
        assert CHECK.least_cost(p["start_grasp"], None, solution.split()) == p["cost"]
        for wrong in ([p["cost"][0] + 1, p["cost"][1]], [p["cost"][0], p["cost"][1] - 1], tuple(p["cost"]), None):
            assert CHECK.check({**p, "cost": wrong})


# ------------------------------------------------------------------------------------------------- the planner runs the check (R3), hold (R4)
class NeverPlan:
    def plan(self, *a):
        raise AssertionError("the planner must not be called")


STATE20 = M.state_of(M.case(20, 886000)[0])
SOL20 = M.case(20, 886000)[1]


class Spoilt:
    """The real planner; its plan is changed before it is handed over."""

    def __init__(self, real, change):
        self.real, self.change = real, change

    def plan(self, moves, grasp):
        p = copy.deepcopy(self.real.plan(moves, grasp))
        self.change(p)
        return p



def _other_way(p):
    s = next(s for s in p["steps"] if s["kind"] == "handoff")
    s["edge"][1], s["edge"][3] = s["edge"][3], s["edge"][1]


SPOIL = {"cost": lambda p: p.update(cost=[1, 1]), "handoff": _other_way,
         "carry": lambda p: next(s for s in p["steps"] if s["kind"] == "reorient").update(R_after=[[0.6, 0, 0], [0, 0.6, 0], [0, 0, 0.6]]),
         "unrun": lambda p: p["unrun_edges"].append(["turn"])}


@pytest.mark.parametrize("what", SPOIL)
def test_a_plan_that_fails_the_check_is_never_returned(planner, what):
    r = M.LP.LongPlanner(Spoilt(planner.planner, SPOIL[what])).plan(M.raw(STATE20), SOL20)
    assert (r["action"], r["plan"]) == ("SAFE_STOP", None) and r["reason"].startswith("plan_check_failed: ")
    assert r["solver"]["solution"] == SOL20


def test_a_plan_that_cannot_be_followed_is_a_stop_and_no_crash(planner):
    class Blind(PC.PlanCheck):
        def check(self, plan):
            raise KeyError("edge")
    r = M.LP.LongPlanner(planner.planner, Blind()).plan(M.raw(STATE20), SOL20)
    assert (r["plan"], r["reason"]) == (None, "plan_check_failed: cannot be followed (KeyError)")


def test_result_names_the_files_also_when_it_stops(planner):
    import hashlib
    r = planner.plan(b"", SOL20)
    assert set(r["files"]) == {f"experiments/{x}" for x in ("D22_face_reach/graph.py", "D22_face_reach/results/graph.json", "D22_face_reach/results/reach.json",
                                                            "D28_g4_planner/planner.py", "D28_g4_planner/results/coverage_coax_L6.json")}
    for name, h in r["files"].items():
        assert hashlib.sha256((PC.REPO / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == h


def test_planner_and_check_must_use_the_same_data(planner):
    c = PC.PlanCheck()
    c.files = {**c.files, "experiments/D22_face_reach/results/reach.json": "0" * 64}
    with pytest.raises(RuntimeError, match="same data"):
        M.LP.LongPlanner(planner.planner, c)


def test_another_module_called_graph_is_refused(planner, monkeypatch):
    import types
    monkeypatch.setattr(planner.planner._mod, "GR", types.SimpleNamespace(**{**vars(planner.planner._mod.GR), "__file__": "/somewhere/graph.py"}))
    with pytest.raises(RuntimeError, match="graph"):
        M.LP.LongPlanner()


@pytest.mark.parametrize("hold", ["straddle", "", None, "C1", 0.014])
def test_only_c1_is_planned(hold):
    r = M.LP.LongPlanner(NeverPlan()).plan(M.raw(STATE20), SOL20, hold)
    assert (r["action"], r["plan"], r["reason"]) == ("SAFE_STOP", None, "hold_not_covered_by_g4")


@pytest.mark.parametrize("hold", ["straddle", None])
def test_check_refuses_a_plan_for_another_hold(full, hold):
    p = {**full[2]["plan"], "hold": hold}
    assert CHECK.check(p) and CHECK.check({k: v for k, v in p.items() if k != "hold"})


# ------------------------------------------------------------------------------------------------- safe stops
def swapped(state: str, a: int, b: int) -> str:
    s = list(state)
    s[a], s[b] = s[b], s[a]
    return "".join(s)


def first_pair(state: str) -> tuple[int, int]:
    return next((a, b) for a in range(54) for b in range(a + 1, 54) if state[a] != state[b] and a % 9 != 4 and b % 9 != 4)


def broken(change) -> bytes:
    d = M.reading(STATE20)
    change(d)
    return RL.canonical(d)


READINGS = {
    "unknown": (M.raw(STATE20, "unknown"), "state_unknown"),
    "impossible": (RL.canonical(M.reading(swapped(STATE20, *first_pair(STATE20)))), "state_unknown"),
    "one_letter_unread_but_known": (broken(lambda d: d["view1"].update(state="?" + STATE20[1:])), "state_unknown"),
    "state_against_letters": (RL.canonical(RL.make("r001", M.known(STATE20, swapped(STATE20, *first_pair(STATE20))))), "state_unknown"),
    "no_state": (broken(lambda d: d["view1"].update(state=None)), "state_unknown"),
    "seed_in_reading": (broken(lambda d: d.update(seed=886000)), "malformed_reading"),
    "wrong_schema": (broken(lambda d: d.update(schema="d59-g5-logged-reading-v2")), "malformed_reading"),
    "grasp_that_does_not_fit": (broken(lambda d: d.update(grasp=RL.VIEW2_GRASP)), "malformed_reading"),
    "not_json": (b"KNOWN", "malformed_reading"),
    "empty": (b"", "malformed_reading"),
    "other_layout": (json.dumps(M.reading(STATE20)).encode(), "malformed_reading"),
}


@pytest.mark.parametrize("name", READINGS)
def test_bad_reading_is_refused_before_planning(name):
    raw, why = READINGS[name]
    r = M.LP.LongPlanner(NeverPlan()).plan(raw, SOL20)
    assert (r["action"], r["plan"]) == ("SAFE_STOP", None)
    assert r["reason"].startswith(why)


SOLUTIONS = {
    "of_another_cube": (M.case(20, 886001)[1], "solution_does_not_solve_reading"),
    "one_turn_missing": (" ".join(SOL20.split()[:-1]), "solution_does_not_solve_reading"),
    "one_turn_reversed": (" ".join([str(parse(SOL20)[0].inverse() if parse(SOL20)[0].quarter_turns != 2 else "U"), *SOL20.split()[1:]]),
                          "solution_does_not_solve_reading"),
    "empty": ("", "solution_does_not_solve_reading"),
    "22_turns": (SOL20 + " U U'", "solution_longer_than_20_turns"),
    "none": (None, "malformed_solution"),
    "bytes": (SOL20.encode(), "malformed_solution"),
    "unknown_letter": ("X " + SOL20, "malformed_solution"),
    "other_spelling": (SOL20 + " ", "malformed_solution"),
}


@pytest.mark.parametrize("name", SOLUTIONS)
def test_bad_solution_is_refused_before_planning(name):
    sol, why = SOLUTIONS[name]
    r = M.LP.LongPlanner(NeverPlan()).plan(M.raw(STATE20), sol)
    assert (r["action"], r["plan"], r["reason"]) == ("SAFE_STOP", None, why)


def test_wrong_reading_never_gives_the_plan_of_the_true_cube(planner):
    """A KNOWN reading of ANOTHER possible cube: the solution of the true cube is refused; its own solution gives a plan that leaves the true cube unsolved."""
    true, sol = M.case(20, 886000)
    other, sol2 = M.case(20, 886001)
    raw = M.raw(M.state_of(other))
    assert planner.plan(raw, sol)["reason"] == "solution_does_not_solve_reading"
    moved = parse(" ".join(CHECK.turned_faces(planner.plan(raw, sol2)["plan"])))
    assert GeometricCube().apply_all(other).apply_all(moved).is_solved()
    assert not GeometricCube().apply_all(true).apply_all(moved).is_solved()


def test_cube_read_as_solved_stops():
    r = M.LP.LongPlanner(NeverPlan()).plan(M.raw(M.state_of([])), "")
    assert (r["action"], r["reason"]) == ("SAFE_STOP", "cube_read_as_solved")


def test_planner_without_a_plan_or_with_other_turns_stops(planner):
    class None_:
        def plan(self, *a):
            return None

    class Other:
        def plan(self, moves, grasp):
            p = planner.planner.plan(moves, grasp)
            return {**p, "steps": p["steps"][:-1]}
    raw = M.raw(STATE20)
    assert M.LP.LongPlanner(None_()).plan(raw, SOL20)["reason"] == "no_plan"
    r = M.LP.LongPlanner(Other()).plan(raw, SOL20)
    assert (r["reason"], r["plan"]) == ("plan_turns_differ_from_solution", None)


# ------------------------------------------------------------------------------------------------- depends only on its inputs
def test_same_bytes_again_and_nothing_opened_while_planning(planner, full):
    seen, on = [], [True]

    def hook(event, args):
        if on[0] and (event == "open" or event.startswith(("subprocess", "socket", "os."))):
            seen.append((event, str(args)[:80]))
    first = planner.plan_bytes(M.raw(STATE20), SOL20)
    planner.plan_bytes(M.raw(M.state_of(M.case(7, 886007)[0])), M.case(7, 886007)[1])      # another plan in between
    sys.addaudithook(hook)
    again = planner.plan_bytes(M.raw(STATE20), SOL20)
    on[0] = False
    assert again == first == M.LP.LongPlanner().plan_bytes(M.raw(STATE20), SOL20)
    assert seen == []


def test_no_clock_and_no_random_module_is_imported_and_no_seed_is_named():
    src = (HERE / "long_planner.py").read_text()
    names = {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
    names |= {f"{n.module}.{a.name}" for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom) for a in n.names}
    assert names == {"__future__.annotations", "json", "sys", "pathlib.Path", "reading_log", "camera_planner.solution_solves", "pinned_files",
                     "planner_adapter.NOT_COMPILED", "planner_adapter.FrozenPlanner", "planner_adapter.GRAPH", "plan_check.HOLD", "plan_check.PlanCheck", "rubiknetic.cube_logic.parse", "rubiknetic.cube_logic.to_string"}


def test_g5_keeps_its_own_limit_of_6_turns():
    import camera_planner
    assert camera_planner.MAX_CAP == 6 and M.LP.MAX_TURNS == 20


def test_mujoco_is_blocked():
    with pytest.raises(ImportError):
        import mujoco  # noqa: F401


# ---- review finding F1: the planner's files are pinned -------------------------------------------------------------------------------------
@pytest.mark.parametrize("name", list(M.LP.PF.PINNED))
@pytest.mark.parametrize("how", ["one byte more", "missing"])
def test_a_changed_planner_file_is_a_safe_stop_before_it_is_loaded(name, how, monkeypatch):
    disk = {**M.LP.PF.on_disk(), name: "missing" if how == "missing" else "0" * 64}
    monkeypatch.setattr(M.LP.PF, "on_disk", lambda: disk)
    monkeypatch.setattr(M.LP.LongPlanner, "_frozen", staticmethod(lambda: pytest.fail("the changed planner was loaded")))
    r = M.LP.LongPlanner().plan(M.raw(STATE20), SOL20)
    assert (r["action"], r["reason"], r["plan"]) == ("SAFE_STOP", f"planner_files_changed: {name}", None) and r["files"][name] == disk[name]


def test_line_ends_do_not_count_as_a_change(tmp_path, monkeypatch):
    for f in M.LP.PF.PINNED:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_bytes((M.LP.PF.REPO / f).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    monkeypatch.setattr(M.LP.PF, "REPO", tmp_path)
    assert M.LP.PF.changed(M.LP.PF.on_disk()) == []
    (tmp_path / f).unlink()
    assert M.LP.PF.changed(M.LP.PF.on_disk()) == [f]


def test_the_name_of_the_edge_set_follows_from_the_edges(planner):
    PF, edges = M.LP.PF, set(planner.planner.allowed)
    assert PF.edge_set_name(edges) == "k8-x568" == planner.edge_set
    for other in (edges - {min(edges, key=str)}, edges | {("turn", "a", "b", 1)}):
        assert PF.edge_set_name(other).startswith("not_approved-")

    class OneMore:                                                   # right files, but other steps allowed
        files, allowed = planner.planner.files, edges | {("turn", "a", "b", 1)}
    assert M.LP.LongPlanner(OneMore()).plan(M.raw(STATE20), SOL20)["reason"] == "planner_files_changed: allowed steps"
