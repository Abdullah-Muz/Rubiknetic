"""The reading at the end inside the runner's record, both checks and both verdicts (g6_camera_end.py, second check in g6_rescore.py). MuJoCo blocked; reader, planner, compiler and tour are STAND-INS. Nothing here is
evidence. Every check is shown twice: it finds exactly its own fault, and with that check switched off the fault is no longer found. A fault makes the READING void, not the run (review 3c5cfc3a)."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import copy  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_camera_end as CE  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_standin as SI  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_rerun as RR  # noqa: E402
import g6_rescore as RS  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from rubiknetic.cube_logic import SOLVED, parse  # noqa: E402
from test_d49_camera_run import Camera, cam  # noqa: E402,F401
from test_d49_interruptions import fixture_list  # noqa: E402,F401


def cubie(c) -> dict:
    return {k: list(getattr(c, k)) for k in ("cp", "co", "ep", "eo")}


GOOD, OTHER = cubie(SOLVED), cubie(SOLVED.apply_all(parse("R U")))
PASSES, FAILS = "g6f_28145", "g6f_28147"                                    # of the three replayed tours the last one did not solve the cube
DEAD = RuntimeError("guarded process: program: the reader died")


def record(c, tid=PASSES):
    return json.loads((c.out / "G6fake" / f"{tid}.json").read_text())


def boom(*_a):
    raise DEAD


# ---- the record -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("end, word, error", [
    ({"shows": GOOD}, "SEEN_SOLVED", None), ({"shows": OTHER}, "SEEN_NOT_SOLVED", None), ({"shows": GOOD, "fault": "impossible"}, "ILLEGAL", None), ({"shows": GOOD, "fault": "unknown"}, "NOT_READ", None),
    ({"shows": GOOD, "shots": boom}, "NOT_READ", "the reader died"), ({"shows": GOOD, "moment": boom}, "NOT_READ", "the reader died"), ({"shows": GOOD, "moment": lambda: {"time": float("nan"), "steps": 1, "state_sha256": "a"}}, "NOT_READ", "END.json"),
    ({"shows": GOOD, "shots": lambda n: ([], "c" * 64, [0.1], None)}, "NOT_READ", "pictures"), ({"shows": GOOD, "shots": lambda n: None}, "NOT_READ", "TypeError"), (None, "NOT_READ", "did not ask")],
    ids=["solved", "not solved", "impossible", "unknown", "no picture can be made", "the simulation gives no state", "a time that is no number", "no pictures", "nonsense from the tour", "never asked"])
def test_the_word_stands_in_the_record_and_the_tour_is_never_lost(cam, end, word, error):  # noqa: F811
    tid, cam.ex = cam.one(), {"end": end}
    assert cam.run() == 1
    r, v = record(cam), cam.verdict()
    b = r["g6"]["camera_end"]
    assert b["word"] == word and (error is None and b["error"] is None or error in b["error"]) and not r.get("harness_exception"), b
    assert v["combined_status"] == "REPORTED" and T.passed(v) == [tid], (v["primary"]["integrity_problems"], v["comparison"]["disagreements"])        # passed whatever the cameras saw
    if b["kept"]:
        assert b["end_sha256"] == CR.sha((CE.attempt_folder(cam.out, ("G6fake", tid), 1) / "END.json").read_bytes())


@pytest.mark.parametrize("part", ["read_view", "finish_reading"])
def test_a_reader_that_crashes_at_the_end_costs_nothing(cam, monkeypatch, part):  # noqa: F811
    tid, cam.ex = cam.one(), {"end": {"shows": GOOD}}
    real, n = getattr(SI.StandInSide, part), [0]

    def second_time(self, *a):
        n[0] += 1
        return boom() if n[0] > 1 else real(self, *a)
    monkeypatch.setattr(SI.StandInSide, part, second_time)
    assert cam.run() == 1
    b, v = record(cam)["g6"]["camera_end"], cam.verdict()
    assert (b["word"], b["kept"]) == ("NOT_READ", True) and "the reader died" in b["error"] and v["combined_status"] == "REPORTED" and T.passed(v) == [tid]


@pytest.mark.parametrize("name", ["END.json", "reading.json", "request_1.json", "picture_1_1.txt"])
def test_a_full_disk_at_the_end_costs_nothing_and_nothing_is_claimed(cam, monkeypatch, name):  # noqa: F811
    """Found here: if only END.json could not be written, the first part said SEEN_SOLVED and "not kept"; the whole run would have been INVALID."""
    tid, cam.ex = cam.one(), {"end": {"shows": GOOD}}
    real = CR.write_new
    monkeypatch.setattr(CR, "write_new", lambda p, raw: (_ for _ in ()).throw(OSError(28, "No space left on device")) if p.name == name and p.parent.parent.name.endswith("_camera_end") else real(p, raw))
    assert cam.run() == 1
    b, v = record(cam)["g6"]["camera_end"], cam.verdict()
    assert b["word"] == "NOT_READ" and b["read_state"] is None and b["kept"] is (name != "END.json") and v["combined_status"] == "REPORTED" and T.passed(v) == [tid], (b, v["primary"]["integrity_problems"])


def test_the_end_is_read_once_and_a_failed_start_or_a_broken_program_has_a_word_too(cam):  # noqa: F811
    cam.one()
    s = CR.Session(cam.tmp / "x" / "run", ("e", "t"), 1, 1, cam.doc["trials"][0], cam.side)
    s.read_end(boom, boom)                                                    # before there was a plan
    first = s.ended
    s.block = {"x": 1}
    s.read_end(boom, boom)
    assert first["word"] == "NOT_READ" and "before there was a plan" in first["error"] and s.ended is first and not CE.folder(s.out).exists()
    cam.side.fault = "unknown"
    assert cam.run() == 1
    b, v = record(cam)["g6"]["camera_end"], cam.verdict()
    assert "no tour" in b["error"] and v["combined_status"] == "REPORTED" and v["primary"]["camera_ends"]["not_read"] == 1


@pytest.mark.parametrize("at, says", [("after_reading", "broke before the end"), ("after_end", None)])
def test_a_program_that_breaks_is_judged_as_before(cam, at, says):  # noqa: F811
    cam.one()
    cam.ex = {"end": {"shows": GOOD}, "break_at": at}
    assert cam.run() == 1
    b, v = record(cam)["g6"]["camera_end"], cam.verdict()
    assert v["combined_status"] == "REPORTED" and not T.passed(v) and v["primary"]["camera_ends"]["solves"] == {} and (says in b["error"] if says else b["word"] == "SEEN_SOLVED"), (v["primary"]["integrity_problems"], b)


def test_two_views_at_the_end_and_a_second_attempt_after_an_outside_crash(cam):  # noqa: F811
    tid, cam.side.views_needed = cam.one(), 2
    cam.ex = {"end": {"shows": GOOD}}
    cam.boom = {tid: [cam.outside()]}
    with pytest.raises(X.Interrupted):
        cam.run()
    d = CE.attempt_folder(cam.out, ("G6fake", tid), 1)                        # as if the first attempt had been killed while it read at the end
    d.mkdir(parents=True)
    (d / "request_1.json").write_bytes(b"{}")
    (d / ".picture_1_1.txt.tmp").write_bytes(b"x")
    cam.machine()
    cam.signal = None
    assert cam.run() == 1
    b, v = record(cam)["g6"]["camera_end"], cam.verdict()
    assert (b["word"], b["views"]) == ("SEEN_SOLVED", 2) and v["combined_status"] == "REPORTED" and T.passed(v) == [tid], (v["primary"]["integrity_problems"], v["comparison"]["disagreements"])
    assert {f.name for f in CE.attempt_folder(cam.out, ("G6fake", tid), 2).glob("request_*")} == {"request_1.json", "request_2.json"}


# ---- the verdicts --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_seen_as_solved_but_not_solved_stands_in_both_verdicts_and_changes_neither(cam):  # noqa: F811
    cam.ex = {"end": {"shows": GOOD}}                                         # the cameras claim "solved" for all three; the last cube is not
    assert cam.run() == 3
    v, second = cam.verdict(), cam.rescore()
    a = v["primary"]["camera_ends"]
    assert v["combined_status"] == "REPORTED" and T.passed(v) == ["g6f_28145", "g6f_28146"], (v["primary"]["integrity_problems"], v["comparison"]["disagreements"])
    assert a["seen_solved_but_not_solved"] == [FAILS] == second["camera_ends"]["seen_solved_but_not_solved"] and a["solves"][FAILS]["reading"] == "WRONG"
    assert (a["n"], a["passed"], a["passed_and_seen_solved"]) == (3, 2, 2) and f"SEEN AS SOLVED BUT NOT SOLVED: ['{FAILS}']" in a["statement"] and FAILS in second["camera_ends"]["statement"]
    assert "the user has not answered" in a["statement"] and CE.OPEN in v["primary"]["unresolved"] and not v["primary"]["final"]
    b = next(iter(v["primary"]["aggregate"]["per_stage"].values()))
    assert b["k_success"] == 2 and "camera_ends" not in json.dumps(b)
    # the two scorers must agree on it
    for change in (lambda x: x["solves"][FAILS].update(word="SEEN_NOT_SOLVED"), lambda x: x.update(seen_solved_but_not_solved=[]), lambda x: x.update(rule="needed for a pass"), lambda x: x.update(void={FAILS: ["x"]})):
        other = copy.deepcopy(v["primary"])
        change(other["camera_ends"])
        c = RS.compare(other, second)
        assert c["combined_status"] == "REPORTED" and any("the two scorers disagree" in n for n in c["notes"])                # said, and nothing else
    assert any("disagree" in n for n in RS.compare({k: x for k, x in v["primary"].items() if k != "camera_ends"}, second)["notes"]) and not any("READING" in n for n in v["comparison"]["notes"])


def test_what_the_cameras_saw_never_decides(cam, monkeypatch, tmp_path):  # noqa: F811
    """The same three tours, the cameras see everything wrong: every solve, count and reason is the same."""
    def told(c, end):
        c.ex = {"end": end}
        assert c.run() == 3
        p = c.verdict()["primary"]
        return {"trials": p["trials"], "aggregate": p["aggregate"], "reasons": p["reasons_g6"], "integrity": p["integrity_problems"]}
    first = told(cam, {"shows": GOOD})
    shutil.rmtree(cam.out), shutil.rmtree(CR.folder(cam.out)), shutil.rmtree(CE.folder(cam.out)), shutil.rmtree(cam.out.with_name("run_interruptions"))
    cam.reg.unlink(), GI.heads_path(cam.reg).unlink()
    cam.side.fault = None
    assert told(cam, {"shows": OTHER}) == first


# ---- records from before -------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_a_run_without_camera_end_is_judged_exactly_as_before(cam, monkeypatch):  # noqa: F811
    """A run as the old code wrote it, and the verdict code of the commit before (the new parts taken out): the same verdict, to the last letter."""
    monkeypatch.delitem(T.CODE, CE.PINNED)                                    # an old manifest does not name the file
    old_block = CR.block_now
    monkeypatch.setattr(CR, "block_now", lambda j: {k: v for k, v in old_block(j).items() if k != "camera_end"})
    assert cam.run() == 3 and "camera_end" not in record(cam)["g6"]
    now = cam.verdict(), cam.rescore()
    assert now[0]["combined_status"] == "REPORTED" and "camera_ends" not in now[0]["primary"] and "camera_ends" not in now[1] and CE.OPEN not in now[0]["primary"]["unresolved"]
    monkeypatch.setattr(CE, "run_problems", lambda *a: [])
    monkeypatch.setattr(CE, "for_verdict", lambda *a: None)
    monkeypatch.setattr(RS, "_camera_ends", lambda *a: {"problems": [], "words": None})
    before = cam.verdict(), cam.rescore()
    text = lambda x: json.dumps(x, sort_keys=True, default=str)  # noqa: E731
    assert text(before) == text(now)


def test_a_new_run_that_is_silent_in_every_record_is_found_by_both_checks(cam, monkeypatch):  # noqa: F811
    """Review 3c5cfc3a, 2: the program forgets the field everywhere, and there is no folder. The manifest pins the file, so the run ought to read."""
    tid, old_block = cam.one(), CR.block_now
    monkeypatch.setattr(CR, "block_now", lambda j: {k: v for k, v in old_block(j).items() if k != "camera_end"})
    assert cam.run() == 1 and "camera_end" not in record(cam)["g6"] and not CE.folder(cam.out).exists()
    v, s = cam.verdict(), cam.rescore()
    a, b = v["primary"]["camera_ends"], s["camera_ends"]
    assert v["combined_status"] == "REPORTED" and T.passed(v) == [tid] and CE.OPEN in v["primary"]["unresolved"]
    assert "although this run reads there" in str(a["void"][tid]) and b["void"] == {tid: ["the record is silent about the end"]} and a["solves"][tid]["word"] == "NOT_READ" == b["solves"][tid][0] and "1 readings at the end are void" in a["statement"]


@pytest.mark.parametrize("second_time, says", [({"shows": GOOD}, None), ({"shows": OTHER}, "word"), ({"shows": GOOD, "shots": boom}, "word")], ids=["same", "seen otherwise", "not read"])
def test_the_repeat_run_reports_another_end_and_is_reproduced_all_the_same(cam, tmp_path, second_time, says):  # noqa: F811
    """Review 3c5cfc3a, 1: a difference here made the combined verdict INVALID."""
    cam.ex = {"end": {"shows": GOOD}}
    assert cam.run() == 3
    cam.side.fault = None
    cam.ex = {"end": second_time}
    RR.run_rerun(cam.out, cam.doc, tmp_path / "again", executor=cam.executor(), base=cam.d, env=T.ENV, head="c", code=T.CODE, log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
                 find_workers=lambda o: [], sleep=lambda s: cam.t.__setitem__(0, cam.t[0] + s), clock=lambda: cam.t[0], attempt_registry=cam.reg)
    v = cam.verdict(rerun_out=tmp_path / "again")
    said = [n for n in v["rerun"]["notes"] if "READING AT THE END differs" in n]
    assert v["rerun_status"] == "REPRODUCED" and v["combined_status"] == "REPORTED", v["rerun"]["mismatches"]
    assert said == [] if says is None else len(said) == 1 and says in said[0]


@pytest.mark.parametrize("name", ["reading.json", "END.json", "request_1.json"])
def test_an_error_after_the_file_is_in_its_place_costs_at_most_the_reading(cam, monkeypatch, name):  # noqa: F811
    """Review 3c5cfc3a, 4: the temporary file could not be removed; it made the whole run INVALID."""
    tid, cam.ex = cam.one(), {"end": {"shows": GOOD}}
    real = CR.write_new

    def write(p, raw):
        real(p, raw)
        if p.name == name and "_camera_end" in str(p):
            p.with_name(f".{p.name}.tmp").write_bytes(raw)
            raise OSError(5, "Input/output error")
    monkeypatch.setattr(CR, "write_new", write)
    assert cam.run() == 1
    b, v = record(cam)["g6"]["camera_end"], cam.verdict()
    assert v["combined_status"] == "REPORTED" and T.passed(v) == [tid] and v["primary"]["camera_ends"]["void"] == {} == cam.rescore()["camera_ends"]["void"], v["primary"]["camera_ends"]
    assert b["word"] == ("NOT_READ" if name == "request_1.json" else "SEEN_SOLVED")


# ---- every check finds its own fault, and only it does --------------------------------------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def finished(tmp_path_factory, fixture_list):  # noqa: F811
    """One finished solve with a pose log and a good reading at the end."""
    mp = pytest.MonkeyPatch()
    c = Camera(tmp_path_factory.mktemp("end"), *fixture_list, mp)
    c.one()
    c.ex = {"pose": True, "end": {"shows": GOOD}}
    assert c.run() == 1
    yield c
    mp.undo()


def flat(got):
    return [*got["invalid"], *(x for q in got["void"].values() for x in q), *got["other"]]


class Run:
    """A copy of the finished run that a test may spoil. ``bind``: puts the hashes right again, as somebody would who can write every file."""

    def __init__(self, c, tmp: Path):
        for f in (c.out, CR.folder(c.out), CE.folder(c.out)):
            shutil.copytree(f, tmp / f.name)
        self.out, self.k = tmp / c.out.name, ("G6fake", PASSES)
        self.d, self.man, self.begun = CE.attempt_folder(self.out, self.k, 1), json.loads((self.out / "MANIFEST.json").read_text()), GI.begun_lines(self.out)
        self.rec = json.loads((self.out / "G6fake" / f"{PASSES}.json").read_text())
        self.b, self.e, self.recs = self.rec["g6"]["camera_end"], self.load("END.json"), {self.k: self.rec}
        self.start = json.loads((CR.attempt_folder(self.out, self.k, 1) / "START.json").read_bytes())

    def load(self, f):
        return json.loads((self.d / f).read_bytes())

    def put(self, f, obj):
        (self.d / f).write_bytes(CR.canon(obj))

    def bind(self, **e):
        self.e.update(e)
        self.e["requests"] = [CR.sha(f.read_bytes()) for f in sorted(self.d.glob("request_*"))]
        self.e["reading_sha256"] = self.b["reading_sha256"] = CR.sha((self.d / "reading.json").read_bytes())
        self.put("END.json", self.e)
        self.b.update(end_sha256=CR.sha((self.d / "END.json").read_bytes()), word=self.e["word"], error=self.e["error"])

    def request(self, **new):
        self.put("request_1.json", {**self.load("request_1.json"), **new})

    def moment(self, **new):
        self.bind(moments=[{**self.e["moments"][0], **new}])

    def sorted_1(self, module=CE):
        return module.check(self.out, self.man, self.begun, self.recs)

    def sorted_2(self, module=RS):
        r = module._camera_ends(self.out, self.man, self.man, self.begun, self.recs, {self.k: self.man["trials"][0]})
        return {"invalid": r["problems"], "void": r["void"], "other": r["other"]}

    def first(self, module=CE):
        return flat(self.sorted_1(module))

    def second(self, module=RS):
        return flat(self.sorted_2(module))


def start_pictures(r):
    """The files of the start, handed in again: pictures, requests and reading of the start, with the end's own ticket."""
    s = CR.attempt_folder(r.out, r.k, 1)
    for f in r.d.glob("picture_*"):
        shutil.copy(s / f.name, f)
    r.put("request_1.json", {**json.loads((s / "request_1.json").read_bytes()), "ticket": r.e["ticket"]})
    shutil.copy(s / "reading.json", r.d)
    r.b["read_state"] = r.load("reading.json")["fields"]["camera_observed_state"]
    r.bind(pictures=r.start["pictures"], word="SEEN_NOT_SOLVED")


