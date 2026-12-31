"""D63: a tour that pauses and then gets the plan it would have had anyway is the same tour, bit for bit (stand-ins, no MuJoCo). The text that runs here is G4's own seq_tour.py, handoff.py and
signals.py of round 4 (the robot that aims) on a toy (toy_world.py); the pausing version is that text with the edits of pausing_source.py. It shows that the LOGIC of the tour does not notice a pause. It shows nothing
about MuJoCo; that needs the one real tour of DESIGN.md section 3."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pause as P  # noqa: E402
import pausing_source as S  # noqa: E402
import same_tour as ST  # noqa: E402
import toy_world as W  # noqa: E402

PLANS = ("tbactybat", "cbatcb", "bacbacty", "tcbay")            # with a carry before a B receive, before a turn, first and in a row of handoffs


def tour(tmp_path, plan: dict, text: str, make_pause=None):
    """One toy tour: (record, arrays, every command of every step)."""
    ho, _ = W.modules()
    arms = []
    real = ho.FR.FreshArm

    class Kept(real):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            arms.append(self)
    ho.FR.FreshArm = Kept
    Kept.T0 = real.T0
    mod = S.load(ho, text=text, name="tour")
    if make_pause is not None:
        mod.PAUSE = make_pause(ho)
    f = tmp_path / "plan.json"
    f.write_text(json.dumps(plan))
    rec = mod.run(28163, "c1", str(f))
    return rec, mod.split_arrays(rec), np.array(arms[0].commands), mod


G4, PAUSING = S.original(), S.pausing(S.original())
_once: dict = {}


def reference(tmp_path, kinds):
    if kinds not in _once:
        _once[kinds] = tour(tmp_path, W.plan(kinds), G4)
    return _once[kinds]


def same(a, b, free=ST.FREE):
    assert a[2].tobytes() == b[2].tobytes(), f"commands differ first at step {next((i for i in range(min(len(a[2]), len(b[2]))) if (a[2][i] != b[2][i]).any()), 'end')}"
    assert ST.differences(a[0], a[1], b[0], b[1], free) == []


def pauser(ask, state=None, **kw):
    globals_ = lambda ho: lambda: {"K_P": ho.TA.K_P, "OPEN_MIDTURN": ho.TA.OPEN_MIDTURN, "callback": [id(x) for x in W.CALLBACK], "phases": len(ho.PHASES)}  # noqa: E731
    state = state or (lambda arm, h: {**P.physics_state(arm.d, W.DATA), **P.controller_state(arm, h)})
    return lambda ho: P.Pause(ask, state, globals_(ho), **{"seconds": 60, "toy_plans": True, **kw})


def split(kinds, at):
    """(plan that ends in a pause at place ``at``, the operations that come out of it)."""
    p = W.plan(kinds)
    first = p["ops"][at - 1]["nomA"] if at else {"q": W.QA0.tolist()}
    stand = P.pause_op(first.get("q", W.QA0))
    return {**p, "ops": [*p["ops"][:at], stand]}, p["ops"][at:]


# ---- the text ---------------------------------------------------------------------------------------------------------------------------------
def test_the_version_is_g4s_text_with_the_named_edits_only():
    assert S.undo(PAUSING) == G4 and PAUSING != G4 and (len(S.EIGHT), len(S.NINTH)) == (8, 3) and S.EDITS == S.EIGHT + S.NINTH
    old, new = G4.splitlines(), PAUSING.splitlines()
    gone = [x for x in old if x not in set(new)]
    assert (len(gone), len(new) - len(old)) == (6, 48), (len(gone), len(new) - len(old))
    for line in new:
        assert "import" not in line or line in old                      # nothing new is imported


def test_another_seq_tour_is_refused(tmp_path):
    f = tmp_path / "seq_tour.py"
    f.write_text(G4 + "\n")
    with pytest.raises(RuntimeError, match="must be looked at again"):
        S.original(f)
    f.write_bytes(G4.encode().replace(b"\n", b"\r\n"))
    assert S.original(f) == G4


def test_it_is_switched_off():
    assert S.ENABLED is False
    with pytest.raises(RuntimeError, match="switched off"):
        S.load(type(sys)("handoff"))


def aimed_pairs(ops) -> list:
    """Places between a receive of arm A and the half turn directly after it: there today's robot needs the turn before the receive (aim.py)."""
    return [i for i in range(1, len(ops)) if ops[i - 1]["op"] == "a_receive" and ops[i]["op"] == "turn" and ops[i]["move"].endswith("2")]


