"""D63: aiming in a tour that pauses (ninth replacement of pausing_source.py). Arithmetic on the ten stored plans of round 4 and on their records, and G4's own text of the tour on the toy.
No MuJoCo, no planner, no physics: nothing here shows that a real tour with a pause is the same tour. That needs the proof tour."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import hashlib  # noqa: E402
import json  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
D28 = HERE.parent / "D28_g4_planner"
sys.path[:0] = [str(HERE), str(D28)]
import aim as AM  # noqa: E402
import pause as P  # noqa: E402
import pausing_source as S  # noqa: E402
import proof_tour as PT  # noqa: E402
import toy_world as W  # noqa: E402
from test_d63_pausing import G4, PAUSING, aimed_pairs, pauser, same, tour  # noqa: E402

SEEDS = range(28173, 28183)
STORED = {n: json.loads((D28 / f"results/compiled/pilot_r4/seq_5{n}.json").read_bytes()) for n in SEEDS}
PAUSE = {"op": "pause"}


def flown_in_round_4(n: int) -> dict:
    """What the record of the real round 4 tour says about its angles."""
    return json.loads((HERE.parent / f"E9_scored_g4/pilot_r4/run/results/PR4/s{n}.json").read_bytes())["aim"]


def numbers(aim: dict) -> dict:
    return {str(k): v for k, v in aim.items()}


class Ninth:
    """The three texts of the ninth replacement themselves, put into a frame that has nothing else in it: ``aim`` and ``rec`` are what the tour would hold."""

    def __init__(self, ops: list):
        a, b, c = (new for _, new in S.NINTH)
        text = ("def make(ops, rec, AM, AIM=True):\n    aim = {}\n" + a + "\n    def resume(whole, i):\n        def check_B_start(_):\n            pass\n\n        def check():\n" + b
                + "        check()\n        ops[:] = whole\n        got = True\n" + c + "    return aim, resume\n")
        space: dict = {}
        exec(compile(text, "<ninth>", "exec"), space)  # noqa: S102
        self.ops, self.rec = ops, {}
        self.aim, self.resume = space["make"](ops, self.rec, AM)


def test_the_frame_uses_the_text_that_is_in_the_tour():
    for _, new in S.NINTH:
        assert PAUSING.count(new) == 1 and new not in G4


# ---- without a pause: today's angles ------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("n", SEEDS)
def test_without_a_pause_the_angles_are_those_round_4_flew(n):
    ops = STORED[n]["ops"]
    today, record = AM.angles(ops)
    t = Ninth(json.loads(json.dumps(ops)))
    assert repr(t.aim) == repr(today) and repr(t.rec["aim"]) == repr(record)                      # repr of a number names every bit of it
    assert json.dumps(t.rec["aim"], sort_keys=True) == json.dumps(flown_in_round_4(n), sort_keys=True) and numbers(t.aim) == flown_in_round_4(n)["angles_deg"] != {}


# ---- one pause at every place of every plan ---------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("n", SEEDS)
def test_a_pause_at_every_place(n):
    ops = STORED[n]["ops"]
    today, record = AM.angles(ops)
    pairs = aimed_pairs(ops)
    assert len(pairs) == len(today)
    for i in range(len(ops) + 1):
        t = Ninth([*ops[:i], PAUSE])
        flown = sum(o["op"] in ("a_receive", "b_receive") for o in ops[:i])
        before = dict(t.aim)
        if i in pairs:                                                                             # the half turn was not known when the hand went to the cube
            with pytest.raises(AssertionError, match=f"receive {flown} was flown with the angle None"):
                t.resume([*ops], i)
            assert t.aim == before and flown not in before
            continue
        t.resume([*ops], i)
        assert repr(t.aim) == repr(today) and repr(t.rec["aim"]) == repr(record)
        assert before == {k: v for k, v in today.items() if k <= flown}                            # what was flown before the pause had its angle too


def test_how_many_places_are_refused():
    places = sum(len(p["ops"]) + 1 for p in STORED.values())
    assert (places, sum(len(aimed_pairs(p["ops"])) for p in STORED.values())) == (283, 27)


@pytest.mark.parametrize("n", SEEDS)
def test_a_pause_before_every_operation_as_in_the_proof_tour(n):
    """Every receive must have its angle AT THE MOMENT it is flown."""
    ops = STORED[n]["ops"]
    today, _ = AM.angles(ops)
    pause = PT.ProofPause(ops, None, None)
    t, i, k, seen = Ninth([PAUSE]), 0, 0, {}
    while i < len(t.ops):
        if t.ops[i]["op"] == "pause":
            t.resume([*t.ops[:i], *pause._next(None), *t.ops[i + 1:]], i)
            continue
        if t.ops[i]["op"] in ("a_receive", "b_receive"):
            k += 1
            if k in t.aim:
                seen[k] = list(t.aim[k])
        i += 1
    assert t.ops == ops and repr(seen) == repr(today)


# ---- another rest than the planned one ----------------------------------------------------------------------------------------------------------------------------------
def test_the_new_rest_counts_and_the_operations_really_flown():
    """The first operations of one plan, then the last ones of another, cut after a turn: the angles are those of aim.py for exactly this row, and no receive before a half turn is without."""
    tried, late, other = 0, 0, 0
    for a in SEEDS:
        for b in SEEDS:
            A, B = STORED[a]["ops"], STORED[b]["ops"]
            i, j = ([m for m, o in enumerate(x) if o["op"] == "turn"][2] + 1 for x in (A, B))
            t = Ninth([*A[:i], PAUSE])
            before = dict(t.aim)
            whole = [*A[:i], *B[j:]]
            t.resume([*whole], i)
            want, record = AM.angles(whole)
            assert repr(t.aim) == repr(want) and repr(t.rec["aim"]) == repr(record) and {k: v for k, v in t.aim.items() if k in before} == before
            ks = [sum(o["op"] in ("a_receive", "b_receive") for o in whole[:m]) for m in aimed_pairs(whole)]
            assert sorted(t.aim) == ks                                                             # none is silently left out
            tried, late = tried + 1, late + len(want) - len(before)
            alone, _ = AM.angles(B)                                                                # the history matters: the same rest gets other angles
            other += a != b and sorted(map(repr, [v for k, v in want.items() if k not in before])) != sorted(map(repr, list(alone.values())[len(alone) - len(want) + len(before):]))
    assert tried == 100 and late == 150 and other > 0


def test_operations_already_in_the_list_behind_a_pause():
    """A receive whose half turn stands behind a pause in the same list has its angle; if the pause brings something else in between, that no longer fits, and it is said."""
    ops = STORED[28178]["ops"]
    i = aimed_pairs(ops)[0]
    t = Ninth([*ops[:i], PAUSE, *ops[i:]])
    k = sum(o["op"] in ("a_receive", "b_receive") for o in ops[:i])
    assert k in t.aim
    quarter = {**next(o for o in ops if o["op"] == "turn" and not o["move"].endswith("2"))}
    with pytest.raises(AssertionError, match=f"receive {k} was flown with the angle \\["):
        t.resume([*ops[:i], quarter, *ops[i:]], i)
    t = Ninth([*ops[:i], PAUSE, *ops[i:]])
    t.resume([*ops], i)                                                                            # pictures only: nothing changes
    assert t.aim == AM.angles(ops)[0]


# ---- the tour's own text on the toy ----------------------------------------------------------------------------------------------------------------------------------------
def toy_plan(n: int) -> dict:
    """The stored plan's steps as operations of the toy, with the hand directions of the stored plan: all that aim.py reads is the stored plan's."""
    p = W.compiled(STORED[n]["steps"])
    for mine, real in zip(p["ops"], STORED[n]["ops"], strict=True):
        assert (mine["op"], mine.get("move"), mine.get("side"), mine.get("A_gid")) == (real["op"], real.get("move"), real.get("side"), real.get("A_gid"))
        if real["op"] == "a_receive":
            mine["plan"]["chosen"]["R_grasp"] = real["plan"]["chosen"]["R_grasp"]
        elif real["op"] == "carry":
            mine["plan"]["Qc"] = real["plan"]["Qc"]
    return p


def paused_after(p: dict, i: int) -> tuple[dict, list]:
    return {**p, "ops": [*p["ops"][:i], {**P.pause_op(W.QA0), "nomA": p["ops"][i - 1]["nomA"]}]}, p["ops"][i:]


_once: dict = {}


def g4_on_the_toy(tmp_path, n):
    if n not in _once:
        _once[n] = tour(tmp_path, toy_plan(n), G4)
    return _once[n]


@pytest.mark.parametrize("n", [28176, 28178, 28182])
def test_a_tour_with_a_pause_after_the_third_turn_is_todays_tour(tmp_path, n):
    p, ref = toy_plan(n), g4_on_the_toy(tmp_path, n)
    assert ref[0]["safe_stop"] is None and json.dumps(ref[0]["aim"], sort_keys=True) == json.dumps(flown_in_round_4(n), sort_keys=True)
    i = [m for m, o in enumerate(p["ops"]) if o["op"] == "turn"][2] + 1
    first, rest = paused_after(p, i)
    assert len(AM.angles(first["ops"][:-1])[0]) < len(ref[0]["aim"]["angles_deg"])                 # the pause brings receives that are aimed
    got = tour(tmp_path, first, PAUSING, pauser(lambda _m: json.loads(json.dumps(rest))))
    same(ref, got)                                                                                 # every command, and the record with its angles


def test_the_angles_are_flown_and_not_only_written_down(tmp_path):
    """Without aiming the toy's arms are sent elsewhere, from the first aimed receive on."""
    n, off = 28176, G4.replace("AIM = True ", "AIM = False ")
    assert off != G4
    ref, plain = g4_on_the_toy(tmp_path, n), tour(tmp_path, toy_plan(n), off)
    m = min(len(ref[2]), len(plain[2]))
    assert plain[0]["safe_stop"] is None and "aim" not in plain[0] and (ref[2][:m] != plain[2][:m]).any()


