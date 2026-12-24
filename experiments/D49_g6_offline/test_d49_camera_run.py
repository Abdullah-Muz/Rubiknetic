"""The start of a camera solve in the runner, both checks, both scorers and the repeat run (draft v3.1 §3). MuJoCo blocked. Reader, planner, compiler and
the pausing tour are STAND-INS (g6_camera_standin.py): a picture is a line of text, the tour a replayed D10 record. Nothing here is evidence for G5 or G6."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import threading  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_standin as SI  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_rerun as RR  # noqa: E402
import g6_rescore as RS  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_interruptions import fixture_list  # noqa: E402,F401

HERE = Path(__file__).resolve().parent
KIND = "inverse_of_g4_draw"


def camera_doc(doc: dict) -> dict:
    d = json.loads(json.dumps(doc))
    d.update(start_source="camera", compile_summaries=[], skipped_draws=[])
    d["trials"] = [{**t, **dict.fromkeys(CS.AFTER_READING)} for t in d["trials"]]
    return d


class Camera(T.Case):
    def __init__(self, tmp, d, doc, src, monkeypatch):
        super().__init__(tmp, d, camera_doc(doc), src, monkeypatch)
        monkeypatch.setitem(CS.PLANNING_COUNTS, KIND, CS.PLANNING_COUNTS["random_moves"])       # the fixture's kind of draw
        self.book = {t["solution"]: json.loads((d / t["plan"]).read_text()) for t in doc["trials"]}
        self.side, self.ex = SI.StandInSide(self.book), {}

    def executor(self):
        return SI.StandInCameraExecutor(self.src, self.side, **self.ex)

    def run(self, **kw):
        doc, info = X.load_g6_trials(self.doc, base=self.d)
        return X.execute(self.out, doc, info, "c+smoke", T.ENV, "c", executor=kw.pop("executor", None) or self.executor(), code=T.CODE, log=lambda s: None,
                         in_process=True, check_git=False, mem_available=lambda: 10.0, find_workers=lambda o: [], job=self.job, attempt_registry=self.reg,
                         sleep=lambda s: self.t.__setitem__(0, self.t[0] + s), clock=lambda: self.t[0], **kw)

    def one(self, i=0):
        self.doc["trials"] = [self.doc["trials"][i]]
        return self.doc["trials"][0]["tid"]

    def start(self, tid, n=1):
        return CR.attempt_folder(self.out, ("G6fake", tid), n)


@pytest.fixture
def cam(tmp_path, fixture_list, monkeypatch):  # noqa: F811
    return Camera(tmp_path, *fixture_list, monkeypatch)


def lines(c):
    return GI.read_registry(c.reg)


def rewrite(path: Path, change):
    """The registry with other lines, chained again as somebody would who can write both files."""
    old = GI.read_registry(path)
    path.unlink(), GI.heads_path(path).unlink()
    for i, x in enumerate(change(old), 1):
        GI._append_registry(path, {**{k: v for k, v in x.items() if k != "prev_attempt_sha256"}, "seq": i})


# ---- a good run ---------------------------------------------------------------------------------------------------------------------------
def test_a_camera_list_runs_without_compiled_plans_and_both_scorers_agree(cam):
    assert cam.run() == 3
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED", (v["primary"]["integrity_problems"], v["comparison"]["disagreements"])
    assert T.passed(v) == ["g6f_28145", "g6f_28146"]                             # as the same tours do with compiled plans
    c = v["primary"]["camera_starts"]
    assert {x["reading"] for x in c["solves"].values()} == {"right"} and "3 right, 0 wrong" in c["statement"]
    assert not v["final"] and any("stand-in of G5" in u for u in v["unresolved"])           # never a result
    kinds = [x["kind"] for x in lines(cam) if x.get("tid") == "g6f_28145" and x.get("kind") in ("run_begun", *CR.KINDS, "run_record")]
    assert kinds == ["run_begun", "camera_reading", "camera_start", "run_record"]
    d = cam.start("g6f_28145")
    st, plan, reading = (json.loads((d / f).read_bytes()) for f in ("START.json", "plan.json", "reading.json"))
    assert plan["made_from"]["reading_sha256"] == st["reading_sha256"] == CR.sha((d / "reading.json").read_bytes()) and st["plan_sha256"] == CR.sha((d / "plan.json").read_bytes())
    assert "plan" not in reading and st["stand_in"] is True
    rec = json.loads((cam.out / "G6fake" / "g6f_28145.json").read_text())
    assert rec["spec"]["solution"] is None and rec["plan_sha256"] is None and rec["g6"]["solution"] == st["solution"]
    man = json.loads((cam.out / "MANIFEST.json").read_text())
    assert man["start_source"] == "camera" and not any(t["plan"] for t in man["trials"])


def test_two_views_make_one_reading(cam):
    tid, cam.side.views_needed = cam.one(), 2
    assert cam.run() == 1 and {f.name for f in cam.start(tid).glob("request_*")} == {"request_1.json", "request_2.json"}
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED" and T.passed(v) == [tid]
    assert len(json.loads((cam.start(tid) / "reading.json").read_bytes())["pictures"]) == 4


# ---- failures of the start ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("fault, reason", [("unknown", "start_not_read"), ("impossible", "start_reading_illegal"), ("no_solution", "no_solution"), ("no_plan", "no_plan"),
                                           ("other_solution", "solution_does_not_solve_reading"), ("not_compiled", "plan_not_compiled")])
def test_a_failed_start_is_a_failed_solve_with_its_reason(cam, fault, reason):
    tid, cam.side.fault = cam.one(), fault
    assert cam.run() == 1
    v = cam.verdict()
    p = v["primary"]["trials"][tid]
    b = next(iter(v["primary"]["aggregate"]["per_stage"].values()))
    assert v["combined_status"] == "REPORTED", (v["primary"]["integrity_problems"], v["comparison"]["disagreements"])
    assert (p["pass"], p["failure_ids"], p["reason_g6"]["rule"], p["reason_g6"]["sub_label"]) == (False, ["5.4 camera-start"], "M9", reason)
    assert (b["k_success"], b["n_started"]) == (0, 1) and v["crashes"]["of_our_own"] == 0
    if fault in ("unknown", "impossible"):                                       # nobody plans from a state that was not read
        assert not any(x[0] == "plan_from_reading" for x in cam.side.got) and not (cam.start(tid) / "plan_result.json").exists()
    rec = json.loads((cam.out / "G6fake" / f"{tid}.json").read_text())
    s = {"record": True, "ops": 0, "failed_ops": 0, "solved": False, "not_outside": False}
    assert rec["start_failed"] == reason and GO.RULE.decide([s])["failures"] == 1
    assert GO.length_class({"solution": None, "draw_rule": {"kind": "uniform_state"}}, rec) == "long"
    assert cam.run() == 0                                                        # complete: never begun again
    assert sum(x.get("kind") == "camera_reading" for x in lines(cam)) == 1


def test_a_wrong_reading_is_run_and_the_verdict_finds_the_cube_unsolved(cam):
    other = cam.doc["trials"][1]["scramble"]["cubie"]
    tid, cam.side.fault, cam.side.other = cam.one(), "wrong", other
    assert cam.run() == 1
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED", (v["primary"]["integrity_problems"], v["comparison"]["disagreements"])
    p, c = v["primary"]["trials"][tid], v["primary"]["camera_starts"]["solves"][tid]
    assert (c["outcome"], c["reading"], p["pass"], p["colour_solved"]) == ("RUN", "wrong", False, False)
    assert "5.4 final-state" in p["failure_ids"] and next(iter(v["primary"]["aggregate"]["per_stage"].values()))["n_started"] == 1


def test_an_error_of_our_program_after_the_reading_is_a_failed_solve_and_is_not_tried_again(cam):
    tid, cam.ex = cam.one(), {"break_at": "after_reading"}
    assert cam.run() == 1
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED" and not T.passed(v) and v["crashes"]["of_our_own"] == 1
    assert sum(x[0] == "read_view" for x in cam.side.got) == 1 and not (cam.start(tid) / "START.json").exists()


# ---- what the planner can know ---------------------------------------------------------------------------------------------------------
def test_the_true_state_cannot_reach_reader_solver_or_planner(cam, tmp_path):
    """The same pictures with a deliberately wrong scramble, other names and other seeds in the list: every byte that the runtime side gets or gives
    stays the same (the ticket aside)."""
    a, b = cam.doc["trials"][:2]
    shown, got = a["scramble"]["cubie"], []
    for i, t in enumerate((a, {**b, "tid": "another", "seed": 7777777, "draw_seed": 8888888})):
        side = SI.StandInSide(cam.book)
        s = CR.Session(tmp_path / f"r{i}", (t["exp"], t["tid"]), 1, 1, t, side, log=lambda d: CR.serve(d, lambda k, **f: {"seq": 1, "prev_attempt_sha256": "0"}))
        s.ticket = "0" * 32
        moment = lambda: {"time": 0.0, "steps": 0, "state_sha256": "a" * 64}  # noqa: E731
        s.look([{"camera": "left", "data": SI.picture(shown, "left")}], "c" * 64, [0.1], None, moment)
        path = s.plan(moment)
        got.append((side.got, *((path.parent / f).read_bytes() for f in ("request_1.json", "reading.json", "plan_result.json", "plan.json"))))
    assert got[0] == got[1]
    # and in the source: the registered solve inside the session is used for the leak search and for nothing else
    tree = ast.parse((HERE / "g6_camera_run.py").read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Session")
    uses = [n for n in ast.walk(cls) if isinstance(n, ast.Attribute) and n.attr == "trial" and isinstance(n.ctx, ast.Load)]
    leak = [c for c in ast.walk(cls) if isinstance(c, ast.Call) and ast.unparse(c.func) == "CS.leaks"]
    assert len(uses) == 1 and len(leak) == 1 and uses[0] in list(ast.walk(leak[0]))
    for f in ("outcome", "said", "solves"):
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == f)
        assert not {x.arg for x in fn.args.args} & {"trial", "t", "scramble", "paint"}


def test_a_request_that_gives_the_scramble_away_is_never_sent(cam, tmp_path):
    t = cam.doc["trials"][0]
    for joints, belief in (([0.1], t["scramble"]["moves"]), ([0.1], {"cube": t["scramble"]["cubie"]["cp"]}), ([0.1], f"solve {t['seed']}")):
        side = SI.StandInSide(cam.book)
        s = CR.Session(tmp_path / "leak", (t["exp"], t["tid"]), 1, 1, t, side)
        with pytest.raises(RuntimeError, match="give the scramble away"):
            s.look([{"camera": "left", "data": b"x"}], "c" * 64, joints, belief, lambda: {"time": 0, "steps": 0, "state_sha256": "a"})
        assert side.got == [] and not s.dir.exists()
    digits = str(t["seed"]) + "0" * (64 - len(str(t["seed"])))                   # chance digits inside a hash are no leak
    assert CS.leaks({"sha256": digits, "x": 0.1}, t) == [] and CS.leaks({"x": t["seed"]}, t)


def test_a_view_is_read_once_and_a_plan_made_once(cam, tmp_path):
    t = cam.doc["trials"][0]
    moment = lambda: {"time": 0.0, "steps": 0, "state_sha256": "a" * 64}  # noqa: E731
    log = lambda d: CR.serve(d, lambda k, **f: {"seq": 1, "prev_attempt_sha256": "0"})  # noqa: E731
    s = CR.Session(tmp_path / "once", (t["exp"], t["tid"]), 1, 1, t, SI.StandInSide(cam.book), log)
    with pytest.raises(RuntimeError, match="after at least one view"):
        s.plan(moment)                                                           # no plan before a reading
    shot = [{"camera": "left", "data": SI.picture(t["scramble"]["cubie"], "left")}]
    s.look(shot, "c" * 64, [0.1], None, moment)
    s.plan(moment)
    for again in (lambda: s.look(shot, "c" * 64, [0.1], None, moment), lambda: s.plan(moment)):
        with pytest.raises(RuntimeError):
            again()
    s2 = CR.Session(tmp_path / "once", (t["exp"], t["tid"]), 1, 1, t, SI.StandInSide(cam.book), log)
    with pytest.raises(FileExistsError):                                          # and no file is ever replaced
        s2.look(shot, "c" * 64, [0.1], None, moment)


# ---- everything that somebody could change afterwards ---------------------------------------------------------------------------------
def edit(d, name, **new):
    x = json.loads((d / name).read_bytes())
    for k, v in new.items():
        x[k] = v
    (d / name).write_bytes(CR.canon(x))


def swap(c, a, b):
    da, db, t = c.start(a), c.start(b), c.tmp / "swap"
    da.rename(t), db.rename(da), t.rename(db)


def relog(c, a, *names):
    """The hashes in the registry follow the edited files, as if the runner had logged them."""
    d = c.start(a)
    rewrite(c.reg, lambda old: [{**x, "sha256": CR.sha((d / CR.FILE_OF[x["kind"]]).read_bytes())} if x.get("kind") in CR.KINDS and x["tid"] == a else x for x in old])


def move(c, tid, kind, after):
    def change(old):
        x = next(y for y in old if y.get("kind") == kind and y.get("tid") == tid)
        rest = [y for y in old if y is not x]
        i = next(i for i, y in enumerate(rest) if y.get("kind") == after and y.get("tid") == tid)
        return rest[:i + 1] + [x] + rest[i + 1:]
    rewrite(c.reg, change)


def other_plan(c, a):
    """Another plan that solves the same reading, with every hash in the folder and the registry put right: only the record still differs."""
    d = c.start(a)
    p = json.loads((d / "plan.json").read_bytes())
    p["ops"] = p["ops"][:-1]
    (d / "plan.json").write_bytes(CR.canon(p))
    edit(d, "START.json", plan_sha256=CR.sha((d / "plan.json").read_bytes()))
    relog(c, a)


def foreign_reading(c, a):
    d, e = c.start(a), c.start("g6f_28146")
    (d / "reading.json").write_bytes((e / "reading.json").read_bytes())
    edit(d, "START.json", reading_sha256=CR.sha((d / "reading.json").read_bytes()))
    relog(c, a)


A = "g6f_28145"
TAMPER = {
    "missing reading": lambda c: (c.start(A) / "reading.json").unlink(),
    "missing folder": lambda c: shutil.rmtree(c.start(A)),
    "missing start": lambda c: (c.start(A) / "START.json").unlink(),
    "missing plan": lambda c: (c.start(A) / "plan.json").unlink(),
    "missing line of the reading": lambda c: rewrite(c.reg, lambda o: [x for x in o if not (x.get("kind") == "camera_reading" and x["tid"] == A)]),
    "late reading: after the plan": lambda c: move(c, A, "camera_reading", "camera_start"),
    "late reading: after the record": lambda c: move(c, A, "camera_reading", "run_record"),
    "late plan: after the record": lambda c: move(c, A, "camera_start", "run_record"),
    "plan logged before the reading": lambda c: move(c, A, "camera_start", "run_begun"),
    "edited reading": lambda c: edit(c.start(A), "reading.json", raw="other"),
    "edited reading, logged again": lambda c: (edit(c.start(A), "reading.json", raw="other"), relog(c, A)),
    "edited request": lambda c: edit(c.start(A), "request_1.json", robot_joints=[9.9]),
    "edited planning result": lambda c: edit(c.start(A), "plan_result.json", schema="x"),
    "edited plan": lambda c: edit(c.start(A), "plan.json", search="x"),
    "edited start": lambda c: edit(c.start(A), "START.json", reason="x"),
    "swapped starts": lambda c: swap(c, A, "g6f_28146"),
    "reading of another solve": lambda c: foreign_reading(c, A),
    "repeated reading": lambda c: rewrite(c.reg, lambda o: [y for x in o for y in ([x, x] if x.get("kind") == "camera_reading" and x["tid"] == A else [x])]),
    "reading of a solve that was never begun": lambda c: rewrite(c.reg, lambda o: o + [{**next(x for x in o if x.get("kind") == "camera_reading"), "attempt": 2}]),
    "another plan for the same reading": lambda c: other_plan(c, A),
    "plan made from another reading": lambda c: (edit(c.start(A), "plan.json", made_from={"reading_sha256": "0" * 64, "plan_result_sha256": "0" * 64}),
                                                 edit(c.start(A), "START.json", plan_sha256=CR.sha((c.start(A) / "plan.json").read_bytes())), relog(c, A)),
    "stray file": lambda c: (c.start(A) / "notes.txt").write_text("{}"),
    "folder of a second attempt": lambda c: shutil.copytree(c.start(A), c.start(A, 2)),
    "the state moved on during the reading": lambda c: (edit(c.start(A), "START.json", moments=[{"time": 0.0, "steps": 0, "state_before": "a", "state_after": "b"}]), relog(c, A)),
}


@pytest.fixture(scope="module")
def finished(tmp_path_factory, fixture_list):  # noqa: F811
    """One finished run of three camera solves, copied for every change."""
    mp = pytest.MonkeyPatch()
    c = Camera(tmp_path_factory.mktemp("cam"), *fixture_list, mp)
    assert c.run() == 3
    yield c
    mp.undo()


@pytest.mark.parametrize("what", TAMPER)
def test_both_checks_find_every_change_of_a_start(cam, finished, what):
    cam.out = finished.out                                                       # the folder's path is part of the registry lines
    keep = cam.tmp / "keep"
    side = CR.folder(cam.out)
    files = (cam.out, side, finished.reg.parent / "run_interruptions")
    for f in files:
        shutil.copytree(f, keep / f.name)
    regs = {f: f.read_bytes() for f in (finished.reg, GI.heads_path(finished.reg))}
    cam.reg = finished.reg
    try:
        assert cam.verdict()["combined_status"] == "REPORTED" and cam.rescore()["status"] == "REPORTED"
        TAMPER[what](cam)
        primary, second = X.run_verdict(cam.out, cam.doc, cam.d, code=T.CODE, git=lambda *a: "", attempt_registry=cam.reg), cam.rescore()
        assert primary["integrity_status"] == "INVALID" and any("camera start" in p for p in primary["integrity_problems"]), (what, primary["integrity_problems"])
        assert second["status"] == "INVALID" and any("camera start" in p for p in second["problems"]), (what, second["problems"])
    finally:
        for f in files:
            shutil.rmtree(f)
            shutil.copytree(keep / f.name, f)
        for f, b in regs.items():
            f.write_bytes(b)


def test_a_reading_after_the_first_turn_is_found_in_the_pose_log(cam):
    tid, cam.ex = cam.one(), {"pose": True}
    assert cam.run() == 1 and X.run_verdict(cam.out, cam.doc, cam.d, code=T.CODE, git=lambda *a: "", attempt_registry=cam.reg)["integrity_status"] is None
    d = cam.start(tid)
    for m, want in (({"time": 5.0, "steps": 10000}, "after the first turn"), ({"time": 5.0, "steps": 0}, "steps do not give"), ({"state_before": "f", "state_after": "f"}, "start state")):
        st = json.loads((d / "START.json").read_bytes())
        edit(d, "START.json", moments=[{**st["moments"][0], **m}])
        p = CR.CS.no_reset_problems(json.loads((d / "START.json").read_bytes())["moments"], CR._pose_moments(cam.out, ("G6fake", tid)))
        assert any(want in x for x in p), (want, p)
        assert any(want in x for x in X.run_verdict(cam.out, cam.doc, cam.d, code=T.CODE, git=lambda *a: "", attempt_registry=cam.reg)["integrity_problems"])
        edit(d, "START.json", moments=st["moments"])


# ---- restart and repeat ---------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("changed", [False, True])
def test_after_an_outside_crash_the_cube_is_read_again_and_must_look_the_same(cam, changed):
    other = cam.doc["trials"][1]["scramble"]["cubie"]
    tid = cam.one()

    def crash(j):
        X.run_job(j, cam.executor())                                             # read, planned and turned; then killed before the record
        cam.outside()(j)
    cam.boom = {tid: [crash]}
    with pytest.raises(X.Interrupted, match="interrupted from outside"):
        cam.run()
    cam.signal = None
    if changed:                                                                  # another state is read now, although the simulation is the same
        cam.side.fault, cam.side.other = "wrong", other
    cam.machine()
    assert cam.run() == 1
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED", (v["primary"]["integrity_problems"], v["comparison"]["disagreements"])
    c = v["primary"]["camera_starts"]["solves"][tid]
    assert (c["outcome"], c["reason"]) == (("FAILED", CR.CHANGED) if changed else ("RUN", None)) and T.passed(v) == ([] if changed else [tid])
    assert cam.start(tid, 1).is_dir() and cam.start(tid, 2).is_dir()             # both readings stay


@pytest.mark.parametrize("case, status", [("same", "REPRODUCED"), ("other pixels", "REPRODUCED"), ("other state", "NOT_REPRODUCED")])
def test_the_repeat_run_reads_and_plans_again_and_is_compared_by_content(cam, tmp_path, case, status):
    assert cam.run() == 3
    if case == "other pixels":
        cam.ex = {"noise": " grain"}
    ex = cam.executor()
    if case == "other state":
        tid = RR.select_subset(cam.doc)["tids"][0]
        ex.camera_side = SI.StandInSide(cam.book, "wrong", next(t for t in cam.doc["trials"] if t["tid"] != tid)["scramble"]["cubie"])
    kw = dict(executor=ex, base=cam.d, env=T.ENV, head="c", code=T.CODE, log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
              find_workers=lambda o: [], sleep=lambda s: cam.t.__setitem__(0, cam.t[0] + s), clock=lambda: cam.t[0], attempt_registry=cam.reg)
    RR.run_rerun(cam.out, cam.doc, tmp_path / "again", **kw)
    assert len(list(CR.folder(tmp_path / "again").iterdir())) == 1
    v = cam.verdict(rerun_out=tmp_path / "again")
    assert v["rerun_status"] == status, v["rerun"]["mismatches"]
    assert any("pictures of the repeat" in n for n in v["rerun"]["notes"]) is (case == "other pixels")
    assert v["combined_status"] == ("INVALID" if status == "NOT_REPRODUCED" else "REPORTED")
    ro = json.loads(next((cam.out / "G6fake").glob("*.json")).read_text())
    other = json.loads(json.dumps(ro))
    other["g6"]["camera"]["ops_sha256"] = "0" * 64
    assert RR.leaf_diffs(RR.comparable(ro), RR.comparable(other))                # other operations are a difference


# ---- who may start --------------------------------------------------------------------------------------------------------------------------
def test_every_part_that_g5_owes_refuses_with_a_plain_message():
    assert len(G5.missing()) == len(G5.PARTS) == 5
    for n in G5.PARTS:
        with pytest.raises(G5.NotDelivered, match="G5 has not delivered"):
            getattr(G5, n)(b"", [])
    for n in ("read_view", "finish_reading", "plan_from_reading", "compile_plan"):
        with pytest.raises(G5.NotDelivered):
            getattr(G5.Side, n)(b"")


def test_no_real_start_reaches_a_stand_in(cam, monkeypatch):
    from rubiknetic.g6 import seq_tour_adapter as STA
    with pytest.raises(X.Refusal, match="cannot read a cube"):
        cam.run(executor=F.FakeExecutor(cam.src))                                # any executor of today
    assert not hasattr(STA.SeqTourG6Executor, "camera_side") and not cam.out.exists()
    doc = {"start_source": "camera", "mode": "scored"}
    assert any("never uses a stand-in" in p for p in CR.start_problems(doc, cam.executor()))
    real = type("E", (), {"camera_side": G5.Side, "run_camera_tour": staticmethod(G5.run_camera_tour)})()
    assert len(CR.start_problems({**doc, "mode": "smoke"}, real)) == 5           # the real side, as long as G5 owes its parts
    assert CR.start_problems({"mode": "scored"}, F.FakeExecutor(cam.src)) == []  # lists of compiled plans: unchanged
    names = [f for f in GO.solve_files() if "g6_camera_standin" in (GI.REPO / f).read_text(encoding="utf-8")]
    assert names == ["experiments/D49_g6_offline/g6_camera_g5.py"]                # one pinned file names it, in its description; none imports it


def test_the_route_is_part_of_the_pinned_hash_and_an_unknown_route_is_refused(cam, fixture_list):  # noqa: F811
    d, doc, _ = fixture_list
    paper = GI.registered_list_sha256(doc)
    assert paper == GI._sha(json.dumps({**{f: doc.get(f) for f in GI.REGISTERED_LIST_FIELDS}, "trials": [{f: t.get(f) for f in GI.TRIAL_FIELDS} for t in doc["trials"]]},
                                       sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode())     # the older lists keep their hash
    c = {k: v for k, v in cam.doc.items() if k != "start_source"}
    assert GI.registered_list_sha256(cam.doc) != GI.registered_list_sha256(c)
    for bad, why in (({**cam.doc, "start_source": "Camera"}, "is unknown"), (c, "not compiled"), ({**cam.doc, "compile_summaries": doc["compile_summaries"]}, "no compiled plans"),
                     ({**doc, "start_source": "camera"}, "must be null"),
                     ({**cam.doc, "config": {k: v for k, v in cam.doc["config"].items() if k != "interruption_rule"}}, "needs the interruption rule")):
        with pytest.raises(X.Refusal, match=why):
            X.load_g6_trials(bad, base=d)
    assert GO.PLANNED["camera route: pause, reading, second plan, record bound to its reading"] is False


def test_a_worker_waits_until_the_runner_has_logged_its_reading(cam, tmp_path, monkeypatch):
    """The two sides as they work in two processes, here in two threads: the arms do not move before the runner's answer."""
    monkeypatch.setattr(CR, "POLL_S", 0.01)
    t, seen, done = cam.doc["trials"][0], [], threading.Event()
    s = CR.Session(tmp_path / "w", (t["exp"], t["tid"]), 1, 1, t, SI.StandInSide(cam.book))
    moment = lambda: {"time": 0.0, "steps": 0, "state_sha256": "a" * 64}  # noqa: E731

    def worker():
        s.look([{"camera": "left", "data": SI.picture(t["scramble"]["cubie"], "left")}], "c" * 64, [0.1], None, moment)
        seen.append(s.plan(moment))
        done.set()
    th = threading.Thread(target=worker, daemon=True)
    th.start()
    append = lambda kind, **f: GI.log_camera(tmp_path / "reg.jsonl", kind, "a1", tmp_path / "w", "now", **f)  # noqa: E731
    for want in (["camera_reading"], ["camera_reading", "camera_start"]):
        ask = s.dir / f"ask_{len(want)}.json"
        for _ in range(500):
            if ask.exists():
                break
            done.wait(0.01)
        assert ask.exists() and not seen and (len(want) == 2 or not (s.dir / "plan_result.json").exists())       # nothing planned before the reading is logged
        CR.serve(s.dir, append)
        assert [x["kind"] for x in GI.read_registry(tmp_path / "reg.jsonl")] == want
    th.join(10)
    assert done.is_set() and seen == [s.dir / "plan.json"]
    monkeypatch.setattr(CR, "ANSWER_S", 0.05)
    s2 = CR.Session(tmp_path / "w2", (t["exp"], t["tid"]), 1, 1, t, SI.StandInSide(cam.book))
    s2.look([{"camera": "left", "data": SI.picture(t["scramble"]["cubie"], "left")}], "c" * 64, [0.1], None, moment)
    with pytest.raises(OSError, match="did not log the reading"):
        s2.plan(moment)


