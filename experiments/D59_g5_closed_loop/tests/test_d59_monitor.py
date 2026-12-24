"""W-7: belief from the first reading, exception off, slip rule with the handoff ban, dummies (made-up observations; no MuJoCo)."""
from __future__ import annotations

import inspect
import itertools
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import camera_planner as CP
import fake_loop_executor as F
import loop_monitor as L
import loop_verdict as V
import offline_list as OL
import reading_log as RL
import slip_interface as SI
from d59_made_up import known, reading, unknown
from rubiknetic.cube_logic import parse
from rubiknetic.g5_motion import monitor as M
from rubiknetic.g5_motion.evaluate import _estimate
from rubiknetic.g5_motion.schedule import build_schedule, world_states

COMPILED = Path(CP.__file__).resolve().parents[1] / "D28_g4_planner/results/compiled"
PLANS = sorted([*(COMPILED / "dev").glob("seq_*.json"), *(COMPILED / "pilot_d10").glob("seq_*.json")])
SOLVED = OL.facelets_after([])


@pytest.fixture(scope="session")
def plan():
    return json.loads((COMPILED / "dev/seq_178000.json").read_text())


@pytest.fixture(scope="session")
def start(plan):
    """The state that this compiled plan solves."""
    turns = [o["move"] for o in plan["ops"] if o["op"] == "turn"]
    return OL.facelets_after([m.inverse() for m in reversed(parse(" ".join(turns)))])


@pytest.fixture(scope="session")
def sch(plan, start):
    return L.schedule_from_reading(plan, RL.canonical(reading("r1", start, "v1")))


def see(state, cp, tag="", alignment=None):
    vis = np.array(cp.visible, bool)
    return M.Observation(_estimate([state[i] if vis[i] else "?" for i in range(54)], vis.astype(int) * 25, 20.0), alignment, (f"{cp.phase}|{tag}",))


def sp(cp, grasp, holder, tag=""):
    return SI.SlipPoint(grasp, holder, None, None, (f"{cp.phase}|{tag}",))


def walk(sch, world, verdicts=(), **kw):
    det = SI.ScriptedDetector(verdicts)
    mon = L.LoopMonitor(det, **kw)
    return L.run_loop(sch, lambda cp: see(world[cp.phase], cp), sp, mon), mon, det


# ------------------------------------------------------------------------------------------------- start belief
def test_belief_comes_from_the_reading_and_ends_solved(sch, plan, start):
    assert sch.candidates[0].expected == start and sch.candidates[-1].expected == SOLVED
    r, mon, _ = walk(sch, world_states(plan, start))
    assert r["stopped"] is None and r["final_label"] == "CONFIRMED"


def test_wrong_declared_start_changes_nothing(plan, start, sch):
    raw = RL.canonical(reading("r1", start, "v1"))
    false = json.loads(json.dumps(plan))
    false["meta"] = {**false.get("meta", {}), "start": SOLVED, "declared_start": "U" * 54, "start_belief": SOLVED}
    false["declared_start"] = SOLVED
    s2 = L.schedule_from_reading(false, raw)
    assert s2.to_json() == sch.to_json() and s2.digest() == sch.digest()
    w = world_states(plan, start)
    assert walk(s2, w)[0] == walk(sch, w)[0]
    for f in (L.start_belief, L.schedule_from_reading):
        assert not [p for p in inspect.signature(f).parameters if "start" in p or "declared" in p or "state" in p]


def test_another_first_reading_changes_the_belief_and_the_decision(plan, start, sch):
    other = OL.facelets_after(parse("R U F"))
    s2 = L.schedule_from_reading(plan, RL.canonical(reading("r1", other, "v1")))
    assert s2.candidates[0].expected == other and s2.digest() != sch.digest()
    r, _, _ = walk(s2, world_states(plan, start))
    assert r["stopped"] is not None


def test_unknown_or_malformed_reading_gives_no_schedule(plan, start):
    for raw in (RL.canonical(reading("r1", start, "unknown")), RL.canonical(RL.make("r1", unknown(start))), b"{}",
                RL.canonical(RL.make("r1", known("U" * 54)))):
        assert L.start_belief(raw).state is None and L.schedule_from_reading(plan, raw) is None


