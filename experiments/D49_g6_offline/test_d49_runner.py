"""D49 C4: G6 trial-list schema, dry-run validation, budget estimates (synthetic inputs only; no execution)."""
from __future__ import annotations

import copy
import hashlib
import json

import pytest

import d49_readonly as RO
import g6_pipeline as P
import g6_runner as RN

OFF = 880000
D10 = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"


@pytest.fixture(scope="module")
def planner():
    return P.Planner()


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _fake_compile(spec):
    """Synthetic compile output with the recorded op layout (FACT, D10 compiled plans): one op per plan step."""
    kind = {"handoff": None, "reorient": "carry", "turn": "turn"}
    ops = []
    for s in spec["steps"]:
        if s["kind"] == "turn":
            ops.append({"op": "turn", "move": s["move"]})
        elif s["kind"] == "handoff":
            ops.append({"op": "b_receive" if s["edge"][1] == "A" else "a_receive"})
        else:
            ops.append({"op": kind[s["kind"]]})
    return {"ops": ops, "fail": None, "search": {"expansions": len(ops), "dead_ends": 0}}


@pytest.fixture(scope="module")
def trials_dir(tmp_path_factory, planner):
    d = tmp_path_factory.mktemp("g6trials")
    rule = P.DrawRule("random_moves", OFF, 8)
    trials = []
    for i, seed in enumerate((100, 101)):
        spec = P.build_plan_spec(seed, rule, settings=P.SolverSettings(target_length=8, timeout_s=10.0),
                                 planner=planner)
        sp = d / f"spec_{seed}.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        cp = d / f"plan_{seed}.json"
        cp.write_text(json.dumps(P.attach_compile(spec, _fake_compile(spec))), encoding="utf-8")
        g = spec["g6"]
        trials.append({"exp": "G6-dev", "tid": f"g6_{seed}", "seed": seed, "hold": ("c1", "straddle")[i],
                       "scored": False, "draw_rule": g["draw_rule"], "draw_seed": g["draw_seed"], "r": 0,
                       "scramble": {"cubie": g["scramble"]["cubie"], "moves": g["scramble"]["moves"]},
                       "solution": g["solution"], "plan_spec": sp.name, "plan_spec_sha256": _sha(sp),
                       "plan": cp.name, "plan_sha256": _sha(cp)})
    doc = {"mode": "smoke",
           "config": {"min_free_mem_gb": 4.0, "min_free_disk_gb": 5.0, "void_policy": "fail",
                      "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},
                      "seed_ranges": [[100, 199]], "workers": 1, "compute_cap_h": 100.0,
                      "per_solve_wall_cap_h": 12.0},
           "skipped_draws": [], "trials": trials}
    return d, doc


def test_dry_run_ok(trials_dir, planner):
    d, doc = trials_dir
    r = RN.validate_trials(doc, base=d, planner=planner, replan=True)
    assert r["ok"], r["problems"]
    assert len(r["warnings"]) == 2                         # test draws are in a listed used range: smoke warns
    assert all(t["plan"] == "compiled" and t["estimate"]["sim_s"] > 0 for t in r["trials"])


def _bad(trials_dir, planner, f):
    d, doc = trials_dir
    doc2 = copy.deepcopy(doc)
    f(doc2, d)
    return RN.validate_trials(doc2, base=d, planner=planner)


