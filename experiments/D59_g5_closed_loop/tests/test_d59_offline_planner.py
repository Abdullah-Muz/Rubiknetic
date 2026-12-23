"""W-11: the planning side alone (made-up readings; no MuJoCo)."""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import numpy as np
import pytest

import camera_planner as CP
import offline_list as OL
import planner_adapter as PA
import reading_log as RL
import fake_frames as FF
from d59_made_up import h, known, reading, unknown
from rubiknetic.cube_logic import SOLVED, parse
from rubiknetic.perception.facelets import SOLVED_FACELETS

HERE = Path(CP.__file__).resolve().parent
SOLVED_S = "".join(SOLVED_FACELETS)


@pytest.fixture(scope="session")
def planner():
    return CP.PlanFromReading()


def run(planner, d):
    return planner.run(RL.canonical(d))


def state(moves):
    return OL.facelets_after(parse(moves))


@pytest.mark.parametrize("moves", ["R U F", "U2 R' B", "L D' L2", "F2 B U'", "R L U", "D"])
def test_known_reading_gives_a_plan_that_solves_it(planner, moves):
    s = state(moves)
    r = run(planner, reading("r1", s, "v1"))
    assert r["action"] == "PLAN" and r["used"] == "view1" and len(r["plan"]["turns"]) == len(parse(moves))
    assert CP.solution_solves(s, CP.turns_of(r))
    assert [x["move"] for x in r["plan"]["steps"] if x["kind"] == "turn"] == r["plan"]["turns"]
    assert r["compiled"] == "NOT_COMPILED" and r["solver"]["caps_tried"] == list(range(len(parse(moves)) + 1))


def test_solved_reading_gives_an_empty_plan(planner):
    r = run(planner, reading("r1", SOLVED_S, "v1"))
    assert r["action"] == "PLAN" and r["plan"]["turns"] == [] and r["plan"]["steps"] == []


def test_fused_reading_is_used_only_when_view1_is_unknown(planner):
    a, b = state("R U F"), state("L D B")
    assert run(planner, reading("r1", a, "fused"))["used"] == "fused"
    d = RL.make("r1", known(a), unknown(a, tag="2"), known(a, "f", "fused"))
    r = run(planner, d)
    assert r["used"] == "view1" and r["read_state"] == a
    assert run(planner, RL.make("r1", known(a), unknown(b), known(b, "f", "fused")))["reason"] == "state_unknown: views_contradict_each_other"


@pytest.mark.parametrize("moves", ["R U F", "U2 R' B", "L D' L2", "D"])
def test_after_view_2_the_plan_starts_from_the_grasp_that_arm_a_holds(planner, moves):
    s = state(moves)
    one, two = run(planner, reading("r1", s, "v1"))["plan"], run(planner, reading("r1", s, "fused"))["plan"]
    grasp = lambda st: st["edge"][1] if st["kind"] == "turn" else st["edge"][2]  # noqa: E731
    assert grasp(one["steps"][0]) == one["start_grasp"] == RL.START_GRASP and one["already_done"] is None
    assert grasp(two["steps"][0]) == two["start_grasp"] == RL.VIEW2_GRASP
    assert two["already_done"]["edge"] == ["reorient", "A", RL.START_GRASP, RL.VIEW2_GRASP]
    assert one["turns"] == two["turns"] and CP.solution_solves(s, parse(" ".join(two["turns"])))


def test_the_two_start_grasps_are_all_that_the_frozen_edge_set_allows(planner):
    assert set(planner.planner.starts) == {RL.START_GRASP, RL.VIEW2_GRASP}
    assert planner.planner.plan(parse("R"), "COAX-p97:n+y:y+z") is None


def test_the_grasp_must_fit_the_views():
    s = state("R U F")
    for how, g in (("v1", RL.VIEW2_GRASP), ("fused", RL.START_GRASP), ("v1", "COAX-p97:n+y:y+z")):
        with pytest.raises(RL.ReadingError):
            RL.check({**reading("r1", s, how), "grasp": g})

