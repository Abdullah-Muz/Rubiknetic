"""Independent review of the camera route before G5 (9c8a37a9..11d875c3): the reviewer's attack tests. MuJoCo blocked, stand-ins only, one process, nothing is
crashed or killed. ``open_``: strict expected failure, the behaviour asked for; FACT: what the code does today.
See ../D49_g6_offline/REVIEW_CAMERA_ROUTE_2026-12-24.md."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import d53_common as C  # noqa: E402
import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_standin as SI  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_rerun as RR  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_camera_run import cam, edit, lines, relog  # noqa: E402,F401
from test_d49_interruptions import fixture_list  # noqa: E402,F401
from test_d53_registered_list import G4_ROW, launcher_accepts  # noqa: E402

from rubiknetic.g6 import g4_freeze as FZ  # noqa: E402


def open_(what):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"REVIEW_CAMERA_ROUTE_2026-12-24 {what}")


# ---- 1. what reader and planner can know -------------------------------------------------------------------------------------------------
class Peeker(SI.StandInSide):
    """A reader that never looks at a picture: it runs in the tour's process, finds the run folder in the environment and reads the scramble there."""

    def finish_reading(self, views):
        man = json.loads((Path(os.environ["D49_G6_RESULTS"]) / "MANIFEST.json").read_text())
        return {"fields": SI.fields(man["trials"][0]["scramble"]["cubie"]), "raw": None}


class WrongPaint(SI.StandInCameraExecutor):
    """The pictures show another cube than the registered one."""

    def run_camera_tour(self, view, guard_seeds, paint, session):
        return super().run_camera_tour(view, guard_seeds, self.shown, session)


def test_FACT_a_reader_can_take_the_scramble_from_the_run_folder_and_no_check_notices(cam):  # noqa: F811
    other = cam.doc["trials"][1]["scramble"]["cubie"]
    tid = cam.one()
    ex = WrongPaint(cam.src, Peeker(cam.book))
    ex.shown = other
    assert cam.run(executor=ex) == 1
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED" and T.passed(v) == [tid]
    assert v["primary"]["camera_starts"]["solves"][tid]["reading"] == "right"


@open_("H1: the file guard around reader and planner is not among the parts that must exist before a start")
def test_H1_a_start_is_refused_while_the_file_guard_is_missing():
    assert any("guard" in m.lower() for m in G5.missing()) or any("guard" in k for k, done in GO.PLANNED.items() if not done)


def test_FACT_the_leak_search_finds_literal_copies_only(cam):  # noqa: F811
    t = cam.doc["trials"][0]
    c = CR.cube_of(t["scramble"]["cubie"])
    face = SI.fields(t["scramble"]["cubie"])["camera_facelets_g6"]
    assert CS.leaks({"x": t["scramble"]["cubie"]["cp"]}, t)
    for hidden in (face, list(face), list(c.cp)[::-1], [list(c.cp) + list(c.co)], "".join(map(str, c.ep)), {"turns_of_the_scramble": 10}, " ".join(t["scramble"]["moves"].split()[:-1])):
        assert CS.leaks(CS.runtime_request("0" * 32, [], "c" * 64, [0.1], hidden), t) == [], hidden


def test_FACT_nothing_searches_the_pictures_and_the_stand_in_even_puts_the_trial_id_into_them(cam):  # noqa: F811
    tid = cam.one()
    assert cam.run() == 1
    shots = [p for x in cam.side.got if x[0] == "read_view" for p in x[2]]
    assert all(tid.encode() in p for p in shots) and cam.verdict()["combined_status"] == "REPORTED"


@open_("M2: only hashes of the pictures stay; nobody can read them again or see afterwards what they showed")
def test_M2_the_pictures_of_a_start_are_kept(cam):  # noqa: F811
    cam.one()
    assert cam.run() == 1
    shots = [p for x in cam.side.got if x[0] == "read_view" for p in x[2]]
    kept = {f.read_bytes() for f in cam.tmp.rglob("*") if f.is_file()}
    assert all(p in kept for p in shots)


# ---- 2. false passes ------------------------------------------------------------------------------------------------------------------------
def crash_after_everything(c):
    def crash(j):
        X.run_job(j, c.executor())
        c.outside()(j)
    return crash


def reread(c, monkeypatch, rule_works):
    """First reading wrong, crash from outside, second reading right."""
    other = c.doc["trials"][1]["scramble"]["cubie"]
    tid = c.one()
    c.side.fault, c.side.other = "wrong", other
    c.boom = {tid: [crash_after_everything(c)]}
    if not rule_works:
        monkeypatch.setattr(CR.Session, "_other_than_before", lambda self, reading: False)
    with pytest.raises(X.Interrupted, match="interrupted from outside"):
        c.run()
    c.signal, c.side.fault = None, None
    c.machine()
    assert c.run() == 1
    return tid, c.verdict()


