"""Independent review of D61's repairs R1 to R4 and of the wrapper (range 5851b6bc..fcccb9a3). Strict expected failures are the open findings F1 to F5.
DEVELOPMENT; UNSCORED; made-up readings; MuJoCo blocked. Two tests need G6's worktree (D61_G6_ROOT), three need PR3's plans (D61_PR3_ROOT); both are only read."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import copy  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import random  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm_moves as A  # noqa: E402
import made_up as M  # noqa: E402
import plan_check as PC  # noqa: E402
import test_d61_g6_wrapper as T  # noqa: E402

from rubiknetic.cube_logic import invert, parse  # noqa: E402

LP, REPO = M.LP, HERE.parents[1]
G6 = Path(os.environ.get("D61_G6_ROOT", "/mnt/c/dev/Rubiknetic_wt_g6_offline_tools"))
PR3 = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))
PLANS, RECORDS = PR3 / "experiments/D28_g4_planner/results/compiled/pilot_r3", PR3 / "experiments/E9_scored_g4/pilot_r3/run/results/PR3"
needs_g6 = pytest.mark.skipif(not (G6 / "src/rubiknetic/g6/reading_solver.py").is_file(), reason="G6's worktree is not here")
needs_pr3 = pytest.mark.skipif(not (PLANS.is_dir() and RECORDS.is_dir()), reason="PR3's plans and records are not here")


def finding(why):
    return pytest.mark.xfail(strict=True, reason=why, raises=(AssertionError, pytest.fail.Exception))


@pytest.fixture(scope="module")
def planner():
    return LP.LongPlanner()


def planned(planner, turns, seed):
    scramble, solution = M.case(turns, seed)
    return planner.plan(M.raw(M.state_of(scramble)), solution)["plan"]


def leaves(o, way=()):
    if isinstance(o, (dict, list)):
        for k, v in (o.items() if isinstance(o, dict) else enumerate(o)):
            yield from leaves(v, (*way, k))
    else:
        yield way, o


# ---- R2 to R4: closed ---------------------------------------------------------------------------------------------------------------------
def test_every_single_value_of_a_plan_is_checked(planner):
    plan, silent, n = planned(planner, 5, 886005), [], 0
    for way, v in leaves(plan):
        for new in ([v + 1, v + 0.4, None] if isinstance(v, (int, float)) else [v + "x", "", None] if isinstance(v, str) else ["x", {}]):
            d = copy.deepcopy(plan)
            o = d
            for k in way[:-1]:
                o = o[k]
            o[way[-1]] = new
            n += 1
            if planner._problem(d) is None:
                silent.append((way, v, new))
    assert n > 400 and silent == []


def test_a_needless_way_there_and_back_with_right_counts_is_found(planner):
    plan, tried = planned(planner, 12, 886002), 0
    for i, s in enumerate(plan["steps"]):
        for back in planner.check.allowed:
            e = tuple(s["edge"])
            if s["kind"] == "handoff" and back[0] == "handoff" and back[1:] == (*e[3:], *e[1:3]):
                two = [{"kind": "handoff", "edge": list(back)}, {"kind": "handoff", "edge": list(e)}]
            elif s["kind"] == "reorient" and back == ("reorient", e[1], e[3], e[2]):
                two = [{"kind": "reorient", "edge": list(back), "to": PC.name_of(PC.rotation(s["R_before"])), "R_before": s["R_after"], "R_after": s["R_before"]}, dict(s)]
            else:
                continue
            d = copy.deepcopy(plan)
            d["steps"][i + 1:i + 1] = two
            d["counts"] = n = LP.counts(d["steps"])
            d["cost"] = [n["a_to_b"] + n["b_to_a"], n["carry"]]
            d["unrun_edges"] = [[str(v) for v in x["edge"]] for x in d["steps"] if tuple(x["edge"]) not in planner.check.run]
            tried += 1
            assert [m[:17] for m in planner.check.check(d)] == ["the cheapest plan"]
    assert tried >= 4


def test_no_good_plan_is_refused_also_with_the_same_face_twice(planner):
    rnd = random.Random(61)
    free = [" ".join(rnd.choice("URFDLB") + rnd.choice(("", "'", "2")) for _ in range(rnd.randint(1, 20))) for _ in range(60)]
    for sol in [*free, "U U", "R L R'", "R R R", "U D U D", "R R' U"]:
        state = M.state_of(invert(parse(sol)))
        for how in ("view1", "fused"):
            r = planner.plan(M.raw(state, how), sol)
            if r["reason"] != "cube_read_as_solved":
                assert r["action"] == "PLAN" and planner.check.check(r["plan"]) == [] and planner.check.turned_faces(r["plan"]) == sol.split()


# ---- the wrapper and G6 -------------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def fit():
    r = subprocess.run([sys.executable, "-B", str(HERE / "review_g6_fit.py"), str(G6)], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(REPO / "src")})
    assert r.returncode == 0, r.stderr[-600:]
    return json.loads(r.stdout)


@needs_g6
def test_real_solver_and_g6_take_the_result_as_it_is(fit):
    assert [(s[1], s[3], s[4]) for s in fit["solves"]] == [("PLAN", None, "RUN")] * 4 and fit["keys_that_differ"] == [] and fit["g6_asked_about"]["as it is"] == "accepted"
    assert "draw_seed" in fit["g6_asked_about"]["a draw seed in the solver's record"]


@needs_g6
def test_the_14_reasons_are_all_mapped_and_none_reads_as_run(fit):
    m = fit["reasons"]
    assert len(m) == 14 and None not in m.values() and fit["both_g6_tables_equal"]
    assert [r for r in m if m[r] == "no_solution"] == ["no_solution_within_limit"]
    assert {m["plan_turns_differ_from_solution"], m["plan_check_failed"]} == {"plan_check_failed"}


def test_scramble_and_seed_cannot_change_the_plan(planner):
    """The list of pictures is the only free place of the record; it changes nothing but the hash of the record. The id holds three digits."""
    d = M.reading(T.STATE)
    a, b = (T.run(planner, T.record(d, pictures=p))[0] for p in (["ab" * 32], ["R U2 F'", {"draw_seed": 752200, "length": 20}]))
    assert {k for k in a if a[k] != b[k]} == {"g6_reading_sha256"}
    c = T.run(planner, T.record({**d, "id": "r163"}))[0]
    assert {k for k in a if a[k] != c[k]} == {"g6_reading_sha256", "logged_reading_sha256"}


# ---- open findings ------------------------------------------------------------------------------------------------------------------------
@finding("F1: planner and check read the same changed data file; the plan then uses a turn outside the approved set and still says k8-x568")
def test_f1_a_changed_data_file_is_refused(tmp_path):
    for d in ("src/rubiknetic", "experiments/D61_g6_long_plans", "experiments/D59_g5_closed_loop"):
        shutil.copytree(REPO / d, tmp_path / d, ignore=shutil.ignore_patterns("results", "__pycache__", "*.md"))
    for f in LP.LongPlanner().files:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / f, tmp_path / f)
    f = tmp_path / "experiments/D28_g4_planner/results/coverage_coax_L6.json"
    data = json.loads(f.read_text(encoding="utf-8"))
    o = data["greedy_order"]
    o[0], o[4] = o[4], o[0]                      # rank 5 is excluded from the approved set; now it stands at rank 1
    f.write_text(json.dumps(data), encoding="utf-8")
    code = ("import made_up as M, long_planner as LP\nscr, sol = M.case(20, 886000)\nr = LP.LongPlanner().plan(M.raw(M.state_of(scr)), sol)\n"
            f"print(r['action'], r['plan']['edge_set'], {[str(x) for x in o[0][0]]!r} in r['plan']['unrun_edges'])")
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": f"{tmp_path}/src:{tmp_path}/experiments/D61_g6_long_plans"})
    assert r.returncode != 0 or r.stdout.split() != ["PLAN", "k8-x568", "True"]


@pytest.fixture(scope="module")
def known():
    return A.load(PLANS, RECORDS)[0]


@needs_pr3
def test_in_pr3_the_same_move_really_is_the_same(known):
    """Not too kind for arm A in practice: what counts as the same is identical or at most 0.09 rad apart, although the limit would allow 0.2."""
    d = [r["found"][0][0] for t, v in known.items() for r in A.compare(v[0], {u: w[0] for u, w in known.items() if u != t}) if r["found"] and r["found"][0][0] <= A.TOL]
    assert len(d) == 123 and max(d) < 0.09 and sum(x > 0.001 for x in d) == 4


@needs_pr3
@finding("F2: 117 of 142 moves of arm B have no way to compare; they count as made in PR3 with distance 0.0, and the report does not say so")
def test_f2_the_report_names_moves_of_arm_b_that_could_not_be_compared(known):
    first, *rest = known
    rep = A.report(known[first], {t: known[t] for t in rest})["arm_B_moves"]
    n = sum(m["way"] is None for m in known[first][2])
    assert n > 0 and any(v == n for k, v in rep.items() if k not in ("list", "by_limit_rad", "moves", "never", "once"))


def one_move(where):
    return {"step": 0, "name": "x", "way": A.way([[where] * 7])}


@finding("F3: 'once' counts occurrences, not tours: a move made twice in one single tour is not listed as rare")
def test_f3_two_times_in_one_tour_is_one_tour():
    rows = A.compare([one_move(0.0)], {"t1": [one_move(0.0), one_move(0.0)], "t2": []})
    assert A.table(rows, A.TOL)["once"] == 1


@needs_pr3
@finding("F4: a compiled plan whose operations name other turns than its steps is compared all the same")
def test_f4_steps_and_operations_must_name_the_same_turns():
    p = json.loads(sorted(PLANS.glob("seq_*.json"))[0].read_bytes())
    for o in p["ops"]:
        if o["op"] == "turn":
            o["move"] = "X"
    with pytest.raises(ValueError):
        A.moves(p)


@finding("F5: the check does not look for fields that do not belong to a plan or a step")
@pytest.mark.parametrize("add", [lambda p: p.update(scramble="R U"), lambda p: p["steps"][3].update(retry=3)])
def test_f5_a_field_too_many_is_found(planner, add):
    p = planned(planner, 5, 886005)
    add(p)
    assert planner.check.check(p) != []