def as_text(r):
    d = r.load("reading.json")
    s = d["fields"]["camera_observed_state"] = r.b["read_state"] = {k: [str(v) for v in q] for k, q in d["fields"]["camera_observed_state"].items()}
    assert s
    r.put("reading.json", d)
    r.bind()


def second_is_start(r):
    s = CR.attempt_folder(r.out, r.k, 1)
    old = json.loads((s / "request_1.json").read_bytes())
    for i in (1, 2):
        shutil.copy(s / f"picture_1_{i}.txt", r.d / f"picture_2_{i}.txt")
    r.put("request_2.json", {**r.load("request_1.json"), "views": [{**v, "view": 2} for v in old["views"]]})
    pics = r.e["pictures"] + r.start["pictures"]
    r.put("reading.json", {**r.load("reading.json"), "pictures": pics})
    r.b["views"] = 2
    r.bind(pictures=pics, moments=r.e["moments"] * 2)


def swapped(r):
    x = r.load("reading.json")
    r.put("reading.json", {**x, "pictures": x["pictures"][::-1]})
    r.bind()


def silent(r):
    del r.rec["g6"]["camera_end"]


def unkept(r, files=(), **k):
    for f in r.d.iterdir():
        f.name in files or f.unlink()
    r.b.clear(), r.b.update(CE.not_read("x", True, k.pop("views", 0)), **k)


