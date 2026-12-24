"""The second way into the compile driver, for a plan made from a camera reading, and the reasons of a planner that stops. MuJoCo blocked; the compiler is
a made-up one (``fake_compile_module``); the planning results are made here in the format of D61 ``g6_wrapper.py`` (g5-plan-from-camera, fcccb9a3), not by it."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402

import pytest  # noqa: E402

import d49_readonly as RO  # noqa: E402
import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_compile as G  # noqa: E402
import g6_rescore as RS  # noqa: E402
from test_d49_compile import fake_compile_module  # noqa: E402

from rubiknetic.cube_logic import SOLVED, invert, random_scramble, to_string  # noqa: E402
from rubiknetic.cube_solve.facelets import cubie_to_facelets  # noqa: E402

READING = "a" * 64


@pytest.fixture
def cb(monkeypatch):
    """The frozen planner with a made-up compiler."""
    fake = fake_compile_module()
    mod = G.load_compile_batch(fake, name="t_reading_cb")
    monkeypatch.setitem(G._CB, "mod", mod)
    monkeypatch.setattr(G, "gate_compiled", lambda plan, moves, qA0=None: {"gates_failed": []})      # the static gate needs real postures; see below
    monkeypatch.setattr(G, "READING_COMPILE_ENABLED", True)                      # for these tests only
    G._init(G.G4_R2["k"], list(G.G4_R2["exclude_ranks"]))
    mod.fake = fake
    return mod


def result(cb, turns=20, draw=880950) -> dict:
    sol = to_string(invert(random_scramble(turns, draw)))
    p = cb.PL.plan(cb.W["B"], cb.W["G"], cb.W["start"], invert(random_scramble(turns, draw)), allowed=cb.W["allow"])
    n = len(sol.split())
    plan = {"start_grasp": G.START_GRASP, "already_done": None, "cost": list(p["cost"]), "steps": json.loads(json.dumps(p["steps"], default=float)),
            "unrun_edges": [list(map(str, s["edge"])) for s in p["steps"] if s["edge"] not in cb.W["RUN"]], "turns": sol.split(),
            "edge_set": "k8-x568", "counts": G._plan_counts(p["steps"]), "hold": "c1"}
    return {"schema": "g6-start-plan-v1", "reading_sha256": READING, "result": {
        "schema": "d61-g6-plan-from-reading-v1", "g6_reading_sha256": READING, "logged_reading_sha256": "b" * 64, "action": "PLAN", "reason": "planned_from_reading", "used": "view1",
        "read_state": "".join(cubie_to_facelets(SOLVED.apply_all(random_scramble(turns, draw)))), "compiled": "NOT_COMPILED", "files": {"experiments/D28_g4_planner/planner.py": "c" * 64}, "plan": plan,
        "solver": {"status": "SOLVED", "solution": sol, "length": n, "steps": 5, "short_steps": 5, "long_steps": 0, "short_limit_reached": False, "direction": None,
                   "short_limit": 10_000_000, "long_limit": 12_000_000}}}


@pytest.mark.parametrize("turns", [1, 10, 20])
def test_a_plan_from_a_reading_is_compiled_as_the_first_way_in_would(cb, turns, tmp_path):
    d = result(cb, turns)
    raw = CR.canon(d)
    out = G.compile_from_reading(raw)
    sol = d["result"]["solver"]["solution"]
    assert out["fail"] is None and [o["move"] for o in out["ops"] if o["op"] == "turn"] == sol.split() == out["meta"]["moves"].split()
    assert out["g6"]["reading_sha256"] == READING and out["g6"]["plan_result_sha256"] == CR.sha(raw) and out["meta"]["hold"] == "c1"
    assert not G._tells(out) and "seed" not in out["meta"]                      # nothing of a known start in the compiled plan either
    rec = G._compile_one_inner(G.Task(0, sol, 1, str(tmp_path), G.G4_R2["allowed_tag"], G.READING_NOTE))           # the first way in, same turns
    old = json.loads((tmp_path / "seq_1.json").read_text())
    assert rec["fail"] is None and cb.fake.calls["compile"][0] == cb.fake.calls["compile"][1]                     # the compiler got the same steps
    assert {k: v for k, v in old.items() if k != "meta"} == {k: v for k, v in out.items() if k not in ("meta", "g6")}
    json.dumps(out, allow_nan=False)


def path(d, where, value):
    d = copy.deepcopy(d)
    o = d
    *way, last = where.split(".")
    for k in way:
        o = o[k]
    o[last] = value
    return d


@pytest.mark.parametrize("where, value, why", [
    ("draw_seed", 752200, "could know"), ("result.draw", 1, "could know"), ("result.plan.scramble", "R U", "could know"), ("result.solver.seed", 1, "could know"),
    ("result.solver.scramble_length", 10, "could know"), ("result.plan.length", 10, "could know"), ("result.solver.stage", "S", "could know"), ("result.trial_seed", 52200, "could know"),
    ("tid", "G6S_52200", "could know"), ("result.solver.r", 0, "could know"), ("result.files.scramble", "x", "could know"), ("result.plan.steps.0.seed", 1, "could know"),
    ("result.plan.hold", "straddle", "only 'c1'"), ("result.plan.hold", None, "only 'c1'"), ("result.g6_reading_sha256", "d" * 64, "another reading"), ("reading_sha256", "d" * 64, "another reading"),
    ("reading_sha256", None, "another reading"), ("result.action", "SAFE_STOP", "no plan to compile"), ("result.plan", None, "no plan to compile"), ("result.plan.start_grasp", "COAX-p97:n+z:y-y", "standard start"),
    ("result.plan.already_done", {"kind": "reorient"}, "standard start"), ("result.plan.edge_set", "k8", "edge set"), ("result.solver.solution", "R U X", "not a sequence"),
    ("result.solver.solution", None, "not a sequence"), ("result.solver.solution", "R  U", "usual spelling"), ("result.solver.length", 9, "not one for this solution"), ("result.plan.turns", ["R"], "not one for this solution"),
    ("result.solver.status", "R U2", "closed list"), ("result.solver.direction", 6, "closed list"), ("result.solver.direction", True, "closed list"), ("result.solver.steps", -1, "closed list"),
    ("result.solver.steps", "5", "closed list"), ("result.solver.short_limit_reached", 0, "closed list"), ("result.used", "R U2", "closed list"), ("result.reason", "R U2", "closed list"),
    ("result.compiled", "yes", "closed list"), ("result.read_state", "U" * 54, "this solution solves"), ("result.read_state", None, "this solution solves"),
    ("result.read_state", "U" * 9 + "R" * 9 + "F" * 9 + "D" * 9 + "L" * 9 + "B" * 9, "this solution solves"), ("result.logged_reading_sha256", "R U2", "SHA-256"),
    ("result.files", {"R U2": "c" * 64}, "SHA-256"), ("result.files", {"a.py": "x"}, "SHA-256"), ("result.files", None, "SHA-256"),
    ("result.plan.cost", [1, 2], "of its steps"), ("result.plan.counts", {"turn": 6}, "of its steps"), ("result.plan.unrun_edges", [["x"]], "of its steps"),
    ("result.extra", 1, "other fields"), ("result.plan.note", "x", "other fields"), ("result.solver.note", "x", "other fields"), ("note", "x", "not the stored planning result"), ("schema", "x", "not the stored")])
def test_everything_else_is_refused_before_a_compiler_is_asked(cb, where, value, why):
    d = result(cb, 6)
    d["result"]["plan"]["steps"] = {str(i): s for i, s in enumerate(d["result"]["plan"]["steps"])} if ".steps.0." in where else d["result"]["plan"]["steps"]
    n = len(cb.fake.calls["compile"])
    with pytest.raises(G.ReadingPlanRefused, match=re.escape(why)):
        G.compile_from_reading(CR.canon(path(d, where, value)))
    assert len(cb.fake.calls["compile"]) == n


def test_only_the_fixed_form_is_read(cb):
    raw = CR.canon(result(cb, 6))
    for bad in (raw.replace(b'"reason":', b'"reason":"R U2","reason":', 1), raw + b" ", raw.replace(b'"steps":', b'"steps": ', 1), json.dumps(json.loads(raw)).encode()):
        assert bad != raw
        with pytest.raises(G.ReadingPlanRefused, match="fixed form"):
            G.compile_from_reading(bad)


def test_other_steps_than_the_frozen_planner_makes_are_refused(cb):
    d = result(cb, 6)
    d["result"]["plan"]["steps"] = d["result"]["plan"]["steps"][:-1]
    with pytest.raises(G.ReadingPlanRefused, match="plans other steps"):
        G.compile_from_reading(CR.canon(d))
    for raw in (b"", b"[]", b"{", b"null"):
        with pytest.raises(G.ReadingPlanRefused):
            G.compile_from_reading(raw)
    d = result(cb, 20)
    long = " ".join([*d["result"]["solver"]["solution"].split(), "R"])
    d["result"]["solver"].update(solution=long, length=21)
    with pytest.raises(G.ReadingPlanRefused, match="1 to 20 turns"):
        G.compile_from_reading(CR.canon(d))


def test_a_plan_that_does_not_compile_and_the_search_limit(cb, monkeypatch):
    raw = CR.canon(result(cb, 10))
    monkeypatch.setattr(cb.W["C"].__class__, "compile", lambda self, steps: {"ops": [{"op": "carry", "plan": {}}], "fail": {"step": 40, "kind": "carry", "why": "no IK"},
                                                                          "search": {"expansions": 400, "dead_ends": 90}, "carry_stand_gate_mm": 10.0})
    out = G.compile_from_reading(raw)
    assert out["g6"]["status"] == "COMPILE_FAILED" and out["g6"]["search_limit_reached"] is True
    assert CR.detail({"result": {"action": "PLAN"}}, out, "plan_not_compiled").startswith("search limit of the compiler reached")
    monkeypatch.setattr(cb.W["C"].__class__, "compile", lambda self, steps: {"ops": [{"op": "carry", "plan": {}}], "fail": None, "search": {"expansions": 12, "dead_ends": 0}, "carry_stand_gate_mm": 10.0})
    monkeypatch.setattr(G, "gate_compiled", lambda plan, moves, qA0=None: {"gates_failed": ["G5 continuity violations: x"]})
    out = G.compile_from_reading(raw)
    assert out["fail"] == {"kind": "g6_gate", "why": ["G5 continuity violations: x"]} and out["g6"]["search_limit_reached"] is False


def test_it_is_switched_off_and_g5_still_owes_the_part(monkeypatch):
    fake = fake_compile_module()
    mod = G.load_compile_batch(fake, name="t_off_cb")
    monkeypatch.setitem(G._CB, "mod", mod)
    G._init(G.G4_R2["k"], list(G.G4_R2["exclude_ranks"]))
    raw = CR.canon(result(mod, 6))
    with pytest.raises(G.ReadingPlanRefused, match="switched off"):              # although a compiler is loaded (review F4)
        G.compile_from_reading(raw)
    monkeypatch.delitem(G._CB, "mod")
    monkeypatch.setattr(G, "load_compile_batch", lambda *a, **k: pytest.fail("the real compiler was asked for"))
    with pytest.raises(G.ReadingPlanRefused, match="switched off"):
        G.compile_from_reading(raw)
    assert G.READING_COMPILE_ENABLED is False and any("compile_from_reading" in m and "switched off" in m for m in G5.missing())


def test_the_real_gate_reads_such_a_plan_without_a_seed(monkeypatch):
    """The static gate itself, on a stored plan of six turns in the new layout: only the six-move rule of G4 is left out, as in the first way in."""
    f = sorted((G.COMPILED_DIR / "pilot_d10").glob("seq_*.json"))[0]
    p = json.loads(f.read_text())
    p["meta"] = {"moves": p["meta"]["moves"], "allowed": G.G4_R2["allowed_tag"], "hold": "c1", "note": G.READING_NOTE}
    fails = G.gate_compiled(p, p["meta"]["moves"])["gates_failed"]
    assert not any(x.startswith("G1") for x in fails), fails
    assert any("G1-G6" in x for x in G.gate_compiled(p, "R U")["gates_failed"])


def test_the_limit_of_the_frozen_compiler_holds_for_the_whole_plan():
    """FACT, from the source: the counter is set to zero once for each plan and compared in every step."""
    text = (RO.REPO / "experiments/D28_g4_planner/compile.py").read_text(encoding="utf-8")
    assert f"MAX_EXPANSIONS = {G.EXPANSION_LIMIT}\n" in text and text.count("self._nodes >= MAX_EXPANSIONS") == 1 and text.count("self._nodes += 1") == 1
    body = text[text.index("    def compile(self, steps):"):text.index("    def _dead(")]
    assert text.count("self._nodes = set(), None, 0") == 1 or "self._memo, self._deep, self._nodes = set(), None, 0" in body


# ---- the reasons of a planner that stops ----------------------------------------------------------------------------------------------------
D61_REASONS = {"planner_files_changed", "malformed_g6_record", "malformed_reading", "state_unknown", "fields_differ_from_logged_reading", "start_after_second_view_not_supported", "cube_read_as_solved",
               "no_solution_within_limit", "hold_not_covered_by_g4", "malformed_solution", "solution_longer_than_20_turns", "solution_does_not_solve_reading", "no_plan",
               "plan_turns_differ_from_solution", "plan_check_failed"}      # README section 2 of D61 at 80babf9f


def test_every_reason_of_the_long_planner_has_a_reason_of_g6_and_both_checks_agree():
    assert D61_REASONS | {"no_solution"} == set(CS.PLANNER_STOPS) == set(RS._STOPS) and CS.PLANNER_STOPS == RS._STOPS
    assert [r for r in D61_REASONS if CS.planner_stop(r) == "no_solution"] == ["no_solution_within_limit"]      # only what the solver itself said
    assert CS.planner_stop("malformed_reading: label") == "planner_refused_reading" and CS.planner_stop("plan_check_failed: step 3: x") == "plan_check_failed"
    assert {CS.planner_stop(x) for x in (None, "", "something new", "no plan")} == {CS.STOP_NOT_KNOWN}
    assert (CS.HOLD, G.PLAN_HOLD) == ("c1", "c1")
