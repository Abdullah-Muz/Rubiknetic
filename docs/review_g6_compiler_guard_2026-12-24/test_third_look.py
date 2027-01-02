"""Reviewer's third look, g6-offline-tools at 00c915b4 (2026-12-25): the clock, gettid, the timer, private names. UNSCORED. Run with G6_TREE pointing at that worktree.
Toy programs only: neither MuJoCo nor the planner is loaded, here or in a child process. ``OPEN``: passes while the gap exists."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

TREE = Path(os.environ["G6_TREE"])
for f in ("experiments/D49_g6_offline", "src"):
    sys.path.insert(0, str(TREE / f))

import g6_compiler_start as ST  # noqa: E402
import g6_guard as G  # noqa: E402
import test_d49_compiler_guard as TC  # noqa: E402

# everything is prepared while loading; afterwards only the kernel is asked, without the checks in Python
ASK = '''
libc.syscall.restype = ctypes.c_long
libc.__errno_location.restype = ctypes.POINTER(ctypes.c_int)
B = ctypes.create_string_buffer(256)
PB = ctypes.addressof(B)
A = [ctypes.c_long(x) for x in (0, 0, 0, 0, 0, 0)]
CALL, ERR = libc.syscall, libc.__errno_location
def ask(n, *a):
    """(answer, reason, was anything written)"""
    ctypes.memset(PB, 0, 256)
    r = CALL(ctypes.c_long(n), *[ctypes.c_long(PB if x == "B" else x) for x in a])
    return [r, ERR()[0] if r < 0 else 0, any(B.raw)]
'''
BARE = {"without": ("checks",)}


def late(tmp_path, body, early="", **k):
    return TC.small(tmp_path, ASK + early, body, **{**BARE, **k})


# ---- 1. the clock ----------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("which", [*range(12), -2, -6, 1000])
def test_no_clock_number_answers_after_ready(tmp_path, which):
    r = late(tmp_path, f"ask(228, {which}, 'B')", f"EARLY = ask(228, 1, 'B')")
    assert r["early"][0] == 0 and r["early"][2] and r["late"] == [-1, 1, False]


@pytest.mark.parametrize("call, quiet", [("96, 'B', 0", True), ("201, 'B'", True), ("201, 0", True), ("229, 1, 'B'", False), ("230, 1, 0, 'B', 0", False), ("35, 'B', 0", False), ("100, 'B'", False), ("98, 0, 'B'", False), ("99, 'B'", False),
                                         ("159, 'B'", False), ("305, 0, 'B'", False), ("36, 0, 'B'", False), ("38, 0, 'B', 0", False), ("222, 1, 0, 'B'", False), ("283, 1, 0", False), ("7, 0, 0, 1", False), ("270, 0, 0, 0, 0, 'B', 0", False),
                                         ("128, 'B', 0, 'B', 8", False), ("232, 0, 'B', 1, 1", False), ("5, 0, 'B'", False), ("4, 0, 'B'", False), ("332, 0, 0, 0, 0, 'B'", False), ("298, 'B', 0, -1, -1, 0", False), ("103, 10, 0, 0", False),
                                         ("425, 1, 'B'", False), ("0x400000e4, 1, 'B'", False)],
                         ids=["gettimeofday", "time", "time to nowhere", "clock_getres", "clock_nanosleep", "nanosleep", "times", "getrusage", "sysinfo", "adjtimex", "clock_adjtime", "getitimer", "setitimer", "timer_create", "timerfd", "poll",
                              "pselect", "sigtimedwait", "epoll_wait", "fstat", "stat", "statx", "perf_event_open", "syslog", "io_uring", "x32 clock_gettime"])
def test_no_other_call_tells_the_time_after_ready(tmp_path, call, quiet):
    if quiet:
        assert late(tmp_path, f"ask({call})")["late"] == [-1, 1, False]
    else:
        with pytest.raises(G.GuardFailed, match="SIGSYS"):
            late(tmp_path, f"ask({call})")


@pytest.mark.parametrize("call", ["229, 1, 'B'", "230, 1, 0, 'B', 0", "35, 'B', 0", "100, 'B'", "98, 0, 'B'", "305, 0, 'B'", "222, 1, 0, 'B'", "283, 1, 0", "38, 0, 'B', 0"])
def test_while_loading_the_three_clock_calls_are_the_only_new_ones(tmp_path, call):
    """No timer can be set up while loading that would go off, or be read, after "ready"."""
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        TC.small(tmp_path, ASK + f"EARLY = ask({call})", **BARE)


def test_the_librarys_own_ways_and_the_time_instruction(tmp_path):
    """vDSO: libc's clock_gettime and gettimeofday go through it first; time() reads the emptied page and says 0 even while loading. rdtsc: machine code that lies in no library here would have to be made, and that ends the process; the switch itself is read back."""
    early = "TIME, GTOD, CGT = libc.time, libc.gettimeofday, libc.clock_gettime\nEARLY = [CGT(1, B), GTOD(B, None), TIME(None)]"
    r = late(tmp_path, "[CGT(1, B), CGT(0, B), CGT(7, B), GTOD(B, None), TIME(None)]", early)
    assert r["early"] == [0, 0, 0] and r["late"][:4] == [-1, -1, -1, -1] and r["late"][4] in (-1, 0)
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        late(tmp_path, "ask(10, PB & ~4095, 4096, 5)")                       # memory may not be made executable, so no instruction of one's own


