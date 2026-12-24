"""D63: the pause in its strict form, as a real tour would use it: hidden part, pause, reading, solver's record, plan; and everything that must not be carried out. The steps are those of G4's planner and
of ``return_home.py``; the readings are made up (886000-886099); the operations are the toy's. No MuJoCo, no physics."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "D61_g6_long_plans")]
import made_up as M  # noqa: E402
import pause as P  # noqa: E402
import plan_check as PC  # noqa: E402
import return_home as RH  # noqa: E402
import toy_world as W  # noqa: E402
import whereabouts as WB  # noqa: E402
from test_d63_pausing import PAUSING, pauser, tour  # noqa: E402

from rubiknetic.cube_logic import invert, random_scramble, to_string  # noqa: E402

HOME, CHECK = RH.HomePlanner(), PC.PlanCheck()
G4, START = HOME.f, list(HOME.f.starts)[0]
_parts: dict = {}


def state_from(reading: bytes):
    return M.RL.choose(M.RL.parse(reading)).state


def parts(seed: int = 886000, turns: int = 2) -> tuple[dict, bytes, str, dict]:
    """(compiled hidden part, reading of the cube after it, solution, compiled second plan)."""
    if (seed, turns) not in _parts:
        hidden = random_scramble(turns, seed)
        solution = invert(hidden)
        reading = M.raw(M.state_of(hidden))
        second = W.compiled(G4.plan(solution, START)["steps"])
        second["reading_sha256"] = hashlib.sha256(reading).hexdigest()
        _parts[seed, turns] = W.compiled(HOME.plan(hidden, unrolled=True)["steps"]), reading, to_string(solution), second
    return copy.deepcopy(_parts[seed, turns])


def run(tmp_path, hidden: dict, answer, **kw):
    """``answer(moment) -> Given`` or None. (record, what the pause was asked)."""
    asked = []

    def ask(moment):
        asked.append(moment)
        return answer(moment)
    plan = {**hidden, "ops": [*hidden["ops"], P.pause_op(W.QA0)]}
    rec, *_ = tour(tmp_path, plan, PAUSING, pauser(ask, toy_plans=False, steps=kw.pop("steps", hidden["steps"]), state_from=state_from, **kw))
    return rec, asked


def given(reading, solution, plan):
    return lambda moment: P.Given(plan, reading, {"solution": solution, "status": "solved"}, moment["ticket"])


# ---- what must work --------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", [886099, 886077])
def test_a_whole_tour_with_hidden_part_reading_and_plan(tmp_path, seed):
    hidden, reading, solution, second = parts(seed, 3)
    rec, asked = run(tmp_path, hidden, given(reading, solution, second))
    at = len(hidden["ops"])
    assert rec["safe_stop"] is None and rec["ops_completed"] == at + len(second["ops"]) and rec["state_matches_expected"]
    assert rec["final_observed_state"] == rec["t0_observed_state"]                                   # solved again
    (e,) = rec["pauses"]
    assert e["outcome"] == P.PLAN and e["op"] == at and e["holder"] == "A" and e["sim_time_before"] == e["sim_time_after"] and e["steps_before"] == e["steps_after"] and e["wall_s"] >= 0
    assert e["plan"] == json.loads(json.dumps(second)) and e["plan_sha256"] == hashlib.sha256(json.dumps(second, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert e["reading"].encode() == reading and e["reading_sha256"] == second["reading_sha256"] and e["solver"]["solution"] == solution
    assert rec["program"]["name"] == "seq_tour_pausing" and rec["program"]["made_from"]["git_blob"].startswith("6d77ad2e") and len(rec["program"]["sha256"]) == 64
    assert set(asked[0]) == {"ticket", "seconds"}
    json.dumps({k: v for k, v in rec.items() if not k.startswith("_")}, default=float)                 # a runner can write it


def test_a_second_view_is_two_pauses_with_a_carry_between_them(tmp_path):
    """G6: nothing before the first pause; the first view is not enough, the whole cube is turned, the second pause gives the plan from the other grasp."""
    grasp, before = list(G4.starts.items())[1]
    carry_step = before[1]
    _, reading1, solution, _ = parts()
    hidden = random_scramble(2, 886000)
    reading2 = M.raw(M.state_of(hidden), "fused")
    whole = W.compiled([carry_step, *G4.plan(invert(hidden), grasp)["steps"]])
    first = {"ops": [whole["ops"][0], P.pause_op(whole["ops"][0]["plan"]["chosen"]["q_end"])], "steps": whole["steps"][:1], "reading_sha256": hashlib.sha256(reading1).hexdigest()}
    second = {"ops": whole["ops"][1:], "steps": whole["steps"][1:], "reading_sha256": hashlib.sha256(reading2).hexdigest()}
    second["ops"][0]["nomA"] = first["ops"][1]["nomA"]
    answers = [P.Given(first, reading1, None), P.Given(second, reading2, {"solution": solution})]

    def answer(moment):
        a = answers.pop(0)
        a.ticket = moment["ticket"]
        return a
    rec, asked = run(tmp_path, {"meta": {"moves": ""}, "ops": [], "steps": [], "fail": None}, answer)
    assert [e["outcome"] for e in rec["pauses"]] == [P.PLAN, P.PLAN] and len(asked) == 2 and rec["pauses"][0]["ticket"] != rec["pauses"][1]["ticket"], rec["safe_stop"]
    assert rec["safe_stop"] is None and rec["ops_completed"] == len(whole["ops"])


def test_the_book_keeping_agrees_with_the_independent_check():
    """60 pairs of plans, followed step by step by D61's check, which shares no code; and G4's own goal, which ends elsewhere, is seen."""
    wrong = 0
    for seed in range(886000, 886060):
        hidden, second = random_scramble(3, seed), G4.plan(invert(random_scramble(3, seed)), START)["steps"]
        steps = HOME.plan(hidden, unrolled=True)["steps"]
        where, why = WB.Where().follow(steps)
        assert (where, why) == (WB.Where(), None)                                                    # holder, grasp, orientation, pads and roll as at the start
        both = [*steps, *second]
        assert WB.Where().follow(both)[1] is None
        assert CHECK.follow({"start_grasp": START, "already_done": None, "steps": [{**s, "edge": list(s["edge"])} for s in both], "turns": [str(m) for m in [*hidden, *invert(hidden)]]})[0] == []
        anywhere = HOME.plan(hidden, home=False)["steps"]
        if WB.Where().follow(anywhere)[0] != WB.Where():
            wrong += 1
    assert wrong > 30


# ---- what must not be carried out ----------------------------------------------------------------------------------------------------------------------------
def a_step_missing(second):
    i = next(i for i, s in enumerate(second["steps"]) if s["kind"] != "turn")
    del second["steps"][i], second["ops"][i]


def turned_cube(second):
    for s in second["steps"]:
        if s["kind"] == "turn":
            s["move"] = s["move"].translate(str.maketrans("URFDLB", "RFUBDL"))
    for s, o in zip(second["steps"], second["ops"]):
        if s["kind"] == "turn":
            o["move"] = s["move"]


def shifted_arm(second):
    second["ops"][0]["nomA"]["q"][3] += 0.25
    for o in second["ops"][:1]:
        if o["op"] == "carry":
            o["plan"]["chosen"]["waypoints"][0][3] += 0.25


def whole_turn(second):
    second["ops"][0]["nomA"]["q"][6] += 6.283185307179586
    if second["ops"][0]["op"] == "carry":
        second["ops"][0]["plan"]["chosen"]["waypoints"][0][6] += 6.283185307179586


def another_operation(second):
    i = next(i for i, o in enumerate(second["ops"]) if o["op"] == "b_receive")
    second["ops"][i]["B_gid"] = "COAX-c1:n+x:y+x"


SPOILT = {"a step is missing": (a_step_missing, "but arm A holds the cube in"), "arm A 0.25 rad beside": (shifted_arm, "0.250 rad away"), "arm A a whole turn beside": (whole_turn, "6.283 rad away"),
          "another turn than the solver's": (turned_cube, "not the solver's"), "an operation that is not that of its step": (another_operation, "not that of its step"),
          "a reading of another hash": (lambda s: s.update(reading_sha256="0" * 64), "not made from the reading"), "no reading named": (lambda s: s.pop("reading_sha256"), "not made from the reading"),
          "no steps": (lambda s: s.pop("steps"), "operations for 0 steps"), "a failed compilation": (lambda s: s.update(fail={"step": 3}), "not completely compiled"),
          "a number that is none": (lambda s: s["ops"][-1]["nomA"].update(q=[float("nan")] * 7, kind="fk"), "agreed form"),
          "a posture is missing in the middle": (lambda s: next(o for o in s["ops"] if o["op"] == "a_receive")["plan"]["chosen"].pop("q_app"), "not complete")}


def nothing_moved(rec, hidden, outcome=P.MISFIT):
    at = len(hidden["ops"])
    assert rec["safe_stop"]["op"] == at == rec["ops_completed"] and rec["safe_stop"]["state"] == "KNOWN" and rec["safe_stop"]["holder"] == "A"
    assert rec["pauses"][-1]["outcome"] == outcome and rec["safe_stop"]["reason"].startswith(P.REASON[outcome])
    phases = list(rec["phases"])
    assert phases[-1] == "SAFE_STOP" and len(rec["ops"]) == at + 1                                    # nothing of the plan came into the tour's list
    assert "final_observed_state" in rec and "magnets" in rec and rec["state_matches_expected"]       # a complete record
    return rec["safe_stop"]["reason"]


@pytest.mark.parametrize("what", sorted(SPOILT))
def test_a_plan_that_does_not_fit_is_a_safe_stop(tmp_path, what):
    hidden, reading, solution, second = parts()
    spoil, words = SPOILT[what]
    spoil(second)
    rec, _ = run(tmp_path, hidden, given(reading, solution, second))
    assert words in nothing_moved(rec, hidden)
    if rec["pauses"][-1].get("plan") is not None:
        assert rec["pauses"][-1]["plan"] == json.loads(json.dumps(second))                            # what was refused can be read


def test_a_plan_for_another_cube_or_another_pause(tmp_path):
    hidden, reading, solution, second = parts()
    _, other_reading, other_solution, other = parts(886090)
    rec, _ = run(tmp_path, hidden, lambda m: P.Given({**second, "reading_sha256": hashlib.sha256(other_reading).hexdigest()}, other_reading, {"solution": solution}, m["ticket"]))
    assert "do not solve the cube that was read" in nothing_moved(rec, hidden)
    rec, _ = run(tmp_path, hidden, lambda m: P.Given(second, reading, {"solution": solution}, "an earlier pause"))
    assert "made for another pause" in nothing_moved(rec, hidden)
    rec, _ = run(tmp_path, hidden, given(M.raw(M.state_of(random_scramble(2, 886000)), "unknown"), solution, second))
    assert "not made from the reading" in nothing_moved(rec, hidden)


def test_a_plan_that_would_roll_arm_b_too_far_or_begins_in_another_grasp(tmp_path):
    """Hidden part to G4's own goal: it ends in another grasp, or with arm B rolled. The plan is good for the start and for nothing else."""
    seen = set()
    for seed in (886090, 886013):
        moves = random_scramble(2, seed)
        hidden = W.compiled(HOME.plan(moves, home=False)["steps"])
        _, reading, solution, second = parts(seed)
        rec, _ = run(tmp_path, hidden, given(reading, solution, second))
        if WB.Where().follow([*hidden["steps"], *second["steps"]])[1] is None:
            assert rec["safe_stop"] is None
        elif WB.Where().follow(hidden["steps"])[0].holder == "A":
            seen.add(nothing_moved(rec, hidden)[:60])
    assert seen


