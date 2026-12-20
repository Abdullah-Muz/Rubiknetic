"""D49: robot-cost-aware solution choice (P-205 (3), DEVELOPMENT; symbolic draws 880690-880699 only; no MuJoCo)."""
from __future__ import annotations

import json

import pytest

import cost_choice as CC
import g6_pipeline as P
import g6_runner as RN
from rubiknetic.cube_logic import SOLVED, parse, random_scramble, to_string
from rubiknetic.g6.candidates import commuting_variants, near_shortest_candidates
from rubiknetic.g6.stage_solve import policy_for_stage, stage_solve

OFF = 880000                                   # D49 symbolic draw range 880000-880999; this file uses 880690-880699


@pytest.fixture(scope="module")
def planner():
    return P.Planner()


# --------------------------------------------------------------------------------------------- commuting variants
def test_commuting_variants_reorder_same_axis_runs_only():
    assert [to_string(v) for v in commuting_variants("U D R")] == ["U D R", "D U R"]
    vs = [to_string(v) for v in commuting_variants("R L2 F B' U")]
    assert vs[0] == "R L2 F B' U" and sorted(vs[1:]) == vs[1:] and len(vs) == 4
    assert set(vs) == {"R L2 F B' U", "L2 R F B' U", "R L2 B' F U", "L2 R B' F U"}
    assert [to_string(v) for v in commuting_variants("U R F")] == ["U R F"]          # no same-axis neighbours
    for v in vs:                                                    # same state, still reduced
        assert SOLVED.apply_all(parse(v)) == SOLVED.apply_all(parse(vs[0]))
        mv = parse(v)
        assert all(mv[i].face != mv[i + 1].face for i in range(len(mv) - 1))
    assert len(commuting_variants("U D R L F B U D", cap=5)) == 5


# --------------------------------------------------------------------------------------------- candidate pool
def _pool(draw: int, L: int = 6, **kw):
    mv = random_scramble(L, draw)
    x = SOLVED.apply_all(mv)
    first = stage_solve(x, policy_for_stage("random_moves", L), scramble_moves=mv)
    return near_shortest_candidates(x, first["solution"], mv, **kw), x, mv, first


def test_candidates_are_verified_in_both_models_and_deterministic():
    kw = dict(slack=2, max_candidates=16, timeout_s=120.0)
    a, x, mv, first = _pool(OFF + 690, **kw)
    b, *_ = _pool(OFF + 690, **kw)
    assert not a["search_timed_out"] and a["reproducible"]                 # exhaustive or capped, never by time
    strip = lambda p: [(c["moves"], c["source"]) for c in p["candidates"]]  # noqa: E731
    assert strip(a) == strip(b)
    assert a["candidates"][0]["moves"] == first["solution"] and a["candidates"][0]["is_first"]
    assert a["rejected"] == [] and len({c["moves"] for c in a["candidates"]}) == len(a["candidates"])
    for c in a["candidates"]:
        v = c["verification"]
        assert v["ok"] and v["cubie_solved"] and v["geometric_solved"] and v["geometric_input_agrees"]
        assert x.apply_all(parse(c["moves"])) == SOLVED
        assert c["length"] <= a["first_length"] + 2
    assert a["search_found"] >= 1


def test_candidate_pool_refuses_a_wrong_first_solution():
    mv = random_scramble(6, OFF + 691)
    with pytest.raises(ValueError):
        near_shortest_candidates(SOLVED.apply_all(mv), "U R", mv, timeout_s=5.0)
    with pytest.raises(ValueError):
        near_shortest_candidates(SOLVED.apply_all(mv), "U", mv, slack=-1)


# --------------------------------------------------------------------------------------------- choice
def _c(moves, ops, h, ro, length=None):
    return {"moves": moves, "length": length if length is not None else len(moves.split()),
            "cost": None if ops is None else {"ops_incl_t0": ops, "handoffs": h, "reorients": ro}}


def test_choose_minimum_cost_with_tie_breaks():
    pool = [_c("U R F", 30, 20, 6), _c("R U F", 28, 18, 6), _c("F U R", 28, 16, 8), _c("U F R", None, None, None)]
    assert CC.choose(pool)["moves"] == "F U R"                     # ops tie (28) -> fewer handoffs
    pool += [_c("B U R", 28, 16, 8)]
    assert CC.choose(pool)["moves"] == "B U R"                     # full tie -> lexicographic ("B" < "F")
    pool += [_c("D2 U", 28, 16, 8)]
    assert CC.choose(pool)["moves"] == "D2 U"                      # full cost tie -> fewer moves first
    assert CC.choose([_c("U", None, None, None)]) is None          # an unplannable candidate is never chosen
    assert CC.choose(pool, max_length=1) is None


