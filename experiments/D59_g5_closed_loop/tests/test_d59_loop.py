"""W-12: list, runner shell, verdict and re-scorer on made-up tours (no MuJoCo; fake executor)."""
from __future__ import annotations

import ast
import json
import shutil
from pathlib import Path

import pytest

import camera_planner as CP
import fake_frames as FF
import fake_loop_executor as F
import loop_combined as LC
import loop_records as LR
import loop_rescore as RS
import loop_runner as R
import loop_trials as LT
import loop_verdict as V
import offline_list as OL
import reading_log as RL
from rubiknetic.cube_logic import parse
from rubiknetic.g5_scoring import attempts as A
from rubiknetic.g5_scoring import runio as IO

ISO = {"commit": "c", "tests": {k: True for k in V.ISOLATION_TESTS}}
CODE = {"made": "up"}


@pytest.fixture(scope="session")
def planner():
    return CP.PlanFromReading()


def make_list(stage="S8b"):
    return LT.build(stage, OL.MADE_UP, OL.written_sequences(len(LT.rows(stage))))


def start(folder: Path, doc: dict):
    reg = folder / "registry.jsonl"
    A.declare_attempt(reg, LT.sha256(doc), "smoke", doc["stage"], folder / "run", "t")
    return folder / "run", reg


def go(out, doc, reg, ex, **kw):
    kw = {"commit": "c", "tree": lambda: [], "memory": lambda: 64.0, "code": CODE, **kw}
    return R.execute(out, doc, ex, reg, **kw)


def tour(tmp_path, planner, stage="S8b", **kw):
    doc = make_list(stage)
    out, reg = start(tmp_path, doc)
    go(out, doc, reg, F.FakeLoopExecutor(planner, **kw))
    return doc, out, reg


def judge(doc, out, reg, planner, iso=ISO):
    return LC.combined(out, doc, reg, isolation=iso, code=CODE, planner=planner, reader=FF.FakeReader())


@pytest.fixture(scope="session")
def good(tmp_path_factory, planner):
    d = tmp_path_factory.mktemp("w12")
    return (*tour(d, planner), d)


def copied(good, tmp_path):
    """A copy with its own registry (the registry names the folder)."""
    doc, out, _, _ = good
    n_out, reg = start(tmp_path, doc)
    shutil.copytree(out, n_out)
    shutil.copytree(R.frames_dir(out), R.frames_dir(n_out))
    s = json.loads((n_out / IO.STARTS).read_text())
    s["attempt_id"] = A.read_registry(reg)[0]["attempt_id"]
    s["registry_anchor"] = A.registry_anchor(reg, s["attempt_id"])
    (n_out / IO.STARTS).write_text(json.dumps(s, sort_keys=True) + "\n")
    chain(n_out)
    return doc, n_out, reg


def chain(out: Path):
    """Rebuilds BEGUN and LEDGER with correct hashes: a cheat who knows the file format. (In memory: the disk is slow.)"""
    st = IO.sha((out / IO.STARTS).read_bytes())
    beg, led = IO.read_lines(out / IO.BEGUN), IO.read_lines(out / IO.LEDGER)

    def lines(rows, key):
        b = b""
        for x in rows:
            b += (json.dumps({**x, key: IO.sha(b)}, sort_keys=True) + "\n").encode()
        return b
    begun = lines([{**x, "starts_sha256": st} for x in beg], IO.CHAIN_KEY[IO.BEGUN])
    (out / IO.BEGUN).write_bytes(begun)
    rows = []
    for x in led:
        p = out / x["cell"] / f"{x['tid']}.json"
        if p.exists():
            rows.append({**x, "sha256": IO.sha(p.read_bytes()), "begun_sha256": IO.sha(begun)})
    (out / IO.LEDGER).write_bytes(lines(rows, IO.CHAIN_KEY[IO.LEDGER]))


def edit(out: Path, tid: str, fn, seal=True):
    p = next(out.glob(f"*/{tid}.json"))
    d = json.loads(p.read_bytes())
    fn(d)
    p.write_bytes(json.dumps(d, indent=1, sort_keys=True).encode())
    if seal:
        chain(out)


# ---------------------------------------------------------------------------------------------------------------- lists
def test_shape_of_the_lists():
    s7, s8 = make_list("S7"), make_list("S8b")
    n = lambda d, c: sum(t["cell"] == c for t in d["trials"])  # noqa: E731
    assert (n(s7, "clean"), n(s7, "fault"), n(s7, "reserve")) == (4, 8, 0)
    assert (n(s8, "clean"), n(s8, "fault"), n(s8, "reserve")) == (12, 24, 24)
    for s in LT.SETTINGS:
        assert sum(t["cell"] == "clean" and t["setting"] == s for t in s8["trials"]) == 4
        assert sorted(t["fault"] for t in s8["trials"] if t["cell"] == "fault" and t["setting"] == s) == list(LT.FAULTS)
    assert all(LT.reserve_of(s8, t["tid"])["setting"] == t["setting"] for t in s8["trials"] if t["cell"] == "fault")


def test_registered_lists_are_refused_and_changed_lists_are_found():
    with pytest.raises(PermissionError):
        LT.build("S8b", OL.REGISTERED, [])
    for change in (lambda d: d["trials"].pop(), lambda d: d["trials"].reverse(), lambda d: d["trials"][0].update(hidden="R R'"),
                   lambda d: d["trials"][0].update(hidden="R U"), lambda d: d["trials"][0].update(hidden=d["trials"][1]["hidden"]),
                   lambda d: d["trials"][15].update(setting="sensor"), lambda d: d["trials"][3].update(seed=5),
                   lambda d: d["config"].update(max_starts=60), lambda d: d.update(note="x")):
        d = make_list()
        change(d)
        assert LT.problems(d)


