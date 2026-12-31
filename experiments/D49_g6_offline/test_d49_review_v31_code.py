"""Attack tests of the independent review of the v3.1 memory and restart code (REVIEW_V31_CODE.md). In the suite since all of them
pass: only the 14 "expected failure" marks were removed; every assertion is the reviewer's.

Every test asserts the behaviour the reviewer requires. MuJoCo blocked; FAKE executor; /proc values made up; the pool tests use
real spawned workers and real signals, but no tour. See REVIEW_V31_CODE.md."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_go_rule as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_interruptions as IN  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_interruptions import case, fixture_list  # noqa: E402,F401  (fixtures)

R4 = X.R4
ALONE = lambda o: []  # noqa: E731


def pool_job(j, ex):
    """Runs in a spawned worker. First attempt of the first trial: hangs, or crashes by itself after a while."""
    d = Path(os.environ["G6REV_DIR"])
    if j["tid"] == os.environ["G6REV_TID"] and not (d / "first").exists():
        (d / "first").write_text(str(os.getpid()))
        if os.environ["G6REV_MODE"] == "segv":
            while not (d / "go").exists():
                time.sleep(0.02)
            signal.signal(signal.SIGSEGV, signal.SIG_DFL)
            os.kill(os.getpid(), signal.SIGSEGV)
        time.sleep(60)
    return X.run_job(j, ex)


def pool_run(c, monkeypatch, mode, during):
    """execute() with its real process pool. ``during(n, pid)``: the memory reading number n while the first attempt runs."""
    d = c.tmp / "side"
    d.mkdir(exist_ok=True)
    for k, v in (("G6REV_DIR", str(d)), ("G6REV_TID", c.tids[0]), ("G6REV_MODE", mode)):
        monkeypatch.setenv(k, v)
    here = str(Path(__file__).resolve().parent)
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join([here, str(Path(here).parent), os.environ.get("PYTHONPATH", "")]))
    monkeypatch.setattr(IN, "SAMPLE_S", 0.3)
    n = [0]

    def mem():
        if not (d / "first").exists() or not (d / "first").read_text() or c.evidence():
            return 10.0
        n[0] += 1
        return during(n[0], int((d / "first").read_text()), d)
    doc, info = X.load_g6_trials(c.doc, base=c.d)
    return X.execute(c.out, doc, info, "c+smoke", T.ENV, "c", executor=F.FakeExecutor(c.src), code=T.CODE, log=lambda s: None,
                     in_process=False, check_git=False, mem_available=mem, find_workers=ALONE,
                     sleep=lambda s: c.t.__setitem__(0, c.t[0] + s), clock=lambda: c.t[0], job=pool_job, attempt_registry=c.reg)


def settled(c):
    (f,) = c.evidence()
    return json.loads(f.read_text())


# ---- an honest run with one outside crash, through the real pool ---------------------------------------------------------
def test_honest_runner_stop_real_pool(case, monkeypatch):
    with pytest.raises(X.Interrupted, match="restarted once"):
        pool_run(case, monkeypatch, "hang", lambda n, pid, d: [1.5, 0.5][min(n, 2) - 1])
    ev = settled(case)
    assert ev["runner_stop"] and ev["killed"] and ev["cause"] == "external" and ev["free_log_gb"][-1] == 0.5
    pool_run(case, monkeypatch, "hang", lambda n, pid, d: 10.0)
    v = case.verdict()
    assert v["combined_status"] == "REPORTED", v["comparison"]
    assert T.passed(v) and v["interruptions"]["records_from_a_restart"] == [case.tids[0]]


def test_honest_kernel_kill_while_paused_real_pool(case, monkeypatch):
    def during(n, pid, d):
        if n == 2:
            case.machine(oom=1)
            os.kill(pid, signal.SIGKILL)
        return 1.5
    with pytest.raises(X.Interrupted, match="restarted once"):
        pool_run(case, monkeypatch, "hang", during)
    assert settled(case)["cause"] == "external"


# ---- an inside crash called outside --------------------------------------------------------------------------------------
# On request only: this test ends a real process with a segmentation fault. Windows keeps just the newest ten crash dumps, so it can
# push out the dump of a real crash (PR3, 23 December).
@pytest.mark.skipif(os.environ.get("RUBIKNETIC_REAL_CRASH") != "1", reason="crashes a real process; on request: RUBIKNETIC_REAL_CRASH=1")
def test_A1_own_segfault_beside_another_process_kill(case, monkeypatch):
    """Our worker crashes by itself (SIGSEGV). Another project's process was killed for memory during the same solve."""
    def during(n, pid, d):
        if n == 2:
            case.machine(oom=1)                                  # somebody else's process
        if n == 3:
            (d / "go").write_text("")
        return [1.9, 6.5][min(n, 2) - 1]                         # one dip: paused, then goes on
    with pytest.raises(X.Interrupted):
        pool_run(case, monkeypatch, "segv", during)
    assert settled(case)["cause"] != "external"


def test_A2_memory_was_normal_again_before_the_crash(case):
    def act(j):
        for free in (1.9, 7.0, 9.0, 10.0, 10.0):                 # the dip was two minutes earlier
            IN._append(IN.folder(case.out) / IN.MEMORY_LOG, {"time": IN._now(), "exp": j["exp"], "tid": j["tid"], "attempt": 1,
                                                           "free_gb": free, "own_gb": 0.7, "act": "run"})
        case.machine(oom=1)
        raise T.BrokenProcessPool("gone")
    case.boom = {case.tids[0]: [act]}
    with pytest.raises(X.Interrupted):
        case.run()
    assert settled(case)["cause"] != "external"