def test_python_has_no_clock_in_either_phase(tmp_path):
    r = late(tmp_path, "[time.time(), time.monotonic(), time.perf_counter_ns()]", "import time, datetime\nEARLY = [time.time(), time.monotonic_ns(), datetime.datetime.now().year]")
    assert r["early"][:2] == [0.0, 0] == r["late"][:2] and r["early"][2] >= 2026          # datetime is C code: it has the real time while loading, as other C code; the page says "Python's own clocks stand still"
    r = late(tmp_path, "[datetime.datetime.now().year]", "import datetime")
    assert r["late"] == [1970]


def test_the_count_is_asked_before_the_input_goes(tmp_path):
    for early in ("W(1, b'\\0ready\\0\\0', 8)\nwhile True: pass",):            # one filter only
        with pytest.raises(G.GuardFailed, match="the filter that closes the files is not on"):
            TC.small(tmp_path, early)
    assert late(tmp_path, "[bytes(raw_seen)[:2].decode(), ask(228, 1, 'B')[0]]", "raw_seen = b'{}'")["late"] == ["{}", -1]


def test_a_filter_of_ones_own_in_the_place_of_the_second_one_is_caught_now(tmp_path):
    own = '''
import struct
import __main__ as M
def own():
    raw = ctypes.create_string_buffer(struct.pack("HBBI", 6, 0, 0, 0x7FFF0000))
    prog = ctypes.create_string_buffer(struct.pack("HxxxxxxP", 1, ctypes.addressof(raw)))
    assert libc.prctl(22, 2, prog, 0, 0) == 0
M.close_files = own
'''
    with pytest.raises(G.GuardFailed, match="the clock stands still"):
        TC.small(tmp_path, own)


# ---- 2. gettid ---------------------------------------------------------------------------------------------------------------------------------------------------------
def test_gettid_gives_nothing_and_its_neighbours_still_end_it(tmp_path):
    assert late(tmp_path, "ask(186)", "EARLY = ask(186)") == {"meta": {"moves": ""}, "ops": [], "fail": None, "early": [-1, 1, False], "late": [-1, 1, False]}
    for n in (39, 110, 102, 200, 234, 218, 273, 203):                          # getpid getppid getuid tkill tgkill set_tid_address set_robust_list sched_setaffinity
        with pytest.raises(G.GuardFailed, match="SIGSYS"):
            late(tmp_path, f"ask({n}, 0, 0, 0)")


@pytest.mark.parametrize("when", ["early", "late"])
def test_a_program_that_wants_to_end_itself_still_ends(tmp_path, when):
    """abort() asks for gettid first. The quiet answer must not let the program go on after it."""
    with pytest.raises(G.GuardFailed, match="SIGSYS") as e:
        TC.small(tmp_path, "libc.abort()\nEARLY = 'went on'") if when == "early" else late(tmp_path, "STOP()", "STOP = libc.abort")
    assert "ends itself" in str(e.value) and "call 39 (getpid)" in str(e.value) or "log does not say which" in str(e.value)          # the kernel drops lines after about ten deaths in five seconds, as in this file


def test_no_second_thread_so_two_equal_numbers_cannot_meet(tmp_path):
    for call in ("56, 0x10f00, 0, 0, 0, 0", "435, 'B', 88", "57", "58"):
        for r in ("early", "late"):
            with pytest.raises(G.GuardFailed, match="SIGSYS"):
                TC.small(tmp_path, ASK + f"EARLY = ask({call})", **BARE) if r == "early" else late(tmp_path, f"ask({call})")


# ---- 3. Python's lock after "ready" -----------------------------------------------------------------------------------------------------------------------------
def test_pythons_lock_is_given_back_and_taken_again_after_ready(tmp_path):
    """C code that lets Python's lock go and takes it back, as the way into and out of a callback does: no call to the kernel is wanted that is not allowed. MuJoCo's own callback was not tried."""
    r = TC.small(tmp_path, "import zlib\nBIG = bytes(10 ** 6)", "[zlib.crc32(BIG) for _ in range(200)][0]")
    assert r["late"] > 0


