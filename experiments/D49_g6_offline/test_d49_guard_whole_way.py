"""The whole way of a camera solve with the guarded process in it, STAND-INS everywhere else: request and pictures in; reading, solution and plan out of the guard, in the full form of D61's
wrapper; ``compile_from_reading`` with a made-up compiler; both checks and the verdict. And every kind of failure of the guard as a failed solve with its own reason. No MuJoCo; no evidence."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402

import pytest  # noqa: E402

import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_standin as SI  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_compile as GC  # noqa: E402
import g6_guard as G  # noqa: E402
import g6_rescore as RS  # noqa: E402
import test_d49_guard as A  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
import test_d49_reading_compile as RC  # noqa: E402
from test_d49_camera_run import cam  # noqa: E402,F401
from test_d49_guard import hostile  # noqa: E402,F401
from test_d49_interruptions import fixture_list  # noqa: E402,F401
from test_d49_reading_compile import cb  # noqa: E402,F401

from rubiknetic.cube_logic import SOLVED, invert, parse  # noqa: E402
from rubiknetic.cube_solve.facelets import cubie_to_facelets  # noqa: E402

pytestmark = pytest.mark.skipif(bool(G.barriers_missing()), reason="this machine does not give the barriers")
FULL_FORM = '''

import hashlib
RESULTS = json.loads(%r)
_short = plan_from_reading


def plan_from_reading(reading):
    r = _short(reading)
    return {**RESULTS[r["solver"]["solution"]], "g6_reading_sha256": hashlib.sha256(reading).hexdigest()} if r["action"] == "PLAN" else r
'''


def planner_result(cb, sol: str) -> dict:  # noqa: F811
    """What D61's wrapper returns for this solution, planned by the frozen planner."""
    p, r = cb.PL.plan(cb.W["B"], cb.W["G"], cb.W["start"], parse(sol), allowed=cb.W["allow"]), RC.result(cb, 6)["result"]
    r["plan"].update(cost=list(p["cost"]), steps=json.loads(json.dumps(p["steps"], default=float)), turns=sol.split(), counts=GC._plan_counts(p["steps"]),
                     unrun_edges=[list(map(str, s["edge"])) for s in p["steps"] if s["edge"] not in cb.W["RUN"]])
    r["solver"].update(solution=sol, length=len(sol.split()))
    r["read_state"] = "".join(cubie_to_facelets(SOLVED.apply_all(invert(parse(sol)))))
    return r


def full_program(d, book, results):
    p = A.standin_program(d, book)
    f = d / "standin_program.py"
    text = f.read_text()
    at = text.index("\ndef prepare():")
    f.write_text(text[:at] + FULL_FORM % json.dumps(results) + "\n" + text[at:])
    return G.Program(p.module, {**p.files, **G.pinned([f.name], d)}, p.program_path, p.packages)


def test_from_the_pictures_to_the_verdict(cam, cb, tmp_path):  # noqa: F811
    results = {s: planner_result(cb, s) for s in cam.book}
    recorded = {json.dumps(r["plan"]["steps"], sort_keys=True): {k: cam.book[s][k] for k in ("ops", "fail")} for s, r in results.items()}
    cb.W["C"].compile = lambda steps: {**recorded[json.dumps(json.loads(json.dumps(steps, default=float)), sort_keys=True)], "search": {"expansions": 1}}      # the made-up compiler
    seen = []
    cam.side = A.GuardedStandIn(cam.book, G.make_run_guarded(full_program(tmp_path, cam.book, results), G.Limits(60, 600), lambda part, a: seen.append(part)))
    cam.side.compile_plan = GC.compile_from_reading                                                # the real way in, as g6_camera_run calls it
    assert cam.run() == 3 and seen == ["read_view", "finish_reading", "plan_from_reading"] * 3
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED", (v["primary"]["integrity_problems"], v["comparison"]["disagreements"], {t: x["failures"] for t, x in v["primary"]["trials"].items()})
    assert T.passed(v) == ["g6f_28145", "g6f_28146"] and {x["reading"] for x in v["primary"]["camera_starts"]["solves"].values()} == {"right"}
    assert v["primary"]["camera_starts"]["guard_failures"] == v["rescore"]["camera_guard_failures"] == {} and not v["final"]
    for t in cam.doc["trials"]:
        d = cam.start(t["tid"])
        st, raw, plan = json.loads((d / "START.json").read_bytes()), (d / "plan_result.json").read_bytes(), json.loads((d / "plan.json").read_bytes())
        assert st["outcome"] == "RUN" and plan["g6"]["plan_result_sha256"] == CR.sha(raw) == plan["made_from"]["plan_result_sha256"]
        assert plan["g6"]["reading_sha256"] == st["reading_sha256"] == json.loads(raw)["result"]["g6_reading_sha256"] and plan["meta"]["moves"] == st["solution"]


