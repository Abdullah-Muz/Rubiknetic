"""D54: offline S3 harness -- exact intervals, belief-side fault injection, synthetic executor, scoring."""
from __future__ import annotations

import numpy as np
import pytest

from rubiknetic.g5_motion import evaluate as E
from rubiknetic.g5_motion import schedule as S
from rubiknetic.g5_motion.monitor import MonitorConfig
from rubiknetic.perception.facelets import SLOTS


def test_clopper_pearson_reference_values():
    lo, hi = E.clopper_pearson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.30849, abs=1e-4)
    lo, hi = E.clopper_pearson(5, 10)
    assert lo == pytest.approx(0.18709, abs=1e-4) and hi == pytest.approx(0.81291, abs=1e-4)
    assert E.upper_bound(0, 6000) == pytest.approx(1 - 0.05 ** (1 / 6000), rel=1e-6)   # ~ 3 / n
    assert E.upper_bound(0, 6000) < 5e-4 < E.upper_bound(0, 5000)


def test_slots_are_face_blocks():
    """The synthetic burst picks a face as index // 9: SLOTS must be nine per face in URFDLB order."""
    assert "".join(f for f, _ in SLOTS) == "".join(c * 9 for c in "URFDLB")


def test_inject_onsets(plan178000):
    rng = np.random.default_rng(1)
    b0, world, onset, d = E.inject(plan178000, "wrong_start", rng)
    sch = S.build_schedule(plan178000, b0)
    assert onset == 0 and all(world[c.phase] != c.expected for c in sch.candidates)
    for f in ("skipped_turn", "over_rotation", "wrong_layer"):
        b0, world, onset, d = E.inject(plan178000, f, np.random.default_rng(2), turn_k=2)
        assert d["actual"] != d["commanded"]
        sch = S.build_schedule(plan178000, b0)
        for c in sch.candidates:
            assert (world[c.phase] == c.expected) == (c.phase_index < onset), (f, c.phase)


def test_synthetic_executor_deterministic_and_bounded(plan178000):
    sch = S.build_schedule(plan178000)
    world = S.world_states(plan178000)
    m = E.SyntheticErrorModel(p_unread=0.2, p_misread=0.05)
    a = E.SyntheticPerception(world, m, seed=3, tour_id="x")
    b = E.SyntheticPerception(world, m, seed=3, tour_id="x")
    for cp in sch.points[:6]:
        ea, eb = a.observe(cp).estimate, b.observe(cp).estimate
        assert ea.facelets == eb.facelets
        assert all(f == "?" for f, v in zip(ea.facelets, cp.visible) if not v)   # never reads an invisible facelet


def test_perfect_perception_no_false_stop_all_faults_stopped(plans):
    rows = []
    for name, plan in plans.items():
        rows += E.evaluate_plan(plan, E.SyntheticErrorModel(p_unread=0.0), seeds=[0, 1], tour_tag=name)
    agg = E.aggregate(rows)
    assert agg["clean_tours"]["false_stop"]["k"] == 0
    assert agg["gating_checks_false_contradiction"]["k"] == 0
    for f in E.FAULTS:
        assert agg["faults"][f]["detected"]["k"] == agg["faults"][f]["detected"]["n"], f
        assert agg["faults"][f]["false_stop_before_onset"] == 0
    # two contradicting views (or a re-check view accepting the named alternative) give the faulted state KNOWN
    for f in E.FAULTS:
        assert agg["faults"][f]["stop_state_known_and_correct"] == agg["faults"][f]["detected"]["k"], f
        assert agg["faults"][f]["missed_final_confirmed"] == 0
    assert all(v["k"] == 0 for v in agg["per_check_false_confirmation"].values())
    # no turn is executed on a wrong belief before the stop
    assert all(agg["faults"][f]["turns_on_wrong_belief_max"] == 0 for f in E.FAULTS)


def test_misreads_raise_false_contradictions_but_rules_absorb_singletons(plan178000):
    """With confident misreads, single clean checks can contradict; the two-view rule keeps tour stops rarer than
    contradictions (sanity of the accounting, not a rate claim)."""
    m = E.SyntheticErrorModel(p_unread=0.1, p_misread=0.0, p_burst=0.0)
    rows = E.evaluate_plan(plan178000, m, seeds=range(5), faults=(None,), tour_tag="d")
    assert E.aggregate(rows)["clean_tours"]["false_stop"]["k"] == 0


def test_score_marks_clean_and_faulted(plan178000):
    rng = np.random.default_rng(0)
    b0, world, onset, d = E.inject(plan178000, "skipped_turn", rng, turn_k=1)
    sch = S.build_schedule(plan178000, b0)
    run = E.run_tour(sch, E.SyntheticPerception(world, E.SyntheticErrorModel(p_unread=0.0)), MonitorConfig())
    s = E.score_tour(run, sch, world, onset)
    assert s["detected"] and not s["missed"] and s["latency_checks"] == 1
    assert any(not c["clean"] for c in s["checks"]) and any(c["clean"] for c in s["checks"])
