"""The file list and the start program of the compiler's guarded process (g6_compiler_start.py). MuJoCo blocked or made up; the real compiler is never started here, inside or outside."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_compile_inside as I  # noqa: E402
import g6_compiler_start as CS  # noqa: E402
import g6_guard as G  # noqa: E402
import test_d49_compiler_guard as TC  # noqa: E402

HERE, REPO = TC.HERE, TC.REPO


class Spec:
    """A made-up model builder: what comes out depends on the threads only if ``torn``."""
    torn = False

    def __init__(self):
        self.compiler = types.SimpleNamespace(usethread=1)

    def copy(self):
        return Spec()

    def compile(self):
        return types.SimpleNamespace(nmesh=3, raw=bytes([7, self.compiler.usethread if self.torn else 0]))


def made_up_mujoco():
    mj = types.ModuleType("mujoco")
    mj.MjSpec = type("MjSpec", (Spec,), {})
    mj.set_mjcb_time = lambda f: setattr(mj, "timer", f)
    mj.mj_getCache, mj.mj_clearCache = lambda: None, lambda c: None
    mj.mj_sizeModel = lambda m: len(m.raw)
    mj.mj_saveModel = lambda m, f, b: b.__setitem__(slice(None), list(m.raw))
    return mj


def test_threads_are_off_for_every_model_and_the_comparison_would_see_a_difference(monkeypatch):
    mj = made_up_mujoco()
    monkeypatch.setitem(sys.modules, "mujoco", mj)
    I.one_thread()
    s = mj.MjSpec()
    s.compile()
    assert s.compiler.usethread == 0
    for torn in (False, True):
        mj, built = made_up_mujoco(), []
        mj.MjSpec.torn = torn
        mj.MjSpec.copy = lambda self: type(self)()
        CS.compare_threads(mj, built)
        s = mj.MjSpec()
        assert s.compile().raw == bytes([7, 0]) and s.compiler.usethread == 0 and built[0]["same_bytes"] is not torn and built[0]["usethread_was"] == 1
    monkeypatch.setitem(sys.modules, "mujoco", None)
    I.one_thread(), I.no_timer()                                              # a stand-in without MuJoCo: nothing to do


def test_no_start_beside_another_simulation_or_without_memory(monkeypatch, capsys):
    monkeypatch.setattr(CS, "busy", lambda: "another simulation of this project runs (process 1)")
    monkeypatch.setattr(CS.GU, "call", lambda *a: pytest.fail("started"))
    assert CS.main(["--model", "/nowhere", "--start"]) == CS.REFUSED == CS.main(["--model", "/nowhere", "--write-list", "/nowhere/x"])
    monkeypatch.undo()
    monkeypatch.setattr(CS, "MIN_MB", 10**9)
    assert "of memory available" in CS.busy()


def made_up_model(d: Path) -> Path:
    xml, mesh = d / f"{CS.MODEL}.xml", d / "third_party_cad/robot/mesh.stl"
    xml.parent.mkdir(parents=True)
    xml.write_text('<mujoco><compiler meshdir=".."/><asset><mesh name="a" file="mesh.stl"/></asset></mujoco>')
    xml.with_name(f"{Path(CS.MODEL).name}_gripper_calibration.json").write_text("{}")
    mesh.write_text("a private mesh")
    return mesh


FAKE = '''
import json, sys, types
sys.path.insert(0, {here!r})
import test_d49_compiler_start as T
mj = T.made_up_mujoco()
mj.mj_step = lambda *a: None
sys.modules["mujoco"] = mj
from test_d49_compile import fake_compile_module
import g6_compile as G, g6_compiler_start as S
from pathlib import Path
fake = fake_compile_module()
def loads(self, *a, **k):
    self.sol = {{"A": {{"q": [0.0] * 7}}}}
    mj.MjSpec().compile()
fake.Compiler.__init__ = loads
fake.Compiler.carry_stand_clear = lambda self, w: (0.25, {{}})
G._CB["mod"] = G.load_compile_batch(fake, name="t_list")
S.busy = lambda: None
sys.exit(S.main(["--model", {model!r}, "--write-list", {out!r}]))
'''


def test_the_list_program_from_the_load_to_the_list_with_a_made_up_compiler(tmp_path):
    """Everything but the compiler and MuJoCo is real: what is opened, private names, the list, the comparison of all files."""
    out, mesh = tmp_path / "raw.json", made_up_model(tmp_path)
    p = subprocess.run([sys.executable, "-B", "-c", FAKE.format(here=str(HERE), model=str(tmp_path), out=str(out))], cwd=HERE, capture_output=True, text=True, timeout=120, env={**os.environ, "PYTHONPATH": str(REPO / "src")})
    assert p.returncode == 0, p.stderr[-1500:]
    raw = json.loads(out.read_text())
    assert raw["models"][0]["same_bytes"] is True and raw["answer"] == {"loaded": True, "stand_m": [0.25]} and raw["opened_by_python"]["question"] == []
    assert {str(REPO / f) for f in CS.DATA} == {f for v in raw["opened_by_python"].values() for f in v if "/pilot_" not in f}                       # the tables that the real planner opens are those named in the program
    d = CS.to_list({**raw, "mujoco": "4.0.1"}, tmp_path, git=set)
    assert {x["sha256"] for x in d["private"]} == {G.sha256(f) for f in CS.model_files(tmp_path)} and len(d["private"]) == 3 and d["private"][0]["name"] == "private_01" and "mesh.stl" not in json.dumps(d) and str(tmp_path) not in json.dumps(d)
    assert "experiments/D28_g4_planner/planner.py" in d["files"] and "experiments/D49_g6_offline/g6_compile.py" in d["files"] and "numpy" in d["packages"]
    assert d["files"][CS.GENERATOR] == G.sha256(CS.INSTEAD)
    with pytest.raises(ValueError, match="must not be inside"):               # this test's own helpers brought the seed audit along; the check sees it
        CS.places(d, tmp_path)
    d["files"] = {n: h for n, h in d["files"].items() if not CS.NOT_INSIDE.search(n)}
    files = CS.places(d, tmp_path)
    assert set(CS.LATE) <= set(files) and files["third_party_cad/robot/mesh.stl"] == (str(mesh), G.sha256(mesh)) and files[CS.GENERATOR][0] == str(CS.INSTEAD)
    mesh.write_text("another mesh")
    with pytest.raises(ValueError, match="private_0[123] was not found by its hash"):
        CS.places(d, tmp_path)


def test_a_list_with_plans_or_draws_is_refused(tmp_path):
    (tmp_path / "third_party_cad").mkdir()
    for n in ("experiments/D28_g4_planner/results/compiled/pilot_r3/seq_528163.json", "experiments/D49_g6_offline/g6_draws.py"):
        with pytest.raises(ValueError, match="must not be inside"):
            CS.places({"files": {n: G.sha256(REPO / n)}, "private": []}, tmp_path)


# ---- the guard names the call --------------------------------------------------------------------------------------------------------------------------------------------
@TC.pytestmark
def test_the_guard_names_the_forbidden_call(tmp_path):
    for body, says in (("EARLY = libc.socket(2, 1, 0)", "call 41 (socket)"), ("EARLY = libc.syscall(435, 0, 0)", "call 435 (clone3)"), ("EARLY = libc.syscall(400, 0, 0)", "call 400 (no name here)")):
        with pytest.raises(G.GuardFailed, match="SIGSYS") as e:
            TC.small(tmp_path, body)
        assert says in str(e.value), str(e.value)


def test_without_the_kernels_log_it_says_so(monkeypatch):
    for answer in (types.SimpleNamespace(stdout="nothing"), types.SimpleNamespace(stdout=LINE % (50.0, 7, 41)), OSError()):
        def run(*a, _r=answer, **k):
            if isinstance(_r, OSError):
                raise _r
            return _r
        monkeypatch.setattr(G.subprocess, "run", run)
        assert G.forbidden_call(100.0) == "the kernel's log does not say which"
    monkeypatch.setattr(G.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout=LINE % (50.0, 7, 41) + LINE % (101.0, 8, 56) + LINE % (102.0, 9, 2)))
    assert G.forbidden_call(100.0) == "call 2 (open), call 56 (clone) (more than one process was ended in this time)" and G.forbidden_call(101.5) == "call 2 (open)"


LINE = '[5.1] audit: type=1326 audit(%.3f:1350): auid=1 uid=1000 subj=kernel pid=%d comm="python3.12" exe="/usr/bin/python3.12" sig=31 arch=c000003e syscall=%d compat=0 ip=0x7 code=0x80000000\n'


# ---- the real list ---------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_kept_list_is_todays_and_holds_no_private_name():
    text = CS.LIST.read_text(encoding="utf-8")
    d = json.loads(text)
    assert not CS.re.search(r"\.stl|xarm|1305|/home/|/mnt/c/Users|third_party", text) and all(CS.re.fullmatch(r"private_\d\d", x["name"]) and set(x) == {"name", "sha256", "kb"} for x in d["private"])
    assert len(d["private"]) == 34 and set(CS.DATA) <= set(d["files"]) and d["files"][CS.GENERATOR] == G.sha256(CS.INSTEAD) and not [f for f in d["files"] if CS.NOT_INSIDE.search(f)]
    changed = [f for f, h in d["files"].items() if f != CS.GENERATOR and G.sha256(REPO / f) != h]
    assert changed == [], "a program has changed since the list was made: make its hash new, and look whether it loads other files"
    assert "experiments/D49_g6_offline/g6_compile_inside.py" in d["files"] and "experiments/D28_g4_planner/compile.py" in d["files"]
    assert len(d["load_outside"]["models"]) == 9 and all(m["same_bytes"] is True and m["usethread_was"] == 1 for m in d["load_outside"]["models"])       # threads change nothing in the model


def test_no_program_on_the_real_list_names_a_draw_of_g6():
    """The test of the leak attempts, repeated on the real files (review 27331c66, section 1)."""
    seed = CS.re.compile(r"(?<![\d.])[1-9]?52\d{3}(?![\d.])")
    d = json.loads(CS.LIST.read_text(encoding="utf-8"))
    found = {f: sorted(set(seed.findall((REPO / f).read_text(encoding="utf-8"))))[:3] for f in d["files"] if f != CS.GENERATOR}
    assert {f: s for f, s in found.items() if s} == {}


@TC.pytestmark
def test_the_library_modules_of_the_real_list_can_be_loaded_in_the_guard(tmp_path):
    """Everything but MuJoCo: a wrong name in the list would cost a real start."""
    d = json.loads(CS.LIST.read_text(encoding="utf-8"))
    assert [p for p in d["packages"] if not p.endswith(".libs")] == ["mujoco", "numpy", "scipy"] and "concurrent.futures.process" in d["preload"] and "xml.etree.ElementTree" in d["preload"]
    f = tmp_path / "small.py"
    f.write_text("import sys\ndef prepare():\n    return {'loaded': lambda: {'loaded': True, 'have': [n for n in %r if n not in sys.modules]}}\n" % d["preload"])
    p = G.Program("small", G.pinned([f.name], tmp_path), ("",), G.package_folders("numpy", "scipy"), tuple(d["preload"]), disk=True)
    assert G.call("loaded", [], p, G.Limits(60, 500)).reply == {"loaded": True, "have": []}


CHECKOUT = Path("/mnt/c/dev/Rubiknetic")


@TC.pytestmark
@pytest.mark.skipif(not (CHECKOUT / f"{CS.MODEL}.xml").is_file(), reason="the robot model is not on this machine")
def test_all_files_of_the_real_list_lie_in_the_guard_as_they_are_here(tmp_path):
    """The real program with its real files, but another start: it only compares them by their hash. MuJoCo is not handed in."""
    import dataclasses
    d = json.loads(CS.LIST.read_text(encoding="utf-8"))
    real = CS.program(d, CHECKOUT)
    f = tmp_path / "compare.py"
    f.write_text("import hashlib\nfrom pathlib import Path\ndef prepare():\n    seen = {n: hashlib.sha256(Path('/program/' + n).read_bytes().replace(b'\\r\\n', b'\\n')).hexdigest() for n in %r}\n"
                 "    return {'loaded': lambda: {'loaded': True, 'seen': seen}}\n" % sorted(real.files))
    p = dataclasses.replace(real, module="compare", files={**real.files, **G.pinned([f.name], tmp_path)}, program_path=("",), packages=())
    r = G.call("loaded", [], dataclasses.replace(p, preload=()), G.Limits(60, 500)).reply["seen"]
    assert r == {n: h for n, (_, h) in real.files.items()} and len(r) == 83
    assert real.module == "g6_compile_inside" and real.disk and all(Path(x).is_dir() for x in real.packages)


# ---- the clock (second look 65d31f8a, S1), the timer, the number of the thread -----------------------------------------------------------------------------------------------
ASKS = '''
NOW, TOLD = ctypes.create_string_buffer(16), []
libc.__errno_location.restype = ctypes.POINTER(ctypes.c_int)
ERR, CLOCK, CALL = libc.__errno_location, libc.clock_gettime, libc.syscall
def clock():
    """As the C++ library asks: [0, seconds] or [-1, reason]"""
    r = CLOCK(1, NOW)
    return [r, int.from_bytes(NOW.raw[:8], "little") if r == 0 else ERR()[0]]
def thread():
    r = CALL(186)
    return [r, ERR()[0] if r < 0 else 0]
'''


@TC.pytestmark
def test_the_clock_answers_while_loading_and_is_refused_from_ready_on(tmp_path):
    import time
    before = int(time.clock_gettime(time.CLOCK_MONOTONIC))
    r = TC.small(tmp_path, ASKS + "import time\nEARLY = [clock(), time.time(), time.monotonic()]", "[clock(), time.time()]")
    (code, seconds), *python = r["early"]
    assert code == 0 and before <= seconds <= before + 60 and python == [0.0, 0.0]                      # a real time, for C code only: Python's own clocks stand still in both phases
    assert r["late"] == [[-1, 1], 0.0]                                       # 1: not permitted
    r = TC.small(tmp_path, ASKS + "EARLY = clock()[0]", "clock()", without=("checks",))                  # the kernel says it, not a check in words
    assert r["early"] == 0 and r["late"] == [-1, 1]


@TC.pytestmark
def test_the_number_of_the_thread_is_refused_without_a_signal_for_programs_with_files_only(tmp_path):
    """MuJoCo's C++ library asks for it at the first use of a static variable (read in the machine code: ``__cxa_guard_acquire``). It gets no answer and does not need one; the call is not carried out."""
    r = TC.small(tmp_path, ASKS + "EARLY = thread()", "thread()")
    assert r["early"] == [-1, 1] == r["late"]


