"""Revision 5: pinned form and remote witness of a registered run, restarted tours, noise keys, times of pictures, the simulator's slip, the rule for H8.
Made-up tours, MuJoCo blocked. The "remote" is a bare git folder on this disk."""
from __future__ import annotations

import ast
import json
import shutil
import subprocess
from pathlib import Path

import pytest

import camera_planner as CP
import fake_frames as FF
import fake_loop_executor as F
import frame_store as FS
import loop_rescore as RS
import loop_runner as R
import loop_trials as LT
import loop_verdict as V
import offline_list as OL
import pushed as P
import reading_log as RL
import registered_aid as RA
import registered_form as RF
import rescore_form as SF
import reread as RD
import test_d59_revision4 as T
import witness as W
from rubiknetic.g5_scoring import runio as IO


@pytest.fixture(scope="module")
def planner():
    return CP.PlanFromReading()


@pytest.fixture(scope="module")
def world(tmp_path_factory, planner):
    """One finished run in the registered form. Tests that change something put it back."""
    m = pytest.MonkeyPatch()
    w = RA.World(tmp_path_factory.mktemp("world"), planner, m)
    w.run()
    yield w
    m.undo()


def refused_by_the_rescorer(w, reader) -> list[str]:
    return SF.refusals(w.out, json.loads((w.out / IO.MANIFEST).read_bytes()), reader)


# ------------------------------------------------------------------------------------------------------------------- the registered form
def test_the_form_of_the_repository_is_not_filled():
    doc = {"form": "0" * 64}
    assert RF.load(doc)[1][0].startswith("the registered form is not pinned yet: code, executor, planner, reader, witness")
    assert SF.refusals(Path("."), {"list": {"data": OL.REGISTERED, "form": "0" * 64}, "code": {}, "executor": "x"}, None)


def test_a_registered_run_is_reported_with_the_commit_of_its_witness(world):
    w = world
    c = w.judge()
    v = c["verdict"]
    assert c["status"] == "REPORTED" and not c["differences"] and v["evidence"] == "closed loop", (c["differences"], v["problems"][:3])
    assert v["counts"]["completed"] == 4 and v["lines"]["H5"] == "PASS" and c["rescore"]["form"] == []
    x = v["witness"]
    head = subprocess.run(["git", "--git-dir", str(w.url), "rev-parse", "g5-witness"], capture_output=True, text=True, check=True).stdout.strip()
    assert x["from"] == "remote" and x["commit"] == head and x["commits"] == 1 + 2 * 12 + 13 and x["lines"] == 12 and x["missing"] == x["late"] == []


def test_only_the_pinned_parts_can_judge(world, planner):
    class Sub(RA.Readers):
        pass

    class Other(RA.Readers):
        settings = "CFG15B"
    Other.__qualname__, Other.__module__ = "Readers", "registered_aid"
    masked = RA.Readers()
    masked.parts_of = lambda j: []
    for reader in (Sub(), Other(), masked, T.BlockReaders(), None):
        v = V.judge(world.out, world.doc, world.reg, planner=planner, reader=reader, isolation=world.iso)
        assert v["status"] == "INVALID" and "registered data" in v["problems"][0] and v["evidence"].startswith("none")
        assert "the reader is not the pinned one" in refused_by_the_rescorer(world, reader)
    v = V.judge(world.out, world.doc, world.reg, planner=object(), reader=RA.Readers(), isolation=world.iso)
    assert v["status"] == "INVALID" and "planner" in v["problems"][0]


def test_a_changed_code_file_or_form_is_refused_by_both(world, monkeypatch):
    real = RF.file_sha256
    monkeypatch.setattr(RF, "file_sha256", lambda p: "0" * 64 if Path(p).name == "loop_monitor.py" else real(p))
    c = world.judge()
    assert c["status"] == "INVALID" and "loop_monitor.py is not the pinned file" in c["verdict"]["problems"][0]
    monkeypatch.undo()
    p = RF.FORM
    raw = p.read_bytes()
    f = json.loads(raw)
    f["code"]["experiments/D59_g5_closed_loop/loop_monitor.py"] = "0" * 64
    p.write_text(json.dumps(f))                                                  # another form than the list names
    try:
        assert "not the one that the list names" in world.judge()["verdict"]["problems"][0]
        assert refused_by_the_rescorer(world, RA.Readers()) == ["the pinned form is not the one of the list"]
    finally:
        p.write_bytes(raw)


