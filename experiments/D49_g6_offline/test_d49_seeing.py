"""How the programs of this project see one another, asking again, and what is reported (reviews 8a0f205d N1, 267d8fa6 A1, A2, N4). No process is started here but git, so this file may run at any time.
Neither MuJoCo, planner, compiler nor simulation; the aiming programs are only read from git."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import runpy  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_compile_long as L  # noqa: E402
import g6_run_b as B  # noqa: E402

ONE = L.ONE
AIMING = "73c70220"                                                    # the aiming programs of step 3 (P-260)


@pytest.fixture(autouse=True)
def nothing_but_git(monkeypatch):
    real = subprocess.Popen

    def start(argv, *a, **k):
        assert argv[0] in ("git", "git.exe", "wslpath"), argv
        return real(argv, *a, **k)
    monkeypatch.setattr(subprocess, "Popen", start)


@pytest.fixture
def desk(tmp_path, monkeypatch):
    """Locks and results of its own, and a yes."""
    monkeypatch.setattr(ONE, "LOCKS", tmp_path)
    for m in (ONE, L):
        monkeypatch.setattr(m, "RESULTS", tmp_path / "results")
        monkeypatch.setattr(m, "approval_problems", lambda *a: [])
    (tmp_path / "results").mkdir()


PROGRAMS = {"run A or one plan": lambda: ONE.main(["--model", "/nowhere", "--run", "--approval", "P-999"]), "run B": lambda: B.main(["--plans", "528163", "--model", "/nowhere", "--approval", "P-999"]),
            "the long plans": lambda: L.main(["--sequence", "--model", "/nowhere", "--approval", "P-999"]), "one step": lambda: L.main(["--step", "compile-880021", "--model", "/nowhere", "--approval", "P-999"])}


# ---- seeing one another -------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# All names stand in made-up lists of processes, never in real ones: the aiming launcher takes a real process with such a name for a run, and refuses or waits (review 267d8fa6, A1).
PROJECT, PYTHON = "/mnt/c/dev/Rubiknetic_x", "/home/x/.venvs/rubiknetic/bin/python -B"


def listed(proc: Path, pid: int, cmd: str, parent: int = 1, cwd: str = PROJECT, maps: str = "") -> int:
    (proc / str(pid)).mkdir(parents=True)
    (proc / str(pid) / "cmdline").write_bytes(cmd.replace(" ", "\0").encode())
    (proc / str(pid) / "status").write_text(f"Name:\tx\nPPid:\t{parent}\n")
    (proc / str(pid) / "maps").write_text(maps)
    os.symlink(cwd, proc / str(pid) / "cwd")
    return pid


def aiming_looks():
    """``press_launch.others`` as the aiming launcher uses it, from git."""
    try:
        text = ONE.git("show", f"{AIMING}:experiments/D62_g4_repairs/press_launch.py")
    except (OSError, subprocess.SubprocessError):
        pytest.skip("the aiming programs are not in this repository")
    tree = ast.parse(text)
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "others" or isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "RUNS" for t in n.targets)]
    assert len(keep) == 2
    space = {"re": re, "os": os, "Path": Path}
    exec(compile("from __future__ import annotations\n" + "\n".join(ast.get_source_segment(text, n) for n in keep), "press_launch", "exec"), space)
    return space["others"]


def test_the_aiming_launcher_sees_our_run_by_the_name_of_its_starter_only(tmp_path):
    others = aiming_looks()
    listed(tmp_path, 10, f"{PYTHON} experiments/D49_g6_offline/g6_compile_long.py --sequence")
    listed(tmp_path, 11, "/usr/bin/python3.12 -S -s -P -B /mnt/c/dev/Rubiknetic_x/experiments/D49_g6_offline/g6_guard_child.py")
    assert others(tmp_path, 99) == []                                         # so it was before
    for n, line in enumerate((ONE.HERE / f).read_text().splitlines() for f in ("g6_long_window.sh", "g6_run_b_window.sh")):
        cmd = next(x for x in line if "replay_g6_compile.py" in x).split("python -B ")[1]
        listed(tmp_path, 20 + n, f"{PYTHON} {cmd}")                           # as the windows start it
    assert [x.split()[0] for x in sorted(others(tmp_path, 99))] == ["20", "21"]


@pytest.mark.parametrize("name, seen", [("aim3_launch.py", True), ("replay_aim_tours.py", True), ("press_launch.py", True), ("run.py", True), ("replay_g6_compile.py", True), ("aim3_read.py", False), ("test_run.py", False), ("prerun.py", False)])
def test_we_see_the_aiming_launcher_and_its_flights(tmp_path, monkeypatch, name, seen):
    listed(tmp_path, 10, f"{PYTHON} experiments/x/{name} --step tours")
    found = ONE.other_programs(tmp_path, 99)
    assert found == ([f"another program of this project runs: {name} (process 10)"] if seen else [])
    monkeypatch.setattr(ONE.CS, "busy", lambda: None)
    monkeypatch.setattr(ONE, "other_programs", lambda: found)
    assert ONE.in_the_way() == found


def test_another_project_is_left_alone(tmp_path):
    listed(tmp_path, 10, "/usr/bin/python3 -B run.py", cwd="/home/x/other")
    listed(tmp_path, 11, "less run.py")                                       # no Python and no shell script
    assert ONE.other_programs(tmp_path, 99) == []


def test_a_run_does_not_find_itself_or_what_started_it(tmp_path):
    listed(tmp_path, 10, "bash experiments/D49_g6_offline/g6_run_b_window.sh P-999")
    listed(tmp_path, 11, f"{PYTHON} experiments/D49_g6_offline/replay_g6_compile.py run_b --plans 1", parent=10)
    listed(tmp_path, 12, f"{PYTHON} experiments/D49_g6_offline/g6_compile_one.py --run", parent=11)
    assert ONE.other_programs(tmp_path, 12) == []
    assert ONE.other_programs(tmp_path, 99) == ["another program of this project runs: replay_g6_compile.py (process 11)"]


def test_the_starter_hands_over_everything_and_the_windows_use_it(tmp_path, monkeypatch):
    """Run inside this process: a real one would carry the name."""
    shutil.copy(ONE.HERE / "replay_g6_compile.py", tmp_path)
    (tmp_path / "g6_run_b.py").write_text("import sys\nassert __name__ == '__main__'\nsys.exit('|'.join(sys.argv))\n")
    for argv, says in ((["run_b", "--plans", "1 2"], f"{tmp_path / 'g6_run_b.py'}|--plans|1 2"), (["something"], "Nothing is replayed"), ([], "Nothing is replayed")):
        monkeypatch.setattr(sys, "argv", ["x", *argv])
        with pytest.raises(SystemExit) as e:
            runpy.run_path(str(tmp_path / "replay_g6_compile.py"), run_name="__main__")
        assert says in str(e.value.code)
    programs = runpy.run_path(str(ONE.HERE / "replay_g6_compile.py"))["PROGRAMS"]
    assert all((ONE.HERE / n).is_file() for n in programs.values())
    assert b"replay_g6_compile.py long --sequence" in (ONE.HERE / "g6_long_window.sh").read_bytes() and b"replay_g6_compile.py run_b --plans" in (ONE.HERE / "g6_run_b_window.sh").read_bytes()


# ---- asking again, and what is reported (review 267d8fa6, A2 and N4) ------------------------------------------------------------------------------------------------------------------------------
@pytest.fixture
def quick(monkeypatch):
    """A clock that only ``sleep`` moves, and a machine that fits."""
    t = [0.0]
    monkeypatch.setattr(ONE.time, "monotonic", lambda: t[0])
    monkeypatch.setattr(ONE.time, "sleep", lambda s: t.__setitem__(0, t[0] + s))
    monkeypatch.setattr(ONE, "windows_free_mb", lambda: 9000)
    monkeypatch.setattr(ONE, "idle_shares", lambda s: {3: 0.95})
    return t


def test_it_asks_again_for_some_minutes_and_then_gives_up(quick, monkeypatch, capsys):
    way = [["a reads run.py"]] * 3 + [[]]
    monkeypatch.setattr(ONE, "in_the_way", lambda: way.pop(0))
    assert ONE.what_passes(600.0) == ([], 9000, 3, 0.95) and quick[0] == 60 and capsys.readouterr().out.count("a reads run.py") == 3
    monkeypatch.setattr(ONE, "in_the_way", lambda: ["aim3_launch.py"])
    quick[0] = 0.0
    assert ONE.what_passes(600.0)[0] == ["aim3_launch.py"] and quick[0] == 600
    assert ONE.what_passes()[0] == ["aim3_launch.py"] and quick[0] == 600     # without patience: at once
    monkeypatch.setattr(ONE, "in_the_way", lambda: [])
    for name, v in (("windows_free_mb", lambda: 100), ("idle_shares", lambda s: {3: 0.1})):
        with monkeypatch.context() as m:
            m.setattr(ONE, name, v)
            assert len(ONE.what_passes()[0]) == 1


def test_only_later_steps_are_patient(desk, tmp_path, monkeypatch):
    asked, ok = [], {"exit_code": 0, "result": "x", "inside_sha256": ONE.GU.CHILD_SHA256, "list_sha256": ONE.GU.sha256(ONE.CS.LIST)}

    def step(argv):
        s = argv[argv.index("--step") + 1]
        asked.append("--patient" in argv)
        (tmp_path / f"results/g6_long_{s}_1.json").write_text(json.dumps(ok))
        return 0

    def plan(seed, model, pid, patient=False):
        asked.append(patient)
        (tmp_path / f"results/g6_compile_one_{seed}_1.json").write_text(json.dumps(ok))
        return 0
    monkeypatch.setattr(L, "start_step", step)
    monkeypatch.setattr(B, "one", plan)
    assert PROGRAMS["the long plans"]() == 0 and asked == [False, True, True, True, True]
    asked.clear()
    assert B.main(["--plans", "528163,528165", "--model", "/nowhere", "--approval", "P-999"]) == 0 and asked == [False, True]


@pytest.mark.parametrize("code", [41, 42, 43, 44, 52, 53, 54, 9])
def test_every_end_but_the_good_one_says_report_once(desk, tmp_path, monkeypatch, capsys, code):
    monkeypatch.setattr(L, "start_step", lambda a: code)
    monkeypatch.setattr(B, "one", lambda *a: code)
    monkeypatch.setattr(L, "one_step", lambda *a: code)
    monkeypatch.setattr(ONE, "work", lambda a: code)
    for program in ("the long plans", "run B", "one step", "run A or one plan"):
        assert PROGRAMS[program]() == code
        assert capsys.readouterr().out.count("REPORT THIS") == 1, program


def test_a_good_end_and_a_step_of_a_sequence_do_not_say_it(desk, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ONE, "work", lambda a: 0)
    monkeypatch.setattr(L, "one_step", lambda *a: 51)                         # NO PLAN is an answer
    assert PROGRAMS["run A or one plan"]() == 0 and PROGRAMS["one step"]() == 51 and "REPORT THIS" not in capsys.readouterr().out
    monkeypatch.setattr(ONE, "work", lambda a: 42)
    monkeypatch.setattr(L, "one_step", lambda *a: 42)
    monkeypatch.setattr(ONE, "holder", lambda kind: os.getppid() if kind == "sequence" else None)
    assert PROGRAMS["run A or one plan"]() == 42 == PROGRAMS["one step"]() and "REPORT THIS" not in capsys.readouterr().out      # the sequence says it