def test_the_old_default_is_a_solved_start(plan, sch):
    """The D54 default that must not be reached: without a start belief it assumes a solved cube."""
    assert build_schedule(plan).candidates[0].expected == SOLVED != sch.candidates[0].expected


# --------------------------------------------------------------------------------------------------- exception off
def test_the_exception_cannot_be_switched_on():
    for bad in (M.MonitorConfig(), M.MonitorConfig(evidence_only_contradiction_blocks_turn=True, require_confirmed_before_turn=False)):
        with pytest.raises(ValueError):
            L.LoopMonitor(SI.ScriptedDetector(), bad)
    assert L.with_slip_rule().evidence_only_contradiction_blocks_turn


def test_contradiction_first_seen_before_a_turn_blocks_that_turn(sch, plan, start):
    w = world_states(plan, start)
    tp = [c for c in sch.candidates if c.pre_turn_gate and c.possible][1]
    bad = {**w, tp.phase: L.predict_after(tp.expected, "R")}
    r, mon, _ = walk(sch, bad)
    assert r["stopped"]["phase"] == tp.phase and "M4" in r["stopped"]["rule"] and r["stopped"]["named"] is None
    old = M.RuntimeMonitor()                                              # D54 default: the turn would have run
    for c in sch.candidates:
        if old.acts_on(c) and c.index <= tp.index:
            d = old.step(c, see(bad[c.phase], c))
    assert d.action != M.SAFE_STOP


def test_known_limit_a_far_away_state_in_a_partial_view_does_not_block_a_turn(sch, plan, start):
    """D54 rule, kept: a partly read state that fits no single wrong turn is SUSPECT, which counts as an abstention. On a belief that was
    confirmed before, the turn goes on. ``suspect_is_contradiction`` (a D54 option, off in the plan) changes this."""
    tp = [c for c in sch.candidates if c.pre_turn_gate and c.possible][1]
    bad = {**world_states(plan, start), tp.phase: OL.facelets_after(parse("R L U2 F"))}
    assert walk(sch, bad)[0]["stopped"] is None
    cfg = L.with_slip_rule(M.MonitorConfig(suspect_is_contradiction=True))
    assert walk(sch, bad, cfg=cfg)[0]["stopped"]["phase"] == tp.phase


@pytest.mark.parametrize("actual,name", [("none", "missed_turn"), ("quarter", "over_rotation"), ("layer", "wrong_layer")])
def test_turn_faults_are_stopped_and_named(sch, plan, start, actual, name):
    i = [k for k, o in enumerate(plan["ops"]) if o["op"] == "turn"][1]
    m = plan["ops"][i]["move"]
    mv = {"none": "none", "quarter": F.wrong_turn("CF2", m), "layer": F.wrong_turn("CF5", m)}[actual]
    w = world_states(plan, start, {i: mv})
    r, _, _ = walk(sch, w)
    assert r["stopped"] and r["stopped"]["named"] == name and r["stopped"]["state"] == w[r["stopped"]["phase"]]


# ------------------------------------------------------------------------------------------------------- slip rule
def cp_(k, kind="unchanged", possible=True, o="O3"):
    return SimpleNamespace(phase=f"p{k}", index=k, kind=kind, possible=possible, o_point=o, gating=True, pre_turn_gate=False, expected=SOLVED,
                           pre_turn=None, commanded="none", turns_before=0, expected_sha="x", visible=(True,) * 54)


def events(seq, same_images=False):
    """Runs a word over O / S / N (OK, SLIP, UNKNOWN) and H (handoff). Returns the decisions, one per letter, until a stop."""
    word = {"O": SI.OK, "S": SI.SLIP, "N": SI.UNKNOWN}
    mon = L.LoopMonitor(SI.ScriptedDetector([word[c] for c in seq if c != "H"]))
    mon.new_grasp(0, "A")
    g, out = 0, []
    for k, c in enumerate(seq):
        if c == "H":
            out.append(mon.before_handoff(f"h{k}"))
            if out[-1] == L.GO:
                g += 1
                mon.new_grasp(g, "A")
        else:
            cp = cp_(k)
            out.append(mon.step(cp, see(SOLVED, cp), SI.SlipPoint(g, "A", None, None, ("same" if same_images else f"i{k}",))))
        if out[-1] == M.SAFE_STOP:
            break
    return out, mon


