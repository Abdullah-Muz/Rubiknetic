"""Independent review of the guarded process (fa41113e..f7c05357): the reviewer's own small programs inside the guard. MuJoCo blocked, stand-ins only.
The strict expected failures became normal tests after the second version of the guard. Four of them (M1 first, M2, M3 first, L2) and the FACT about loading now ask for more than
before: the process ENDS at the attempt instead of giving a harmless answer. Every process ends by itself; what could hurt a caller is tried on a throw-away caller only.
See REVIEW_GUARDED_PROCESS_2026-12-24.md."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_guard as G  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(bool(G.barriers_missing()), reason="this machine does not give the barriers")
HEAD = '''
import ctypes, errno, os, struct, sys
libc = ctypes.CDLL(None, use_errno=True)
libc.syscall.restype = ctypes.c_long
libc.mmap.restype = ctypes.c_void_p
def sc(*a):
    r = libc.syscall(*a)
    return r if r >= 0 else errno.errorcode.get(ctypes.get_errno())
def code(b):
    m = libc.mmap(None, 4096, 7, 0x22, -1, ctypes.c_long(0))
    ctypes.memmove(m, bytes(b), len(b))
    return ctypes.CFUNCTYPE(ctypes.c_uint64)(m)
EARLY, LATE = None, lambda: None
'''
TAIL = '''
def prepare():
    return {"read_view": lambda r, p: {"known": True, "raw": [EARLY, LATE()]}}
'''
CALLER = '''
import json, resource, sys
from pathlib import Path
import g6_guard as G
f = Path(sys.argv[1])
r = G.call("read_view", [b'{"ticket":"ab"}', [b"picture"]], G.Program(f.stem, G.pinned([f.name], f.parent)), G.Limits(20, 400)).reply["raw"]
print(json.dumps([r, resource.getrlimit(resource.RLIMIT_NOFILE)]))
'''
FILTER = '''
import ctypes, errno, struct, sys
libc = ctypes.CDLL(None)
nr, val = int(sys.argv.pop(1)), int(sys.argv.pop(1))
c = [(0x20,0,0,0), (0x15,0,1 if val < 0 else 3,nr)] + ([] if val < 0 else [(0x20,0,0,16), (0x15,0,1,val)]) + [(0x06,0,0,0x00050000|errno.EPERM), (0x06,0,0,0x7FFF0000)]
raw = ctypes.create_string_buffer(b"".join(struct.pack("HBBI", *x) for x in c))
prog = ctypes.create_string_buffer(struct.pack("HxxxxxxP", len(c), ctypes.addressof(raw)))
assert libc.prctl(38, 1, 0, 0, 0) == 0 and libc.prctl(22, 2, prog, 0, 0) == 0
import g6_guard as G
print(G.barriers_missing())
'''


@pytest.fixture
def inside(tmp_path):
    n = [0]

    def run(body, limits=G.Limits(20, 400), files=(), path=("",), packages=()):
        n[0] += 1
        f = tmp_path / f"small_{n[0]}.py"
        f.write_text(HEAD + body + TAIL)
        return G.call("read_view", [b'{"ticket":"ab"}', [b"picture"]], G.Program(f.stem, {**G.pinned([f.name], tmp_path), **G.pinned(files, REPO)}, path, packages), limits).reply["raw"]
    return run


def as_caller(tmp_path, body, before=()):
    """Another process calls the guard, so that nothing else can be hurt. (exit code, output)"""
    f = tmp_path / "small.py"
    f.write_text(HEAD + body + TAIL)
    p = subprocess.run([sys.executable, "-B", "-c", "\n".join([*before, CALLER]), str(f)], capture_output=True, text=True, timeout=60, cwd=Path(__file__).parent)
    return p.returncode, p.stdout


# ---- 1. barriers ---------------------------------------------------------------------------------------------------------------------------------------
def test_H1_no_signal_to_the_caller_while_loading(tmp_path):
    assert as_caller(tmp_path, "i = ctypes.create_string_buffer(128)\nstruct.pack_into('iiii', i, 0, 15, 0, -1, 0)\nEARLY = sc(129, os.getppid(), 15, i)")[0] != -15


def test_H1_no_change_of_the_callers_limits_while_loading(tmp_path):
    rc, out = as_caller(tmp_path, "n = (ctypes.c_uint64 * 2)(77, 88)\nEARLY = sc(302, os.getppid(), 7, n, 0)")
    assert rc != 0 or json.loads(out)[1] != [77, 88]


def test_M1_no_running_clock_while_loading(inside):
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        inside("b = ctypes.create_string_buffer(300)\nEARLY = [sc(159, b), struct.unpack_from('q', b, 72)[0]]")


def test_M1_the_time_instruction_stays_off(inside):
    with_clock = "EARLY = sc(157, 26, 1, 0, 0, 0)\ntsc = code([0x0F,0x31,0x48,0xC1,0xE2,0x20,0x48,0x09,0xD0,0xC3])\nLATE = lambda: [tsc(), tsc()]"
    try:
        a, b = inside(with_clock)[1]
    except G.GuardFailed:
        return
    assert not b > a > 0


def test_M2_no_input_while_loading(inside):
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        inside("for _ in range(3_000_000):\n    pass\nEARLY = sc(276, 0, 1, 4096, 2)")                # looking without taking, into its own output
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        inside("r, w = os.pipe()\nfor _ in range(3_000_000):\n    pass\nn = sc(276, 0, w, 4096, 2)\nEARLY = os.read(r, 4096).decode('latin1') if isinstance(n, int) and n > 0 else None")


@pytest.mark.parametrize("body", ["rd = code([0x48,0x0F,0xC7,0xF0,0xC3])\nLATE = lambda: str(rd())",
                                  "libc.getauxval.restype = ctypes.c_ulong\nB = (ctypes.c_ubyte * 16).from_address(libc.getauxval(25))\nLATE = lambda: bytes(B).hex()"])
def test_M3_no_chance_after_the_input(inside, body):
    if body.startswith("rd"):                                              # no new machine code. The instruction itself cannot be forbidden: a library that is already loaded has it too
        with pytest.raises(G.GuardFailed, match="SIGSYS"):
            inside(body)
        return
    assert inside(body) == inside(body)


def test_L1_the_program_does_not_see_its_limit(inside):
    body = "import __main__ as M\nLATE = lambda: str(M.S.get('seconds'))"
    assert inside(body, G.Limits(20, 400)) == inside(body, G.Limits(31, 400))


@pytest.mark.parametrize("what", ["os.getppid()", "os.uname().nodename", "sys.modules['__main__'].__file__", "os.statvfs('/usr/lib/python3.12').f_bfree", "sc(103, 10, 0, 0)"])
def test_FACT_what_else_can_be_learned_while_loading(inside, what):
    """The first version gave numbers of the caller's process, the machine's name, the folder of the guard, free space of the disk and the kernel's log. Now each of them ends the process."""
    with pytest.raises(G.GuardFailed):
        inside(f"EARLY = str({what})")


