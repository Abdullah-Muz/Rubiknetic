"""Independent review of the pausing tour (22ee6afb): the reviewer's cases, on the author's toy. No MuJoCo. ``open_``: strict expected failure, the behaviour asked for.
See REVIEW_2026-12-24.md."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pause as P  # noqa: E402
import pausing_source as S  # noqa: E402
import same_tour as ST  # noqa: E402
import toy_world as W  # noqa: E402
from test_d63_pausing import PAUSING, pauser, reference, split, tour  # noqa: E402


def open_(what, *errors):
    return pytest.mark.xfail(strict=True, raises=(AssertionError, pytest.fail.Exception, *errors), reason=f"REVIEW_2026-12-24 {what}")


def full_state(there):
    def state(arm, h):
        there[:] = [arm, h]
        return {**P.physics_state(arm.d, W.DATA), **P.controller_state(arm, h)}
    return state


# ---- P1: what the look before and after does not see ------------------------------------------------------------------------------------------------
MORE = {"the magnets' own memory (in the real program: the list of neighbours, magnets.py 619-631)": lambda arm, h: setattr(arm.ms, "n", arm.ms.n + 1),
        "the simulator wrapper's own state (arm.sim: step counter, copy of the last state)": lambda arm, h: setattr(arm.sim, "steps", arm.sim.steps + 1),
        "a property of the model (grip force and friction stand there)": lambda arm, h: setattr(arm.m.opt, "timestep", 0.02),
        "a sample that was measured before": lambda arm, h: next(iter(h.mon.samples.values()))[-1]["f"].__setitem__(2, 99.0),
        "a row of the trace": lambda arm, h: h.trace._blocks[0].__setitem__((0, 3), 99.0),
        }


@pytest.fixture
def put_back():
    t = W.MODEL.opt.timestep
    yield
    W.MODEL.opt.timestep = t


@open_("P1: this change during the pause is not noticed", RuntimeError)
@pytest.mark.parametrize("what", sorted(MORE))
def test_P1_more_that_must_stand_still(tmp_path, put_back, what):
    first, rest = split("tbactybat", 5)
    there = []
    with pytest.raises(P.NotStill):
        tour(tmp_path, first, PAUSING, pauser(lambda *a: (MORE[what](*there), rest)[1], full_state(there)))


# ---- P2: a plan for another state -----------------------------------------------------------------------------------------------------------------------
@open_("P2: a plan that was made for another posture of arm A, and so for another place of the cube, is carried out if it begins with a turn")
def test_P2_a_plan_for_another_state_is_refused(tmp_path):
    first, _ = split("tba", 3)                                                       # arm A stands 0.3 rad beside the start now
    other = W.plan("tbt")["ops"]                                                    # made for the start posture
    assert np.max(np.abs(np.array(other[0]["nomA"]["q"]) - np.array(first["ops"][2]["plan"]["chosen"]["q_grasp"]))) > 0.2
    rec, *_ = tour(tmp_path, first, PAUSING, pauser(lambda *a: other))
    assert rec["ops_completed"] == 3, (rec["ops_completed"], rec["safe_stop"], rec["missed_detections"])


@open_("P2: record and pause log cannot tell which plan came out of the pause: neither holds the plan, its hash or the reading behind it")
def test_P2_the_plan_that_was_carried_out_can_be_told(tmp_path):
    logs = []
    for shift in (0.0, 0.02):
        first, rest = split("tbactybat", 5)
        for o in rest:
            if o["op"] == "a_receive":
                o["plan"]["chosen"]["waypoints"][1][3] += shift
        kept = []
        rec, *_ = tour(tmp_path, first, PAUSING, lambda ho, rest=rest, kept=kept: kept.append(pauser(lambda *a: rest)(ho)) or kept[0])
        logs.append((kept[0].log, rec["plan"], rec["plan_meta"], rec["moves"], rec["ops"]))
    assert logs[0] != logs[1]


# ---- P3: something fails in the pause --------------------------------------------------------------------------------------------------------------------
@open_("P3: if reader, planner or compiler fail, the tour ends in an exception: no safe stop, no record, the hidden part is lost", RuntimeError)
def test_P3_a_failure_during_the_pause_is_a_safe_stop(tmp_path):
    first, _ = split("tbactybat", 5)

    def ask(*a):
        raise RuntimeError("the compiler's process was killed")
    rec, *_ = tour(tmp_path, first, PAUSING, pauser(ask))
    assert rec["safe_stop"]["state"] == "KNOWN"


class Enough(Exception):
    pass


@open_("P3: a pause that is answered with a pause goes on for ever", Enough)
def test_P3_pauses_do_not_follow_each_other_without_end(tmp_path):
    first, _ = split("tbactybat", 5)
    n = [0]

    def ask(*a):
        n[0] += 1
        if n[0] > 200:
            raise Enough
        return [P.pause_op(W.QA0)]
    tour(tmp_path, first, PAUSING, pauser(ask))


# ---- P4: what the record says -----------------------------------------------------------------------------------------------------------------------------------
@open_("P4: the record has the same fields as a G4 record: neither the pausing version nor a pause is named in it")
def test_P4_the_record_names_the_program_and_the_pause(tmp_path):
    first, rest = split("tbactybat", 5)
    rec, *_ = tour(tmp_path, first, PAUSING, pauser(lambda *a: rest))
    assert set(rec) != set(reference(tmp_path, "tbactybat")[0]) or "pausing" in str(rec)


@open_("P4: the module says of itself that it is seq_tour.py; every check by file name and hash would accept it as G4's file")
def test_P4_the_module_does_not_pass_for_g4s_file():
    ho, _ = W.modules()
    mod = S.load(ho)
    assert Path(mod.__file__).name != "seq_tour.py"


@open_("P4: the time that passed outside the simulation is not logged, nor the simulated time after the pause")
def test_P4_the_log_shows_that_the_world_stood_still(tmp_path):
    first, rest = split("tbactybat", 5)
    kept = []
    tour(tmp_path, first, PAUSING, lambda ho: kept.append(pauser(lambda *a: rest)(ho)) or kept[0])
    assert any("wall" in k or "after" in k for k in kept[0].log[0]), sorted(kept[0].log[0])


# ---- P5: faults after the pause -------------------------------------------------------------------------------------------------------------------------------
@open_("P5: a fault can only be named for an operation that the first part already has; G5's faults come after the pause")
def test_P5_a_fault_after_the_pause(tmp_path):
    first, rest = split("tbactybat", 5)
    text = PAUSING.replace("FAULT, FAULT_OP = None, None\n", "FAULT, FAULT_OP = 'TF4', 8\n", 1)
    assert rest[3]["op"] == "turn"
    rec, *_ = tour(tmp_path, first, text, pauser(lambda *a: rest))
    assert rec["fault"]["op"] == 8


# ---- what holds ---------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_module_and_all_names_of_phases_after_the_pause_are_those_of_the_whole_plan(tmp_path):
    first, rest = split("tbactybat", 5)
    rec, arrays, *_ = tour(tmp_path, first, PAUSING, pauser(lambda *a: rest))
    ref = reference(tmp_path, "tbactybat")
    assert list(rec["phases"]) == list(ref[0]["phases"]) and list(arrays["trace"]["phases"]) == list(ref[1]["trace"]["phases"]) and rec["ops"] == ref[0]["ops"]


@pytest.mark.parametrize("what", ["warm start of the last bit", "order of the noise", "sign of a zero", "an earlier phase name"])
def test_four_more_changes_are_found(tmp_path, what):
    first, rest = split("tbactybat", 5)
    there = []

    def spoil():
        arm, h = there
        if what == "warm start of the last bit":
            arm.d.warm = np.nextafter(arm.d.warm, 1)
        elif what == "order of the noise":                                        # a draw, then a new generator of the same seed
            h.mon.rng = np.random.default_rng([28163, 26])
        elif what == "sign of a zero":
            arm.d.qvel[0] = -0.0
        else:
            h.HO_PHASES = None
            h.phase = h.phase + " "
        return rest
    with pytest.raises(P.NotStill):
        tour(tmp_path, first, PAUSING, pauser(lambda *a: spoil(), full_state(there)))


@open_("P6: the comparison for the real proof refuses every stored record, because the runner's own fields are not among the free ones")
def test_P6_a_stored_record_can_be_compared(tmp_path):
    ref = reference(tmp_path, "tbactybat")
    runner = {k: "x" for k in ("array_files", "draw_seed", "experiment", "failure_reason", "free_mem_gb_start", "load_retries", "loadavg_start", "manifest_commit", "mem_wait", "peak_rss_mb",
                               "plan_sha256", "replacement_r", "runner", "scored", "smoke", "spec", "start_head", "start_k", "trial_id", "wall_s")}      # fields of PR3's records that run() does not write
    assert ST.differences(ref[0], ref[1], {**ref[0], **runner}, ref[1]) == []