def test_the_waiting_loop_of_the_runner_answers_and_still_reads_the_memory(cam, tmp_path, monkeypatch):
    from concurrent.futures import Future
    monkeypatch.setattr(CR, "POLL_S", 0.01)
    t, fut, ticks = cam.doc["trials"][0], Future(), []
    r = X.RunRule.__new__(X.RunRule)
    r.on, r.doc, r.out, r.reg, r.aid, r.workers = True, cam.doc, tmp_path / "run", tmp_path / "reg.jsonl", "a1", {}
    r.begun = {"exp": t["exp"], "tid": t["tid"], "attempt": 1, "start": 1}
    r.watch = type("W", (), {"interval": lambda self: 0.05, "tick": lambda self: ticks.append(1)})()
    s = CR.Session(r.out, (t["exp"], t["tid"]), 1, 1, t, SI.StandInSide(cam.book))
    moment = lambda: {"time": 0.0, "steps": 0, "state_sha256": "a" * 64}  # noqa: E731

    def worker():
        s.look([{"camera": "left", "data": SI.picture(t["scramble"]["cubie"], "left")}], "c" * 64, [0.1], None, moment)
        s.plan(moment)
        while len(ticks) < 2:
            threading.Event().wait(0.01)
        fut.set_result(1)
    th = threading.Thread(target=worker, daemon=True)
    th.start()
    assert r.wait_for({fut}) == {fut} and len(ticks) >= 2
    th.join(5)
    got = GI.read_registry(r.reg)
    assert [(x["kind"], x["of_attempt"], x["attempt"], x["start"]) for x in got] == [("camera_reading", "a1", 1, 1), ("camera_start", "a1", 1, 1)]
    assert got[1]["sha256"] == CR.sha((s.dir / "START.json").read_bytes()) and GI.registry_problems(r.reg) == []


def test_the_go_rule_never_counts_a_solve_of_a_stand_in(cam):
    cam.one()
    assert cam.run() == 1
    run = next(x for x in lines(cam) if "attempt_id" in x)
    with pytest.raises(GO.Refused, match="stand-in of G5"):
        GO._solves(cam.doc, run, cam.reg, cam.d, lines(cam), {"code": T.CODE, "git": lambda *a: ""})