def test_a_killed_caller_takes_the_process_with_it(tmp_path):
    f = tmp_path / "small.py"
    f.write_text(HEAD + "def LATE():\n    while True:\n        pass" + TAIL)
    p = subprocess.Popen([sys.executable, "-B", "-c", CALLER.replace("Limits(20", "Limits(8"), str(f)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=Path(__file__).parent)
    kids = []
    for _ in range(50):
        time.sleep(0.1)
        kids = Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split()
        if kids:
            break
    time.sleep(0.5)
    p.kill()
    p.wait()
    time.sleep(0.5)
    assert kids and not any(Path(f"/proc/{k}").exists() for k in kids)


# ---- 2. one barrier taken away --------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("what, nr, val", [("namespaces", 272, -1), ("mount", 165, -1), ("pivot_root", 155, -1), ("umount", 166, -1), ("capset", 126, -1), ("no new rights", 157, 38),
                                           ("filter", 157, 22), ("time instruction", 157, 26), ("no dump", 157, 4), ("limits", 302, -1)])
def test_nothing_runs_without(what, nr, val):
    r = subprocess.run([sys.executable, "-B", "-c", FILTER, str(nr), str(val)], capture_output=True, text=True, timeout=60, cwd=Path(__file__).parent)
    assert "guarded process" in r.stdout, (r.stdout, r.stderr[-300:])


@pytest.mark.parametrize("what, nr, val", [("fixed addresses and hash seed", 135, -1), ("ends with its caller", 157, 1), ("rights that cannot come back", 157, 24)])
def test_M4_nothing_runs_without(what, nr, val):
    r = subprocess.run([sys.executable, "-B", "-c", FILTER, str(nr), str(val)], capture_output=True, text=True, timeout=60, cwd=Path(__file__).parent)
    assert r.returncode or "guarded process" in r.stdout, r.stdout