def test_no_start_outside_the_registered_form(tmp_path, planner, monkeypatch):
    w = RA.World(tmp_path, planner, monkeypatch)

    class Sub(RA.Executor):
        pass
    cases = [({"ex": F.FakeLoopExecutor(planner)}, "executor"), ({"ex": Sub(planner)}, "executor"), ({"code": R.code_sha256()}, "looked at here"),
             ({"tree": lambda: []}, "looked at here"), ({"memory": lambda: 64.0}, "looked at here"), ({"isolation": None}, "isolation")]
    for kw, why in cases:
        with pytest.raises(R.Refusal, match=why):
            w.run(**kw)
    w.url.rename(tmp_path / "away")
    with pytest.raises(R.Refusal, match="cannot be read"):
        w.run()
    (tmp_path / "away").rename(w.url)
    P.Remote(w.form["witness"], tmp_path / "other.git").publish(b"a line that nobody here knows\n")
    with pytest.raises(R.Refusal, match="holds lines"):
        w.run()
    assert not w.out.exists() and not W.path_of(w.reg).exists()


def test_a_list_and_its_form_belong_together():
    doc = LT.build("S7", OL.MADE_UP, OL.written_sequences(12))
    assert LT.problems(doc) == [] and LT.problems({**doc, "form": "0" * 64}) and LT.problems({**doc, "data": OL.REGISTERED})
    assert any("form" in p for p in LT.problems({**doc, "data": OL.REGISTERED, "form": "x"}))


# ------------------------------------------------------------------------------------------------------------------- the remote
def test_a_file_that_was_changed_and_sealed_here_is_not_what_the_remote_shows(world):
    keep = {p: p.read_bytes() for p in (W.path_of(world.reg), world.out / IO.LEDGER, next(world.out.glob("*/S7-C01.json")))}
    try:
        T.seal(world.out, "S7-C01", lambda d: d["audit"].update(g4_clean_ok=False), world.reg)
        c = world.judge()
        assert c["status"] == "INVALID" and "S7-C01: the record is not the one that was witnessed" in c["verdict"]["problems"]
        assert "witness: S7-C01 is not the record that was announced" in refused_by_the_rescorer(world, RA.Readers())
    finally:
        for p, b in keep.items():
            p.write_bytes(b)


@pytest.mark.parametrize("what", ["one push at the end", "no branch", "no remote", "a branch written again"])
def test_a_witness_that_was_not_there_during_the_run_proves_nothing(world, tmp_path, what):
    """The reviewer's open point: one push at the end looked the same."""
    url, store = world.url, P.store_of(world.reg)
    shutil.copytree(url, tmp_path / "keep"), shutil.copytree(store, tmp_path / "store")
    try:
        shutil.rmtree(url)
        if what != "no remote":
            subprocess.run(["git", "init", "--quiet", "--bare", str(url)], check=True)
        if what in ("one push at the end", "a branch written again"):
            P.Remote(world.form["witness"], tmp_path / "new.git").publish(W.path_of(world.reg).read_bytes())
        if what == "one push at the end":
            shutil.rmtree(store)
        c = world.judge()
        assert c["status"] == "INCOMPLETE" and not c["differences"], (c["status"], c["differences"])
        assert c["verdict"]["problems"][0].startswith({"one push at the end": "S7-C01: its beginning was not on the remote", "no branch": "the remote has no branch",
                                                       "no remote": "the witness branch cannot be read", "a branch written again": "the witness branch cannot be read"}[what])
        assert c["rescore"]["status"] == "INVALID" and c["rescore"]["form"]
    finally:
        for a, b in ((url, "keep"), (store, "store")):
            shutil.rmtree(a, ignore_errors=True)
            shutil.copytree(tmp_path / b, a)