# ---- the main test -------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("kinds", PLANS)
def test_without_a_pause_it_is_g4s_tour(tmp_path, kinds):
    ref = reference(tmp_path, kinds)
    assert ref[0]["safe_stop"] is None and ref[0]["ops_completed"] == len(kinds) and ref[0]["state_matches_expected"] and "HOLD_end" in ref[0]["phases"]
    same(ref, tour(tmp_path, W.plan(kinds), PAUSING))


@pytest.mark.parametrize("kinds, at", [(k, i) for k in PLANS for i in range(len(k))])
def test_a_pause_at_any_place_gives_the_same_tour(tmp_path, kinds, at):
    first, rest = split(kinds, at)
    asked = []

    def ask(moment):
        asked.append(moment)
        np.random.random(1000)                                          # the caller may work: draw from the global generator, make copies, look at them
        return json.loads(json.dumps(rest))
    got = tour(tmp_path, first, PAUSING, pauser(ask))
    ref = reference(tmp_path, kinds)
    if at in aimed_pairs(W.plan(kinds)["ops"]):                         # the receive was flown without its angle: never silently
        assert "the tour's own check: receive" in got[0]["safe_stop"]["reason"] and got[0]["ops_completed"] == at and got[0]["safe_stop"]["state"] == "KNOWN"
        return
    if kinds[at] == "c" and at == 0:                                    # two audit numbers use the first operation's nominal pose, which for a carry is its END (compile.py line 636)
        d = ST.differences(ref[0], ref[1], got[0], got[1])
        assert set(d) <= {"record cinA_t0_minus_plan_nominal_mm", "record stages"} and ref[2].tobytes() == got[2].tobytes()
    else:
        same(ref, got)
    assert len(asked) == 1 and set(asked[0]) == {"ticket", "seconds"}               # the asker is not told what the tour did before, nor how long it took


@pytest.mark.parametrize("kinds", PLANS)
def test_a_pause_before_every_operation_gives_the_same_tour(tmp_path, kinds):
    """One real tour of this kind proves all places at once, but for those between an aimed receive and its half turn, where no pause is possible."""
    ops, n = W.plan(kinds)["ops"], [0]
    pairs = aimed_pairs(ops)                                            # a receive that is aimed comes together with its half turn

    def ask(moment):
        i = n[0]
        n[0] += 2 if i + 1 in pairs else 1
        return [*ops[i:n[0]], P.pause_op(W.QA0)] if i < len(ops) else []
    got = tour(tmp_path, {**W.plan(kinds), "ops": [P.pause_op(W.QA0)]}, PAUSING, pauser(ask))
    ref = reference(tmp_path, kinds)
    assert n[0] == len(kinds) + 1 and ref[2].tobytes() == got[2].tobytes()                               # the last pause: pictures only, nothing follows
    assert set(ST.differences(ref[0], ref[1], got[0], got[1])) <= ({"record cinA_t0_minus_plan_nominal_mm", "record stages"} if kinds[0] == "c" else set())


def test_the_place_after_a_carry_needs_its_own_edit(tmp_path):
    """Without it arm B comes down before the pause although the next operation is a B receive, and the tour is another one."""
    EDIT = next(e for e in S.EDITS if "def unpark" in e[1])
    clumsy = PAUSING.replace(EDIT[1], EDIT[0].replace('unpark=nxt not in ("b_receive", None)', 'unpark=lambda: nxt not in ("b_receive", None)'))
    first, rest = split("tcbay", 2)
    ref, got = reference(tmp_path, "tcbay"), tour(tmp_path, first, clumsy, pauser(lambda *a: rest))
    assert "C3_unpark" not in ref[0]["phases"] and "C3_unpark" in got[0]["phases"] and ref[2].tobytes() != got[2].tobytes()


