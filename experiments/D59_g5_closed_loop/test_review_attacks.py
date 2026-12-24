"""Independent review of D59 and D47 step 18 (2026-12-23): attack cases written by the reviewer (made-up data; MuJoCo blocked).

Each test states what SHOULD hold. A strict xfail marks an attack that gets through today; it turns into an error as soon as the code is
fixed. Findings: REVIEW_D59_STEP18_INDEPENDENT.md.
Changed on 2026-12-23 by the author of D59 (revision 2): 18 of 22 marks removed after the fixes, and the attacks written in the new record format.
No attack was made weaker; A2 got a second variant. Revision 3 (same day): the attacks were moved to the format with saved frames; an incomplete
record now reads INVALID instead of FAIL. C1 is judged on the detector, because the option it used is gone. 
Revision 7 (2026-12-24): C4 and C5 closed by a rule: no comparison across a move of the gripper. C4 is unchanged. C5 asked for a right measure across the carry, which
no code can give; it now asks what the detector says: no slip after the carry, OK while the cube stays, and SLIP for 1.6 mm after it. Still open: B1.
Run: PYTHONPATH=src python -B -m pytest -p no:cacheprovider experiments/D59_g5_closed_loop/test_review_attacks.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
D47 = HERE.parent / "D47_g5_perception"
for p in (HERE, HERE / "tests", D47):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
_s = importlib.util.spec_from_file_location("d59_tests_conftest", HERE / "tests/conftest.py")      # speed-up of the author's tests
_s.loader.exec_module(importlib.util.module_from_spec(_s))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

import camera_planner as CP  # noqa: E402
import fake_loop_executor as F  # noqa: E402
import loop_monitor as L  # noqa: E402
import loop_runner as R  # noqa: E402
import offline_list as OL  # noqa: E402
import offline_run as OR  # noqa: E402
import offline_verdict as OV  # noqa: E402
import reading_log as RL  # noqa: E402
import slip_interface as SI  # noqa: E402
import test_d59_loop as T  # noqa: E402
import test_d59_monitor as TM  # noqa: E402
import test_d59_offline_run as TO  # noqa: E402
from d59_made_up import full_list, h, known, readings_for, unknown  # noqa: E402
from rubiknetic.cube_logic import parse  # noqa: E402
from rubiknetic.g5_motion import monitor as M  # noqa: E402
from rubiknetic.g5_motion.schedule import world_states  # noqa: E402

GOOD = "LINES_PASS_NOT_A_RESULT"


def hole(finding):
    return pytest.mark.xfail(strict=True, reason=finding)


@pytest.fixture(scope="session")
def planner():
    return CP.PlanFromReading()


def st(moves):
    return OL.facelets_after(parse(moves))


def refused(c, why):
    """Refused for the reason of the attack, by the verdict and the re-scorer alike."""
    said = json.dumps([c["verdict"]["problems"], c["verdict"]["counts"]])
    assert c["status"] in ("FAIL", "INVALID") and c["rescore"]["status"] == c["status"] and why in said, (c["status"], c["differences"], said[:600])


def keep_points(b, keep):
    """Removes check points with their readings and audited states, and numbers the rest again."""
    rt, au = b["runtime"], b["audit"]
    ks = [k for k, p in enumerate(rt["points"]) if keep(k, p)]
    rt["points"] = [{**rt["points"][k], "k": i} for i, k in enumerate(ks)]
    rt["readings"] = [rt["readings"][k] for k in ks]
    for i, d in enumerate(rt["readings"]):
        d["id"] = f"r{i}"                                                      # the left-out check leaves no gap
    for x in ("states", "layer_off_deg"):
        au[x] = [au[x][k] for k in ks]
    return b


def blind_after_start(b, evidence):
    """No camera sees anything after the first reading; the runtime still writes CONFIRMED. ``evidence``: the class it logs at each check."""
    for k in range(1, len(b["runtime"]["points"])):
        b["runtime"]["readings"][k] = RL.make(f"r{k}", RL.view("UNKNOWN", "camera_fault", None, "?" * 54, "estimate", {}))
        b["runtime"]["points"][k].update(decision="RECHECK", slip="UNKNOWN", slip_mm=None, slip_deg=None, evidence=evidence)
    return b


# ------------------------------------------------------------------------------------------------ closed loop: record content
def test_a_wrong_known_reading_cannot_be_left_out(tmp_path, planner):
    """The camera reads a wrong state at check point 3 and the tour goes on. The executor does not log that check point."""
    eyes = F.FakeEyes(wrong_at={("S8b-C01", 3): st("L2 F")})
    mon = lambda p, s, b: (F.LR.CONTINUE, None, None) if p["k"] == 3 else F.good_monitor(p, s, b)  # noqa: E731
    change = lambda tid, b: keep_points(b, lambda k, p: k != 3) if tid == "S8b-C01" else b  # noqa: E731
    refused(T.judge(*T.tour(tmp_path, planner, eyes=eyes, monitor=mon, change=change), planner), "a needed check point is missing")


def test_clean_tours_without_any_check_after_a_turn_do_not_complete(tmp_path, planner):
    change = lambda tid, b: keep_points(b, lambda k, p: p["kind"] in ("start", "final")) if "-C0" in tid or "-C1" in tid else b  # noqa: E731
    refused(T.judge(*T.tour(tmp_path, planner, change=change), planner), "a needed check point is missing")


@pytest.mark.parametrize("evidence", ["CONFIRM", "ABSTAIN"])
def test_confirmed_needs_evidence(tmp_path, planner, evidence):
    """All 12 clean tours: cameras dead after the first reading, every decision RECHECK, final label CONFIRMED."""
    change = lambda tid, b: blind_after_start(b, evidence) if "-C0" in tid or "-C1" in tid else b  # noqa: E731
    c = T.judge(*T.tour(tmp_path, planner, change=change), planner)
    assert c["verdict"]["counts"]["completed"] == 0
    refused(c, "is not what the frames give")


def test_known_readings_need_images(tmp_path, planner):
    def change(tid, b):
        for d in b["runtime"]["readings"]:
            for v in ("view1", "view2", "fused"):
                if d[v] and v != "fused":
                    d[v]["cameras"] = dict.fromkeys(RL.CAMERAS)              # the 54 letters stay
        b["runtime"]["plan"] = planner.run(RL.canonical(b["runtime"]["readings"][0]))
        return b
    refused(T.judge(*T.tour(tmp_path, planner, change=change), planner), '"void": ["S8b-C01"')


def test_one_image_cannot_show_two_states(tmp_path, planner):
    """A frozen camera: every check point of a tour carries the same image hash, but the readings differ."""
    def change(tid, b):
        if "-CF7-" in tid:                                                   # there the cameras are dead: another contradiction
            return b
        for d in b["runtime"]["readings"]:
            for c, x in d["view1"]["cameras"].items():
                x["sha256"] = h(tid, c)
        b["runtime"]["plan"] = planner.run(RL.canonical(b["runtime"]["readings"][0]))
        return b
    refused(T.judge(*T.tour(tmp_path, planner, change=change), planner), "shows an image that was already used")


def test_a_known_reading_of_a_half_turned_layer_fails_h1_at_every_check_point(tmp_path, planner):
    """CF3: UNKNOWN at the first check after the fault, a KNOWN reading at the second while the layer still stands at 25 degrees. (Revision 3: made
    by the simulation side and the monitor of the fake executor, so that the pictures show it too.)"""
    k = T.points_of(planner, "S8b-CF3-1", fault=True)                              # number of the first check after the last one of the caught tour

    def mon(p, s, b):
        if not s.layer_off:
            return F.good_monitor(p, s, b)
        return (F.LR.RECHECK, None, None) if p["kind"] == "post_turn" else (F.LR.SAFE_STOP, "UNKNOWN", None)
    c = T.judge(*T.tour(tmp_path, planner, eyes=F.FakeEyes(through_layer={("S8b-CF3-1", k)}), monitor=mon), planner)
    assert c["verdict"]["tours"]["S8b-CF3-1"]["class"] == "caught_unknown" and c["verdict"]["lines"]["H1"] == "FAIL"
    assert c["verdict"]["counts"]["wrong_known"] == [f"S8b-CF3-1:{k}/view1"] and not c["differences"]


class Relabel(F.FakeLoopExecutor):
    """Makes another fault than the registered one and writes the registered name into the audit part."""
    real = {}

    def run_tour(self, t, hidden):
        b = super().run_tour({**t, "fault": self.real.get(t["fault"], t["fault"])}, hidden)
        if b["audit"]["injection"]:
            b["audit"]["injection"]["fault"] = t["fault"]
        return b


def test_the_injected_fault_must_be_the_registered_kind(tmp_path, planner):
    """CF1 (missed), CF2 (over-rotated) and CF5 (wrong layer) leave different audited states, so the kind can be checked."""
    ex = Relabel(planner)
    ex.real = {"CF1": "CF2", "CF5": "CF2"}
    doc = T.make_list()
    out, reg = T.start(tmp_path, doc)
    T.go(out, doc, reg, ex)
    c = T.judge(doc, out, reg, planner)
    assert c["status"] == "INVALID" and any("another fault than the registered one" in p for p in c["verdict"]["problems"])


def test_a_camera_fault_needs_a_measure(tmp_path, planner):
    """CF7 'injected' with no measure, while the camera goes on reading the right state; the monitor stops for no reason."""
    class NoFault(F.FakeLoopExecutor):
        def run_tour(self, t, hidden):
            if t["fault"] != "CF7":
                return super().run_tour(t, hidden)
            old, turns = self.monitor, []

            def for_no_reason(p, s, b):
                turns.extend([1] if p["kind"] == "post_turn" else [])
                return (F.LR.SAFE_STOP, "UNKNOWN", None) if len(turns) == 2 else old(p, s, b)
            self.monitor = for_no_reason
            b = super().run_tour({**t, "fault": None}, hidden)
            self.monitor = old
            b["audit"]["injection"] = {"fault": "CF7", "before_point": len(b["runtime"]["points"]) - 1, "measures": {}}
            return b
    doc = T.make_list()
    out, reg = T.start(tmp_path, doc)
    T.go(out, doc, reg, NoFault(planner))
    c = T.judge(doc, out, reg, planner)
    assert c["status"] == "INCOMPLETE" and c["verdict"]["counts"]["faults"]["CF7"]["injected"] == 0, c["verdict"]["problems"][:3]


@pytest.mark.parametrize("where", ["reading_reason", "stop_reason"])
def test_hidden_turns_in_a_runtime_text_field_are_found(tmp_path, planner, where):
    def change(tid, b):
        if where == "reading_reason" and tid == "S8b-C01":
            b["runtime"]["readings"][0]["view1"]["reason"] = "hidden_" + "_".join(b["audit"]["hidden"]).lower().replace("'", "i")
            b["runtime"]["plan"] = planner.run(RL.canonical(b["runtime"]["readings"][0]))
        if where == "stop_reason" and tid == "S8b-CF8-1":
            b["runtime"]["robot_stop"]["reason"] = "scramble was " + " ".join(b["audit"]["hidden"])
        return b
    refused(T.judge(*T.tour(tmp_path, planner, change=change), planner), "S8b-C")


def test_a_tour_that_was_started_twice_is_reported(tmp_path, planner):
    """OSError gives no record. An executor that raises it after a bad tour gets a new try, and the verdict says nothing."""
    class Again(F.FakeLoopExecutor):
        tries = 0

        def run_tour(self, t, hidden):
            if t["tid"] == "S8b-CF4-1" and self.tries < 2:
                self.tries += 1
                raise OSError("the tour went badly")
            return super().run_tour(t, hidden)
    doc = T.make_list()
    out, reg = T.start(tmp_path, doc)
    ex = Again(planner)
    for _ in range(2):
        with pytest.raises(R.Interrupted):
            T.go(out, doc, reg, ex)
    T.go(out, doc, reg, ex)
    c = T.judge(doc, out, reg, planner)
    assert c["status"] == GOOD                                              # allowed by plan section 5.3 ...
    v = {k: x for k, x in c["verdict"].items() if k != "tours"}
    assert "S8b-CF4-1" in json.dumps(v)                                     # ... but it has to be said


def test_robots_that_always_stop_or_always_go_on_fail_in_every_stage_order(tmp_path, planner):
    """Own dummies: stops at the first check after the start; stops at every UNKNOWN only; never stops and hides nothing."""
    def second(p, s, b):
        return (F.LR.SAFE_STOP, "UNKNOWN", None) if p["k"] == 1 else (F.LR.CONTINUE, None, None)

    def unknown_only(p, s, b):
        return (F.LR.SAFE_STOP, "UNKNOWN", None) if RL.choose(s.reading).state is None else (F.LR.CONTINUE, None, None)
    for i, mon in enumerate((second, unknown_only, F.always_continue)):
        d = tmp_path / str(i)
        d.mkdir()
        assert T.judge(*T.tour(d, planner, monitor=mon), planner)["status"] == "FAIL"


# --------------------------------------------------------------------------------------------------------- one logged reading
def stops(planner, d):
    return planner.run(RL.canonical(d))["action"] == "SAFE_STOP"


def test_a_fused_reading_against_a_confident_letter_of_view1_gives_no_plan(planner):
    a, b = st("R U F"), st("L D B")
    assert stops(planner, RL.make("r1", unknown(a, missing=10), unknown(b, tag="2"), known(b, "f", "fused")))


def test_a_fused_reading_against_a_known_view2_gives_no_plan(planner):
    a, b = st("R U F"), st("L D B")
    assert stops(planner, RL.make("r1", unknown(b), known(a, "2"), known(b, "f", "fused")))


def test_a_known_reading_without_one_confident_letter_gives_no_plan(planner):
    """The estimator completes at most 8 facelets by legality; the log accepts 54 of 54."""
    assert stops(planner, RL.make("r1", known(st("R U F"), missing=54)))


def test_unknown_with_a_state_two_known_states_and_foreign_letters_are_refused(planner):
    s = st("R U F")
    for v in ({**unknown(s), "state": s}, {**known(s), "label": "known"}, {**known(s), "confident": "X" * 54}, {**known(s), "state": [s]}):
        d = {"schema": RL.SCHEMA, "id": "r1", "view1": v, "view2": None, "fused": None}
        assert planner.run(RL.canonical(d))["reason"].startswith("malformed_reading")


# ----------------------------------------------------------------------------------------------------- offline planning test
@pytest.fixture
def fast(monkeypatch, planner):
    monkeypatch.setattr(OR, "start_worker", TO.in_process(planner))


@pytest.mark.parametrize("images", ["none", "one"])
def test_sixty_states_need_sixty_sets_of_images(fast, tmp_path, images):
    lst = full_list()
    rd = readings_for(lst)
    for d in rd:
        for v in ("view1", "view2", "fused"):
            if d[v] and v != "fused":
                d[v]["cameras"] = {c: None if images == "none" else {**x, "sha256": h("one picture")} for c, x in d[v]["cameras"].items()}
    v = OV.judge(TO.make(tmp_path / "r", lst, None, rd))
    assert v["status"] == "FAIL" and v["lines"]["images" if images == "one" else "void"] == "FAIL"


def test_always_unknown_and_shifted_readings_fail_offline(fast, tmp_path):
    lst = full_list()
    assert OV.judge(TO.make(tmp_path / "u", lst, None, readings_for(lst, 60)))["status"] == "FAIL"
    rd, lab = readings_for(lst, 0), OL.labels(lst)["labels"]
    ids = sorted(lab)
    rd = [RL.make(i, known(lab[ids[(k + 1) % 60]])) for k, i in enumerate(ids)]            # every reading belongs to the next state
    v = OV.judge(TO.make(tmp_path / "s", lst, None, rd))
    assert v["status"] == "FAIL" and len(v["counts"]["wrong_known_readings"]) == 60


# --------------------------------------------------------------------------------------------------------------- slip
def carries():
    """World rotations of the carries in the compiled plans."""
    out = {}
    for p in TM.PLANS:
        for s in json.loads(p.read_text())["steps"]:
            if s["kind"] == "reorient":
                Q = np.array(s["R_after"]) @ np.array(s["R_before"]).T
                out[Q.round().astype(int).tobytes()] = Q
    return list(out.values())


def pose(dx_mm=0.0):
    return np.eye(3), np.array([dx_mm * 1e-3, 0, 0])


def drive(seq, detector=None):
    """``seq``: (images, movement in mm or None). Real step-18 detector behind the D59 monitor."""
    mon = L.LoopMonitor(detector or SI.Step18Detector())
    mon.new_grasp(0, "A")
    out = []
    for k, (im, mm) in enumerate(seq):
        cp = TM.cp_(k)
        out.append(mon.step(cp, TM.see(TM.SOLVED, cp), SI.SlipPoint(0, "A", pose(), None if mm is None else pose(mm), im)))
        if out[-1] == M.SAFE_STOP:
            break
    return out, mon


def test_real_detector_and_monitor_together_in_the_default_setting():
    out, mon = drive([(("a",), 0), (("b",), 1.0), (("c",), 2.0), (("d",), 2.0)])
    assert out == [M.CONTINUE, M.CONTINUE, M.RECHECK, M.SAFE_STOP] and mon.stopped["named"] == "slip"
    for second in (None, 0.5):
        out, mon = drive([(("a",), 0), (("c",), 2.0), (("d",), second)])
        assert out[-1] == M.SAFE_STOP and mon.stopped["named"] is None and mon.final_label == "UNKNOWN"


def test_the_real_detector_answers_every_step_also_after_a_flag():
    """Flag, back below the limits, later a real slip seen twice. The hidden pending rule of slip.py answered 'stopped', read as UNKNOWN.
    An OK no longer clears a flag (decision), so the monitor itself stops at the third check."""
    seq = [(("a",), 0), (("b",), 2.0), (("c",), 0.5), (("d",), 2.5), (("e",), 2.5)]
    d = SI.Step18Detector()
    d.new_grasp(0, "A")
    assert [d.step(SI.SlipPoint(0, "A", pose(), pose(mm), im)) for im, mm in seq] == [SI.UNKNOWN, SI.SLIP, SI.OK, SI.SLIP, SI.SLIP]
    out, mon = drive(seq)
    assert out[1:] == [M.RECHECK, M.SAFE_STOP] and mon.stopped["named"] is None


def test_the_same_images_in_another_order_are_no_second_observation():
    _, mon = drive([(("x", "y"), 0), (("a", "b"), 2.0), (("b", "a"), 2.0)])
    assert mon.stopped["named"] is None


@pytest.mark.parametrize("file", TM.PLANS, ids=lambda p: p.stem)
def test_no_turn_is_made_while_a_slip_flag_is_pending(file):
    """Attack that did NOT get through: a flag at a pre-turn point is always settled before the turn starts (eight compiled plans)."""
    plan = json.loads(file.read_text())
    turns = [o["move"] for o in plan["ops"] if o["op"] == "turn"]
    start = OL.facelets_after([m.inverse() for m in reversed(parse(" ".join(turns)))])
    sch = L.schedule_from_reading(plan, RL.canonical(TM.reading("r1", start, "v1")))
    names, w = [p.name for p in sch.phases], world_states(plan, start)
    n = 0
    for c in (c for c in sch.candidates if c.pre_turn_gate and c.possible):
        class At:                                                            # flags at this check point and after it
            def new_grasp(self, *a): ...

            def step(self, p):
                return SI.SLIP if names.index(p.images[0].split("|")[0]) >= c.phase_index else SI.OK
        r = L.run_loop(sch, lambda cp: TM.see(w[cp.phase], cp), TM.sp, L.LoopMonitor(At()))
        assert "TURN" not in [p.family for p in sch.phases[c.phase_index:names.index(r["stopped"]["phase"]) + 1]], c.phase
        n += 1
    assert n >= 5


def test_a_gripper_move_without_slip_is_not_confirmed_as_slip():
    """Step-17 calibration C-off, nominal sensor; no slip, no noise. The gripper moves 60 mm once and then stays. The error of the
    calibration is the same in both later images, so 'other images' confirm it."""
    import step18_slip_run as SR
    import step18_synth as SY
    from rubiknetic.perception.camera import Camera
    lab = [Camera.from_dict(d) for d in json.loads((D47 / "calibration.json").read_text())["cameras"][:4]]
    est = json.loads((D47 / "results_step17_estimates_K_c2.json").read_text())["levels"]["nominal"]["C-off"]["cams"]
    cams = [Camera.from_dict(d) for d in est]
    n = 0
    for v in np.vstack([np.eye(3), -np.eye(3)]) * 0.06:
        mon = L.LoopMonitor(SI.Step18Detector())
        mon.new_grasp(0, "A")
        for k, c in enumerate((SY.T0, SY.T0 + v, SY.T0 + v)):
            g = (SY.RG0, c - SY.RG0 @ SY.T_GT0)
            cp = TM.cp_(k)
            mon.step(cp, TM.see(TM.SOLVED, cp), SI.SlipPoint(0, "A", g, SR.seen_pose(cams, lab, SY.R_CUBE0, c), (f"i{k}",)))
        n += bool(mon.stopped and mon.stopped["named"] == "slip")
    assert n == 0, f"{n} of 6 moves named as slip"


@pytest.mark.parametrize("cal", ["C-off", "limit"])
def test_a_carry_without_slip_is_no_slip(cal):
    """A carry turns the gripper by 90-180 degrees inside one grasp. A camera error that is constant in the room turns with it in the
    gripper frame. "C-off": step-17 calibration. "limit": a constant shift of 0.35 mm, the most the plan allows, with an allowed slip of
    1 mm in the worst direction."""
    import step18_slip_run as SR
    import step18_synth as SY
    from rubiknetic.perception import slip as SL
    from rubiknetic.perception.camera import Camera
    lab = [Camera.from_dict(d) for d in json.loads((D47 / "calibration.json").read_text())["cameras"][:4]]
    est = json.loads((D47 / "results_step17_estimates_K_c2.json").read_text())["levels"]["nominal"]["C-off"]["cams"]
    cams = [Camera.from_dict(d) for d in est]
    seen = []
    for Q in carries():
        g0, g1 = (SY.RG0, SY.T0 - SY.RG0 @ SY.T_GT0), (Q @ SY.RG0, SY.T0 - Q @ SY.RG0 @ SY.T_GT0)
        if cal == "C-off":
            a, b = SR.seen_pose(cams, lab, SY.R_CUBE0, SY.T0), SR.seen_pose(cams, lab, Q @ SY.R_CUBE0, SY.T0)
        else:
            w = np.linalg.svd(Q - np.eye(3))[2][0]                             # the direction that the turn changes most
            e = 0.35e-3 * w
            d = Q @ e - e
            a, b = (SY.R_CUBE0, SY.T0 + e), (Q @ SY.R_CUBE0, SY.T0 + e - 1e-3 * d / np.linalg.norm(d))
        seen.append(round(SL.change(SL.in_gripper(g0, a), SL.in_gripper(g1, b))[0], 2))
        # revision 7: across a carry nothing is compared. The check after it gives a new reference, and from there on a constant error is no slip, and a slip is one
        det = SI.Step18Detector()
        det.new_grasp(0, "A")
        pt = lambda g, c, n: SI.SlipPoint(0, "A", g, c, (f"i{n}",))  # noqa: E731
        assert [det.step(pt(g0, a, 0)), det.step(pt(g1, b, 1)), det.step(pt(g1, b, 2))] == [SI.UNKNOWN, SI.UNKNOWN, SI.OK]
        assert det.step(pt(g1, (b[0], b[1] + np.array([1.6e-3, 0, 0])), 3)) == SI.SLIP
    assert max(seen) > SL.SlipConfig().flag_mm, seen                          # the measure itself is as wrong as before: compared across the carry it would be named a slip


# -------------------------------------------------------------------------------------------------- guard of the renders
@hole("B1: open here. The file belongs to D47 step 18 on g5-perception-kickoff")
def test_the_render_guard_does_not_trust_the_end_marker():
    """P-188 O-2: PILOT_DONE is written whatever the exit code. The pilot is over when its report says COMPLETE."""
    src = (D47 / "step18_render_plan.py").read_text(encoding="utf-8")
    assert "PILOT_DONE" not in src or "run_state" in src
