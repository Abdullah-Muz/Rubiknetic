"""Run B's order of plans (g6_run_b.py), with a small stand-in for ``g6_compile_one.py``: nothing is compiled, no guarded process is started."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_compile_one as ONE  # noqa: E402
import g6_run_b as B  # noqa: E402

STUB = '''
import json, signal, sys, time
from pathlib import Path
d = Path(%r)
seed = sys.argv[sys.argv.index("--plan") + 1]
with open(d / "asked", "a") as f: f.write(" ".join(sys.argv[1:]) + "\\n")
todo = json.loads((d / "todo.json").read_text()).get(seed, 0)
if todo == "wait":
    def end(*_):
        (d / "ended").write_text("in good order"); sys.exit(42)
    signal.signal(signal.SIGTERM, end)
    (d / "waiting").write_text("x")
    time.sleep(60)
if todo in (0, 41, 42):
    (d / f"g6_compile_one_{seed}_1.json").write_text(json.dumps({"exit_code": todo, "result": {0: "SAME", 41: "DIFFERENT", 42: "NOT FINISHED"}[todo], "seconds": 600.0, "inside_sha256": %r, "list_sha256": %r}))
sys.exit(todo)
'''


@pytest.fixture(autouse=True)
def alone(tmp_path, monkeypatch):
    """No lock of a real window is asked for, and what else runs on this machine does not matter here (test_d49_one_window.py)."""
    monkeypatch.setattr(ONE, "LOCKS", tmp_path)
    monkeypatch.setattr(ONE, "other_programs", lambda: [])


@pytest.fixture
def desk(tmp_path, monkeypatch, capsys):
    (tmp_path / "stub.py").write_text(STUB % (str(tmp_path), ONE.GU.CHILD_SHA256, ONE.GU.sha256(ONE.CS.LIST)))
    monkeypatch.setattr(B, "COMMAND", [sys.executable, "-B", str(tmp_path / "stub.py")])
    monkeypatch.setattr(ONE, "RESULTS", tmp_path)
    monkeypatch.setattr(ONE, "approval_problems", lambda pid, s: [] if pid == "P-999" else [f"{pid} does not name seq_{s}"])

    def go(plans, todo=None, *more, pid="P-999"):
        (tmp_path / "todo.json").write_text(json.dumps(todo or {}))
        code = B.main(["--plans", plans, "--model", "/nowhere", "--approval", pid, *more])
        return code, capsys.readouterr().out, [x.split("--plan ")[1].split()[0] for x in (tmp_path / "asked").read_text().splitlines()] if (tmp_path / "asked").exists() else []
    return tmp_path, go


def test_all_same_one_after_the_other(desk):
    d, go = desk
    code, out, asked = go("528163,528170")
    assert code == 0 and asked == ["528163", "528170"] and "ALL SAME" in out and "2 of 2 are SAME" in out
    assert "--run --approval P-999 --plan 528163" in (d / "asked").read_text()
    assert go("528163,528170")[2] == asked                                    # done already: nothing is begun again


@pytest.mark.parametrize("code, word", [(41, "DIFFERENT"), (42, "NOT FINISHED"), (43, "REFUSED"), (44, "PROGRAM ERROR"), (7, "code 7")])
def test_it_stops_at_the_first_thing_that_is_not_same_and_goes_on_later(desk, code, word):
    d, go = desk
    got, out, asked = go("528165,528163,528170", {"528163": code})
    assert got == code and asked == ["528165", "528163"] and f"STOPPED at seq_528163: {word}. No further plan is begun." in out and "1 of 3 are SAME" in out
    for f in d.glob("g6_compile_one_528163_*"):
        f.unlink()
    got, _, asked = go("528165,528163,528170")
    assert got == 0 and asked == ["528165", "528163", "528163", "528170"]     # the first one is not made twice


def test_code_0_without_a_result_is_not_same(desk, monkeypatch):
    d, go = desk
    (d / "stub.py").write_text("import sys\nopen(%r, 'a').write('--plan 528163 x\\n')\n" % str(d / "asked"))
    code, out, _ = go("528163,528170")
    assert code == 44 and "no result file" in out


def test_same_with_another_guard_does_not_count(desk):
    d, go = desk
    (d / "g6_compile_one_528163_0.json").write_text(json.dumps({"exit_code": 0, "result": "SAME", "inside_sha256": "0", "list_sha256": "0"}))
    assert go("528163")[2] == ["528163"]


def test_refusals_and_status_start_nothing(desk):
    _, go = desk
    for plans in ("", "x", "528164", "528163,528163", "528163,1"):
        assert go(plans)[0] == 43
    code, out, asked = go("528163,528170", pid="P-1")
    assert code == 43 and "does not name seq_528163" in out and "does not name seq_528170" in out and asked == []
    code, out, asked = go("528163,528165", None, "--status")
    assert code == ONE.DRY and asked == [] and "0 of 2 are SAME; left: about 29 minutes at the pace of run A, 42 at that of round 3" in out


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGHUP, signal.SIGKILL])
def test_if_it_is_ended_the_run_is_ended_in_good_order(desk, sig):
    d, _ = desk
    (d / "todo.json").write_text(json.dumps({"528163": "wait"}))
    code = (f"import sys\nsys.modules['mujoco'] = None\nfrom pathlib import Path\nimport g6_run_b as B, g6_compile_one as ONE\nB.COMMAND = [sys.executable, '-B', {str(d / 'stub.py')!r}]\nONE.RESULTS = ONE.LOCKS = Path({str(d)!r})\n"
            "ONE.approval_problems = lambda *a: []\nsys.exit(B.main(['--plans', '528163,528170', '--model', '/x', '--approval', 'P-999']))\n")
    p = subprocess.Popen([sys.executable, "-B", "-c", code], cwd=B.HERE, stdout=subprocess.DEVNULL, env={**os.environ, "PYTHONPATH": str(ONE.REPO / "src")})
    try:
        end = time.monotonic() + 20
        while not (d / "waiting").exists():
            assert time.monotonic() < end and p.poll() is None
            time.sleep(0.02)
        p.send_signal(sig)
        assert p.wait(timeout=10) == (-9 if sig == signal.SIGKILL else 42)
        while not (d / "ended").exists():
            assert time.monotonic() < end
            time.sleep(0.02)
        assert (d / "asked").read_text().count("\n") == 1                      # the second plan was not begun
    finally:
        if p.poll() is None:
            p.kill()


def test_the_window_script_hands_over_row_and_plans():
    text = (B.HERE / "g6_run_b_window.sh").read_bytes()
    assert b"\r" not in text and b'--plans "$2"' in text and b'--approval "$1"' in text and b"setsid" not in text and b"nohup" not in text
