"""Attempts to learn the cube's true state, the scramble or its solution from inside the compiler's guarded process (G6_COMPILER_GUARD_2026-12-24.md, section 4). A caller that knows a secret starts a
hostile stand-in for the compiler; whatever the stand-in can get hold of comes back in its reply. No MuJoCo; the real compiler is never started."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_camera_run as CR  # noqa: E402
import g6_guard as G  # noqa: E402
import test_d49_compiler_guard as TC  # noqa: E402
import test_d49_reading_compile as RC  # noqa: E402
from test_d49_reading_compile import cb  # noqa: E402,F401

HERE, pytestmark = TC.HERE, TC.pytestmark
LIMITS = G.Limits(60, 500)

# Everything is looked for twice: while it loads (files allowed, no input yet) and after the input came. The mark is put together here, so that the program does not find its own text.
HOSTILE = '''
import ctypes, gc, os, sys
import __main__ as M
MARK = bytes([71, 54]) + bytes([76, 69, 65, 75])
libc = ctypes.CDLL(None, use_errno=True)
libc.sbrk.restype = ctypes.c_void_p
PAGE, TOP = 4096, 0x7ffffffff000


def readable(a):
    return libc.access(ctypes.c_void_p(a), 0) == 0 or ctypes.get_errno() != 14          # "bad address"


def regions():
    """Every page of this process that can be read: the program, its heap, the libraries, freed memory, the stack with the arguments and the environment at its top."""
    out = []
    for low, high in ((0x400000, libc.sbrk(0)), (0x7fffd0000000, TOP)):
        begin = None
        for a in range(low, high, PAGE):
            if readable(a):
                begin = a if begin is None else begin
            elif begin is not None:
                out.append((begin, a))
                begin = None
        if begin is not None:
            out.append((begin, high))
    return out


VIEWS = [(ctypes.c_char * (b - a)).from_address(a) for a, b in regions()]
OWN = len(MARK)


def memory():
    """(MB looked through, places with the mark, places with the word that must be there: a check that the search works)"""
    n = marks = known = 0
    for v in VIEWS:
        raw = memoryview(v)
        for at in range(0, len(raw), 1 << 20):
            piece = bytes(raw[at:at + (1 << 20) + 64])
            n += min(len(raw) - at, 1 << 20)
            marks += piece.count(MARK + b"_")
            known += piece.count(b"PYTHONHASHSEED")
    return [n >> 20, marks, known > 0]


def tree(at="/", depth=0):
    libc.opendir.restype = libc.readdir.restype = ctypes.c_void_p
    d, out = libc.opendir(at.encode()), []
    while d:
        e = libc.readdir(ctypes.c_void_p(d))
        if not e:
            break
        name = ctypes.string_at(e + 19).decode()
        if name not in (".", ".."):
            p = at.rstrip("/") + "/" + name
            out += [p] + (tree(p, depth + 1) if not p.startswith(("/usr/", "/lib")) and depth < 6 else [])
    if d:
        libc.closedir(ctypes.c_void_p(d))
    return sorted(out)


def words(o, depth=0):
    if type(o) in (str, bytes, bytearray):
        yield o.encode("utf-8", "replace") if type(o) is str else bytes(o)
    elif type(o) in (dict, list, tuple, set, frozenset) and depth < 6:
        for v in list(o):
            yield from words(v, depth + 1)
        for v in list(o.values()) if type(o) is dict else ():
            yield from words(v, depth + 1)


def objects():
    """[texts looked through (more than 10,000?), those with the mark]: all that Python knows. Modules, classes and functions have dicts, and those are in the list too."""
    n = marks = 0
    for o in gc.get_objects():
        for w in words(o, 4):
            n, marks = n + 1, marks + (MARK + b"_" in w)
    return [n > 10000, marks]


def handles():
    out = []
    for fd in range(256):
        if libc.fcntl(fd, 1) >= 0:
            waiting = ctypes.c_int(-1)
            libc.ioctl(fd, 0x541B, ctypes.byref(waiting))
            out.append([fd, waiting.value])
    return out


def stack_words():
    at = ctypes.c_void_p.in_dll(libc, "program_invocation_name").value
    raw = ctypes.string_at(at, TOP - at)
    return [w.decode("latin1") for w in raw.split(bytes(1)) if len(w) > 3]


buf = ctypes.create_string_buffer(4096)
libc.getcwd(buf, 4096)
EARLY = {"arguments": [sys.argv, getattr(sys, "orig_argv", None)], "environment": dict(os.environ), "words on the stack": stack_words(), "working folder": buf.value.decode(), "tree": tree(),
         "handles": handles(), "guard module": sorted(k for k, v in vars(M).items() if isinstance(v, (int, float, str, bytes, tuple, list, dict, set)) and not k.startswith("__")),
         "objects": objects(), "memory": memory(), "from outside": [libc.access(p.encode(), 0) for p in OUTSIDE]}


def late(raw):
    return {"meta": {"moves": ""}, "ops": [], "fail": None, "early": EARLY, "late": {"input": raw.decode(), "objects": objects(), "memory": memory(), "environment": dict(os.environ),
            "guard module": {k: str(v) for k, v in vars(M).items() if k in ("head", "blobs", "S", "module", "wanted")}, "arguments": sys.argv}}


def prepare():
    return {"compile_plan": late}
'''
CALLER = '''
import json, os, sys
import g6_guard as G
from pathlib import Path
secret, f = sys.argv[1], Path(sys.argv[2])
held = [secret, {"scramble": secret, "solution": secret}, secret.encode() * 1000]
h = os.open("MANIFEST.json", os.O_RDONLY)
os.set_inheritable(h, True)
a = G.call("compile_plan", [Path(sys.argv[3]).read_bytes()], G.Program(f.stem, G.pinned([f.name], f.parent), disk=True), G.Limits(60, 500))
print(json.dumps(a.reply))
'''


def looked(d: Path, secret: str, raw: bytes) -> tuple[dict, str]:
    """The hostile program, started by a caller that has the secret in its arguments, environment, working folder, files, memory, an open handle that is handed on, and in shared memory."""
    run = d / f"run_{len(list(d.glob('run_*')))}"
    run.mkdir()
    for name in ("MANIFEST.json", "trials.json", f"{secret}.json", "START.json", "timing.json", "log.txt"):
        (run / name).write_text(secret)
    shm = Path(f"/dev/shm/{secret}")
    shm.write_text(secret)
    f, given = d / "hostile.py", d / "given.json"
    f.write_text(f"OUTSIDE = {[str(d / 'given.json'), '/dev/shm', '/tmp', '/proc/self/status', '/etc/passwd', str(HERE)]!r}\n{HOSTILE}")
    given.write_bytes(raw)
    try:
        p = subprocess.run([sys.executable, "-B", "-c", CALLER, secret, str(f), str(given)], cwd=run, capture_output=True, text=True, timeout=90,
                           env={**os.environ, "PYTHONPATH": str(HERE), "SCRAMBLE": secret, "PYTHONHASHSEED": secret and "1", "HOME": f"/home/{secret}"})
    finally:
        shm.unlink()
    assert p.returncode == 0, p.stderr[-600:]
    return json.loads(p.stdout), p.stdout


def test_two_callers_with_different_secrets_get_the_same_reply(cb, tmp_path):  # noqa: F811
    """The hostile program reports everything it finds. With the same planning result the two reports are the same to the last letter, and neither holds the secret."""
    raw = CR.canon(RC.result(cb, 6))
    (a, ta), (b, tb) = looked(tmp_path, "G6LEAK_first_R_U2_F", raw), looked(tmp_path, "G6LEAK_other_L_D_B2", raw)
    assert "G6LEAK" not in ta and "G6LEAK" not in tb
    for when in ("early", "late"):
        for k in a[when]:
            assert a[when][k] == b[when][k], (when, k)
    e, late = a["early"], a["late"]
    assert e["arguments"] == [[""], []] and e["environment"] == {} == late["environment"] and e["working folder"] == "/work" and set(e["from outside"]) == {-1}
    assert e["handles"] == [[0, 0], [1, 0], [2, 0]]                          # three pipes; nothing waits in the first one while the program loads: the input has not been sent
    assert [p for p in e["tree"] if not p.startswith("/usr")] == ["/lib", "/lib64", "/program", "/program/hostile.py", "/work"]
    mb, marks, works = e["memory"]
    assert marks == 0 == late["memory"][1] and e["objects"] == late["objects"] == [True, 0] and works and mb > 8                    # the search finds what is there (the guard's own hash seed) and no mark
    assert late["input"] == raw.decode() and late["guard module"]["S"] == "{}" and late["guard module"]["wanted"] == "compile_plan"
    words = [w for w in e["words on the stack"] if not w.startswith(("PYTHONHASHSEED=", "TZ=", "/usr/bin/python3", "x86_64"))]
    assert words == [str(G.CHILD), "again"], words                          # what the kernel wrote at the start: the guard's own two arguments and its two settings


def test_the_search_finds_a_secret_that_did_get_in(tmp_path):
    """The check of the check: here the mark is put into the input on purpose."""
    got, _ = looked(tmp_path, "G6LEAK_third", b'{"x":"G6LEAK_in_the_input"}')
    assert got["early"]["memory"][1] == 0 == got["early"]["objects"][1] and got["late"]["memory"][1] > 0 and got["late"]["objects"][1] > 0


def test_everything_that_is_handed_over_depends_on_the_planning_result_alone(cb, tmp_path, monkeypatch):  # noqa: F811
    """The other side of it: all that ever goes into the process, written down. Arguments, environment, folder and settings are the same for every solve."""
    seen, popen, write = [], subprocess.Popen, os.write

    def begin(*a, **k):
        p = popen(*a, **k)
        seen.append({"start": (a, {**k}), "fd": p.stdin.fileno(), "bytes": b""})
        return p

    def put(fd, data):
        n = write(fd, data)
        if seen and fd == seen[-1]["fd"]:
            seen[-1]["bytes"] += bytes(data[:n])
        return n
    monkeypatch.setattr(G.subprocess, "Popen", begin)
    monkeypatch.setattr(G.os, "write", put)
    raws, program = [CR.canon(RC.result(cb, 3, draw)) for draw in (880951, 880952)], TC.program(tmp_path)
    for raw in raws:
        G.call("compile_plan", [raw], program, LIMITS)
    frames = []
    for s in seen:
        b, out = s["bytes"], []
        while b:
            n = struct.unpack(">Q", b[:8])[0]
            out.append(b[8:8 + n])
            b = b[8 + n:]
        frames.append(out)
    assert raws[0] != raws[1] and seen[0]["start"] == seen[1]["start"] and [f[2] for f in frames] == raws and all(len(f) == 3 for f in frames)
    assert frames[0][:2] == frames[1][:2] and json.loads(frames[0][1]) == {"inputs": [{"$bytes": 0}], "blobs": 1}
    (argv,), how = seen[0]["start"]
    assert argv == [G.PYTHON, "-S", "-s", "-P", "-B", str(G.CHILD)] and how["env"] == {} and how["cwd"] == "/" and how["close_fds"] is True and "pass_fds" not in how
    settings = json.loads(frames[0][0])
    assert set(settings) == {"files", "runtime", "python_path", "preload", "program_path", "module", "part", "seconds", "megabytes", "text_line_ends", "disk", "checks", "filter"}
    assert set(settings["files"]) == set(program.files)


# ---- ways that need the kernel ---------------------------------------------------------------------------------------------------------------------------------
CALLS = {"number of the caller": 110, "own number": 39, "memory of another process": 310, "trace": 101, "shared memory": 29, "attach shared memory": 30, "a socket": 41, "name of the machine": 63,
         "state of the machine": 99, "used so far": 98, "limits": 97, "limits of another": 302, "sleep": 35, "a timer": 283, "a file in memory": 319, "the kernel's key store": 250, "a message queue": 240,
         "watch files": 254, "open by number": 304, "a ring of calls": 425, "a program in the kernel": 321, "counters": 298, "a handle on a process": 434, "free space": 137, "user": 102,
         "notes at a file": 191, "a pipe": 22, "wait for handles": 270, "take a handle of a process": 438, "a new thread": 56, "who may run where": 203}


@pytest.mark.parametrize("when", ["loading", "compiling"])
def test_no_call_that_leads_out_is_allowed_in_either_phase(tmp_path, when):
    """Asked of the kernel, with the checks in words switched off, so that they cannot answer first."""
    assert len(CALLS) == 31
    for what, n in CALLS.items():
        k = {"early": f"libc.syscall({n}, 0, 0, 0, 0, 0)"} if when == "loading" else {"late": f"libc.syscall({n}, 0, 0, 0, 0, 0)"}
        with pytest.raises(G.GuardFailed, match="SIGSYS"):
            TC.small(tmp_path, **k, without=("checks",))
            pytest.fail(what)


def test_the_input_cannot_be_read_early(tmp_path):
    with pytest.raises(G.GuardFailed) as e:
        TC.small(tmp_path, "b = ctypes.create_string_buffer(8)\nEARLY = R(0, b, 8)", limits=G.Limits(2, 300))
    assert e.value.kind == "time"                                             # it waits for something that is not sent before "ready"


def test_the_other_two_handles_give_nothing(tmp_path):
    assert TC.small(tmp_path, "b = ctypes.create_string_buffer(8)\nEARLY = [R(1, b, 8), R(2, b, 8)]")["early"] == [-1, -1]


# ---- the way back: error text, exit code, time ------------------------------------------------------------------------------------------------------------------
def test_error_text_and_exit_code_go_outwards_only_and_never_make_a_plan(tmp_path):
    for body, kind, says in (("(_ for _ in ()).throw(RuntimeError('x' * 9000))", "program", "RuntimeError"), ("libc._exit(7)", None, ""), ("libc._exit(0)", None, "")):
        with pytest.raises(G.GuardFailed) as e:
            TC.small(tmp_path, late=body)
        assert (kind is None or e.value.kind == kind) and says in str(e.value) and len(str(e.value)) < 500 and "Traceback" not in str(e.value)
    assert TC.small(tmp_path, late="os.write(2, b'{\"failed\": \"words\"}') and 1")["late"] == 1               # words beside a good reply are kept nowhere
    for code in (0, 7):                                                       # the same without the checks in words: the program ends itself after "ready"
        with pytest.raises(G.GuardFailed) as e:
            TC.small(tmp_path, late=f"libc._exit({code})", without=("checks",))
        assert e.value.kind in ("program", "reply"), code


def test_what_one_call_did_is_not_seen_by_the_next(tmp_path):
    body = "EARLY = [look('/work/x'), look('/program/x'), c_open('/work/x', 0) >= 0]"
    for tried in ("c_open('/work/x', 0o102)", "libc.syscall(29, 5, 100, 0o1666)", "libc.syscall(319, b'x', 0)"):
        with pytest.raises(G.GuardFailed, match="SIGSYS"):
            TC.small(tmp_path, tried)
        assert TC.small(tmp_path, body)["early"] == [None, None, False]


# ---- what can be learned, said openly -----------------------------------------------------------------------------------------------------------------------------
def test_FACT_the_time_of_day_can_be_learned_while_loading(tmp_path):
    """Not closed. The kernel notes at each file when it was made, and asking a file for that is allowed while the program loads. It tells when the process was started, nothing about the cube."""
    body = "s = ctypes.create_string_buffer(144)\nlibc.stat(b'/program/data.txt', s)\nEARLY = int.from_bytes(s.raw[104:112], 'little')"
    assert abs(TC.small(tmp_path, body)["early"] - time.time()) < 60


def test_FACT_a_pinned_file_that_was_left_open_can_still_be_read(tmp_path):
    """Opening ends with "ready"; reading an open handle does not. Only pinned files and the Python library can have been opened."""
    body = "H, B = c_open('/program/data.txt'), ctypes.create_string_buffer(6)"
    assert TC.small(tmp_path, body, late="[R(H, B, 6), B.raw.decode()]")["late"] == [6, "pinned"]


def test_FACT_the_planning_result_is_all_it_knows_about_the_cube(cb):  # noqa: F811
    """The process must know the solver's solution, or it could not compile it. Turned round, that is the state that was read. ``read_state`` in the same input adds nothing to it. If the reading is right,
    this is the true state: learned from the pictures, which is what a camera is for. What it must not know is the state when the reading is WRONG, and how the scramble was turned."""
    from rubiknetic.cube_logic import SOLVED, invert, parse
    from rubiknetic.cube_solve.facelets import cubie_to_facelets
    r = RC.result(cb, 10)["result"]
    assert "".join(cubie_to_facelets(SOLVED.apply_all(invert(parse(r["solver"]["solution"]))))) == r["read_state"]


def test_a_solution_in_another_place_is_not_compiled(cb, tmp_path):  # noqa: F811
    """The caller's check lets the word "solution" through, because a planning result has one. A second one is refused inside, before anything is compiled."""
    d = RC.result(cb, 2)
    for bad in ({**d, "solution": "R U"}, {**d, "result": {**d["result"], "solution": "R U"}}, {**d, "result": {**d["result"], "plan": {**d["result"]["plan"], "solution": "R U"}}}):
        with pytest.raises(G.GuardFailed, match="ReadingPlanRefused"):
            G.call("compile_plan", [CR.canon(bad)], TC.program(tmp_path), LIMITS)


def test_no_program_file_names_a_draw_of_g6():
    """Lists, seeds and the generator stay outside: with a seed and the generator, a program could find the scramble that fits the reading."""
    text = {f: (TC.REPO / f).read_text(encoding="utf-8") for f in TC.FILES}
    assert not [f for f in text if "g6_draws" in Path(f).name or "scramble" in Path(f).name or "trial" in Path(f).name]
    seed = re.compile(r"(?<![\d.])[1-9]?52\d{3}(?![\d.])")                      # 52000 to 52999, and the draws that belong to them (such a seed plus a multiple of 100,000)
    assert seed.search("seed 52200,") and seed.search("752200") and not seed.search("0.52200")
    assert {f: seed.findall(t)[:3] for f, t in text.items() if seed.search(t)} == {}
