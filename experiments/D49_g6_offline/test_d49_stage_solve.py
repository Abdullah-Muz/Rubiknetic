"""D49 finding 1: stage-aware solve call (pure Python; solver and both cube models; no MuJoCo)."""
from __future__ import annotations

import json

import pytest

import g6_pipeline as P
from rubiknetic.cube_logic import SOLVED, parse, random_scramble
from rubiknetic.g6.cube import uniform_random_state
from rubiknetic.g6.stage_solve import (SHORT_MAX, Attempt, LengthSummary, StagePolicy, guarantee_note,
                                       policy_for_stage, stage_solve, verify_solution)

OFF = 880000                                   # D49 symbolic draw range 880000-880999


def test_policy_for_stage():
    p = policy_for_stage("random_moves", 10)
    assert (p.target_length, p.max_length) == (10, 30) and p.ladder == (Attempt(12, 120.0), Attempt(12, 600.0))
    assert policy_for_stage("random_moves", SHORT_MAX).ladder[0].max_phase1_depth == 12
    p13 = policy_for_stage("random_moves", 13)
    assert p13.target_length == 13 and p13.max_length == 30 and len(p13.ladder) == 3
    pu = policy_for_stage("uniform_state")
    assert pu.target_length == 20 and [a.max_phase1_depth for a in pu.ladder] == [12, 13, 14]
    assert policy_for_stage("random_moves", 25).target_length == 20
    for bad in (("random_moves", None), ("uniform_state", 5), ("bogus", 3)):
        with pytest.raises(ValueError):
            policy_for_stage(*bad)
    with pytest.raises(ValueError):
        StagePolicy("x", 5, 4, (Attempt(12, 1.0),))
    with pytest.raises(ValueError):
        StagePolicy("x", 5, 5, ())
    assert StagePolicy.from_record(json.loads(json.dumps(pu.to_record()))) == pu
    assert "max_phase1_depth >= n" in guarantee_note()


@pytest.mark.parametrize("L,n", [(6, 60), (8, 50), (10, 25)])
def test_short_stage_many_seeds(L, n):
    """Target = L_s: every short scramble is solved in <= L_s moves, verified in both models, reproducibly (no time-
    out). The length distribution is asserted loosely and reported by solver_length_probe.py."""
    pol = policy_for_stage("random_moves", L)
    summ = LengthSummary()
    for j in range(n):
        mv = random_scramble(L, OFF + {6: 700, 8: 760, 10: 810}[L] + j)       # 880700-880834
        x = SOLVED.apply_all(mv)
        rec = stage_solve(x, pol, scramble_moves=mv)
        assert rec["status"] == "TARGET_MET" and rec["length"] <= L
        assert rec["verification"] == {"cubie_solved": True, "geometric_solved": True,
                                       "geometric_input_agrees": True, "ok": True}
        assert rec["reproducible"] and rec["n_attempts"] == 1
        assert x.apply_all(parse(rec["solution"])) == SOLVED
        summ.add(rec)
    r = summ.to_record()
    assert r["n"] == n and r["length_max"] <= L and r["statuses"] == {"TARGET_MET": n}


def test_minimise_proves_short_scrambles_minimal():
    """Downward iterative deepening: hand-made scrambles whose minimal length is known."""
    for seq, want in (("R L R'", 1), ("U D U", 2), ("F B F' B'", 0), ("R U R' U'", 4)):
        mv = parse(seq)
        x = SOLVED.apply_all(mv)
        rec = stage_solve(x, policy_for_stage("random_moves", len(mv), minimise=True), scramble_moves=mv)
        assert rec["length"] == want and rec["minimise"]["proven_minimal"] is True, (seq, rec)
        assert rec["verification"]["ok"]
    for j in range(10):
        mv = random_scramble(8, OFF + 600 + j)
        rec = stage_solve(SOLVED.apply_all(mv), policy_for_stage("random_moves", 8, minimise=True), scramble_moves=mv)
        assert rec["length"] <= 8 and rec["minimise"]["proven_minimal"] is True and rec["reproducible"]


def test_ladder_retries_after_a_miss():
    """Attempt 1 cannot solve (phase-1 bound 0 and the state is not in G1); attempt 2 does."""
    mv = random_scramble(8, OFF + 650)
    x = SOLVED.apply_all(mv)
    pol = StagePolicy("t", 8, 8, (Attempt(0, 5.0), Attempt(12, 60.0)))
    rec = stage_solve(x, pol, scramble_moves=mv)
    assert rec["n_attempts"] == 2 and rec["attempts"][0]["status"] == "not_found"
    assert rec["status"] == "TARGET_MET" and rec["length"] <= 8 and rec["reproducible"]
    one = stage_solve(x, StagePolicy("t", 8, 8, (Attempt(0, 5.0),)), scramble_moves=mv)
    assert one["status"] == "NOT_FOUND" and one["verification"] is None


def test_time_out_marks_not_reproducible():
    x = uniform_random_state(OFF + 660)
    rec = stage_solve(x, StagePolicy("t", 16, 30, (Attempt(12, 1e-6),)))
    assert rec["attempts"][0]["timed_out"] and rec["reproducible"] is False
    assert rec["status"] in ("NOT_FOUND", "TARGET_MISSED")


def test_uniform_state_quick_policy_and_verification():
    """A random state under a quick policy (target 22, one 15 s attempt): verified by both models through a move
    sequence realising the state (cubie check alone when none is given)."""
    x = uniform_random_state(OFF + 661)
    rec = stage_solve(x, StagePolicy("q", 22, 30, (Attempt(12, 15.0),)))
    assert rec["length"] is not None and rec["verification"]["cubie_solved"]
    assert rec["verification"]["geometric_solved"] is None          # no move sequence given
    sc = P.make_scramble(P.DrawRule("uniform_state", OFF), OFF + 661)
    rec2 = stage_solve(x, StagePolicy("q", 22, 30, (Attempt(12, 15.0),)), scramble_moves=sc["moves"])
    assert rec2["verification"]["ok"] and rec2["verification"]["geometric_solved"] is True


def test_verification_catches_wrong_solutions_and_inputs():
    mv = random_scramble(6, OFF + 670)
    x = SOLVED.apply_all(mv)
    assert verify_solution(mv, x, "U")["ok"] is False
    with pytest.raises(ValueError):
        stage_solve(x, policy_for_stage("random_moves", 6), scramble_moves=random_scramble(6, OFF + 671))


def test_pipeline_uses_stage_policy():
    rule = P.DrawRule("random_moves", OFF, 10)
    pl = P.Planner()
    spec = P.build_plan_spec(7, rule, planner=pl, stage_policy=policy_for_stage("random_moves", 10))
    g = spec["g6"]
    assert g["status"] == "PLANNED_NOT_COMPILED" and g["solver"]["length"] <= 10
    assert g["solver"]["stage"]["status"] == "TARGET_MET" and g["solver"]["reproducible"]
    assert g["counts"]["turns"] == g["solver"]["length"]
    assert P.verify_plan_spec(spec, planner=pl, resolve=True) == []
    assert json.loads(json.dumps(spec)) == spec
