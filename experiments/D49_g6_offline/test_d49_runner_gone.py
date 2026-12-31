"""P-229: the runner dies while a worker returns its tour. No Python process is started here; the runner is made up. The same with real processes: case (f) of test_d49_camera_processes.py, which runs
only on a written reason."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import multiprocessing  # noqa: E402
import os  # noqa: E402
import pickle  # noqa: E402
import subprocess  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_interruptions import fixture_list  # noqa: E402,F401


def ended(p: subprocess.Popen, output: Path, limit_s: float) -> tuple[int, str]:
    """(exit code, output) as soon as the process itself has ended. ``communicate`` would wait until the last process that has inherited the output has closed it."""
    return p.wait(timeout=limit_s), Path(output).read_text(errors="replace")


class Runner:
    """The runner as a worker sees it: ``join`` comes back when its pipe is closed."""

    def __init__(self, pid):
        self.pid, self.gone = pid, threading.Event()

    def join(self):
        self.gone.wait()


@pytest.fixture
def left(monkeypatch):
    """The exit codes with which the worker would have ended; ``parent``: what the system says about its parent."""
    out = types.SimpleNamespace(codes=[], parent=[4242], event=threading.Event())
    monkeypatch.setattr(X.os, "getppid", lambda: out.parent[0])
    out.leave = lambda code: (out.codes.append(code), out.event.set())
    return out


def test_the_worker_ends_when_the_runner_is_gone_and_not_before(left):
    r = Runner(4242)
    X.end_with_runner(r, left.leave)
    time.sleep(0.3)
    assert left.codes == []
    left.parent[0] = 1                                                           # adopted by another process
    r.gone.set()
    assert left.event.wait(5) and left.codes == [X.EXIT_RUNNER_GONE] and X.EXIT_RUNNER_GONE not in (X.EXIT_OK, X.EXIT_REFUSED, X.EXIT_INTERRUPTED, X.EXIT_CAP)


def test_a_closed_pipe_alone_is_not_the_end_of_the_runner(left):
    r = Runner(4242)
    X.end_with_runner(r, left.leave)
    r.gone.set()
    time.sleep(0.7)
    assert left.codes == []                                                      # the runner is still the parent
    left.parent[0] = 1
    assert left.event.wait(5)


def test_it_ends_also_while_it_waits_for_ever_to_hand_over_its_result(left):
    """As in the run of P-229: 4 MB into a pipe whose reading end is open in the worker itself, so that the system never reports a missing reader."""
    from multiprocessing.connection import Pipe
    reader, writer = Pipe(duplex=False)
    done = threading.Event()
    threading.Thread(target=lambda: (writer.send_bytes(b"x" * 4_000_000), done.set()), daemon=True).start()
    assert not done.wait(0.5)                                                    # it hangs
    r = Runner(4242)
    X.end_with_runner(r, left.leave)
    left.parent[0] = 1
    r.gone.set()
    assert left.event.wait(5) and not done.is_set()
    assert len(reader.recv_bytes()) == 4_000_000 and done.wait(5)


def test_a_worker_gets_both_ends_of_the_result_pipe():
    """FACT about the installed Python: why no "broken pipe" ends the worker by itself. If this changes, the text in ``end_with_runner`` is out of date."""
    q = multiprocessing.get_context("spawn").SimpleQueue()
    from multiprocessing import context
    context.set_spawning_popen(types.SimpleNamespace(duplicate_for_child=lambda fd: fd))
    try:
        given = q.__getstate__()
    finally:
        context.set_spawning_popen(None)
    assert given[0] is q._reader and given[1] is q._writer
    q.close()


def test_outside_a_worker_nothing_happens():
    n = threading.active_count()
    assert multiprocessing.parent_process() is None
    X.end_with_runner()
    assert threading.active_count() == n


def test_every_worker_of_the_runner_is_started_with_it(tmp_path, fixture_list, monkeypatch):  # noqa: F811
    seen = {}

    class Pool:
        def __init__(self, **k):
            seen.update(k)
            raise RuntimeError("no process is started here")
    monkeypatch.setattr(X, "ProcessPoolExecutor", Pool)
    c = T.Case(tmp_path, *fixture_list, monkeypatch)
    doc, info = X.load_g6_trials(c.doc, base=c.d)
    with pytest.raises(RuntimeError, match="no process"):
        X.execute(c.out, doc, info, "c+smoke", T.ENV, "c", executor=F.FakeExecutor(c.src), code=T.CODE, log=lambda s: None, in_process=False, check_git=False,
                  mem_available=lambda: 10.0, find_workers=lambda o: [], attempt_registry=c.reg)
    assert seen["initializer"] is X.end_with_runner and seen["max_tasks_per_child"] == 1 and seen["mp_context"].get_start_method() == "spawn"
    assert pickle.loads(pickle.dumps(X.end_with_runner)) is X.end_with_runner    # it can be handed to a spawned worker


def test_waiting_for_a_process_does_not_wait_for_what_it_left_behind(tmp_path):
    """The other half of P-229, in the test itself. A shell that ends at once and leaves a sleeper with its output (no Python)."""
    out = tmp_path / "o.txt"
    with open(out, "wb") as f:
        p = subprocess.Popen(["sh", "-c", "sleep 3 & echo hi; exit 7"], stdout=f)
    t0 = time.monotonic()
    assert ended(p, out, 10) == (7, "hi\n") and time.monotonic() - t0 < 2
