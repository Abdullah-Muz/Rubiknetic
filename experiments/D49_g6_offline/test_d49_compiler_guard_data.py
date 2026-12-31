"""Saving and reading back with real data (G6_COMPILER_GUARD_2026-12-24.md, section 4): the stored plans of G4 rounds 2 and 3, handed out by a stand-in compiler in the number types that the frozen
compiler uses, go the whole way: out of the process, through the gate, into ``plan.json``, and back. On 2026-12-24 a trial was lost because stand-ins had hidden an error in saving.

Real here: planner, guard, gate, session, files, plans. Stand-in: the compiler that finds the plan (it hands out the stored one), camera and reader. No MuJoCo."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402

import pytest  # noqa: E402

import g6_camera_run as CR  # noqa: E402
import g6_camera_standin as SI  # noqa: E402
import g6_compile as GC  # noqa: E402
import g6_guard as G  # noqa: E402
import gap_check as GAP  # noqa: E402
import test_d49_compiler_guard as TC  # noqa: E402
import test_d49_reading_compile as RC  # noqa: E402

from rubiknetic.cube_logic import SOLVED, invert, parse, to_string  # noqa: E402
from rubiknetic.cube_solve.facelets import cubie_to_facelets  # noqa: E402

pytestmark = TC.pytestmark
COMPILED = TC.REPO / "experiments/D28_g4_planner/results/compiled"
PLANS = [COMPILED / "pilot_r3/seq_528163.json", COMPILED / "pilot_r3/seq_528164.json", COMPILED / "pilot_r2/seq_528162.json"]      # two of round 3 and the largest of all 285
COMPILER = '''
import json
from pathlib import Path
import numpy as np
STORED = json.loads((Path(__file__).resolve().parent / "stored.json").read_text())
N = %d


def typed(x):
    """As the frozen compiler has them before anything is saved: numbers of numpy, tuples. A stored 1.0 may have been a whole number or a yes/no of numpy."""
    if isinstance(x, dict):
        return {k: typed(v) for k, v in x.items()}
    if isinstance(x, list):
        return tuple(typed(v) for v in x)
    if type(x) is float:
        return np.bool_(x) if x == 1.0 else np.int64(x) if x.is_integer() and str(x) != "-0.0" else np.float64(x)
    return x


class Compiler:
    def __init__(self, *a, **k):
        self.sol = {"A": {"q": np.zeros(7)}}

    def carry_stand_clear(self, waypoints):
        return 1.0, {}

    def compile(self, steps):
        assert N or json.loads(json.dumps(steps, default=float)) == STORED["steps"], "other steps than those of the stored plan"
        own = {k: v for k, v in STORED.items() if k not in ("meta", "plan_cost", "steps", "unrun_edges")}
        ops = [o for _ in range(20) for o in STORED["ops"]][:N] if N else STORED["ops"]
        out = typed({**own, "ops": ops})
        try:
            json.dumps(out)
            raise SystemExit("these are plain types: the test would show nothing")
        except TypeError:
            return out
'''


@pytest.fixture
def plan(request, monkeypatch):
    """(stored plan, its planning result as the camera route would have it). The gate is the real one."""
    stored = json.loads(request.param.read_text(encoding="utf-8"))
    monkeypatch.setitem(GC._CB, "mod", GC.load_compile_batch(RC.fake_compile_module(), name="t_guard_data"))
    monkeypatch.setattr(GC, "READING_COMPILE_ENABLED", True)
    GC._init(GC.G4_R2["k"], list(GC.G4_R2["exclude_ranks"]))
    cb, sol = GC._CB["mod"], stored["meta"]["moves"]
    p = cb.PL.plan(cb.W["B"], cb.W["G"], cb.W["start"], parse(sol), allowed=cb.W["allow"])
    d = RC.result(cb, 2)
    r = d["result"]
    r["read_state"] = "".join(cubie_to_facelets(SOLVED.apply_all(invert(parse(sol)))))
    r["solver"].update(solution=sol, length=len(sol.split()))
    r["plan"].update(cost=list(p["cost"]), steps=json.loads(json.dumps(p["steps"], default=float)), unrun_edges=[list(map(str, s["edge"])) for s in p["steps"] if s["edge"] not in cb.W["RUN"]],
                     turns=sol.split(), counts=GC._plan_counts(p["steps"]))
    return stored, d


def program(d, stored, n=0):
    p = TC.program(d)
    for i, (name, text) in enumerate({"experiments/D28_g4_planner/compile.py": COMPILER % n, "experiments/D28_g4_planner/stored.json": json.dumps(stored)}.items()):
        (d / f"data_{i}").write_text(text)
        p.files[name] = (str(d / f"data_{i}"), G.sha256(d / f"data_{i}"))
    return p


def text(x) -> str:
    return json.dumps(x, sort_keys=True)                                     # tells 1 from 1.0 from true, which == does not


@pytest.mark.parametrize("plan", PLANS, indirect=True, ids=lambda p: p.stem)
def test_a_real_plan_comes_out_is_saved_and_read_back_unchanged(plan, tmp_path):
    stored, made = plan
    prog, state = program(tmp_path, stored), SOLVED.apply_all(invert(parse(stored["meta"]["moves"])))

    class Side(SI.StandInSide):
        def plan_from_reading(self, reading):
            return {**made["result"], "g6_reading_sha256": CR.sha(reading), "logged_reading_sha256": CR.sha(reading)}

        def compile_plan(self, raw):
            return GC.checked_outside(G.call("compile_plan", [raw], prog, TC.LIMITS).reply, raw)
    shown = {k: list(getattr(state, k)) for k in ("cp", "co", "ep", "eo")}
    trial = {"tid": "made_up", "seed": 880961, "draw_seed": 880962, "scramble": {"moves": to_string(invert(parse(stored["meta"]["moves"])))}, "solution": stored["meta"]["moves"]}
    s = CR.Session(tmp_path / "run", ("e", "made_up"), 1, 1, trial, Side({}), log=lambda d: CR.serve(d, lambda k, **f: {"seq": 1, "prev_attempt_sha256": "0"}))
    now = lambda: {"time": 0.0, "steps": 0, "state_sha256": "0" * 64}  # noqa: E731
    assert s.look([{"camera": "c", "data": json.dumps({"shows": shown}).encode()}], "0" * 64, [0.0] * 14, None, now)
    f = s.plan(now)
    raw = f.read_bytes()
    back = json.loads(raw)
    assert CR.canon(back) == raw and back["fail"] is None and s.failed is None
    for k in stored:                                                          # every field of the stored plan, number by number, kind of number by kind of number
        if k != "meta":
            assert text(back[k]) == text(stored[k]), k
    assert set(back) == set(stored) | {"g6", "made_from"} and back["meta"]["moves"] == stored["meta"]["moves"] and "seed" not in back["meta"]
    p, st, _ = CR._file_problems(f.parent, {"exp": "e", **trial}, 1, True)
    assert p == [] and st["outcome"] == "RUN"
    known = GAP.known_plans([f.parent / "START.json"])                       # and the gap check takes the saved plan for a whole one
    assert GAP.meant(f, raw, back, known) == [] == GAP.whole(GAP.read_plan(raw))


@pytest.mark.parametrize("plan", PLANS[:1], indirect=True, ids=lambda p: p.stem)
def test_a_plan_as_long_as_the_longest_expected_one(plan, tmp_path):
    """Size only: 95 operations, put together from a real plan (a plan of twenty turns has not been compiled yet). The gate would rightly refuse it, so it is not asked."""
    stored, made = plan
    for n in (95, 400):
        a = G.call("compile_plan", [CR.canon(made)], program(tmp_path, stored, n), TC.LIMITS)
        ops = [o for _ in range(20) for o in stored["ops"]][:n]
        assert len(a.reply["ops"]) == len(ops) == min(n, 20 * len(stored["ops"])) >= 95 and text(a.reply["ops"]) == text(ops)
        raw = CR.canon(a.reply)
        assert CR.canon(json.loads(raw)) == raw and len(raw) < G.MAX_REPLY / 4 and a.peak_mb < 500


@pytest.mark.parametrize("plan", PLANS[1:2], indirect=True, ids=lambda p: p.stem)
@pytest.mark.parametrize("value, says", [("np.zeros(3)", "TypeError"), ("float('nan')", "ValueError"), ("float('inf')", "ValueError"), ("{(1, 2): 3}", "TypeError"), ("{1, 2}", "TypeError")])
def test_what_cannot_be_saved_is_an_error_with_a_name_and_no_plan(plan, tmp_path, value, says):
    """No stored plan (285 looked through) holds one of these. Should a compiler ever hand one out, the solve fails here, before an arm moves, and the reason names it."""
    stored, made = plan
    p = program(tmp_path, stored)
    f = tmp_path / "data_0"
    f.write_text(f.read_text().replace("            return out\n", f"            return {{**out, 'extra': {value}}}\n"))
    p.files["experiments/D28_g4_planner/compile.py"] = (str(f), G.sha256(f))
    with pytest.raises(G.GuardFailed, match=says) as e:
        G.call("compile_plan", [CR.canon(made)], p, TC.LIMITS)
    assert e.value.kind == "program"


@pytest.mark.parametrize("plan", PLANS[1:2], indirect=True, ids=lambda p: p.stem)
def test_this_file_would_see_a_missing_conversion(plan, tmp_path):
    """The error of 2026-12-24 in small: the line that turns numpy's numbers into plain ones is taken out."""
    stored, made = plan
    p, name = program(tmp_path, stored), "experiments/D49_g6_offline/g6_compile.py"
    old = (TC.REPO / name).read_text(encoding="utf-8")
    new = old.replace('"search_limit_reached": ((c.get("search") or {}).get("expansions") or 0) >= EXPANSION_LIMIT}\n    return json.loads(json.dumps(out, default=float))',
                      '"search_limit_reached": ((c.get("search") or {}).get("expansions") or 0) >= EXPANSION_LIMIT}\n    return out')
    assert new != old
    (tmp_path / "without.py").write_text(new, encoding="utf-8")
    p.files[name] = (str(tmp_path / "without.py"), G.sha256(tmp_path / "without.py"))
    with pytest.raises(G.GuardFailed, match="not JSON serializable"):
        G.call("compile_plan", [CR.canon(made)], p, TC.LIMITS)
