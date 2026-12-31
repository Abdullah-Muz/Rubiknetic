"""Tests of tools/run_logged.sh, the start invocation of the G4 launchers (no MuJoCo, no simulation; Linux/WSL only).

The stand-in reproduces the 2026-12-19 pilot_r2 start-1 hang: it starts a multiprocessing spawn pool (as run.py's
ProcessPoolExecutor), runs one task so that an idle worker and the resource_tracker are alive, then calls os._exit(3)
(run.py's deliberate stop). Under the old `CMD 2>&1 | tee -a LOG; echo "start1 exit ${PIPESTATUS[0]}"` pattern the
orphans keep the pipe open and the launcher never reaches its exit line; through run_logged it finishes, records
`start1 exit 3` and leaves no process behind.

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B -m pytest tools/test_run_logged.py -q
"""
from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
LIB = REPO / "tools" / "run_logged.sh"
LAUNCHERS = [REPO / "experiments/E9_scored_g4/pilot_r2/run_pilot.sh",
             REPO / "experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh",
             REPO / "experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh"]
OLD_TIMEOUT_S = 15          # the old pattern must still be stuck after this long
NEW_TIMEOUT_S = 30          # the new pattern must finish well inside this (2 s grace + start-up of the stand-in)

pytestmark = pytest.mark.skipif(not Path("/proc/self/environ").exists() or sys.platform != "linux",
                                reason="needs Linux /proc (WSL)")

STAND_IN = r'''
import os, sys, time
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

def _task(x):
    return x + 1

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode in ("exit3", "clean0", "clean2"):
        ex = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"), max_tasks_per_child=1)
        assert ex.submit(_task, 1).result() == 2      # max_tasks_per_child=1: a fresh idle worker is spawned next
        time.sleep(1.0)
        print("stand-in: pool up", flush=True)
        if mode == "exit3":
            os._exit(3)                                # as run.py write_trial_files at --stop-point (no pool shutdown)
        ex.shutdown(wait=True)
        print("stand-in: clean exit", flush=True)
        sys.exit(0 if mode == "clean0" else 2)
    if mode == "sigint":                               # as run.py on Ctrl-C: prints INTERRUPTED, exits 3
        ex = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"))
        ex.submit(_task, 1).result()
        print("stand-in: ready", flush=True)
        try:
            time.sleep(60)
        except KeyboardInterrupt:
            print("INTERRUPTED stand-in got SIGINT", flush=True)
            ex.shutdown(wait=True)
            sys.exit(3)
        sys.exit(9)
'''


def _marked(mark: str) -> list[int]:
    """pids of live processes whose environment carries TEST_MARK=<mark> (everything the test started)."""
    out = []
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            env = (p / "environ").read_bytes().split(b"\0")
        except OSError:
            continue
        if f"TEST_MARK={mark}".encode() in env:
            out.append(int(p.name))
    return out


def _kill_marked(mark: str) -> None:
    for pid in _marked(mark):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


