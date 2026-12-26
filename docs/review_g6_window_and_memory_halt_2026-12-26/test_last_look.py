"""Last look, at 679dfc3c: the waiting of later steps, and the memory rule's "run" branch. Stand-ins only. No process here has a name that the aiming launcher looks for, and none is started but a sleeping one."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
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
LAUNCHER = re.compile(r"(^|[ /])(run|seq_tour|replay[a-z0-9_]*|x_t18_variants|straight_cube_tests|press_replay|make_tour_gif|calib[a-z_]*|render[a-z_]*)\.py|run_pilot\.sh|after_pilot_queue\.sh|run_candidate\.sh")      # RUNS of press_launch.py at 73c70220


@pytest.fixture
def d(tmp_path, monkeypatch):
    """One step with everything in order; ``way``: what stands in the way at each question."""
    for m in (L, ONE):
        monkeypatch.setattr(m, "RESULTS", tmp_path / "results")
        monkeypatch.setattr(m, "RAW", tmp_path / "raw")
    (tmp_path / "results").mkdir()
    monkeypatch.setattr(ONE, "LOCKS", tmp_path)
    monkeypatch.setattr(ONE, "git", lambda *a: {"show": "| P-999 | draws 880021 and 880020 may begin again after a stop | APPROVED (USER DECISION 2026-12-27) |\n", "rev-parse": "a" * 40, "status": "", "branch": "  origin/x\n", "ls-files": "x"}[a[0]])
    monkeypatch.setattr(L, "ready", lambda m, n: (None, b"x", {"mujoco": "4.0.1", "private": []}, {}, {"meta": {"moves": "U"}, "steps": []}))
    monkeypatch.setattr(ONE.CS, "rehearse", lambda *a: ([], {}))
    monkeypatch.setattr(ONE, "windows_free_mb", lambda: 9000)
    monkeypatch.setattr(ONE, "idle_shares", lambda s: {3: 0.95})
    monkeypatch.setattr(ONE, "give_processor", lambda n: None)
    monkeypatch.setattr(ONE, "window", lambda: True)
    t = [0.0]
    monkeypatch.setattr(ONE.time, "monotonic", lambda: t[0])
    monkeypatch.setattr(ONE.time, "sleep", lambda s: t.__setitem__(0, t[0] + s))
    return tmp_path, t


STEP = ["--model", "/m", "--approval", "P-999", "--step", "compile-880021"]


def test_while_it_waits_nothing_is_written_the_lock_is_held_and_no_try_is_used(d, monkeypatch, capsys):
    tmp, t = d
    seen = []

    def way():
        seen.append((ONE.HELD.copy(), list((tmp / "results").iterdir())))
        return ["another run"]
    monkeypatch.setattr(ONE, "in_the_way", way)
    monkeypatch.setattr(L, "attempt", lambda *a: pytest.fail("begun beside another run"))
    assert L.main([*STEP, "--patient"]) == 43 and 600 <= t[0] < 621 and len(seen) > 20
    assert all(x == ({"step"}, []) for x in seen) and L.tried_before("compile-880021", "P-999", True) == [] and ONE.HELD == set()


def test_it_begins_only_after_a_question_that_found_nothing(d, monkeypatch, capsys):
    _, t = d
    way = [["x"], ["x"], []]
    monkeypatch.setattr(ONE, "in_the_way", lambda: way.pop(0))
    monkeypatch.setattr(L, "attempt", lambda *a: 0 if not way else pytest.fail("too early"))
    assert L.main([*STEP, "--patient"]) == 0 and t[0] == 40


def test_it_does_not_wait_for_what_does_not_pass(d, monkeypatch, capsys):
    tmp, t = d
    (tmp / "results/g6_long_compile-880021_1.json").write_text(json.dumps({"approval": "P-999", "exit_code": 44}))
    monkeypatch.setattr(ONE, "in_the_way", lambda: ["another run"])
    assert L.main([*STEP, "--patient"]) == 43 and t[0] == 0


def test_finding_a_window_that_vanishes_without_a_signal_during_the_waiting_is_not_noticed(d, monkeypatch, capsys):
    way, there, ran = [["x"], []], [True], []
    monkeypatch.setattr(ONE, "in_the_way", lambda: (there.__setitem__(0, len(way) == 2), way.pop(0))[1])       # gone after the first question
    monkeypatch.setattr(ONE, "window", lambda: there[0])
    monkeypatch.setattr(L, "attempt", lambda *a: ran.append(1) or 0)
    assert L.main([*STEP, "--patient"]) == 0 and ran and not ONE.window()


@pytest.mark.parametrize("sig", [signal.SIGHUP, signal.SIGTERM, signal.SIGKILL])
def test_a_window_closed_during_the_waiting_ends_the_step_without_a_trace(tmp_path, sig):
    code = (f"import sys\nsys.modules['mujoco'] = None\nfrom pathlib import Path\nimport g6_compile_one as ONE\nONE.LOCKS = Path({str(tmp_path)!r})\nONE.in_the_way = lambda: ['x']\nONE.windows_free_mb = lambda: 9000\n"
            "ONE.IDLE_S = 0.1\nwith ONE.only_one('step'):\n    print('ready', flush=True)\n    ONE.what_passes(60.0)\n")
    argv = [sys.executable, "-B", "-c", code]
    assert not LAUNCHER.search(" ".join(argv))
    p = subprocess.Popen(argv, stdout=subprocess.PIPE, env={**os.environ, "PYTHONPATH": f"{TOOLS}:{TOOLS.parents[1] / 'src'}"})
    try:
        assert p.stdout.readline() == b"ready\n"
        time.sleep(0.3)
        p.send_signal(sig)
        assert p.wait(timeout=5) == -sig and [f.name for f in tmp_path.iterdir()] == ["rubiknetic_g6_compile_step.lock"]
    finally:
        p.poll() is None and p.kill()
        p.wait(), p.stdout.close()


def test_the_run_branch_continues_only_what_is_halted_and_never_at_another_word(tmp_path, monkeypatch):
    sent = []
    inner = [{"pid": 12, "gb": 0.5, "halted": True, "bound": True}, {"pid": 13, "gb": 0.5, "halted": False, "bound": True}]
    monkeypatch.setattr(IN, "guarded", lambda pids, proc=None: [dict(x) for x in inner])
    for free, word, want in ((9.0, "run", [(12, "SIGCONT")]), (1.5, "pause", [(11, "SIGSTOP"), (13, "SIGSTOP")]), (0.5, "stop", [(11, "SIGKILL"), (12, "SIGKILL"), (13, "SIGKILL")])):
        m = IN.MemoryWatch(tmp_path / word, mem_available=lambda free=free: free, pids=lambda: [11], kill=lambda p, s: sent.append((p, s.name)), log=lambda s: None)
        m.begin("e", "t", 1)
        sent.clear()
        assert m.tick() == word and sent == want
        if word == "pause":                                                             # and while the pause goes on nothing is continued
            sent.clear()
            m.mem = lambda: 4.0
            assert m.tick() == "paused" and sent == [(13, "SIGSTOP")]


def test_no_process_of_the_two_test_files_fits_the_launchers_list():
    """The barred file, read as text: neither its command lines nor its small programs hold a name of the list, and every small program shuts MuJoCo out."""
    text = (TOOLS / "test_d49_one_window.py").read_text(encoding="utf-8")
    before = text[:text.index("def test_no_process_of_this_file_can_be_taken_for_a_run")]
    assert not LAUNCHER.search(before) and "sys.modules['mujoco'] = None" in before.split("HEAD = ")[1].splitlines()[0]
    assert before.count("sys.executable") == 4 and before.count("HEAD.format") == 4            # -c with HEAD three times, and step.py, whose text begins with HEAD