@TC.pytestmark
def test_programs_without_files_are_as_they_were(tmp_path):
    f = tmp_path / "v.py"

    def ask(body):
        f.write_text(TC.SMALL % (ASKS + body, "None") + "\ndef prepare():\n    return {'loaded': lambda: {'loaded': True, 'early': EARLY, 'late': clock()}}\n")
        return G.call("loaded", [], G.Program("v", G.pinned([f.name], tmp_path)), G.Limits(20, 300)).reply
    r = ask("EARLY = clock()")
    assert r["early"] == [-1, 1] == r["late"]
    with pytest.raises(G.GuardFailed, match=r"SIGSYS.*call 186 \(gettid\)"):
        ask("EARLY = thread()")


@TC.pytestmark
def test_a_program_that_ends_itself_is_reported_so_that_nobody_takes_it_for_a_forbidden_call(tmp_path):
    words = "libc++abi: terminating: clock_gettime(CLOCK_MONOTONIC) failed"
    with pytest.raises(G.GuardFailed, match="a program that ends itself, for example with abort") as e:
        TC.small(tmp_path, f"W(2, {(words + chr(10)).encode()!r}, {len(words) + 1})\nlibc.abort()")
    assert e.value.kind == "barrier" and e.value.said == words and "clock" not in str(e.value)           # its words stand apart: the text goes into records, and such words can name a private file
    with pytest.raises(G.GuardFailed) as e:
        TC.small(tmp_path, "libc.socket(2, 1, 0)")
    assert "ends itself" not in str(e.value) and e.value.said == ""


