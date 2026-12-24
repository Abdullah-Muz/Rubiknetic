"""Closing check of revision 5 (314fc22d..2831b573), by the reviewer of revision 4. Made-up tours only, MuJoCo blocked, the "remote" is a git folder on this disk.
``open_``: strict expected failure, the behaviour asked for. See REVIEW_REVISION_4_2026-12-24.md, last section."""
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


def open_(what):
    return pytest.mark.xfail(strict=True, raises=(AssertionError, pytest.fail.Exception, R.Interrupted), reason=f"REVIEW_REVISION_4_2026-12-24, closing check, {what}")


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
@open_("S1: git's own settings may send the pinned address elsewhere (insteadOf). Runner and both scorers then take a folder on this disk for the remote")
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


@open_("S2: one failed push stops the run at once and uses one of the six starts; nothing is tried again")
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


@open_("S3: a clock that goes back by one second between two commits leaves the whole run INCOMPLETE for good")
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


def test_S4_FACT_a_tour_stopped_after_it_was_seen_may_give_another_result(tmp_path, planner, monkeypatch):  # noqa: F811
    """Plan section 5.3 lets an interrupted tour run again. Nothing is edited here. The stop is reported (``restarted``); only a simulator that repeats itself keeps it from being a choice."""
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
    assert sound(c) and c["verdict"]["witness"]["restarted"] == {"S7-C02": 2}


@open_("S4: with the network cut after a tour, its record and its last local line can be taken away; the tour runs again, gives another result, and only 'restarted' shows it")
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
    assert json.loads(rows[-1])["kind"] == "record" and json.loads(rows[-1])["tid"] == "S7-C02"
    p.write_bytes(b"".join(rows[:-1]))
    next(w.out.glob("*/S7-C02.json")).unlink()
    led = (w.out / IO.LEDGER).read_bytes().splitlines(keepends=True)
    (w.out / IO.LEDGER).write_bytes(b"".join(x for x in led if b'"S7-C02"' not in x))
    monkeypatch.setattr(P.Remote, "publish", real)
    w.run(ex)
    assert count[0] == 2 and not sound(w.judge())


# ---- E4 and H8 --------------------------------------------------------------------------------------------------------------------------------------------------------
@open_("S5: ABSTAIN beside a KNOWN reading that equals the expected state is accepted, and no report counts it. It can be seen without a second reader")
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