# ------------------------------------------------------------------------------------------------------ good and dummies
def test_good_made_up_run_passes_every_line_but_is_not_a_result(good, planner):
    doc, out, reg, _ = good
    c = judge(doc, out, reg, planner)
    v = c["verdict"]
    assert c["status"] == "LINES_PASS_NOT_A_RESULT" and not c["differences"], c["differences"] or v["problems"]
    assert set(v["lines"].values()) == {"PASS"} and v["counts"]["completed"] == 12
    f = v["counts"]["faults"]
    assert all(x["injected"] == 3 and x["missed"] == 0 for x in f.values())
    assert f["CF8"]["robot_only"] == 3 and f["CF4"]["named_correctly"] == 3 and "0.25" in v["note"]
    assert len(list(out.glob("*/*.json"))) == 36


@pytest.mark.parametrize("monitor,bad", [("always_stop", {"H8"}), ("always_continue", {"H4"}), ("cries_wolf", {"H8"}),
                                         ("stop_at_the_end", {"H8"})])
def test_dummy_monitors_fail(tmp_path, planner, monitor, bad):
    c = judge(*tour(tmp_path, planner, monitor=getattr(F, monitor)), planner)
    assert c["status"] == "FAIL" and not c["differences"], c["differences"]
    assert bad <= {k for k, s in c["verdict"]["lines"].items() if s == "FAIL"}
    if monitor == "always_stop":
        assert c["verdict"]["counts"]["completed"] == 0 and len(c["verdict"]["counts"]["false_stops_before_injection"]) == 42


@pytest.mark.parametrize("name,fault,missed", [("missed_turn", "CF1", 0), ("partial_turn", "CF3", 3), ("slip", "CF4", 3),
                                               ("pose_mismatch", "CF6", 0)])
def test_a_monitor_blind_to_one_fault(tmp_path, planner, name, fault, missed):
    """CF1 is seen again at the next check point, under another name (caught, not recognised). CF6 gives no start reading, so there is no plan and the tour stops."""
    c = judge(*tour(tmp_path, planner, monitor=F.blind_to(name)), planner)
    f = c["verdict"]["counts"]["faults"][fault]
    assert f["missed"] == missed and f["named_correctly"] == 0 and not c["differences"]
    assert (c["status"] == "FAIL") is (missed > 0) and f["named_otherwise"] == (3 if fault == "CF1" else 0)


def test_one_missed_fault_fails(tmp_path, planner):
    doc = make_list()
    out, reg = start(tmp_path, doc)
    ex = F.FakeLoopExecutor(planner, monitor=lambda *a: (LR.CONTINUE, None, None) if ex.calls[-1] == "S8b-CF4-2" else F.good_monitor(*a))
    go(out, doc, reg, ex)
    c = judge(doc, out, reg, planner)
    assert c["status"] == "FAIL" and c["verdict"]["counts"]["faults"]["CF4"]["missed"] == 1 and c["verdict"]["lines"]["H8"] == "PASS"


# ------------------------------------------------------------------------------------------------------------ the lines
@pytest.mark.parametrize("n_bad,ok", [(2, True), (3, False)])
def test_10_of_12_passes_9_fails(tmp_path, planner, n_bad, ok):
    eyes = F.FakeEyes(unknown_at={(f"S8b-C{i + 1:02d}", 0) for i in range(n_bad)})
    c = judge(*tour(tmp_path, planner, eyes=eyes), planner)
    assert c["verdict"]["counts"]["completed"] == 12 - n_bad and not c["differences"]
    assert (c["status"] == "LINES_PASS_NOT_A_RESULT") is ok and (c["verdict"]["lines"]["H8"] == "PASS") is ok


def test_unconfirmed_end_is_not_completed_and_is_a_miss(tmp_path, planner):
    """The last two readings of a clean tour are UNKNOWN: not completed. In a fault tour an UNCONFIRMED end without a stop is a miss."""
    def change(tid, b):
        if tid == "S8b-CF4-1":
            for p in b["runtime"]["points"]:
                p.update(decision="CONTINUE", state=None, named=None)
            b["runtime"]["end"] = {"how": "PLAN_END", "channel": None, "final_label": "UNCONFIRMED"}
        return b
    mon = lambda p, s, b: (LR.CONTINUE, None, None) if p["kind"] == "final" else F.good_monitor(p, s, b)  # noqa: E731
    n = points_of(planner, "S8b-C01")
    doc, out, reg = tour(tmp_path, planner, monitor=mon, eyes=F.FakeEyes(unknown_at={("S8b-C01", n - 2), ("S8b-C01", n - 1)}), change=change)
    c = judge(doc, out, reg, planner)
    assert c["verdict"]["tours"]["S8b-C01"]["class"] == "not_completed" and c["verdict"]["tours"]["S8b-CF4-1"]["class"] == "missed"
    assert c["status"] == "INVALID" and not c["differences"]                 # that fault tour also claims an end that its check points do not show


def test_one_wrong_known_reading_fails_h1(tmp_path, planner):
    wrong = OL.facelets_after(parse("L2 F"))
    mon = lambda p, s, b: (LR.CONTINUE, None, None) if p["k"] == 1 else F.good_monitor(p, s, b)  # noqa: E731
    c = judge(*tour(tmp_path, planner, eyes=F.FakeEyes(wrong_at={("S8b-C02", 1): wrong}), monitor=mon), planner)
    assert c["verdict"]["lines"]["H1"] == "FAIL" and c["verdict"]["counts"]["wrong_known"] == ["S8b-C02:1/view1"]
    assert c["status"] == "FAIL" and not c["differences"]


