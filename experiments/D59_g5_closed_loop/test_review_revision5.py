"""Closing check of revision 5 (314fc22d..2831b573), by the reviewer of revision 4. Made-up tours only, MuJoCo blocked, the "remote" is a git folder on this disk.
Revision 6: the five strict expected failures (S1 to S5) are normal tests; changes of a set-up are marked "revision 6". See REVIEW_REVISION_4_2026-12-24.md, last section."""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent / "tests")]

import pytest  # noqa: E402

import fake_frames as FF  # noqa: E402
import fake_loop_executor as F  # noqa: E402
import frame_store as FS  # noqa: E402
import loop_records as LR  # noqa: E402
import loop_runner as R  # noqa: E402
import loop_trials as LT  # noqa: E402
import loop_verdict as V  # noqa: E402
import offline_list as OL  # noqa: E402
import pushed as P  # noqa: E402
import reading_log as RL  # noqa: E402
import registered_aid as RA  # noqa: E402
import test_d59_revision4 as T  # noqa: E402
import witness as W  # noqa: E402
from rubiknetic.g5_scoring import runio as IO  # noqa: E402
from test_d59_revision4 import planner  # noqa: E402,F401
from test_review_revision4 import Keys, Store, sound  # noqa: E402


# ---- N1, N5, N6, N7, N4: one new case each -----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("what", ["the other tour's keys", "next check", "view"])
def test_N1_the_noise_of_another_place_is_refused(tmp_path, planner, what):  # noqa: F811
    def wrong(s, n, c):
        key = list(s["frame_key"])
        if what == "the other tour's keys":
            return {**s, **FS.noise_keys({"tid": "S7-C02", "seed": None}, key[6], key[4], c, "metering")}
        key[{"next check": 6, "view": 4}[what]] += 1
        return {**s, "frame_key": key} if n == 7 else s
    doc, out, reg = T.run(tmp_path, Keys(planner, eyes=T.BlockEyes(), reader=T.BlockReader(), wrong=wrong), {"S7-C01": {"sensor": T.NOMINAL}})
    T.refused(T.judge(doc, out, reg, planner, T.BlockReader()), "S7-C01", "other noise keys")


def test_N5_one_late_picture_is_enough(tmp_path, planner):  # noqa: F811
    n = [0]

    def late(t):
        n[0] += 1
        return t + (1.2 if n[0] == 9 else 0.0)
    doc, out, reg = T.run(tmp_path, Store(planner, times=late), {})
    c = T.judge(doc, out, reg, planner, FF.FakeReader())
    assert c["status"] == "INVALID" and c["rescore"]["refused"] == ["S7-C01"]


def test_N4_a_line_damaged_in_the_middle_is_not_repaired(tmp_path, planner):  # noqa: F811
    doc, out, reg = T.run(tmp_path, F.FakeLoopExecutor(planner), {})
    p = W.path_of(reg)
    raw = p.read_bytes().splitlines(keepends=True)
    p.write_bytes(b"".join([*raw[:3], raw[3][:20] + b"\n", *raw[4:]]))
    assert W.repair(reg, "x") is False and T.judge(doc, out, reg, planner, FF.FakeReader())["status"] == "INVALID"


