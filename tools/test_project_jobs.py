"""Tests of tools/project_jobs.sh (project_only, mujoco_pids, project_jobs) on a synthetic proc folder: no real process
is read or started. Cases added 2026-12-22 for docs/REVIEW_FREEZE_FIXES_2026-12-22.md findings 3 and 4."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("project_jobs.sh")
OTHER_MAPS = "7f00 r-xp /usr/lib/x86_64-linux-gnu/libc.so.6\n"
VENV_MUJOCO = "7f00 r-xp /home/fwdev/.venvs/rubiknetic/lib/python3.12/site-packages/mujoco/libmujoco.so.3.3.0\n"
OTHER_MUJOCO = "7f00 r-xp /home/fwdev/projects/polypanda_integ/.venv/lib/python3.12/site-packages/mujoco/libmujoco.so.3.3.0\n"


def _p(proc, pid, cwd=None, maps=None, environ=None, cmdline=None):
    """One fake process. A file left out (None) is unreadable, as /proc of another user's process."""
    d = proc / str(pid)
    d.mkdir(parents=True)
    if cwd is not None:
        (d / "cwd").symlink_to(cwd)                   # dangling is fine: only readlink and -d are used
    if maps is not None:
        (d / "maps").write_text(maps)
    if environ is not None:
        (d / "environ").write_bytes(b"\0".join(e.encode() for e in environ) + b"\0")
    if cmdline is not None:
        (d / "cmdline").write_bytes(b"\0".join(a.encode() for a in cmdline) + b"\0")
    return d


