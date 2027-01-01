"""D63: keep.py read once more, for G5's runner (2027-01-01). Two places were left where a SIGTERM cost every part. Processes of its own; no MuJoCo, no planner."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_closing_d63 import RUN, kept, run  # noqa: E402

BOTH = ["broken.json", "record_so_far.json"]


def test_a_second_signal_in_the_middle_of_the_first_ones_handler_costs_no_part(tmp_path):
    """Before, it was neither the first nor "on its way" and ended the process at once. ``os.getpid`` is called in the handler: the second signal is sent exactly there."""
    r = run(tmp_path, """
real, n = os.getpid, []
def getpid():
    if pause.rec and not n:
        n.append(1); os.kill(me, TERM)
    return real()
os.getpid = getpid
def fly():
    flying(); os.kill(me, TERM); time.sleep(5)
tour(fly)""")
    assert r.returncode == -signal.SIGTERM and kept(tmp_path) == BOTH, r.stderr[-500:]


def test_two_signals_at_once_as_timeout_sends_them(tmp_path):
    """``timeout`` sends SIGTERM to its child and then to the child's whole group, so the child gets it twice within microseconds. Before, 51 of 200 tours lost everything by it (gaps of 0 to 38 microseconds)."""
    for n in range(40):
        d = tmp_path / str(n)
        d.mkdir()
        p = subprocess.Popen([sys.executable, "-B", "-c", RUN.format(here=str(HERE), out=str(d / "kept"), body="""
def fly():
    flying(); print("flying", flush=True)
    while True:
        sum(range(50))
tour(fly)""")], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        assert p.stdout.readline() == "flying\n"
        time.sleep(0.01)
        p.send_signal(signal.SIGTERM)
        until = time.perf_counter() + (n % 20) * 2e-6
        while time.perf_counter() < until:
            pass
        p.send_signal(signal.SIGTERM)
        p.communicate(timeout=60)
        assert p.returncode == -signal.SIGTERM and kept(d) == BOTH, n


def test_a_signal_between_an_error_and_the_saving_of_its_parts_costs_none(tmp_path):
    """The tour has failed by itself and nothing is saved yet. Before, the signal's exception left ``tour`` past the saving. Sent at the first line of the ``except``."""
    r = run(tmp_path, """
failed = []
def watch(frame, event, _arg):
    if frame.f_code.co_filename != K.__file__ or frame.f_code.co_name != "tour":
        return watch if event == "call" else None
    if event == "exception":
        failed.append(1)
    elif event == "line" and len(failed) == 1:
        line = open(K.__file__).read().splitlines()[frame.f_lineno - 1]
        if "except" not in line:
            failed.append(2); sys.settrace(None); frame.f_trace = None
            os.kill(me, TERM)
    return watch
def fly():
    flying(); raise ValueError("first")
sys.settrace(watch)
tour(fly)""")
    b = json.loads((tmp_path / "kept/x_1/broken.json").read_bytes()) if kept(tmp_path) else None
    assert r.returncode == -signal.SIGTERM and kept(tmp_path) == BOTH, (r.returncode, r.stderr[-800:])
    assert b["ended_from_outside"] is True and "ValueError: first" in "".join(b["where"])
