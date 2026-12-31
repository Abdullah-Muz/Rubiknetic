"""D49 C2: scramble -> solve -> plan pipeline (pure Python; no compile)."""
from __future__ import annotations

import copy
import json
import os

import pytest

import d49_readonly as RO
import g6_pipeline as P
from rubiknetic.cube_logic import SOLVED, invert, parse, random_scramble, to_string

D10_PLANS = RO.REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "pilot_d10"
OFF = 880000                                   # D49 test draw range 880000-880999
FAST = P.SolverSettings(target_length=20, timeout_s=10.0)


@pytest.fixture(scope="module")
def planner():
    return P.Planner()


def test_draw_rule():
    r = P.DrawRule("random_moves", OFF, 10)
    assert r.draw_seed(5) == OFF + 5 and r.draw_seed(5, 2) == OFF + 5 + 2000
    with pytest.raises(ValueError):
        P.DrawRule("random_moves", OFF)
    with pytest.raises(ValueError):
        P.DrawRule("uniform_state", OFF, 10)
    with pytest.raises(ValueError):
        P.DrawRule("bogus", OFF, 3)
    with pytest.raises(ValueError):
        r.draw_seed(1, -1)


def test_draw_collisions():
    assert P.draw_collisions([601000]) and P.draw_collisions([528145]) and P.draw_collisions([OFF + 3])
    assert P.draw_collisions([950000]) == []


def test_make_scramble_both_models():
    sc = P.make_scramble(P.DrawRule("random_moves", OFF, 25), OFF + 1)
    assert sc["models_agree"] is True and sc["moves"] == to_string(random_scramble(25, OFF + 1))
    u = P.make_scramble(P.DrawRule("uniform_state", OFF), OFF + 2)
    assert u["moves_derived_by_solver"] is True and u["models_agree"] is True
    assert SOLVED.apply_all(parse(u["moves"])) == P.uniform_random_state(OFF + 2)


@pytest.fixture(scope="module")
def planner_d10():
    return P.Planner(**{**P.ALLOWED_D10, "exclude_ranks": tuple(P.ALLOWED_D10["exclude_ranks"])})


def test_planner_reproduces_committed_d10_plans(planner_d10):
    """Own allowed-set copy (k8 minus ranks 5, 6) re-plans the six committed D10 plans exactly (steps, cost, unrun
    edges): the planner side of the pipeline is the one the D10 pilot used."""
    planner = planner_d10
    files = sorted(D10_PLANS.glob("seq_*.json"))
    assert len(files) == 6
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        assert d["meta"]["allowed"] == planner.tag
        p = planner.plan(d["meta"]["moves"])
        assert p["steps"] == d["steps"] and p["plan_cost"] == d["plan_cost"] and p["unrun_edges"] == d["unrun_edges"]
        # compiled turn ops of the committed plan equal its move string (used by attach_compile / the runner)
        assert P.compiled_turn_moves(d) == [str(m) for m in parse(d["meta"]["moves"])]


def test_planner_default_reproduces_committed_round2_plans(planner):
    """The default allowed set (round 2: k8 minus ranks 5, 6, 8) re-plans the twelve committed PR2 plans exactly."""
    assert planner.tag == "k8-x568-sg10" and planner.exclude_ranks == (5, 6, 8)
    files = sorted((D10_PLANS.parent / "pilot_r2").glob("seq_*.json"))
    assert len(files) == 12
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        assert d["meta"]["allowed"] == planner.tag
        p = planner.plan(d["meta"]["moves"])
        assert p["steps"] == d["steps"] and p["plan_cost"] == d["plan_cost"] and p["unrun_edges"] == d["unrun_edges"]


def test_finding_target20_does_not_shorten_short_scrambles():
    """FINDING (D48 §3.3 / D-4): at the G6 draft's 'target 20' setting the solver stops at the first solution of at
    most 20 moves, so a 10-move scramble is NOT solved in <= 10 moves (here 20). A short-scramble stage needs
    target_length = L_s (or the inverse scramble) to get the shorter tour D-4 assumes."""
    sc = P.make_scramble(P.DrawRule("random_moves", OFF, 10), OFF + 0)
    long_ = P.solve_scramble(sc, FAST)
    assert long_["reproducible"]
    short = P.solve_scramble(sc, P.SolverSettings(target_length=10, timeout_s=10.0))
    assert long_["length"] > 10 >= short["length"]


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_spec_random_moves_end_to_end(planner, seed):
    spec = P.build_plan_spec(seed, P.DrawRule("random_moves", OFF, 10),
                             settings=P.SolverSettings(target_length=10, timeout_s=10.0), planner=planner,
                             n_alternatives=2, alt_timeout_s=3.0)
    g = spec["g6"]
    assert g["status"] == "PLANNED_NOT_COMPILED"
    assert g["solver"]["length"] <= 10 and g["solver"]["reproducible"]
    ch = g["checks"]
    assert ch["solution_solves_cubie"] and ch["solution_solves_geometric"] and ch["plan_turns_equal_solution"]
    assert ch["colour_solved_after_solution"] == {"cubie": True, "geometric": True, "physical_models_agree": True}
    assert ch["physical_final_is_inverse_scramble"]
    assert g["draw_collisions"]                       # the test range is listed as used, by design
    assert g["counts"]["turns"] == g["solver"]["length"]
    for a in g["alternatives"]:
        assert a["checks"]["solution_solves_cubie"] and a["checks"]["solution_solves_geometric"]
    assert P.verify_plan_spec(spec, planner=planner, resolve=True) == []
    assert json.loads(json.dumps(spec)) == spec       # JSON-clean