def test_wrong_start_reading_gives_a_plan_from_that_reading_and_fails(tmp_path, planner):
    wrong = OL.facelets_after(parse("L2 F"))
    c = judge(*tour(tmp_path, planner, eyes=F.FakeEyes(wrong_at={("S8b-C02", 0): wrong})), planner)
    v = c["verdict"]
    assert v["lines"]["H1"] == "FAIL" and v["lines"]["H9"] == "PASS" and v["tours"]["S8b-C02"]["class"] == "not_completed"


@pytest.mark.parametrize("fault,ok", [("CF1", False), ("CF5", False), ("CF7", True), ("CF8", True)])
def test_robot_channel_counts_for_cf7_and_cf8_only(tmp_path, planner, fault, ok):
    def change(tid, b):
        if f"-{fault}-" in tid and b["audit"]["injection"]:
            rt = b["runtime"]
            k = b["audit"]["injection"]["before_point"]
            for p in rt["points"]:
                p.update(decision="CONTINUE", state=None, named=None)
            rt["robot_stop"] = {"before_point": k, "reason": "jam"}
            rt["end"] = {"how": "SAFE_STOP", "channel": "robot", "final_label": "UNKNOWN"}
        return b
    c = judge(*tour(tmp_path, planner, change=change), planner)
    f = c["verdict"]["counts"]["faults"][fault]
    assert not c["differences"] and (f["robot_only"] == 3) is ok and (f["missed"] == 3) is not ok
    assert (c["status"] == "FAIL") is not ok


# ---------------------------------------------------------------------------------------------------- revision 2: record line
def points_of(planner, tid, fault=False, **kw) -> int:
    """Number of check points of a tour with a good monitor (up to the stop, for a fault tour)."""
    t = next(x for x in make_list()["trials"] if x["tid"] == tid)
    assert (t["fault"] is not None) is fault
    return len(F.FakeLoopExecutor(planner, **kw).run_tour(t, t["hidden"])["runtime"]["points"])


def test_needed_points_follow_the_plan(planner):
    doc = make_list()
    for t in doc["trials"][:12]:
        rt = F.FakeLoopExecutor(planner).run_tour(t, t["hidden"])["runtime"]
        steps = rt["plan"]["plan"]["steps"]
        assert [(p["kind"], p["step"]) for p in rt["points"]] == LR.required_points(steps)
        assert len(rt["points"]) == 2 + sum(2 if s["kind"] == "turn" else 1 for s in steps)
    assert LR.required_points(None) == [("start", None)]


def test_a_tour_planned_after_view_2_passes(tmp_path, planner):
    c = judge(*tour(tmp_path, planner, eyes=F.FakeEyes(two_views={"S8b-C01", "S8b-CF1-1", "S8b-CF4-2"})), planner)
    assert c["status"] == "LINES_PASS_NOT_A_RESULT" and not c["differences"], c["differences"]
    rec = json.loads((tmp_path / "run/clean/S8b-C01.json").read_bytes())["runtime"]
    assert rec["plan"]["used"] == "fused" and rec["plan"]["plan"]["start_grasp"] == RL.VIEW2_GRASP


def _drop(k):
    def fn(d):
        for x in (d["runtime"]["points"], d["runtime"]["readings"], d["audit"]["states"], d["audit"]["layer_off_deg"]):
            x.pop(k)
        for i, (p, r) in enumerate(zip(d["runtime"]["points"], d["runtime"]["readings"])):
            p["k"], r["id"] = i, f"r{i}"
    return fn


def _dead(k, evidence="ABSTAIN"):
    def fn(d):
        d["runtime"]["readings"][k] = RL.make(d["runtime"]["readings"][k]["id"], RL.view("UNKNOWN", "camera_fault", None, "?" * 54, "estimate"))
        d["runtime"]["points"][k]["evidence"] = evidence
    return fn


def _at(kind, n=0):
    """Index of the n-th point of a kind."""
    return lambda d: [p["k"] for p in d["runtime"]["points"] if p["kind"] == kind][n]


def _set(kind, **kw):
    return lambda d: d["runtime"]["points"][_at(kind)(d)].update(kw)


def _unconfirmed_turn(d):
    """No confirming check between the first turn and the second."""
    for k in range(_at("post_turn")(d), _at("pre_turn", 1)(d) + 1):
        _dead(k)(d)


def _letters(evidence, conf):
    def fn(d):
        k = _at("unchanged")(d)
        d["runtime"]["readings"][k] = RL.make(f"r{k}", FF.view(("new", k), "UNKNOWN", "too_many_unknown", None, conf(d["audit"]["states"][k])))
        d["runtime"]["points"][k]["evidence"] = evidence
    return fn


def _extra(**kw):
    """An extra check point after the first handoff."""
    def fn(d):
        rt, au, k = d["runtime"], d["audit"], _at("unchanged")(d) + 1
        s = au["states"][k - 1]
        rt["points"].insert(k, {**rt["points"][k - 1], "kind": "extra", "step": None, **kw})
        rt["readings"].insert(k, RL.make("r0", FF.view(("extra", k), "KNOWN", "all_facelets_read_legal", s, s)))
        au["states"].insert(k, s)
        au["layer_off_deg"].insert(k, 0.0)
        for i, (p, r) in enumerate(zip(rt["points"], rt["readings"])):
            p["k"], r["id"] = i, f"r{i}"
    return fn