def test_the_timer_that_asks_the_clock_is_replaced(monkeypatch):
    mj = made_up_mujoco()
    monkeypatch.setitem(sys.modules, "mujoco", mj)
    I.no_timer()
    assert mj.timer() == 0.0 and mj.timer is not None                        # None would bring MuJoCo's own timer back
    import inspect
    order = [w for w in ("G._cb()", "one_thread()", "no_timer()", "import rubiknetic.cube_solve.facelets", "G.prepare_inside()") if w in inspect.getsource(I.prepare)]
    text = inspect.getsource(I.prepare)
    assert len(order) == 5 and [text.index(w) for w in order] == sorted(text.index(w) for w in order)     # before the first model is built


# ---- what is wanted only when a plan arrives -------------------------------------------------------------------------------------------------------------------------------
def test_the_list_holds_all_programs_of_the_whole_way():
    d = json.loads(CS.LIST.read_text(encoding="utf-8"))
    assert set(TC.FILES) <= set(d["files"]) and set(CS.LATE) <= set(d["files"])


@TC.pytestmark
@pytest.mark.skipif(not (CHECKOUT / f"{CS.MODEL}.xml").is_file(), reason="the robot model is not on this machine")
def test_a_planning_result_can_be_read_after_ready_with_the_real_files(tmp_path):
    """The first thing that happens to a plan inside. No planner, no compiler, no MuJoCo. The planning result is made from a stored plan of round 3."""
    import dataclasses
    import g6_camera_run as CR
    import g6_compile as GC
    from rubiknetic.cube_logic import SOLVED, invert, parse
    from rubiknetic.cube_solve.facelets import cubie_to_facelets
    s = json.loads((REPO / "experiments/D28_g4_planner/results/compiled/pilot_r3/seq_528164.json").read_text())
    sol = s["meta"]["moves"]
    raw = CR.canon({"schema": "g6-start-plan-v1", "reading_sha256": "a" * 64, "result": {
        "schema": "d61-g6-plan-from-reading-v1", "g6_reading_sha256": "a" * 64, "logged_reading_sha256": "b" * 64, "action": "PLAN", "reason": "planned_from_reading", "used": "view1",
        "read_state": "".join(cubie_to_facelets(SOLVED.apply_all(invert(parse(sol))))), "compiled": "NOT_COMPILED", "files": {},
        "plan": {"start_grasp": GC.START_GRASP, "already_done": None, "cost": s["plan_cost"], "steps": s["steps"], "unrun_edges": s["unrun_edges"], "turns": sol.split(), "edge_set": GC.EDGE_SET,
                 "counts": GC._plan_counts(s["steps"]), "hold": "c1"},
        "solver": {"status": "SOLVED", "solution": sol, "length": len(sol.split()), "steps": 5, "short_steps": 5, "long_steps": 0, "short_limit_reached": False, "direction": None, "short_limit": 1, "long_limit": 1}}})
    f = tmp_path / "only_read.py"
    f.write_text("import g6_compile as G\nimport rubiknetic.cube_solve.facelets\ndef prepare():\n    return {'compile_plan': lambda raw: {'meta': {'moves': G.read_reading_plan(raw)['solution']}, 'ops': [], 'fail': None}}\n")
    real = CS.program(json.loads(CS.LIST.read_text(encoding="utf-8")), CHECKOUT)

    def ask(files):
        p = dataclasses.replace(real, module="only_read", files={**files, **G.pinned([f.name], tmp_path)}, program_path=("", *real.program_path), packages=G.package_folders("numpy"))
        return G.call("compile_plan", [raw], p, G.Limits(60, 500)).reply["meta"]["moves"]
    assert ask(real.files) == sol
    with pytest.raises(G.GuardFailed, match="cube_solve"):                    # as the list was before
        ask({n: v for n, v in real.files.items() if n not in CS.LATE})


