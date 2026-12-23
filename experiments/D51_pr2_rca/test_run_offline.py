"""Tests of run_offline.sh's trial-list handling and refusals, on a copy of the script in tmp_path with a fake Python
(D51_PY), a fake PILOT_DONE path (D51_PILOT_DONE) and a fake process list (D51_PS). No record is read, no analysis
script runs, nothing is written outside tmp_path. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/test_run_offline.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = ["extract_tables.py", "history_scan.py", "closure_settle.py", "closure_pose.py", "turn_pose.py",
           "analyse.py"]
SIX = ",".join(f"s{s}" for s in range(28151, 28157))
TEN = ",".join(f"s{s}" for s in range(28151, 28161))


@pytest.fixture
def env(tmp_path):
    d51 = tmp_path / "experiments" / "D51_pr2_rca"
    d51.mkdir(parents=True)
    shutil.copy(HERE / "run_offline.sh", d51 / "run_offline.sh")
    for s in SCRIPTS:
        (d51 / s).write_text(f"# stand-in for {s}\n")
    log = tmp_path / "py.log"
    fake = tmp_path / "fakepy"
    fake.write_text('#!/bin/bash\necho "$PWD|$D51_PR2_TRIALS|$*" >> "$FAKE_LOG"\n'
                    'case "$*" in *"$FAKE_FAIL"*) [ -n "$FAKE_FAIL" ] && exit 3;; esac\nexit 0\n')
    fake.chmod(0o755)
    ps = tmp_path / "ps.txt"
    ps.write_text("PID PPID COMMAND\n1 0 /sbin/init\n")
    e = dict(os.environ, D51_PY=str(fake), D51_PILOT_DONE=str(tmp_path / "logs" / "PILOT_DONE"),
             D51_PS=f"cat {ps}", FAKE_LOG=str(log), FAKE_FAIL="")
    return {"d51": d51, "log": log, "env": e, "ps": ps, "tmp": tmp_path}


def run(env, *args, **extra):
    e = dict(env["env"], **extra)
    return subprocess.run(["bash", str(env["d51"] / "run_offline.sh"), *args], env=e, capture_output=True, text=True)


def calls(env):
    return env["log"].read_text().splitlines() if env["log"].exists() else []


def done(env):
    (env["tmp"] / "logs").mkdir(exist_ok=True)
    (env["tmp"] / "logs" / "PILOT_DONE").write_text("")


def test_default_runs_six_in_place(env):
    r = run(env)
    assert r.returncode == 0, r.stderr
    c = calls(env)
    assert [x.split("|")[2] for x in c] == [f"-B {s}" for s in SCRIPTS]
    assert all(x.split("|")[0] == str(env["d51"]) and x.split("|")[1] == SIX for x in c)


def test_explicit_six_any_order_and_separators_in_place(env):
    r = run(env, "s28156,s28151", "s28153", "s28152,s28155,s28154")
    assert r.returncode == 0, r.stderr
    assert {x.split("|")[1] for x in calls(env)} == {SIX}
    assert {x.split("|")[0] for x in calls(env)} == {str(env["d51"])}


def test_six_into_copy(env):
    r = run(env, "--out-name", "D51_pr2_rca_t6check", SIX)
    assert r.returncode == 0, r.stderr
    dest = env["d51"].parent / "D51_pr2_rca_t6check"
    assert sorted(p.name for p in dest.iterdir()) == sorted(SCRIPTS + ["RUN_INFO.txt"])
    assert f"trials: {SIX}" in (dest / "RUN_INFO.txt").read_text()
    assert {x.split("|")[0] for x in calls(env)} == {str(dest)}


def test_ten_refused_without_pilot_done(env):
    r = run(env, "--out-name", "D51_pr2_rca_t10", TEN)
    assert r.returncode == 2 and "PILOT_DONE does not exist" in r.stderr
    assert "s28157 s28158 s28159 s28160" in r.stderr
    assert calls(env) == [] and not (env["d51"].parent / "D51_pr2_rca_t10").exists()


def test_ten_refused_while_run_py_alive(env):
    done(env)
    env["ps"].write_text("PID PPID COMMAND\n77 1 /home/fwdev/.venvs/rubiknetic/bin/python -B "
                         "experiments/E9_scored_g4/run.py smoke\n")
    r = run(env, "--out-name", "D51_pr2_rca_t10", TEN)
    assert r.returncode == 2 and "process is alive" in r.stderr and calls(env) == []


def test_ten_refused_while_run_pilot_alive(env):
    done(env)
    env["ps"].write_text("PID PPID COMMAND\n78 1 bash experiments/E9_scored_g4/pilot_r2/run_pilot.sh\n")
    assert run(env, "--out-name", "D51_pr2_rca_t10", TEN).returncode == 2


def test_similar_process_name_not_matched(env):
    done(env)
    env["ps"].write_text("PID PPID COMMAND\n79 1 python rerun.py\n80 1 vim run.pyx\n")
    r = run(env, "--out-name", "D51_pr2_rca_t10", TEN)
    assert r.returncode == 0, r.stderr


def test_ten_refused_without_out_name(env):
    done(env)
    r = run(env, TEN)
    assert r.returncode == 2 and "give --out-name" in r.stderr and calls(env) == []


def test_subset_refused_without_out_name(env):
    r = run(env, "s28151,s28152")
    assert r.returncode == 2 and "give --out-name" in r.stderr and calls(env) == []


def test_ten_runs_in_copy_when_allowed(env):
    done(env)
    r = run(env, "--out-name", "D51_pr2_rca_t10", "s28160,s28159 s28158,s28157", SIX)
    assert r.returncode == 0, r.stderr
    dest = env["d51"].parent / "D51_pr2_rca_t10"
    c = calls(env)
    assert len(c) == 6 and {x.split("|")[1] for x in c} == {TEN} and {x.split("|")[0] for x in c} == {str(dest)}
    assert not (env["d51"] / "tables").exists()


@pytest.mark.parametrize("bad", ["s28150", "s2815", "x", "s28200", "s281511", "S28151"])
def test_bad_trial_id_refused(env, bad):
    r = run(env, "--out-name", "D51_pr2_rca_x", f"s28151,{bad}")
    assert r.returncode == 2 and "not a PR2 trial id" in r.stderr and calls(env) == []


def test_duplicate_refused(env):
    r = run(env, "s28151,s28152", "s28151")
    assert r.returncode == 2 and "duplicate" in r.stderr


def test_empty_list_refused(env):
    r = run(env, ",")
    assert r.returncode == 2 and "empty" in r.stderr


@pytest.mark.parametrize("name", ["../x", "foo", "D51_pr2_rca_", "D51_pr2_rca_a/b", "D51_pr2_rca_a-b"])
def test_bad_out_name_refused(env, name):
    r = run(env, "--out-name", name, SIX)
    assert r.returncode == 2 and "--out-name must" in r.stderr and calls(env) == []


def test_existing_destination_refused(env):
    (env["d51"].parent / "D51_pr2_rca_t10").mkdir()
    r = run(env, "--out-name", "D51_pr2_rca_t10", SIX)
    assert r.returncode == 2 and "exists" in r.stderr and calls(env) == []


def test_unknown_option_refused(env):
    assert run(env, "--trials", SIX).returncode == 2


def test_failing_script_stops(env):
    r = run(env, FAKE_FAIL="closure_settle.py")
    assert r.returncode == 3
    assert [x.split("|")[2] for x in calls(env)] == ["-B extract_tables.py", "-B history_scan.py",
                                                     "-B closure_settle.py"]