def _launch(tmp: Path, body: str, mode: str) -> tuple[subprocess.Popen, Path, str]:
    """A launcher-like bash script in its own session (so the test can signal or kill the whole group)."""
    (tmp / "stand_in.py").write_text(STAND_IN)
    log = tmp / "start1.log"
    script = tmp / "launcher.sh"
    script.write_text("P=%s\nLOG=%s\nS=%s\nMODE=%s\n%s\n" % (sys.executable, log, tmp / "stand_in.py", mode, body))
    mark = uuid.uuid4().hex
    env = {**os.environ, "TEST_MARK": mark, "OMP_NUM_THREADS": "1"}
    env.pop("RUBIKNETIC_LAUNCH_TAG", None)
    pr = subprocess.Popen(["bash", str(script)], cwd=tmp, env=env, start_new_session=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return pr, log, mark


# the pattern of pilot_r2/run_pilot.sh and fault_smoke_d3/run_smoke.sh at da155ab
OLD = '''$P -u "$S" $MODE 2>&1 | tee -a "$LOG"
echo "start1 exit ${PIPESTATUS[0]}" | tee -a "$LOG"
'''
# the fixed launchers' pattern
NEW = '''. %s || exit 2
RC=0; run_logged "$LOG" $P -u "$S" $MODE || RC=$?
echo "start1 exit $RC" | tee -a "$LOG"
[ "$RK_INTERRUPTED" = 1 ] && { echo "launcher stopped: interrupted"; exit 130; }
echo "next start would run here"
''' % LIB


def test_old_pattern_hangs_on_os_exit_with_a_spawn_pool(tmp_path):
    """Reproduces the bug: the orphaned worker/resource_tracker hold the pipe, tee never ends, no exit line."""
    pr, log, mark = _launch(tmp_path, OLD, "exit3")
    try:
        with pytest.raises(subprocess.TimeoutExpired):
            pr.communicate(timeout=OLD_TIMEOUT_S)
        text = log.read_text()
        assert "stand-in: pool up" in text            # the runner itself had ended (os._exit(3))
        assert "start1 exit" not in text              # ... but the launcher is stuck in tee
        assert _marked(mark), "orphans expected"
    finally:
        os.killpg(pr.pid, signal.SIGKILL)
        _kill_marked(mark)
        pr.communicate()


def test_run_logged_finishes_records_exit_3_and_leaves_no_process(tmp_path):
    pr, log, mark = _launch(tmp_path, NEW, "exit3")
    t0 = time.monotonic()
    try:
        out, _ = pr.communicate(timeout=NEW_TIMEOUT_S)
    finally:
        _kill_marked(mark)
    assert pr.returncode == 0
    assert time.monotonic() - t0 < NEW_TIMEOUT_S
    lines = log.read_text().splitlines()
    assert "stand-in: pool up" in lines
    assert lines[-1] == "start1 exit 3"
    assert any(x.startswith("launcher: ") and "still alive" in x for x in lines)   # the reaped orphans are listed
    assert any("spawn_main" in x or "resource_tracker" in x for x in lines if x.startswith("launcher:   "))
    assert not any("Warning" in x or x.startswith(("REFUSED", "INTERRUPTED"))
                   for x in lines if x.startswith("launcher"))
    assert b"next start would run here" in out
    time.sleep(0.5)
    assert _marked(mark) == [], "a process of the run survived"


@pytest.mark.parametrize("mode,code", [("clean0", 0), ("clean2", 2)])
def test_run_logged_passes_the_exit_code_of_a_clean_run_and_reaps_nothing(tmp_path, mode, code):
    pr, log, mark = _launch(tmp_path, NEW, mode)
    try:
        pr.communicate(timeout=NEW_TIMEOUT_S)
    finally:
        _kill_marked(mark)
    lines = log.read_text().splitlines()
    assert lines[-1] == f"start1 exit {code}"
    assert "stand-in: clean exit" in lines
    assert not any(x.startswith("launcher:") for x in lines)


def test_ctrl_c_reaches_the_runner_its_last_lines_are_logged_and_the_launcher_stops(tmp_path):
    """SIGINT to the foreground process group (as the terminal sends on Ctrl-C)."""
    pr, log, mark = _launch(tmp_path, NEW, "sigint")
    try:
        t0 = time.monotonic()
        while "stand-in: ready" not in (log.read_text() if log.exists() else ""):
            assert time.monotonic() - t0 < NEW_TIMEOUT_S
            time.sleep(0.1)
        os.killpg(pr.pid, signal.SIGINT)
        out, _ = pr.communicate(timeout=NEW_TIMEOUT_S)
    finally:
        _kill_marked(mark)
    lines = log.read_text().splitlines()
    # tee -i: not lost with tee (substring: the worker's own KeyboardInterrupt traceback may share the line)
    assert "INTERRUPTED stand-in got SIGINT" in log.read_text()
    assert lines[-1] == "start1 exit 3"
    assert pr.returncode == 130 and b"next start would run here" not in out
    time.sleep(0.5)
    assert _marked(mark) == []


def test_run_logged_gives_the_tag_to_the_command_only(tmp_path):
    (tmp_path / "t.sh").write_text(f". {LIB}\nrun_logged {tmp_path}/l.log sh -c 'echo tag=$RUBIKNETIC_LAUNCH_TAG'\n"
                                   "echo outer=${RUBIKNETIC_LAUNCH_TAG:-none}\n")
    env = {k: v for k, v in os.environ.items() if k != "RUBIKNETIC_LAUNCH_TAG"}
    out = subprocess.run(["bash", str(tmp_path / "t.sh")], env=env, capture_output=True, text=True, timeout=30).stdout
    assert re.search(r"^tag=rk\.\d+\.\d+\.\d+$", out, re.M) and "outer=none" in out


@pytest.mark.parametrize("path", LAUNCHERS, ids=lambda p: p.name)
def test_launchers_use_run_logged_and_parse(path):
    text = path.read_text()
    assert subprocess.run(["bash", "-n", str(path)], capture_output=True).returncode == 0
    assert ". tools/run_logged.sh" in text
    code = [x for x in text.splitlines() if not x.lstrip().startswith("#")]
    # no python process is piped into tee any more (pre-flight echo | tee lines are fine)
    assert not [x for x in code if re.search(r"\$P\b.*\|\s*tee", x) or re.search(r"--note .*\|\s*tee", x)]
    assert not [x for x in code if "PIPESTATUS" in x]
    assert code.count("{") >= 1 and any(re.fullmatch(r"exit( \S+)?; \}", x.strip()) for x in code), \
        "body must be one brace group ending in exit (read whole before it runs; safe against edits while running)"


def _section(path: Path, start_marker: str) -> str:
    """The launcher's own start section, from `start_marker` to the closing `exit; }` or `exit N; }` (run verbatim below)."""
    text = path.read_text()
    body = text[text.index(start_marker):]
    return body[:[m.start() for m in re.finditer(r"exit( \S+)?; \}", body)][-1]]


def _fake_python(tmp: Path) -> Path:
    """Stands in for $P: a run.py start with --stop-after 1 ends like the deliberate stop (spawn pool + os._exit(3)),
    any other start ends cleanly (exit 0)."""
    (tmp / "stand_in.py").write_text(STAND_IN)
    fp = tmp / "fakepy"
    fp.write_text('#!/bin/bash\nif [[ " $* " == *" --stop-after 1 "* ]]; then exec %s -u %s exit3; fi\n'
                  'exec %s -u %s clean0\n' % (sys.executable, tmp / "stand_in.py", sys.executable, tmp / "stand_in.py"))
    fp.chmod(0o755)
    return fp


def _run_section(tmp: Path, prelude: str, section: str) -> tuple[subprocess.CompletedProcess, str]:
    script = tmp / "section.sh"
    script.write_text(". %s || exit 2\n%s\n%s\nexit\n" % (LIB, prelude, section))
    mark = uuid.uuid4().hex
    env = {**os.environ, "TEST_MARK": mark, "OMP_NUM_THREADS": "1"}
    try:
        r = subprocess.run(["bash", str(script)], cwd=tmp, env=env, capture_output=True, text=True,
                           timeout=2 * NEW_TIMEOUT_S, start_new_session=True)
    finally:
        left = _marked(mark)
        _kill_marked(mark)
    assert left == [], "a process of the run survived"
    return r, mark


def test_run_pilot_start_section_kill_and_resume_completes(tmp_path):
    """run_pilot.sh's own start lines: start 1 (deliberate os._exit(3) with a live spawn worker), then start 2."""
    fp = _fake_python(tmp_path)
    (tmp_path / "logs").mkdir()
    prelude = f'P={fp}\nD={tmp_path}\nL=logs\nARGS="smoke --trials T --smoke-dir R"\nKILL_RESUME=1'
    r, _ = _run_section(tmp_path, prelude, _section(LAUNCHERS[0], "# ---- starts"))
    assert r.returncode == 0, r.stdout + r.stderr
    s1 = (tmp_path / "logs/start1.log").read_text().splitlines()
    s2 = (tmp_path / "logs/start2.log").read_text().splitlines()
    assert s1[-1] == "start1 exit 3" and any(x.startswith("launcher: ") for x in s1)
    assert s2[-1] == "start2 exit 0" and "stand-in: clean exit" in s2
    assert (tmp_path / "logs/PILOT_DONE").read_text() == "DONE\n"


def test_run_smoke_start_section_records_exit_and_writes_pilot_done_only_on_0(tmp_path):
    fp = _fake_python(tmp_path)
    (tmp_path / "logs").mkdir()
    sec = _section(LAUNCHERS[1], "# ---- one start")
    r, _ = _run_section(tmp_path, f'P={fp}\nL=logs\nk=1\nARGS="smoke --stop-after 1"', sec)   # exit-3 path
    assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "logs/start1.log").read_text().splitlines()[-1] == "start1 exit 3"
    assert not (tmp_path / "logs/PILOT_DONE").exists() and "the same command" in r.stdout
    r, _ = _run_section(tmp_path, f'P={fp}\nL=logs\nk=2\nARGS="smoke"', sec)                  # clean path
    assert (tmp_path / "logs/start2.log").read_text().splitlines()[-1] == "start2 exit 0"
    assert (tmp_path / "logs/PILOT_DONE").exists()
