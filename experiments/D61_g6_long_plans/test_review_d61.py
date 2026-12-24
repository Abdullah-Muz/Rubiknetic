"""Independent review of D61 (commit 2dd6af97): the reviewer's cases. MuJoCo blocked, made-up readings only. FACT: what the code does today. See
REVIEW_2026-12-24.md. The comparison with PR3's records is in review_measure.py.

After the review (by the author of D61): R2, R3 and R4 are repaired. Their 8 expected failures are normal tests now, with unchanged conditions. The case of the
needlessly long plan described the old behaviour (it passed); it now asks for the opposite, also when the numbers beside the steps are made to fit."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import copy  # noqa: E402
import json  # noqa: E402
import random  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import made_up as M  # noqa: E402
import plan_check as PC  # noqa: E402

CHECK = PC.PlanCheck()


@pytest.fixture(scope="module")
def planner():
    return M.LP.LongPlanner()


def result(planner, seed=886000, turns=20, how="view1"):
    scramble, solution = M.case(turns, seed)
    return planner.plan(M.raw(M.state_of(scramble), how), solution)


@pytest.fixture(scope="module")
def full(planner):
    return result(planner)


# ---- 1. can a wrong plan pass its check? ------------------------------------------------------------------------------------------------
def test_R2_a_carry_with_a_distorted_matrix_is_refused(full):
    p = copy.deepcopy(full["plan"])
    c = next(s for s in p["steps"] if s["kind"] == "reorient")
    c["R_after"] = [[0.6 * v for v in row] for row in c["R_after"]]
    assert CHECK.check(p)


@pytest.mark.parametrize("what", ["counts", "cost", "edge_set", "unrun_edges", "orientation"])
def test_R2_a_false_statement_beside_the_steps_is_found(full, what):
    p = copy.deepcopy(full["plan"])
    if what == "orientation":
        next(s for s in p["steps"] if s["kind"] == "turn")["orientation"] = "made up"
    else:
        p[what] = {"counts": {"a_to_b": 0}, "cost": [0, 0], "edge_set": "k8", "unrun_edges": []}[what]
        assert p[what] != full["plan"][what]
    assert CHECK.check(p)


@pytest.mark.parametrize("numbers_made_to_fit", [False, True])
def test_a_needlessly_long_plan_is_found(full, numbers_made_to_fit):
    """Legal steps back and forth: allowed, only expensive. Every step can be followed; the check finds the cost."""
    p = copy.deepcopy(full["plan"])
    a_b = {tuple(s["edge"][1:]): s for s in p["steps"] if s["kind"] == "handoff"}
    i, s = next((i, s) for i, s in enumerate(p["steps"]) if s["kind"] == "handoff" and (*s["edge"][3:], *s["edge"][1:3]) in a_b)
    p["steps"][i:i] = [s, a_b[(*s["edge"][3:], *s["edge"][1:3])]] * 50
    assert len(p["steps"]) == len(full["plan"]["steps"]) + 100 and CHECK.follow(p)[0] == []
    if numbers_made_to_fit:
        p["counts"] = M.LP.counts(p["steps"])
        p["cost"] = [p["counts"]["a_to_b"] + p["counts"]["b_to_a"], p["counts"]["carry"]]
        p["unrun_edges"] = [list(map(str, s["edge"])) for s in p["steps"] if tuple(s["edge"]) not in CHECK.run]
        assert len(CHECK.check(p)) == 1 and "cheapest" in CHECK.check(p)[0]
    assert CHECK.check(p)


def test_random_damage_to_the_steps_never_passes_unless_the_same_turns_remain(full):
    r = random.Random("review d61")
    plan = full["plan"]
    for _ in range(300):
        p = copy.deepcopy(plan)
        i, j = r.randrange(len(p["steps"])), r.randrange(len(p["steps"]))
        kind = r.choice(("copy", "move", "cut", "edge"))
        if kind == "copy":
            p["steps"][i] = copy.deepcopy(p["steps"][j])
        elif kind == "move":
            p["steps"].insert(j, p["steps"].pop(i))
        elif kind == "cut":
            del p["steps"][i:i + r.randrange(1, 6)]
        else:
            p["steps"][i]["edge"] = copy.deepcopy(p["steps"][j]["edge"])
        try:
            bad, faces = CHECK.follow(p)
        except Exception:  # noqa: BLE001  (a plan that cannot be followed is refused as well)
            continue
        assert bad or faces == plan["turns"]


# ---- 2. reading and solution alone? -------------------------------------------------------------------------------------------------------
def test_same_plans_in_any_order_and_with_another_environment(planner, monkeypatch):
    jobs = [(seed, n, how) for n, seed in ((3, 886001), (9, 886002), (20, 886003), (14, 886004)) for how in ("view1", "fused")]
    first = {j: json.dumps(result(planner, j[0], j[1], j[2])) for j in jobs}
    monkeypatch.setenv("D49_G6_RESULTS", "/somewhere")
    monkeypatch.setenv("PYTHONHASHSEED", "7")
    fresh = M.LP.LongPlanner()
    for j in random.Random(1).sample(jobs * 3, 24):
        assert json.dumps(result(fresh, j[0], j[1], j[2])) == first[j]


def test_R3_the_result_names_the_planner_files_it_was_made_with(full, planner):
    named = json.dumps(full)
    assert all(h in named for h in planner.planner.files.values())


def test_FACT_a_module_called_graph_that_is_there_first_is_used_instead(monkeypatch):
    import planner_adapter as PA
    fake = types.ModuleType("graph")
    monkeypatch.setitem(sys.modules, "graph", fake)
    monkeypatch.delitem(sys.modules, "d59_ro_d28_planner", raising=False)
    try:
        assert PA._load_planner_module().GR is fake
    finally:
        sys.modules.pop("d59_ro_d28_planner", None)


# ---- 3. which hold? -------------------------------------------------------------------------------------------------------------------------------
def test_R4_the_plan_names_the_hold_it_was_checked_for(full):
    assert full["plan"].get("hold") == "c1"


# ---- 5. interface to G6 ------------------------------------------------------------------------------------------------------------------------------
def test_FACT_the_planner_refuses_the_bytes_that_g6_hands_over(planner):
    """``plan_from_reading`` gets G6's own record; the logged reading is one of its fields, as an object and not as bytes."""
    scramble, solution = M.case(12, 886005)
    d = M.reading(M.state_of(scramble))
    g6 = M.RL.canonical({"schema": "g6-start-reading-v1", "pictures": [], "fields": {}, "raw": d})
    assert planner.plan(g6, solution)["reason"].startswith("malformed_reading")
    again = M.RL.canonical(json.loads(g6)["raw"])                              # written out again, the reading is byte for byte the same
    assert again == M.RL.canonical(d) and planner.plan(again, solution)["action"] == "PLAN"


def test_FACT_after_a_second_view_the_first_carry_stands_outside_the_steps(planner):
    """A compiler that begins at the standard grasp and takes ``steps`` alone would begin in the wrong grasp."""
    r = result(planner, how="fused")["plan"]
    first = next(s for s in r["steps"] if s["kind"] != "turn")
    assert r["already_done"] is not None and r["start_grasp"] == PC.VIEW2 and (first["edge"][2] == PC.VIEW2) and PC.START != PC.VIEW2


# ---- 6. G5's rule ------------------------------------------------------------------------------------------------------------------------------------
def test_g5_still_refuses_seven_turns():
    import camera_planner as CP
    text = Path(CP.__file__).read_text(encoding="utf-8")
    assert CP.MAX_CAP == 6 and "len(moves) > MAX_CAP" in text and "long_planner" not in text
