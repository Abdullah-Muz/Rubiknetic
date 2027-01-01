"""D63: cases of the one who read the repairs of the closing reading (REVIEW_CLOSING_2027-01-01.md, section 6). Stored plans, practice records and processes of its own. No MuJoCo, no planner."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import inspect  # noqa: E402
import json  # noqa: E402
import random  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paused_aim_check as C  # noqa: E402
import whereabouts as WA  # noqa: E402
from test_closing_d63 import RUN, kept, run, swapped  # noqa: E402
from test_d63_aim import aimed_pairs  # noqa: E402
from test_d63_repairs import SEEDS, STORED, as_if_paused, practice  # noqa: E402


# ---- the second look at the order
@pytest.mark.parametrize("n", SEEDS)
def test_no_good_tour_is_refused_wherever_it_paused(n):
    """Every place from before the first operation to behind the last one, also while arm B holds the cube; two pauses, also at one place; all places at once. Only the places between a receive and its half turn are refused, and for the angle."""
    assert C.problems(*practice(n)) == []
    ops = STORED[n]["ops"]
    end, pairs = len(ops), set(aimed_pairs(ops))
    good = [i for i in range(end + 1) if i not in pairs]
    assert good[0] == 0 and good[-1] == end
    for places in [[i] for i in good] + [[i, j] for i in good for j in good if i <= j and (j - i < 2 or i == 0 or j == end)] + [good]:
        assert C.problems(*as_if_paused(n, places)) == [], places
    for i in pairs:
        got = C.problems(*as_if_paused(n, [i]))
        assert len(got) == 1 and "was flown before pause 0 with no angle" in got[0], got


def test_the_second_look_uses_nothing_of_the_first(monkeypatch):
    names = {x.id for x in ast.walk(ast.parse(inspect.getsource(C.by_operations))) if isinstance(x, ast.Name)}
    assert not names & {k for k, v in vars(C).items() if getattr(v, "__module__", None) == "whereabouts"} and {"_V", "_CUBE", "_START"} <= names
    for k in ("START_GRASP", "START_R", "FACE", "MAX_ROLL"):                                       # its data spoiled as well
        monkeypatch.setattr(WA, k, None)
    assert all(C.by_operations(p["ops"]) is None for p in STORED.values())


def test_alone_it_refuses_every_wrong_order_that_the_first_refuses():
    r, wrong = random.Random(1), 0
    for n in SEEDS:
        ops, steps = STORED[n]["ops"], STORED[n]["steps"]
        for _ in range(60):
            i, j, k = sorted(r.sample(range(len(ops) + 1), 3))
            o, s = ([*x[:i], *x[j:k], *x[i:j], *x[k:]] for x in (ops, steps))
            a, b = WA.Where().follow(s)[1], C.by_operations(o)
            assert a is None or b is not None, (n, i, j, k, a)
            wrong += a is not None
    assert wrong > 300 and swapped(28174, 1, 4, 7)


# ---- SIGTERM
TWO = """
def fly():
    flying()
    try:
        os.kill(me, TERM); time.sleep(5)
    finally:                                                 # clearing up, while the first signal is still on its way out
        os.kill(me, TERM); time.sleep(0.05)
tour(fly)"""


def test_a_second_signal_while_the_first_is_on_its_way_costs_no_part(tmp_path):
    r = run(tmp_path, TWO)
    assert r.returncode == -signal.SIGTERM and kept(tmp_path) == ["broken.json", "record_so_far.json"], r.stderr[-500:]


def test_a_third_one_then_ends_it_at_once(tmp_path):
    """Somebody who catches the first and stays in his ``except`` must not keep the worker alive."""
    t = time.monotonic()
    r = run(tmp_path, """
def fly():
    flying()
    try:
        os.kill(me, TERM); time.sleep(5)
    except BaseException:
        os.kill(me, TERM); time.sleep(0.05); os.kill(me, TERM); time.sleep(40)
tour(fly)""")
    assert r.returncode == -signal.SIGTERM and time.monotonic() - t < 30


def test_it_dies_without_any_stderr_at_all(tmp_path):
    """Started with ``2>&-``: then ``sys.stderr`` is None, not a closed file."""
    body = """
assert sys.stderr is None
def fly():
    flying(); os.kill(me, TERM); time.sleep(5)
try:
    tour(fly)
except BaseException:
    pass"""
    r = subprocess.run(["bash", "-c", 'exec "$0" -B -c "$1" 2>&-', sys.executable, RUN.format(here=str(HERE), out=str(tmp_path / "kept"), body=body)], capture_output=True, text=True, timeout=60)
    assert r.returncode == -signal.SIGTERM and "went on" not in r.stdout and kept(tmp_path) == ["broken.json", "record_so_far.json"], (r.returncode, r.stdout)


def test_two_signals_while_the_parts_are_written(tmp_path):
    r = run(tmp_path, """
real = os.fsync
os.fsync = lambda fd: (os.kill(me, TERM), time.sleep(0.05), os.kill(me, TERM), real(fd))
def fly():
    flying(); os.kill(me, TERM); time.sleep(5)
tour(fly)""")
    assert r.returncode == -signal.SIGTERM and kept(tmp_path) == ["broken.json", "record_so_far.json"]


def test_a_signal_before_the_first_pause_leaves_its_text_and_ends_it(tmp_path):
    r = run(tmp_path, """
tour(lambda: (os.kill(me, TERM), time.sleep(5)))""")
    b = json.loads((tmp_path / "kept/x_1/broken.json").read_bytes())
    assert r.returncode == -signal.SIGTERM and kept(tmp_path) == ["broken.json"] and b["record_kept"] is False and b["ended_from_outside"] is True


@pytest.mark.parametrize("handler, code, files", [("lambda *_a: sys.exit(3)", 3, ["broken.json", "record_so_far.json"]), ("signal.SIG_IGN", 0, None)])
def test_a_runner_with_its_own_handler_keeps_its_own_way(tmp_path, handler, code, files):
    r = run(tmp_path, f"""
signal.signal(TERM, {handler})
def fly():
    flying(); os.kill(me, TERM); time.sleep(0.2)
tour(fly)""")
    assert r.returncode == code and kept(tmp_path) == files, r.stderr[-500:]


def test_a_signal_at_any_moment_around_the_error(tmp_path):
    """From outside, at forty moments around an error of the tour's own: always -15 and always both parts, or the signal came too early or too late for the tour."""
    seen = []
    for n in range(40):
        d = tmp_path / str(n)
        d.mkdir()
        p = subprocess.Popen([sys.executable, "-B", "-c", RUN.format(here=str(HERE), out=str(d / "kept"), body="""
def fly():
    flying(); print("flying", flush=True); time.sleep(0.02); raise ValueError("first")
tour(fly)""")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        assert p.stdout.readline() == "flying\n"
        time.sleep(0.015 + n * 0.0005)
        p.send_signal(signal.SIGTERM)
        p.communicate(timeout=60)
        seen.append(p.returncode)
        assert p.returncode in (-signal.SIGTERM, 1) and kept(d) == ["broken.json", "record_so_far.json"], n
    assert seen.count(-signal.SIGTERM) > 5