def test_every_short_slip_sequence_obeys_the_rule():
    n = 0
    for length in range(1, 6):
        for seq in itertools.product("OSNH", repeat=length):
            out, mon = events(seq)
            n += 1
            first = seq.index("S") if "S" in seq else None
            if first is None:
                assert M.SAFE_STOP not in out and mon.stopped is None
                continue
            assert out[:first] == [L.GO if c == "H" else M.CONTINUE for c in seq[:first]] and out[first] == M.RECHECK
            if first + 1 < length:                                        # whatever comes next, the tour ends there
                assert out[first + 1] == M.SAFE_STOP and len(out) == first + 2
                assert mon.stopped["named"] == ("slip" if seq[first + 1] == "S" else None) and mon.stopped["state_label"] == "UNKNOWN"
            else:
                assert mon.pending is not None
    assert n == sum(4 ** k for k in range(1, 6))


def test_same_images_are_no_confirmation():
    out, mon = events("SS", same_images=True)
    assert out == [M.RECHECK, M.SAFE_STOP] and mon.stopped["named"] is None
    mon = L.LoopMonitor(SI.ScriptedDetector([SI.SLIP, SI.SLIP]))
    for k, im in enumerate((("a", "b", "c", "d"), ("a", "e", "f", "g"))):                 # one of four images is an old one
        act = mon.step(cp_(k), see(SOLVED, cp_(k)), SI.SlipPoint(0, "A", None, None, im))
    assert act == M.SAFE_STOP and mon.stopped["named"] is None


def test_a_new_grasp_seen_without_asking_does_not_clear_the_flag():
    mon = L.LoopMonitor(SI.ScriptedDetector([SI.SLIP, SI.OK]))
    c0, c1 = cp_(0), cp_(1)
    assert mon.step(c0, see(SOLVED, c0), sp(c0, 0, "A")) == M.RECHECK
    assert mon.step(c1, see(SOLVED, c1), sp(c1, 1, "B")) == M.SAFE_STOP and "S3" in mon.stopped["rule"]
    with pytest.raises(RuntimeError):
        mon.before_handoff("x")


def test_missing_slip_input_while_pending_stops_and_a_bad_verdict_raises():
    mon = L.LoopMonitor(SI.ScriptedDetector([SI.SLIP]))
    c0, c1 = cp_(0), cp_(1)
    mon.step(c0, see(SOLVED, c0), sp(c0, 0, "A"))
    assert mon.step(c1, see(SOLVED, c1), None) == M.SAFE_STOP
    with pytest.raises(ValueError):
        L.LoopMonitor(SI.ScriptedDetector(["MAYBE"])).step(c0, see(SOLVED, c0), sp(c0, 0, "A"))


def test_slip_in_a_real_schedule_is_settled_before_the_next_handoff(sch, plan, start):
    """A flag at any check point of the plan: the tour stops, and never at or after a handoff that was allowed later."""
    w = world_states(plan, start)
    n = sum(1 for c in sch.candidates if c.possible and c.o_point)
    for k in range(n):
        r, mon, _ = walk(sch, w, [SI.OK] * k + [SI.SLIP, SI.SLIP])
        flagged = next((x["phase"] for x in r["log"] if x.get("slip") == SI.SLIP), None)
        assert flagged is not None
        assert r["stopped"] is not None and r["final_label"] == "UNKNOWN"
        assert ("S4" in r["stopped"]["rule"]) is (k == n - 1)              # flag at the very last point: no point follows
        after = [x for x in r["log"] if x.get("ask") == "handoff" and x["decision"] == L.GO]
        names = [p.name for p in sch.phases]
        assert all(names.index(x["phase"]) < names.index(flagged) for x in after)