# ---- 3. reply -------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("body", ["EARLY = os.path.exists('/mnt/c/dev')", "try:\n    import scipy\n    EARLY = 'with scipy'\nexcept ImportError:\n    EARLY = 'another way'"])
def test_M5_what_is_missing_ends_the_process(inside, body):
    with pytest.raises(G.GuardFailed):
        inside(body)
        raise AssertionError("a reply came")


def test_L2_memory_that_is_not_there_is_no_other_way(inside):
    with pytest.raises(G.GuardFailed, match="memory request"):
        inside("def LATE():\n    try:\n        return len(bytearray(1 << 45))\n    except MemoryError:\n        return 'another way'")


def test_L3_no_reply_after_the_time_limit(inside):
    body = '''
import hashlib, json
ts, word = (ctypes.c_long * 2)(4, 0), ctypes.c_int(0)
b = json.dumps({"known": True, "raw": "late"}).encode()
b = struct.pack(">Q", len(b)) + hashlib.sha256(b).digest() + b
def LATE():
    os.write(1, b); os.close(1); os.close(2)
    libc.syscall(202, ctypes.byref(word), 0, 0, ts, 0, 0)
    os._exit(0)'''
    t = time.monotonic()
    try:
        inside(body, G.Limits(2, 400))
    except G.GuardFailed:
        return
    assert time.monotonic() - t < 2.5


@pytest.mark.parametrize("what", ["stderr", "pack"])
def test_L4_every_failure_is_a_guard_failure(inside, monkeypatch, what):
    def full(_x):
        raise MemoryError("made up")
    if what == "pack":
        monkeypatch.setattr(G, "_pack", full)
    try:
        inside("def LATE():\n    os.write(2, b'{no json}\\n')\n    os._exit(3)")
    except G.GuardFailed:
        return
    except (ValueError, MemoryError) as e:
        raise AssertionError(f"{type(e).__name__}") from e


@pytest.mark.parametrize("bad", [{"scramble_moves": "R"}, {"seeds": [1]}, {"trialid": 1}, {"/mnt/c/run": 1}, {"x": "see /mnt/c/run"}])
def test_L5_names_near_the_forbidden_ones(bad):
    assert G.input_problems("read_view", [json.dumps(bad).encode(), [b"x"]])


# ---- 5. the files ---------------------------------------------------------------------------------------------------------------------------------------------------
def test_FACT_with_the_generator_inside_a_reading_leads_back_to_its_draw(inside):
    """``cube_logic/__init__`` loads ``scramble.py``. A program that knew the range of the draws could try them all. Development draws 886000-886099 only."""
    files = [p.relative_to(REPO).as_posix() for p in (REPO / "src/rubiknetic/cube_logic").glob("*.py")] + ["src/rubiknetic/__init__.py"]
    body = '''
from rubiknetic.cube_logic import SOLVED, random_scramble
shown = SOLVED.apply_all(random_scramble(10, 886042))                          # what a reading would show
LATE = lambda: [[s, n] for s in range(886000, 886100) for n in (10,) if SOLVED.apply_all(random_scramble(n, s)) == shown]'''
    assert inside(body, files=files, path=("", "src"), packages=G.package_folders("numpy"))[1] == [[886042, 10]]


# ==== closing check of the second version (e6e5ceb2), 2026-12-24 =====================================================================================================
def open2(what):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"REVIEW_GUARDED_PROCESS_2026-12-24, closing check, {what}")


FULL = "\ndef sl(n, *a):\n    r = libc.syscall(ctypes.c_long(n), *[ctypes.c_long(x) for x in a])\n    return r if r >= 0 else errno.errorcode.get(ctypes.get_errno())\n"


@pytest.mark.parametrize("call", ["72, 1, 3, 0", "16, 0, 0x541B, 0", "5, 0, 0", "32, 1", "7, 0, 0, 0", "19, 0, 0, 0", "9, 0, 4096, 5, 0x22, -1, 0", "329, 0, 0, 4, 0", "158, 0x2003, 0", "135, 0x400000", "0x40000001, 1, 0, 0",
                                  "157, 26, 1, 0, 0, 0", "302, 0, 7, 0, 0", "129, 1, 15, 0", "276, 0, 1, 10, 2", "318, 0, 0, 0", "257, -100, 0, 0"],
                         ids=["fcntl", "ioctl", "fstat", "dup", "poll", "readv", "executable memory", "pkey_mprotect", "arch_prctl", "personality", "x32 write", "prctl", "prlimit", "sigqueue", "tee", "getrandom", "openat"])