class _NoCall:
    def __call__(self, *a, **k):
        raise AssertionError("must not be called for an UNKNOWN reading")

    plan = __call__


@pytest.mark.parametrize("reason", ["ambiguous", "no_legal_completion", "camera_fault", "too_many_unknown", "view_conflict"])
def test_unknown_reading_never_reaches_solver_or_planner(reason):
    p = CP.PlanFromReading(planner=_NoCall(), solver=_NoCall())
    s = state("R U F")
    for d in (RL.make("r1", unknown(s, reason)), RL.make("r1", unknown(s, reason), unknown(s), unknown(s, reason, "f", "fused")),
              RL.make("r1", unknown(s, reason, missing=0)), RL.make("r1", unknown(s, reason, missing=1))):
        r = run(p, d)
        assert r["action"] == "SAFE_STOP" and r["plan"] is None and r["solver"] is None and r["reason"].startswith("state_unknown")


def _swap(s, i, j):
    x = list(s)
    x[i], x[j] = x[j], x[i]
    return "".join(x)


IMPOSSIBLE = {
    "twisted corner": "".join({8: "R", 9: "F", 20: "U"}.get(i, c) for i, c in enumerate(SOLVED_S)),
    "flipped edge": _swap(SOLVED_S, 5, 10),
    "swapped edges": "".join({10: "F", 19: "R"}.get(i, c) for i, c in enumerate(SOLVED_S)),
    "wrong centre": _swap(SOLVED_S, 4, 13),
    "ten of one colour": "U" * 10 + SOLVED_S[10:],
    "all one colour": "U" * 54,
}


@pytest.mark.parametrize("name", sorted(IMPOSSIBLE))
def test_impossible_known_state_stops_and_is_not_skipped_over(name):
    p = CP.PlanFromReading(planner=_NoCall(), solver=_NoCall())
    s, good = IMPOSSIBLE[name], state("R U F")
    assert run(p, RL.make("r1", known(s)))["action"] == "SAFE_STOP"
    d = RL.make("r1", known(s), unknown(good), known(good, "f", "fused"))       # a good fused reading must not rescue it
    assert run(p, d)["reason"].startswith("state_unknown: view1:known_label")


def test_known_label_with_missing_letter_or_against_a_confident_letter_stops():
    p = CP.PlanFromReading(planner=_NoCall(), solver=_NoCall())
    s = state("R U F")
    for st in ("?" + s[1:], s[:53], "", None, s.lower(), s + "U"):
        v = {**known(s), "state": st}
        assert run(p, {**RL.make("r1", known(s)), "view1": v})["action"] == "SAFE_STOP"
    v = {**known(s), "confident": state("L D B")}
    assert "against_confident_letter" in run(p, RL.make("r1", v))["reason"]


def test_state_beyond_six_turns_stops_without_a_plan():
    s = state("R U F L D B R2 U' F2 L' D2 B'")
    p = CP.PlanFromReading(planner=_NoCall())
    r = run(p, reading("r1", s, "v1"))
    assert r["action"] == "SAFE_STOP" and r["reason"] == "no_solution_within_6_turns" and r["plan"] is None
    assert r["solver"]["caps_tried"] == list(range(7)) and r["solver"]["reproducible"] is True


def test_solver_time_limit_is_a_stop_marked_not_reproducible():
    class R:
        status, moves, timed_out = "solved", parse("R"), True
    r = run(CP.PlanFromReading(planner=_NoCall(), solver=lambda *a, **k: R()), reading("r1", state("R'"), "v1"))
    assert r["action"] == "SAFE_STOP" and r["reason"] == "solver_time_limit" and r["solver"]["reproducible"] is False


def test_wrong_solver_answer_and_wrong_plan_are_caught(planner):
    class R:
        status, moves, timed_out = "solved", parse("R U"), False
    d = reading("r1", state("R U F"), "v1")
    assert run(CP.PlanFromReading(planner=planner.planner, solver=lambda *a, **k: R()), d)["reason"] == "solution_check_failed"

    class P:
        def plan(self, moves, grasp):
            return {"cost": [0, 0], "steps": [{"kind": "turn", "move": "U"}], "unrun_edges": []}

    class N:
        def plan(self, moves, grasp):
            return None
    assert run(CP.PlanFromReading(planner=P()), d)["reason"] == "plan_turns_differ_from_solution"
    assert run(CP.PlanFromReading(planner=N()), d)["reason"] == "no_plan"