def test_a_plan_that_does_not_compile_or_was_altered_on_the_way(cam, cb, tmp_path):  # noqa: F811
    """The compiler says no: its own reason. A result that is not the frozen planner's: an error of our program, no tour."""
    tid = cam.one()
    good = {s: planner_result(cb, s) for s in cam.book}
    cb.W["C"].compile = lambda steps: {"ops": [], "fail": {"kind": "ik", "why": "made up"}, "search": {"expansions": 400}}
    cam.side = A.GuardedStandIn(cam.book, G.make_run_guarded(full_program(tmp_path, cam.book, good), G.Limits(60, 600)))
    cam.side.compile_plan = GC.compile_from_reading
    assert cam.run() == 1
    v = cam.verdict()
    row = v["primary"]["camera_starts"]["solves"][tid]
    assert v["combined_status"] == "REPORTED" and row["reason"] == "plan_not_compiled" and "search limit" in row["detail"] and v["rescore"]["camera_starts"][tid][1] == "plan_not_compiled"
    for r in good.values():
        r["plan"]["cost"] = [0]
    f = full_program(tmp_path, cam.book, good)
    reading = (cam.start(tid) / "reading.json").read_bytes()
    r = G.call("plan_from_reading", [reading], f, G.Limits(60, 600)).reply
    with pytest.raises(GC.ReadingPlanRefused, match="of its steps"):
        GC.compile_from_reading(CR.canon({"schema": CR.PLAN_SCHEMA, "reading_sha256": CR.sha(reading), "result": r}))


FAILURES = {"refused": ("read_view", lambda h: h("open", "/etc/passwd")), "barrier": ("finish_reading", lambda h: h("native open", "/etc/passwd", without=("checks",))),
            "time": ("plan_from_reading", lambda h: h("for ever", limits=G.Limits(2, 400))), "memory": ("plan_from_reading", lambda h: h("memory", limits=G.Limits(20, 150))),
            "program": ("plan_from_reading", lambda h: h("error")), "reply": ("read_view", lambda h: h("write into the reply")),
            "input": ("finish_reading", lambda h: G.call("finish_reading", [[{"known": True, "raw": {"seed": 1}}]], None, A.LIMITS)),
            "not_available": ("compile_plan", lambda h: G.call("compile_plan", [b"{}"], None, A.LIMITS))}


@pytest.mark.parametrize("kind", CS.GUARD_KINDS)
def test_every_failure_of_the_guard_is_a_failed_solve_with_its_own_reason(cam, hostile, kind):  # noqa: F811
    part, fail = FAILURES[kind]
    cam.side = SI.StandInSide(cam.book)
    setattr(cam.side, part, lambda *a: fail(hostile))
    tid = cam.one()
    assert cam.run() == 1
    v = cam.verdict()
    p = v["primary"]["trials"][tid]
    assert v["combined_status"] == "REPORTED", (v["primary"]["integrity_problems"], v["comparison"]["disagreements"])
    assert (p["pass"], p["reason_g6"]["reason"], p["reason_g6"]["sub_label"]) == (False, "OTHER", f"guard_{kind}")
    assert v["primary"]["camera_starts"]["guard_failures"] == v["rescore"]["camera_guard_failures"] == {tid: kind} and tid not in v["primary"]["camera_starts"]["solves"]
    assert cam.run() == 0 and not cam.start(tid, 2).exists()                                       # never begun again


