"""Independent closing check of the camera-route repairs (2f472ba7..f271c6cf): the reviewer's cases. MuJoCo blocked, stand-ins only, one process, nothing is
crashed or killed. ``open_``: strict expected failure, the behaviour asked for; FACT: what the code does today.
See ../D49_g6_offline/REVIEW_CAMERA_REPAIRS_AND_SOLVER_2026-12-24.md, part A."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import struct  # noqa: E402
import zlib  # noqa: E402

import pytest  # noqa: E402

import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_exec as X  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_camera_run import cam  # noqa: E402,F401
from test_d49_interruptions import fixture_list  # noqa: E402,F401
from test_d53_review_camera_route import ROW, YES2, accepted, crash_after_everything  # noqa: E402


def open_(what):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"REVIEW_CAMERA_REPAIRS_AND_SOLVER_2026-12-24 {what}")


def gone(what):
    """Added by the author after the repair: the recorded behaviour is no longer so. The text of the case is unchanged."""
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"no longer so since the repair of {what}")


# ---- M4: the sign-off rule -------------------------------------------------------------------------------------------------------------
@open_("A1, settled the other way as the review proposed: a later row never takes a sign-off back, it only gives a warning (g4_freeze.SIGNOFF_RULE)")
@pytest.mark.parametrize("words", ["P-900 is void", "P-900 was a mistake and does not count", "G4 is open again (see P-900)", "P-900 is suspended until the fault block is repeated",
                                   "P-900 is replaced by a new gate review", "The sign-off in P-900 was given in error", "G4 gate reopened; all runs that rest on P-900 stop"])
def test_A1_a_later_row_in_other_words_takes_the_sign_off_back(words):
    assert accepted(ROW + f"\n| P-901 | **{words}** {YES2}") == []


@pytest.mark.parametrize("words", ["G6 stage S list approved; it rests on the G4 sign-off P-900. P-212 is superseded for seeds",
                                   "P-900 stands. The old draft v2 is superseded", "Report of G4 (signed off, P-900): the straddle hold is no longer used"])
def test_A1_an_honest_later_row_does_not_undo_the_sign_off(words):
    assert accepted(ROW + f"\n| P-905 | **{words}** {YES2}") == ["builder", "freeze pin", "launcher"]


def test_FACT_changing_the_row_itself_is_always_seen_whatever_the_words():
    for old, new in (("| **APPROVED (USER DECISION 2027-01-01)** |", "| **VOID** |"), ("with the limitations", "(void) with the limitations"), ("P-900 | ", "P-900 | (void) ")):
        assert old in ROW and accepted(ROW.replace(old, new)) == []
    assert accepted("| P-899 | earlier row, P-898 is superseded |\n" + ROW + f"\n| P-901 | a row about something else {YES2}") == ["builder", "freeze pin", "launcher"]


# ---- M3: the temporary names --------------------------------------------------------------------------------------------------------------
def crashed(c, names):
    tid = c.one()
    c.boom = {tid: [crash_after_everything(c)]}
    with pytest.raises(X.Interrupted, match="interrupted from outside"):
        c.run()
    for f in names:
        (c.start(tid) / f).write_bytes(b"anything at all, never opened")
    c.signal = None
    c.machine()
    assert c.run() == 1
    return tid, c.verdict()


def test_FACT_any_content_and_any_number_of_temporary_files_is_accepted_but_each_is_named_in_the_verdict(cam):  # noqa: F811
    names = [f".{f}.tmp" for f in CR.FILES] + [".picture_1_7.png.tmp"]
    _tid, v = crashed(cam, names)
    left = v["primary"]["camera_starts"]["leftovers"]
    assert v["combined_status"] == "REPORTED" and len(left) == len(names) and all(x.split("/")[1] in v["primary"]["camera_starts"]["statement"] for x in left)


@pytest.mark.parametrize("name", [".notes.txt.tmp", "plan.json.tmp", ".picture_3_1.png.tmp", ".picture_1_17.png.tmp", "picture_1_9.png"])
def test_other_names_stay_foreign(cam, name):  # noqa: F811
    assert crashed(cam, [name])[1]["combined_status"] == "INVALID"


def test_a_temporary_name_beside_a_record_stays_foreign(cam):  # noqa: F811
    tid = cam.one()
    assert cam.run() == 1
    (cam.start(tid) / ".plan.json.tmp").write_bytes(b"x")
    assert cam.verdict()["combined_status"] == "INVALID"


def test_a_first_reading_cannot_be_hidden_as_a_temporary_file(cam):  # noqa: F811
    """The registry knows that it was read."""
    tid = cam.one()
    cam.boom = {tid: [crash_after_everything(cam)]}
    with pytest.raises(X.Interrupted):
        cam.run()
    d = cam.start(tid)
    (d / "reading.json").rename(d / ".reading.json.tmp")
    cam.signal = None
    cam.machine()
    assert cam.run() == 1 and cam.verdict()["combined_status"] == "INVALID"


# ---- M2, L3: pictures and request ---------------------------------------------------------------------------------------------------------
def png(*blocks, pixels=b"\0\xff\0\0", tail=b""):
    b = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + b(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)) + b"".join(b(k, d) for k, d in blocks) + b(b"IDAT", zlib.compress(pixels)) + b(b"IEND", b"") + tail


def test_a_picture_loses_every_note_and_everything_after_its_end():
    dirty = png((b"tEXt", b"Comment\0R U F2"), (b"tIME", b"\x07\xea\x0c\x18\0\0\0"), (b"eXIf", b"seed"), tail=b"R U F2")
    assert CS.clean_picture(dirty) == (png(), "png") and CS.clean_picture(png()) == (png(), "png")
    with pytest.raises(ValueError):
        CS.clean_picture(b"GIF89a")
    with pytest.raises(ValueError):
        CS.clean_picture(png()[:-5])


def test_FACT_sixteen_free_numbers_can_still_carry_a_cube_state(cam):  # noqa: F811
    """Only a fault on the simulation side could do this; the form alone does not prevent it. The test with a wrong scramble would find it."""
    t = cam.doc["trials"][0]
    x = t["scramble"]["cubie"]
    req = CS.runtime_request("0" * 32, [{"view": 1, "camera": "left", "sha256": "a" * 64}], "c" * 64, [*x["cp"], *x["co"]], {"cube_rotation": [float(v) for v in x["ep"][:9]]})
    assert CS.form_problems(req) == [] and CS.leaks(req, t) == []


# ---- H1 -------------------------------------------------------------------------------------------------------------------------------------------
def test_reader_and_planner_are_reached_only_through_the_guard(monkeypatch):
    for n in ("read_view", "finish_reading", "plan_from_reading", "compile_plan"):
        monkeypatch.setattr(G5, n, lambda *a: "reached without a guard")
        with pytest.raises(G5.NotDelivered, match="guarded separate process"):
            getattr(G5.Side, n)(b"")
    copy = type("Side", (), {"STAND_IN": False, "read_view": staticmethod(lambda *a: None)})
    for side in (copy, type("S", (G5.Side,), {}), type("T", (), {"STAND_IN": 1})):
        ex = type("E", (), {"camera_side": side, "run_camera_tour": None})()
        assert any("only through g6_camera_g5.Side" in p for p in CR.start_problems({"start_source": "camera", "mode": "smoke"}, ex))


# ---- part B, question 4 ------------------------------------------------------------------------------------------------------------------------
@gone("part B, question 4: the reason has its own name now, start_read_as_solved")
def test_FACT_a_start_read_as_solved_is_a_failed_solve_under_the_reason_no_solution(cam, monkeypatch):  # noqa: F811
    import g6_camera_standin as SI
    solved = {"cp": list(range(8)), "co": [0] * 8, "ep": list(range(12)), "eo": [0] * 12}
    tid, cam.side.fault, cam.side.other = cam.one(), "wrong", solved
    monkeypatch.setattr(SI.StandInSide, "plan_from_reading", lambda self, r: {"action": "PLAN", "reason": "x", "solver": {"solution": ""}, "plan": {}})
    monkeypatch.setattr(SI.StandInSide, "compile_plan", lambda self, r: {"meta": {"moves": ""}, "ops": [], "fail": None})
    assert cam.run() == 1
    v = cam.verdict()
    s = v["primary"]["camera_starts"]["solves"][tid]
    assert v["combined_status"] == "REPORTED" and T.passed(v) == [] and (s["outcome"], s["reason"], s["reading"]) == ("FAILED", "no_solution", "wrong")


def test_FACT_a_ten_turn_practice_scramble_with_a_seven_turn_solution_is_neither_short_nor_long():
    """Found in 2 of 723 fresh ten-turn scrambles (review_tests/reading_solver_check.py). With cameras nobody can see it beforehand."""
    import g6_go as GO
    assert GO.length_class({"solution": "R U F L D B R"}) == "between" and GO.length_class({"solution": "R U F L D B R U"}) == "short"


def test_every_wording_of_the_review_gives_a_warning_and_changes_nothing():
    """Added by the author: the same rows as above, asked for the warning."""
    from rubiknetic.g6 import g4_freeze as FZ
    for words in ("P-900 is void", "P-900 was a mistake and does not count", "G4 is open again (see P-900)", "P-900 is suspended until the fault block is repeated", "P-900 is replaced by a new gate review",
                  "The sign-off in P-900 was given in error", "G4 gate reopened; all runs that rest on P-900 stop"):
        log = ROW + f"\n| P-901 | **{words}** {YES2}"
        assert accepted(log) == ["builder", "freeze pin", "launcher"] and len(FZ.signoff_warnings(log)) == 1, words
        assert "own row" in FZ.signoff_warnings(log)[0]
    assert FZ.signoff_warnings(ROW + f"\n| P-901 | a row about something else {YES2}") == []
