"""G5's whole path with stand-ins: hidden scramble, pause, reading, new plan, continuation, record, both judges; and one bad case at least for every duty of G5's runner (D63 REPAIRS_2027-01-01.md section 4; the table of
duties and tests: INTEGRATION_2027-01-01.md). Worker, reader and planner run in processes of their own. No MuJoCo, no physics, no picture of a cube, **not G4's planner and not its compiler** (``standin_robot.py``).
Nothing here says anything about how G5 will do."""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

import fake_frames as FF
import fake_loop_executor as F
import loop_combined as LC
import loop_runner as R
import loop_trials as LT
import registered_aid as RA
import offline_list as OL
import pushed as P2
import robot_check as RC
import robot_tour as RT
import sealed
import standin_executor as SE
import standin_robot as SR
import tour_worker as TW
import witness as W
from camera_planner import PlanFromReading
from rubiknetic.g5_scoring import attempts as A
from rubiknetic.g5_scoring import runio as IO
from test_d59_revision4 import seal

P, S = SR.P, SR.S
CODE = {"made": "up"}
TOY = {"S7-C01", "S7-C02"}


@pytest.fixture(scope="module")
def planner():
    return PlanFromReading(SR.Planner())


class Run:
    """An S7 list (4 clean tours, 8 with a fault) with the plans of its hidden parts."""

    def __init__(self, tmp: Path, planner, stage="S7"):
        self.tmp, self.planner, self.out, self.reg = tmp, planner, tmp / "run", tmp / "registry.jsonl"
        self.doc = LT.build(stage, OL.MADE_UP, OL.written_sequences(len(LT.rows(stage))))
        firsts = SE.plans(tmp / "plans", self.doc["trials"])
        for t in self.doc["trials"]:
            t["first_plan"] = firsts[t["tid"]]
        A.declare_attempt(self.reg, LT.sha256(self.doc), "smoke", stage, self.out, "t")

    @classmethod
    def again(cls, tmp: Path):
        """The same run for another process."""
        new = object.__new__(cls)
        new.tmp, new.out, new.reg = tmp, tmp / "run", tmp / "registry.jsonl"
        new.doc = LT.build("S7", OL.MADE_UP, OL.written_sequences(12))
        for t in new.doc["trials"]:
            name = f"{t['tid']}.plan.json"
            t["first_plan"] = {"file": name, "sha256": RT.sha((tmp / "plans" / name).read_bytes())}
        return new

    def go(self, ex, **kw):
        return R.execute(self.out, self.doc, ex, self.reg, **{"commit": "c", "tree": lambda: [], "memory": lambda: 64.0, "code": CODE, "plans": self.tmp / "plans", **kw})

    def judge(self, isolation=None):
        return LC.combined(self.out, self.doc, self.reg, isolation=isolation, code=CODE, planner=self.planner, reader=FF.FakeReader())

    def record(self, tid):
        return json.loads(next(self.out.glob(f"*/{tid}.json")).read_bytes())

    def lines(self, kind=None):
        rows = [json.loads(x) for x in W.path_of(self.reg).read_text().splitlines()]
        return [x for x in rows if kind in (None, x["kind"])]

    def kept(self):
        return sorted(RT.folders(self.out))


def here(planner, **kw):
    return SE.PausingExecutor(planner, **{"processes": False, **kw})


def stop_after(run, ex, n):
    """Only the first ``n`` tours."""
    with pytest.raises(R.Interrupted, match="stopped for a test"):
        run.go(ex, stop_after=n)


class Mixed(SE.PausingExecutor):
    """Two clean tours with G4's own text on the toy, the others with the quick robot; every one in its own process."""

    def run_tour(self, t, hidden):
        self.world = "Toy" if t["tid"] in TOY else "Quick"
        return super().run_tour(t, hidden)


# ------------------------------------------------------------------------------------------------------------------------ the good case
@pytest.fixture(scope="module")
def whole(tmp_path_factory, planner):
    run = Run(tmp_path_factory.mktemp("whole"), planner)
    ex = Mixed(planner)
    assert run.go(ex) == 12
    return run, ex


def test_the_whole_path(whole):
    run, ex = whole
    c = run.judge()
    v = c["verdict"]
    assert c["status"] == "REPORTED" and c["differences"] == [] and v["problems"] == [] and v["evidence"] == "none: not registered data", (c["differences"], v["problems"])
    assert {i: r["class"] for i, r in v["tours"].items() if r["cell"] == "clean"} == {f"S7-C0{n}": "completed" for n in (1, 2, 3, 4)}
    assert all(r["class"].startswith("caught") for r in v["tours"].values() if r["cell"] == "fault") and v["counts"]["no_robot"] == [] and v["counts"]["angles"] == []
    for t in run.doc["trials"]:
        rec = RT.robot_record(run.out, run.record(t["tid"]))
        flown = [x["face"] for x in rec["turn_logs"].values()]
        assert flown[:3] == t["hidden"].split() and rec["program"] == RC.program()
    assert run.kept() == [] and S.ENABLED is False