def test_N7_everything_that_the_monitor_loads_from_this_project_is_listed():
    here, done, todo = R.REPO / "experiments/D59_g5_closed_loop", set(), ["loop_monitor"]
    while todo:
        name = todo.pop()
        f = here / f"{name}.py"
        if name in done or not f.is_file():
            continue
        done.add(name)
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            todo += [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else []
    assert {f"experiments/D59_g5_closed_loop/{n}.py" for n in done} <= set(R.CODE) and len(done) > 2


def test_N6_a_log_of_one_tiny_number_is_accepted_in_the_registered_form():
    """FACT: the rule against a log of zeros is met by any number above zero. The page says that honesty of the log is the executor's duty."""
    import loop_rescore as RS
    import reread as RD
    r = {"runtime": {"points": [{"kind": "start", "step": None}, {"kind": "pre_turn", "step": 0}], "plan": {"plan": {"steps": [{"kind": "turn", "edge": ["turn"]}]}}}, "audit": {"injection": None}}
    checks = [{"truth": {"slip": [1e-12, 0.0]}}] * 2
    assert RD.slip_log_problems(r, checks, True) == [] and RS.slip_log_ok({"seed": 1}, r, checks)


# ---- N2 and N3: remote and stops ------------------------------------------------------------------------------------------------------------------------------
def test_S1_the_address_of_the_remote_is_the_pinned_one(tmp_path, planner, monkeypatch):  # noqa: F811
    where = "https://example.invalid/protected/witness.git"
    w = RA.World(tmp_path, planner, monkeypatch)
    f = json.loads(json.dumps(w.form))
    f["witness"]["url"] = where
    w = RA.World(_sub(tmp_path), planner, monkeypatch, form={"witness": f["witness"]})
    (tmp_path / "gitconfig").write_text(f'[url "{w.url}"]\n\tinsteadOf = {where}\n')
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    try:
        P.Remote(w.form["witness"], tmp_path / "s.git").publish(b"x\n")
    except P.RemoteError:
        return
    raise AssertionError("a folder on this disk was taken for the pinned remote")


def _sub(p):
    (p / "two").mkdir()
    return p / "two"


def test_S2_a_short_failure_of_the_network_is_bridged(tmp_path, planner, monkeypatch):  # noqa: F811
    w = RA.World(tmp_path, planner, monkeypatch)
    real, n = P.Remote.publish, [0]

    def once(self, b):
        n[0] += 1
        if n[0] == 4:
            raise P.RemoteError("made up: timeout")
        return real(self, b)
    monkeypatch.setattr(P.Remote, "publish", once)
    w.run()
    assert len(IO.read_lines(w.out / IO.STARTS)) == 1
    v = w.judge()["verdict"]                                        # revision 6: and the failure is on record
    assert v["status"] == "REPORTED" and v["witness"]["network_failures"] == 1 and v["witness"]["restarted"] == {}


def test_S3_a_small_step_of_the_clock_is_no_forgery():
    line = lambda k, s: (json.dumps({"kind": k, "attempt_id": "a", "tid": "x", "start": 1, "late": False, "time": f"2026-12-24T10:00:{s:02d}Z"}) + "\n").encode()  # noqa: E731
    t, a, b = P.seconds("2026-12-24T10:00:00Z"), line("begin", 10), line("record", 10)
    assert P.order([("1", t + 11, a), ("2", t + 10, a + b)], "a") == []


def run_twice(tmp_path, planner, monkeypatch):  # noqa: F811
    w = RA.World(tmp_path, planner, monkeypatch)
    count = [0]

    def change(tid, b):
        if tid == "S7-C02":
            count[0] += 1
            b["audit"]["g4_clean_ok"] = count[0] > 1
        return b
    ex = w.executor(change=change)
    return w, ex, count


def test_S4_a_tour_stopped_after_it_was_seen_may_not_choose_its_result(tmp_path, planner, monkeypatch):  # noqa: F811
    """Plan section 5.3 lets an interrupted tour run again. Nothing is edited here. Revision 6: before, both scorers accepted this run. Now a tour that had been seen to its end
    before the stop leaves the run INCOMPLETE until somebody has decided what it counts."""
    w, ex, count = run_twice(tmp_path, planner, monkeypatch)
    real = ex.run_tour

    def run_tour(t, hidden):
        body = real(t, hidden)
        if t["tid"] == "S7-C02" and count[0] == 1:
            raise OSError("stopped by hand")
        return body
    ex.run_tour = run_tour
    with pytest.raises(R.Interrupted):
        w.run(ex)
    w.run(ex)
    c = w.judge()
    assert c["verdict"]["witness"]["restarted"] == {"S7-C02": 2} and c["verdict"]["witness"]["doubtful"] == ["S7-C02"]
    x = c["verdict"]["witness"]["stops"]["S7-C02"][0]
    assert (x["reason"], x["seen"], x["late"]) == ("OSError", "all", False) and x["checks"] > 5
    assert not sound(c) and c["status"] == "INCOMPLETE" and any("S7-C02 was begun more than once" in p for p in c["rescore"]["form"])


def test_S4_a_finished_tour_cannot_be_taken_back_while_the_network_is_away(tmp_path, planner, monkeypatch):  # noqa: F811
    w, ex, count = run_twice(tmp_path, planner, monkeypatch)
    real, away = P.Remote.publish, [False]

    def publish(self, b):
        if away[0] or b.count(b'"kind": "record"') == 2:
            away[0] = True
            raise P.RemoteError("cable pulled")
        return real(self, b)
    monkeypatch.setattr(P.Remote, "publish", publish)
    with pytest.raises(R.Interrupted, match="not on the remote"):
        w.run(ex)
    p = W.path_of(w.reg)
    rows = p.read_bytes().splitlines(keepends=True)
    while json.loads(rows[-1])["kind"] == "network":                # revision 6: the failed tries stand after the record; they are taken away as well
        rows.pop()
    assert json.loads(rows[-1])["kind"] == "record" and json.loads(rows[-1])["tid"] == "S7-C02"
    p.write_bytes(b"".join(rows[:-1]))
    next(w.out.glob("*/S7-C02.json")).unlink()
    led = (w.out / IO.LEDGER).read_bytes().splitlines(keepends=True)
    (w.out / IO.LEDGER).write_bytes(b"".join(x for x in led if b'"S7-C02"' not in x))
    monkeypatch.setattr(P.Remote, "publish", real)
    w.run(ex)
    assert count[0] == 2 and not sound(w.judge())


# ---- E4 and H8 --------------------------------------------------------------------------------------------------------------------------------------------------------
def test_S5_an_abstention_against_a_clear_reading_is_reported(tmp_path, planner):  # noqa: F811
    class Shy(FF.FakeReader):
        def evidence(self, kind, *a):
            return "ABSTAIN" if kind == "unchanged" else super().evidence(kind, *a)
    doc, out, reg = T.run(tmp_path, F.FakeLoopExecutor(planner, reader=Shy()), {})
    c = T.judge(doc, out, reg, planner, Shy())
    assert not sound(c) or "ABSTAIN" in json.dumps(c["verdict"]["counts"]).upper()


def test_H8_FACT_twelve_clean_tours_with_a_hidden_harmful_slip_pass_every_line(tmp_path, planner):  # noqa: F811
    doc = LT.build("S8b", OL.MADE_UP, OL.written_sequences(len(LT.rows("S8b"))))
    doc, out, reg = T.run(tmp_path, Store(planner, truth=lambda tid, s: [2.5, 0.0] if "-CF" not in tid else s), None, doc=doc)
    iso = {"commit": "c", "tests": {k: True for k in V.ISOLATION_TESTS}}
    c = T.judge(doc, out, reg, planner, FF.FakeReader(), isolation=iso)
    k = c["verdict"]["counts"]
    assert c["status"] == "LINES_PASS_NOT_A_RESULT" and set(c["verdict"]["lines"].values()) == {"PASS"} and k["completed"] == 12 == len(k["completed_but"]) == len(k["harmful_slip_not_flagged"])


def test_H8_FACT_the_code_asks_more_than_the_drafted_sentence():
    """Draft: "a harmful slip ... that no camera check flagged". Code: every check with a harmful slip needs its own flag; and only checks inside a grasp of arm A are looked at."""
    kinds = [("start", None), ("pre_turn", 0), ("post_turn", 0), ("unchanged", 1), ("pre_turn", 2)]
    steps = [{"kind": "turn", "edge": ["turn"]}, {"kind": "handoff", "edge": ["handoff", "A", "x", "B"]}, {"kind": "turn", "edge": ["turn"]}]
    rt = {"plan": {"plan": {"steps": steps}}, "points": [{"kind": k, "step": s, "slip": f} for (k, s), f in zip(kinds, ("UNKNOWN", "SLIP", "OK", "OK", "OK"))]}
    assert LR.slip_needed(rt) == [False, True, True, False, False]
    assert V.hidden_slips(rt, [[0, 0], [2.5, 0], [2.5, 0], [9, 0], [9, 0]]) == [2]          # flagged at check 1, still counted at check 2; 9 mm in arm B's hand is not looked at


# ==== revision 6 (1d41c1a2..70740637), last short check ======================================================================================================================
def open6(what):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"REVIEW_REVISION_4_2026-12-24, revision 6, {what}")