FAULTS = {  # name: (what is done, words of the first check, words of the second check)
    "END.json changed": (lambda r: (r.d / "END.json").write_bytes((r.d / "END.json").read_bytes() + b" "), "END.json is not the file that the record names", "another END.json than the record's"),
    "END.json of another attempt": (lambda r: r.bind(attempt=2), "END.json belongs to another solve or attempt", "END.json is not of this attempt"),
    "another word in the record": (lambda r: r.b.update(word="SEEN_NOT_SOLVED"), "the record and END.json disagree", "record and END.json say different things"),
    "another state in the record": (lambda r: r.b.update(read_state=OTHER), "the record names another state than the reading", "the record names a state that was not read"),
    "a request changed": (lambda r: r.request(calibration_sha256="d" * 64), "a request is missing, was added or was changed", "the requests at the end are not the ones named"),
    "a picture changed": (lambda r: (r.d / "picture_1_1.txt").write_bytes(b"x"), "a picture is missing or not the one that was read", "the pictures of the end are not the ones named"),
    "a picture missing": (lambda r: (r.d / "picture_1_2.txt").unlink(), "a picture is missing or not the one that was read", "the pictures of the end are not the ones named"),
    "a word to the reader": (lambda r: (r.request(moment="end"), r.bind()), "a request has not the fixed form", "the request at the end has another form than a request at the start"),
    "the scramble in the request": (lambda r: (r.request(robot_joints=r.man["trials"][0]["scramble"]["cubie"]["cp"]), r.bind()), "a request gives the scramble away", "the request at the end holds the scramble"),
    "two tickets": (lambda r: (r.request(ticket="f" * 32), r.bind()), "the end was asked with the ticket of the start, or with two tickets", "two tickets at the end"),
    "the ticket of the start used again": (lambda r: (r.request(ticket=r.start["ticket"]), r.bind(ticket=r.start["ticket"])), "a ticket was used twice", "the same ticket stands in two files"),
    "the reading changed": (lambda r: r.put("reading.json", {**r.load("reading.json"), "raw": 1}), "the reading is missing, was added or was changed", "the reading at the end is not the one named"),
    "the reading of other pictures": (swapped, "the reading is not made from the pictures of its requests", "the reading at the end does not belong to its pictures"),
    "a word that was not read": (lambda r: r.bind(word="SEEN_NOT_SOLVED"), "the word does not follow from the reading", "END.json says "),
    "a look without its moment": (lambda r: r.bind(moments=[]), "a view without its moment in the simulation", "looks and moments at the end do not fit together"),
    "movement during the reading": (lambda r: r.moment(state_after="b" * 64), "the simulated state changed while the camera was read", "the simulation went on during the reading at the end"),
    "pictures from an earlier state": (lambda r: r.moment(state_before=CR.sha(b"t5"), state_after=CR.sha(b"t5")), "the cameras did not look at the last state of the tour", "the end was not read in the last state of this tour"),
    "looked too early": (lambda r: r.moment(time=0.5, steps=1000), "the cameras looked before the end of the tour", "the end was not read in the last state of this tour"),
    "the pictures of the start again": (start_pictures, "the pictures of the start were shown again at the end", "the end shows the pictures of the start"),
    "a look long after the tour": (lambda r: r.moment(time=1e6, steps=2 * 10 ** 9), "the first look came long after the end of the tour", "more than a minute between the tour and the look at its end"),
    "steps that cannot be": (lambda r: r.moment(steps=-5), "time and steps of a look do not fit together", "steps and time at the end are not those of one simulation"),
    "another number of a view": (lambda r: (r.request(views=[{**v, "view": 2} for v in r.load("request_1.json")["views"]]), r.bind()), "a view has the number of another one", "the views at the end are not numbered as they were taken"),
    "the state as text": (as_text, "the state is not written in whole numbers", "the state read at the end holds something else than whole numbers"),
    "the second view shows the start": (second_is_start, "the pictures of the start were shown again at the end", "the end shows the pictures of the start"),
    "a strange file": (lambda r: (r.d / "notes.txt").write_text("x"), "there is a file that the procedure does not write", "a file that the procedure does not write at the end"),
    "seen, but nothing kept": (lambda r: unkept(r, word="SEEN_SOLVED"), "the record says that END.json was not kept, and yet that something was seen", "something was seen, but nothing kept"),
    "kept, but the record says no": (lambda r: unkept(r, ("END.json",), views=1), "the record says that END.json was not kept, but it is there", "files that the record knows nothing of"),
    "a reading that nobody names": (lambda r: unkept(r, ("reading.json",)), "there are files of a reading at the end that the record does not name", "files that the record knows nothing of"),
    "the record is silent": (silent, "although this run reads there", "the record is silent about the end"),
    "a solve that was never begun": (lambda r: shutil.copytree(r.d, r.d.with_name("G6fake__x__attempt1")), "belongs to no solve that was begun", "belongs to no begun solve"),
    "strange file of a broken-off attempt": (lambda r: (r.recs.clear(), (r.d / "notes.txt").write_text("x")), "there is a file that the procedure does not write", "a file that is not of the procedure"),
}
LAST = {  # these stop the check at once: without them the files cannot be read further, so here only the words are looked for
    "END.json missing": (lambda r: (r.d / "END.json").unlink(), "END.json is missing", "no END.json"),
    "another form of END.json": (lambda r: r.bind(more=1), "END.json has other fields than agreed", "END.json is not of this attempt"),
    "another form of the record": (lambda r: r.b.update(more=1), "camera_end in the record has other fields than agreed", "the record's words about the end have another form"),
    "END.json is no JSON": (lambda r: (r.d / "END.json").write_bytes(b"{"), "unreadable (", "cannot be read ("),
    "a list of compiled plans": (lambda r: r.man.pop("start_source"), "a list of compiled plans has readings at the end", "read by cameras in a list of compiled plans"),
}