def test_objectives_differ_as_documented():
    pool = [_c("A1", 50, 30, 10, length=10), _c("B1", 51, 26, 12, length=12)]
    assert CC.choose(pool, "ops")["moves"] == "A1"                      # 50 ops < 51
    assert CC.choose(pool, "handoffs_regrasps")["moves"] == "B1"        # 38 handoffs + reorients < 40
    with pytest.raises(ValueError):
        CC.choose(pool, "fewest_turns")


def test_implied_success_formula():
    assert CC.implied_success(0, 0.02) == 1.0 and CC.implied_success(10, 0.0) == 1.0
    assert CC.implied_success(50, 0.02) == pytest.approx(0.98 ** 50) == pytest.approx(0.36417, abs=1e-5)
    assert CC.implied_success(100, 0.0338) == pytest.approx(0.9662 ** 100)
    assert CC.PER_OP_FAILURE == {"pr2_interim_2.0pct": 0.020, "pooled_pr2_d10_3.38pct": 0.0338}
    with pytest.raises(ValueError):
        CC.implied_success(5, 1.5)


# --------------------------------------------------------------------------------------------- cost model fixtures
@pytest.mark.parametrize("draw", (938000, 938003, 938007))
def test_cost_model_matches_committed_s0_plan_specs(planner, draw):
    """The committed S0 specs (planner-only, G4 round-2 set) are the fixtures: plan_cost of their solution reproduces
    their recorded step counts and the runner's op counts."""
    spec = json.loads((P.HERE / "s0_dryrun" / "specs" / f"spec_{draw}.json").read_text(encoding="utf-8"))
    cost = CC.plan_cost(planner, spec["meta"]["moves"])
    counts = P.plan_counts(spec["steps"])
    ops = RN.plan_op_counts(spec["steps"])
    assert cost["plan_cost"] == spec["plan_cost"]
    assert (cost["handoffs"], cost["reorients"], cost["turns"], cost["ops_incl_t0"]) == \
        (counts["handoffs"], counts["reorients"], counts["turns"], counts["ops_incl_t0"])
    assert (cost["a_to_b"], cost["b_to_a"], cost["reorients"], cost["turns"]) == \
        (ops["a_to_b"], ops["b_to_a"], ops["carry"], ops["turn"])
    assert cost["ops_incl_t0"] == sum(ops.values())


def test_cost_aware_solve_never_worse_than_first_and_is_deterministic(planner):
    rule = P.DrawRule("random_moves", OFF, 6)
    a = CC.cost_aware_solve(692, rule, planner, slack=2, max_candidates=16, timeout_s=120.0)
    b = CC.cost_aware_solve(692, rule, planner, slack=2, max_candidates=16, timeout_s=120.0)
    assert a["draw_seed"] == OFF + 692 and a["status"] == "OK" and a["all_verified_both_models"]
    assert a["pool"]["reproducible"] and a["chosen"] == b["chosen"] and a["candidates"] == b["candidates"]
    for obj in CC.OBJECTIVES:
        assert CC.cost_key(a["chosen"][obj], obj) <= CC.cost_key(a["first"], obj)
    assert a["chosen_ops_by_slack"]["2"] == a["chosen"]["ops"]
    for s in ("0", "1"):                                           # a smaller pool is never better
        assert CC.cost_key(a["chosen_ops_by_slack"][s]) >= CC.cost_key(a["chosen"]["ops"])
    s = CC.summarise([a])
    assert s["n_ok"] == 1 and s["first"]["ops_incl_t0"] >= s["chosen_ops"]["ops_incl_t0"]


def test_study_cli_uses_only_the_d49_development_range(tmp_path):
    assert CC.parse_stage("short:8:880100:40")[0] == "L8" and CC.parse_stage("uniform:880400:20")[0] == "uniform"
    for bad in ("short:10:52000:3", "short:10:752000:3", "uniform:528151:2", "short:8:880990:20", "short:8:1"):
        with pytest.raises(ValueError):
            CC.parse_stage(bad)
        assert CC.main(["study", "--stage", bad, "--out", str(tmp_path / "x.json")]) == 2
    (tmp_path / "exists.json").write_text("{}")
    assert CC.main(["study", "--stage", "short:6:880690:1", "--out", str(tmp_path / "exists.json")]) == 2
