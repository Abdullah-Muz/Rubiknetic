"""Reviewer's second look, g6-offline-tools at c9887999 (2026-12-25). UNSCORED. Run with G6_TREE pointing at that worktree.
Neither MuJoCo nor the planner is loaded, here or in a child process: the plans are stored ones, and the program in the guard is a toy that hands them out. ``OPEN``: passes while the gap exists."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

TREE = Path(os.environ["G6_TREE"])
for f in ("experiments/D53_g6_s1_tools", "experiments/D49_g6_offline", "src"):
    sys.path.insert(0, str(TREE / f))

import d53_common as C  # noqa: E402
import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_compile as GC  # noqa: E402
import g6_guard as G  # noqa: E402
import test_d49_compiler_guard as TC  # noqa: E402
from test_d53_registration_gaps import reg  # noqa: E402,F401

from rubiknetic.cube_logic import SOLVED, invert, parse  # noqa: E402
from rubiknetic.cube_solve.facelets import cubie_to_facelets  # noqa: E402

GAP = GC and __import__("gap_check")
LIMITS = G.Limits(30, 400)


# ---- the real start: the clock -------------------------------------------------------------------------------------------------------------------------------------
CLOCK = '''
NOW = ctypes.create_string_buffer(16)
libc.__errno_location.restype = ctypes.POINTER(ctypes.c_int)
def clock(which):
    """As libc++'s steady_clock::now asks: 0, or (-1, reason)"""
    r = libc.clock_gettime(which, NOW)
    return r if r == 0 else [r, libc.__errno_location()[0]]
'''


def test_the_steady_clock_fails_in_the_guard_already_while_loading(tmp_path):
    """MuJoCo 4.0.1 (``libmujoco.so``, read with objdump, not loaded): ``mjCModel::TryCompile`` begins with ``std::chrono::steady_clock::now()``, for every model. That function calls clock_gettime(1, ..) and,
    if the answer is not 0, throws "clock_gettime(CLOCK_MONOTONIC) failed" and terminates. Here: the answer in the guard is -1, not permitted."""
    assert TC.small(tmp_path, CLOCK + "EARLY = clock(1)")["early"] == [-1, 1]


def test_a_program_that_terminates_is_reported_with_a_misleading_call(tmp_path):
    """What the one try would then say: not "clock", but the call with which abort() ends a process."""
    with pytest.raises(G.GuardFailed) as e:
        TC.small(tmp_path, "libc.abort()")
    print(e.value)
    assert "clock" not in str(e.value) and any(f"call {n} " in str(e.value) for n in (39, 186, 234, 200)), str(e.value)


def test_the_number_of_processors_can_be_asked_while_loading_only(tmp_path):
    """MuJoCo asks for it (``std::thread::hardware_concurrency``, that is sysconf(84)) in every model it builds, also with ``usethread`` off."""
    assert TC.small(tmp_path, "EARLY = libc.sysconf(84)")["early"] >= 1
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        TC.small(tmp_path, "S = libc.sysconf", "S(84)")


# ---- a missing or late file ----------------------------------------------------------------------------------------------------------------------------------------
def test_a_missing_file_is_named_and_a_late_one_ends_it(tmp_path):
    with pytest.raises(G.GuardFailed, match=r"open /program/missing.json"):
        TC.small(tmp_path, "open('/program/missing.json')")
    assert TC.small(tmp_path, "EARLY = look('/program/missing.json')")["early"] is None          # C code only hears "not there" and must say it itself, as MuJoCo does
    with pytest.raises(G.GuardFailed, match=r"call 2 \(open\)|call 257 \(openat\)"):
        TC.small(tmp_path, "NAME = ctypes.c_char_p(b'/program/data.txt')", "O(NAME, 0)")


# ---- W1, W4: the way through the real connection, without the planner --------------------------------------------------------------------------------------------
STORED = json.loads((TREE / "experiments/D28_g4_planner/results/compiled/pilot_r3/seq_528164.json").read_text())
TOY = '''
import hashlib, json
from pathlib import Path
P = json.loads(Path("/program/stored.json").read_text())
CHANGE = %r
def compile_plan(raw):
    d = json.loads(raw)
    out = {**P, "meta": {"moves": d["result"]["solver"]["solution"]}, "steps": d["result"]["plan"]["steps"]}
    out["meta"].update(allowed=P["meta"]["allowed"])
    out["g6"] = {"status": "NOT_CHECKED", "reading_sha256": d["reading_sha256"], "plan_result_sha256": hashlib.sha256(raw).hexdigest()}
    out["g6"].update(CHANGE.pop("g6", {}))
    out.update(CHANGE)
    return out
def prepare():
    return {"compile_plan": compile_plan, "loaded": lambda: {"loaded": True}}