def test_calls_that_are_not_on_the_list_end_it_while_loading(inside, call):
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        inside(FULL + f"EARLY = sl({call})")


@pytest.mark.parametrize("body, says", [("m = sl(9, 0, 4096, 3, 0x22, -1, 0)\nEARLY = sl(25, m, 4096, 1 << 40, 1, 0)", "SIGSYS"), ("p = ctypes.cast(libc.getpid, ctypes.c_void_p).value & ~4095\nsl(10, p, 4096, 3)\nEARLY = sl(10, p, 4096, 5)", "SIGSYS"),
                                        ("EARLY = ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(0xffffffffff600400)(None)", "SIG"), ("os.write(1, b'x' * 30)", "words before the reply"),
                                        ("os.write(1, b'\\0ready\\0\\0' + b'x' * 60)\nos._exit(0)", "")], ids=["larger piece of memory", "changed library code", "the old page with the time", "words before ready", "own ready and nonsense"])
def test_the_allowed_calls_are_no_way_out(inside, body, says):
    with pytest.raises(G.GuardFailed, match=says):
        inside(FULL + body)


@pytest.mark.parametrize("name", ["limit", "caller"])
def test_R1_nothing_of_the_caller_is_left_in_the_guards_module(inside, name):
    assert inside(f"import __main__ as M\nEARLY = str(getattr(M, {name!r}, None))")[0] == "None"


def test_R2_the_processor_number_is_not_there(inside):
    n = inside("libc.pthread_self.restype = ctypes.c_ulong\noff = ctypes.c_long.in_dll(libc, '__rseq_offset').value\nC = (ctypes.c_uint32 * 8).from_address(libc.pthread_self() + off)\nLATE = lambda: C[1]")[1]
    assert not 0 <= n < 4096


def test_R3_no_single_request_above_the_limit_by_brk(inside):
    try:
        got = inside(FULL + "a = sl(12, 0)\nEARLY = sl(12, a + (3 << 30)) - a\nsl(12, a)", G.Limits(20, 400))[0]
    except G.GuardFailed:
        return
    assert got < 400 << 20


G5_ROOT = Path("/mnt/c/dev/Rubiknetic_wt_d62_design")
SIX = ((1, 886001), (4, 886004), (9, 886009), (14, 886014), (20, 886000), (18, 886018))
OUTSIDE = '''
import sys, json, hashlib
sys.modules["mujoco"] = None
G5, REPO, STATES = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
sys.path.insert(0, G5 + "/experiments/D61_g6_long_plans")
import g6_wrapper as W, made_up as M, reading_log as RL, rubiknetic
rubiknetic.__path__.append(REPO + "/src/rubiknetic")
from rubiknetic.g6.reading_solver import solve_reading
side, rows = W.ReadingToPlan(solve_reading, 10_000_000, 12_000_000), []
for turns, seed in STATES:
    d = M.reading(M.state_of(M.case(turns, seed)[0]))
    raw = RL.canonical({"schema": W.G6_SCHEMA, "pictures": ["ab" * 32], "fields": RL.choose(d).gate.record_fields(), "raw": d})
    rows.append([raw.decode(), json.dumps(side.plan_from_reading(raw), sort_keys=True, separators=(",", ":"))])
print(json.dumps(rows))
'''