def test_a_half_turn_out_of_a_pause_right_after_a_receive_ends_in_a_safe_stop_with_its_reason(tmp_path):
    p = toy_plan(28176)
    i = aimed_pairs(p["ops"])[0]
    first, rest = paused_after(p, i)
    rec, *_ = tour(tmp_path, first, PAUSING, pauser(lambda _m: json.loads(json.dumps(rest))))
    s = rec["safe_stop"]
    assert s["state"] == "KNOWN" and s["op"] == i == rec["ops_completed"] and "was flown with the angle None, the plan that came out of the pause needs [" in s["reason"]
    assert "must be known before the receive" in s["reason"] and rec["pauses"][0]["outcome"] == "MISFIT" and list(rec["phases"])[-1] == "SAFE_STOP"


@pytest.mark.parametrize("n, at_a_pair", [(28176, False), (28182, False), (28176, True)])
def test_the_strict_form_with_a_stored_plan(tmp_path, n, at_a_pair):
    """As a real tour would use the pause: ticket, reading, solver's record and book-keeping of the grasps are checked too. The plan is a stored one cut in two, the reading is made up (the state that the
    second part solves). No planner."""
    from rubiknetic.cube_logic import GeometricCube, invert, parse
    from rubiknetic.perception.facelets import from_geometric
    p, ref = toy_plan(n), g4_on_the_toy(tmp_path, n)
    turns = [m for m, o in enumerate(p["ops"]) if o["op"] == "turn"]
    i = aimed_pairs(p["ops"])[-1] if at_a_pair else turns[2] + 1
    first, rest = paused_after(p, i)
    solution = " ".join(o["move"] for o in rest if o["op"] == "turn")
    reading = "".join(from_geometric(GeometricCube().apply_all(invert(parse(solution))))).encode()
    second = {"ops": rest, "steps": p["steps"][i:], "fail": None, "reading_sha256": hashlib.sha256(reading).hexdigest()}
    got = tour(tmp_path, {**first, "steps": p["steps"][:i]}, PAUSING,
               pauser(lambda m: P.Given(json.loads(json.dumps(second)), reading, {"solution": solution}, m["ticket"]), toy_plans=False, steps=p["steps"][:i], state_from=lambda b: b.decode()))
    if at_a_pair:
        assert "half turn directly after a receive of arm A must be known" in got[0]["safe_stop"]["reason"] and got[0]["safe_stop"]["state"] == "KNOWN" and got[0]["ops_completed"] == i
    else:
        assert got[0]["safe_stop"] is None and got[0]["pauses"][0]["outcome"] == P.PLAN
        same(ref, got)


