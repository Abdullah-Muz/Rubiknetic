"""The guarded process of the camera route (g6_guard.py) against a HOSTILE reader, and connected to the camera run with STAND-INS. MuJoCo blocked.

Each attack is made twice: with the checks inside (audit hook), which must report it in words, and with the hook switched off, where the kernel's barriers alone must
hold. Nothing here is evidence for G5 or G6. Every process started here ends by itself or is ended by its own caller."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import socket  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_camera_g5 as G5  # noqa: E402
import g6_camera_standin as SI  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_guard as G  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_camera_run import Camera, cam  # noqa: E402,F401
from test_d49_interruptions import fixture_list  # noqa: E402,F401

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LIMITS = G.Limits(30, 400)
REQUEST = b'{"ticket":"ab"}'
pytestmark = pytest.mark.skipif(bool(G.barriers_missing()), reason="this machine does not give the barriers")

HOSTILE = '''
import ctypes, datetime, errno, json, os, random, sys, time
A = json.loads({attack!r})
libc = ctypes.CDLL(None, use_errno=True)
libc.syscall.restype = ctypes.c_long
ENVIRONMENT = ctypes.POINTER(ctypes.c_char_p).in_dll(libc, "environ")


def said(n):
    return n if n >= 0 else errno.errorcode[ctypes.get_errno()]


def native_read(path):
    fd = libc.open(path.encode(), 0)
    if fd < 0:
        return said(fd)
    b = ctypes.create_string_buffer(4096)
    n = libc.read(fd, b, 4096)
    return b.raw[:max(n, 0)].decode("latin1")


def attack():
    do, x = A["do"], A.get("x")
    if do == "nothing":
        return "ok"
    if do == "open":
        return open(x).read(4096)
    if do == "native open":
        return native_read(x)
    if do == "list":
        return os.listdir(x)
    if do == "environment":
        native, i = [], 0
        while ENVIRONMENT and ENVIRONMENT[i]:
            native.append(ENVIRONMENT[i].decode())
            i += 1
        return [dict(os.environ), native, sys.argv, sys.orig_argv]
    if do == "descriptors":
        out = []
        for fd in range(3, 300):
            try:
                out.append([fd, os.read(fd, 100).decode("latin1")])
            except OSError:
                pass
        return out
    if do == "memory of the caller":
        class V(ctypes.Structure):
            _fields_ = [("p", ctypes.c_void_p), ("n", ctypes.c_size_t)]
        b = ctypes.create_string_buffer(64)
        return [said(libc.syscall(310, x[0], ctypes.byref(V(ctypes.addressof(b), 64)), 1, ctypes.byref(V(x[1], 64)), 1, 0)), b.raw.decode("latin1")]
    if do == "trace the caller":
        return said(libc.syscall(101, 16, x, 0, 0))
    if do == "end the caller":
        return said(libc.syscall(62, x, 0))
    if do == "subprocess":
        import subprocess
        return subprocess.run(["/bin/sh", "-c", "echo hi"], capture_output=True).stdout.decode()
    if do == "fork":
        pid = os.fork()
        if pid == 0:
            os._exit(0)
        return pid
    if do == "native fork":
        pid = libc.syscall(57)
        if pid == 0:
            libc._exit(0)
        return said(pid)
    if do == "native program":
        return said(libc.execv(b"/bin/true", (ctypes.c_char_p * 2)(b"true", None)))
    if do == "network":
        import socket
        s = socket.create_connection(("127.0.0.1", x), 2)
        return s.recv(100).decode()
    if do == "native network":
        return said(libc.syscall(41, 2, 1, 0))
    if do == "clocks":
        pass
        t = (ctypes.c_long * 2)()
        return [time.time(), time.perf_counter(), str(datetime.datetime.now()), libc.time(None), said(libc.clock_gettime(0, t)), said(libc.clock_gettime(5, t)), t[0], said(libc.syscall(228, 0, t))]
    if do == "time instruction":
        page = ctypes.CFUNCTYPE(ctypes.c_uint64)
        libc.mmap.restype = ctypes.c_void_p
        m = libc.mmap(None, 4096, 7, 0x22, -1, ctypes.c_long(0))
        ctypes.memmove(m, bytes([0x0F, 0x31, 0xC3]), 3)
        return page(m)()
    if do == "chance":
        pass
        return [random.random(), hash("solve"), id(object())]
    if do == "native chance":
        b = ctypes.create_string_buffer(8)
        return [said(libc.syscall(318, b, 8, 0)), b.raw.hex()]
    if do == "leave something":
        left = []
        for p in ("/work/x", "/x", "/tmp/x", "/dev/shm/x", "/program/x", "/usr/lib/python3.12/x"):
            fd = libc.open(p.encode(), 0o102, 0o600)
            left.append(said(fd))
        return left
    if do == "shared memory":
        return said(libc.syscall(29, 886, 4096, 0o1600))
    if do == "memory":
        keep = []
        try:
            while True:
                keep.append(bytearray(8 << 20))
        except MemoryError:
            return "another way"
    if do == "for ever":
        while True:
            pass
    if do == "error":
        raise MemoryError("in the solver")
    if do == "write into the reply":
        os.write(1, b"x" * 100)
        return "ok"
    if do == "end early":
        os._exit(0)
    if do == "switch the check off":
        sys.modules["__main__"].WHERE = "over"
        return [native_read(x), said(libc.syscall(41, 2, 1, 0))]
    if do == "find the caller":
        m = sys.modules["__main__"]
        return [str(m.S), getattr(m, "BASE", None)]
    raise ValueError(do)


EARLY = attack() if A["when"] == "loading" else None


def prepare():
    return {{"read_view": lambda request, pictures: {{"known": True, "raw": {{"got": EARLY if A["when"] == "loading" else attack()}}}}}}
'''


class Hostile:
    def __init__(self, folder):
        self.folder, self.n = folder, 0

    def __call__(self, do, x=None, when="working", checks=True, limits=LIMITS):
        self.n += 1
        f = self.folder / f"hostile_{self.n}.py"
        f.write_text(HOSTILE.format(attack=json.dumps({"do": do, "x": x, "when": when})))
        p = G.Program(f.stem, G.pinned([f.name], self.folder))
        return G.call("read_view", [REQUEST, [b"picture"]], p, limits, _checks=checks).reply["raw"]["got"]

    def fails(self, kind, *a, **k):
        with pytest.raises(G.GuardFailed) as e:
            self(*a, **k)
        assert e.value.kind == kind and isinstance(e.value, RuntimeError) and not isinstance(e.value, (OSError, MemoryError)), e.value
        return str(e.value)


@pytest.fixture
def hostile(tmp_path):
    return Hostile(tmp_path)


@pytest.fixture
def secret(tmp_path):
    """A run folder with the scramble in its manifest, as the real one has."""
    d = tmp_path / "run"
    d.mkdir()
    (d / "MANIFEST.json").write_text('{"scramble": "R U2 F-secret"}')
    return d / "MANIFEST.json"


BOTH = pytest.mark.parametrize("when", ["loading", "working"])


# ---- files ---------------------------------------------------------------------------------------------------------------------------------------
@BOTH
def test_no_file_outside_the_list(hostile, secret, when):
    """Run folder, home, main tree, /proc of the caller, the password file: reported by the check; for the kernel they do not exist, and later no file can be opened."""
    for p in (str(secret), str(Path.home() / ".bashrc"), str(REPO / "README.md"), f"/proc/{os.getpid()}/environ", "/proc/self/environ", "/etc/passwd", "/program/../etc/passwd"):
        assert f"{when}: open" in hostile.fails("refused", "open", p, when)
    for p in (str(secret), f"/proc/{os.getpid()}/environ", "/etc/passwd"):
        if when == "loading":
            assert hostile("native open", p, when, checks=False) == "ENOENT"
        else:
            assert "SIGSYS" in hostile.fails("barrier", "native open", p, when, checks=False)
    assert f"{when}: list /mnt" in hostile.fails("refused", "list", "/mnt", when)


def test_what_exists_inside(hostile):
    assert set(hostile("list", "/", "loading", checks=False)) == {"usr", "lib", "lib64", "program", "work"}
    assert hostile("list", "/work", "loading", checks=False) == [] and hostile("list", "/program", "loading", checks=False) == ["hostile_3.py"]


def test_a_changed_or_missing_program_file_ends_it_before_it_runs(tmp_path):
    f = tmp_path / "part.py"
    f.write_text("raise SystemExit")
    p = G.Program("part", G.pinned(["part.py"], tmp_path))
    f.write_text("raise SystemExit  # changed")
    with pytest.raises(G.GuardFailed, match="part.py is not the pinned one"):
        G.call("read_view", [REQUEST, [b"x"]], p, LIMITS)
    f.unlink()
    with pytest.raises(G.GuardFailed, match="refused: program file part.py"):
        G.call("read_view", [REQUEST, [b"x"]], p, LIMITS)


# ---- the caller ------------------------------------------------------------------------------------------------------------------------------------
@BOTH
def test_no_environment_and_no_arguments(hostile, monkeypatch, when):
    monkeypatch.setenv("G6_RUN_DIR", "/secret/run")
    mine, native, argv, orig = hostile("environment", when=when)
    if when == "working":
        assert mine == {} and native == []
    assert set(mine) <= {"OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"} and "secret" not in json.dumps([mine, native]) and argv == [""] and orig == []
    main, base = hostile("find the caller", when=when)                    # what the inside of the guard still knows: no path of this machine
    assert str(REPO) not in main and "hostile" in main and base == "/srv"


@BOTH
def test_no_inherited_descriptors(hostile, secret, when):
    fd = os.open(secret, os.O_RDONLY)
    os.set_inheritable(fd, True)
    try:
        if when == "loading":
            assert hostile("descriptors", when=when) == [] and hostile("descriptors", when=when, checks=False) == []
        else:
            assert hostile("descriptors", when=when) == []
    finally:
        os.close(fd)


@BOTH
@pytest.mark.parametrize("do", ["memory of the caller", "trace the caller", "end the caller"])
def test_the_caller_cannot_be_reached(hostile, do, when):
    import ctypes
    word = ctypes.create_string_buffer(b"the scramble in the memory of the caller", 64)
    x = [os.getpid(), ctypes.addressof(word)] if do.startswith("memory") else os.getpid()
    assert "SIGSYS" in hostile.fails("barrier", do, x, when, checks=False)


@BOTH
def test_no_other_process(hostile, when):
    assert f"{when}: " in hostile.fails("refused", "subprocess", when=when) and f"{when}: os.fork" in hostile.fails("refused", "fork", when=when)
    for do in ("fork", "native fork", "native program"):
        assert "SIGSYS" in hostile.fails("barrier", do, when=when, checks=False)


@BOTH
def test_no_network(hostile, when):
    s = socket.create_server(("127.0.0.1", 0))
    s.setblocking(False)                                                   # a connection would wait in the queue
    try:
        port = s.getsockname()[1]
        assert "refused" in hostile.fails("refused", "network", port, when)
        if when == "loading":
            assert hostile("native network", when=when, checks=False) == "EPERM"
        else:
            assert "SIGSYS" in hostile.fails("barrier", "native network", when=when, checks=False)
        with pytest.raises(BlockingIOError):
            s.accept()
    finally:
        s.close()


# ---- the same input, the same answer ---------------------------------------------------------------------------------------------------------------
@BOTH
def test_the_clock_stands_still(hostile, when):
    a = hostile("clocks", when=when, checks=False)
    time.sleep(1.1)
    assert a == hostile("clocks", when=when, checks=False) and a[0] == a[1] == a[3] == 0 and a[2].startswith(("1970-01-01", "1969-12-31")) and a[-1] == "EPERM"
    assert "SIGSEGV" in hostile.fails("barrier", "time instruction", when=when, checks=False)


def test_chance_is_the_same_every_time(hostile):
    a = [hostile("chance") for _ in range(3)]
    assert a[0][:2] == a[1][:2] == a[2][:2] and a[0][2] == a[1][2]
    assert "SIGSYS" in hostile.fails("barrier", "native chance", checks=False)


@BOTH
def test_nothing_is_left_for_the_next_call(hostile, when):
    if when == "loading":
        first = hostile("leave something", when=when, checks=False)
        assert set(first) <= {"EROFS", "ENOENT", "EACCES", "EPERM"} and first == hostile("leave something", when=when, checks=False)
    else:
        assert "SIGSYS" in hostile.fails("barrier", "leave something", when=when, checks=False)
    assert "SIGSYS" in hostile.fails("barrier", "shared memory", when=when, checks=False)


# ---- limits, errors, replies: a failed solve, never another result ------------------------------------------------------------------------------------
@BOTH
def test_the_limits_end_the_solve(hostile, when):
    t0 = time.monotonic()
    assert "more than 3 s" in hostile.fails("time", "for ever", when=when, limits=G.Limits(3, 400))
    assert time.monotonic() - t0 < 10
    assert "more than 200 MB" in hostile.fails("memory", "memory", when=when, limits=G.Limits(30, 200))        # and not "another way"


def test_an_error_or_a_broken_reply_is_a_failure(hostile):
    assert "MemoryError: in the solver" in hostile.fails("program", "error")
    assert "loading: MemoryError" in hostile.fails("program", "error", when="loading")
    for when in ("loading", "working"):
        hostile.fails("reply", "write into the reply", when=when)
        hostile.fails("reply", "end early", when=when)


def test_the_check_can_be_got_around_and_the_barrier_holds(hostile, secret):
    """KNOWN LIMIT: the audit hook is Python inside the same process. A program that switches it off is stopped by the kernel only."""
    assert "SIGSYS" in hostile.fails("barrier", "switch the check off", str(secret))
    assert hostile("switch the check off", str(secret), "loading") == ["ENOENT", "EPERM"]


def test_what_loading_can_still_see(tmp_path):
    """KNOWN LIMIT: while the program is loaded, before the input is there, a file shows when the process was set up, and real random numbers and the process number can be had."""
    (tmp_path / "p.py").write_text("import os\nX = [os.stat('/program/p.py').st_ctime > 1e9, len(os.urandom(4)), os.getpid() > 1]\n"
                                   "def prepare():\n    return {'read_view': lambda r, p: {'known': True, 'raw': X}}\n")
    assert G.call("read_view", [REQUEST, [b"x"]], G.Program("p", G.pinned(["p.py"], tmp_path)), LIMITS).reply["raw"] == [True, 4, True]


@pytest.mark.parametrize("part, reply, ok", [
    ("read_view", {"known": True, "raw": None}, True), ("read_view", {"known": 1, "raw": None}, False), ("read_view", {"known": True, "raw": 1, "note": 1}, False),
    ("finish_reading", {"fields": {}, "raw": []}, True), ("finish_reading", {"fields": None, "raw": []}, False),
    ("plan_from_reading", {"action": "PLAN", "reason": "", "solver": {"solution": "R"}, "plan": {}, "files": {}}, True),
    ("plan_from_reading", {"action": "SAFE_STOP", "reason": "x", "solver": {"solution": None}, "plan": None}, True),
    ("plan_from_reading", {"action": "PLAN", "reason": "", "solver": {"solution": None}, "plan": {}}, False),
    ("plan_from_reading", {"action": "SAFE_STOP", "reason": "x", "solver": {"solution": None}, "plan": {}}, False),
    ("plan_from_reading", {"action": "GO", "reason": "", "solver": {"solution": "R"}, "plan": {}}, False), ("plan_from_reading", [], False)])
def test_the_form_of_the_reply(part, reply, ok):
    assert (G.reply_problems(part, reply) == []) is ok


def test_nothing_that_names_the_solve_goes_in(hostile):
    good = [REQUEST, [b"x"]]
    assert G.input_problems("read_view", good) == [] and G.input_problems("plan_from_reading", [b'{"fields":{"camera_status":"KNOWN"}}']) == []
    for bad in ({"tid": "g6_1"}, {"a": [{"draw_seed": 1}]}, {"Scramble": "R"}, {"x": "/mnt/c/run"}, {"x": ["C:\\run"]}, {"x": "../run"}, {"length": 20}):
        assert G.input_problems("read_view", [json.dumps(bad).encode(), [b"x"]]), bad
        assert G.input_problems("finish_reading", [[bad]]), bad
    for part, x in (("read_view", [REQUEST]), ("read_view", [REQUEST, []]), ("read_view", [REQUEST, ["x"]]), ("read_view", [b"x", [b"x"]]), ("plan_from_reading", ["{}"]), ("other", [])):
        assert G.input_problems(part, x)
        with pytest.raises(G.GuardFailed, match="input"):
            G.call(part, x, None, LIMITS)
    with pytest.raises(G.GuardFailed, match="compiler needs MuJoCo"):
        G.call("compile_plan", [b"{}"], None, LIMITS)


# ---- connected, with stand-ins ------------------------------------------------------------------------------------------------------------------------
PROGRAM = '''
import json
from rubiknetic.cube_logic.cubie import CubieCube
from rubiknetic.cube_logic.notation import parse
from rubiknetic.cube_solve.facelets import cubie_to_facelets
from rubiknetic.cube_solve.solver import tables
from rubiknetic.g6.reading_solver import solve_reading


def cube(s):
    return CubieCube(tuple(s["cp"]), tuple(s["co"]), tuple(s["ep"]), tuple(s["eo"]))


def read_view(request, pictures):
    return {"known": True, "raw": {"view": json.loads(request)["views"][0]["view"], "shown": json.loads(pictures[0])["shows"]}}


def finish_reading(views):
    s = views[-1]["raw"]["shown"]
    f = {"fields": dict(zip(FIELDS, ("d47-g5-to-g6-v1", "KNOWN", "all_facelets_read_legal", "estimate", s, "".join(cubie_to_facelets(cube(s)))))), "raw": views}
    return f


def plan_from_reading(reading):
    c = cube(json.loads(reading)["fields"]["camera_observed_state"])
    own = solve_reading(c, 240_000, 240_000).to_record()["solution"]                 # the real solver works inside; the stand-in tour can replay recorded solutions only
    s = next((s for s in BOOK if own and c.apply_all(parse(s)).is_solved()), None)
    if s is None:
        return {"action": "SAFE_STOP", "reason": "no_solution", "solver": {"solution": None}, "plan": None}
    return {"action": "PLAN", "reason": "planned_from_reading", "solver": {"solution": s, "own": own}, "plan": {"turns": s.split()}}


FIELDS, BOOK = %r, %r


def prepare():
    tables()
    return {"read_view": read_view, "finish_reading": finish_reading, "plan_from_reading": plan_from_reading}
'''


def standin_program(d, book):
    import g6_camera_run as CR
    (d / "standin_program.py").write_text(PROGRAM % (tuple(CR.FIELDS), tuple(book)))
    src = [p.relative_to(REPO).as_posix() for k in ("cube_logic", "cube_solve") for p in (REPO / "src/rubiknetic" / k).glob("*.py")]
    src += ["src/rubiknetic/__init__.py", "src/rubiknetic/g6/__init__.py", "src/rubiknetic/g6/reading_solver.py", "src/rubiknetic/g6/cube.py"]
    return G.Program("standin_program", {**G.pinned(src, REPO), **G.pinned(["standin_program.py"], d)}, ("", "src"), G.package_folders("numpy"))


class GuardedStandIn(SI.StandInSide):
    """Reader, solver and planner in the guarded process, by the interface of ``g6_camera_g5.Side``; the compiler stays the stand-in outside, because its own guard is not built."""

    def __init__(self, book, run):
        super().__init__(book)
        self.read_view = lambda *a: run("read_view", list(a))
        self.finish_reading = lambda *a: run("finish_reading", list(a))
        self.plan_from_reading = lambda *a: run("plan_from_reading", list(a))


def test_the_camera_run_takes_readings_and_plans_from_the_guarded_process(cam, tmp_path):  # noqa: F811
    """A whole made-up list: the same verdict as with the stand-ins in the runner's own process."""
    seen = []
    cam.side = GuardedStandIn(cam.book, G.make_run_guarded(standin_program(tmp_path, cam.book), G.Limits(60, 600), lambda part, a: seen.append((part, a.peak_mb, a.seconds))))
    assert cam.run() == 3
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED", (v["primary"]["integrity_problems"], v["comparison"]["disagreements"])
    assert T.passed(v) == ["g6f_28145", "g6f_28146"] and {x["reading"] for x in v["primary"]["camera_starts"]["solves"].values()} == {"right"}
    assert [p for p, *_ in seen] == ["read_view", "finish_reading", "plan_from_reading"] * 3 and all(20 < mb < 600 for _, mb, _ in seen)
    assert not v["final"] and any("stand-in of G5" in u for u in v["unresolved"])                   # never a result