def test_the_steps_already_made_must_be_those_the_pause_was_told(tmp_path):
    hidden, reading, solution, second = parts()
    other = parts(886090)[0]["steps"]
    rec, asked = run(tmp_path, hidden, given(reading, solution, second), steps=other)
    assert "what the tour has done is not what the pause was told" in nothing_moved(rec, hidden, P.NOT_HERE) and asked == []


def test_no_pause_while_arm_b_holds_the_cube(tmp_path):
    hidden, reading, solution, second = parts()
    n = next(i for i, o in enumerate(hidden["ops"]) if o["op"] == "b_receive") + 1
    rec, asked = run(tmp_path, {**hidden, "ops": hidden["ops"][:n], "steps": hidden["steps"][:n]}, given(reading, solution, second))
    assert rec["safe_stop"]["reason"] == "no pause is allowed here: arm B holds the cube" and rec["safe_stop"]["holder"] == "B" and rec["pauses"][0]["outcome"] == P.NOT_HERE and asked == []


def test_arm_b_in_another_branch_is_a_safe_stop_and_no_assertion(tmp_path):
    """seq_tour.py lines 831-838 compare arm B's start posture only if the plan has a sideways turn; for a hidden part without one this is first known at the pause."""
    first = W.plan("tb")["ops"][:1]
    rest = W.plan("ty")["ops"][1:]

    def far(ho):
        ho.FR.FreshArm = type("Far", (ho.FR.FreshArm,), {"__init__": lambda self, *a, **k: (super(ho.FR.FreshArm, self).__init__(*a, **k), setattr(self, "q0B", self.q0B + 0.2))[0]})
        return pauser(lambda m: rest)(ho)
    rec, *_ = tour(tmp_path, {**W.plan("t"), "ops": [*first, P.pause_op(W.QA0)]}, PAUSING, far)
    assert "the tour's own check" in rec["safe_stop"]["reason"] and "IK branch" in rec["safe_stop"]["reason"] and rec["ops_completed"] == 1


