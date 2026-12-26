"""The reading at the end of a camera solve (g6_camera_end.py), with the stand-ins of the start: made-up pictures, no real reader, no MuJoCo, nothing connected."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import json  # noqa: E402

import pytest  # noqa: E402

import g6_camera_end as CE  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_standin as SI  # noqa: E402

from rubiknetic.cube_logic import SOLVED, invert, random_scramble, to_string  # noqa: E402

MOVES = random_scramble(10, 880970)
TRIAL = {"exp": "e", "tid": "made_up", "seed": 880971, "draw_seed": 880970, "scramble": {"moves": to_string(MOVES), "cubie": None}, "solution": to_string(invert(MOVES))}
STATE = "a" * 64


def cubie(c) -> dict:
    return {k: list(getattr(c, k)) for k in ("cp", "co", "ep", "eo")}


GOOD, OTHER = cubie(SOLVED), cubie(SOLVED.apply_all(random_scramble(1, 880972)))


def moment():
    return {"time": 980.0, "steps": 1_960_000, "state_sha256": STATE}


def read(tmp, shown=GOOD, side=None, views=1, at=moment, attempt=1):
    e = CE.EndSession(tmp / "run", ("e", "made_up"), attempt, TRIAL, side or SI.StandInSide({}, views_needed=views))
    for _ in range(views):
        done = e.look([{"camera": "left", "data": SI.picture(shown, "left")}, {"camera": "right", "data": SI.picture(shown, "right", "2")}], "c" * 64, [0.1] * 14, None, at)
    assert done
    return e, e.finish(at)


def check(tmp, block, **k):
    return CE.problems(tmp / "run", TRIAL, 1, block, k.get("start", "0" * 32), k.get("last", STATE))


@pytest.mark.parametrize("shown, fault, views, word", [(GOOD, None, 1, "SEEN_SOLVED"), (GOOD, None, 2, "SEEN_SOLVED"), (OTHER, None, 1, "SEEN_NOT_SOLVED"), (GOOD, "impossible", 1, "ILLEGAL"), (GOOD, "unknown", 1, "NOT_READ")])
def test_what_the_cameras_see_is_kept_and_checked(tmp_path, shown, fault, views, word):
    _, b = read(tmp_path, shown, SI.StandInSide({}, fault, views_needed=views), views)
    assert b["word"] == word and b["error"] is None and b["views"] == views and b["kept"] and check(tmp_path, b) == []
    assert not (tmp_path / "run").exists() and not CR.folder(tmp_path / "run").exists()              # beside the run and beside the starts


def test_the_reader_cannot_tell_the_end_from_the_start(tmp_path):
    """Every byte that the reader gets at the end is one that it could get at a start; only the ticket is new."""
    a, b = SI.StandInSide({}), SI.StandInSide({})
    s = CR.Session(tmp_path / "s", ("e", "made_up"), 1, 1, TRIAL, a)
    s.look([{"camera": "left", "data": SI.picture(GOOD, "left")}], "c" * 64, [0.1] * 14, None, moment)
    e = CE.EndSession(tmp_path / "s", ("e", "made_up"), 1, TRIAL, b)
    e.look([{"camera": "left", "data": SI.picture(GOOD, "left")}], "c" * 64, [0.1] * 14, None, moment)
    e.finish(moment)
    assert s.ticket != e.ticket and a.got[0][1].replace(s.ticket.encode(), b"T") == b.got[0][1].replace(e.ticket.encode(), b"T") and a.got[0][2] == b.got[0][2]
    assert [g[0] for g in b.got] == ["read_view", "finish_reading"]                                     # neither solver nor compiler is asked
    given = json.dumps([str(g) for g in b.got])
    assert TRIAL["scramble"]["moves"] not in given and TRIAL["solution"] not in given and "880970" not in given and "end" not in b.got[0][1].decode()


@pytest.mark.parametrize("where", ["read_view", "finish_reading", "fields", "picture", "nothing"])
def test_a_failure_here_never_costs_the_record_of_the_tour(tmp_path, where):
    side, data = SI.StandInSide({}), SI.picture(GOOD, "left")

    def broken(*_a):
        raise RuntimeError("guarded process: time: more than 60 s")
    if where in ("read_view", "finish_reading"):
        setattr(side, where, broken)
    if where == "fields":
        side.finish_reading = lambda v: {"fields": {"x": 1}}
    if where == "picture":
        side.STAND_IN, data = False, b"no PNG"
    e = CE.EndSession(tmp_path / "run", ("e", "made_up"), 1, TRIAL, side)
    if where != "nothing":
        assert e.look([{"camera": "left", "data": data}], "c" * 64, [0.1] * 14, None, moment) is True
    b = e.finish(moment)
    assert b["word"] == "NOT_READ" and b["error"] and b["reading_sha256"] is None and check(tmp_path, b) == []
    with pytest.raises(RuntimeError, match="read once"):
        e.finish(moment)
    with pytest.raises(RuntimeError, match="no plan"):
        e.plan(moment)


def test_a_full_disk_never_costs_the_record_either(tmp_path, monkeypatch):
    real = CR.write_new
    monkeypatch.setattr(CR, "write_new", lambda p, raw: (_ for _ in ()).throw(OSError(28, "full")) if p.name in ("END.json", "reading.json") else real(p, raw))
    _, b = read(tmp_path)
    assert b["word"] == "NOT_READ" and b["kept"] is False and "OSError" in b["error"] and check(tmp_path, b) == []
    assert check(tmp_path, {**b, "word": "SEEN_SOLVED"}) != []


CHANGES = {
    "word": lambda d, e, b: (e.update(word="SEEN_SOLVED"), b.update(word="SEEN_SOLVED")), "reading": lambda d, e, b: (d / "reading.json").write_bytes(CR.canon({**json.loads((d / "reading.json").read_bytes()), "raw": 1})),
    "reading gone": lambda d, e, b: (d / "reading.json").unlink(), "picture": lambda d, e, b: next(d.glob("picture_*")).write_bytes(b"x"), "picture gone": lambda d, e, b: next(d.glob("picture_*")).unlink(),
    "request": lambda d, e, b: (d / "request_1.json").write_bytes((d / "request_1.json").read_bytes().replace(b"left", b"last")), "a file more": lambda d, e, b: (d / "x").write_text(""), "END gone": lambda d, e, b: (d / "END.json").unlink(),
    "another solve": lambda d, e, b: e.update(tid="x"), "a field more": lambda d, e, b: e.update(scramble="R"), "moved": lambda d, e, b: e["moments"][0].update(state_after="b" * 64), "no moment": lambda d, e, b: e.update(moments=[]),
    "error beside a word": lambda d, e, b: e.update(error="x")}


@pytest.mark.parametrize("name", CHANGES)
@pytest.mark.parametrize("hash_too", [False, True], ids=["", "and the record's hash"])
def test_every_change_afterwards_is_seen(tmp_path, name, hash_too):
    """``hash_too``: somebody changes the record's hash of END.json as well; the content still has to fit."""
    _, b = read(tmp_path, OTHER)
    d = CE.folder(tmp_path / "run") / "e__made_up__attempt1"
    e = json.loads((d / "END.json").read_bytes())
    was = CR.canon(e)
    CHANGES[name](d, e, b)
    if CR.canon(e) != was:
        (d / "END.json").write_bytes(CR.canon(e))
        if hash_too:
            b["end_sha256"] = CR.sha(CR.canon(e))
    assert check(tmp_path, b) != []


