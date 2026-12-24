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