def without(module, words: str):
    """The module with every check that says ``words`` switched off; nothing else changes."""
    hit = [0]

    def says(node):
        return any(isinstance(n, ast.Constant) and isinstance(n.value, str) and words in n.value for n in ast.walk(node))

    class Off(ast.NodeTransformer):
        def visit_Tuple(self, n):                                              # (condition, "words")
            if len(n.elts) == 2 and isinstance(n.elts[1], ast.Constant) and says(n.elts[1]):
                hit[0] += 1
                return ast.Tuple([ast.Constant(False), n.elts[1]], ast.Load())
            return self.generic_visit(n)

        def visit_If(self, n):
            before = hit[0]
            self.generic_visit(n)
            if hit[0] == before and len(n.body) == 1 and isinstance(n.body[0], (ast.Expr, ast.Return)) and says(n.body[0]):
                hit[0] += 1
                n.test = ast.Constant(False)
            return n

        def visit_IfExp(self, n):
            if says(n.body) or says(n.orelse):
                hit[0] += 1
                return ast.List([], ast.Load())
            return self.generic_visit(n)

        def visit_ListComp(self, n):
            if says(n.elt):
                hit[0] += 1
                return ast.List([], ast.Load())
            return self.generic_visit(n)
    text = Path(module.__file__).read_text(encoding="utf-8")
    m = types.ModuleType(module.__name__ + "_off")
    m.__file__ = module.__file__
    exec(compile(ast.fix_missing_locations(Off().visit(ast.parse(text))), module.__file__, "exec"), m.__dict__)
    assert hit[0], f"no check says {words!r}"
    return m