# ---- the result of the one try ------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.fixture
def start(tmp_path, monkeypatch, capsys):
    """``--start`` with everything real but the process: ``GU.call`` is replaced, so nothing is started."""
    mesh = made_up_model(tmp_path)
    d = {"files": {}, "private": [{"name": f"private_{i:02d}", "sha256": G.sha256(f), "kb": 0} for i, f in enumerate(CS.model_files(tmp_path), 1)], "mujoco": "4.0.1", "program_path": [], "packages": [], "preload": [],
         "load_outside": {"answer": {"loaded": True, "stand_m": [0.25], "posture_m": {"arm_arm": -0.5}}}}
    (tmp_path / "list.json").write_text(json.dumps(d))
    monkeypatch.setattr(CS, "busy", lambda: None)
    monkeypatch.setattr(CS, "reach_problems", lambda d: [])                  # asked in test_d49_compiler_reach.py
    monkeypatch.setattr(CS, "rehearse", lambda d, files: ([], {"programs": [], "meshes": 1}))

    def go(answer, out="result.json"):
        def call(part, inputs, p, limits):
            assert (part, inputs, limits) == ("loaded", [], CS.LIMITS)
            if isinstance(answer, Exception):
                raise answer
            return G.Answer(answer, 21.3, 700.0)
        monkeypatch.setattr(CS.GU, "call", call)
        capsys.readouterr()
        rc = CS.main(["--model", str(tmp_path), "--list", str(tmp_path / "list.json"), "--start", "--result", str(tmp_path / out)])
        return rc, capsys.readouterr().out
    return tmp_path, mesh, d["load_outside"]["answer"], go