# ---- something fails, or takes too long -----------------------------------------------------------------------------------------------------------------------------
def fails(e):
    def answer(_m):
        raise e
    return answer


@pytest.mark.parametrize("error", [RuntimeError("the compiler's process was killed"), MemoryError(), OSError(28, "no space left"), SystemExit(3), json.JSONDecodeError("x", "y", 0)], ids=lambda e: type(e).__name__)
def test_a_failure_in_the_pause_is_a_safe_stop_with_a_whole_record(tmp_path, error):
    hidden = parts()[0]
    rec, asked = run(tmp_path, hidden, fails(error))
    assert type(error).__name__ in nothing_moved(rec, hidden, P.FAILED) and len(asked) == 1


def swallowing(_m):
    try:
        time.sleep(30)
    except Exception:  # noqa: BLE001
        pass


@pytest.mark.parametrize("wait", [lambda m: time.sleep(30), lambda m: subprocess.run(["sleep", "30"], check=True), swallowing], ids=["sleeps", "waits for a process", "swallows every Exception"])
def test_the_time_limit_ends_the_pause(tmp_path, wait):
    hidden = parts()[0]
    t = time.monotonic()
    rec, _ = run(tmp_path, hidden, wait, seconds=0.5)
    assert nothing_moved(rec, hidden, P.TIME_LIMIT).endswith("0.5 s") and rec["pauses"][0]["wall_s"] < 5 and time.monotonic() - t < 25