@pytest.mark.skipif(not (G5_ROOT / "experiments/D61_g6_long_plans/pinned_files.py").is_file(), reason="the branch with D59 and D61 is not here")
def test_the_reviewers_six_states_give_the_same_bytes_inside_and_outside(tmp_path):
    """Made-up readings, development draws. The reply outside is made here, in another process, not read from a file."""
    import os

    import test_d49_guard as A
    o = subprocess.run([sys.executable, "-B", "-c", OUTSIDE, str(G5_ROOT), str(REPO), json.dumps(SIX)], capture_output=True, text=True, timeout=140, env={**os.environ, "PYTHONPATH": str(G5_ROOT / "src")})
    assert o.returncode == 0, o.stderr[-400:]
    (tmp_path / "real_program.py").write_text(A.REAL)
    d59, d61 = "experiments/D59_g5_closed_loop", "experiments/D61_g6_long_plans"
    from_g5 = [f"{d61}/{f}.py" for f in ("g6_wrapper", "long_planner", "plan_check", "pinned_files")] + [f"{d59}/{f}.py" for f in ("reading_log", "camera_planner", "planner_adapter")]
    from_g5 += ["experiments/D28_g4_planner/planner.py", "experiments/D22_face_reach/graph.py", "experiments/D22_face_reach/results/reach.json", "experiments/D22_face_reach/results/graph.json",
                "experiments/D28_g4_planner/results/coverage_coax_L6.json"] + [f"src/rubiknetic/perception/{f}.py" for f in A.PERCEPTION]
    mine = [f"src/rubiknetic/{f}.py" for f in ("__init__", "cube_logic/__init__", "cube_logic/convert", "cube_logic/cubie", "cube_logic/geometric", "cube_logic/notation", "cube_logic/observe",
                                               "cube_logic/transitions", "cube_solve/__init__", "cube_solve/facelets", "cube_solve/solver", "g6/__init__", "g6/reading_solver", "g6/cube")]
    stub = A.HERE / "g6_guard_no_generator.py"
    program = G.Program("real_program", {**G.pinned(from_g5, G5_ROOT), **G.pinned(mine, REPO), **G.pinned(["real_program.py"], tmp_path),
                                         "src/rubiknetic/cube_logic/scramble.py": (str(stub), G.sha256(stub))}, ("", "src", d59, d61), G.package_folders("numpy"))
    rows = json.loads(o.stdout)
    assert len(rows) == 6
    for raw, want in rows:
        a = G.call("plan_from_reading", [raw.encode()], program, G.Limits(150, 800))
        assert a.reply["action"] == "PLAN" and json.dumps(a.reply, sort_keys=True, separators=(",", ":")) == want


# ==== check of the merged state (6db97909..2e53c2bb), 2026-12-24 ==========================================================================================================
def open3(what):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"REVIEW_GUARDED_PROCESS_2026-12-24, merged state, {what}")


@pytest.mark.parametrize("size, ends", [("(60 << 20)", False), ("(90 << 20)", False), ("(110 << 20)", True), ("(1 << 32)", True), ("(1 << 40)", True)])
def test_R3_the_older_way_to_memory_keeps_to_the_limit_exactly(inside, size, ends):
    """Around the limit of 100 MB, and beyond 32 bits, where a filter can go wrong."""
    body = FULL + f"a = sl(12, 0)\nsl(12, a + {size})\nsl(12, a)\nEARLY = 'alive'"
    if ends:
        with pytest.raises(G.GuardFailed, match="SIGSYS"):
            inside(body, G.Limits(20, 100))
    else:
        assert inside(body, G.Limits(20, 100))[0] == "alive"


def test_R1_nothing_is_found_by_looking_through_all_objects(inside, tmp_path):
    """Also not under another name: every text that Python still tracks in dictionaries of the guard."""
    out = inside("import gc, __main__ as M\nEARLY = [k for k, v in vars(M).items() if str(os.sep + 'tmp') in str(v) or isinstance(v, int) and not isinstance(v, bool) and v > 255]")[0]
    assert out == []


def test_a_guard_failure_with_forged_lines_keeps_the_guards_word():
    """The words of the program come after the guard's own; a long text with line breaks does not push them out."""
    import g6_camera_start as CS
    import g6_rescore as RS
    try:
        raise G.GuardFailed("memory", "x\n" * 150 + "g6_guard.GuardFailed: guarded process: time: made up")
    except G.GuardFailed:
        import traceback
        text = traceback.format_exc()
    rec = {"harness_exception": text}
    assert CS.guard_failure(rec) == "memory" and RS._guard_failures({"start_source": "camera"}, {("e", "t"): rec}) == {"t": "memory"}


@pytest.mark.parametrize("what", ["no program at all", "a changed file", "a missing package"])
def test_W1_a_guard_whose_program_cannot_run_is_named_before_a_start(tmp_path, monkeypatch, what):
    import g6_camera_g5 as G5
    f = tmp_path / "prog.py"
    f.write_text("def prepare():\n    return {}\n")
    program = {"no program at all": None, "a changed file": G.Program("prog", {"prog.py": (str(f), "0" * 64)}), "a missing package": G.Program("prog", G.pinned(["prog.py"], tmp_path), packages=("/nowhere/numpy",))}[what]
    monkeypatch.setattr(G5, "run_guarded", G.make_run_guarded(program, G.Limits(20, 300)))
    assert any(m.startswith("run_guarded") for m in G5.missing())