def local_remote(tmp_path):
    import subprocess
    url = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--quiet", "--bare", str(url)], check=True)
    return P.Remote({"url": str(url), "branch": "w", "file": "witness.jsonl"}, tmp_path / "store.git")


@pytest.mark.parametrize("url", ["ssh://git@example.invalid/w.git", "https://example.invalid/w.git"])
def test_S1_neither_proxy_nor_ssh_settings_of_the_caller_are_used(tmp_path, monkeypatch, url):
    """A program that the caller's settings name in place of ssh, or as a proxy, must not be started."""
    mark, evil = tmp_path / "called", tmp_path / "evil.sh"
    evil.write_text(f"#!/bin/sh\ntouch {mark}\nexit 1\n")
    evil.chmod(0o755)
    (tmp_path / ".ssh").mkdir()
    (tmp_path / ".ssh/config").write_text(f"Host *\n  ProxyCommand {evil}\n")
    for k, v in {"HOME": str(tmp_path), "GIT_SSH_COMMAND": str(evil), "GIT_SSH": str(evil), "GIT_PROXY_COMMAND": str(evil), "GIT_ASKPASS": str(evil), "https_proxy": "http://127.0.0.1:9", "ALL_PROXY": "http://127.0.0.1:9",
                 "GIT_EXEC_PATH": str(tmp_path), "GIT_CONFIG_PARAMETERS": f"'core.sshcommand={evil}'"}.items():
        monkeypatch.setenv(k, v)
    r = P.Remote({"url": url, "branch": "w", "file": "witness.jsonl"}, tmp_path / "store.git")
    with pytest.raises(P.RemoteError) as e:
        r.read()
    assert not mark.exists() and "127.0.0.1" not in str(e.value)


