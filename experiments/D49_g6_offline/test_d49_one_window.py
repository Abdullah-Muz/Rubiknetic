"""One window only, and seeing one another (review 8a0f205d, N1): real small processes, stand-ins for the work. Neither MuJoCo, planner, compiler nor simulation; the aiming programs are only read from git."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_compile_long as L  # noqa: E402
import g6_run_b as B  # noqa: E402

ONE = L.ONE
AIMING = "73c70220"                                                    # the aiming programs of step 3 (P-260)
HEAD = "import sys, time\nsys.modules['mujoco'] = None\nfrom pathlib import Path\nimport g6_compile_one as ONE, g6_run_b as B\nONE.LOCKS = Path({d!r})\n"


@pytest.fixture
def small(tmp_path, monkeypatch):
    """Small processes that are ended at the end of the test; each prints a line when it is ready."""
    monkeypatch.setattr(ONE, "LOCKS", tmp_path)
    monkeypatch.setattr(ONE, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(L, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(ONE, "approval_problems", lambda *a: [])
    monkeypatch.setattr(L, "approval_problems", lambda *a: [])
    (tmp_path / "results").mkdir()
    started = []

    def start(code: str = "", argv: list | None = None, wait=True, **k):
        p = subprocess.Popen(argv or [sys.executable, "-B", "-c", HEAD.format(d=str(tmp_path)) + code], cwd=k.pop("cwd", ONE.HERE), stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONPATH": f"{ONE.REPO / 'src'}:{ONE.HERE}"}, **k)
        started.append(p)
        if wait:
            assert p.stdout.readline().strip() == "ready"
        return p
    yield start
    for p in started:
        if p.poll() is None:
            p.kill()
        p.wait()
        p.stdout.close()


def hold(kind):
    return f"with ONE.only_one({kind!r}):\n    print('ready', flush=True)\n    time.sleep(60)\n"


PROGRAMS = {"run A or one plan": lambda: ONE.main(["--model", "/nowhere", "--run", "--approval", "P-999"]), "a kept plan": lambda: ONE.main(["--model", "/nowhere", "--kept", "x.json"]),
            "run B": lambda: B.main(["--plans", "528163", "--model", "/nowhere", "--approval", "P-999"]), "the long plans": lambda: L.main(["--sequence", "--model", "/nowhere", "--approval", "P-999"]),
            "one step": lambda: L.main(["--step", "compile-880021", "--model", "/nowhere", "--approval", "P-999"]), "a kept step": lambda: L.main(["--kept", "compile-880021_x", "--model", "/nowhere"])}


@pytest.mark.parametrize("kind", ONE.KINDS)
@pytest.mark.parametrize("program", PROGRAMS)
def test_a_second_window_is_refused_and_uses_no_try(small, tmp_path, monkeypatch, capsys, kind, program):
    for m, n in ((ONE, "ready"), (L, "ready"), (L, "start_step"), (B, "one")):
        monkeypatch.setattr(m, n, lambda *a: pytest.fail("it went on"))
    p = small(hold(kind))
    assert PROGRAMS[program]() == 43 and f"process {p.pid}" in (out := capsys.readouterr().out) and "no try is used" in out
    assert list((tmp_path / "results").iterdir()) == []
    assert L.main(["--status"]) == 45 and f"AT WORK NOW in another window: process {p.pid}" in capsys.readouterr().out


@pytest.mark.parametrize("sig", [signal.SIGKILL, signal.SIGTERM])
def test_the_lock_is_gone_with_the_process_even_if_a_child_of_it_lives_on(small, tmp_path, sig):
    p = small("import subprocess\nc = None\nwith ONE.only_one('sequence'):\n    c = subprocess.Popen(['sleep', '20'])\n    (Path(ONE.LOCKS) / 'child').write_text(str(c.pid))\n    print('ready', flush=True)\n    time.sleep(60)\n")
    assert ONE.holder("sequence") == p.pid
    p.send_signal(sig)
    p.wait()
    child = int((tmp_path / "child").read_text())
    try:
        os.kill(child, 0)                                                     # it still runs
        assert ONE.holder("sequence") is None and (tmp_path / "rubiknetic_g6_compile_sequence.lock").exists()
        with ONE.only_one("sequence"):
            assert ONE.holder("sequence") == os.getpid()
        assert ONE.holder("sequence") is None
    finally:
        os.kill(child, signal.SIGKILL)


def test_asking_takes_nothing_and_gives_nothing_up(small):
    p = small(hold("step"))
    for _ in range(300):
        assert ONE.holder("step") == p.pid
    with pytest.raises(ONE.Refused), ONE.only_one("sequence"):
        pytest.fail("two windows")
    with ONE.only_one("sequence") if p.kill() or p.wait() else pytest.fail():
        ONE.holder("sequence"), ONE.at_work(), ONE.holder("step")             # own lock is still held afterwards
        q = subprocess.run([sys.executable, "-B", "-c", HEAD.format(d=str(ONE.LOCKS)) + "print(ONE.holder('sequence'))"], cwd=ONE.HERE, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ONE.REPO / "src")})
        assert int(q.stdout) == os.getpid()


def test_of_many_that_begin_together_at_most_one_gets_through(small, tmp_path):
    at = time.time() + 2.5
    code = f"time.sleep(max(0, {at} - time.time()))\ntry:\n    with ONE.only_one(sys.argv[-1]):\n        print('in', flush=True)\n        time.sleep(1.5)\nexcept ONE.Refused:\n    print('refused')\n"
    code = HEAD.format(d=str(tmp_path)) + code
    ps = [small(argv=[sys.executable, "-B", "-c", code, k], wait=False) for k in ("sequence", "step") * 3]
    said = [p.stdout.read().strip() for p in ps]
    assert said.count("in") <= 1 and said.count("refused") >= 5, said


def test_the_steps_of_a_sequence_get_through_and_a_stranger_does_not(small, tmp_path, capsys):
    step = HEAD.format(d=str(tmp_path)) + "with ONE.only_one('step'):\n    (Path(ONE.LOCKS) / 'went').write_text('x')\n    time.sleep(3)\nsys.exit(41)\n"
    (tmp_path / "step.py").write_text(step)
    p = small(f"ONE.RESULTS = Path({str(tmp_path / 'results')!r})\nONE.approval_problems = lambda *a: []\nB.COMMAND = [sys.executable, '-B', {str(tmp_path / 'step.py')!r}]\nprint('ready', flush=True)\n"
              "sys.exit(B.main(['--plans', '528163', '--model', '/x', '--approval', 'P-999']))\n")
    end = time.monotonic() + 10
    while not (tmp_path / "went").exists():
        assert time.monotonic() < end and p.poll() is None
        time.sleep(0.02)
    assert ONE.holder("sequence") == p.pid and ONE.holder("step") not in (None, p.pid)
    with pytest.raises(ONE.Refused), ONE.only_one("step"):
        pytest.fail("two steps")
    assert p.wait(timeout=10) == 41 and ONE.at_work() == ""


# ---- seeing one another -------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def named(folder: Path, name: str, small, *args):
    """A process of that name that only sleeps, in a folder of this project."""
    folder.mkdir(exist_ok=True)
    (folder / name).write_text("import sys, time\nprint('ready', flush=True)\ntime.sleep(60)\n")
    return small(argv=[sys.executable, "-B", str(folder / name), *args], cwd=folder)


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


def test_the_aiming_launcher_sees_our_run_by_the_name_of_its_starter_only(small, tmp_path):
    others, home = aiming_looks(), tmp_path / "Rubiknetic_x"
    p = named(home, "g6_compile_long.py", small)
    assert not any(x.startswith(f"{p.pid} ") for x in others())               # so it was before
    shutil.copy(ONE.HERE / "replay_g6_compile.py", home)
    p = small(argv=[sys.executable, "-B", str(home / "replay_g6_compile.py"), "long", "--sequence"], cwd=home)
    assert any(x.startswith(f"{p.pid} ") for x in others())


@pytest.mark.parametrize("name, seen", [("aim3_launch.py", True), ("replay_aim_tours.py", True), ("press_launch.py", True), ("run.py", True), ("replay_g6_compile.py", True), ("aim3_read.py", False), ("test_run.py", False)])
def test_we_see_the_aiming_launcher_and_its_flights(small, tmp_path, name, seen):
    p = named(tmp_path / "Rubiknetic_x", name, small)
    assert any(f"(process {p.pid})" in x for x in ONE.other_programs()) is seen
    if seen:
        assert any(f"(process {p.pid})" in x for x in ONE.in_the_way())


def test_another_project_is_left_alone(small, tmp_path):
    (home := tmp_path / "other").mkdir()
    (home / "run.py").write_text("print('ready', flush=True)\nimport time\ntime.sleep(60)\n")
    exe = Path("/usr/bin/python3")                                            # not the Python of this project: its folder has the project's name
    if not exe.exists() or "rubiknetic" in str(home).lower():
        pytest.skip("no other Python here")
    p = small(argv=[str(exe), "-B", "run.py"], cwd=home)
    assert not any(f"(process {p.pid})" in x for x in ONE.other_programs())


def test_a_run_does_not_find_itself_or_what_started_it(tmp_path):
    (home := tmp_path / "Rubiknetic_x").mkdir()
    shutil.copy(ONE.HERE / "replay_g6_compile.py", home)
    (home / "g6_run_b.py").write_text(f"import subprocess, sys\nsys.exit(subprocess.run([sys.executable, '-B', {str(home / 'run.py')!r}, *sys.argv[1:]]).returncode)\n")
    (home / "run.py").write_text(HEAD.format(d=str(tmp_path)) + "import json, os\nprint(json.dumps([os.getpid(), os.getppid(), ONE.other_programs(), sys.argv[1:]]))\nsys.exit(7)\n")
    p = subprocess.run([sys.executable, "-B", str(home / "replay_g6_compile.py"), "run_b", "--plans", "1 2"], capture_output=True, text=True, cwd=home, env={**os.environ, "PYTHONPATH": f"{ONE.REPO / 'src'}:{ONE.HERE}"})
    me, parent, found, args = json.loads(p.stdout)
    assert p.returncode == 7 and args == ["--plans", "1 2"] and not any(f"(process {n})" in x for x in found for n in (me, parent))


def test_the_starter_knows_three_programs_and_the_windows_use_it():
    import replay_g6_compile as R
    assert all((ONE.HERE / n).is_file() for n in R.PROGRAMS.values())
    assert b"replay_g6_compile.py long --sequence" in (ONE.HERE / "g6_long_window.sh").read_bytes() and b"replay_g6_compile.py run_b --plans" in (ONE.HERE / "g6_run_b_window.sh").read_bytes()
    assert subprocess.run([sys.executable, "-B", str(ONE.HERE / "replay_g6_compile.py"), "something"], capture_output=True).returncode == 1