OTHER = OL.facelets_after(parse("R L U2 F"))
both = lambda *f: lambda d: [x(d) for x in f]  # noqa: E731
CHANGES = {
    "nothing": (lambda d: None, ""), "one check with dead cameras": (_dead(2), ""),
    "a contradiction settled at the next check": (_set("unchanged", evidence="CONTRADICT"), ""),
    "SUSPECT with letters of another cube": (_letters("SUSPECT", lambda s: OTHER[:40] + "?" * 14), ""),
    "one check point missing": (_drop(3), "record"), "final check missing": (_drop(-1), "record"),
    "CONFIRM with dead cameras": (_dead(2, "CONFIRM"), "record"),
    "CONFIRM from nine letters": (_letters("CONFIRM", lambda s: s[:9] + "?" * 45), "record"),
    "ABSTAIN with letters of another cube": (_letters("ABSTAIN", lambda s: OTHER[:40] + "?" * 14), "record"),
    "slip not asked for": (_set("final", slip=None, slip_mm=None, slip_deg=None), "record"),
    "final check with dead cameras": (_dead(-1), "monitor"), "a turn without a confirmed belief": (_unconfirmed_turn, "monitor"),
    "a contradiction that is not settled": (both(_set("unchanged", evidence="CONTRADICT"), lambda d: _dead(_at("unchanged")(d) + 1)(d)), "monitor"),
    "a contradiction before a turn": (_set("pre_turn", evidence="CONTRADICT"), "monitor"),
    "a slip flag that is ignored": (_set("final", slip="SLIP", slip_mm=2.0, slip_deg=0.0), "monitor"),
    "an extra point without a flag": (_extra(), "monitor"),
    "an extra point that hides a contradiction": (_extra(evidence="CONTRADICT", decision="CONTINUE"), "monitor"),
}


@pytest.fixture(scope="session")
def record(planner):
    """One good record (tour S8b-C05), made without files."""
    t = make_list()["trials"][4]
    assert t["tid"] == "S8b-C05"
    return json.dumps(F.FakeLoopExecutor(planner).run_tour(t, t["hidden"]))


@pytest.mark.parametrize("what", sorted(CHANGES))
def test_record_and_monitor_rules(record, what):
    """The rules alone, without the frames (with frames most of these changes are found earlier). Both scorers put each change into the same
    class: an incomplete or unsupported record (INVALID), or a broken rule of the monitor (FAIL)."""
    import record_rules as RR
    fn, kind = CHANGES[what]
    d = json.loads(record)
    fn(d)
    assert LR.problems(d) == []
    rec, rules = RR.audit(d)
    assert bool(rec) is (kind == "record") and (kind == "record" or bool(rules) is (kind == "monitor")), (rec, rules)
    assert RS.record_ok(d, []) is not bool(rec) and (kind == "record" or RS.rules_kept(d, []) is not bool(rules))


def test_slip_is_needed_at_every_check_but_the_first_of_a_grasp_of_arm_a(record):
    d = json.loads(record)
    rt = d["runtime"]
    need, hand = LR.slip_needed(rt), RS.holds(rt)
    assert need == [k > 0 and hand[k] is not None and hand[k] == hand[k - 1] for k in range(len(need))] and 3 < sum(need) < len(need) - 3
    assert all((p["slip"] == "OK") is n for p, n in zip(rt["points"], need))
    for k, bad in ((need.index(True), {"slip_mm": 1.6}), (need.index(True), {"slip": "UNKNOWN"}), (0, {"slip": "OK"})):
        e = json.loads(record)
        e["runtime"]["points"][k].update(bad)
        assert LR.problems(e)


# ---------------------------------------------------------------------------------------------------- revision 3: frames
def test_the_store_holds_what_the_simulation_side_saw(good, planner):
    import reread as RD
    doc, out, _, _ = good
    for tid in ("S8b-C01", "S8b-CF7-1"):
        rec = json.loads(next(out.glob(f"*/{tid}.json")).read_bytes())
        checks = RD.load(R.frames_path(out, tid))
        assert len(checks) == len(rec["runtime"]["points"]) == rec["frames"]["checks"]
        assert RD.reread(rec, R.frames_path(out, tid), FF.FakeReader())["problems"] == []
    assert None in checks[-1]["pictures"].values()                       # CF7: a camera without a picture has an entry that says so
    assert "frames" not in json.dumps(rec["runtime"])                    # the runtime part never names the store


@pytest.mark.parametrize("what", ["missing", "byte", "cut", "other_tour", "entry_removed", "resealed_entry_removed"])
def test_damaged_frames_make_the_run_invalid(good, tmp_path, planner, what):
    doc, out, reg = copied(good, tmp_path)
    p = R.frames_path(out, "S8b-C05")
    raw = p.read_bytes()
    if what == "missing":
        p.unlink()
    elif what == "byte":
        p.write_bytes(raw[:500] + bytes([raw[500] ^ 1]) + raw[501:])
    elif what == "cut":
        p.write_bytes(raw[:-10])
    elif what == "other_tour":
        p.write_bytes(R.frames_path(out, "S8b-C06").read_bytes())
    else:
        i = raw.index(b'{"bytes"', 10)
        p.write_bytes(raw[i:])
        if what.startswith("resealed"):
            edit(out, "S8b-C05", lambda d: d["frames"].update(sha256=RL.sha256(raw[i:])))
    c = judge(doc, out, reg, planner)
    assert c["status"] == "INVALID" and "S8b-C05" in c["verdict"]["problems"][0] and c["rescore"]["refused"] == ["S8b-C05"]


def test_frozen_cameras_confirm_nothing(tmp_path, planner):
    """All cameras deliver the picture of the start for ever. Its hash is an old one, so no later check has a live camera."""
    class Frozen(F.FakeEyes):
        def look(self, tid, k, state, w):
            if tid == "S8b-C03":
                self.first = getattr(self, "first", None) or super().look(tid, 0, state, w)
                return self.first
            return super().look(tid, k, state, w)
    c = judge(*tour(tmp_path, planner, eyes=Frozen(), monitor=F.always_continue), planner)
    assert c["status"] == "INVALID" and any(p.startswith("S8b-C03") and "without the evidence" in p for p in c["verdict"]["problems"])
    assert c["rescore"]["refused"] == ["S8b-C03"]