def test_an_ok_never_clears_a_flag():
    """The option is gone; the detector's own option is refused as well."""
    from rubiknetic.perception.slip import SlipConfig
    with pytest.raises(TypeError):
        L.LoopMonitor(SI.ScriptedDetector(), ok_clears_flag=True)
    with pytest.raises(ValueError):
        SI.Step18Detector(SlipConfig(clear_on_second_ok=True))
    for mm, deg in ((0.0, 3.0), (1.5, -1.0)):
        with pytest.raises(ValueError):
            SI.Step18Detector(SlipConfig(flag_mm=mm, flag_deg=deg))
    out, mon = events("SO")
    assert out == [M.RECHECK, M.SAFE_STOP] and mon.stopped["named"] is None


@pytest.mark.parametrize("mm,deg", [(1.5, 3.0), (0.5, 1.0), (5.0, 10.0), (1.5, 0.5)])
def test_the_adapter_measures_like_slip_py_in_every_allowed_setting(mm, deg):
    """Same measure and same flag as ``SlipMonitor`` as long as that one still answers; the adapter goes on after its first flag."""
    from rubiknetic.perception import slip
    cfg = slip.SlipConfig(flag_mm=mm, flag_deg=deg)
    walk_ = [_pose(), _pose(0.4), None, _pose(1.0, 0.8), _pose(2.0, 2.0), _pose(0.2), _pose(3.0, 4.0), _pose(6.0), _pose(0.1)]
    d, m = SI.Step18Detector(cfg), slip.SlipMonitor(cfg)
    d.new_grasp(0, "A")
    ref, compared = walk_[0], 0
    for k, c in enumerate(walk_):
        v = d.step(SI.SlipPoint(0, "A", _pose(), c, (f"i{k}",)))
        x = m.update(slip.CheckPoint(0, _pose(), c, f"i{k}"))
        want = SI.UNKNOWN if c is None or k == 0 else SI.SLIP if (lambda q: q[0] > mm or q[1] > deg)(slip.change(ref, c)) else SI.OK
        assert v == want
        if x.moved_mm is not None:
            assert d.last == (x.moved_mm, x.turned_deg) and x.flagged == (v == SI.SLIP)
            compared += 1
    assert compared >= 3


def _pose(dx_mm=0.0, deg=0.0):
    a = np.radians(deg)
    return (np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]]), np.array([dx_mm * 1e-3, 0, 0]))


def test_step18_detector_fits_the_interface():
    d = SI.Step18Detector()
    p = lambda g, c, i: SI.SlipPoint(g, "A", _pose(), c, (i,))  # noqa: E731
    d.new_grasp(0, "A")
    seq = [(_pose(), SI.UNKNOWN), (_pose(1.0, 2.0), SI.OK), (None, SI.UNKNOWN), (_pose(2.0), SI.SLIP), (_pose(0, 4.0), SI.SLIP)]
    assert [d.step(p(0, c, str(k))) for k, (c, _) in enumerate(seq)] == [v for _, v in seq]
    d.new_grasp(1, "A")
    assert d.step(p(1, _pose(5.0), "x")) == SI.UNKNOWN and d.step(p(1, _pose(5.5), "y")) == SI.OK
    e = SI.Step18Detector()                                               # flag, then back below the limits: the step itself is OK
    e.new_grasp(0, "A")
    assert [e.step(p(0, c, i)) for c, i in ((_pose(), "a"), (_pose(2.0), "b"), (_pose(0.5), "c"))] == [SI.UNKNOWN, SI.SLIP, SI.OK]


