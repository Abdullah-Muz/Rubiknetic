"""W-6 (R7 of REVIEW_INTEGRATION_2027-01-01.md): which channel really stopped the robot. The tour's own word (``end.channel``, ``robot_stop``) is compared with the reason in the robot's record, by the runner when the
tour ends and by both judges afterwards. Stand-ins only; no MuJoCo, no planner of G4."""
from __future__ import annotations

import ast
import json

import pytest

import fake_loop_executor as F
import loop_records as LR
import rescore_robot as RR
import robot_check as RC
import robot_tour as RT
import standin_executor as SE
from test_integration_g5 import P, Run, change, here, planner, run, stop_after, whole  # noqa: F401  (fixtures)

DROP, CAMERA = "A7d: drop suspected", RT.CAMERA_STOP


# ---- the words
def test_the_table_has_every_stop_of_g4s_program_and_no_other():
    """Read from the text of ``seq_tour.py``: another rule there, or another word, and this test says so."""
    tree = ast.parse((RC.D63.parent / "D28_g4_planner/seq_tour.py").read_text(encoding="utf-8"))
    names = {t.id: n.value.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) for t in n.targets if isinstance(t, ast.Name)}
    said, turn = set(), None
    for n in ast.walk(tree):
        if isinstance(n, ast.Return) and isinstance(n.value, ast.Tuple) and len(n.value.elts) == 2 and isinstance(n.value.elts[0], ast.Name) and n.value.elts[0].id in ("out", "log"):
            for x in ast.walk(n.value.elts[1]):
                said |= {x.value} if isinstance(x, ast.Constant) and isinstance(x.value, str) else {names[x.id]} if isinstance(x, ast.Name) and isinstance(names.get(x.id), str) else set()
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "robot":
            turn = [e.elts[0].value for e in n.value.generators[0].iter.elts]
    assert turn == ["jam_stop", "R2"] and said | {"jam_stop", "R2", "jam_stop+R2"} == set(RT.SIGNALS), said
    assert set(RT.SIGNALS.values()) <= set(LR.ROBOT_STOPS)


def test_the_pauses_words_are_known_and_both_judges_read_all_of_them_alike():
    assert {RT.NO_PLAN_STOP, *RT.PAUSE_STOPS} == set(P.REASON.values()) and RT.NO_PLAN_STOP == P.REASON[P.NO_PLAN]
    words = [*RT.SIGNALS, CAMERA, *P.REASON.values(), *(f"{x}: with a detail" for x in P.REASON.values()), "x", "", "camera"]
    for w in words:
        for asked in (True, False):
            channel, code = RT.who_stopped(w, asked)
            assert RR._who(w, asked) == (channel or "nobody", code if channel == "robot" else None), (w, asked)
    assert RT.who_stopped(None, True) == (None, None)


# ---- the two judges
@pytest.fixture(scope="module")
def stopped(whole):  # noqa: F811
    """{"camera", "robot"}: (row, tour's record) of a tour that this channel ended behind the pause."""
    it, _ = whole
    of = lambda tid: (next(t for t in it.doc["trials"] if t["tid"] == tid), it.record(tid))  # noqa: E731
    got = {"camera": of("S7-CF1-1"), "robot": of("S7-CF8-1")}
    assert {k: r["runtime"]["end"]["channel"] for k, (_, r) in got.items()} == {"camera": "camera", "robot": "robot"}
    assert {k: RT.robot_record(it.out, r)["safe_stop"]["reason"] for k, (_, r) in got.items()} == {"camera": CAMERA, "robot": DROP}
    return got


CASES = {                                                    # tour, change of the robot's own stop, change of what the tour says; fits?
    "right: camera": ("camera", {}, {}, True),
    "right: robot": ("robot", {}, {}, True),
    "the camera is named, the robot felt a drop": ("camera", {"reason": DROP}, {}, False),
    "the robot is named, the monitor did it": ("robot", {"reason": CAMERA}, {}, False),
    "another signal of the robot than the one that is named": ("robot", {"reason": "jam_stop"}, {}, False),
    "the same word for another of its stops": ("robot", {"reason": "carry loss suspected"}, {}, False),
    "both at once: the robot goes first": ("robot", {}, {"decision": LR.SAFE_STOP, "state": "UNKNOWN"}, True),
    "both at once, and the camera is named": ("robot", {}, {"decision": LR.SAFE_STOP, "state": "UNKNOWN", "channel": "camera"}, False),
    "both at once, the robot's record names the camera": ("robot", {"reason": CAMERA}, {"decision": LR.SAFE_STOP, "state": "UNKNOWN"}, False),
    "the last look did not ask for a stop": ("camera", {}, {"decision": LR.CONTINUE}, False),
    "another state than the monitor's": ("camera", {"state": "UNKNOWN"}, {}, False),
    "the pause gave up, and the camera is named": ("camera", {"reason": P.REASON[P.TIME_LIMIT] + ": 60 s"}, {}, False),
    "a reason that nobody knows": ("camera", {"reason": "because"}, {}, False),
    "no reason": ("camera", {"reason": None}, {}, False),
    "the robot's signal, and the tour names none": ("robot", {}, {"robot_stop": None}, False),
    "the robot stopped, the tour says it did not": ("camera", {}, {"how": "PLAN_END"}, False),
}