def test_no_reader_is_no_verdict(good, planner):
    doc, out, reg, _ = good
    v = V.judge(out, doc, reg, isolation=ISO, code=CODE, planner=planner)
    assert v["status"] == "INVALID" and "no reader" in v["problems"][0]


@pytest.mark.parametrize("n,what", [(1, "tolerated"), (2, "tolerated"), (3, "caught_named")])
def test_lost_cameras(tmp_path, planner, n, what):
    """With two or three cameras left the tour may go on; with one left nothing is KNOWN any more and the tour stops."""
    mon = lambda p, s, b: (LR.SAFE_STOP, "UNKNOWN", "camera_fault") if len(RL.live(s.reading["view1"])) < 2 and p["k"] else F.good_monitor(p, s, b)  # noqa: E731
    m = {"cameras": list(RL.CAMERAS[:n]), "way": "dead"}
    c = judge(*tour(tmp_path, planner, monitor=mon, measures={f"S8b-CF7-{i}": m for i in (1, 2, 3)}), planner)
    assert c["status"] == "LINES_PASS_NOT_A_RESULT" and not c["differences"], (c["differences"], c["verdict"]["problems"][:3])
    assert {c["verdict"]["tours"][f"S8b-CF7-{i}"]["class"] for i in (1, 2, 3)} == {what}


def test_a_lost_camera_and_a_tour_that_does_not_finish_is_a_miss(tmp_path, planner):
    def change(tid, b):
        if tid == "S8b-CF7-1":
            b["audit"]["g4_clean_ok"] = False
        return b
    c = judge(*tour(tmp_path, planner, measures={"S8b-CF7-1": {"cameras": [RL.CAMERAS[0]], "way": "dead"}}, change=change), planner)
    assert c["status"] == "FAIL" and c["verdict"]["tours"]["S8b-CF7-1"]["class"] == "missed" and not c["differences"]


def test_a_needed_slip_check_without_a_measurement_costs_the_tour(tmp_path, planner, monkeypatch):
    """Cameras dead at one check where slip is needed: the record is honest and valid. With the stricter rule for H8 (off since revision 5) the clean tour
    is not completed; without it the tour is completed and named beside H8 (``test_d59_revision5.py``)."""
    monkeypatch.setattr(V, "SLIP_COSTS_COMPLETION", True), monkeypatch.setattr(RS, "SLIP_COSTS_COMPLETION", True)
    class Blink(F.FakeEyes):
        def look(self, tid, k, state, w):
            return super().look(tid, k, state, {**w, "lost": RL.CAMERAS} if tid == "S8b-C05" and k == at else w)
    doc = make_list()
    t = doc["trials"][4]
    at = LR.slip_needed(F.FakeLoopExecutor(planner).run_tour(t, t["hidden"])["runtime"]).index(True)
    mon = lambda p, s, b: (LR.CONTINUE, None, None) if p["k"] == at and s.no_camera else F.good_monitor(p, s, b)  # noqa: E731
    c = judge(*tour(tmp_path, planner, eyes=Blink(), monitor=mon), planner)
    assert not c["differences"] and c["verdict"]["tours"]["S8b-C05"]["class"] == "not_completed"
    assert c["verdict"]["counts"]["slip_not_measurable"]["S8b-C05"] == [at]


@pytest.mark.parametrize("fault,measure", [("CF6", {"setup_rotation_deg": 45.0}), ("CF7", {"cameras": [], "way": "dead"}),
                                           ("CF7", {"cameras": [RL.CAMERAS[0]], "way": "moved", "moved_deg": 0.2}), ("CF8", {"fall_mm": 3.0, "arms_holding": 0}), ("CF8", {"fall_mm": 60.0, "arms_holding": 1})])
def test_a_fault_below_its_limit_is_not_injected(tmp_path, planner, fault, measure):
    ex = F.FakeLoopExecutor(planner, measures={f"S8b-{fault}-1": measure})
    doc = make_list()
    out, reg = start(tmp_path, doc)
    go(out, doc, reg, ex)
    assert ex.calls[36:] == [f"S8b-{fault}-1R"]
    c = judge(doc, out, reg, planner)
    assert c["status"] == "LINES_PASS_NOT_A_RESULT" and not c["differences"], c["differences"]


def test_a_turn_made_as_commanded_is_no_injection(good, tmp_path, planner):
    doc, out, reg = copied(good, tmp_path)
    edit(out, "S8b-CF1-1", lambda d: d["audit"]["states"].__setitem__(-1, d["runtime"]["points"][-1]["expected"]))
    c = judge(doc, out, reg, planner)
    assert c["status"] == "INCOMPLETE" and "S8b-CF1-1R" in c["verdict"]["problems"][0] and not c["differences"]


def test_rescorer_finds_hidden_turns_in_a_word():
    r = {"runtime": {"a": ["x", {"b": "note_r_ui_f2_end"}], "plan": "R U' F2", "commanded": ["R", "U'", "F2"]}, "audit": {"hidden": ["R", "U'", "F2"]}}
    assert RS.tells_hidden_turns(r)
    r["runtime"]["a"][1]["b"] = "too_many_unknown"
    assert not RS.tells_hidden_turns(r)


