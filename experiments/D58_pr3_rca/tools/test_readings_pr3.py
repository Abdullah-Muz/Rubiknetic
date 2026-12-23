"""Tests of readings_pr3.sh (runbook F4's guarded readings step; second review finding 3) with a fake Python and a fake
ps on a SYNTHETIC repository in tmp_path only. The checker and apply_rulings.py are not run here (the fake Python logs
its arguments); nothing outside tmp_path is opened or written. Written 2026-12-22 after PR3 launched and before any
PR3 record was read.

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D58_pr3_rca/tools/test_readings_pr3.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "readings_pr3.sh"
linux = pytest.mark.skipif(sys.platform != "linux", reason="bash script; WSL/Linux")


@pytest.fixture
def k(tmp_path):
    repo = tmp_path / "repo"
    logs = repo / "experiments" / "E9_scored_g4" / "pilot_r3" / "logs"
    logs.mkdir(parents=True)
    (logs / "PILOT_DONE").write_text("DONE\n")
    (logs / "HEAD_at_launch.txt").write_text("launch_utc 2026-12-22T17:16:02Z\nhead abc1234\n")
    (logs / "start1.log").write_text("start 1\nstart1 exit 3\n")
    (logs / "start2.log").write_text("start 2\nstart2 exit 0\n")
    proc = tmp_path / "proc"
    proc.mkdir()
    (repo / "docs").mkdir()
    (repo / "docs" / "DECISION_LOG.md").write_text("| P-219 | ended |\n")
    res = repo / "experiments" / "D36_pilot_report" / "results"
    res.mkdir(parents=True)
    (res / "pr3_pilot_final.json").write_text("{}")
    log = tmp_path / "calls.txt"
    fake = tmp_path / "fakepy"
    fake.write_text(f'#!/bin/bash\necho "$*" >> {log}\n'
                    f'case "$*" in *run_ended.py*) exec {sys.executable} -B "$@";; esac\nexit 0\n')
    fake.chmod(0o755)
    ps = tmp_path / "ps.txt"
    ps.write_text("PID PPID COMMAND\n1 0 /sbin/init\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("D58R_")}
    env.update(D58R_TEST="1", D58R_REPO=str(repo), D58R_PY=str(fake), D58R_PS=f"cat {ps}",
               D58R_OUT=str(tmp_path / "out"), D58R_PROC=str(proc))
    return {"tmp": tmp_path, "repo": repo, "logs": logs, "log": log, "ps": ps, "env": env, "out": tmp_path / "out",
            "proc": proc}


def run(k, *args, **extra):
    return subprocess.run(["bash", str(SCRIPT), *args], env=dict(k["env"], **extra), capture_output=True, text=True,
                          timeout=60, stdin=subprocess.DEVNULL)


def calls(k):
    return k["log"].read_text().splitlines() if k["log"].exists() else []


def tool_calls(k):
    """The checker and apply_rulings.py calls (the ended test, run_ended.py --pilot-ended, is left out)."""
    return [c for c in calls(k) if "--pilot-ended" not in c]


@linux
def test_runs_the_checker_then_apply_rulings_with_the_pilot_done_marker(k):
    r = run(k)
    assert r.returncode == 0, r.stderr
    assert "run_ended.py --pilot-ended" in calls(k)[0]              # ruling V8: the ended test comes first
    c = tool_calls(k)
    done = k["logs"] / "PILOT_DONE"
    assert len(c) == 2 and "check_pr3_readings.py --pr3-results-exist --pilot-done " + str(done) in c[0]
    assert c[0].endswith(f"--out {k['out']}/pr3_pilot_final_readings.json")
    assert "apply_rulings.py --pr3-results-exist --pilot-done " + str(done) in c[1]
    assert f"--report experiments/D36_pilot_report/results/pr3_pilot_final.json --out {k['out']}/pr3_pilot_final_" \
           "readings_ruled.json" in c[1]


@linux
def test_second_walk_gets_its_own_names_and_trials_pass_through(k):
    (k["repo"] / "experiments" / "D36_pilot_report" / "results" / "pr3_pilot_final_2.json").write_text("{}")
    r = run(k, "--name", "pr3_pilot_final_2", "--trials", "s28163,s28164")
    assert r.returncode == 0, r.stderr
    c = tool_calls(k)
    assert "--trials s28163,s28164" in c[0] and "pr3_pilot_final_2_readings.json" in c[0]
    assert "results/pr3_pilot_final_2.json" in c[1]


@linux
@pytest.mark.parametrize("ps_line,msg", [
    ("9 1 /x/python -u experiments/E9_scored_g4/run.py smoke --trials t", "is alive"),
    ("9 1 bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh", "is alive"),
])
def test_refused_while_a_run_is_alive(k, ps_line, msg):
    k["ps"].write_text(f"PID PPID COMMAND\n{ps_line}\n")
    r = run(k)
    assert r.returncode == 2 and msg in r.stderr and not calls(k)


@linux
@pytest.mark.parametrize("ps", ["false", "true"])
def test_refused_when_ps_fails_or_prints_nothing(k, ps):
    r = run(k, D58R_PS=ps)
    assert r.returncode == 2 and "process list could not be read" in r.stderr and not calls(k)


@linux
def test_markers_and_outputs(k):
    (k["logs"] / "PILOT_DONE").unlink()
    r = run(k)
    assert r.returncode == 2 and "PR3 has not ended" in r.stderr and not calls(k)
    r = run(k, "--run-ended")                                   # no declaration
    assert r.returncode == 2 and "not a valid declaration" in r.stderr
    sys.path.insert(0, str(HERE))
    import run_ended
    decl = k["repo"] / "experiments" / "D36_pilot_report" / "results" / "pr3_run_ended.json"
    decl.write_text(json.dumps(run_ended.declare(k["logs"], "P-219", "2026-12-23T00:00:00Z")))
    k["log"].unlink()
    r = run(k, "--run-ended")
    assert r.returncode == 0, r.stderr
    c = calls(k)
    assert "run_ended.py" in c[0] and f"--pilot-done {decl}" in c[1] and f"--pilot-done {decl}" in c[2]
    (k["logs"] / "start3.log").write_text("a later resume\n")
    r = run(k, "--run-ended", "--name", "x")
    assert r.returncode == 2 and "moved after the declaration" in r.stderr
    (k["logs"] / "start3.log").unlink()
    (k["logs"] / "PILOT_DONE").write_text("DONE\n")
    assert run(k, "--run-ended").returncode == 2                 # contradicts PILOT_DONE
    k["out"].mkdir(exist_ok=True)
    (k["out"] / "pr3_pilot_final_readings.json").write_text("kept")
    r = run(k)
    assert r.returncode == 2 and "never overwritten" in r.stderr
    r = run(k, "--name", "absent")
    assert r.returncode == 2 and "is missing" in r.stderr


@linux
def test_test_mode_refuses_the_real_repository(k):
    r = run(k, D58R_REPO="/mnt/c/dev/Rubiknetic")
    assert r.returncode == 2 and "real repository" in r.stderr and not calls(k)


# ---- ruling V8: PILOT_DONE is not proof of the end (added 2026-12-23 after PR3's start 2 was killed and before any
# PR3 record was opened). run_pilot.sh writes PILOT_DONE after every start; start 2's stays while start 3 runs.
def fake_proc(proc, pid, cmd, ppid=1, cwd=None):
    d = proc / str(pid)
    d.mkdir()
    (d / "cmdline").write_bytes(b"\0".join(x.encode() for x in cmd.split()) + b"\0")
    (d / "stat").write_text(f"{pid} (python) S {ppid} {pid} {pid} 0 -1\n")
    if cwd is not None:
        (d / "cwd").symlink_to(cwd)


@linux
def test_v8_start3_without_its_exit_line_is_refused(k):
    (k["logs"] / "start2.log").write_text("INTERRUPTED after 17170 s: BrokenProcessPool: x\nstart2 exit 3\n")
    (k["logs"] / "start3.log").write_text("start 3 commit 49cac47f 8 of 10 trials to run\n")
    r = run(k)
    assert r.returncode == 2 and "start3.log has no 'start3 exit N' line" in r.stderr and not tool_calls(k)
    (k["logs"] / "start3.log").write_text("start 3\nstart3 exit 0\n")
    r = run(k)
    assert r.returncode == 0 and len(tool_calls(k)) == 2, r.stderr


@linux
def test_v8_exit_line_of_a_lower_start_or_another_start_does_not_count(k):
    (k["logs"] / "start3.log").write_text("start2 exit 0\nstart30 exit 0\n")      # not start3's own line
    r = run(k)
    assert r.returncode == 2 and "start3.log has no 'start3 exit N' line" in r.stderr and not tool_calls(k)


@linux
@pytest.mark.parametrize("pid,cmd,ppid,cwd_repo", [
    (40, "bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh", 1, False),
    (41, "/x/python -u experiments/E9_scored_g4/run.py smoke --trials experiments/E9_scored_g4/pilot_r3/trials.json",
     1, False),
    (42, "/x/python -c from multiprocessing.spawn import spawn_main; spawn_main(tracker_fd=5)", 1, True),   # orphan
    (43, "/x/python -c from multiprocessing.resource_tracker import main;main(4)", 999, True),              # orphan
])
def test_v8_live_runner_or_orphan_worker_is_refused(k, pid, cmd, ppid, cwd_repo):
    fake_proc(k["proc"], pid, cmd, ppid, k["repo"] if cwd_repo else None)
    r = run(k)
    assert r.returncode == 2 and f"runner processes are alive" in r.stderr and f"'{pid}'" in r.stderr
    assert not tool_calls(k)


@linux
def test_v8_child_of_a_runner_counts_and_foreign_workers_do_not(k):
    fake_proc(k["proc"], 50, "/x/python -c from multiprocessing.spawn import spawn_main", 1, k["tmp"])  # other cwd
    fake_proc(k["proc"], 51, "/x/python other_project/train.py", 1, k["repo"])
    assert run(k).returncode == 0                                               # neither is a PR3 runner
    fake_proc(k["proc"], 52, "bash /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run_pilot.sh", 1)
    fake_proc(k["proc"], 53, "/x/python -c from multiprocessing.spawn import spawn_main", 52, k["tmp"])
    r = run(k)
    assert r.returncode == 2 and "['52', '53']" in r.stderr


@linux
def test_v8_unreadable_process_folder_is_refused(k):
    r = run(k, D58R_PROC=str(k["tmp"] / "no_such_proc"))
    assert r.returncode == 2 and "cannot be listed" in r.stderr and not tool_calls(k)