def test_a_good_run_has_no_fault(finished, tmp_path):
    r = Run(finished, tmp_path)
    assert r.b["word"] == "SEEN_SOLVED" and r.first() == [] == r.second()
    r.recs.clear()                                                            # broken off while it was writing
    (r.d / ".END.json.tmp").write_bytes(b"{")
    assert r.first() == [] == r.second()


@pytest.mark.parametrize("name", FAULTS)
def test_each_check_finds_its_fault_and_without_it_nobody_does(finished, tmp_path, name):
    r = Run(finished, tmp_path)
    do, one, two = FAULTS[name]
    do(r)
    a, b = r.first(), r.second()
    assert len(a) == 1 and one in a[0], a
    assert len(b) == 1 and two in b[0], b
    assert r.first(without(CE, one)) == []
    assert r.second(without(RS, two)) == []
    assert r.sorted_1()["invalid"] == [] == r.sorted_2()["invalid"] and set(r.sorted_1()["void"]) == set(r.sorted_2()["void"]) and bool(r.sorted_1()["void"]) != bool(r.sorted_1()["other"])                # the reading, never the run


def test_movement_before_the_last_state_was_written_touches_the_tour_and_makes_the_run_invalid(finished, tmp_path):
    r = Run(finished, tmp_path)
    r.moment(state_before=CR.sha(b"t5"))                                      # the pose log's last state is the one AFTER the movement
    one, two = "before the tour's last state was written down", "the tour's last state was not yet written"
    assert any(one in x for x in r.sorted_1()["invalid"]) and any(two in x for x in r.sorted_2()["invalid"])
    assert r.sorted_1(without(CE, one))["invalid"] == [] == r.sorted_2(without(RS, two))["invalid"]


