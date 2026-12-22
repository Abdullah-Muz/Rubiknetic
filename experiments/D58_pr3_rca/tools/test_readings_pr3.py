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
               D58R_OUT=str(tmp_path / "out"))
    return {"tmp": tmp_path, "repo": repo, "logs": logs, "log": log, "ps": ps, "env": env, "out": tmp_path / "out"}


def run(k, *args, **extra):
    return subprocess.run(["bash", str(SCRIPT), *args], env=dict(k["env"], **extra), capture_output=True, text=True,
                          timeout=60, stdin=subprocess.DEVNULL)


def calls(k):
    return k["log"].read_text().splitlines() if k["log"].exists() else []


@linux
def test_runs_the_checker_then_apply_rulings_with_the_pilot_done_marker(k):
    r = run(k)
    assert r.returncode == 0, r.stderr
    c = calls(k)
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
    c = calls(k)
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