def test_the_result_is_kept_and_its_code_says_which_of_three_it_is(start):
    d, _, answer, go = start
    rc, out = go(answer)
    r = json.loads((d / "result.json").read_text())
    assert rc == 0 == r["exit_code"] and r["largest_difference"] == 0 and r["answer"] == answer and (d / "result.json").read_text() in out
    assert go(answer)[0] == CS.REFUSED                                       # never written over, and then nothing is started
    rc, _ = go({**answer, "stand_m": [0.25 + 1e-12]}, "two.json")
    r = json.loads((d / "two.json").read_text())
    assert rc == CS.OTHER_NUMBERS == 23 and r["result"].startswith("LOADED, but other numbers") and 0 < r["largest_difference"] < 1e-11
    assert go({"loaded": True}, "three.json")[0] == CS.OTHER_NUMBERS and json.loads((d / "three.json").read_text())["largest_difference"] is None


def test_an_error_does_not_carry_private_names_into_the_result(start):
    d, mesh, _, go = start
    text = f"loading: ValueError: Error opening file '/program/third_party_cad/robot/{mesh.name}': mesh 'a' and {CS.MODEL}.xml, third_party_cad/robot/other.obj, {mesh}"
    rc, out = go(G.GuardFailed("program", text, f"MuJoCo: cannot read {mesh.name}\n/home/somebody/x and {mesh.stem}"))
    kept = (d / "result.json").read_text()
    assert rc == CS.NOT_LOADED == 21 and json.loads(kept)["result"] == "DID NOT LOAD" and json.loads(kept)["error_output"][0].startswith("MuJoCo: cannot read private_0")
    for t in (kept, out):
        assert not CS.re.search(r"mesh\.stl|1305|other\.obj|third_party|/home|somebody", t) and str(d) not in t and "private_0" in t and "ValueError: Error opening file" in t


def test_the_gap_check_asks_for_every_geometry_program_of_the_list():
    import gap_check as GAP
    d = json.loads(CS.LIST.read_text(encoding="utf-8"))
    folders = ("D17_", "D18_", "D22_", "D26_", "D28_", "D33_", "P2_")
    want = {f for f in d["files"] if f.endswith(".py") and (f.startswith(tuple(f"experiments/{x}" for x in folders)) or f.endswith("cube_physics/m1_model.py"))} - {"experiments/D28_g4_planner/compile_batch.py"}
    assert set(GAP.MUST) == want and len(want) == 14                         # compile_batch.py: the gap check has no use for it