def test_FACT_a_better_second_reading_is_a_failed_solve(cam, monkeypatch):  # noqa: F811
    _tid, v = reread(cam, monkeypatch, True)
    assert v["combined_status"] == "REPORTED" and T.passed(v) == []


@open_("M1: that rule stands in one place in the worker; both checks have the two readings before them and do not compare them")
def test_M1_the_checks_find_a_solve_that_passed_with_another_second_reading(cam, monkeypatch):  # noqa: F811
    tid, v = reread(cam, monkeypatch, False)
    assert not (v["combined_status"] == "REPORTED" and T.passed(v) == [tid])


@open_("M3: a half-written file of a worker that was killed from outside makes the whole run INVALID")
@pytest.mark.parametrize("name", [".plan.json.tmp", ".reading.json.tmp"])
def test_M3_a_temporary_file_of_an_outside_crash_does_not_spoil_the_run(cam, name):  # noqa: F811
    tid = cam.one()
    cam.boom = {tid: [crash_after_everything(cam)]}
    with pytest.raises(X.Interrupted, match="interrupted from outside"):
        cam.run()
    (cam.start(tid) / name).write_bytes(b'{"half":')              # write_new: killed between open and unlink
    cam.signal = None
    cam.machine()
    if cam.run() != 1:
        raise RuntimeError("the case was not set up")
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED", v["primary"]["integrity_problems"]


def late(c, tid):
    d = c.start(tid)
    st = json.loads((d / "START.json").read_bytes())
    edit(d, "START.json", moments=[{**st["moments"][0], "time": 5.0, "steps": 10000}])
    relog(c, tid)
    rec = c.out / "G6fake" / f"{tid}.json"
    return rec


def test_FACT_without_a_pose_log_a_late_reading_is_seen_by_nobody_and_with_one_only_by_the_first_check(cam):  # noqa: F811
    """Harmless for registered lists as long as they must have the pose log; the record's own hash of START.json still differs here."""
    tid, cam.ex = cam.one(), {"pose": True}
    assert cam.run() == 1
    late(cam, tid)
    p = X.run_verdict(cam.out, cam.doc, cam.d, code=T.CODE, git=lambda *a: "", attempt_registry=cam.reg)["integrity_problems"]
    s = cam.rescore()["problems"]
    assert any("after the first turn" in x for x in p) and s and not any("turn" in x for x in s)
    monkey = CR._pose_moments
    try:
        CR._pose_moments = lambda out, k: None                    # as with a record without a pose log
        p = X.run_verdict(cam.out, cam.doc, cam.d, code=T.CODE, git=lambda *a: "", attempt_registry=cam.reg)["integrity_problems"]
        assert not any("first turn" in x for x in p)
    finally:
        CR._pose_moments = monkey


def test_FACT_a_camera_solve_whose_list_asks_for_a_pose_log_does_not_pass_without_one(cam):  # noqa: F811
    tid = cam.one()
    cam.doc["config"]["pose_log"] = True
    assert cam.run() == 1
    v = cam.verdict()
    assert T.passed(v) == [] and any("pose" in f for f in v["primary"]["trials"][tid]["failure_ids"]), v["primary"]["trials"][tid]["failure_ids"]


def test_FACT_another_solution_for_the_same_reading_makes_the_repeat_run_invalid(cam):  # noqa: F811
    """The solver of today stops by wall time (cube_solve/solver.py: timeout_s). On a busier day it can return another solution."""
    cam.one()
    assert cam.run() == 1
    a = json.loads(next((cam.out / "G6fake").glob("*.json")).read_text())
    b = json.loads(json.dumps(a))
    b["g6"]["solution"] = "U U' " + a["g6"]["solution"]
    assert RR.leaf_diffs(RR.comparable(a), RR.comparable(b)) and RR.RERUN_MISMATCH_RULE == "invalid_run"


# ---- 3. question and answer between worker and runner -----------------------------------------------------------------------------------------
def ask(tmp_path, cam):  # noqa: F811
    t = cam.doc["trials"][0]
    reg, d = tmp_path / "reg.jsonl", CR.attempt_folder(tmp_path / "w", (t["exp"], t["tid"]), 1)
    CR.write_new(d / "reading.json", b"{}\n")
    CR.write_new(d / "ask_1.json", CR.canon({"kind": CR.READING, "exp": t["exp"], "tid": t["tid"], "attempt": 1, "start": 1}))
    return reg, d, lambda kind, **f: GI.log_camera(reg, kind, "a1", tmp_path / "w", "now", **f)


def test_FACT_one_question_is_answered_once_and_a_stale_one_of_another_attempt_never(cam, tmp_path):  # noqa: F811
    reg, d, append = ask(tmp_path, cam)
    for _ in range(3):
        CR.serve(d, append)
    CR.serve(d.with_name(d.name.replace("attempt1", "attempt2")), append)       # the running attempt has asked nothing
    assert len(GI.read_registry(reg)) == 1


