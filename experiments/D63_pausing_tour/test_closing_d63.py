"""D63: what the closing reading of 2027-01-01 changed (REVIEW_CLOSING_2027-01-01.md). Stored plans, practice records, the toy and processes of its own. No MuJoCo, no planner."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paused_aim_check as C  # noqa: E402
import whereabouts as WA  # noqa: E402
from test_d63_repairs import AG, SEEDS, STORED, as_if_paused, practice  # noqa: E402

D28 = HERE.parent / "D28_g4_planner/results/compiled"
ORDERS = ((28173, 6, 8, 10), (28174, 1, 4, 7), (28181, 4, 7, 10), (28181, 22, 24, 26), (28182, 18, 20, 22))


# ---- the judge's check
def swapped(n, i, j, k):
    """Two plans in the wrong order, hashes and gaps right (as in test_d63_repairs.py)."""
    ops = STORED[n]["ops"]
    rec, raw = as_if_paused(n, [i, j, k])
    a, b = rec["pauses"][:2]
    for f in ("plan", "plan_sha256"):
        a[f], b[f] = b[f], a[f]
    new = [*ops[:i], *ops[j:k], *ops[i:j], *ops[k:]]
    for e, upto in zip(rec["pauses"], (i + k - j, k, len(ops))):
        e["angle_table"] = AG.gaps([*new[:upto], *([{"op": "pause"}] if upto < len(ops) else [])])
    return rec, raw


@pytest.mark.parametrize("case", ORDERS)
def test_a_fault_in_whereabouts_does_not_hide_a_wrong_order(case, monkeypatch):
    """The pause asks whereabouts.py before the plan is flown. If that says yes to everything, the judge must not say yes for the same reason."""
    rec, raw = swapped(*case)
    monkeypatch.setattr(WA.Where, "follow", lambda self, steps: (self, None))
    assert any("from the operations alone" in x for x in C.problems(rec, raw)), case


def test_the_second_book_keeping_agrees_with_the_first_on_every_stored_plan():
    """Rounds 3 and 4. The plans of round 1 were made before the compiler kept arm A's joints together; there it finds the known fault of a whole turn (P-195) and nothing else."""
    of = lambda d: [p for f in sorted((D28 / d).glob("seq_*.json")) if (p := json.loads(f.read_bytes())).get("fail") is None]  # noqa: E731
    plans, old = of("pilot_r4") + of("pilot_r3"), [C.by_operations(p["ops"]) for p in of("pilot_d10")]
    assert len(plans) == 20 and len(old) == 6 and all(x is None or "begins 6.283 rad away" in x for x in old) and any(old)
    wrong = [0, 0]
    for p in plans:
        assert WA.Where().follow(p["steps"])[1] is None and C.by_operations(p["ops"]) is None
        for i in range(len(p["ops"]) - 1):                                                       # neighbours change places: both must say the same
            s, o = list(p["steps"]), list(p["ops"])
            s[i:i + 2], o[i:i + 2] = s[i:i + 2][::-1], o[i:i + 2][::-1]
            a, b = WA.Where().follow(s)[1], C.by_operations(o)
            assert a is None or b is not None, (p["meta"]["seed"], i, a, b)                      # the second is stricter: it also knows arm A's joints
            wrong[a is not None] += 1
    assert wrong[1] > 300


def test_a_stop_at_one_place_and_operations_done_up_to_another_do_not_pass():
    """The record of a whole tour, called an early stop: five turns more than that stop allows."""
    for n in SEEDS:
        rec, raw = practice(n)
        rec["safe_stop"] = {"op": 2, "k": 1, "reason": "made up", "state": "KNOWN", "t": 1.0}
        assert C.problems(rec, raw) == [f"the tour stopped at operation 2, but {len(STORED[n]['ops'])} operations are said to be done"]


# ---- SIGTERM
RUN = """
import sys
sys.modules["mujoco"] = None
sys.path.insert(0, {here!r})
import os, signal, time, types
from pathlib import Path
import keep as K
me, TERM = os.getpid(), signal.SIGTERM
out = Path({out!r})
ho = types.SimpleNamespace(PHASES=["a"])
pause = types.SimpleNamespace(log=[], rec=None, h=None)
def flying():
    pause.rec = {{"seed": 1}}
def tour(fly):
    K.tour(types.SimpleNamespace(scored_tour=fly, PAUSE=pause, HO=ho), out, "x")
{body}
print("went on", flush=True)
"""


def run(tmp_path, body, **how):
    return subprocess.run([sys.executable, "-B", "-c", RUN.format(here=str(HERE), out=str(tmp_path / "kept"), body=body)], text=True, timeout=60, **{"capture_output": True, **how})


def kept(tmp_path):
    d = tmp_path / "kept/x_1"
    return sorted(f.name for f in d.iterdir()) if d.is_dir() else None


def test_a_kill_while_another_error_is_being_saved_costs_no_part(tmp_path):
    r = run(tmp_path, """
real = os.fsync
os.fsync = lambda fd: (os.kill(me, TERM), real(fd))
def fly():
    flying(); raise ValueError("first")
tour(fly)""")
    assert r.returncode == -signal.SIGTERM and kept(tmp_path) == ["broken.json", "record_so_far.json"], (r.returncode, r.stderr[-800:])
    assert json.loads((tmp_path / "kept/x_1/broken.json").read_bytes())["error"] == "ValueError: first"


