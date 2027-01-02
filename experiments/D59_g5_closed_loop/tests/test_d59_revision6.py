"""Revision 6: git's own settings, failures of the network, tours that were stopped. Made-up tours, MuJoCo blocked; the "remote" is a git folder on this disk."""
from __future__ import annotations

import json
import subprocess

import pytest

import camera_planner as CP
import fake_frames as FF
import fake_loop_executor as F
import loop_runner as R
import pushed as P
import registered_aid as RA
import rescore_form as SF
import test_d59_revision4 as T
import witness as W
from rubiknetic.g5_scoring import runio as IO


@pytest.fixture(scope="module")
def planner():
    return CP.PlanFromReading()


def bare(p):
    subprocess.run(["git", "init", "--quiet", "--bare", str(p)], check=True)
    return p


# ------------------------------------------------------------------------------------------------------------------- S1
@pytest.fixture
def two(tmp_path, monkeypatch):
    """(the pinned address, another folder that has the witness branch)."""
    here, there = bare(tmp_path / "pinned.git"), bare(tmp_path / "other.git")
    P.Remote({"url": str(there), "branch": "w", "file": "f"}, tmp_path / "x.git").publish(b"the other one\n")
    return here, there


@pytest.mark.parametrize("way", ["GIT_CONFIG_GLOBAL", "HOME", "XDG_CONFIG_HOME", "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "GIT_DIR", "the folder's own settings", "an include in the folder"])
def test_no_setting_of_git_leads_elsewhere(tmp_path, monkeypatch, two, way):
    here, there = two
    turn = f'[url "{there}"]\n\tinsteadOf = {here}\n\tpushInsteadOf = {here}\n'
    r = P.Remote({"url": str(here), "branch": "w", "file": "f"}, tmp_path / "store.git")
    assert r.read() is None
    f = tmp_path / "home" / {"XDG_CONFIG_HOME": "git/config"}.get(way, ".gitconfig")
    f.parent.mkdir(parents=True)
    f.write_text(turn)
    if way == "GIT_CONFIG_COUNT":
        for k, v in (("COUNT", "1"), ("KEY_0", f"url.{there}.insteadOf"), ("VALUE_0", str(here))):
            monkeypatch.setenv(f"GIT_CONFIG_{k}", v)
    elif way == "GIT_CONFIG_PARAMETERS":
        monkeypatch.setenv(way, f"'url.{there}.insteadof'='{here}'")
    elif way == "GIT_DIR":
        monkeypatch.setenv(way, str(there))
    elif way == "the folder's own settings":
        (r.store / "config").write_text(P.OWN_SETTINGS + turn)
    elif way == "an include in the folder":
        (r.store / "config").write_text(P.OWN_SETTINGS + f"[include]\n\tpath = {f}\n")
    else:
        monkeypatch.setenv(way, str(f if way == "GIT_CONFIG_GLOBAL" else tmp_path / "home"))
    assert r.read() is None
    r.publish(b"mine\n")
    out = subprocess.run(["git", "--git-dir", str(here), "show", "w:f"], capture_output=True, env={"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/nonexistent"}).stdout
    assert out == b"mine\n" and P.Remote({"url": str(there), "branch": "w", "file": "f"}, tmp_path / "y.git").read()["bytes"] == b"the other one\n"
    assert [b for _, b in SF._versions({"url": str(here), "branch": "w", "file": "f"})] == [b"mine\n"]            # the re-scorer's own way


def test_a_setting_that_got_through_is_refused(tmp_path, monkeypatch, two):
    here, there = two
    monkeypatch.setattr(P, "OWN_SETTINGS", P.OWN_SETTINGS + f'[url "{there}"]\n\tinsteadOf = {here}\n')
    with pytest.raises(P.Conflict, match="not ours"):
        P.Remote({"url": str(here), "branch": "w", "file": "f"}, tmp_path / "store.git").publish(b"x\n")


# ------------------------------------------------------------------------------------------------------------------- S2
def test_the_network_is_tried_a_fixed_number_of_times(tmp_path, planner, monkeypatch):
    w, waits = RA.World(tmp_path, planner, monkeypatch), []
    monkeypatch.setattr(P, "WAIT_S", 7.0), monkeypatch.setattr(P, "sleep", waits.append)
    real, n = P.Remote.publish, [0]

    def publish(self, b):
        n[0] += 1
        if n[0] > 4:                                                     # start, begin, pause (since 2027-01-01) and record of C01 are there
            raise P.RemoteError("made up: no route")
        return real(self, b)
    monkeypatch.setattr(P.Remote, "publish", publish)
    ex = w.executor()
    with pytest.raises(R.Interrupted, match="no route"):
        w.run(ex)
    assert waits == [7.0] * (P.TRIES - 1) and n[0] == 4 + P.TRIES and ex.calls == ["S7-C01"]
    rows = [json.loads(x) for x in W.path_of(w.reg).read_text().splitlines()]
    assert [x["number"] for x in rows if x["kind"] == "network"] == list(range(1, P.TRIES + 1)) and "no route" in rows[-2]["reason"]
    assert rows[-1]["kind"] == "stopped" and (rows[-1]["reason"], rows[-1]["checks"], rows[-1]["frames_bytes"]) == ("network, before the tour began", 0, 0)
    monkeypatch.setattr(P.Remote, "publish", real)
    w.run(ex)
    c = w.judge()
    x = c["verdict"]["witness"]
    assert c["status"] == "REPORTED" and not c["differences"], (c["differences"], c["verdict"]["problems"])
    assert len(IO.read_lines(w.out / IO.STARTS)) == 2                    # the stop has cost a start
    assert x["network_failures"] == P.TRIES and x["restarted"] == {"S7-C02": 2} and x["doubtful"] == [] and x["stops"]["S7-C02"][0]["seen"] == "part"


def test_a_remote_that_contradicts_is_not_tried_again(tmp_path, planner, monkeypatch):
    w, waits = RA.World(tmp_path, planner, monkeypatch), []
    monkeypatch.setattr(P, "sleep", waits.append)

    def conflict(self, b):
        raise P.Conflict("made up")
    monkeypatch.setattr(P.Remote, "publish", conflict)
    with pytest.raises(R.Interrupted):
        w.run()
    assert waits == []


# ------------------------------------------------------------------------------------------------------------------- S4
class Stops(F.FakeLoopExecutor):
    """S7-C02 is stopped at check ``at`` of its first run. ``other``: the second run shows other pictures before that."""
    at, other, first = 4, False, True

    def open_frames(self, store):
        real, mine = store.new_check, "S7-C02" in str(store.path)

        def new_check(time, data, truth=None):
            if mine and self.first and store.k + 1 == self.at:
                self.first = False
                raise OSError("stopped by hand")
            if mine and self.other and not self.first and store.k + 1 == 1:
                truth = {"slip": [0.001, 0.0]}
            return real(time, data, truth)
        store.new_check = new_check
        super().open_frames(store)


@pytest.mark.parametrize("other", [False, True])
def test_the_repeat_must_show_what_was_seen_before_the_stop(tmp_path, planner, other):
    ex = Stops(planner)
    ex.other = other
    with pytest.raises(R.Interrupted):
        T.run(tmp_path, ex, {})
    doc, out, reg = T.run(tmp_path, ex, {})
    c = T.judge(doc, out, reg, planner, FF.FakeReader())
    x = c["verdict"]["witness"]["stops"]["S7-C02"]
    assert len(x) == 1 and (x[0]["start"], x[0]["reason"], x[0]["checks"], x[0]["late"]) == (1, "OSError", 4, False)
    if other:
        assert c["status"] == "INVALID" and c["verdict"]["problems"] == ["S7-C02: the repeat does not show what was seen before the stop of start 1"]
    else:
        assert c["status"] == "REPORTED" and x[0]["seen"] == "part" and c["verdict"]["witness"]["doubtful"] == []


@pytest.mark.parametrize("gone", [False, True])
def test_a_kill_leaves_no_word_and_the_next_start_writes_what_is_left(tmp_path, planner, gone):
    class Killed(BaseException):
        pass

    class Dies(Stops):
        def open_frames(self, store):
            super().open_frames(store)
            real = store.new_check

            def new_check(*a, **k):
                try:
                    return real(*a, **k)
                except OSError:
                    raise Killed from None
            store.new_check = new_check
    ex = Dies(planner)
    with pytest.raises(Killed):
        T.run(tmp_path, ex, {})
    f = R.frames_path(tmp_path / "run", "S7-C02")
    assert f == W.frames_of(tmp_path / "run", "S7-C02") and f.stat().st_size > 0
    if gone:
        f.unlink()
    doc, out, reg = T.run(tmp_path, ex, {})
    x = T.judge(doc, out, reg, planner, FF.FakeReader())["verdict"]["witness"]
    s = x["stops"]["S7-C02"][0]
    assert s["late"] and s["reason"].startswith("no word") and s["seen"] == ("nothing known" if gone else "part") and x["doubtful"] == (["S7-C02"] if gone else [])