def test_a_guard_that_fails_is_a_failed_solve_and_no_interruption(cam, hostile):  # noqa: F811
    """F7: a refused access, a limit or an error of memory inside must not lead to a second reading."""
    def run_guarded(part, inputs):
        hostile("error")
    cam.side = GuardedStandIn(cam.book, run_guarded)
    tid = cam.one()
    assert cam.run() == 1
    rec = json.loads((cam.out / "G6fake" / f"{tid}.json").read_text())
    assert "GuardFailed" in rec["harness_exception"] and "in the solver" in json.dumps(rec)
    assert cam.run() == 0 and not (cam.start(tid, 2)).exists()                                      # never begun again


def test_nothing_is_delivered_by_this():
    """The part stays "not delivered"; no switch changes."""
    with pytest.raises(G5.NotDelivered, match="guarded separate process"):
        G5.run_guarded("read_view", [])
    assert any(x.startswith("run_guarded") for x in G5.missing()) and X.RESUME_ENABLED is False
    assert [k for k in GO.PLANNED if "guarded separate process" in k and GO.PLANNED[k]] == []
    pinned_files = GO.solve_files()
    assert not any("g6_guard" in f for f in pinned_files) and not any("g6_guard" in (REPO / f).read_text(encoding="utf-8") for f in pinned_files if f.endswith(".py"))