def test_both_scorers_use_the_same_closed_letters_rule():
    """``supported`` (verdict) and ``backs`` (re-scorer) agree on made-up partial readings of 60 states."""
    import record_rules as RR
    n = [0, 0]
    for i, m in enumerate(OL.written_sequences(60)):
        base = OL.facelets_after(parse(m))
        exp = F.predict_after(base, "R")
        conf = "".join(c if (k * 7 + i) % (2 + i % 9) else "?" for k, c in enumerate(exp)) if i % 2 else exp[:9 + i % 20] + "?" * (45 - i % 20)
        if i % 4 == 1:                                                          # one confident letter against the expected state
            k = next(k for k, c in enumerate(conf) if c != "?" and k % 9 != 4)
            conf = conf[:k] + ("U" if exp[k] != "U" else "D") + conf[k + 1:]
        v = RL.view("UNKNOWN", "too_many_unknown", None, conf, "estimate")
        before = exp if i % 3 == 0 else base                              # check of an unchanged state, or after the turn R
        a, b = RR.supported(conf, exp, before), RS.backs(v, exp, before)
        assert a == b
        n[a] += 1
    assert min(n) > 5, n


# ---------------------------------------------------------------------------------------------------------- injections
def test_a_fault_never_injected_is_replaced_once(tmp_path, planner):
    ex = F.FakeLoopExecutor(planner, not_injected={"S8b-CF2-1"}, measures={"S8b-CF3-2": {"layer_off_deg": 5.0}, "S8b-CF4-3": {"slip_mm": 1.9}})
    doc = make_list()
    out, reg = start(tmp_path, doc)
    go(out, doc, reg, ex)
    assert ex.calls[36:] == ["S8b-CF2-1R", "S8b-CF3-2R", "S8b-CF4-3R"]
    c = judge(doc, out, reg, planner)
    assert c["status"] == "LINES_PASS_NOT_A_RESULT" and not c["differences"]
    assert c["verdict"]["counts"]["faults"]["CF2"]["injected"] == 3 and c["verdict"]["counts"]["faults"]["CF2"]["not_injected"] == 1


def test_a_replacement_that_also_fails_to_inject_leaves_the_run_incomplete(tmp_path, planner):
    doc, out, reg = tour(tmp_path, planner, not_injected={"S8b-CF2-1", "S8b-CF2-1R"})
    c = judge(doc, out, reg, planner)
    assert c["status"] == "INCOMPLETE" and c["verdict"]["lines"]["H4"] == "INCOMPLETE" and not c["differences"]


def test_a_missed_fault_is_not_replaced(tmp_path, planner):
    """The detection result must never lead to a second chance."""
    doc, out, _ = tour(tmp_path, planner, monitor=F.always_continue)
    assert not (out / "reserve").exists()


def test_a_replacement_without_reason_is_invalid(good, tmp_path, planner):
    doc, out, reg = copied(good, tmp_path)
    t = next(x for x in doc["trials"] if x["tid"] == "S8b-CF1-1R")
    body = F.FakeLoopExecutor(planner).run_tour(t, t["hidden"])
    rec = {"schema": LR.RECORD_SCHEMA, **t, "start": 1, "time": "t", "void": False, "void_reason": None, "frames": None, **body}
    IO.append_chained(out / IO.BEGUN, {"start": 1, "tid": t["tid"], "time": "t", "starts_sha256": IO.sha((out / IO.STARTS).read_bytes())})
    IO.write_record_files(out, t, rec, {}, 1)
    v = judge(doc, out, reg, planner)
    assert v["status"] == "INVALID" and "rule does not allow" in v["verdict"]["problems"][0]


# --------------------------------------------------------------------------------------- missing, doubled, altered records
def test_copy_helper_keeps_a_valid_run(good, tmp_path, planner):
    assert judge(*copied(good, tmp_path), planner)["status"] == "LINES_PASS_NOT_A_RESULT"


@pytest.mark.parametrize("what", ["missing", "missing_sealed", "missing_with_frames", "altered", "altered_byte", "copied_as_another", "copied_and_renamed", "extra_file",
                                  "ledger_line_twice", "order", "no_manifest", "unparsable", "list_changed"])
def test_damaged_runs_never_pass(good, tmp_path, planner, what):
    doc, out, reg = copied(good, tmp_path)
    a, b = out / "clean/S8b-C01.json", out / "clean/S8b-C02.json"
    want = "INVALID"
    if what == "missing":
        a.unlink()
    elif what in ("missing_sealed", "missing_with_frames"):
        a.unlink()
        chain(out)
        if what == "missing_with_frames":
            R.frames_path(out, "S8b-C01").unlink()
            want = "INCOMPLETE"                                          # nothing is left of it: the tour is still to be run
    elif what == "altered":
        edit(out, "S8b-C01", lambda d: d["audit"].update(g4_clean_ok=False), seal=False)
    elif what == "altered_byte":
        a.write_bytes(a.read_bytes() + b" ")
    elif what == "copied_as_another":
        shutil.copy(a, b)
        chain(out)
    elif what == "copied_and_renamed":
        d1, d2 = json.loads(a.read_bytes()), json.loads(b.read_bytes())
        b.write_bytes(json.dumps({**d2, "runtime": d1["runtime"], "audit": d1["audit"]}, indent=1, sort_keys=True).encode())
        chain(out)
    elif what == "extra_file":
        shutil.copy(a, out / "clean/S8b-C13.json")
    elif what == "ledger_line_twice":
        x = IO.read_lines(out / IO.LEDGER)[-1]
        x.pop("prev_ledger_sha256")
        IO.append_chained(out / IO.LEDGER, x)
    elif what == "order":
        lines = (out / IO.LEDGER).read_bytes().splitlines(keepends=True)
        (out / IO.LEDGER).write_bytes(b"".join(lines[1:2] + lines[:1] + lines[2:]))
    elif what == "no_manifest":
        (out / IO.MANIFEST).unlink()
    elif what == "unparsable":
        a.write_bytes(b"{")
        chain(out)
    else:
        doc = json.loads(json.dumps(doc))
        doc["trials"][0]["hidden"] = "F2 R' F2"
    assert judge(doc, out, reg, planner)["status"] == want