# ---- what is no pause ----------------------------------------------------------------------------------------------------------------------------------
def spoil(what, arm_h):
    arm, h = arm_h
    {"a step": lambda: arm.step(1), "a draw of the monitor's noise": lambda: h.mon.rng.normal(), "a draw of the torque noise": lambda: arm.ft_rng.normal(), "a forward pass on the live data": lambda: W.forward(arm.d),
     "a joint": lambda: arm.d.qpos.__setitem__(3, arm.d.qpos[3] + 1e-16 + 1e-15), "a command": lambda: arm.d.ctrl.__setitem__(8, 1.0), "arm B's target": lambda: setattr(arm, "p_d", arm.p_d + 1e-12),
     "an integral": lambda: arm.Ip.__setitem__(0, 1e-9), "the roll": lambda: arm.set_roll(arm.roll0 + 1e-9), "a sensor value": lambda: arm.d.sensordata.__setitem__(1, 5.0),
     "the magnets' callback (a model was made in this process)": W.CALLBACK.clear, "the stiffness": lambda: setattr(W.TA, "K_P", 1000.0), "the phase": lambda: setattr(h, "phase", "x"),
     "the monitor's counter": lambda: setattr(h.mon, "k", h.mon.k + 1),
     "a forward calculation on a copy": lambda: W.forward_on_a_copy(arm.d), "a forward calculation on a copy with the arms elsewhere": lambda: W.forward_on_a_copy(arm.d, 0.1),
     "another callback that does the same": lambda: W.CALLBACK.__setitem__(0, type("Other", (), {"apply": arm.ms.apply})())}[what]()


SPOILS = ("a step", "a draw of the monitor's noise", "a draw of the torque noise", "a forward pass on the live data", "a joint", "a command", "arm B's target", "an integral", "the roll", "a sensor value",
          "the magnets' callback (a model was made in this process)", "the stiffness", "the phase", "the monitor's counter",
          "a forward calculation on a copy", "a forward calculation on a copy with the arms elsewhere", "another callback that does the same")


@pytest.mark.parametrize("what", SPOILS)
def test_anything_that_moves_during_the_pause_stops_the_tour(tmp_path, what):
    first, rest = split("tbactybat", 5)
    there = []

    def state(arm, h):
        there[:] = [arm, h]
        return {**P.physics_state(arm.d, W.DATA), **P.controller_state(arm, h)}

    def ask(*_a):
        spoil(what, there)
        return rest
    with pytest.raises(P.NotStill):
        tour(tmp_path, first, PAUSING, pauser(ask, state))


@pytest.mark.parametrize("what", ["a step", "a draw of the monitor's noise", "a forward pass on the live data", "a forward calculation on a copy with the arms elsewhere"])
def test_the_comparison_would_see_it_too(tmp_path, what):
    """The toy magnifies the smallest disturbance: with the check blind, the tours differ."""
    first, rest = split("tbactybat", 5)
    there = []

    def blind(arm, h):
        there[:] = [arm, h]
        return {}

    def ask(*_a):
        spoil(what, there)
        return rest
    ref, got = reference(tmp_path, "tbactybat"), tour(tmp_path, first, PAUSING, pauser(ask, blind))
    assert ST.differences(ref[0], ref[1], got[0], got[1])
    if "noise" not in what:                                              # that one shows in the signals
        assert ref[2].tobytes() != got[2].tobytes()                      # not only a counter: the arms were sent elsewhere


def test_the_list_of_neighbours_alone_makes_another_tour(tmp_path):
    """The only thing disturbed is the ORDER in which the magnets' forces are added, as a renewed list does it (magnets.py 653-659); not a single number of the data or of the arm."""
    first, rest = split("tbactybat", 5)
    there, seen = [], []

    def blind(arm, h):
        there[:] = [arm, h]
        return {}

    def ask(*_a):
        ms, d = there[0].ms, there[0].d
        old = ms.apply(d)
        ms.order = ms.order[::-1].copy()
        seen.append(abs(ms.apply(d) - old))
        return rest
    ref, got = reference(tmp_path, "tbactybat"), tour(tmp_path, first, PAUSING, pauser(ask, blind))
    assert seen[0] < 1e-12 and ref[2].tobytes() != got[2].tobytes()


