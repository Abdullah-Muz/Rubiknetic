"""Reviewer's second look at run A, g6-offline-tools at cd592e40. UNSCORED. The author's toy takes the compiler's place; no MuJoCo, no planner, no compile, no window of the desktop. ``OPEN``: passes while the gap exists.
Run with G6_TREE, from this folder."""
import sys
sys.modules["mujoco"] = None
import json, os, pty, signal, subprocess, time
from pathlib import Path
import pytest
TREE = Path(os.environ["G6_TREE"])
D49 = TREE / "experiments/D49_g6_offline"
sys.path[:0] = [str(D49), str(TREE / "src")]
import g6_compile_one as ONE
import g6_compiler_start as CS
import test_d49_compile_one as T
from test_d49_compile_one import go  # noqa: F401
ENV = {**os.environ, "PYTHONPATH": f"{TREE / 'src'}:{D49}"}


def under_a_terminal(line, env=None, seconds=60):
    """Runs a shell line with a terminal of its own and returns what came out."""
    pid, t = pty.fork()
    if pid == 0:
        os.chdir("/")
        os.execve("/bin/bash", ["bash", "-c", line], env or ENV)
    text, end = b"", time.monotonic() + seconds
    try:
        while time.monotonic() < end:
            text += os.read(t, 4096)
    except OSError:
        pass
    os.close(t)
    os.waitpid(pid, 0)
    return text.decode(errors="replace").replace("\r", "")


# ---- 5. what the start script starts --------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_start_script_starts_exactly_the_run_of_the_card(tmp_path):
    """HOME points to a folder in which "python" only writes down how it was called."""
    py = tmp_path / ".venvs/rubiknetic/bin/python"
    py.parent.mkdir(parents=True)
    py.write_text("#!/bin/bash\nprintf '%s\\n' \"$@\" \"cwd $PWD\" \"nice $(nice)\" \"omp $OMP_NUM_THREADS\" \"tty $(tty)\"\nexit 41\n")
    py.chmod(0o755)
    base = os.nice(0)
    out = under_a_terminal(f"bash {D49}/g6_run_a_window.sh P-262", {**ENV, "HOME": str(tmp_path)}).splitlines()
    assert out[:9] == ["-B", "experiments/D49_g6_offline/g6_compile_one.py", "--model", "/mnt/c/dev/Rubiknetic", "--run", "--approval", "P-262", "--plan", "528164"]
    assert out[9] == f"cwd {TREE}" and out[10] == f"nice {min(19, base + 15)}" and out[11] == "omp 1" and out[12].startswith("tty /dev/pts/") and out[13:] == ["exit 41"]
    out = under_a_terminal(f"bash {D49}/g6_run_a_window.sh P-262 528170", {**ENV, "HOME": str(tmp_path)}).splitlines()
    assert out[8] == "528170"
    assert b"\r" not in (D49 / "g6_run_a_window.sh").read_bytes()             # the author's test reads it as text and could not see one


# ---- 2. nobody reads, or nobody is there ---------------------------------------------------------------------------------------------------------------------------------------------
DRIVER = '''
import json, sys
sys.modules["mujoco"] = None
from pathlib import Path
import g6_compile_one as ONE, g6_guard as G, test_d49_compile_one as T
d = Path(sys.argv[1])
(d / "toy.py").write_text(T.TOY % "pass")
(d / "toy.json").write_bytes(T.FILE.read_bytes())
m = d / "checkout" / ONE.STORED.format(ONE.RUN_A)
m.parent.mkdir(parents=True); m.write_bytes(T.FILE.read_bytes())
ONE.LIMITS = G.Limits(60, 400)
real = G.call
def call(*a, tell=None, **k):
    import time
    for i in range(3):
        tell(60.0 * i, 100.0, False); time.sleep(0.2)
    return real(*a, tell=tell, **k)
ONE.GU.call = call
p = G.Program("toy", G.pinned(["toy.py", "toy.json"], d), disk=True)
print("first line", flush=True)
sys.exit(ONE.run(p, ONE.planning_result(T.STORED), T.D, ONE.RUN_A, d / "checkout", {"approval": "P-999"}, d / "out.json", d / "raw/x.json"))
'''


def test_a_reader_that_goes_away_does_not_end_the_run_while_the_window_is_there(tmp_path):
    """A real closed pipe, with a terminal: ``head`` takes one line and leaves."""
    (tmp_path / "driver.py").write_text(DRIVER)
    under_a_terminal(f"cd {D49}; {sys.executable} -B {tmp_path}/driver.py {tmp_path} | head -1; sleep 0.2")
    end = time.monotonic() + 20
    while json.loads((tmp_path / "out.json").read_text())["result"] == "BEGUN, NO END" and time.monotonic() < end:
        time.sleep(0.2)
    r = json.loads((tmp_path / "out.json").read_text())
    assert r["result"] == "SAME" and len((tmp_path / "raw/x.log").read_text().splitlines()) == 3