def test_A3_the_error_is_lost_if_writing_the_evidence_fails(case, monkeypatch):
    """The solve ends with its own MemoryError, the evidence cannot be written (disk full), later the machine is restarted."""
    case.boom = {case.tids[0]: [case.error(MemoryError("ours"))]}
    with monkeypatch.context() as m:
        m.setattr(IN, "settle", lambda *a, **k: (_ for _ in ()).throw(OSError("no space left")))
        with pytest.raises(BaseException):
            case.run()
    case.machine(boot="boot-b")
    (ev,) = X.write_evidence(case.out, case.doc, case.reg, find_workers=ALONE)
    assert ev["cause"] != "external"


def test_A4_own_leak_hidden_in_swap(tmp_path):
    (tmp_path / "7").mkdir()
    (tmp_path / "7/status").write_text("VmRSS:\t300000 kB\nVmSwap:\t5000000 kB\n")
    assert IN.own_memory_gb([7], tmp_path) > 5


# ---- made-up, late, missing or altered evidence ----------------------------------------------------------------------------
def test_B1_low_readings_added_before_the_evidence_is_written(case):
    T.crash_of_the_runner(case, case.tids[0])
    x = GI.begun_lines(case.out)[0]
    IN._append(IN.folder(case.out) / IN.MEMORY_LOG, {"exp": x["exp"], "tid": x["tid"], "attempt": 1, "free_gb": 0.9, "act": "run"})
    case.machine(oom=1)
    (ev,) = X.write_evidence(case.out, case.doc, case.reg, find_workers=ALONE)
    assert ev["cause"] != "external"


def test_B2_restart_of_the_machine_long_after_the_crash(case):
    """The runner died; nothing proves why. The evidence command is called only after a later, deliberate `wsl --shutdown`."""
    T.crash_of_the_runner(case, case.tids[0])
    case.machine(boot="boot-b")
    (ev,) = X.write_evidence(case.out, case.doc, case.reg, find_workers=ALONE)
    assert ev["cause"] != "external"


def test_B3_the_mark_of_an_opened_run_is_deleted(case):
    T.crash_of_the_runner(case, case.tids[0])
    IN.mark_opened(case.out)
    (IN.folder(case.out) / IN.OPENED_LOG).unlink()
    case.machine(boot="boot-b")
    (ev,) = X.write_evidence(case.out, case.doc, case.reg, find_workers=ALONE)
    assert ev["cause"] != "external"


def test_B4_memory_log_deleted_after_the_run(case):
    case.boom = {case.tids[0]: [case.outside()]}
    with pytest.raises(X.Interrupted):
        case.run()
    case.run()
    assert case.verdict()["combined_status"] == "REPORTED"
    (IN.folder(case.out) / IN.MEMORY_LOG).unlink()
    assert case.verdict()["combined_status"] != "REPORTED"


def test_B5_evidence_written_after_the_restart(case, monkeypatch):
    """A run restarted without evidence (refusal bypassed), the evidence made afterwards: the registry order shows it."""
    T.crash_of_the_runner(case, case.tids[0])
    case.machine(boot="boot-b")
    with monkeypatch.context() as m:
        m.setattr(X, "resume_rule_problems", lambda *a: [])
        case.run()
    X.write_evidence(case.out, case.doc, case.reg, find_workers=ALONE)
    assert case.verdict()["combined_status"] == "INVALID"


def test_B6_other_tools_open_the_records_without_leaving_a_mark(case):
    T.crash_of_the_runner(case, case.tids[1])                  # the first solve has a record
    r = case.rescore()
    opened = (IN.folder(case.out) / IN.OPENED_LOG).exists()
    assert opened or not any("pass_in_scope" in t and t["status"] == "RECORD" for t in r["trials"].values())


# ---- honest cases that must have a way on ------------------------------------------------------------------------------------
def test_C1_killed_between_the_registry_line_and_BEGUN(case, monkeypatch):
    real = R4._append_line

    def cut(p, obj):
        if Path(p).name == GI.BEGUN:
            raise T.Gone()
        return real(p, obj)
    with monkeypatch.context() as m:
        m.setattr(R4, "_append_line", cut)
        with pytest.raises(T.Gone):
            case.run()
    case.machine(boot="boot-b")
    X.write_evidence(case.out, case.doc, case.reg, find_workers=ALONE)
    case.run()                                                 # nothing was simulated: the run must be able to go on
    assert case.verdict()["combined_status"] == "REPORTED"


def test_C2_one_unreadable_value_in_a_six_hour_pause():
    m = {"boot_id": "a", "oom_kill": 0, "free_gb": 3.0}
    assert IN.cause(m, m, runner_stop=True, killed=True, free_log_gb=[3.0] * 4 + [None] + [3.0] * 5)[0] == "external"


def test_C3_a_later_second_crash_fails_only_that_solve(case):
    a, b = case.tids[:2]
    case.boom = {a: [case.outside(1)], b: [case.outside(2)]}
    for _ in range(2):
        with pytest.raises(X.Interrupted, match="restarted once"):
            case.run()
    case.run()
    v = case.verdict()
    assert v["combined_status"] == "REPORTED" and len(v["interruptions"]["attempts"]) == 2


# ---- go rule ---------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("n", [1, 50])
def test_G1_go_needs_a_minimum_of_operations(n):
    assert not GO.go(n, 0)