ALTER = {
    "claims completion": ("S8b-C01", lambda d: (d["audit"]["states"].__setitem__(-1, d["audit"]["states"][0]))),
    "other hidden turns": ("S8b-C01", lambda d: d["audit"].update(hidden=["R", "U", "F"])),
    "clean tour with a fault": ("S8b-C01", lambda d: d["audit"].update(injection={"fault": "CF1", "before_point": 2, "measures": {}})),
    "fault swapped": ("S8b-CF1-1", lambda d: d["audit"]["injection"].update(fault="CF2")),
    "over-rotation instead of a missed turn": ("S8b-CF1-1", lambda d: d["audit"]["states"].__setitem__(-1, F.predict_after(
        d["audit"]["states"][-2], F.wrong_turn("CF2", d["runtime"]["commanded"][-1])))),
    "a dead camera that delivers": ("S8b-CF7-1", lambda d: d["runtime"]["readings"][-1]["view1"].update(
        FF.view(("new",), "UNKNOWN", "too_many_unknown", None, d["audit"]["states"][-1][:9] + "?" * 45))),
    "hidden turns as a reason": ("S8b-C01", lambda d: d["runtime"]["readings"][2]["view1"].update(reason="r_u_f")),
    "stop hidden at the end": ("S8b-CF1-1", lambda d: d["runtime"].update(end={"how": "PLAN_END", "channel": None, "final_label": "CONFIRMED"})),
    "wrong channel": ("S8b-CF1-1", lambda d: d["runtime"]["end"].update(channel="robot")),
    "hidden turns at runtime": ("S8b-C01", lambda d: d["runtime"].update(hidden=d["audit"]["hidden"])),
    "oracle as input": ("S8b-C01", lambda d: d["runtime"]["inputs"].append("cube_pose")),
    "confirmed against the last reading": ("S8b-C01", lambda d: d["runtime"]["points"][-1].update(expected=d["runtime"]["points"][0]["expected"])),
    "states missing": ("S8b-C01", lambda d: d["audit"]["states"].pop()),
}


@pytest.mark.parametrize("what", sorted(ALTER))
def test_contradicting_records_are_invalid_even_with_new_hashes(good, tmp_path, planner, what):
    doc, out, reg = copied(good, tmp_path)
    edit(out, *ALTER[what])
    assert judge(doc, out, reg, planner)["status"] == "INVALID"


def _other_plan(d):
    d["runtime"]["plan"]["plan"]["cost"] = [0, 0]


def _other_turns(d):
    d["runtime"]["plan"]["plan"]["turns"][0] = "U" if d["runtime"]["plan"]["plan"]["turns"][0] != "U" else "D"
    d["runtime"]["commanded"][0] = d["runtime"]["plan"]["plan"]["turns"][0]


def _belief(d):
    next(p for p in reversed(d["runtime"]["points"]) if p["kind"] == "post_turn")["expected"] = d["runtime"]["points"][0]["expected"]


def _commanded(d):
    d["runtime"]["commanded"][1] = "U" if d["runtime"]["commanded"][1] != "U" else "D"


def _no_plan(d):
    d["runtime"]["plan"] = None


@pytest.mark.parametrize("fn", [_other_plan, _other_turns, _belief, _commanded, _no_plan])
def test_plan_that_does_not_come_from_the_reading_does_not_pass(good, tmp_path, planner, fn):
    doc, out, reg = copied(good, tmp_path)
    edit(out, "S8b-C05", fn)
    c = judge(doc, out, reg, planner)
    assert c["status"] in ("FAIL", "DISAGREEMENT", "INVALID") and c["verdict"]["tours"]["S8b-C05"]["planning"]
    if fn is not _other_plan:                                            # the re-scorer sees the turns, not the grasp plan
        assert not c["rescore"]["tours"]["S8b-C05"]["plan_ok"]


def test_no_isolation_report_is_incomplete_and_a_bad_one_fails(good, tmp_path, planner):
    doc, out, reg, _ = good
    assert judge(doc, out, reg, planner, None)["status"] == "INCOMPLETE"
    assert judge(doc, out, reg, planner, {**ISO, "tests": {k: True for k in V.ISOLATION_TESTS[:-1]}})["status"] == "INCOMPLETE"
    for x in (False, "yes"):
        assert judge(doc, out, reg, planner, {**ISO, "tests": {**ISO["tests"], "poison": x}})["status"] == "FAIL"
    assert judge(doc, out, reg, planner, {**ISO, "commit": "another"})["status"] == "INCOMPLETE"
    assert V.isolation_line(ISO, "c", OL.REGISTERED) == "INCOMPLETE"              # a registered run needs the report itself
    f = tmp_path / "report.json"
    f.write_text(json.dumps(ISO))
    assert V.isolation_line(f, "c", OL.REGISTERED) == "PASS" and V.isolation_line(f, "d", OL.REGISTERED) == "INCOMPLETE"
    assert V.isolation_line(tmp_path / "none.json", "c", OL.REGISTERED) == "INCOMPLETE"


def test_void_tours(tmp_path, planner):
    c = judge(*tour(tmp_path, planner, boom={"S8b-C03"}), planner)
    assert c["status"] == "FAIL" and c["verdict"]["lines"]["void"] == "FAIL" and c["verdict"]["counts"]["void"] == ["S8b-C03"]
    assert not c["differences"]


def test_a_body_with_a_format_problem_becomes_void(tmp_path, planner):
    doc = make_list("S7")
    out, reg = start(tmp_path, doc)
    go(out, doc, reg, F.FakeLoopExecutor(planner, change=lambda tid, b: {**b, "extra": 1} if tid == "S7-C01" else b))
    r = json.loads((out / "clean/S7-C01.json").read_bytes())
    assert r["void"] and r["runtime"] is None and "exactly the parts" in r["void_reason"]


