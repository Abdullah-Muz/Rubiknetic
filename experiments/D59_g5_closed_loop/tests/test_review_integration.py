"""Attacks of the independent reading of the joined state (REVIEW_INTEGRATION_2027-01-01.md). Each of them got through at cde47f4a. Stand-ins only; no MuJoCo, no planner of G4."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import loop_runner as R
import rescore_robot as RR
import robot_check as RC
import robot_tour as RT
import sealed
import standin_executor as SE
import test_integration_g5 as T
from test_integration_g5 import change, planner, run, whole  # noqa: F401  (fixtures)

REACHES = '''
import os, socket
def cut(b): os.truncate(b.decode(), 0); return b"x"
def rights(b): os.chmod(b.decode(), 0); return b"x"
def time(b): os.utime(b.decode(), (0, 0)); return b"x"
def parcel(b): socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"U D", ("127.0.0.1", 45999)); return b"x"
def name(b): socket.getaddrinfo("localhost", 80); return b"x"
def kill(b): os.kill(os.getppid(), 0); return b"x"
def nothing(b): return b"x"
'''


@pytest.mark.parametrize("what", ["cut", "rights", "time", "parcel", "name", "kill"])
def test_the_sealed_process_changes_no_file_and_sends_nothing(tmp_path, what):
    """``sealed.py`` promised it; only opening for writing and ``connect`` were refused."""
    (tmp_path / "p").mkdir()
    (tmp_path / "p/reaches.py").write_text(REACHES)
    f = tmp_path / "plan.json"
    f.write_bytes(b"x" * 9)
    before = f.stat()
    assert sealed.call("reaches:nothing", b"", hidden=[], paths=[tmp_path / "p"]) == b"x"
    with pytest.raises(sealed.Opened, match="event "):
        sealed.call(f"reaches:{what}", str(f).encode(), hidden=[f], paths=[tmp_path / "p"])
    after = f.stat()
    assert (after.st_size, after.st_mode, after.st_mtime_ns) == (before.st_size, before.st_mode, before.st_mtime_ns)


def test_the_sealed_process_ends_with_whoever_asked_it(tmp_path):
    (tmp_path / "long_work.py").write_text("import time\ndef go(b):\n    time.sleep(60)\n    return b'x'\n")
    code = f"import sys; sys.path.insert(0, {str(Path(sealed.HERE))!r}); import sealed; sealed.call('long_work:go', b'', hidden=[], paths=[{str(tmp_path)!r}])"
    x = subprocess.Popen([sys.executable, "-B", "-c", code])
    children = Path(f"/proc/{x.pid}/task/{x.pid}/children")
    for _ in range(200):
        if children.read_text().split():
            break
        time.sleep(0.05)
    (kid,) = map(int, children.read_text().split())
    time.sleep(1.0)                                          # until it has asked to be told
    x.kill()
    x.wait()
    for _ in range(100):
        if T.gone(kid):
            return
        time.sleep(0.05)
    os.kill(kid, signal.SIGKILL)
    raise AssertionError("it goes on for nobody")


def test_no_path_of_anybody_stands_in_the_witness(tmp_path, planner, monkeypatch):  # noqa: F811
    """The line of an interruption took over the text of the error, and a full disk names the file."""
    real = RT.write_new
    monkeypatch.setattr(RT, "write_new", lambda p, b: real(p, b) if Path(p).name != RT.RECORD else (_ for _ in ()).throw(OSError(28, "No space left on device", str(p))))
    it = T.Run(tmp_path, planner)
    with pytest.raises(R.Interrupted, match="No space left on device: 'record.json'"):
        it.go(T.here(planner))
    assert str(tmp_path) not in json.dumps(it.lines())


@pytest.mark.parametrize("text, short", [("OSError: [Errno 28] No space left: '/home/some body/run_tours/x/record.json'", "OSError: [Errno 28] No space left: 'record.json'"), ("could not lock config file /home/a/b.git/config: File exists", "could not lock config file config: File exists"),
                                         ("bad C:\\Users\\a\\x.json here", "bad x.json here"), ("No such file: \"/home/some body's/x y.json\"", 'No such file: "x y.json"'), ("no route to host", "no route to host"), ("3 of 4 / 5", "3 of 4 / 5")])
def test_what_a_text_keeps_of_a_path(text, short):
    assert RT.no_paths(text) == short


def test_no_line_of_the_witness_takes_over_a_path(tmp_path):
    """Lines that do not come from a broken tour too, for example a failure of the network."""
    import witness as W
    W.write(tmp_path / "r.jsonl", "network", "a", number=1, reason="git push: could not read /home/some/body/witness.git")
    (line,) = W.path_of(tmp_path / "r.jsonl").read_text().splitlines()
    assert json.loads(line)["reason"] == "git push: could not read witness.git"


def test_a_start_waits_for_the_worker_that_a_dead_runner_has_left(tmp_path, planner):  # noqa: F811
    """The runner is killed, and somebody gives the same command again at once. The old worker still saves (8 seconds here): the next start named half a folder, and the run was INVALID for ever."""
    it = T.Run(tmp_path, planner)
    x = subprocess.Popen([sys.executable, "-B", "-c", T.RUNNER.format(paths=sys.path, tmp=str(tmp_path)).replace('"long"', '"slow"')], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    pids = []
    T.when_it_flies(it, lambda pid: (pids.append(pid), x.kill())).join()
    x.wait(60)
    assert not T.gone(pids[0])
    assert RT.nobody_flies(it.out, 0.0) is False
    T.stop_after(it, T.here(planner), 1)
    assert T.gone(pids[0])
    (line,) = it.lines("stopped")
    assert line["late"] and set(line["kept"]["files"]) == T.PARTS and line["kept"]["not_saved"] == {}
    it.go(T.here(planner))
    assert it.judge()["verdict"]["status"] == "REPORTED"


def test_if_the_old_worker_does_not_end_no_start_is_used(tmp_path, planner, monkeypatch):  # noqa: F811
    it = T.Run(tmp_path, planner)
    T.stop_after(it, T.here(planner), 1)
    held = RT.lock(it.out)
    monkeypatch.setattr(RT, "WAIT_BEFORE_KILL_S", 0.3)
    starts = (it.out / "STARTS.txt").read_bytes()
    with pytest.raises(R.Refusal, match="has not ended yet"):
        it.go(T.here(planner))
    assert (it.out / "STARTS.txt").read_bytes() == starts
    held.close()
    T.stop_after(it, T.here(planner), 1)


def test_a_worker_whose_runner_is_already_gone_flies_nothing(tmp_path):
    """The runner can die before the worker has asked to be told of it."""
    job = {**T.JOB, "tid": "x", "run": str(tmp_path / "run"), "runner": 1}
    r = subprocess.run([sys.executable, "-B", str(RT.WORKER)], input=json.dumps(job).encode() + b"\n", capture_output=True)
    assert r.returncode == 4 and r.stdout == b"" and not any(tmp_path.iterdir())


OTHER_TOUR = {"the two-layer grip": (lambda rec: rec.update(hold="straddle"), "with the grip straddle")}


@pytest.mark.parametrize("what", sorted(OTHER_TOUR))
def test_a_tour_flown_in_another_way_than_registered_makes_the_run_invalid(run, what):  # noqa: F811
    """Neither judge looked at grip or seed."""
    do, words = OTHER_TOUR[what]
    change(run, "S7-C03", do)
    c = run.judge()
    assert c["status"] == "INVALID" and any(words in x for x in c["verdict"]["problems"])
    row = next(t for t in run.doc["trials"] if t["tid"] == "S7-C03")
    assert RR.look(row, run.record("S7-C03"), run.out)["fits"] is False


def test_the_seed_of_the_list_is_the_seed_that_was_flown(whole):  # noqa: F811
    it, _ = whole
    row, r = next(t for t in it.doc["trials"] if t["tid"] == "S7-C03"), it.record("S7-C03")
    assert RC.look({**row, "seed": 28163}, r, it.out, True) == ([], []) and RR.look({**row, "seed": 28163}, r, it.out) == {"fits": True, "angles": True}
    assert "the robot flew with seed 28163, the list names 5" in RC.look({**row, "seed": 5}, r, it.out, True)[0] and RR.look({**row, "seed": 5}, r, it.out)["fits"] is False


@pytest.mark.parametrize("channel, kind, fits", [("camera", "post_turn", False), ("robot", "final", False), ("camera", "final", True)])
def test_a_stop_that_the_robot_did_not_make_proves_no_catch(whole, channel, kind, fits):  # noqa: F811
    """"The camera stopped the tour", and the robot's own record shows that it flew on to the end of its list. At the last look of all there is nothing left to stop."""
    it, _ = whole
    row, r = next(t for t in it.doc["trials"] if t["tid"] == "S7-C03"), it.record("S7-C03")
    r["runtime"]["end"] = {"how": "SAFE_STOP", "channel": channel, "final_label": "UNKNOWN"}
    r["runtime"]["points"][-1]["kind"] = kind
    said = RC.look(row, r, it.out, False)[0]
    assert (said == []) is fits and RR.look(row, r, it.out)["fits"] is fits, said


def test_the_robots_record_of_a_stopped_tour_is_still_accepted(whole):  # noqa: F811
    it, _ = whole
    for t in it.doc["trials"]:
        r = it.record(t["tid"])
        assert RC.look(t, r, it.out, False) == ([], []) and RR.look(t, r, it.out) == {"fits": True, "angles": True}