@pytest.mark.parametrize("name", LAST)
def test_files_that_cannot_be_read_further_are_a_fault(finished, tmp_path, name):
    r = Run(finished, tmp_path)
    do, one, two = LAST[name]
    do(r)
    assert any(one in x for x in r.first()) and any(two in x for x in r.second()), (r.first(), r.second())
    if not one.startswith("unreadable"):                                      # that one is the net under all others: it has no condition of its own
        assert not any(one in x for x in r.first(without(CE, one))) and not any(two in x for x in r.second(without(RS, two)))


def test_the_two_checks_share_no_code():
    names = {a.name for n in ast.walk(ast.parse(Path(RS.__file__).read_text(encoding="utf-8"))) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    assert not any("camera" in n or n.startswith("g6_") for n in names) and "g6_rescore" not in Path(CE.__file__).read_text(encoding="utf-8").replace("``g6_rescore``", "")


@pytest.mark.parametrize("do", ["END.json changed", "END.json missing", "movement during the reading"])
def test_a_void_reading_leaves_run_and_solve_and_only_a_touched_tour_is_invalid(cam, do):  # noqa: F811
    """Through both whole verdicts, with the real registry; the record is not touched. Movement: without a pose log nobody can say whether the last state was written before it, so it counts against us."""
    tid, cam.ex = cam.one(), {"end": {"shows": GOOD}}
    if do == "movement during the reading":
        n = [0]

        def moment():
            n[0] += 1
            return {"time": 30.0, "steps": 60000, "state_sha256": CR.sha(str(n[0]).encode())}
        cam.ex["end"]["moment"] = moment
    assert cam.run() == 1
    d = CE.attempt_folder(cam.out, ("G6fake", tid), 1)
    if do == "END.json changed":
        (d / "END.json").write_bytes((d / "END.json").read_bytes() + b" ")
    if do == "END.json missing":
        (d / "END.json").unlink()
    v, s = cam.verdict(), cam.rescore()
    if do == "movement during the reading":
        assert v["combined_status"] == "INVALID" and s["status"] == "INVALID" and any("camera end" in p for p in v["primary"]["integrity_problems"]) and any("end of " in p for p in s["problems"])
        return
    a, b = v["primary"]["camera_ends"], s["camera_ends"]
    assert v["combined_status"] == "REPORTED" and T.passed(v) == [tid] and list(a["void"]) == [tid] == list(b["void"]), (v["primary"]["integrity_problems"], v["comparison"])
    assert a["solves"][tid]["word"] == "NOT_READ" == b["solves"][tid][0] and a["passed_and_seen_solved"] == 0 and "1 readings at the end are void" in a["statement"] and "1 readings at the end are void" in b["statement"]


def test_the_end_does_not_give_itself_away_more_than_known(cam):  # noqa: F811
    """The known limit, stated and not hidden: the bytes that the reader gets differ from a start only in ticket, picture hashes, joints and belief. The joints ARE another posture, so a reader could tell."""
    cam.one()
    cam.ex = {"end": {"shows": GOOD}}
    assert cam.run() == 1
    a, b = (json.loads(x[1]) for x in cam.side.got if x[0] == "read_view")
    assert set(a) == set(b) and {k for k in a if a[k] != b[k]} == {"ticket", "views", "robot_joints", "robot_belief"} and [v["view"] for v in b["views"]] == [1, 1]
    assert not any(w in json.dumps(b).lower() for w in ("end", "solved", "attempt", "g6f"))


def test_a_record_that_was_changed_after_it_was_logged_makes_the_run_invalid(cam):  # noqa: F811
    """That stays as it was: the record is the evidence of the tour, whatever field was changed."""
    tid, cam.ex = cam.one(), {"end": {"shows": OTHER}}
    assert cam.run() == 1
    f = cam.out / "G6fake" / f"{tid}.json"
    f.write_bytes(f.read_bytes().replace(b"SEEN_NOT_SOLVED", b"SEEN_SOLVED"))
    assert cam.verdict()["combined_status"] == "INVALID"


def test_the_new_file_is_pinned():
    assert "experiments/D49_g6_offline/g6_camera_end.py" in GI.pinned_code_files()