def test_the_kind_is_the_guards_word_and_not_what_the_program_said():
    said = 'Traceback:\n  File "x"\ng6_guard.GuardFailed: guarded process: program: ValueError: x\ng6_guard.GuardFailed: guarded process: time: made up\n'
    reg = {"start_source": "camera"}
    for text, kind in ((said, "program"), ("GuardFailed: guarded process: odd: x", "not_known"), ("ValueError: GuardFailed: guarded process: time: x", None), ("ValueError: x", None), (None, None)):
        rec = {"harness_exception": text}
        assert CS.guard_failure(rec) == kind and RS._guard_failures(reg, {("e", "t"): rec}) == ({"t": kind} if kind else {}), text
    assert RS._guard_failures({}, {}) is None and set(CS.GUARD_KINDS) == set(FAILURES)


def small(d, body="return {}"):
    f = d / "small.py"
    f.write_text(f"import json\ndef prepare():\n    {body}\n")
    return G.Program("small", G.pinned([f.name], d))


def owed(monkeypatch, run, reader=False):
    monkeypatch.setattr(G5, "run_guarded", run)
    if reader:
        for n in ("read_view", "finish_reading"):
            monkeypatch.setattr(G5, n, lambda *a: None)
    return [m for m in G5.missing() if m.startswith("run_guarded")]


PLANS = "return {'plan_from_reading': lambda r: {'action': 'PLAN', 'reason': 'made up', 'solver': {'solution': 'R'}, 'plan': {}}%s}"
STOPS = "return {'plan_from_reading': lambda r: {'action': 'SAFE_STOP', 'reason': 'no_plan', 'solver': {'solution': None}, 'plan': None}}"
READS = ", 'read_view': lambda r, p: {'known': %s, 'raw': 1}, 'finish_reading': lambda v: {'fields': {}, 'raw': v}"
SHOWN = (b'{"ticket":"ab"}', [b"made up"])


def test_a_connected_guard_is_tried_before_a_start(monkeypatch, tmp_path):
    """Not connected today: the part refuses, and nothing is tried. Connected: the barriers and then one made-up reading; every failure is named."""
    assert "built, not connected" in G5.missing()[0] and len(G5.missing()) == 6
    run = lambda body, **k: G.make_run_guarded(small(tmp_path, body), A.LIMITS, **k)  # noqa: E731
    made = {"reading": (b"{}", None)}
    assert owed(monkeypatch, run(PLANS % "", **made)) == []
    assert "no plan (no_plan)" in owed(monkeypatch, run(STOPS, **made))[0]
    assert "another plan than outside the guard" in owed(monkeypatch, run(PLANS % ""))[0]                     # against the pinned made-up reading and its known reply
    assert "KeyError" in owed(monkeypatch, run("return {}", **made))[0]
    assert "more than 2 s" in owed(monkeypatch, G.make_run_guarded(small(tmp_path, "\n    while True: pass"), G.Limits(2, 400), **made))[0]        # with the limits of a solve
    monkeypatch.setattr(G, "barriers_missing", lambda: ["guarded process: not_available: namespaces: EPERM"])
    assert owed(monkeypatch, run(PLANS % "", **made)) == ["run_guarded: guarded process: not_available: namespaces: EPERM"]


def test_a_delivered_reader_must_read_made_up_pictures_before_a_start(monkeypatch, tmp_path):
    def run(known, **k):
        return G.make_run_guarded(small(tmp_path, PLANS % (READS % known)), A.LIMITS, reading=(b"{}", None), **k)
    assert owed(monkeypatch, run("True"), reader=True) == ["run_guarded: no made-up pictures to try the reader with"]
    assert owed(monkeypatch, run("True", pictures=SHOWN), reader=True) == []
    assert "does not know the made-up pictures" in owed(monkeypatch, run("False", pictures=SHOWN), reader=True)[0]
    assert "KeyError" in owed(monkeypatch, G.make_run_guarded(small(tmp_path, PLANS % ""), A.LIMITS, reading=(b"{}", None), pictures=SHOWN), reader=True)[0]
    assert G.READING_SCHEMA == CR.READING_SCHEMA


@pytest.mark.skipif(not (A.G5_ROOT / "experiments/D61_g6_long_plans/pinned_files.py").is_file(), reason="the branch with D59 and D61 is not here")
def test_the_real_solver_and_planner_pass_the_trial(monkeypatch, tmp_path):
    p = A.real_program(tmp_path)
    assert owed(monkeypatch, G.make_run_guarded(p, G.Limits(150, 800))) == []
    name = "experiments/D28_g4_planner/results/coverage_coax_L6.json"
    other = tmp_path / "changed.json"
    other.write_bytes(open(p.files[name][0], "rb").read() + b" ")
    q = G.Program(p.module, {**p.files, name: (str(other), p.files[name][1])}, p.program_path, p.packages)
    assert "is not the pinned one" in owed(monkeypatch, G.make_run_guarded(q, G.Limits(150, 800)))[0]