def test_the_run_stops_while_the_remote_is_away_and_goes_on_later(tmp_path, planner, monkeypatch):
    w = RA.World(tmp_path, planner, monkeypatch)
    ex = w.executor()
    real = ex.run_tour

    def run_tour(t, hidden):
        body = real(t, hidden)
        if t["tid"] == "S7-C02" and w.url.exists():
            w.url.rename(tmp_path / "away")
        return body
    ex.run_tour = run_tour
    with pytest.raises(R.Interrupted, match="not on the remote"):
        w.run(ex)
    assert ex.calls == ["S7-C01", "S7-C02"]                                      # the record of C02 is there; C03 did not begin
    assert w.judge()["status"] in ("INCOMPLETE", "INVALID")
    (tmp_path / "away").rename(w.url)
    ex.run_tour = real
    w.run(ex)
    c = w.judge()
    assert c["status"] == "REPORTED" and not c["differences"], (c["differences"], c["verdict"]["problems"])
    assert c["verdict"]["witness"]["restarted"] == {} and c["verdict"]["witness"]["late"] == []


def test_the_order_on_the_remote():
    raw = lambda *kinds: [json.dumps({"kind": k, "attempt_id": "a", "tid": "x", "start": 1, "late": False, "time": f"2026-12-24T10:00:{s:02d}Z"}) + "\n" for k, s in kinds]  # noqa: E731
    b, r = (x.encode() for x in raw(("begin", 0), ("record", 30)))
    t = P.seconds("2026-12-24T10:00:00Z")
    assert P.order([("1", t + 1, b), ("2", t + 31, b + r)], "a") == [] and P.order([("1", t + 1, b), ("2", t + 31, b + r)], "other") == []
    for bad, why in (([("1", t + 31, b + r)], "beginning"), ([("1", t + 1, b), ("2", t + 31, r)], "append"), ([("1", t + 40, b), ("2", t + 41, b + r)], "beginning"),
                     ([("1", t + 1, b), ("2", t + 10, b + r)], "older than a line"), ([("1", t + 10, b), ("2", t + 4, b)], "older than the one before")):
        assert why in " ".join(P.order(bad, "a")), (why, P.order(bad, "a"))


# ------------------------------------------------------------------------------------------------------------------- tours that began twice
def test_nobody_can_choose_between_two_results(tmp_path, planner):
    """Killed after a tour was finished and before its record stood there; the second time the tour gives something else."""
    class Killed(BaseException):
        pass

    def kill():
        raise Killed
    ex = F.FakeLoopExecutor(planner, change=lambda tid, b: (b["audit"].update(g4_clean_ok=tid != "S7-C03"), b)[1])
    with pytest.raises(Killed):
        T.run(tmp_path, ex, {}, stop_after=3, stop_point="after_tmp", kill=kill)
    ex.change = None
    doc, out, reg = T.run(tmp_path, ex, {})
    c = T.judge(doc, out, reg, planner, FF.FakeReader())
    assert c["status"] == "INVALID" and c["verdict"]["problems"] == ["S7-C03: a finished tour was run again and gave another result"]


def test_a_begun_tour_cannot_be_taken_out_of_one_of_the_two_lists(tmp_path, planner):
    class Stop(F.FakeLoopExecutor):
        def run_tour(self, t, hidden):
            if t["tid"] == "S7-C02" and self.calls.count("S7-C02") == 0:
                self.calls.append("S7-C02")
                raise MemoryError
            return super().run_tour(t, hidden)
    ex = Stop(planner)
    with pytest.raises(R.Interrupted):
        T.run(tmp_path, ex, {})
    doc, out, reg = T.run(tmp_path, ex, {})
    w = W.path_of(reg)
    rows = [json.loads(x) for x in w.read_text().splitlines()]
    assert [x["reason"] for x in rows if x["kind"] == "stopped"] == ["MemoryError"]
    c = T.judge(doc, out, reg, planner, FF.FakeReader())
    assert c["status"] == "REPORTED" and c["verdict"]["witness"]["restarted"] == {"S7-C02": 2}
    w.unlink()
    for x in rows:
        if x["kind"] != "begin" or (x["tid"], x["start"]) != ("S7-C02", 1):
            W.write(reg, x["kind"], x["attempt_id"], x["late"], **{f: x[f] for f in W.KINDS[x["kind"]]})
    v = T.judge(doc, out, reg, planner, FF.FakeReader())["verdict"]
    assert v["status"] == "INVALID" and v["problems"] == ["S7-C02: start 1 of this tour stands only in the run folder"]


