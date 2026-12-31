"""The runner's memory rule and the guarded process inside a solve: counted, halted, continued and ended with its worker. Real small processes with the real guard and a toy in the place of the compiler; the free
memory is made up. Neither MuJoCo, planner, compiler nor simulation."""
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

import g6_guard as G  # noqa: E402
import g6_interruptions as IN  # noqa: E402

BARRIERS = pytest.mark.skipif(bool(G.barriers_missing()), reason="this machine does not give the barriers")
TOY = """
KEEP = []
def finish_reading(views):
    KEEP.append(bytearray(b"x" * (150 << 20)))
    n = 0
    for _ in range(views[0]["work"]):
        n += 1
    return {"fields": {"n": n}, "raw": {}}
def prepare():
    return {"finish_reading": finish_reading}
"""
WORKER = """
import json, sys
from pathlib import Path
sys.modules["mujoco"] = None
import g6_guard as G
d = Path(sys.argv[1])
p = G.Program("toy", G.pinned(["toy.py"], d), disk=sys.argv[3] == "disk")
try:
    a = G.call("finish_reading", [[{"work": int(sys.argv[2])}]], p, G.Limits(float(sys.argv[4]), 400))
    r = {"n": a.reply["fields"]["n"], "seconds": a.seconds, "halted": a.halted}
except G.GuardFailed as e:
    r = {"failed": e.kind}
(d / "part").write_text(json.dumps(r))
(d / "part").rename(d / "answer.json")
"""
WORK = 60_000_000                                                     # some seconds


def state(pid: int) -> str:
    try:
        return Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[0]
    except OSError:
        return "gone"


def until(f, seconds=25.0):
    end = time.monotonic() + seconds
    while not (r := f()):
        assert time.monotonic() < end, "too long"
        time.sleep(0.02)
    return r


@pytest.fixture
def solve(tmp_path):
    """(worker process, watch, list from which the watch reads the free memory)"""
    (tmp_path / "toy.py").write_text(TOY)
    left = []

    def begin(work=WORK, kind="disk", seconds=40.0):
        w = subprocess.Popen([sys.executable, "-B", "-c", WORKER, str(tmp_path), str(work), kind, str(seconds)], cwd=Path(G.__file__).parent, env={**os.environ, "PYTHONPATH": str(Path(G.__file__).parent)})
        free: list = []
        watch = IN.MemoryWatch(tmp_path / "run", mem_available=lambda: free.pop(0) if free else 9.0, pids=lambda: [w.pid] if w.poll() is None else [], log=lambda s: None)
        watch.begin("e", "t", 1)
        left.append(w)
        return w, watch, free
    yield begin
    for w in left:
        w.poll() is None and w.kill()
        w.wait()


def bound(w):
    return until(lambda: [g for g in IN.guarded([w.pid]) if g["bound"]])[0]["pid"]


@BARRIERS
@pytest.mark.parametrize("kind", ["disk", "no disk"])
def test_it_is_counted_halted_and_continued_with_its_worker_and_the_answer_is_the_same(solve, tmp_path, kind):
    w, watch, free = solve(kind=kind, seconds=12.0)
    inner = bound(w)
    until(lambda: IN.guarded([w.pid])[0]["gb"] > 0.14)
    alone = IN.own_memory_gb([w.pid])
    free += [8.0, 1.9, 3.0, 6.5, 9.0]
    assert watch.tick() == "run"
    r = watch.readings[-1]
    assert [g["pid"] for g in r["guarded"]] == [inner] and not r["guarded"][0]["halted"] and r["pids"] == [w.pid] and r["own_gb"] > alone + 0.14
    assert watch.tick() == "pause"
    until(lambda: (state(w.pid), state(inner)) == ("T", "T"), 2)
    used = G._processor_s(inner)
    time.sleep(14.0 if kind == "disk" else 1.0)                              # longer than its limit of 12 s: a halt is no time used
    assert watch.tick() == "paused" and watch.readings[-1]["guarded"][0]["halted"] and G._processor_s(inner) == used
    assert watch.tick() == "resume"
    until(lambda: (tmp_path / "answer.json").exists(), 40)
    a = json.loads((tmp_path / "answer.json").read_text())
    assert a.get("n") == WORK and a["halted"] >= (13 if kind == "disk" else 0.5) and a["seconds"] < 12, a
    until(lambda: w.poll() is not None)
    assert watch.tick() == "run" and watch.readings[-1]["guarded"] == [] and state(inner) == "gone"
    log = IN._lines(tmp_path / "run_interruptions" / IN.MEMORY_LOG)
    assert [x["guarded"][0]["halted"] for x in log[1:5]] == [False, False, True, True]               # what a reader finds afterwards


@BARRIERS
@pytest.mark.parametrize("halted", [True, False])
@pytest.mark.parametrize("who", ["the runner ends the solve", "the worker is killed"])
def test_nothing_stays_behind(solve, tmp_path, halted, who):
    w, watch, free = solve()
    inner = bound(w)
    if halted:
        free.append(1.5)
        assert watch.tick() == "pause"
        until(lambda: state(inner) == "T", 2)
    if who == "the worker is killed":
        w.kill()
    else:
        free.append(0.5)
        assert watch.tick() == "stop" and watch.facts()["stop_reason"] == "memory"
    assert w.wait(timeout=5) == -9
    until(lambda: state(inner) in ("gone", "Z"), 3)
    assert not (tmp_path / "answer.json").exists()                             # no record of a failed start