def _run(func, proc, text, *extra):
    r = subprocess.run(["bash", "-c", f'set -euo pipefail; . "{HELPER}"; {func} "$@"', "x", str(proc), *extra],
                       input=text, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout.splitlines()


def _pids(lines):
    return [ln.split()[0] for ln in lines]


def test_only_this_projects_processes_are_kept(tmp_path):
    proc = tmp_path / "proc"
    _p(proc, 11, "/home/fwdev/projects/polypanda_integ", OTHER_MAPS, ["VIRTUAL_ENV=/home/fwdev/projects/polypanda_integ/.venv"])
    _p(proc, 12, "/mnt/c/dev/Rubiknetic", OTHER_MAPS, [])
    _p(proc, 13, "/mnt/c/dev/Rubiknetic_wt_d45", OTHER_MAPS, [])
    _p(proc, 14, "/tmp", OTHER_MAPS, [])
    _p(proc, 15, "/home/fwdev/projects/other", OTHER_MAPS, [])
    _p(proc, 16)                                       # live, working directory unreadable
    text = ("  PID COMMAND\n"
            "   11 /home/fwdev/projects/polypanda_integ/.venv/bin/python scripts/replay.py --cell 3\n"
            "   12 bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --pilot-of-record PR3\n"
            "   13 python -B experiments/D45_drop_injection/inject.py A03\n"
            "   14 /home/fwdev/.venvs/RUBIKNETIC/bin/python -B replay.py\n"
            "   15 python run.py --epochs 3\n"
            "   16 python -B experiments/D41_rca_replay/replay.py\n"
            "   17 python -B experiments/D41_rca_replay/replay.py\n")
    # 11, 15: other projects (dropped); 12, 13: cwd in this project; 14: this project's venv on the command line
    # (any case); 16: live, working directory unreadable (kept, fail safe); 17: exited (dropped)
    assert _pids(_run("project_only", proc, text)) == ["12", "13", "14", "16"]


@pytest.mark.parametrize("case", ["venv_module_mapped", "activated_venv_only", "clone_tree", "maps_unreadable"])
def test_finding_3_scratch_clone_jobs_are_kept(tmp_path, case):
    """Review finding 3: an activated venv, a relative script and a scratch clone whose path has no "rubiknetic"."""
    proc = tmp_path / "proc"
    clone = tmp_path / "scratchpad" / "clone"         # no "rubiknetic" in the path
    clone.mkdir(parents=True)
    env = ["HOME=/home/fwdev", "PATH=/usr/bin"]
    if case == "venv_module_mapped":                   # numpy or mujoco from the project venv is loaded
        _p(proc, 21, str(clone), VENV_MUJOCO, env)
    elif case == "activated_venv_only":                # the venv is activated, nothing of it mapped yet
        _p(proc, 21, str(clone), OTHER_MAPS, env + ["VIRTUAL_ENV=/home/fwdev/.venvs/rubiknetic"])
    elif case == "clone_tree":                         # a clone of this repository, system python
        (clone / "src" / "rubiknetic").mkdir(parents=True)
        _p(proc, 21, str(clone), OTHER_MAPS, env)
    else:                                              # cwd readable, maps not: kept (fail safe)
        _p(proc, 21, str(clone), None, env)
    line = "21 python -B experiments/D41_rca_replay/replay.py --preset R1\n"
    assert _pids(_run("project_only", proc, line)) == ["21"]


def test_finding_3_the_same_job_of_another_project_is_dropped(tmp_path):
    proc = tmp_path / "proc"
    clone = tmp_path / "scratchpad" / "clone"
    clone.mkdir(parents=True)
    _p(proc, 22, str(clone), OTHER_MUJOCO, ["VIRTUAL_ENV=/home/fwdev/projects/polypanda_integ/.venv"])
    assert _run("project_only", proc, "22 python -B scripts/replay.py\n") == []
    _p(proc, 23, str(clone), OTHER_MAPS, None)         # environment unreadable alone keeps nothing
    assert _run("project_only", proc, "23 python -B scripts/replay.py\n") == []


@pytest.mark.parametrize("case", ["orphan_spawn_worker", "pytest", "replay_pr2", "gif_recorder"])
def test_finding_4_mujoco_mapped_project_processes_are_found_without_a_pattern(tmp_path, case):
    """Review finding 4: jobs the launcher patterns miss; the launcher passes no pattern match (empty stdin)."""
    proc = tmp_path / "proc"
    argv = {"orphan_spawn_worker": ["/home/fwdev/.venvs/rubiknetic/bin/python", "-c",
                                    "from multiprocessing.spawn import spawn_main; spawn_main(tracker_fd=5, pipe_handle=7)",
                                    "--multiprocessing-fork"],
            "pytest": ["python", "-B", "-m", "pytest", "-q", "tests/test_g4_criteria.py"],
            "replay_pr2": ["python", "-B", "experiments/D51_pr2_rca/replay_pr2.py", "--seed", "28153"],
            "gif_recorder": ["python", "-B", "experiments/D50_tour_gif/make_tour_gif.py", "--seed", "28146"]}[case]
    _p(proc, 31, "/mnt/c/dev/Rubiknetic", VENV_MUJOCO, [], argv)
    _p(proc, 32, "/home/fwdev/projects/polypanda_integ", OTHER_MUJOCO, [], ["python", "train.py"])
    _p(proc, 33, "/mnt/c/dev/Rubiknetic", OTHER_MAPS, [], ["bash"])
    out = _run("project_jobs", proc, "")
    assert _pids(out) == ["31"], out                   # 32: another project's MuJoCo job; 33: no libmujoco
    assert argv[0] in out[0]                           # the command line is shown


def test_project_jobs_merges_skips_and_deduplicates(tmp_path):
    proc = tmp_path / "proc"
    _p(proc, 41, "/mnt/c/dev/Rubiknetic", VENV_MUJOCO, [], ["python", "-B", "experiments/E9_scored_g4/run.py", "smoke"])
    _p(proc, 42, "/mnt/c/dev/Rubiknetic", VENV_MUJOCO, [], ["python", "-B", "x.py"])
    _p(proc, 43, "/mnt/c/dev/Rubiknetic", OTHER_MAPS, [], ["bash", "run_pilot.sh"])
    out = _run("project_jobs", proc, "41 1 python -B experiments/E9_scored_g4/run.py smoke\n43 1 bash run_pilot.sh\n",
               "42")
    assert _pids(out) == ["41", "43"], out             # 41 once (pattern and map); 42 skipped by pid; 43 by pattern
    assert out[0] == "41 1 python -B experiments/E9_scored_g4/run.py smoke"


def test_unreadable_maps_are_not_listed_by_mujoco_pids(tmp_path):
    proc = tmp_path / "proc"
    _p(proc, 51, "/mnt/c/dev/Rubiknetic", None, [], ["python"])
    assert _run("mujoco_pids", proc, "") == []
    assert _run("project_jobs", proc, "") == []


def test_lines_are_passed_through_unchanged(tmp_path):
    proc = tmp_path / "proc"
    _p(proc, 21, "/mnt/c/dev/Rubiknetic", OTHER_MAPS, [])
    assert _run("project_only", proc, "21 1 python -B experiments/E9_scored_g4/run.py scored\n") == \
        ["21 1 python -B experiments/E9_scored_g4/run.py scored"]
    assert _run("project_only", proc, "") == []
    assert _run("project_jobs", proc, "") == []        # no input and no libmujoco: nothing, exit 0


@pytest.mark.parametrize("func", ["project_only", "mujoco_pids", "project_jobs"])
def test_a_missing_proc_argument_is_an_error(func):
    r = subprocess.run(["bash", "-c", f'. "{HELPER}" && echo "1 x" | {func}'], capture_output=True, text=True,
                       timeout=30)
    assert r.returncode != 0 and "needs the proc directory" in r.stderr


def test_ls4_adds_this_exact_helper_to_the_queue_branch():
    """LS4 (g4-pr2-rca) creates tools/project_jobs.sh; its content must be this file, byte for byte."""
    patch = (Path(__file__).parent / "launcher_scope" / "LS4_after_pilot_queue_project_only.patch").read_text()
    block = patch.split("diff --git a/tools/project_jobs.sh b/tools/project_jobs.sh\n", 1)[1].split("\ndiff --git ", 1)[0]
    assert "new file mode 100644" in block
    body = block.split("\n@@ ", 1)[1].split("\n", 1)[1]
    added = "".join(ln[1:] + "\n" for ln in body.split("\n") if ln.startswith("+"))
    assert added == HELPER.read_text()
    for p in ("LS1_fault_smoke_d3_project_only.patch", "LS2_d45_run_stage0_project_only.patch",
              "LS3_run_scored_project_only.patch"):
        text = (Path(__file__).parent / "launcher_scope" / p).read_text()
        assert ". tools/project_jobs.sh || die" in text and "project_jobs " in text and "/../../tools/project_jobs.sh" not in text