def test_nothing_of_the_tour_is_left_unread(tmp_path):
    first, rest = split("tbactybat", 5)
    kept = []

    def state(arm, h):
        kept.append(P.controller_state(arm, h))
        return kept[-1]
    tour(tmp_path, first, PAUSING, pauser(lambda *a: rest, state))
    names = set(kept[0])
    assert P.unread(kept[0]) == {} and {"magnets.p_ref", "magnets.order", "magnets.stats['calls']", "simulator.steps", "handoff.trace", "model.opt.timestep"} <= names, sorted(names)[:80]
    assert any(n.startswith("monitor.samples[") for n in names)


def test_a_model_without_a_dict_is_read_through_its_attributes():
    """MuJoCo's own objects have no ``__dict__``; this stand-in has none either."""
    class Opt:
        __slots__ = ("timestep",)

    class Model:
        __slots__ = ("geom_friction", "nq", "opt", "stat")
    m = Model()
    m.geom_friction, m.nq, m.opt, m.stat = np.ones((2, 3)), 7, Opt(), None
    m.opt.timestep = 0.002
    a = P.digest(P.model_state(m))
    m.geom_friction[1, 2] = 0.5
    b = P.digest(P.model_state(m))
    m.opt.timestep = 0.001
    c = P.digest(P.model_state(m))
    assert {k for k in a if a[k] != b[k]} == {"model.geom_friction"} and {k for k in b if b[k] != c[k]} == {"model.opt.timestep"}


# ---- no plan, half a plan -------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("kinds, at", [("tbactybat", 3), ("tcbay", 2), ("cbatcb", 0)])
def test_without_a_plan_the_tour_ends_safely_and_is_not_asked_again(tmp_path, kinds, at):
    first, _ = split(kinds, at)
    asked = []
    rec, _, _, _ = tour(tmp_path, first, PAUSING, pauser(lambda *a: asked.append(1)))
    assert rec["safe_stop"]["reason"] == "no plan after the pause" and rec["pauses"][0]["outcome"] == P.NO_PLAN and rec["safe_stop"]["state"] == "KNOWN" and rec["safe_stop"]["op"] == at and rec["ops_completed"] == at
    assert asked == [1] and list(rec["phases"])[-1] == "SAFE_STOP" and "HOLD_end" not in rec["phases"]
    if at and kinds[at - 1] == "c":
        assert "C3_unpark" in rec["phases"]                             # arm B is not left above the cube


def test_a_plan_that_is_not_compiled_is_a_safe_stop_and_a_pause_nobody_answers_an_error(tmp_path):
    first, rest = split("tbactybat", 3)
    bad = [{**rest[0], "plan": {"chosen": None}}, *rest[1:]]
    for wrong in (bad, [{"op": "scramble"}], {"ops": 3}, "plan", [{**rest[0], "nomA": {}}]):
        rec, *_ = tour(tmp_path, first, PAUSING, pauser(lambda *a, wrong=wrong: wrong))
        assert rec["safe_stop"]["reason"].startswith("the plan does not fit the tour: it is not") and rec["ops_completed"] == 3 and rec["pauses"][0]["outcome"] == P.MISFIT
    with pytest.raises(RuntimeError, match="without a pause"):
        tour(tmp_path, first, PAUSING)


def test_a_first_plan_that_ends_elsewhere_is_stopped_before_anything_moves(tmp_path):
    """W-14: the second plan begins at a posture of arm A. If the first part ends in another one, the pause itself stops (first version: only G4's start guard,
    seq_tour.py P2, which looks at carries and receives and not at turns)."""
    first, _ = split("tba", 3)
    other = W.plan("ct")["ops"]                                         # begins at the start posture, but arm A has moved on by 0.3 rad
    rec, _, _, _ = tour(tmp_path, first, PAUSING, pauser(lambda *a: other))
    assert "arm A stands 0.300 rad away" in rec["safe_stop"]["reason"] and rec["safe_stop"]["op"] == 3 and list(rec["phases"])[-1] == "SAFE_STOP"