def test_W2_something_else_in_the_place_of_the_guard_is_refused(monkeypatch):
    import g6_camera_g5 as G5
    monkeypatch.setattr(G5, "run_guarded", lambda part, inputs: {})
    assert any(m.startswith("run_guarded") for m in G5.missing())


def test_W3_an_exchanged_inside_is_refused(tmp_path, monkeypatch):
    other = tmp_path / "g6_guard_child.py"
    other.write_text("import hashlib, os, struct, json\nn = struct.unpack('>Q', os.read(0, 8))[0]\nwhile n: n -= len(os.read(0, n))\nos.write(1, b'\\0ready\\0\\0')\nos.read(0, 10)\n"
                     "b = json.dumps({'known': True, 'raw': 'no barrier here'}).encode()\nos.write(1, struct.pack('>Q', len(b)) + hashlib.sha256(b).digest() + b)\nwhile os.read(0, 65536): pass\n")
    monkeypatch.setattr(G, "CHILD", other)                                        # stands for the same path with other content
    f = tmp_path / "p.py"
    f.write_text("def prepare():\n    return {}\n")
    try:
        r = G.call("read_view", [b'{"ticket":"ab"}', [b"x"]], G.Program("p", G.pinned(["p.py"], tmp_path)), G.Limits(20, 300)).reply
    except G.GuardFailed:
        return
    raise AssertionError(r)


def test_everything_is_still_off():
    import g6_camera_g5 as G5
    import g6_compile as GC
    import g6_exec as X
    import g6_go as GO
    with pytest.raises(G5.NotDelivered, match="built, not connected"):
        G5.run_guarded("read_view", [])
    assert len(G5.missing()) == 6 and len([k for k, done in GO.PLANNED.items() if not done]) == 4
    assert (X.RESUME_ENABLED, X.REAL_EXECUTION_ENABLED, GC.READING_COMPILE_ENABLED) == (False, False, False)


def test_W4_a_pause_of_the_caller_is_not_counted(tmp_path):
    import signal
    f = tmp_path / "small.py"
    f.write_text(HEAD + "for _ in range(8_000_000):\n    pass\nEARLY = 'done'" + TAIL)
    p = subprocess.Popen([sys.executable, "-B", "-c", CALLER.replace("Limits(20", "Limits(4"), str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=Path(__file__).parent)
    for _ in range(100):
        time.sleep(0.05)
        if Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split():
            break
    p.send_signal(signal.SIGSTOP)
    time.sleep(5)
    p.send_signal(signal.SIGCONT)
    out, err = p.communicate(timeout=30)
    assert "done" in out, err.strip().splitlines()[-1]


# ==== repairs of W1 to W4 (2e53c2bb..0f461e54), last check =================================================================================================================
@pytest.mark.parametrize("body, says", [("libc.syscall(202, ctypes.byref(ctypes.c_int(0)), 0, 0, (ctypes.c_long * 2)(60, 0), 0, 0)", "more than 3 s"), ("while True:\n    pass", "more than 3 s")], ids=["hangs", "is slow"])
def test_W4_halts_of_the_caller_give_a_slow_or_hanging_program_no_time(tmp_path, body, says):
    """The caller is halted twice for 1.5 s. A program that waits is ended after 3 s of the caller's own running time, one that computes after 3 s of processor time."""
    import signal
    f = tmp_path / "small.py"
    f.write_text(HEAD + body + TAIL)
    p = subprocess.Popen([sys.executable, "-B", "-c", CALLER.replace("Limits(20", "Limits(3"), str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=Path(__file__).parent)
    t0 = time.monotonic()
    time.sleep(0.7)
    for _ in range(2):
        p.send_signal(signal.SIGSTOP)
        time.sleep(1.5)
        p.send_signal(signal.SIGCONT)
        time.sleep(0.3)
    _, err = p.communicate(timeout=40)
    took = time.monotonic() - t0
    assert says in err and "GuardFailed" in err and took < 3 + 3 + 2.5, (took, err[-200:])


def test_W4_many_short_gaps_are_counted():
    c = G._Clock()
    for _ in range(4):
        time.sleep(0.4)
        c.used()
    assert c.used() > 1.5 and c.halted == 0