def test_an_answer_that_comes_too_late_does_not_count(tmp_path):
    """The alarm is switched off by the caller's own code; the clock still counts."""
    import signal
    hidden, reading, solution, second = parts()

    def late(m):
        signal.setitimer(signal.ITIMER_REAL, 0)
        time.sleep(0.6)
        return given(reading, solution, second)(m)
    rec, _ = run(tmp_path, hidden, late, seconds=0.5)
    nothing_moved(rec, hidden, P.TIME_LIMIT)


def test_no_plan_and_pictures_only(tmp_path):
    hidden = parts()[0]
    rec, _ = run(tmp_path, hidden, lambda m: None)
    nothing_moved(rec, hidden, P.NO_PLAN)
    rec, _ = run(tmp_path, hidden, lambda m: P.Given({"ops": [], "steps": []}, ticket=m["ticket"]))
    assert rec["pauses"][0]["outcome"] == P.PICTURES_ONLY and rec["safe_stop"] is None and rec["ops_completed"] == len(hidden["ops"]) and "HOLD_end" in rec["phases"]


def test_what_was_disturbed_is_an_error_that_keeps_the_record(tmp_path):
    """Neither a safe stop nor lost: the exception carries the record, with the names of what changed; also if the work failed as well."""
    hidden = parts()[0]
    there = []

    def state(arm, h):
        there[:] = [arm, h]
        return {**P.physics_state(arm.d, W.DATA), **P.controller_state(arm, h)}

    def ask(_m):
        W.forward_on_a_copy(there[0].d)
        raise RuntimeError("and then it failed")
    plan = {**hidden, "ops": [*hidden["ops"], P.pause_op(W.QA0)]}
    with pytest.raises(P.NotStill) as e:
        tour(tmp_path, plan, PAUSING, pauser(ask, state, toy_plans=False, steps=hidden["steps"], state_from=state_from))
    assert e.value.record["pauses"][0]["outcome"] == P.NOT_STILL and e.value.record["pauses"][0]["detail"] == ["magnets.stats['calls']"] and e.value.record["program"]["name"] == "seq_tour_pausing"