def test_the_question_for_the_window_does_not_depend_on_what_is_read_or_written(tmp_path):
    """/dev/tty is the terminal of the session, not the output: all three handles elsewhere, still a window; without a terminal, none."""
    ask = f"{sys.executable} -B -c 'import g6_compile_one as O, sys; open(sys.argv[1], \"w\").write(str(O.window()))'"
    under_a_terminal(f"cd {D49}; {ask} {tmp_path}/a < /dev/null > /dev/null 2>&1")
    subprocess.run(["setsid", "bash", "-c", f"cd {D49}; {ask} {tmp_path}/b"], env=ENV, stdin=subprocess.DEVNULL, check=True)
    assert (tmp_path / "a").read_text() == "True" and (tmp_path / "b").read_text() == "False"


# ---- 3. is the result always written? --------------------------------------------------------------------------------------------------------------------------------------------------
def test_OPEN_a_signal_in_the_last_moment_leaves_no_result_but_the_plan(go, tmp_path, monkeypatch):
    """After the compile and the comparison, while the result is put together, a signal still goes up as ``Stopped``. The trace says BEGUN, NO END, although the plan is there."""
    real = CS.clean

    def late(text, *a):
        if text.startswith("{") and '"exit_code"' in text:
            os.kill(os.getpid(), signal.SIGHUP)
            time.sleep(0.05)
        return real(text, *a)
    monkeypatch.setattr(ONE.CS, "clean", late)
    old = {s: signal.getsignal(s) for s in ONE.ENDS}
    try:
        with pytest.raises(ONE.Stopped):
            go()
    finally:
        for s, h in old.items():
            signal.signal(s, h)
    kept = json.loads((tmp_path / "raw/0.json").read_text())
    assert json.loads((tmp_path / "out0.json").read_text())["result"] == "BEGUN, NO END"
    assert ONE.compare(T.STORED, kept)["same"]                                # so the comparison can be made again without a new run


def test_a_signal_during_the_comparison_still_gives_a_result(go, monkeypatch):
    real = ONE.compare
    monkeypatch.setattr(ONE, "compare", lambda a, b: (os.kill(os.getpid(), signal.SIGHUP), time.sleep(0.05), real(a, b))[2])
    code, r, keep = go()
    assert code == 42 and r["kind"] == "stopped" and "SIGHUP" in r["text"] and real(T.STORED, json.loads(keep.read_text()))["same"]


def test_OPEN_a_plan_that_cannot_be_put_aside_is_lost(go, monkeypatch):
    """The answer is in memory, but the comparison comes only after the file. A disk that refuses the file for a moment costs the try."""
    real = Path.write_text

    def held(self, *a, **k):
        if self.parent.name == "raw":
            raise PermissionError(13, "held")
        return real(self, *a, **k)
    monkeypatch.setattr(Path, "write_text", held)
    code, r, _ = go()
    assert code == 44 and r["kind"] == "comparison" and "PermissionError" in r["text"] and "comparison" not in r


# ---- 4. the processor ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("which", [0, -1])
def test_FACT_the_guarded_process_has_its_processor_and_can_read_its_number(tmp_path, which):
    """Also with the highest one, which it then shares with the program that watches it. The number is there without a call to the kernel (vDSO), before and after "ready". It was always the lowest one until now; now it says which one was idle."""
    n = sorted(os.sched_getaffinity(0))[which]
    (tmp_path / "burn.py").write_text("import ctypes, os\nlibc = ctypes.CDLL(None)\nA = libc.sched_getcpu\nN = A()\ndef prepare():\n    def f():\n        n = 0\n        for i in range(60_000_000): n += i\n        return {'loaded': True, 'n': n, 'cpu': [N, A()]}\n    return {'loaded': f}\n")
    code = ("import sys, time, json, g6_guard as G, g6_compile_one as ONE\nfrom pathlib import Path\nONE.give_processor(int(sys.argv[2]))\nseen, real = [], G._processor_s\n"
            "G._processor_s = lambda pid: seen.append((time.monotonic(), real(pid))) or 0.0\na = G.call('loaded', [], G.Program('burn', G.pinned(['burn.py'], Path(sys.argv[1])), disk=True), G.Limits(90, 300))\n"
            "s = [x for x in seen if x[1] > 0.3]\nprint(json.dumps([a.reply['cpu'], (s[-1][1] - s[0][1]) / (s[-1][0] - s[0][0])]))\n")
    r = subprocess.run([sys.executable, "-B", "-c", code, str(tmp_path), str(n)], cwd=D49, env=ENV, capture_output=True, text=True, timeout=100)
    cpu, share = json.loads(r.stdout)
    print(f"processor {n}: the process hears {cpu}; it got {share:.2f} of it")
    assert cpu == [n, n] and share > 0.5


def test_the_yes_and_the_unused_try():
    assert ONE.approval_problems("P-262", 528164) == [] and ONE.approval_problems("P-262", 528163) == ["P-262 does not name seq_528163"]
    assert ONE.tried_before(528164, "P-262") == [] and not list(ONE.RESULTS.glob("g6_compile_one_*"))