def test_spec_uniform_state(planner):
    spec = P.build_plan_spec(10, P.DrawRule("uniform_state", OFF), settings=P.SolverSettings(target_length=22,
                                                                                            timeout_s=15.0),
                             planner=planner)
    g = spec["g6"]
    assert g["status"] == "PLANNED_NOT_COMPILED" and g["solver"]["length"] <= 30
    assert g["checks"]["solution_solves_geometric"] and g["checks"]["plan_turns_equal_solution"]
    assert P.verify_plan_spec(spec, planner=planner) == []
    # a random-state solve plans as a ~100-op tour (G6 draft §6 / D48: about 98 ops)
    assert 60 <= g["counts"]["ops_incl_t0"] <= 140


def test_verify_detects_tampering(planner):
    spec = P.build_plan_spec(3, P.DrawRule("random_moves", OFF, 8), settings=FAST, planner=planner)
    assert P.verify_plan_spec(spec, planner=planner) == []

    def bad(mut):
        s = copy.deepcopy(spec)
        mut(s)
        return P.verify_plan_spec(s, planner=planner)

    assert any("identity" in x for x in bad(lambda s: s["g6"].update(solution=s["g6"]["solution"] + " U")))
    assert any("draw" in x for x in bad(lambda s: s["g6"].update(draw_seed=s["g6"]["draw_seed"] + 1)))
    assert any("recomputed" in x for x in bad(lambda s: s["g6"].update(trial_seed=s["g6"]["trial_seed"] + 1,
                                                                       draw_seed=s["g6"]["draw_seed"] + 1)))
    assert any("re-planning" in x for x in bad(lambda s: s["steps"].insert(0, s["steps"][0])))
    assert any("turn steps" in x for x in bad(lambda s: s["steps"].pop(
        next(i for i, st in enumerate(s["steps"]) if st["kind"] == "turn"))))
    assert any("meta.moves" in x for x in bad(lambda s: s["meta"].update(moves="U")))
    assert any("recolouring" in x for x in bad(lambda s: s["g6"]["recolouring"].update(
        logical_t0={"cp": list(range(8)), "co": [0] * 8, "ep": list(range(12)), "eo": [0] * 12},
        scramble_moves=None, expected_physical_final={"cp": list(range(8)), "co": [0] * 8,
                                                      "ep": list(range(12)), "eo": [0] * 12})))
    assert P.verify_plan_spec({"g6": {}}) == ["not a D49 G6 plan spec (g6.schema)"]


def test_attach_compile_with_recorded_d10_ops(planner):
    """attach_compile on a D10 plan's real compile output (no compile run): turn ops must equal the solution."""
    d = json.loads((D10_PLANS / "seq_528145.json").read_text(encoding="utf-8"))
    seq = d["meta"]["moves"]
    spec = {"meta": {"moves": seq, "allowed": "k8-x56", "seed": None, "note": ""},
            "plan_cost": d["plan_cost"], "steps": d["steps"], "unrun_edges": d["unrun_edges"],
            "g6": {"solution": seq, "status": "PLANNED_NOT_COMPILED"}}
    out = P.attach_compile(spec, {k: d[k] for k in ("ops", "fail", "search")})
    assert out["g6"]["status"] == "COMPILED" and out["ops"] == d["ops"]
    assert spec["g6"]["status"] == "PLANNED_NOT_COMPILED"          # input not modified
    spec2 = copy.deepcopy(spec)
    spec2["g6"]["solution"] = to_string(invert(parse(seq)))
    with pytest.raises(ValueError):
        P.attach_compile(spec2, {k: d[k] for k in ("ops", "fail", "search")})
    failed = P.attach_compile(spec2, {"ops": [], "fail": {"kind": "transit"}, "search": None})
    assert failed["g6"]["status"] == "COMPILE_FAILED"
    with pytest.raises(ValueError):
        P.attach_compile(spec, {"ops": []})


def test_cli_spec_and_verify(tmp_path):
    out = tmp_path / "s.json"
    assert P.main(["spec", "--seed", "4", "--kind", "random_moves", "--length", "6", "--offset", str(OFF),
                   "--timeout", "10", "--out", str(out)]) == 0
    assert P.main(["spec", "--seed", "4", "--kind", "random_moves", "--length", "6", "--offset", str(OFF),
                   "--out", str(out)]) == 2                          # never overwrites
    assert P.main(["verify", str(out)]) == 0


@pytest.mark.skipif(not os.environ.get("RUBIKNETIC_SLOW"), reason="opt-in: RUBIKNETIC_SLOW=1 (about 1-2 min)")
def test_slow_random_state_target20(planner):
    for s in range(20, 25):
        spec = P.build_plan_spec(s, P.DrawRule("uniform_state", OFF), settings=P.SolverSettings(), planner=planner)
        assert spec["g6"]["status"] == "PLANNED_NOT_COMPILED"
        assert P.verify_plan_spec(spec, planner=planner) == []