# ---- faults, switches -----------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("fault, n", [("TF4", 2), ("TF1", 1)])
def test_a_fault_named_relative_to_the_pause(tmp_path, fault, n):
    hidden, reading, solution, second = parts()
    rec, _ = run(tmp_path, hidden, given(reading, solution, second), fault={"id": fault, "n": n})
    kind = {"TF4": "turn", "TF1": "b_receive"}[fault]
    at = [i for i, o in enumerate(rec["ops"]) if i >= len(hidden["ops"]) and o.startswith(kind)][n - 1]
    assert rec["fault"] == {"id": fault, "op": at, "op_kind": kind} and rec["pauses"][0]["fault"] == {"id": fault, "op": at} and rec["fault_asked_for"] == {"id": fault, "n": n}


def test_a_fault_that_never_comes_is_named_in_the_record(tmp_path):
    hidden, reading, solution, second = parts()
    rec, _ = run(tmp_path, hidden, given(reading, solution, second), fault={"id": "TF4", "n": 9})
    assert rec["fault"] is None and rec["fault_asked_for"] == {"id": "TF4", "n": 9} and rec["pauses"][0]["fault"].startswith("not set") and rec["safe_stop"] is None


def test_the_proof_tours_pause_and_comparison_on_the_toy(tmp_path):
    """proof_tour.py as it would run: the stored side read back from JSON, a pause before every operation and one after the last."""
    import proof_tour as PT
    import same_tour as ST
    from test_d63_pausing import reference
    ref = reference(tmp_path, "tbactybat")
    ops = W.plan("tbactybat")["ops"]

    def make(ho):
        return PT.ProofPause(ops, lambda arm, h: {**P.physics_state(arm.d, W.DATA), **P.controller_state(arm, h)}, lambda: {"callback": [id(x) for x in W.CALLBACK]})
    got = tour(tmp_path, {**W.plan("tbactybat"), "ops": [{**P.pause_op(W.QA0), "nomA": ops[0]["nomA"]}]}, PAUSING, make)
    old = json.loads(json.dumps({k: v for k, v in ref[0].items()}, default=float))
    assert ST.differences(old, ref[1], got[0], got[1]) == [] and len(got[0]["pauses"]) == 10 and all(e["proof"] and "plan" not in e for e in got[0]["pauses"])
    assert ref[2].tobytes() == got[2].tobytes()


def test_a_stored_record_with_more_than_nine_handoffs_compares_equal():
    import same_tour as ST
    live = {"handoff_logs": {k: {"x": k} for k in range(1, 13)}}
    old = json.loads(json.dumps(live))
    assert ST.differences(old, {}, live, {}) == [] and ST.differences(old, {}, {"handoff_logs": {**live["handoff_logs"], 12: {"x": 0}}}, {}) == ["record handoff_logs"]


def test_the_proof_tour_is_switched_off(tmp_path, monkeypatch, capsys):
    import numpy as np
    import proof_tour as PT
    for n in ("trace", "signals"):
        np.savez(tmp_path / f"{n}.npz", a=np.zeros(2))
    sha = lambda f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest()  # noqa: E731
    (tmp_path / "plan.json").write_text(json.dumps(W.plan("tb")))
    rec = {"trial_id": "x", "seed": 1, "hold": "c1", "wall_s": 1.0, "safe_stop": None, "fault": None, "void": False, "ops_completed": 2, "plan_sha256": sha("plan.json"),
           "array_files": {n: {"file": f"{n}.npz", "sha256": sha(f"{n}.npz")} for n in ("trace", "signals")}}
    (tmp_path / "rec.json").write_text(json.dumps(rec))
    monkeypatch.setattr(sys, "argv", ["proof_tour.py", "--record", str(tmp_path / "rec.json"), "--plan", str(tmp_path / "plan.json")])
    assert PT.main() == 0
    monkeypatch.setattr(sys, "argv", [*sys.argv, "--go", "--out", str(tmp_path / "new")])
    assert PT.main() == 2 and "switched off" in capsys.readouterr().out and not (tmp_path / "new").exists()
    np.savez(tmp_path / "trace.npz", a=np.ones(2))
    assert PT.main() == 2 and "not the file of the record" in capsys.readouterr().out


def test_the_loose_form_is_for_the_toy_only():
    with pytest.raises(ValueError, match="state_from"):
        P.Pause(lambda m: None, lambda a, h: {}, seconds=1)
    with pytest.raises(RuntimeError, match="toy only"):
        P.Pause(lambda m: None, lambda a, h: {}, seconds=1, toy_plans=True).resume([], 0, {}, object(), None)
