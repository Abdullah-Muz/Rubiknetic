"""Reviewer's own checks of 042e39d0 (one window) and 5ea8a3f8 (memory halt): stand-ins and the real guard with a toy; no MuJoCo, planner, compiler or simulation. "finding" passes as long as the weakness is there.
No process here has a name that the aiming launcher looks for."""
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

TOOLS = Path(os.environ.get("G6_TOOLS", "/mnt/c/dev/Rubiknetic_wt_g6_offline_tools")) / "experiments/D49_g6_offline"
sys.path[:0] = [str(TOOLS), str(TOOLS.parents[1] / "src")]
import g6_compile_long as L  # noqa: E402
import g6_interruptions as IN  # noqa: E402

ONE, G = L.ONE, L.GU
BARRIERS = pytest.mark.skipif(bool(G.barriers_missing()), reason="this machine does not give the barriers")
ENV = {**os.environ, "PYTHONPATH": f"{TOOLS}:{TOOLS.parents[1] / 'src'}"}


def until(f, seconds=20.0):
    end = time.monotonic() + seconds
    while not (r := f()):
        assert time.monotonic() < end, "too long"
        time.sleep(0.02)
    return r


def state(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[0]
    except OSError:
        return "gone"


# ---- A: the window ---------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.fixture
def d(tmp_path, monkeypatch):
    for x in (L, ONE):
        monkeypatch.setattr(x, "RESULTS", tmp_path / "results")
        monkeypatch.setattr(x, "RAW", tmp_path / "raw")
    monkeypatch.setattr(ONE, "LOCKS", tmp_path)
    monkeypatch.setattr(L, "approval_problems", lambda p: [])
    (tmp_path / "results").mkdir()
    return tmp_path


def test_a_second_start_beside_a_running_try_leaves_no_trace_and_a_hard_end_frees_the_lock(d):
    began = d / "results/g6_long_compile-880021_1.json"
    began.write_text(json.dumps({"approval": "P-999", "result": "BEGUN, NO END"}))
    code = f"import sys, time\nsys.modules['mujoco'] = None\nfrom pathlib import Path\nimport g6_compile_one as ONE\nONE.LOCKS = Path({str(d)!r})\nwith ONE.only_one('step'):\n    print('x', flush=True)\n    time.sleep(60)\n"
    p = subprocess.Popen([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE, env=ENV)
    try:
        assert p.stdout.readline() == b"x\n"
        for argv in (["--sequence"], ["--step", "compile-880021"], ["--kept", "compile-880021_1"]):
            assert L.main(["--model", "/nowhere", "--approval", "P-999", *argv]) == 43
        assert [f.name for f in (d / "results").iterdir()] == [began.name] and L.tried_before("compile-880021", "P-999", True) == []
        p.kill(), p.wait()
        assert ONE.at_work() == ""
        with ONE.only_one("sequence"):
            pass
    finally:
        p.kill(), p.wait(), p.stdout.close()


def test_a_signal_while_the_plan_is_written_no_longer_loses_it(d, monkeypatch):
    real, n = os.replace, [0]

    def replace(a, b):
        n[0] += 1
        if n[0] == 1:
            raise ONE.Stopped("SIGHUP")
        return real(a, b)
    monkeypatch.setattr(ONE.os, "replace", replace)
    said = {"approval": "P-999", "inside_sha256": G.CHILD_SHA256, "list_sha256": G.sha256(L.CS.LIST)}
    out = d / "results/g6_long_compile-880021_1.json"
    assert L.attempt("compile-880021", said, out, d / "raw/compile-880021_1.json", lambda tell: ({"a": 1}, {}), None, lambda t: t) == 42
    assert L.unjudged("compile-880021") == "compile-880021_1" and json.loads(out.read_text())["kept"]["written"] == "at a later try"


def test_finding_the_second_time_the_same_command_does_not_say_report(d, monkeypatch, capsys):
    ok = {"inside_sha256": G.CHILD_SHA256, "list_sha256": G.sha256(L.CS.LIST), "approval": "P-999"}
    for s in ("compile-880021", "compile-880020"):
        (d / f"results/g6_long_{s}_1.json").write_text(json.dumps({**ok, "exit_code": 0, "result": "COMPILED"}))

    def measured(argv):
        f = d / "results/g6_long_gaps-880021_1.json"
        if f.exists():
            assert L.tried_before("gaps-880021", "P-999", True)                                  # what the real step would say
            return 43
        f.write_text(json.dumps({**ok, "exit_code": 54, "result": "NOT MEASURED"}))
        return 54
    monkeypatch.setattr(L, "start_step", measured)
    assert L.sequence(Path("/m"), "P-999") == 54 and L.REPORT.strip() in capsys.readouterr().out
    assert L.sequence(Path("/m"), "P-999") == 43 and "report" not in capsys.readouterr().out.lower()


def test_finding_time_used_up_and_our_own_errors_do_not_say_report_either():
    assert not {L.NOT_FINISHED, L.PROGRAM_ERROR} & set(L.LOOK_FIRST)
    assert "report" not in (TOOLS / "g6_run_b.py").read_text(encoding="utf-8").lower()


def fake(proc: Path, pid: int, cmd: str, cwd: str, parent=1):
    (proc / str(pid)).mkdir(parents=True)
    (proc / str(pid) / "cmdline").write_bytes(cmd.replace(" ", "\0").encode())
    (proc / str(pid) / "status").write_text(f"PPid:\t{parent}\n")
    os.symlink(cwd, proc / str(pid) / "cwd")


def test_finding_whoever_only_reads_such_a_file_stops_the_sequence_too(tmp_path):
    fake(tmp_path, 11, "bash -c python3 count.py /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/run.py", "/home/x")       # some agent looks at a file for a second
    fake(tmp_path, 12, "python3 run.py", "/home/x/another_project")
    fake(tmp_path, 13, "python3 -m pytest test_run.py", "/mnt/c/dev/Rubiknetic")
    assert [x for x in ONE.other_programs(tmp_path)] == ["another program of this project runs: run.py (process 11)"]


# ---- B: the memory halt ------------------------------------------------------------------------------------------------------------------------------------------------
TOY = "def finish_reading(views):\n    n = 0\n    for _ in range(views[0]['work']):\n        n += 1\n    return {'fields': {'n': n}, 'raw': {}}\ndef prepare():\n    return {'finish_reading': finish_reading}\n"
WORKER = """
import json, sys
from pathlib import Path
sys.modules["mujoco"] = None
import g6_guard as G
d = Path(sys.argv[1])
try:
    r = {"n": G.call("finish_reading", [[{"work": 80_000_000}]], G.Program("toy", G.pinned(["toy.py"], d), disk=True), G.Limits(60, 400)).reply["fields"]["n"]}
except G.GuardFailed as e:
    r = {"failed": e.kind, "text": str(e)}
(d / "answer.json").write_text(json.dumps(r))
"""


@pytest.fixture
def solve(tmp_path):
    (tmp_path / "toy.py").write_text(TOY)
    w = subprocess.Popen([sys.executable, "-B", "-c", WORKER, str(tmp_path)], env=ENV)
    free = []
    m = IN.MemoryWatch(tmp_path / "run", mem_available=lambda: free.pop(0) if free else 9.0, pids=lambda: [w.pid] if w.poll() is None else [], log=lambda s: None)
    m.begin("e", "t", 1)
    yield w, m, free
    w.poll() is None and w.kill()
    w.wait()


@BARRIERS
def test_bound_comes_only_after_the_order_to_end_with_the_worker(solve):
    """From its first moment on: whenever the kernel shows ``bound``, the death of the worker ends the process, halted or not."""
    w, m, _ = solve
    g = until(lambda: IN.guarded([w.pid]))[0]
    while not g["bound"]:
        now = IN.guarded([w.pid])
        g = now[0] if now else g
    os.kill(g["pid"], signal.SIGSTOP)                                                     # in the very first moment in which it is allowed
    w.kill(), w.wait()
    until(lambda: state(g["pid"]) in ("gone", "Z"), 3)
    text = (TOOLS / "g6_guard_child.py").read_text(encoding="utf-8")
    last = text.rindex('need(prctl_int(PR_GET_PDEATHSIG) == 9')
    calls = [text.index(x, text.index("def filter_calls") + 20) for x in ("filter_calls((), {}, CLOCKS, ALLOW)", "filter_calls(WORK + READ_ONLY")]
    assert last < min(calls)                                                             # the order is asked for once more before the first filter


@BARRIERS
def test_finding_a_memory_kill_that_hits_the_compiler_is_our_failure(solve, tmp_path):
    w, m, free = solve
    g = until(lambda: [x for x in IN.guarded([w.pid]) if x["bound"]])[0]
    free.append(2.5)
    m.tick()
    os.kill(g["pid"], signal.SIGKILL)                                                     # what the kernel does when memory runs out: it takes the larger one
    w.wait(timeout=20)
    r = json.loads((tmp_path / "answer.json").read_text())
    assert w.returncode == 0 and r["failed"] == "barrier" and "SIGKILL" in r["text"]         # the worker lives on and writes a failed start
    b = {"boot_id": "a", "oom_kill": 1}
    window = [{"free_gb": 0.9, "swap_free_gb": 0.0, "oom_kill": 1, "own_gb": 1.0, "act": "run"}]
    ask = lambda **k: IN.cause(b, {**b, "oom_kill": 2}, seen_by_runner=True, window=window, paused_s=0.0, planned_peak_gb=0.98, own_peak_gb=1.0, **k)[0]  # noqa: E731
    assert ask(killed=True, exit_signal=9) == "external" and ask(killed=False, python_error="GuardFailed: " + r["text"]) == "internal"


def test_finding_a_halted_compiler_that_is_missed_at_resume_stays_halted(tmp_path, monkeypatch):
    sent, free, seen = [], [1.5, 7.0, 9.0, 9.0], [True, True, False, True, True]
    monkeypatch.setattr(IN, "guarded", lambda pids, proc=None: [{"pid": 12, "gb": 0.5, "halted": len(sent) > 1, "bound": True}] if seen.pop(0) else [])
    m = IN.MemoryWatch(tmp_path / "run", mem_available=lambda: free.pop(0), pids=lambda: [11], kill=lambda p, s: sent.append((p, s.name)), log=lambda s: None)
    m.begin("e", "t", 1)
    assert [m.tick() for _ in range(4)] == ["pause", "resume", "run", "run"]
    assert sent == [(11, "SIGSTOP"), (12, "SIGSTOP"), (11, "SIGCONT")] and m.readings[-1]["guarded"][0]["halted"]      # seen in the record, and nobody continues it


def test_counting_the_compiler_can_turn_an_outside_stop_into_our_fault():
    b = {"boot_id": "a", "oom_kill": 1}
    ask = lambda own: IN.cause(b, b, runner_stop=True, stop_reason=IN.STOP_MEMORY, free_log_gb=[0.8], seen_by_runner=True, paused_s=0.0, planned_peak_gb=1003 / 1024, own_peak_gb=own)[0]  # noqa: E731
    assert ask(0.6) == "external" and ask(0.6 + 0.9) == "internal"                         # worker alone; with a compiler of 0.9 GB, which its own limit allows


def test_between_3_and_6_gb_the_next_look_is_30_seconds_away(tmp_path):
    m = IN.MemoryWatch(tmp_path / "run", mem_available=lambda: 1.0, pids=lambda: [])
    m.free = 4.0
    assert m.interval() == 30
    m.free = 2.9
    assert m.interval() == 5