# ------------------------------------------------------------------------------------------------------------------- frames
def test_the_noise_keys_are_the_streams_of_the_plan():
    t = {"tid": "S8b-C01", "seed": 886310}
    k = FS.noise_keys(t, 7, 2, RL.CAMERAS[3], "exposed", 1)
    assert k == {"frame_key": [52, 886310, 5, 3, 2, 1, 7, 1], "pattern_key": [52, 886310, 6, 3]}
    row = {**t, "sensor": T.NOMINAL}
    checks = [{"sensors": [], "shots": []} for _ in range(7)] + [
        {"sensors": [(RL.CAMERAS[3], {"level": "nominal", **FS.noise_keys(t, 7, 2, RL.CAMERAS[3], *x)}) for x in (("metering", 0), ("metering", 1), ("exposed", 0))],
         "shots": [(RL.CAMERAS[3], 2, x) for x in ("metering", "metering", "exposed")]}]
    assert RS.CAMERA_ORDER == FS.CAMERAS and RS.own_noise(row, checks)
    checks[7]["sensors"][2][1]["frame_key"] = [*k["frame_key"][:-1], 0, 0]                 # zeros at the end: the same noise under another spelling
    assert not RS.own_noise(row, checks)
    a, b = (FS.noise_keys({"tid": x, "seed": None}, 0, 1, RL.CAMERAS[0], "metering") for x in ("S7-C01", "S7-C02"))
    assert a != b and a["frame_key"][0] == 0


@pytest.mark.parametrize("one,two,ok", [([5, 5.4], [], True), ([5, 6.0], [], False), ([4.0, 5], [], False), ([5, 5], [65, 65.5], True), ([5, 5], [65, 67], False),
                                        ([5, 5.5], [5.2], False)])
def test_the_times_of_the_pictures_of_a_check(one, two, ok):
    """View 2 of the start reading comes later, because arm A has to turn the cube for it."""
    times = [(1, t) for t in one] + [(2, t) for t in two]
    assert (RD.time_problems({"times": times}, 0, 5) == []) is ok
    row = {"sensor": None, "calibration": None, "seed": None, "tid": "x"}
    r = {"runtime": {"calibration": None, "points": [{"sim_time": 5, "kind": "start", "step": None}], "plan": None}, "audit": {"injection": None}}
    assert RS.as_registered(row, r, [{"sensors": [], "shots": [], "clocks": times, "clock": 5, "truth": {"slip": [0, 0]}}]) is ok


def slip_case(truth, injection=None, seed=1, kinds=("start", "pre_turn", "post_turn", "unchanged", "pre_turn")):
    steps = [{"kind": "turn", "edge": ["turn"]}, {"kind": "handoff", "edge": ["handoff", 0, 0, "A"]}, {"kind": "turn", "edge": ["turn"]}]
    pts = [{"kind": k, "step": s} for k, s in zip(kinds, (None, 0, 0, 1, 2))]
    r = {"runtime": {"points": pts, "plan": {"plan": {"steps": steps}}}, "audit": {"injection": injection}}
    checks = [{"truth": {"slip": s, "whole": [0.0, 0.0]} if s is not None else None} for s in truth]          # revision 10: the whole slide stands beside it
    a, b = RD.slip_log_problems(r, checks, seed is not None), RS.slip_log_ok({"seed": seed}, r, checks)
    assert (a == []) is b, (a, b)
    return a