def test_the_toy_flew_g4s_own_text_and_solved_the_cube(whole):
    run, _ = whole
    for tid in sorted(TOY):
        rec = RT.robot_record(run.out, run.record(tid))
        assert rec["safe_stop"] is None and rec["pauses"][0]["outcome"] == P.PLAN and "HOLD_end" in rec["phases"] and rec["state_matches_expected"]
        assert {"trace.npz", "signals.npz"} <= set(run.record(tid)["robot"]["files"])


def test_an_angle_was_flown_in_the_whole_path(whole):
    """Otherwise the check of the angles would have nothing to look at."""
    run, _ = whole
    assert sum(len(RT.robot_record(run.out, run.record(t["tid"]))["aim"]["angles_deg"]) for t in run.doc["trials"]) > 5


def test_the_question_of_a_pause_tells_no_turn_and_no_time(whole):
    _, ex = whole
    assert all(set(x) == {"ask", "ticket", "seconds", "scene"} and set(x["scene"]) == {"state"} for x in ex.questions)


# ------------------------------------------------------------------------------------------------------------------------ the judges and the angles
def change(run, tid, what, *, pause_hash=True):
    """Somebody changes the robot's record and everything beside the run that names its hash: file, tour record, ledger, witness. Gives the new run folder."""
    f = RT.beside(run.out, "tours") / tid / RT.RECORD
    rec = json.loads(f.read_bytes())
    what(rec)
    for e in rec["pauses"] if pause_hash else []:
        if "plan" in e:
            e["plan_sha256"] = RT.sha(RT.canonical(e["plan"]))
    f.write_bytes(json.dumps(rec).encode())
    seal(run.out, tid, lambda d: d["robot"]["files"].update({RT.RECORD: RT.sha(f.read_bytes())}), run.reg)


@pytest.fixture
def run(whole, tmp_path):
    """The finished run, to be damaged; put back afterwards (the registry names the folder, so a copy elsewhere is another run)."""
    it, _ = whole
    shutil.copytree(it.tmp, tmp_path / "as_it_was")
    yield it
    shutil.rmtree(it.tmp)
    shutil.copytree(tmp_path / "as_it_was", it.tmp)


def first_angle(rec):
    return next(iter(rec["aim"]["angles_deg"].values()))


def with_angles(run, cell, but=()):
    return next(t["tid"] for t in run.doc["trials"] if t["cell"] == cell and t["tid"] not in but and RT.robot_record(run.out, run.record(t["tid"]))["aim"]["angles_deg"])


def test_the_last_stage_with_a_replaced_tour_and_what_one_wrong_angle_costs_there(tmp_path, planner):
    """S8b: 12 clean tours, 24 with a fault, one fault that was not injected and its replacement with a hidden part of its own."""
    run = Run(tmp_path, planner, "S8b")
    assert run.go(here(planner, not_injected={"S8b-CF2-1"})) == 37
    iso = {"commit": "c", "tests": {k: True for k in LC.V.ISOLATION_TESTS}}
    c = run.judge(iso)
    assert c["status"] == "LINES_PASS_NOT_A_RESULT" and c["differences"] == [] and c["verdict"]["tours"]["S8b-CF2-1R"]["class"].startswith("caught"), (c["verdict"]["problems"], c["differences"])
    change(run, with_angles(run, "clean"), WRONG["an angle"])
    c = run.judge(iso)
    assert c["differences"] == [] and c["verdict"]["counts"]["completed"] == 11 and c["verdict"]["lines"]["H8"] == "PASS"                # as any other clean tour that is not completed
    change(run, "S8b-CF2-1", lambda rec: rec["aim"].update(note="x"))
    c = run.judge(iso)
    assert c["verdict"]["tours"]["S8b-CF2-1"]["class"] == "not_injected" and c["verdict"]["lines"]["H4"] == "PASS"                       # its fault never happened: it proves nothing either way
    change(run, with_angles(run, "fault", but=["S8b-CF2-1"]), WRONG["an angle"])
    c = run.judge(iso)
    assert c["status"] == "FAIL" and c["differences"] == [] and [k for k, x in c["verdict"]["lines"].items() if x == "FAIL"] == ["H4"]


