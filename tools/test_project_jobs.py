"""Tests of tools/project_jobs.sh (project_only) on a synthetic proc folder: no real process is read or started."""
from __future__ import annotations

import subprocess
from pathlib import Path

HELPER = Path(__file__).with_name("project_jobs.sh")


def _proc(tmp_path, entries):
    proc = tmp_path / "proc"
    for pid, cwd in entries.items():
        d = proc / str(pid)
        d.mkdir(parents=True)
        if cwd is not None:
            (d / "cwd").symlink_to(cwd)               # dangling is fine: only readlink is used
    return proc


def _filter(proc, text):
    r = subprocess.run(["bash", "-c", f'. "{HELPER}" && project_only "{proc}"'], input=text, capture_output=True,
                       text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout.splitlines()


def test_only_this_projects_processes_are_kept(tmp_path):
    proc = _proc(tmp_path, {11: "/home/fwdev/projects/polypanda_integ", 12: "/mnt/c/dev/Rubiknetic",
                            13: "/mnt/c/dev/Rubiknetic_wt_d45", 14: "/tmp", 15: "/home/fwdev/projects/other",
                            16: None})
    text = ("  PID COMMAND\n"
            "   11 /home/fwdev/projects/polypanda_integ/.venv/bin/python scripts/replay.py --cell 3\n"
            "   12 bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --pilot-of-record PR3\n"
            "   13 python -B experiments/D45_drop_injection/inject.py A03\n"
            "   14 /home/fwdev/.venvs/RUBIKNETIC/bin/python -B replay.py\n"
            "   15 python run.py --epochs 3\n"
            "   16 python -B experiments/D41_rca_replay/replay.py\n"
            "   17 python -B experiments/D41_rca_replay/replay.py\n")
    kept = [ln.split()[0] for ln in _filter(proc, text)]
    # 11, 15: other projects (dropped); 12, 13: cwd in this project; 14: this project's venv on the command line
    # (any case); 16: live, working directory unreadable (kept, fail safe); 17: exited (dropped)
    assert kept == ["12", "13", "14", "16"]


def test_lines_are_passed_through_unchanged(tmp_path):
    proc = _proc(tmp_path, {21: "/mnt/c/dev/Rubiknetic"})
    assert _filter(proc, "21 1 python -B experiments/E9_scored_g4/run.py scored\n") == \
        ["21 1 python -B experiments/E9_scored_g4/run.py scored"]
    assert _filter(proc, "") == []


def test_a_missing_proc_argument_is_an_error():
    r = subprocess.run(["bash", "-c", f'. "{HELPER}" && echo "1 x" | project_only'], capture_output=True, text=True,
                       timeout=30)
    assert r.returncode != 0 and "needs the proc directory" in r.stderr