def test_the_worker_is_ended_before_its_guarded_process(monkeypatch, tmp_path):
    sent, free = [], [1.5, 1.5, 7.0, 0.5]
    inner = [{"pid": 12, "gb": 0.5, "halted": False, "bound": False}]
    monkeypatch.setattr(IN, "guarded", lambda pids, proc=None: [dict(g) for g in inner])
    w = IN.MemoryWatch(tmp_path / "run", mem_available=lambda: free.pop(0), pids=lambda: [11], kill=lambda p, s: sent.append((p, s.name)), log=lambda s: None)
    w.begin("e", "t", 1)
    assert w.tick() == "pause" and sent == [(11, "SIGSTOP")]                   # it is still starting: halted now, it could stay behind
    inner[0]["bound"] = True
    assert w.tick() == "paused" and sent[1:] == [(12, "SIGSTOP")]             # as soon as it may be
    inner[0]["halted"] = True
    assert w.tick() == "resume" and sent[2:] == [(11, "SIGCONT"), (12, "SIGCONT")]
    assert w.tick() == "stop" and sent[4:] == [(11, "SIGKILL"), (12, "SIGKILL")]


def fake(proc: Path, pid: int, parent: int, cmd: str, filters: int, state_="S", mb=500):
    (proc / str(pid)).mkdir(parents=True)
    (proc / str(pid) / "stat").write_text(f"{pid} (python (x) y) {state_} {parent} 1 1")
    (proc / str(pid) / "cmdline").write_bytes(cmd.replace(" ", "\0").encode())
    (proc / str(pid) / "status").write_text(f"Name:\tpython\nVmSize:\t{mb * 1024} kB\nVmRSS:\t{mb * 1024} kB\nVmSwap:\t0 kB\nSeccomp:\t{2 if filters else 0}\nSeccomp_filters:\t{filters}\n")


def test_only_guarded_processes_of_our_own_workers_are_taken(tmp_path):
    run, child = "python3 -B worker.py", "python3 -S -B /x/g6_guard_child.py"
    for n in (7, 8):
        fake(tmp_path, n, 1, run, 1)
    fake(tmp_path, 20, 7, child, 2)                                           # ours
    fake(tmp_path, 21, 7, child, 1, "T")                                      # ours; only the filter that the whole machine has: still starting
    fake(tmp_path, 22, 7, "python3 -c resource_tracker", 1)
    fake(tmp_path, 23, 8, child, 2)                                           # of another worker
    fake(tmp_path, 24, 1, child, 2)                                           # of nobody
    got = IN.guarded([7], tmp_path)
    assert [(g["pid"], g["bound"], g["halted"], g["gb"]) for g in got] == [(20, True, False, 0.488), (21, False, True, 0.488)]
    assert IN.guarded([], tmp_path) == [] == IN.guarded([99], tmp_path)


def test_a_guarded_process_that_takes_far_too_much_is_our_own_fault():
    """513 MiB of the worker at the start, 528 MiB of the compiler in run A; planned are 1,003 MiB for a short solve."""
    b = {"boot_id": "a", "oom_kill": 1}
    window = [{"free_gb": 1.5, "swap_free_gb": 0.0, "oom_kill": 1, "own_gb": 1.0, "act": "run"}]
    ask = lambda mib: IN.cause(b, {**b, "oom_kill": 2}, killed=True, exit_signal=9, seen_by_runner=True, window=window, paused_s=0.0, planned_peak_gb=1003 / 1024, own_peak_gb=mib / 1024)[0]  # noqa: E731
    assert ask(513 + 528) == "external" and ask(513 + 1000) == "internal"


def test_in_a_solve_the_guard_does_not_judge_the_memory_of_the_machine_itself(monkeypatch):
    """Runs A and B have no runner, so there the guard's caller halts and ends (``Pause``). In a solve that would turn an outside shortage into a failed start; there the runner's rule decides alone."""
    seen = []
    monkeypatch.setattr(G, "call", lambda *a, **k: seen.append(k) or G.Answer({"known": True, "raw": {}}, 1.0, 1.0))
    monkeypatch.setattr(G.RunGuarded, "_checked", staticmethod(lambda plan, raw: plan))
    run = G.make_run_guarded(None, None, compiler=(None, None))
    run("compile_plan", [b"{}"]), run("read_view", [b"{}", [b"x"]])
    assert seen == [{}, {}]


def test_one_that_is_still_halted_goes_on_at_the_next_normal_reading(tmp_path, monkeypatch):
    """Review 267d8fa6, B2: one failed look into the kernel's tables, just when the pause ended."""
    sent, free, seen = [], [1.5, 7.0, 9.0, 9.0], [True, True, False, True, True]
    halted = lambda: [s for p, s in sent if p == 12][-1:] == ["SIGSTOP"]  # noqa: E731
    monkeypatch.setattr(IN, "guarded", lambda pids, proc=None: [{"pid": 12, "gb": 0.5, "halted": halted(), "bound": True}] if seen.pop(0) else [])
    m = IN.MemoryWatch(tmp_path / "run", mem_available=lambda: free.pop(0), pids=lambda: [11], kill=lambda p, s: sent.append((p, s.name)), log=lambda s: None)
    m.begin("e", "t", 1)
    assert [m.tick() for _ in range(4)] == ["pause", "resume", "run", "run"]
    assert sent == [(11, "SIGSTOP"), (12, "SIGSTOP"), (11, "SIGCONT"), (12, "SIGCONT")]                                # and not again when it runs