def test_the_proof_tour_on_the_toy_with_an_aimed_receive(tmp_path):
    kinds = "tcbay"
    ops = W.plan(kinds)["ops"]
    assert aimed_pairs(ops) == [4] and PT.together(ops) == 1
    ref = tour(tmp_path, W.plan(kinds), G4)

    def make(ho):
        return PT.ProofPause(ops, lambda arm, h: {**P.physics_state(arm.d, W.DATA), **P.controller_state(arm, h)}, lambda: {"callback": [id(x) for x in W.CALLBACK]})
    got = tour(tmp_path, {**W.plan(kinds), "ops": [{**P.pause_op(W.QA0), "nomA": ops[0]["nomA"]}]}, PAUSING, make)
    same(ref, got)
    assert len(got[0]["pauses"]) == len(ops) + 1 - PT.together(ops) == 5 and got[0]["aim"]["angles_deg"] != {}


def test_without_the_ninth_replacement_the_tour_does_not_even_begin(tmp_path):
    eight = S.original()
    for old, new in S.EIGHT:
        eight = eight.replace(old, new)
    first, rest = paused_after(toy_plan(28176), 1)
    with pytest.raises(KeyError, match="move"):
        tour(tmp_path, first, eight, pauser(lambda _m: rest))


# ---- what it is made from ----------------------------------------------------------------------------------------------------------------------------------------------------
def test_another_rule_or_other_numbers_are_refused(monkeypatch):
    for name in S.BESIDE:
        with monkeypatch.context() as m:
            m.setattr(S, "BESIDE", {**S.BESIDE, name: "0" * 40})
            with pytest.raises(RuntimeError, match=f"not round 4's: \\['{name}'\\]"):
                S.load(types.SimpleNamespace(TOY=True), text="")
    assert np.isfinite([x for p in STORED.values() for v in AM.angles(p["ops"])[0].values() for x in v]).all()