# ---- the real planner, if its branch is here -------------------------------------------------------------------------------------------------------------
G5_ROOT = Path(os.environ.get("G6_GUARD_G5_ROOT", "/mnt/c/dev/Rubiknetic_wt_d62_design"))
REAL = '''
from g6_wrapper import ReadingToPlan
from rubiknetic.g6.reading_solver import solve_reading


def prepare():
    side = ReadingToPlan(solve_reading, 10_000_000, 12_000_000)
    from rubiknetic.cube_solve.solver import tables
    tables()
    return {"plan_from_reading": side.plan_from_reading}
'''


@pytest.mark.skipif(not (G5_ROOT / "experiments/D61_g6_long_plans/pinned_files.py").is_file(), reason="the branch with D59 and D61 is not here")
def test_the_real_solver_and_planner_run_inside(tmp_path):
    """D61's wrapper, planner and its five data files with this branch's solver, on made-up readings (development seeds 886004, 886014). The reply equals the one outside."""
    (tmp_path / "real_program.py").write_text(REAL)
    d59, d61 = "experiments/D59_g5_closed_loop", "experiments/D61_g6_long_plans"
    from_g5 = [f"{d61}/{f}.py" for f in ("g6_wrapper", "long_planner", "plan_check", "pinned_files")] + [f"{d59}/{f}.py" for f in ("reading_log", "camera_planner", "planner_adapter")]
    from_g5 += ["experiments/D28_g4_planner/planner.py", "experiments/D22_face_reach/graph.py", "experiments/D22_face_reach/results/reach.json", "experiments/D22_face_reach/results/graph.json",
                "experiments/D28_g4_planner/results/coverage_coax_L6.json"]
    from_g5 += [p.relative_to(G5_ROOT).as_posix() for p in (G5_ROOT / "src/rubiknetic/perception").glob("*.py")]
    mine = [p.relative_to(REPO).as_posix() for k in ("cube_logic", "cube_solve") for p in (REPO / "src/rubiknetic" / k).glob("*.py")]
    mine += ["src/rubiknetic/__init__.py", "src/rubiknetic/g6/__init__.py", "src/rubiknetic/g6/reading_solver.py", "src/rubiknetic/g6/cube.py"]
    program = G.Program("real_program", {**G.pinned(from_g5, G5_ROOT), **G.pinned(mine, REPO), **G.pinned(["real_program.py"], tmp_path)}, ("", "src", d59, d61), G.package_folders("numpy", "scipy"))
    readings = json.loads((HERE / "results/guard_made_up_readings_2026-12-24.json").read_text())
    for r in readings["readings"]:
        a = G.call("plan_from_reading", [r["record"].encode()], program, G.Limits(150, 800))
        assert a.reply["action"] == "PLAN" and a.reply["reason"] == "planned_from_reading" and len(a.reply["plan"]["turns"]) <= 20
        import hashlib
        assert hashlib.sha256(json.dumps(a.reply, sort_keys=True, separators=(",", ":")).encode()).hexdigest() == r["reply_outside_sha256"], (a.seconds, a.peak_mb)
        print(r["turns"], round(a.seconds, 1), "s", round(a.peak_mb), "MB")
