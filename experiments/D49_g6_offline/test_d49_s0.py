"""D49 backlog 3: the committed S0 offline dry-run specs re-derive from their draws, and their draws are registered as
offline planning only (no compile, no simulation)."""
from __future__ import annotations

import json

import pytest

import g6_pipeline as P
import s0_dryrun as S0
import seed_audit as SA

D = S0.HERE / "s0_dryrun"


@pytest.fixture(scope="module")
def specs():
    fs = sorted((D / "specs").glob("spec_9380*.json"))
    assert len(fs) == 10
    return [json.loads(f.read_text(encoding="utf-8")) for f in fs]


def test_specs_reverify_and_are_stage_s(specs):
    pl = P.Planner()
    for s in specs:
        g = s["g6"]
        assert P.verify_plan_spec(s, planner=pl) == []
        assert g["draw_rule"] == {"kind": "random_moves", "offset": 900000, "length": 10, "step": 1000}
        assert g["solver"]["length"] == 10 and g["solver"]["reproducible"] and g["solver"]["reason"] == "TARGET_MET"
        assert g["allowed"]["exclude_ranks"] == [5, 6, 8] and g["status"] == "PLANNED_NOT_COMPILED"
        assert "offline planning only" in g["label"]
        assert g["checks"]["colour_solved_after_solution"]["cubie"] and g["checks"]["colour_solved_after_solution"][
            "geometric"]


def test_draws_are_registered_offline_only_and_clear_of_the_g6_candidate(specs):
    g6 = SA.Block(34000, 34999, 700000, 1000, 5)
    for s in specs:
        g = s["g6"]
        rows = SA.registry_rows(g["draw_seed"], g["draw_seed"], "draw")
        assert rows and all("S0 offline" in e.use for e in rows)
        assert any("S0 offline" in e.use for e in SA.registry_rows(g["trial_seed"], g["trial_seed"], "seed"))
        assert not g6.contains_seed(g["trial_seed"]) and not g6.contains_draw(g["draw_seed"])
        assert not g6.contains_draw(g["trial_seed"]) and not g6.contains_seed(g["draw_seed"])


def test_summary_matches_specs(specs):
    sm = json.loads((D / "summary.json").read_text(encoding="utf-8"))
    assert sm["block"]["draws"] == [938000, 938009]
    ops = {r["draw"]: r["counts"]["ops_incl_t0"] for r in sm["per_solve"]}
    for s in specs:
        assert ops[s["g6"]["draw_seed"]] == s["g6"]["counts"]["ops_incl_t0"]
    assert all(r["spec_steps_equal_round2_replan"] for r in sm["per_solve"])
    assert sm["compile_dry_run"]["problems"] == []
    assert sm["compile_dry_run"]["compile_batch_sha256"] == sm["compile_dry_run"]["compile_batch_sha256_expected"]
    assert sm["runner_skeleton_dry_run"]["ok"] is True
    assert sm["runner_exec_dry_run"]["real_execution_enabled"] is False


def test_fake_compile_layout(specs):
    c = S0.fake_compile(specs[0])
    assert len(c["ops"]) == len(specs[0]["steps"]) and c["fail"] is None
    assert P.compiled_turn_moves(c) == [str(m) for m in P.parse(specs[0]["g6"]["solution"])]
