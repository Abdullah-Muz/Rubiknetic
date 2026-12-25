"""The compiler's guarded process, stage 1 (G6_COMPILER_GUARD_2026-12-24.md): a STAND-IN for the compiler, the real planner, no MuJoCo, no plan compiled. Every process ends by itself or with its caller;
what happens to a caller that dies is tried on a throw-away caller only."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_compile as GC  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_guard as G  # noqa: E402
import test_d49_reading_compile as RC  # noqa: E402
from test_d49_reading_compile import cb  # noqa: E402,F401

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LIMITS = G.Limits(60, 500)
pytestmark = pytest.mark.skipif(bool(G.barriers_missing()), reason="this machine does not give the barriers")

# In the place of D28's compile.py. It opens a file late, as the real one does with the stand's scene, and one file with the C library, as MuJoCo does with the model.
COMPILER = '''
import ctypes, types
from pathlib import Path
import numpy as np
import planner as PL
HERE = Path(__file__).resolve().parent
libc = ctypes.CDLL(None)


def c_read(path):
    fd = libc.open(str(path).encode(), 0)
    b = ctypes.create_string_buffer(64)
    n = libc.read(fd, b, 64)
    libc.close(fd)
    return b.raw[:max(n, 0)].decode() if fd >= 0 else None


class Compiler:
    def __init__(self, *a, **k):
        self.sol, self.scene = {"A": {"q": [0.0] * 7}}, None
        self.model = c_read(HERE / "model.txt")
        assert self.model == "robot model", self.model

    def carry_stand_clear(self, waypoints):
        if self.scene is None:
            self.scene = c_read(HERE / "stand.txt")
        return self.scene

    def compile(self, steps):
        assert self.carry_stand_clear([]) == "stand"
        %s
        ops = []
        for s in steps:
            e = s["edge"]
            k = "turn" if s["kind"] == "turn" else "carry" if s["kind"] == "reorient" else "b_receive" if e[1] == "A" else "a_receive"
            ops.append({"op": k, **({"move": s["move"]} if k == "turn" else {}), "nomA": {"kind": "fk", "q": [0.0] * 7}, "plan": {"chosen": {"model": self.model}}})
        return {"ops": ops, "fail": None, "search": {"expansions": len(steps), "dead_ends": 0}, "carry_stand_gate_mm": 10.0}
'''
FILES = ("experiments/D49_g6_offline/g6_compile.py", "experiments/D49_g6_offline/g6_compile_inside.py", "experiments/D49_g6_offline/d49_readonly.py", "experiments/D28_g4_planner/compile_batch.py",
         "experiments/D28_g4_planner/planner.py", "experiments/D22_face_reach/graph.py", "experiments/D22_face_reach/results/reach.json", "experiments/D22_face_reach/results/graph.json",
         "experiments/D28_g4_planner/results/coverage_coax_L6.json", "src/rubiknetic/__init__.py", "src/rubiknetic/cube_solve/__init__.py", "src/rubiknetic/cube_solve/facelets.py", "src/rubiknetic/cube_solve/solver.py",
         *(f"src/rubiknetic/cube_logic/{f}.py" for f in ("__init__", "convert", "cubie", "geometric", "notation", "observe", "transitions")))
SWITCHED_ON = "import g6_compile as G\nG.READING_COMPILE_ENABLED = True\nfrom g6_compile_inside import prepare\n"


def program(d: Path, inside: str = "pass", module: str = SWITCHED_ON, preload=("multiprocessing",)) -> G.Program:
    """Everything as it would be with the real compiler, but for compile.py and its two files."""
    own = {"experiments/D28_g4_planner/compile.py": COMPILER % inside, "experiments/D28_g4_planner/model.txt": "robot model", "experiments/D28_g4_planner/stand.txt": "stand", "start.py": module}
    for n, (name, text) in enumerate(own.items()):
        (d / f"own_{n}").write_text(text)
    files = {**G.pinned(FILES, REPO), **{name: (str(d / f"own_{n}"), G.sha256(d / f"own_{n}")) for n, name in enumerate(own)},
             "src/rubiknetic/cube_logic/scramble.py": (str(HERE / "g6_guard_no_generator.py"), G.sha256(HERE / "g6_guard_no_generator.py"))}
    return G.Program("start", files, ("", "src", "experiments/D49_g6_offline", "experiments/D28_g4_planner", "experiments/D22_face_reach"), G.package_folders("numpy"), preload, disk=True)


# ---- the whole way ------------------------------------------------------------------------------------------------------------------------------------------
def test_a_planning_result_is_compiled_inside_as_outside(cb, tmp_path):  # noqa: F811
    """The real planner plans again inside; only the compiler is a stand-in. The gate that reads other plans runs outside, on what came out."""
    for turns in (1, 10, 20):
        raw = CR.canon(RC.result(cb, turns))
        a = G.call("compile_plan", [raw], program(tmp_path), LIMITS)
        d = json.loads(raw)["result"]
        r = GC.checked_outside(json.loads(json.dumps(a.reply)), raw)
        assert r["fail"] is None and r["meta"]["moves"] == d["solver"]["solution"] and [o["move"] for o in r["ops"] if o["op"] == "turn"] == d["plan"]["turns"] and len(r["ops"]) == len(d["plan"]["steps"])
        assert r["g6"]["plan_result_sha256"] == CR.sha(raw) and r["ops"][0]["plan"]["chosen"]["model"] == "robot model" and a.peak_mb < 300
        assert G.call("compile_plan", [raw], program(tmp_path), LIMITS).reply == a.reply                     # the same bytes give the same plan


def test_the_switch_holds_inside_too_and_a_wrong_result_is_refused(cb, tmp_path):  # noqa: F811
    raw = CR.canon(RC.result(cb, 2))
    with pytest.raises(G.GuardFailed, match="switched off") as e:
        G.call("compile_plan", [raw], program(tmp_path, module="from g6_compile_inside import prepare\n"), LIMITS)
    assert e.value.kind == "program" and GC.READING_COMPILE_ENABLED is True                                   # (the fixture's own switch; the program file's is False)
    bad = json.loads(raw)
    bad["result"]["plan"]["steps"].pop()
    with pytest.raises(G.GuardFailed, match="ReadingPlanRefused"):
        G.call("compile_plan", [CR.canon(bad)], program(tmp_path), LIMITS)
    assert G.call("loaded", [], program(tmp_path), LIMITS).reply == {"loaded": True, "stand_m": []}                         # can it be loaded? Asked without a plan


def test_nothing_that_names_the_solve_goes_in(cb, tmp_path):  # noqa: F811
    d = RC.result(cb, 2)
    assert G.input_problems("compile_plan", [CR.canon(d)]) == []
    for name in ("scramble", "seed", "draw_seed", "tid", "trial", "cubie", "run_folder"):
        assert G.input_problems("compile_plan", [CR.canon({**d, name: 1})]), name
    assert G.input_problems("compile_plan", [CR.canon({**d, "x": "/home/x/run"})]) and G.input_problems("compile_plan", ["text"]) and G.input_problems("compile_plan", [b"{"])
    assert G.input_problems("plan_from_reading", [b'{"solution":"R"}'])                                      # for the planner a solution is still a forbidden word


def test_the_gate_with_other_plans_is_not_inside():
    """FACT: why it runs outside. It reads the plans of D10 and PR2 and asks for the generator of scrambles."""
    import inspect
    src = inspect.getsource(GC.compile_inside) + inspect.getsource(GC.prepare_inside)
    assert "gate_compiled" not in src and "reference_qA0" not in src and "GD." not in src and "gate_compiled" in inspect.getsource(GC.checked_outside)
    assert not any("compiled/" in f or "scramble" in f for f in FILES)


# ---- files: only while loading, only the listed ones ----------------------------------------------------------------------------------------------------------------
SMALL = '''
import ctypes, os
libc = ctypes.CDLL(None)
O, R, W = libc.open, libc.read, libc.write
def c_open(p, flags=0):
    return O(p.encode(), flags, 0o600)
def look(p):
    fd = c_open(p)
    b = ctypes.create_string_buffer(100)
    n = R(fd, b, 100) if fd >= 0 else -1
    return b.raw[:n].decode("latin1") if n >= 0 else None
EARLY = None
%s
def prepare():
    return {"compile_plan": lambda raw: {"meta": {"moves": ""}, "ops": [], "fail": None, "early": EARLY, "late": late()}}
def late():
    return %s
'''


def small(d, early="", late="None", disk=True, without=(), limits=G.Limits(20, 300)):
    f = d / "small.py"
    f.write_text(SMALL % (early, late))
    (d / "data.txt").write_text("pinned")
    return G.call("compile_plan", [b"{}"], G.Program("small", G.pinned(["small.py", "data.txt"], d), disk=disk), limits, _without=without).reply


def test_a_pinned_file_can_be_read_by_c_code_while_loading_and_never_afterwards(tmp_path):
    assert small(tmp_path, "EARLY = look('/program/data.txt')")["early"] == "pinned"
    for path in ("/program/data.txt", "/etc/passwd"):
        with pytest.raises(G.GuardFailed, match="SIGSYS"):
            small(tmp_path, late=f"look({path!r})")


def test_nothing_else_is_there_while_loading(tmp_path):
    secret = tmp_path / "MANIFEST.json"
    secret.write_text("R U2 F-secret")
    for path in (str(secret), "/etc/passwd", "/proc/self/environ", f"/proc/{os.getpid()}/cmdline", str(REPO / "src"), "/home", "/mnt/c", "/dev/shm"):
        assert small(tmp_path, f"EARLY = look({path!r})")["early"] is None, path
    there = small(tmp_path, "EARLY = [n for n in ('dev', 'etc', 'home', 'lib', 'mnt', 'proc', 'program', 'root', 'site', 'sys', 'tmp', 'usr', 'var', 'work') if c_open('/' + n) >= 0]")["early"]
    assert there == ["lib", "program", "usr", "work"]                                                        # no package was asked for, so no site


@pytest.mark.parametrize("what", ["write", "create", "truncate", "append", "remove", "network", "another program", "fork", "signal", "clock", "chance", "executable memory", "prctl"])
def test_everything_else_ends_it_while_loading_too(tmp_path, what):
    body = {"write": "c_open('/program/data.txt', 1)", "create": "c_open('/work/x', 0o102)", "truncate": "c_open('/program/data.txt', 0o1000)", "append": "c_open('/program/data.txt', 0o2000)", "remove": "libc.unlink(b'/program/data.txt')",
            "network": "libc.socket(2, 1, 0)", "another program": "libc.execv(b'/usr/bin/true', None)", "fork": "libc.fork()", "signal": "libc.kill(1, 0)", "clock": "libc.syscall(159, 0)",
            "chance": "libc.syscall(318, ctypes.create_string_buffer(8), 8, 0)", "executable memory": "libc.syscall(9, 0, 4096, 7, 0x22, -1, 0)", "prctl": "libc.prctl(26, 1, 0, 0, 0)"}[what]
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        small(tmp_path, f"EARLY = {body}")


def test_the_same_program_without_the_word_disk_gets_no_files(tmp_path):
    with pytest.raises(G.GuardFailed) as e:
        small(tmp_path, "EARLY = look('/program/data.txt')", disk=False)
    assert e.value.kind == "not_available" and "not connected" in str(e.value)                              # and the compiler has no other way in
    f = tmp_path / "v.py"
    f.write_text(SMALL % ("EARLY = look('/program/data.txt')", "None") + "\ndef prepare():\n    return {'loaded': lambda: {'loaded': True}}\n")
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        G.call("loaded", [], G.Program("v", G.pinned(["v.py"], tmp_path)), G.Limits(20, 300))


def test_without_the_second_filter_no_input_is_sent(tmp_path):
    """The caller counts the filters from outside. Here the program says "ready" itself, before its files are closed."""
    with pytest.raises(G.GuardFailed, match="the filter that closes the files is not on") as e:
        small(tmp_path, "W(1, b'\\0ready\\0\\0', 8)\nwhile True: pass")
    assert e.value.kind == "barrier"


def test_limits_hold_in_both_phases(tmp_path):
    for k in ({"early": "while True: pass"}, {"late": "[0 for _ in iter(int, 1)]"}):
        with pytest.raises(G.GuardFailed) as e:
            small(tmp_path, **k, limits=G.Limits(2, 300))
        assert e.value.kind in ("time", "memory")
    with pytest.raises(G.GuardFailed, match="more than 150 MB|SIGSYS"):
        small(tmp_path, late="len([bytearray(8 << 20) for _ in range(100)])", limits=G.Limits(20, 150))


def test_a_changed_file_is_not_copied_in(tmp_path):
    p = program(tmp_path)
    (tmp_path / "own_1").write_text("another model")
    with pytest.raises(G.GuardFailed, match="model.txt is not the pinned one"):
        G.call("loaded", [], p, LIMITS)


# ---- no process without an owner (P-229) ----------------------------------------------------------------------------------------------------------------------------
CALLER = '''
import os, sys
from pathlib import Path
import g6_guard as G
f = Path(sys.argv[1])
print("begun", flush=True)
G.call("compile_plan", [b"{}"], G.Program(f.stem, G.pinned([f.name], f.parent), disk=True), G.Limits(60, 400))
'''
BUSY = {"while it loads": ("while True: pass", "None"), "while it compiles": ("", "[0 for _ in iter(int, 1) if False]"), "while it hands over a large plan": ("", "'x' * 12_000_000")}


def children(pid: int) -> list[int]:
    return [int(x) for x in Path(f"/proc/{pid}/task/{pid}/children").read_text().split()]


def alive(pid: int) -> bool:
    try:
        return "State:\tZ" not in Path(f"/proc/{pid}/status").read_text()
    except OSError:
        return False


@pytest.mark.parametrize("halted", [False, True], ids=["killed", "halted by a memory pause, then killed"])
@pytest.mark.parametrize("when", BUSY)
def test_a_compiler_never_outlives_its_caller(tmp_path, when, halted):
    """Case (f) of P-229 was a helper that hung for good: its caller was dead, nobody took its result, and it kept the output open. Here the caller dies at the worst moments; within two seconds nothing is
    left and the output is closed."""
    f = tmp_path / "small.py"
    f.write_text(SMALL % BUSY[when])
    p = subprocess.Popen([sys.executable, "-B", "-c", CALLER, str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=HERE, env={**os.environ, "OMP_NUM_THREADS": "1"})
    try:
        assert p.stdout.readline() == b"begun\n"
        end = time.monotonic() + 10
        while not children(p.pid):
            assert time.monotonic() < end and p.poll() is None
            time.sleep(0.005)
        (child,) = children(p.pid)
        time.sleep(0.0 if when.endswith("large plan") and not halted else 1.0)
        if halted:
            p.send_signal(signal.SIGSTOP)
            time.sleep(0.5)
        if not when.endswith("large plan") or halted:
            assert alive(child) or when.endswith("large plan")
        p.kill()
        out, _ = p.communicate(timeout=5)                                    # comes back only when nobody holds the output any more
        end = time.monotonic() + 2
        while alive(child):
            assert time.monotonic() < end, "the compiler's process has outlived its caller"
            time.sleep(0.02)
    finally:
        if p.poll() is None:
            p.kill()
        for c in [child] if "child" in locals() and alive(child) else []:
            os.kill(c, signal.SIGKILL)


# ---- nothing is connected ---------------------------------------------------------------------------------------------------------------------------------------------
def test_nothing_is_connected():
    assert any(m.startswith("compile_plan") for m in G5.missing()) and any("built, not connected" in m for m in G5.missing()) and len(G5.missing()) == 6
    assert "experiments/D49_g6_offline/g6_compile_inside.py" in GO.solve_files()
    assert "READING_COMPILE_ENABLED = False" in (HERE / "g6_compile.py").read_text(encoding="utf-8")
    with pytest.raises(G.GuardFailed, match="not connected"):
        G.call("compile_plan", [b"{}"], None, LIMITS)