@open_("L1: the line is written, its answer is not; asked again, the same reading is logged twice, and that makes the run INVALID")
def test_L1_an_answer_that_could_not_be_written_does_not_log_the_reading_twice(cam, tmp_path, monkeypatch):  # noqa: F811
    reg, d, append = ask(tmp_path, cam)
    real = CR.write_new
    monkeypatch.setattr(CR, "write_new", lambda p, raw: (_ for _ in ()).throw(OSError("no space left")))
    with pytest.raises(OSError):
        CR.serve(d, append)
    monkeypatch.setattr(CR, "write_new", real)
    CR.serve(d, append)
    assert len(GI.read_registry(reg)) == 1


# ---- 4. refusals until G5 -----------------------------------------------------------------------------------------------------------------------
def test_FACT_every_switch_is_off_and_four_delivered_parts_are_not_enough(monkeypatch):
    assert (X.RESUME_ENABLED, X.G6_FROZEN, X.REAL_EXECUTION_ENABLED, GI.REGISTERED_LIST_SHA256) == (False, False, False, ())
    off = [k for k, done in GO.PLANNED.items() if not done]
    assert len(off) == 4 and [any(w in k for k in off) for w in ("camera route", "G-32", "G-9", "G4 scope")] == [True] * 4
    ex = type("E", (), {"camera_side": G5.Side, "run_camera_tour": staticmethod(G5.run_camera_tour)})()
    for keep in G5.PARTS:
        with monkeypatch.context() as m:
            for n in G5.PARTS:
                if n != keep:
                    m.setattr(G5, n, lambda *a: None)
            for mode in ("smoke", "scored"):
                assert [p for p in CR.start_problems({"start_source": "camera", "mode": mode}, ex) if keep in p]


# ---- 5. the sign-off rows -------------------------------------------------------------------------------------------------------------------------
COMMIT = "0123456789abcdef0123456789abcdef01234567"
ROW = G4_ROW.replace("P-NNN", "P-900").replace("FULL-40-CHARACTER-COMMIT", COMMIT).replace("yyyy-mm-dd", "2027-01-01")
CHECKS = {"builder": lambda log: C.signed_off([("log", log + "\n")], "G4"),
          "freeze pin": lambda log: not FZ.signoff_row_problems(log.splitlines()[0], "P-900", COMMIT),
          "launcher": lambda log: launcher_accepts(log) and "g4 sign-off withdrawn" not in log.lower()}       # its next line, for the withdrawal
PASS_ = "G4 SIGNED OFF: PASS in simulation"
YES2 = "| **APPROVED (USER DECISION 2027-01-02)** |"


def accepted(log):
    return sorted(n for n, f in CHECKS.items() if f(log))


def test_FACT_the_agreed_row_is_accepted_and_two_other_ways_to_write_fail_are_refused():
    assert accepted(ROW) == ["builder", "freeze pin", "launcher"]
    assert accepted(ROW.replace(PASS_, "G4 SIGNED OFF:  FAIL")) == accepted(ROW.replace(PASS_, "G4 SIGNED OFF: **FAIL**")) == []


@open_("M4: rows that do not say PASS are still accepted")
@pytest.mark.parametrize("words", ["G4 Signed Off: Fail in simulation", "G4 signed off: fail in simulation", "G4 SIGNED OFF:FAIL in simulation", "G4 SIGNED OFF : FAIL",
                                   "G4 SIGNED OFF - FAIL", "The gate FAILED in simulation", "G4 SIGNED OFF: PASS for c1, FAIL for the fault block", "G4 SIGNED OFF: PASS WITHHELD"])
def test_M4_a_g4_row_that_does_not_say_pass_is_refused_by_all_three_checks(words):
    assert accepted(ROW.replace(PASS_, words)) == []


@open_("M4: a second or later row is not seen by all of them")
@pytest.mark.parametrize("second", [ROW.replace("P-900", "P-901").replace(PASS_, "G4 SIGNED OFF: FAIL"),
                                    f"| P-901 | **P-900 is superseded: G4 is not signed off any more** {YES2}", f"| P-901 | **G4 sign-off withdrawn** {YES2}"])
def test_M4_a_later_row_that_takes_the_sign_off_back_is_seen_by_all_three_checks(second):
    assert accepted(ROW + "\n" + second) == []


@open_("M4: the same for G5, whose only check is ``signed_off``")
@pytest.mark.parametrize("text", ["PASS** for the simulation; stage 2 FAIL", "PASS WITHHELD** for the simulation", "PASS** for the simulation, only after W-15 is shown"])
def test_M4_a_g5_row_with_another_meaning_is_refused(text):
    assert not C.signed_off([("log", f"| P-902 | **G5 SIGNED OFF: {text} | **APPROVED (USER DECISION 2027-01-01)** |\n")], "G5")
