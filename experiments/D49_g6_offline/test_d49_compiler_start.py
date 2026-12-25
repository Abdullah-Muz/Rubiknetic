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
    I.one_thread()                                                            # a stand-in without MuJoCo: nothing to do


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
    assert files["third_party_cad/robot/mesh.stl"] == (str(mesh), G.sha256(mesh)) and files[CS.GENERATOR][0] == str(CS.INSTEAD)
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
    assert r == {n: h for n, (_, h) in real.files.items()} and len(r) == 79
    assert real.module == "g6_compile_inside" and real.disk and all(Path(x).is_dir() for x in real.packages)