def test_dry_run_detects_problems(trials_dir, planner, tmp_path):
    def has(r, s):
        return any(s in p for p in r["problems"])

    assert has(_bad(trials_dir, planner, lambda doc, d: doc["trials"][0].update(plan_spec_sha256="0" * 64)),
               "plan spec sha256")
    assert has(_bad(trials_dir, planner, lambda doc, d: doc["trials"][0].update(seed=5)), "seed_ranges")
    assert has(_bad(trials_dir, planner, lambda doc, d: doc["trials"][1].update(tid="g6_100")), "duplicate tid")
    assert has(_bad(trials_dir, planner, lambda doc, d: doc["trials"][0].update(draw_seed=OFF + 1)),
               "draw_seed")
    assert has(_bad(trials_dir, planner, lambda doc, d: doc["trials"][0]["config"] if False else
                    doc["config"].pop("compute_cap_h")), "compute_cap_h")
    assert has(_bad(trials_dir, planner, lambda doc, d: doc["config"].update(compute_cap_h=1.0)), "compute_cap_h")
    assert has(_bad(trials_dir, planner, lambda doc, d: doc["config"].update(min_free_mem_gb=2.1)),
               "min_free_mem_gb")
    assert has(_bad(trials_dir, planner, lambda doc, d: doc["trials"][0].pop("plan")), "fields missing")

    def scored(doc, d):
        doc["mode"] = "scored"
        for t in doc["trials"]:
            t["scored"] = True
    assert has(_bad(trials_dir, planner, scored), "used range")        # scored: a used draw range is a problem

    def corrupt_plan(doc, d):                                          # swap two turn ops in the compiled plan
        t = doc["trials"][0]
        cp = json.loads((d / t["plan"]).read_text(encoding="utf-8"))
        turns = [i for i, o in enumerate(cp["ops"]) if o["op"] == "turn"]
        a, b = turns[0], turns[1]
        cp["ops"][a], cp["ops"][b] = cp["ops"][b], cp["ops"][a]
        bad = tmp_path / "bad_plan.json"
        bad.write_text(json.dumps(cp), encoding="utf-8")
        t["plan"] = str(bad)
        t["plan_sha256"] = _sha(bad)
    r = _bad(trials_dir, planner, corrupt_plan)
    assert has(r, "turn ops != solution") and has(r, "!= identity")


def test_hold_follows_seed_parity(trials_dir, planner):
    """R7: hold = seed parity (even c1, odd straddle; draft §3.2, as G4 P-187 #12 a): a problem in scored mode, a
    warning in smoke mode."""
    def swap(doc, d):
        doc["trials"][0]["hold"], doc["trials"][1]["hold"] = doc["trials"][1]["hold"], doc["trials"][0]["hold"]

    def scored_swap(doc, d):
        swap(doc, d)
        doc["mode"] = "scored"
        for t in doc["trials"]:
            t["scored"] = True
    r = _bad(trials_dir, planner, scored_swap)
    assert any("hold straddle != c1 (seed parity" in p for p in r["problems"]), r["problems"]
    r = _bad(trials_dir, planner, swap)
    assert not any("seed parity" in p for p in r["problems"]) and any("seed parity" in w for w in r["warnings"])


def test_uncompiled_trial_is_noted(trials_dir, planner):
    r = _bad(trials_dir, planner, lambda doc, d: doc["trials"][0].update(plan=None, plan_sha256=None))
    assert r["ok"] and r["trials"][0]["plan"].startswith("not compiled")


def test_budget_constants_recomputed_from_d10():
    recs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(D10.glob("s*.json"))]
    got = RN.per_kind_sim_seconds(recs)
    for k, v in RN.SIM_S_PER_OP.items():
        assert got["per_op"][k] == pytest.approx(v, abs=0.01), k
    assert got["pre_t0"] == pytest.approx(RN.PRE_T0_SIM_S, abs=0.05)


def test_estimate_matches_d48_full_solve():
    """D35 mix via the G6 brief (58.9 handoffs split evenly, 18.5 carries, 20 turns, t0) -> about 1,930 simulated s,
    6.4 h quiet / 9.4 h busy, peak RSS 1.0-1.5 GB, about 90 MB of arrays (D48 §1.2)."""
    e = RN.estimate_solve({"a_to_b": 29.45, "b_to_a": 29.45, "carry": 18.5, "turn": 20, "t0": 1})
    assert 1880 <= e["sim_s"] <= 1980
    assert 6.2 <= e["wall_h"]["quiet"] <= 6.6 and 9.0 <= e["wall_h"]["busy"] <= 9.7
    assert 1000 <= e["peak_rss_mib"]["d44"] and e["peak_rss_mib"]["d48_high"] <= 1550
    assert 85 <= e["disk_mb"] <= 95


def test_memory_gate():
    assert RN.memory_gate(1300, 4, 7.2) == []
    assert RN.memory_gate(1300, 4, 6.0)
    assert RN.memory_gate(1300, 1, None)


def test_run_has_no_execution_path(capsys):
    assert RN.main(["run"]) == 2


def test_g4_runner_import_is_read_only():
    R4 = RO.g4_runner()
    assert R4.FROZEN is False or R4.FROZEN is True            # imported, nothing executed
    assert "PLANNER_FAILURE" in R4.TAXONOMY and set(RN.CONFIG_REQUIRED) >= set(R4.CONFIG_REQUIRED)