'''


def made() -> bytes:
    sol, steps = STORED["meta"]["moves"], STORED["steps"]
    return CR.canon({"schema": "g6-start-plan-v1", "reading_sha256": "a" * 64, "result": {
        "schema": "d61-g6-plan-from-reading-v1", "g6_reading_sha256": "a" * 64, "logged_reading_sha256": "b" * 64, "action": "PLAN", "reason": "planned_from_reading", "used": "view1",
        "read_state": "".join(cubie_to_facelets(SOLVED.apply_all(invert(parse(sol))))), "compiled": "NOT_COMPILED", "files": {"experiments/D28_g4_planner/planner.py": "c" * 64},
        "plan": {"start_grasp": GC.START_GRASP, "already_done": None, "cost": STORED["plan_cost"], "steps": steps, "unrun_edges": STORED["unrun_edges"], "turns": sol.split(), "edge_set": "k8-x568",
                 "counts": GC._plan_counts(steps), "hold": "c1"},
        "solver": {"status": "SOLVED", "solution": sol, "length": len(sol.split()), "steps": 5, "short_steps": 5, "long_steps": 0, "short_limit_reached": False, "direction": None, "short_limit": 10_000_000,
                   "long_limit": 12_000_000}}})


@pytest.fixture
def side(tmp_path, monkeypatch):
    def ask(**change):
        (tmp_path / "toy.py").write_text(TOY % change)
        (tmp_path / "stored.json").write_text(json.dumps(STORED))
        p = G.Program("toy", G.pinned(["toy.py", "stored.json"], tmp_path), disk=True)
        monkeypatch.setattr(G5, "run_guarded", G.make_run_guarded(None, LIMITS, compiler=(p, LIMITS)))
        return G5.Side().compile_plan(made())
    return ask


START = {"label": "KNOWN", "state": {"cp": [1, 0, 2, 3, 4, 5, 6, 7], "ep": list(range(12)), "co": [0] * 8, "eo": [0] * 12}, "legal": True}


def goes(plan):
    return CS.start_outcome(START, STORED["meta"]["moves"], plan, lambda a, b: True)


def test_W1_a_good_plan_goes_and_one_without_the_stands_limit_does_not(side):
    good, bad = side(), side(carry_stand_gate_mm=None)
    assert good["fail"] is None and good["g6"]["status"] == "COMPILED" and goes(good) == ("RUN", None)
    assert "carry_stand_gate_mm" in str(bad["fail"]) and goes(bad) == ("FAILED", "plan_not_compiled")


@pytest.mark.parametrize("change", [{"g6": {"status": "COMPILED"}}, {"g6": {"status": None}}, {"g6": {"status": "checked"}}, {"g6": {"plan_result_sha256": "0" * 64}}, {"g6": {"reading_sha256": "0" * 64}},
                                    {"steps": STORED["steps"][:-1]}, {"meta": {"moves": "R", "allowed": STORED["meta"]["allowed"]}}, {"fail": {"kind": "ik"}}, {"fail": 0}, {"fail": ""}, {"ops": []}],
                         ids=["says COMPILED", "no word", "another word", "other bytes", "other reading", "a step less", "other turns", "fail beside NOT_CHECKED", "fail 0", "fail empty", "no operations"])
def test_W1_W4_nothing_else_is_flown(side, change):
    try:
        plan = side(**copy.deepcopy(change))
    except G.GuardFailed:
        return
    assert goes(plan)[0] == "FAILED", plan["g6"]


# ---- G2 with the real field names ----------------------------------------------------------------------------------------------------------------------------------
def change_first(key):
    def go(m):
        m["code_files_sha256"][key] = "0" * 64
    return go


@pytest.mark.parametrize("change", [lambda m: m.update(gap_check_sha256="0" * 64), lambda m: m.update(mujoco="4.0.0"), lambda m: m.update(mujoco=None), lambda m: m.update(robot_model_sha256="0" * 64),
                                    lambda m: m.update(code_commit="unknown"), lambda m: m.update(code_files_sha256={}), *(change_first(f) for f in GAP.MUST),
                                    change_first("experiments/D26_handoff_pilot/transit.py"), change_first("experiments/not_there.py"), lambda m: m.pop("mujoco"), lambda m: m.clear()])
def test_G2_another_content_under_the_real_names_stops_it(reg, change):  # noqa: F811
    """The fifth OPEN test of the first look asked for other names and changed only the folder's path. Here: ``made_with``, and what it says."""
    d, _, _, step = reg
    assert step(d)[0] == []
    d["code"] = "/somewhere/else"                                              # the same files at another place: rightly no problem
    assert step(d)[0] == []
    change(d["made_with"])
    assert step(d)[0] and all(x.startswith("gaps: ") for x in step(d)[0])


def test_G2_a_summary_that_does_not_say_with_what_it_was_compiled_is_refused(reg):  # noqa: F811
    d, _, summary, step = reg
    s = json.loads(summary.read_text())
    del s["meta"]["compiled_with"]
    summary.write_text(json.dumps(s))
    d["known"] = GAP.origin([summary])
    assert any("compiled with None" in x for x in step(d)[0])


def test_OPEN_G2_a_program_that_was_loaded_from_elsewhere_or_left_out_is_not_noticed(reg):  # noqa: F811
    """Only five programs must be on the list. ``made_with`` writes down what was loaded from ``--code``; a module that came from another checkout is not written down, and nobody misses it."""
    d, _, _, step = reg
    assert "experiments/D26_handoff_pilot/transit.py" not in d["made_with"]["code_files_sha256"] and "src/rubiknetic/cube_logic/notation.py" not in d["made_with"]["code_files_sha256"]
    assert step(d)[0] == []