@pytest.mark.parametrize("raw", [b"", b"{}", b"[]", b"nonsense", b"null", b"\xff\xfe", b'{"schema":1}'])
def test_malformed_bytes_stop(raw):
    r = CP.PlanFromReading(planner=_NoCall(), solver=_NoCall()).run(raw)
    assert r["action"] == "SAFE_STOP" and r["reason"].startswith("malformed_reading")


@pytest.mark.parametrize("extra", ["seed", "label_state", "truth", "condition", "moves"])
def test_a_reading_with_an_extra_field_is_refused(extra):
    d = reading("r1", state("R U F"), "v1")
    for bad in ({**d, extra: 1}, {**d, "view1": {**d["view1"], extra: 1}}):
        with pytest.raises(RL.ReadingError):
            RL.parse(RL.canonical(bad))
    twice = RL.canonical(d).replace(b'"id":"r1"', b'"id":"r2","id":"r1"')
    with pytest.raises(RL.ReadingError):
        RL.parse(twice)


def test_known_needs_two_live_cameras_and_not_too_many_gaps():
    p = CP.PlanFromReading(planner=_NoCall(), solver=_NoCall())
    s = state("R U F")
    # one camera sees three faces: 27 letters and 27 gaps. The rest of the state would be a guess
    v = {**FF.view(("a",), "UNKNOWN", "too_many_unknown", None, s, lost=RL.CAMERAS[1:]), "label": "KNOWN", "state": s}
    assert "too_few_letters" in run(p, RL.make("r1", v))["reason"]
    assert RL.gate(known(s), 1).reason == "known_label_without_images" and RL.gate(known(s), 2).status == "KNOWN"
    for lost in RL.CAMERAS:                                                                  # any single camera may be missing
        assert RL.choose(RL.make("r1", FF.view(("a",), "KNOWN", "all_facelets_read_legal", s, s, lost=[lost]))).state == s


def test_letters_need_samples_and_the_counts_must_add_up():
    s = state("R U F")
    d = reading("r1", s, "v1")
    v = d["view1"]
    one = {c: {**x, "samples": 1} for c, x in v["cameras"].items()}
    many = {c: {**x, "samples": 28} for c, x in v["cameras"].items()}
    for bad in ({"cameras": one}, {"cameras": many}, {"cameras": dict.fromkeys(RL.CAMERAS)}, {"facelet_samples": [0] * 54},
                {"facelet_samples": v["facelet_samples"][:53]}, {"facelet_samples": [0, *v["facelet_samples"][1:-1], 4]},
                {"cameras": one, "facelet_samples": [4] + [0] * 53}):
        with pytest.raises(RL.ReadingError):
            RL.check({**d, "view1": {**v, **bad}})
    assert {x["samples"] for x in v["cameras"].values()} == {27} and set(v["facelet_samples"]) == {2}


def test_a_fused_letter_must_come_from_a_view():
    s = state("R U F")
    d = RL.make("r1", unknown(s), unknown(s, tag="2"), known(s, "f", "fused"))               # both views miss the same 30 facelets
    assert RL.choose(d).reason == "fused_letter_from_nowhere"
    assert RL.choose(RL.make("r1", known(s, missing=16))).state == s                       # 14 gaps and 2 centres
    assert "too_few_letters" in RL.choose(RL.make("r1", known(s, missing=17))).reason


@pytest.mark.parametrize("field,value", [("reason", "hidden_r_u_f"), ("source", "seed_55900"), ("cameras", []), ("cameras", {"cam": None}),
                                         ("cameras", {**dict.fromkeys(RL.CAMERAS), "low_az30_el15": {"sha256": "R U F", "samples": 1}})])