# ------------------------------------------------------------------------------------------------ in the S8b made-up run
class D54InFakeLoop:
    """``LoopMonitor`` behind the monitor call of the fake executor (one new monitor per tour)."""

    def __init__(self, factory):
        self.factory, self.mon, self.prev = factory, None, None

    def __call__(self, point, seen, before):
        if point["k"] == 0:
            self.det = SI.ScriptedDetector()
            self.mon = self.factory(self.det)
            self.turns = 0
        v = RL.choose(seen.reading)
        if point["expected"] is None:
            return M.SAFE_STOP, "UNKNOWN", None
        post = point["kind"] == "post_turn"
        self.turns += post
        cp = SimpleNamespace(phase=f"k{point['k']}", index=point["k"], kind={"start": "acquire"}.get(point["kind"], point["kind"]), possible=True,
                             o_point="O2", gating=point["kind"] in ("start", "post_turn", "unchanged"), pre_turn_gate=point["kind"] == "pre_turn",
                             expected=point["expected"], pre_turn=before if post else None, commanded=self._move(before, point["expected"]) if post
                             else "none", turns_before=self.turns, expected_sha="x")
        pic = tuple(RL.live(seen.reading["view1"]).values())
        letters = list(v.state) if v.state else ["?"] * 54
        obs = M.Observation(_estimate(letters, np.full(54, 25 if v.state else 0), 20.0),
                            {"misaligned": ["U"] if seen.layer_off else [], "unmeasured": []}, pic)
        if seen.layer_off:
            obs.estimate.loglik, obs.estimate.n_samples = np.zeros((54, 6)), np.full(54, 25)
        self.det.verdicts = [seen.slip]
        act = self.mon.step(cp, obs, SI.SlipPoint(0, "A", None, None, pic))
        s = self.mon.stopped
        return act, s["state_label"] if s else None, s["named"] if s else None

    @staticmethod
    def _move(a, b):
        return next(str(m) for m in OL.ALL_MOVES if L.predict_after(a, str(m)) == b)


@pytest.mark.parametrize("which,status", [("d54", "LINES_PASS_NOT_A_RESULT"), ("stop", "FAIL"), ("continue", "FAIL")])
def test_monitors_in_a_made_up_s8b_run(tmp_path, which, status):
    import test_d59_loop as T
    p = CP.PlanFromReading()
    factory = {"d54": L.LoopMonitor, "stop": L.AlwaysStop, "continue": L.AlwaysContinue}[which]
    c = T.judge(*T.tour(tmp_path, p, monitor=D54InFakeLoop(factory)), p)
    v = c["verdict"]
    assert c["status"] == status and not c["differences"], (v["lines"], v["counts"])
    f = v["counts"]["faults"]
    if which == "d54":
        assert v["counts"]["completed"] == 12
        assert {k: f[k]["named_correctly"] for k in ("CF1", "CF2", "CF5")} == {"CF1": 3, "CF2": 3, "CF5": 3}
        # slip in a turn that is followed by a handoff has no second check in its grasp (the fake executor makes no extra point): stopped, not named. Revision 7: the same before a carry
        # (was: 2 named, 1 stopped). In the real schedule the extra look comes before the carry begins: test_d59_revision7.py
        assert f["CF4"]["missed"] == 0 and (f["CF4"]["named_correctly"], f["CF4"]["stopped_unknown"]) == (0, 3)
        assert f["CF6"]["stopped_unknown"] == 3 and f["CF7"]["stopped_unknown"] == 3       # stopped, not recognised
    elif which == "stop":
        assert v["counts"]["completed"] == 0
    else:
        assert v["lines"]["H4"] == "FAIL" and V.CAMERA_FAULTS


def test_confirm_points_of_the_compiled_plans():
    """FACT about committed plans (static): with D54's O-points alone a flag after a turn often has no second check in its grasp."""
    n = Path(CP.__file__).resolve().parent / "results/confirm_points.json"
    d = json.loads(n.read_text())
    assert d == count_confirm_points()


def count_confirm_points() -> dict:
    out = {}
    for p in PLANS:
        s = build_schedule(json.loads(p.read_text()), OL.facelets_after(parse("R U F")))
        rows = L.confirm_points(s)
        for h in "AB":
            r = [x for x in rows if x["holder"] == h]
            can = [x for x in r if not x["sets_reference"]]
            out[f"{p.parent.name}/{p.stem}/{h}"] = {
                "o_points": len(r), "only_reference": len(r) - len(can), "flag_possible": len(can),
                "no_second_o_point": sum(x["next_o_point"] is None for x in can), "no_second_point_at_all": sum(x["next_any"] is None for x in can)}
    return out
