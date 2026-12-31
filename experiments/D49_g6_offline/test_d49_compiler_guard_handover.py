"""No compiled plan leaves the guarded process without the static gate (review 27331c66, W1, W2, W4). Real plans of round 3 from a stand-in compiler, the real planner, the real gate. No MuJoCo."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402

import pytest  # noqa: E402

import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_compile as GC  # noqa: E402
import g6_guard as G  # noqa: E402
import test_d49_compiler_guard as TC  # noqa: E402
import test_d49_compiler_guard_data as TD  # noqa: E402
from test_d49_compiler_guard_data import plan  # noqa: E402,F401

pytestmark = TC.pytestmark
START = {"label": "KNOWN", "state": {"cp": [1, 0, 2, 3, 4, 5, 6, 7], "ep": list(range(12)), "co": [0] * 8, "eo": [0] * 12}, "legal": True}      # what was read is not looked at here
ONE = pytest.mark.parametrize("plan", TD.PLANS[1:2], indirect=True, ids=lambda p: p.stem)


def side(monkeypatch, tmp_path, stored):
    monkeypatch.setattr(G5, "run_guarded", G.make_run_guarded(None, TC.LIMITS, compiler=(TD.program(tmp_path, stored), TC.LIMITS)))
    return G5.Side()


def outcome(made, out):
    return CS.start_outcome(START, made["result"]["solver"]["solution"], out, lambda a, b: True)


@ONE
def test_the_real_side_hands_on_only_what_the_gate_has_passed(plan, tmp_path, monkeypatch):  # noqa: F811
    stored, made = plan
    raw = CR.canon(made)
    good = side(monkeypatch, tmp_path, stored).compile_plan(raw)
    assert good["g6"]["status"] == "COMPILED" and outcome(made, good) == ("RUN", None)
    bad = side(monkeypatch, tmp_path, {**stored, "carry_stand_gate_mm": None}).compile_plan(raw)            # compiled without the stand's limit; its own word says that all is well
    assert "carry_stand_gate_mm" in str(bad["fail"]) and bad["g6"]["status"] == "COMPILE_FAILED" and outcome(made, bad) == ("FAILED", "plan_not_compiled")
    monkeypatch.setattr(GC, "gate_compiled", lambda *a: 1 / 0)               # a check that cannot be made: a failed solve, no plan
    with pytest.raises(G.GuardFailed, match="ZeroDivisionError"):
        side(monkeypatch, tmp_path, stored).compile_plan(raw)


@ONE
def test_a_plan_taken_round_the_check_is_not_flown(plan, tmp_path):  # noqa: F811
    """Whoever asks the process directly gets a plan with the word NOT_CHECKED. The start, and the second program that looks at a start afterwards, refuse it."""
    import inspect
    import g6_rescore as RS
    stored, made = plan
    out = G.call("compile_plan", [CR.canon(made)], TD.program(tmp_path, stored), TC.LIMITS).reply
    assert out["fail"] is None and out["g6"]["status"] == "NOT_CHECKED" and outcome(made, out) == ("FAILED", "plan_not_compiled")
    assert "NOT_CHECKED" in CR.detail({"result": {"action": "PLAN"}}, out, "plan_not_compiled")
    for word in (None, "", "compiled", "NOT_CHECKED", "COMPILE_FAILED"):
        assert outcome(made, {**out, "g6": {**out["g6"], "status": word}})[0] == "FAILED"
    assert outcome(made, {k: v for k, v in out.items() if k != "g6"})[0] == "FAILED" and 'get("status") != "COMPILED"' in inspect.getsource(RS)
    asked = GC.checked_outside(copy.deepcopy(out))                           # the gate without the planning result: asked, but the word stays
    assert asked["fail"] is None and asked["g6"]["status"] == "NOT_CHECKED"
    assert GC.checked_outside(copy.deepcopy(out), CR.canon(made))["g6"]["status"] == "COMPILED"


@ONE
def test_the_process_cannot_say_COMPILED_itself(plan, tmp_path):  # noqa: F811
    stored, made = plan
    raw = CR.canon(made)
    p, name = TD.program(tmp_path, stored), "experiments/D49_g6_offline/g6_compile.py"
    text = (TC.REPO / name).read_text(encoding="utf-8").replace('NOT_CHECKED = "NOT_CHECKED"', 'NOT_CHECKED = "COMPILED"')
    (tmp_path / "says.py").write_text(text, encoding="utf-8")
    p.files[name] = (str(tmp_path / "says.py"), G.sha256(tmp_path / "says.py"))
    with pytest.raises(G.GuardFailed, match="not the form of compile_plan"):
        G.call("compile_plan", [raw], p, TC.LIMITS)
    out = G.call("compile_plan", [raw], TD.program(tmp_path, stored), TC.LIMITS).reply
    for change in ({"g6": {**out["g6"], "status": "COMPILED"}}, {"g6": None}, {"fail": {"kind": "x"}}):
        with pytest.raises(GC.ReadingPlanRefused, match="only the check outside"):
            GC.checked_outside({**copy.deepcopy(out), **change}, raw)


@ONE
def test_the_plan_must_be_the_one_for_the_bytes_that_were_sent(plan, tmp_path):  # noqa: F811
    stored, made = plan
    raw = CR.canon(made)
    out = G.call("compile_plan", [raw], TD.program(tmp_path, stored), TC.LIMITS).reply
    changes = [{"g6": {**out["g6"], "plan_result_sha256": "0" * 64}}, {"g6": {**out["g6"], "reading_sha256": "0" * 64}}, {"meta": {**out["meta"], "moves": "R"}}, {"steps": out["steps"][:-1]}]
    for change in changes:
        with pytest.raises(GC.ReadingPlanRefused, match="not the one for this planning result"):
            GC.checked_outside({**copy.deepcopy(out), **change}, raw)


def test_a_compiler_that_cannot_be_loaded_is_named_before_the_start(tmp_path, monkeypatch):
    """W2. The compiler has a program and limits of its own; once it is connected, it is loaded before every start."""
    plans = "def prepare():\n    return {'plan_from_reading': lambda r: {'action': 'PLAN', 'reason': 'x', 'solver': {'solution': 'R'}, 'plan': {}}}\n"
    (tmp_path / "planner_.py").write_text(plans)
    planner = G.Program("planner_", G.pinned(["planner_.py"], tmp_path))

    def owed(compiler):
        monkeypatch.setattr(G5, "run_guarded", G.make_run_guarded(planner, TC.LIMITS, reading=(b"{}", None), compiler=compiler))
        return [m for m in G5.missing() if m.startswith("run_guarded")]
    broken = TC.program(tmp_path)
    broken.files["experiments/D28_g4_planner/model.txt"] = (str(tmp_path / "own_2"), broken.files["experiments/D28_g4_planner/stand.txt"][1])                 # another model
    assert owed(None) == [] == owed((broken, TC.LIMITS))                      # today the compiler is not connected, and nobody asks for it
    monkeypatch.setattr(G5, "compile_plan", lambda *a: None)
    assert owed(None) == ["run_guarded: there is no program for the compiler's guarded process"]
    assert "AssertionError" in owed((broken, TC.LIMITS))[0]
    assert owed((TC.program(tmp_path), TC.LIMITS)) == []