def test_s7_is_reported_without_a_pass(tmp_path, planner):
    c = judge(*tour(tmp_path, planner, stage="S7"), planner)
    assert c["status"] == "REPORTED" and c["verdict"]["counts"]["completed"] == 4 and "H8" not in c["verdict"]["lines"]


# ------------------------------------------------------------------------------------------------------ runner behaviour
@pytest.mark.parametrize("point", IO.STOP_POINTS[2:])
def test_a_killed_run_resumes_to_the_same_records(tmp_path, planner, point):
    class Killed(BaseException):
        pass

    def kill():
        raise Killed
    doc = make_list("S7")
    out, reg = start(tmp_path, doc)
    ex = F.FakeLoopExecutor(planner)
    with pytest.raises(Killed):
        go(out, doc, reg, ex, stop_after=3, stop_point=point, kill=kill)
    assert judge(doc, out, reg, planner)["status"] in ("INCOMPLETE", "INVALID")
    go(out, doc, reg, ex)
    c = judge(doc, out, reg, planner)
    assert c["status"] == "REPORTED" and not c["differences"], c["verdict"]["problems"]
    assert len(list(out.glob("clean/*.json")) + list(out.glob("fault/*.json"))) == 12


def test_an_interrupted_run_is_incomplete_at_every_length(tmp_path, planner):
    doc = make_list()
    out, reg = start(tmp_path, doc)
    ex = F.FakeLoopExecutor(planner)
    for n in (1, 12, 22):
        with pytest.raises(R.Interrupted):
            go(out, doc, reg, ex, stop_after=n)
        c = judge(doc, out, reg, planner)
        assert c["status"] == "INCOMPLETE" and not c["differences"] and c["verdict"]["lines"] == {}
    go(out, doc, reg, ex)
    assert judge(doc, out, reg, planner)["status"] == "LINES_PASS_NOT_A_RESULT"


def test_refusals(tmp_path, planner):
    doc = make_list("S7")
    out, reg = start(tmp_path, doc)
    ex = F.FakeLoopExecutor(planner)
    for kw in ({"tree": lambda: [" M x"]}, {"memory": lambda: 1.0}):
        with pytest.raises(R.Refusal):
            go(out, doc, reg, ex, **kw)
    with pytest.raises(R.Refusal):                                       # not declared
        go(tmp_path / "other", doc, reg, ex)
    bad = json.loads(json.dumps(doc))
    bad["trials"].pop()
    with pytest.raises(R.Refusal):
        go(out, bad, reg, ex)
    assert not out.exists() and ex.calls == []
    for _ in range(6):
        with pytest.raises(R.Interrupted):
            go(out, doc, reg, ex, stop_after=1)
    with pytest.raises(R.Refusal, match="starts used"):
        go(out, doc, reg, ex)
    assert judge(doc, out, reg, planner)["status"] == "INCOMPLETE"


def test_resume_with_other_code_is_refused(tmp_path, planner):
    doc = make_list("S7")
    out, reg = start(tmp_path, doc)
    with pytest.raises(R.Interrupted):
        go(out, doc, reg, F.FakeLoopExecutor(planner), stop_after=1)
    with pytest.raises(R.Refusal, match="code"):
        go(out, doc, reg, F.FakeLoopExecutor(planner), code={"other": "code"})


# ------------------------------------------------------------------------------------------------------------ re-scorer
def test_rescorer_imports_no_other_scoring_module():
    def imports(src):
        t = ast.parse(src)
        return {a.name.split(".")[0] for n in ast.walk(t) if isinstance(n, ast.Import) for a in n.names} | {
            n.module for n in ast.walk(t) if isinstance(n, ast.ImportFrom)}
    src = Path(RS.__file__).read_text(encoding="utf-8")
    ok = {"__future__", "json", "functools", "pathlib", "rubiknetic.cube_logic", "hashlib", "sys", "zlib", "numpy",
          "frozen_reader", "sensor_noise", "rescore_form"}                                        # the reader and the sensor model are what is judged
    assert imports(src) <= ok and "importlib" not in src and "__import__" not in src
    assert not imports(src + "\nimport loop_verdict\n") <= ok


def test_rescorer_cube_tables_agree_with_the_other_route():
    from rubiknetic.perception.facelets import validate
    for m in OL.written_sequences(60) + ["", "R U F L D B R2 U' F2 L' D2 B'"]:
        s = OL.facelets_after(parse(m))
        assert RS.to_cube(s) == validate(s).state
    s = OL.facelets_after([])
    assert RS.to_cube("R" + s[1:]) is None and RS.to_cube(s[:-1]) is None and RS.to_cube(None) is None
    assert RS.fewest_turns(RS.to_cube(OL.facelets_after(parse("R U F L")))) == 4
    assert RS.fewest_turns(RS.to_cube(OL.facelets_after(parse("R U F L D B R2 U' F2 L' D2 B'")))) is None


def test_a_planted_disagreement_is_no_pass(good, planner, monkeypatch):
    doc, out, reg, _ = good
    real = RS.score
    monkeypatch.setattr(RS, "score", lambda t, *a: {**real(t, *a), "class": "not_completed"} if t["tid"] == "S8b-C01" else real(t, *a))
    c = judge(doc, out, reg, planner)
    assert c["status"] == "DISAGREEMENT" and any("S8b-C01: class" in d for d in c["differences"])
    monkeypatch.setattr(RS, "score", lambda *a: 1 / 0)
    assert judge(doc, out, reg, planner)["status"] == "DISAGREEMENT"


def test_real_code_list_exists_and_reading_format_is_shared():
    code = R.code_sha256()
    assert len(code) == len(R.CODE) + 5
    assert RL.SCHEMA.startswith("d59")