def test_the_simulators_slip_log():
    z, s, nan = [0.0, 0.0], [0.01, 0.02], float("nan")
    cf4 = lambda k, **m: {"fault": "CF4", "before_point": k, "measures": m}  # noqa: E731
    assert slip_case([z, s, s, z, s]) == [] and slip_case([z, z, z, z, z], seed=None) == []
    assert "zero at every check" in slip_case([z, z, z, z, z])[0] and "zero at every check" in slip_case([z, z, z, s, z])[0]       # the first check of a grasp does not count
    for bad in ([nan, 0], [-1, 0], [0], None, ["1", 0], [True, 0], [float("inf"), 0]):
        assert slip_case([z, s, bad, z, s])
    assert slip_case([z, s, [3.0, 1.0], z, s], cf4(2, slip_mm=3.0, slip_deg=1.0)) == [] and slip_case([z, s, [2.4, 0], z, s], cf4(2, slip_mm=3.0)) == []
    for truth, i in ((s, cf4(2, slip_mm=3.0)), ([3.0, 0], cf4(2, slip_deg=5.0)), ([4.5, 0], cf4(2, slip_mm=3.0))):
        assert "not the injected one" in slip_case([z, s, truth, z, s], i)[0]
    assert "first check of a grasp" in slip_case([z, s, s, z, s], cf4(3, slip_mm=3.0))[0]


def test_a_registered_tour_with_a_slip_log_of_zeros_is_refused(tmp_path, planner, monkeypatch):
    w = RA.World(tmp_path, planner, monkeypatch)
    monkeypatch.setattr(RA.Executor, "truth", staticmethod(lambda tid, k, slip: slip if tid == "S7-C02" else [slip[0] + 1e-4, slip[1]]))
    w.run()
    T.refused(w.judge(), "S7-C02", "zero at every check")


# ------------------------------------------------------------------------------------------------------------------- H8
@pytest.mark.parametrize("strict,n", [(False, 4), (True, 2)])
def test_h8_counts_by_the_plans_wording_and_names_the_doubts(tmp_path, planner, monkeypatch, strict, n):
    """C01: the simulator knows a harmful slip that the camera does not flag. C02: no camera at one check, so slip was not measured."""
    assert V.SLIP_COSTS_COMPLETION is RS.SLIP_COSTS_COMPLETION is False
    monkeypatch.setattr(V, "SLIP_COSTS_COMPLETION", strict), monkeypatch.setattr(RS, "SLIP_COSTS_COMPLETION", strict)

    doc = LT.build("S7", OL.MADE_UP, OL.written_sequences(12))
    at = F.LR.slip_needed(F.FakeLoopExecutor(planner).run_tour(doc["trials"][1], doc["trials"][1]["hidden"])["runtime"]).index(True)

    class Blink(F.FakeEyes):
        def look(self, tid, k, state, w):
            return super().look(tid, k, state, {**w, "lost": RL.CAMERAS} if (tid, k) == ("S7-C02", at) else w)

    class Ex(F.FakeLoopExecutor):
        def open_frames(self, store):
            real = store.new_check
            store.new_check = lambda time, data, truth=None: real(time, data, {"slip": [2.5, 0.0]} if "S7-C01" in str(store.path) else truth)
            super().open_frames(store)
    mon = lambda p, s, b: (F.LR.CONTINUE, None, None) if p["k"] == at and s.no_camera else F.good_monitor(p, s, b)  # noqa: E731
    c = T.judge(*T.run(tmp_path, Ex(planner, eyes=Blink(), monitor=mon), {}), planner, FF.FakeReader())
    k = c["verdict"]["counts"]
    assert c["status"] == "REPORTED" and not c["differences"] and k["completed"] == c["rescore"]["completed"] == n, (c["differences"], c["verdict"]["problems"])
    assert k["completed_but"] == {"S7-C01": ["harmful slip without a flag"], "S7-C02": ["slip not measured"]}


# ------------------------------------------------------------------------------------------------------------------- independence
def test_the_second_file_of_the_rescorer_uses_nothing_of_the_project():
    src = Path(SF.__file__).read_text(encoding="utf-8")
    names = {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
    assert names <= {"__future__", "calendar", "hashlib", "json", "os", "subprocess", "sys", "tempfile", "time", "pathlib"} and "importlib" not in src and "__import__" not in src