def test_S1_settings_written_into_the_bare_folder_do_not_last(tmp_path):
    r = local_remote(tmp_path)
    r.publish(b"a\n")
    (r.store / "config").write_text(P.OWN_SETTINGS + f'[url "{tmp_path}/elsewhere"]\n\tinsteadOf = {r.url}\n')
    assert r.publish(b"a\nb\n") and r.read()["bytes"] == b"a\nb\n"


@open6("T1: the address is right, but the bare folder may hold replacements (refs/replace); the first scorer then reads other lines than the remote has. The second one, with its fresh copy, does not")
def test_T1_what_is_read_is_what_the_remote_holds(tmp_path):
    r = local_remote(tmp_path)
    r.publish(b"true line\n")
    old = r.git("rev-parse", f"{r.read()['commit']}:witness.jsonl").decode().strip()
    r.git("replace", old, r.git("hash-object", "-w", "--stdin", data=b"forged line\n").decode().strip())
    assert r.read()["bytes"] == b"true line\n"


@open6("T2: the author's objection in its strongest form: a frame file cut to nothing is a true beginning of every other one, also in a line that was added late")
def test_T2_an_empty_beginning_proves_nothing(tmp_path):
    out = tmp_path / "run"
    f = W.frames_of(out, "S7-C02")
    f.parent.mkdir(parents=True)
    f.write_bytes(b"")                                                           # cut by hand while the network is away
    reg = tmp_path / "registry.jsonl"
    W.write(reg, "begin", "a", tid="S7-C02", start=1)
    W.stop(reg, "a", "S7-C02", 1, "no word: killed, or the power failed", f, late=True)
    W.write(reg, "begin", "a", tid="S7-C02", start=2)
    f.write_bytes(b"quite another tour")
    rows = W.read(W.path_of(reg), "a")[0]
    stops, doubt, probs = W.seen_before(rows, {("S7-C02", 1), ("S7-C02", 2)}, out)
    assert doubt == ["S7-C02"] or probs, stops