def test_FACT_a_c_function_made_by_ctypes_is_not_possible(tmp_path):
    """Not the way MuJoCo's Python part does it (pybind11). No program on the list makes one."""
    with pytest.raises(G.GuardFailed, match="SIGSYS"):
        TC.small(tmp_path, "F = ctypes.CFUNCTYPE(ctypes.c_int)(lambda: 0)")


# ---- 5. private names --------------------------------------------------------------------------------------------------------------------------------------------------
NAMES = ("Secret_Flange-B2.stl", "geheim teil.stl", "Hülse.stl", "ab.stl", "kunde.v2.obj")


@pytest.fixture
def clean(tmp_path):
    xml = tmp_path / f"{ST.MODEL}.xml"
    (tmp_path / "third_party_cad/robot/customer_x").mkdir(parents=True)
    xml.parent.mkdir(parents=True)
    xml.write_text('<mujoco><compiler meshdir="../customer_x"/><asset>' + "".join(f'<mesh name="inner_{i}_part" file="{n}"/>' for i, n in enumerate(NAMES)) + "</asset></mujoco>", encoding="utf-8")
    xml.with_name(f"{Path(ST.MODEL).name}_gripper_calibration.json").write_text("{}")
    for i, n in enumerate(NAMES):
        (tmp_path / "third_party_cad/robot/customer_x" / n).write_text(f"mesh {i}")
    d = {"files": {}, "private": [{"name": f"private_{i:02d}", "sha256": G.sha256(f), "kb": 0} for i, f in enumerate(ST.model_files(tmp_path), 1)]}
    files = ST.places(d, tmp_path)
    return lambda text: ST.clean(text, d, files, tmp_path)


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("form", ["Error opening file '/program/third_party_cad/robot/customer_x/{}'", "Error opening file '{}': no such file", "mesh '{}' is flat", "{}", "at {}, line 3", "cannot read customer_x/{}"])
def test_a_whole_file_name_is_replaced_in_every_sentence(clean, name, form):
    out = clean(form.format(name))
    assert name not in out and Path(name).stem not in out.replace("Error", "") or name == "ab.stl" and "ab.stl" not in out, out


def test_mesh_names_and_paths_are_replaced(clean, tmp_path):
    out = clean(f"mesh 'inner_1_part' in {tmp_path}/x, /home/somebody/y, /mnt/c/Users/somebody/z")
    assert "inner_1_part" not in out and "somebody" not in out and str(tmp_path) not in out


def test_OPEN_a_name_that_was_cut_off_or_a_folder_alone_stays(clean):
    """The guard cuts a message after 400 or 600 letters, before the names are replaced. A cut name is no name any more for the replacement."""
    assert "Secret_Flan" in clean("Error opening file 'Secret_Flan") and "customer_x" in clean("no folder customer_x here")


def test_the_words_of_a_dying_process_are_not_in_what_a_record_keeps(tmp_path):
    import traceback
    line = b"libc++abi: cannot read Secret_Flange-B2.stl\n"
    try:
        TC.small(tmp_path, f"W(2, {line!r}, {len(line)})\nlibc.abort()")
        pytest.fail("went on")
    except G.GuardFailed as e:
        assert "Secret_Flange" in e.said and "Secret_Flange" not in str(e) + repr(e) + traceback.format_exc() + json.dumps(e.args)


def test_OPEN_an_error_in_python_form_still_carries_a_name_into_a_solves_record(tmp_path):
    """The page says so (section 6, open for stage 4)."""
    with pytest.raises(G.GuardFailed, match="Secret_Flange"):
        TC.small(tmp_path, "raise ValueError('Error opening file Secret_Flange-B2.stl')")


# ---- 4. the new files ----------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_solver_brings_no_scramble_no_file_and_no_chance():
    import ast
    d = json.loads(ST.LIST.read_text(encoding="utf-8"))["files"]
    for n in ST.LATE:
        t = ast.parse((TREE / n).read_text(encoding="utf-8"))
        named = {a.name for x in ast.walk(t) if isinstance(x, ast.Import) for a in x.names} | {x.module for x in ast.walk(t) if isinstance(x, ast.ImportFrom)}
        assert n in d and named <= {"__future__", "itertools", "time", "dataclasses", "math", "numpy", "collections", "typing", "cube_logic.cubie", "cube_logic.notation"}, named
        assert not {x.func.id for x in ast.walk(t) if isinstance(x, ast.Call) and isinstance(x.func, ast.Name)} & {"open", "exec", "eval", "__import__"}
    assert d[ST.GENERATOR] == G.sha256(ST.INSTEAD)