def test_the_second_judge_shares_no_program_with_the_first():
    import ast

    import rescore_robot as RR
    src = Path(RR.__file__).read_text(encoding="utf-8")
    names = {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
    assert names == {"__future__", "hashlib", "importlib.util", "json", "functools", "pathlib"} and src.count("spec_from_file_location") == 1 and '"D28_g4_planner/aim.py"' in src


WRONG = {
    "an angle": lambda rec: first_angle(rec).__setitem__(0, first_angle(rec)[0] + 0.01),
    "an angle left out": lambda rec: rec["aim"]["angles_deg"].popitem(),
    "no angles at all": lambda rec: rec["aim"].update(angles_deg={}),
    "another angle table": lambda rec: rec["online_rules"].update(aim="0" * 64),
}


@pytest.mark.parametrize("cell, good, bad", [("clean", "completed", "not_completed"), ("fault", "caught", "missed")])
@pytest.mark.parametrize("what", sorted(WRONG))
def test_a_tour_without_a_passed_check_of_its_angles_is_not_judged_good(run, what, cell, good, bad):
    tid = with_angles(run, cell)
    assert run.judge()["verdict"]["tours"][tid]["class"].startswith(good)
    change(run, tid, WRONG[what])
    c = run.judge()
    assert c["verdict"]["tours"][tid]["class"] == c["rescore"]["tours"][tid]["class"] == bad and c["differences"] == [], c["differences"]
    assert any(x.startswith(tid) for x in c["verdict"]["counts"]["angles"])


def test_a_half_turn_that_was_known_too_late_is_not_judged_good(run):
    """The record shows the right angles for the whole list, but the receive was flown before the pause that brought its half turn. The pause is moved in between, all hashes are right."""
    for t in run.doc["trials"]:
        rec = RT.robot_record(run.out, run.record(t["tid"]))
        if rec["pauses"][0]["outcome"] != P.PLAN:
            continue
        ops = rec["pauses"][0]["plan"]["ops"]
        i = next((i for i in range(1, len(ops)) if ops[i - 1]["op"] == "a_receive" and ops[i]["op"] == "turn" and ops[i]["move"].endswith("2")), None)
        if i is not None:
            break

    def later(rec):
        e = rec["pauses"][0]
        plan, at, n = e["plan"], e["op"], len(json.loads((RT.beside(run.out, "tours") / t["tid"] / RT.PLAN).read_bytes())["ops"])
        one = {**plan, "ops": [*plan["ops"][:i], {"op": "pause"}], "steps": plan["steps"][:i]}
        two = {**plan, "ops": plan["ops"][i:], "steps": plan["steps"][i:]}
        import aim_gaps as AG
        whole = [*json.loads((RT.beside(run.out, "tours") / t["tid"] / RT.PLAN).read_bytes())["ops"][:n - 1]]
        rec["pauses"] = [{**e, "plan": one, "angle_table": AG.gaps([*whole, *one["ops"]])}, {**e, "n": 2, "op": at + i, "plan": two, "angle_table": AG.gaps([*whole, *plan["ops"]])}]
    change(run, t["tid"], later)
    row = next(x for x in run.doc["trials"] if x["tid"] == t["tid"])
    said = RC.look(row, run.record(t["tid"]), run.out, False)[1]
    assert any("was flown before pause 1 with no angle" in x for x in said), said
    import rescore_robot as RR
    assert RR.look(row, run.record(t["tid"]), run.out)["angles"] is False


def test_a_registered_tour_without_the_robots_record_is_never_good():
    import rescore_robot as RR
    r = {"tid": "x", "robot": None}
    assert RC.look({"seed": 1}, r, Path("/x"), True) == ([], [RC.NONE]) and RC.look({"seed": None}, r, Path("/x"), False) == ([], [])
    assert RR.look({"seed": 1}, r, Path("/x"))["angles"] is False


CONTRADICTS = {
    "a plan changed together with its hash": (lambda rec: rec["pauses"][0]["plan"]["ops"][0]["plan"].update(ok="changed"), "not the one that was witnessed before the tour went on"),
    "no entry of the pause": (lambda rec: rec.update(pauses=[]), "the witness knows a pause 1"),
    "another turn flown": (lambda rec: list(rec["turn_logs"].values())[-1].update(face="D2"), "the robot flew"),
    "another program": (lambda rec: rec["program"].update(sha256="0" * 64), "names another program"),
    "the solver's turns are others": (lambda rec: rec["pauses"][0]["solver"].update(solution="U D"), "are not those that the solver gave"),
    "another reading": (lambda rec: rec["pauses"][0].update(reading_sha256="0" * 64), "not the one that was witnessed"),
    "the robot stopped, the tour says it did not": (lambda rec: rec.update(safe_stop={"op": rec["ops_completed"], "reason": "x"}), "but the robot stopped"),
}


@pytest.mark.parametrize("what", sorted(CONTRADICTS))
def test_a_robots_record_that_contradicts_the_witness_or_the_tour_makes_the_run_invalid(run, what):
    spoil, words = CONTRADICTS[what]
    change(run, "S7-C03", spoil)
    c = run.judge()
    assert c["status"] == "INVALID" and any("S7-C03" in x and words in x for x in c["verdict"]["problems"]), c["verdict"]["problems"]


OTHERS = {
    "another reading was logged": lambda t, r, other: r["runtime"]["readings"].__setitem__(0, other["runtime"]["readings"][0]),
    "another planning result": lambda t, r, other: r["runtime"].update(plan=other["runtime"]["plan"]),
    "other steps": lambda t, r, other: r["runtime"]["plan"]["plan"]["steps"].reverse(),
    "one turn fewer commanded": lambda t, r, other: r["runtime"]["commanded"].pop(),
    "another hidden part in the list": lambda t, r, other: t.update(hidden=" ".join(other["audit"]["hidden"])),
    "another plan file in the list": lambda t, r, other: t["first_plan"].update(sha256="0" * 64),
}


@pytest.mark.parametrize("what", sorted(OTHERS))
def test_both_judges_compare_the_robots_record_with_the_tours_own(whole, what):
    run, _ = whole
    copied = lambda x: json.loads(json.dumps(x))  # noqa: E731
    import rescore_robot as RR
    t, r, other = copied(next(t for t in run.doc["trials"] if t["tid"] == "S7-C03")), run.record("S7-C03"), run.record("S7-C04")
    assert RC.look(t, r, run.out, True) == ([], []) and RR.look(t, r, run.out) == {"fits": True, "angles": True}
    OTHERS[what](t, r, other)
    assert RC.look(t, r, run.out, True)[0] != [] and RR.look(t, r, run.out)["fits"] is False


def test_a_file_of_the_robot_that_is_not_the_named_one_makes_the_run_invalid(run):
    f = RT.beside(run.out, "tours") / "S7-C04" / RT.RECORD
    f.write_bytes(f.read_bytes() + b" ")
    c = run.judge()
    assert c["status"] == "INVALID" and "is not the file that the record names" in c["verdict"]["problems"][0]


def test_the_plan_of_the_hidden_part_is_the_one_of_the_list(run, planner, tmp_path):
    """In the folder of the run, and already before the first start."""
    f = RT.beside(run.out, "plans") / "S7-C02.plan.json"
    f.write_bytes(f.read_bytes() + b" ")
    assert run.judge()["verdict"]["problems"] == [f"{R.PLAN_OF} S7-C02.plan.json is not the registered file"]
    new = Run(tmp_path / "new", planner)
    (new.tmp / "plans/S7-C02.plan.json").write_bytes(b"{}")
    with pytest.raises(R.Refusal, match="the plan of a hidden part S7-C02.plan.json is not the registered file"):
        new.go(here(planner))
    assert not new.out.exists()


def test_an_unknown_reading_gives_no_plan_and_the_robot_stops(tmp_path, planner):
    run = Run(tmp_path, planner)
    stop_after(run, here(planner, eyes=F.FakeEyes(unknown_at={("S7-C01", 0)})), 1)
    rec = RT.robot_record(run.out, run.record("S7-C01"))
    assert [e["outcome"] for e in rec["pauses"]] == [P.PLAN, P.NO_PLAN] and rec["safe_stop"]["state"] == "KNOWN"                                    # the first view, the carry, the second view
    assert [x["plan_sha256"] is None for x in run.lines("pause")] == [False, True]
    c = run.judge()
    assert c["differences"] == [] and c["verdict"]["tours"]["S7-C01"]["class"] == "not_completed" and c["verdict"]["counts"]["angles"] == [] and c["status"] == "INCOMPLETE", c


@pytest.mark.parametrize("world", ["Quick", "Toy"])
def test_a_second_view_gives_two_pauses_and_one_plan(tmp_path, planner, world):
    """The first view is not enough: the whole cube is carried, the tour pauses again, and the plan begins in the grasp that arm A holds then."""
    run = Run(tmp_path, planner)
    stop_after(run, here(planner, world=world, eyes=F.FakeEyes(two_views={"S7-C01"})), 1)
    rec = RT.robot_record(run.out, run.record("S7-C01"))
    a, b = rec["pauses"]
    assert [a["outcome"], b["outcome"]] == [P.PLAN, P.PLAN] and [s["kind"] for s in a["plan"]["steps"]] == ["reorient"] and a["reading_sha256"] != b["reading_sha256"] and rec["safe_stop"] is None
    assert [x["number"] for x in run.lines("pause")] == [1, 2]
    c = run.judge()
    assert c["differences"] == [] and c["verdict"]["tours"]["S7-C01"]["class"] == "completed" and c["verdict"]["counts"]["angles"] == [], (c["differences"], c["verdict"]["counts"]["angles"])


# ------------------------------------------------------------------------------------------------------------------------ duties 1 to 7: a tour that breaks
PARTS = {"broken.json", "record_so_far.json", "trace_so_far.npz", "signals_so_far.npz"}


def after_the_pause(run, tid="S7-C01"):
    """The third operation that comes out of the pause."""
    return len(SR.route(next(t["hidden"] for t in run.doc["trials"] if t["tid"] == tid).split(), home=True)) + 2


def test_a_tour_that_breaks_leaves_its_parts_a_void_record_and_a_line_and_the_run_goes_on(tmp_path, planner):
    """Duties 1 to 4 and 7."""
    run = Run(tmp_path, planner)
    n = after_the_pause(run)
    ex = SE.PausingExecutor(planner, trouble={"S7-C01": [n, "error"]})
    stop_after(run, ex, 2)
    r = run.record("S7-C01")
    assert r["void"] and "ValueError: made up" in r["void_reason"] and r["robot"] is None and r["runtime"] is None
    assert r["kept"]["folder"] == "S7-C01_1" and set(r["kept"]["files"]) == PARTS and r["kept"]["not_saved"] == {} and len(json.dumps(r["kept"])) < 1000          # the small dictionary, not the record
    d = RT.beside(run.out, "kept") / "S7-C01_1"
    so_far = json.loads((d / "record_so_far.json").read_bytes())
    assert so_far["pauses"][0]["outcome"] == P.PLAN and so_far["ops_completed"] == n and {f.name: RT.sha(f.read_bytes()) for f in d.iterdir()} == r["kept"]["files"]
    line = next(x for x in run.lines("record") if x["tid"] == "S7-C01")
    assert line["kept"] == r["kept"] and str(tmp_path) not in json.dumps([r, run.lines()])                          # no path of anybody's machine
    run.go(here(planner))                                                                                          # the resume finds no foreign file, and the tour is not repeated
    assert [x["tid"] for x in run.lines("begin")].count("S7-C01") == 1 and run.record("S7-C01") == r
    v = run.judge()["verdict"]
    assert v["tours"]["S7-C01"]["class"] == "void" and v["lines"]["void"] == "FAIL" and v["counts"]["completed"] == 3 and v["counts"]["kept_of_broken_tours"] == {"S7-C01": r["kept"]}


def test_a_folder_inside_the_run_is_refused(tmp_path):
    """Duty 2."""
    job = {"world": "standin_robot:Quick", "tid": "x", "run": str(tmp_path / "run"), "kept": str(tmp_path / "run/kept"), "plan_path": "none"}
    with pytest.raises(ValueError, match="must not lie in the run folder"):
        TW.fly(job, None, None)


@pytest.fixture(scope="module")
def damaged(tmp_path_factory, planner):
    run = Run(tmp_path_factory.mktemp("damaged"), planner)
    stop_after(run, here(planner, trouble={"S7-C01": [after_the_pause(run), "error"]}), 1)
    return run


DAMAGE = {"a file changed": (lambda d: (d / "S7-C01_1/broken.json").write_bytes(b"{}"), "are not those that the witness names"),
          "a file gone": (lambda d: (d / "S7-C01_1/record_so_far.json").unlink(), "are not those that the witness names"),
          "the folder gone": (lambda d: shutil.rmtree(d / "S7-C01_1"), "it is gone"),
          "a folder that nobody named": (lambda d: shutil.copytree(d / "S7-C01_1", d / "S7-C01_2"), "no witness line names")}


@pytest.mark.parametrize("what", sorted(DAMAGE))
def test_what_was_kept_is_compared_before_every_start_and_every_verdict(damaged, planner, tmp_path, what):
    """Duty 4."""
    d = RT.beside(damaged.out, "kept")
    shutil.copytree(d, tmp_path / "kept")
    do, words = DAMAGE[what]
    try:
        do(d)
        starts = (damaged.out / IO.STARTS).read_bytes()
        with pytest.raises(R.Refusal, match=words):
            damaged.go(here(planner))
        assert (damaged.out / IO.STARTS).read_bytes() == starts
        v = damaged.judge()["verdict"]
        assert v["status"] == "INVALID" and any(words in x for x in v["problems"]), v["problems"]
    finally:
        shutil.rmtree(d)
        shutil.copytree(tmp_path / "kept", d)


@pytest.mark.parametrize("what, name", [("memory", "MemoryError"), ("disk", "OSError")])
def test_no_memory_or_no_disk_is_an_interruption_and_what_was_kept_stands_in_its_line(tmp_path, planner, what, name):
    """Duty 5."""
    run = Run(tmp_path, planner)
    for n in (1, 2):
        with pytest.raises(R.Interrupted, match=name):
            run.go(SE.PausingExecutor(planner, trouble={"S7-C01": [2, what]}))
        line = run.lines("stopped")[-1]
        assert line["kept"]["folder"] == f"S7-C01_{n}" and "broken.json" in line["kept"]["files"] and name in line["reason"] and not (run.out / "clean/S7-C01.json").exists()
    stop_after(run, here(planner), 1)
    v = run.judge()["verdict"]
    assert v["tours"]["S7-C01"]["class"] == "completed" and v["witness"]["kept"] == ["S7-C01_1", "S7-C01_2"] and v["witness"]["restarted"] == {"S7-C01": 3}
    assert len(list((RT.beside(run.out, "tours") / "_interrupted").iterdir())) == 2


def test_parts_that_could_not_be_saved_are_named_and_stop_the_run(tmp_path, planner):
    """Duty 6."""
    run = Run(tmp_path, planner)
    with pytest.raises(R.Interrupted, match="not everything of this broken tour could be saved"):
        run.go(SE.PausingExecutor(planner, trouble={"S7-C01": [2, "full"]}))
    r = run.record("S7-C01")
    assert r["void"] and "ValueError: first" in r["void_reason"] and "No space left" in r["kept"]["not_saved"]["broken.json"] and r["kept"]["files"] == {}
    assert run.judge()["verdict"]["witness"]["parts_not_saved"] == {"S7-C01_1": r["kept"]["not_saved"]}


# ------------------------------------------------------------------------------------------------------------------------ duty 8: signals
def when_it_flies(run, do):
    """In a thread: waits until the worker says that it is flying, then ``do(pid of the worker)``."""
    def wait():
        f = run.out.with_name("flying")
        for _ in range(600):
            if f.exists():
                pid = int(f.read_text())
                f.unlink()
                do(pid)
                return
            time.sleep(0.05)
    x = threading.Thread(target=wait)
    x.start()
    return x


def gone(pid):
    try:
        return "State:\tZ" in Path(f"/proc/{pid}/status").read_text()
    except OSError:
        return True


def test_ctrl_c_ends_the_worker_gently_and_waits_for_its_slow_parts(tmp_path, planner):
    """The four parts take about 8 seconds here; G4's runner kills after 5. Then the same command goes on."""
    run, pids = Run(tmp_path, planner), []
    x = when_it_flies(run, lambda pid: (pids.append(pid), signal.pthread_kill(threading.main_thread().ident, signal.SIGINT)))
    t = time.monotonic()
    with pytest.raises(KeyboardInterrupt):
        run.go(SE.PausingExecutor(planner, trouble={"S7-C01": [after_the_pause(run), "slow"]}))
    x.join()
    line = run.lines("stopped")[-1]
    assert line["reason"] == "KeyboardInterrupt" and set(line["kept"]["files"]) == PARTS and line["kept"]["not_saved"] == {} and not line["late"], line
    assert gone(pids[0]) and time.monotonic() - t > 6 and RT.WAIT_BEFORE_KILL_S >= 30
    stop_after(run, here(planner), 1)
    assert run.judge()["verdict"]["tours"]["S7-C01"]["class"] == "completed"


def test_a_worker_that_somebody_ends_is_an_interruption_and_its_folder_is_named(tmp_path, planner):
    """Nobody gets ``kept`` then; the runner looks for the folder itself."""
    run = Run(tmp_path, planner)
    x = when_it_flies(run, lambda pid: os.kill(pid, signal.SIGTERM))
    with pytest.raises(R.Interrupted, match="ended with code -15 and no word"):
        run.go(SE.PausingExecutor(planner, trouble={"S7-C01": [after_the_pause(run), "long"]}))
    x.join()
    line = run.lines("stopped")[-1]
    assert line["kept"]["folder"] == "S7-C01_1" and set(line["kept"]["files"]) == PARTS and not line["late"] and not (run.out / "clean/S7-C01.json").exists()


RUNNER = """
import sys; sys.modules["mujoco"] = None
sys.path[:0] = {paths!r}
from pathlib import Path
import test_integration_g5 as T
run = T.Run.again(Path({tmp!r}))
run.go(T.SE.PausingExecutor(T.PlanFromReading(T.SR.Planner()), trouble={{"S7-C01": [T.after_the_pause(run), "long"]}}))
"""


def test_if_the_runner_dies_no_worker_flies_on_and_the_next_start_names_the_folder(tmp_path, planner):
    run = Run(tmp_path, planner)
    x = subprocess.Popen([sys.executable, "-B", "-c", RUNNER.format(paths=sys.path, tmp=str(tmp_path))], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    pids = []
    when_it_flies(run, lambda pid: (pids.append(pid), x.kill())).join()
    x.wait(60)
    for _ in range(200):
        if gone(pids[0]) and run.kept():
            break
        time.sleep(0.05)
    assert gone(pids[0]) and run.kept() == ["S7-C01_1"] and run.lines("stopped") == []
    v = run.judge()["verdict"]
    assert v["problems"] == ["S7-C01: frames without a record"] and v["witness"]["kept_without_a_line"] == ["S7-C01_1"], v["problems"]       # as for every tour that is cut off: no result before the next start
    stop_after(run, here(planner), 1)
    (line,) = run.lines("stopped")
    assert line["late"] and line["kept"] == RT.found(RT.beside(run.out, "kept") / "S7-C01_1") and set(line["kept"]["files"]) == PARTS
    assert run.judge()["verdict"]["witness"]["kept_without_a_line"] == []


def test_the_worker_has_no_handler_of_its_own_for_sigterm():
    text = (TW.HERE / "tour_worker.py").read_text(encoding="utf-8").split('"""', 2)[2]
    assert "signal.signal(" not in text and "sigaction" not in text


# ------------------------------------------------------------------------------------------------------------------------ duty 9: the hidden turns
REACHES = {"the plan of the hidden part": ("opens", "run_plans", "S7-C01.plan.json"), "the robot's record of this tour": ("opens", "run_tours", "S7-C01", "plan.json"), "the trial list": ("opens", "run", IO.MANIFEST),
           "the frames with the true states beside them": ("opens", "run_frames", "S7-C01.frames"), "a broken try of the same tour": ("opens", "run_kept", "S7-C01_1", "record_so_far.json"),
           "the same, and says nothing": ("swallows", "run_kept", "S7-C01_1", "record_so_far.json"), "the names of the broken tries": ("lists", "run_kept"), "any other file": ("opens", "registry.jsonl")}


@pytest.mark.parametrize("what", sorted(REACHES))
def test_reader_and_planner_cannot_open_the_hidden_turns(tmp_path, planner, what):
    """The tour was broken off once, so the folder with its first part exists, and is flown again. If the reader reaches for it, nothing it says is believed and the tour is void."""
    run = Run(tmp_path, planner)
    with pytest.raises(R.Interrupted):
        run.go(here(planner, trouble={"S7-C01": [after_the_pause(run), "memory"]}))
    assert (RT.beside(run.out, "kept") / "S7-C01_1/record_so_far.json").is_file()
    how, *path = REACHES[what]
    stop_after(run, SE.PausingExecutor(planner, reaches_for={"S7-C01": [f"standin_executor:{how}", str(tmp_path), *path]}), 1)
    r = run.record("S7-C01")
    assert r["void"] and r["void_reason"] == f"exception: Opened: REFUSED {'list' if how == 'lists' else 'read'} {path[-1]}"                                    # this refusal and no other; the path itself is nobody's business
    assert r["kept"]["folder"] == "S7-C01_2"                                                         # the robot's tour was ended, and what it had done is there


def test_the_guard_wins_over_what_is_allowed(tmp_path):
    """A hidden folder inside a folder from which programs are imported, and a hidden file that is named as a data file."""
    (tmp_path / "secret").mkdir()
    (tmp_path / "secret/turns.py").write_text("HIDDEN = 'U D'\n")
    (tmp_path / "ask.py").write_text("def ask(b):\n    import turns\n    return turns.HIDDEN.encode()\n")
    (tmp_path / "look.py").write_text("def ask(b):\n    return open(b.decode(), 'rb').read()\n")
    f = tmp_path / "secret/turns.py"
    assert sealed.call("ask:ask", b"", hidden=[], paths=[tmp_path, tmp_path / "secret"]) == b"U D"
    assert sealed.call("look:ask", str(f).encode(), hidden=[], paths=[tmp_path], files=[f]) == f.read_bytes()
    with pytest.raises(sealed.Opened):
        sealed.call("look:ask", str(f).encode(), hidden=[tmp_path / "secret"], paths=[tmp_path], files=[f])
    with pytest.raises(sealed.Opened):
        sealed.call("ask:ask", b"", hidden=[tmp_path / "secret"], paths=[tmp_path, tmp_path / "secret"], files=[tmp_path / "secret/turns.py"])


# ------------------------------------------------------------------------------------------------------------------------ duty 10, time limit, switched off
def test_every_tour_gets_a_new_pause(tmp_path, planner, monkeypatch):
    """Here all tours run in one process, where an old pause could be used again."""
    made, real = [], P.Pause
    monkeypatch.setattr(P, "Pause", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    run = Run(tmp_path, planner)
    stop_after(run, here(planner), 3)
    assert len(made) == 3 and all(len(p.log) == 1 for p in made) and not any(run.record(f"S7-C0{n}")["void"] for n in (1, 2, 3))


def place(tmp_path, announce=lambda *a: None, hidden="R U F"):
    (tmp_path / "x.json").write_bytes(SR.first_plan(hidden))
    return RT.Place("x", tmp_path / "run", tmp_path / "x.json", announce)


JOB = {"world": "standin_robot:Quick", "paths": [str(p) for p in SE.PATHS], "seed": 28163, "hold": "c1", "seconds": 60.0}


def test_a_place_serves_one_tour(tmp_path):
    p = place(tmp_path)
    RT.fly(p, JOB, lambda x: None)
    with pytest.raises(RuntimeError, match="every tour needs a new place"):
        RT.fly(p, JOB, lambda x: None)


def test_an_answer_that_comes_too_late_changes_nothing(tmp_path):
    said = []
    p = place(tmp_path, lambda *a: said.append(a))
    RT.fly(p, {**JOB, "seconds": 0.5}, lambda x: time.sleep(3))
    rec = json.loads((p.tour / RT.RECORD).read_bytes())
    assert rec["pauses"][0]["outcome"] == P.TIME_LIMIT and rec["safe_stop"]["state"] == "KNOWN" and said == [(1, None, None)] and RT.pause_problems("x", rec, [{"number": 1, "plan_sha256": None, "reading_sha256": None}]) == []


def test_the_real_robot_is_switched_off(tmp_path):
    """The world with MuJoCo is refused before anything of it is imported."""
    assert S.ENABLED is False
    with pytest.raises(RT.Broken, match="switched off") as e:
        RT.fly(place(tmp_path), {**JOB, "world": "real"}, lambda x: None)
    assert e.value.interruption is False and not (tmp_path / "run_kept").exists()


# ------------------------------------------------------------------------------------------------------------------------ the witness before the tour goes on
def test_the_robot_hears_of_its_plan_only_after_the_witness(tmp_path):
    """If the line cannot be written, the plan does not reach the robot: its record ends in front of the pause."""
    def no(*_a):
        raise R.Interrupted("the witness is not on the remote")
    p = place(tmp_path, no)
    with pytest.raises(R.Interrupted) as e:
        RT.fly(p, JOB, lambda x: {"plan": {"ops": []}, "reading": None})
    so_far = json.loads((p.kept / e.value.kept["folder"] / "record_so_far.json").read_bytes())
    assert "outcome" not in so_far["pauses"][0] and so_far["ops_completed"] == len(SR.route("R U F".split(), home=True))


@pytest.fixture
def world(tmp_path, planner, monkeypatch):
    return RA.World(tmp_path, planner, monkeypatch)


def test_registered_form_a_plan_is_on_the_remote_before_the_robot_goes_on(world, monkeypatch):
    assert world.run() == 12
    c = world.judge()
    assert c["status"] == "REPORTED" and c["differences"] == [] and c["rescore"]["form"] == [], c
    order = [(x["kind"], x.get("tid")) for x in map(json.loads, remote(world)) if x.get("tid") == "S7-C02"]
    assert order == [("begin", "S7-C02"), ("pause", "S7-C02"), ("record", "S7-C02")]
    got = P2.Remote(world.form["witness"], P2.store_of(world.reg)).read()
    at = {json.loads(x)["kind"]: n for n, (_, _, b) in enumerate(got["versions"]) for x in b.splitlines()[len(got["versions"][n - 1][2].splitlines()) if n else 0:] if json.loads(x).get("tid") == "S7-C02"}
    assert at["begin"] < at["pause"] < at["record"]
    import rescore_form as SF
    attempt = json.loads(remote(world)[0])["attempt_id"]
    assert P2.order(got["versions"], attempt) == [] and SF._witness(world.out, world.form["witness"]) == []
    cut = [v for n, v in enumerate(got["versions"]) if n != at["pause"]]                                            # the same lines, but the plan came onto the remote only together with the record
    assert P2.order(cut, attempt) == ["S7-C02: a plan that came out of a pause was not on the remote before its record was written"]
    monkeypatch.setattr(SF, "_versions", lambda where: [(int(when), b) for _, when, b in cut])
    assert SF._witness(world.out, world.form["witness"]) == ["S7-C02: a plan of its pauses was announced together with its record"]


def test_registered_form_the_remote_is_away_while_the_robot_waits(world, monkeypatch):
    """The tour is ended, what it had done is kept and named, and the next start flies it again. INCOMPLETE at the end, because the stand-in has played all of its frames before the robot flies: to the
    witness the tour had been seen to its end, and what such a tour counts is not decided (DESIGN_REVISION_6.md, section 3)."""
    real, n = P2.Remote.publish, [0]

    def publish(self, b):
        n[0] += 1
        if n[0] > 2:                                                     # start and begin of C01 are there; the pause is not
            raise P2.RemoteError("made up: no route")
        return real(self, b)
    monkeypatch.setattr(P2.Remote, "publish", publish)
    ex = world.executor(fly=RT.fly, processes=False)
    with pytest.raises(R.Interrupted, match="no route"):
        world.run(ex)
    (line,) = [json.loads(x) for x in W.path_of(world.reg).read_text().splitlines() if '"stopped"' in x]
    assert line["tid"] == "S7-C01" and line["kept"]["folder"] == "S7-C01_1" and set(line["kept"]["files"]) == PARTS and not line["late"]
    monkeypatch.setattr(P2.Remote, "publish", real)
    world.run()
    c = world.judge()
    (why,) = c["verdict"]["problems"]
    assert c["status"] == "INCOMPLETE" and "seen to the end" in why and c["differences"] == [] and c["verdict"]["witness"]["restarted"] == {"S7-C01": 2}, (why, c["differences"])
    assert c["verdict"]["tours"]["S7-C01"]["class"] == "completed"
    assert c["verdict"]["witness"]["kept"] == ["S7-C01_1"]


def remote(world) -> list[str]:
    got = P2.Remote(world.form["witness"], P2.store_of(world.reg)).read()
    return [] if got is None else got["bytes"].decode().splitlines()


def test_registered_form_a_changed_plan_is_refused_by_both_judges(world):
    """Plan, hash, record, ledger and the witness beside the run are changed alike. Only the remote tells."""
    world.run()
    f = RT.beside(world.out, "tours") / "S7-C03" / RT.RECORD
    rec = json.loads(f.read_bytes())
    rec["pauses"][0]["plan"]["ops"][0]["plan"]["ok"] = "changed"
    rec["pauses"][0]["plan_sha256"] = RT.sha(RT.canonical(rec["pauses"][0]["plan"]))
    f.write_bytes(json.dumps(rec).encode())
    w = W.path_of(world.reg)
    rows = [json.loads(x) for x in w.read_text().splitlines()]
    for x in rows:
        if x["kind"] == "pause" and x["tid"] == "S7-C03":
            x["plan_sha256"] = rec["pauses"][0]["plan_sha256"]
    w.write_text("".join(json.dumps(x) + "\n" for x in rows))
    seal(world.out, "S7-C03", lambda d: d["robot"]["files"].update({RT.RECORD: RT.sha(f.read_bytes())}), world.reg)
    c = world.judge()
    assert c["status"] == "INVALID" and any("S7-C03" in x for x in c["verdict"]["problems"]), c["verdict"]["problems"]
    import rescore_form as SF
    said = SF._witness(world.out, world.form["witness"])
    assert any("S7-C03" in x and "announced before the robot went on" in x for x in said), said


def test_registered_form_an_executor_without_a_robot_or_a_list_without_plans_cannot_start(world, planner):
    import test_d59_revision4 as T4
    with pytest.raises(R.Refusal, match="flies no robot's tour"):
        world.run(F.FakeLoopExecutor(planner, eyes=T4.BlockEyes(), readers=RA.Readers()))
    doc = {**world.doc, "trials": [{**t, "first_plan": None} for t in world.doc["trials"]]}
    assert "S7-C01: no plan of the hidden part" in LT.problems(doc)