@pytest.mark.parametrize("what", sorted(CASES))
def test_both_judges_look_who_stopped_the_robot(whole, stopped, monkeypatch, tmp_path, what):  # noqa: F811
    it, _ = whole
    which, robots, tours, fits = CASES[what]
    row, r = (json.loads(json.dumps(x)) for x in stopped[which])
    rec = RT.robot_record(it.out, r)
    rec["safe_stop"].update(robots)
    rt = r["runtime"]
    rt["points"][-1].update({k: v for k, v in tours.items() if k in ("decision", "state")})
    rt["end"].update({k: v for k, v in tours.items() if k in ("channel", "how")})
    rt.update({k: v for k, v in tours.items() if k == "robot_stop"})
    folder = tmp_path / "run_tours" / row["tid"]                              # the same tour with this one change
    folder.mkdir(parents=True)
    plan = (RT.beside(it.out, "tours") / row["tid"] / RT.PLAN).read_bytes()
    files = {RT.RECORD: json.dumps(rec).encode(), RT.PLAN: plan}
    for n, b in files.items():
        (folder / n).write_bytes(b)
    r["robot"] = {"files": {n: RT.sha(b) for n, b in files.items()}}
    first, second = RC.look(row, r, tmp_path / "run", False)[0], RR.look(row, r, tmp_path / "run")["fits"]
    assert (first == []) is fits and second is fits, (first, second)


@pytest.mark.parametrize("gone", ["reason", "everything"])
def test_a_stop_without_a_word_is_not_accepted(run, gone):  # noqa: F811
    """"No record" of who it was: the run is INVALID for both, with a sentence."""
    change(run, "S7-CF1-1", lambda rec: rec["safe_stop"].pop("reason") if gone == "reason" else rec.update(safe_stop={}))
    c = run.judge()
    assert c["status"] == "INVALID" and any(x.startswith("S7-CF1-1") for x in c["verdict"]["problems"]) and "S7-CF1-1" in c["rescore"]["refused"]


def test_a_stop_of_the_robot_cannot_count_as_a_catch_of_the_camera(run):  # noqa: F811
    """The fault that the reader found: the drop check stops the tour, and the cameras get the credit."""
    assert run.judge()["verdict"]["tours"]["S7-CF1-1"]["class"].startswith("caught")
    change(run, "S7-CF1-1", lambda rec: rec["safe_stop"].update(reason=DROP))
    c = run.judge()
    assert c["status"] == "INVALID" and any("by the robot's own record it was the robot" in x for x in c["verdict"]["problems"]) and c["verdict"]["tours"]["S7-CF1-1"]["class"] == "missed"


# ---- the runner
class Says(SE.PausingExecutor):
    """An executor that hands the robot another reason than the tour's."""
    word: str | None = DROP

    def stopped_by(self, rt):
        return {**SE.PausingExecutor.stopped_by(rt), "stop_reason": self.word}


@pytest.mark.parametrize("word, words", [(DROP, "by the robot's own record it was the robot"), ("because", "for a reason that nobody knows: because"), (None, "for a reason that nobody knows: None")])
def test_the_runner_makes_such_a_tour_void_at_once(tmp_path, planner, word, words):  # noqa: F811
    it = Run(tmp_path, planner)
    ex = Says(planner, processes=False)
    ex.word = word
    stop_after(it, ex, 5)
    r = it.record("S7-CF1-1")
    assert r["void"] and words in r["void_reason"] and r["runtime"] is None and [x["tid"] for x in it.lines("record")][-1] == "S7-CF1-1"
    assert not any(it.record(f"S7-C0{n}")["void"] for n in (1, 2, 3, 4))


def test_a_stop_at_the_first_look_is_the_cameras_also_when_a_plan_was_ready(tmp_path, planner):  # noqa: F811
    """The robot then only knows that the pause gave no plan."""
    it = Run(tmp_path, planner)
    stop_after(it, here(planner, monitor=F.always_stop), 1)
    r = it.record("S7-C01")
    assert r["runtime"]["plan"]["action"] == "PLAN" and RT.robot_record(it.out, r)["safe_stop"]["reason"] == P.REASON[P.NO_PLAN]
    c = it.judge()
    assert c["differences"] == [] and c["verdict"]["tours"]["S7-C01"]["first_channel"] == "camera" and c["verdict"]["tours"]["S7-C01"]["class"] == "not_completed"


def test_no_path_stands_in_the_reason_of_a_void_tour(tmp_path, planner):  # noqa: F811
    """The records are published, too."""
    it = Run(tmp_path, planner)
    stop_after(it, SE.PausingExecutor(planner, processes=True, reaches_for={"S7-C01": ["standin_executor:opens", str(tmp_path), "run_plans", "S7-C01.plan.json"]}), 1)
    assert "REFUSED read S7-C01.plan.json" in it.record("S7-C01")["void_reason"] and str(tmp_path) not in json.dumps(it.record("S7-C01"))