def test_it_dies_although_nobody_reads_its_stderr(tmp_path):
    """The one who started it has gone: writing to the closed pipe fails. Before, that error took the place of the kill, and the process lived on."""
    r = run(tmp_path, """
os.fsync = lambda fd: (_ for _ in ()).throw(OSError(28, "full"))
a, b = os.pipe(); os.close(a); os.dup2(b, 2)
def fly():
    flying(); os.kill(me, TERM); time.sleep(5)
try:
    tour(fly)
except BaseException:
    pass""")
    assert r.returncode == -signal.SIGTERM and "went on" not in r.stdout, r.returncode
    assert kept(tmp_path) == ["broken.json.incomplete", "record_so_far.json.incomplete"]


def test_a_second_signal_ends_a_tour_that_swallowed_the_first(tmp_path):
    """An exception out of a signal can get lost, for example in a callback of the simulator (not tried with MuJoCo). Before, every later SIGTERM was ignored and the worker flew on to its end."""
    t = time.monotonic()
    r = run(tmp_path, """
def fly():
    flying()
    for _ in range(2):
        try:
            os.kill(me, TERM); time.sleep(0.2)
        except BaseException:
            pass
    time.sleep(40)
tour(fly)""")
    assert r.returncode == -signal.SIGTERM and time.monotonic() - t < 30


def test_an_error_that_takes_the_place_of_the_signals_is_marked_and_still_ends_by_the_signal(tmp_path):
    r = run(tmp_path, """
def fly():
    flying()
    try:
        os.kill(me, TERM); time.sleep(5)
    except BaseException:
        raise RuntimeError("an error in a callback")
tour(fly)""")
    b = json.loads((tmp_path / "kept/x_1/broken.json").read_bytes())
    assert r.returncode == -signal.SIGTERM and b["error"] == "RuntimeError: an error in a callback" and b["ended_from_outside"] is True


def test_a_handler_installed_during_the_tour_is_left_alone(tmp_path):
    r = run(tmp_path, """
mine = lambda *_a: print("the runner's own", flush=True)
tour(lambda: signal.signal(TERM, mine) and None)
assert signal.getsignal(TERM) is mine
os.kill(me, TERM)""")
    assert r.returncode == 0 and r.stdout.split("\n")[:2] == ["the runner's own", "went on"], r.stderr[-500:]


def test_a_forked_process_ends_by_the_signal_and_saves_nothing(tmp_path):
    r = run(tmp_path, """
def fly():
    flying()
    p = os.fork()
    if p == 0:
        time.sleep(30); os._exit(7)
    time.sleep(0.3); os.kill(p, TERM)
    print(os.waitstatus_to_exitcode(os.waitpid(p, 0)[1]), flush=True)
tour(fly)""")
    assert r.returncode == 0 and r.stdout.split("\n")[:2] == [str(-signal.SIGTERM), "went on"] and kept(tmp_path) is None, r.stdout + r.stderr[-500:]


def test_a_hard_kill_in_the_middle_of_a_part_leaves_nothing_that_looks_whole(tmp_path):
    r = run(tmp_path, """
real, n = os.fsync, []
def third(fd):
    n.append(fd)
    if len(n) == 2:
        os.kill(me, signal.SIGKILL)
    real(fd)
os.fsync = third
def fly():
    flying(); raise ValueError("first")
tour(fly)""")
    assert r.returncode == -signal.SIGKILL and kept(tmp_path) == ["broken.json", "record_so_far.json.incomplete"]


# ---- M3: the last U turn can wait until the cube is back in the start grasp
def moved_to_the_end(steps):
    """For every turn: if the cube comes into arm A's start grasp after it and before the next turn, with that same face free there, the plan up to that moment with the turn made there and not before.
    Gives (number of such places, number at which ``whereabouts`` follows the changed plan, that is without rolling arm B's last joint beyond 180 degrees)."""
    n = fits = 0
    at = [i for i, s in enumerate(steps) if s["kind"] == "turn"]
    for i, j in zip(at, [*at[1:], len(steps)]):
        for m in range(i + 1, j):
            w, why = WA.Where().follow(steps[:m + 1])
            assert why is None
            if (w.holder, w.grasp) != ("A", WA.START_GRASP):
                continue
            there = {**steps[i], "edge": ["turn", WA.START_GRASP, *list(steps[i]["edge"])[2:]], "face_dir": "+x"}
            new = [*steps[:i], *steps[i + 1:m + 1], there]
            if (w.R[0][WA.np.flatnonzero(WA.FACE[steps[i]["move"][0]])[0]] * sum(WA.FACE[steps[i]["move"][0]])) != 1:
                continue
            n, fits = n + 1, fits + (WA.Where().follow(new)[1] is None)
            assert len(new) == m + 1                                                             # not one operation more
    return n, fits


def test_making_the_turn_at_the_end_costs_no_operation_in_the_stored_plans():
    got = [moved_to_the_end(json.loads(f.read_bytes())["steps"]) for d in ("pilot_r4", "pilot_r3", "pilot_d10") for f in sorted((D28 / d).glob("seq_*.json"))]
    print("places, of these within the roll:", sum(a for a, _ in got), sum(b for _, b in got))
    assert sum(a for a, _ in got) > 0


def test_of_the_58_rows_the_last_turn_of_u_is_a_half_turn_and_can_be_made_last():
    from rubiknetic.cube_logic import CubieCube, random_scramble
    c = json.loads((HERE / "results/second_plans_2027-01-01.json").read_bytes())
    assert len(c["their_numbers"]) == 58
    for n in c["their_numbers"]:
        h = [str(m) for m in random_scramble(3, 886000 + n)]
        i = max(i for i, m in enumerate(h) if m[0] == "U")
        assert h[i] == "U2" and all(m[0] == "D" for m in h[i + 1:]), h
        m = random_scramble(3, 886000 + n)
        assert CubieCube().apply_all(m) == CubieCube().apply_all([*m[:i], *m[i + 1:], m[i]])     # the same cube if U2 comes last