def test_no_free_text_and_no_unknown_camera(field, value):
    d = reading("r1", state("R U F"), "v1")
    with pytest.raises(RL.ReadingError):
        RL.check({**d, "view1": {**d["view1"], field: value}})


def test_an_id_cannot_hold_a_seed():
    with pytest.raises(RL.ReadingError):
        reading("r34722", state("R U F"), "v1")


def test_result_is_a_function_of_the_reading_bytes(planner):
    raw = RL.canonical(reading("r1", state("F2 B U'"), "fused"))
    assert planner.run_bytes(raw) == CP.PlanFromReading().run_bytes(raw)
    assert b"time" not in planner.run_bytes(raw)


def test_views_from_the_real_estimate_and_fusion_types(planner):
    """The logged format takes the real ``Estimate`` / ``fuse`` objects (contents made up)."""
    from rubiknetic.g5_motion.evaluate import _estimate
    from rubiknetic.perception.fusion import fuse
    s = state("R U F")
    seen1 = np.array([i % 9 != 0 or i % 9 == 4 for i in range(54)])
    seen2 = np.array([i % 9 != 8 or i % 9 == 4 for i in range(54)])
    e = [_estimate([s[i] if v[i] else "?" for i in range(54)], v.astype(int) * 25, 20.0) for v in (seen1, seen2)]
    f = fuse(*e)
    e[0].n_samples, e[1].n_samples = seen1 * 2, seen2 * 2                                      # two cameras per facelet read
    cams = [{c: {"sha256": h(k, c), "samples": int(v.sum()) // 2} for c in RL.CAMERAS} for k, v in enumerate((seen1, seen2))]
    d = RL.make("r7", RL.view_from_estimate(e[0], cams[0]), RL.view_from_estimate(e[1], cams[1]), RL.view_from_fused(f))
    assert d["view1"]["label"] == "UNKNOWN" and d["fused"]["label"] == "KNOWN"
    r = run(planner, d)
    assert r["used"] == "fused" and r["read_state"] == s and r["action"] == "PLAN"


def test_edge_set_is_the_round_2_set_and_files_are_the_frozen_ones(planner):
    p = planner.planner
    assert len(p.run_edges) == 12 and len(p.allowed) == 17
    assert set(p.files) == {x.relative_to(PA.REPO).as_posix() for x in PA.FILES}


# ---------------------------------------------------------------------------------------------------- static test (H5)
RUNTIME = ("camera_planner.py", "planner_adapter.py", "reading_log.py")
FORBIDDEN = ("truth", "seed", "random_scramble", "scramble", "qpos", "mujoco", "mjdata", "xpos", "declared", "hidden", "recolour",
             "offline_list", "offline_run", "offline_verdict", "labels", "label_state", "observe")


def forbidden_names(src: str) -> list[str]:
    """Forbidden words in names, attributes, imports, arguments, keywords and strings that are not docstrings."""
    tree = ast.parse(src)
    doc = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef))
           and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    words = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            words.append(n.id)
        elif isinstance(n, ast.Attribute):
            words.append(n.attr)
        elif isinstance(n, ast.alias):
            words += [n.name, n.asname or ""]
        elif isinstance(n, ast.ImportFrom):
            words.append(n.module or "")
        elif isinstance(n, (ast.arg, ast.keyword)):
            words.append(n.arg or "")
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            words.append(n.name)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc:
            words.append(n.value)
    return sorted({f for w in words for f in FORBIDDEN if f in w.lower()})


@pytest.mark.parametrize("name", RUNTIME)
def test_static_runtime_modules_name_nothing_forbidden(name):
    assert forbidden_names((HERE / name).read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("plant", ["import offline_list", "x = random_scramble(3, 1)", "open('labels.json')", "a.qpos", "f(seed=1)"])
def test_static_test_refuses_a_planted_name(plant):
    src = (HERE / "camera_planner.py").read_text(encoding="utf-8") + "\n" + plant + "\n"
    assert forbidden_names(src)


def test_no_mujoco_in_this_process():
    assert sys.modules["mujoco"] is None
    assert SOLVED.apply_all(parse("R R'")) == SOLVED
    json.dumps(None)