def test_it_must_be_the_last_state_of_this_tour_and_a_ticket_of_its_own(tmp_path):
    e, b = read(tmp_path)
    assert "the cameras did not look at the last state of the tour" in check(tmp_path, b, last="b" * 64)
    assert any("ticket" in p for p in check(tmp_path, b, start=e.ticket)) and check(tmp_path, None) == ["the record does not say what the cameras saw at the end"]


def test_the_report_stands_beside_the_verdict():
    r = CE.report({"a": {"word": "SEEN_SOLVED", "solved": True, "passed": True}, "b": {"word": "SEEN_SOLVED", "solved": False, "passed": False}, "c": {"word": "SEEN_NOT_SOLVED", "solved": True, "passed": True},
                   "d": {"word": None, "solved": True, "passed": True}, "e": {"word": "ILLEGAL", "solved": False, "passed": False}, "f": {"word": "SEEN_NOT_SOLVED", "solved": False, "passed": False},
                   "g": {"word": "SEEN_SOLVED", "solved": True, "passed": False}})
    assert (r["n"], r["passed"], r["passed_and_seen_solved"], r["not_read"]) == (7, 3, 1, 2) and r["seen_solved_but_not_solved"] == ["b"] and r["solved_but_seen_not_solved"] == ["c"]
    assert [r["solves"][k]["reading"] for k in "abcdefg"] == ["right", "WRONG", "WRONG", "not read", "not read", "right", "right"]


def test_nothing_is_connected_and_the_rule_of_the_start_is_not_used():
    text = (CE.Path(CE.__file__)).read_text(encoding="utf-8")
    calls = {n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "") for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Call)}
    assert not calls & {"nothing_to_solve", "start_outcome", "outcome"}
    here = CE.Path(CE.__file__).parent
    assert [f.name for f in here.glob("g6_*.py") if "g6_camera_end" in f.read_text(encoding="utf-8") and f.name != "g6_camera_end.py"] == []