# ---- the guard's own files, and a caller that is halted ------------------------------------------------------------------------------------------------
def test_the_guards_own_files_are_compared_before_every_use(monkeypatch, tmp_path):
    assert (G.sha256(G.CHILD), G.sha256(G.CHILD.with_name("g6_guard_probe.py"))) == (G.CHILD_SHA256, G.PROBE_SHA256)
    p, ask = small(tmp_path, PLANS % ""), lambda q: G.call("plan_from_reading", [b"{}"], q, A.LIMITS)
    assert ask(p).reply["action"] == "PLAN"
    child = tmp_path / "g6_guard_child.py"
    child.write_bytes(G.CHILD.read_bytes())
    monkeypatch.setattr(G, "CHILD", child)
    assert ask(p).reply["action"] == "PLAN"                                                        # the same content at another place
    child.write_bytes(child.read_bytes() + b"# exchanged between two calls\n")
    with pytest.raises(G.GuardFailed, match="refused: the guard's own inside is not the pinned file"):
        ask(p)
    child.unlink()
    with pytest.raises(G.GuardFailed, match="not_available"):
        ask(p)


HALTED = '''
import sys, time
from pathlib import Path
import g6_guard as G
f = Path(sys.argv[1])
try:
    a = G.call("read_view", [b'{"ticket":"ab"}', [b"x"]], G.Program(f.stem, G.pinned([f.name], f.parent)), G.Limits(3, 400))
    print("answer", a.seconds < 3, round(a.halted))
except G.GuardFailed as e:
    print("failed", e)
'''


@pytest.mark.parametrize("work, says", [("time.perf_counter()", "answer True 5"), ("any(False for _ in range(2_000_000_000))", "failed guarded process: time: more than 3 s of processor time")],
                         ids=["quick", "too slow"])
def test_a_halt_of_the_caller_is_not_counted_and_gives_a_slow_solve_no_more_time(tmp_path, work, says):
    """W4. The program inside runs on while its caller is halted; its processor time counts then."""
    import signal
    import subprocess
    import time
    from pathlib import Path
    f = tmp_path / "p.py"
    f.write_text(f"import time\ndef prepare():\n    return {{'read_view': work}}\ndef work(r, p):\n    {work}\n    return {{'known': True, 'raw': 1}}\n")
    p = subprocess.Popen([sys.executable, "-B", "-c", HALTED, str(f)], stdout=subprocess.PIPE, text=True, cwd=A.HERE)
    for _ in range(200):
        time.sleep(0.02)
        if Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split():
            break
    p.send_signal(signal.SIGSTOP)
    time.sleep(5)
    p.send_signal(signal.SIGCONT)
    assert says in p.communicate(timeout=30)[0]


@pytest.mark.skipif(not (A.G5_ROOT / "experiments/D61_g6_long_plans/pinned_files.py").is_file(), reason="the branch with D59 and D61 is not here")
def test_the_real_planners_reply_is_taken_by_the_compile_way_in(cb, tmp_path):  # noqa: F811
    """D61's wrapper with the real solver inside the guard, made-up readings of 1 to 11 turns: every reply goes through ``compile_from_reading`` as it is, and the start would run."""
    program = A.real_program(tmp_path)
    rows = json.loads((A.HERE / "results/guard_made_up_readings_2026-12-24.json").read_text())["readings"]
    for row in [r for r in rows if r["turns"] in (1, 4, 11)]:
        raw = row["record"].encode()
        reply = G.call("plan_from_reading", [raw], program, G.Limits(150, 800)).reply
        result = {"schema": CR.PLAN_SCHEMA, "reading_sha256": CR.sha(raw), "result": reply}
        plan = {**GC.compile_from_reading(CR.canon(result)), "made_from": {}}
        assert CR.outcome(json.loads(raw), result, plan) == ("RUN", None, reply["solver"]["solution"]) and plan["fail"] is None
