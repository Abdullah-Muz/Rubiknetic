"""D49 G6 skipped-draw rule (review R4): synthetic trial lists, compile summaries and plan specs in a temporary folder.
No planner, solver, compile or simulation runs (the specs are hand-written g6 blocks)."""
from __future__ import annotations

import hashlib
import json

import pytest

import g6_draws as GD

RULE = {"kind": "random_moves", "offset": 700000, "length": 10, "step": 1000}


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def draw(seed, r):
    return seed + 700000 + 1000 * r


def summary(base, name, rows):
    """rows: [(draw, fail or None, gate_failed)] -> a g6_compile-shaped summary file; returns its registry entry."""
    s = {"meta": {"seeds": [d for d, _f, _g in rows], "specs": [], "planner_data_sha256": dict(GD.PLANNER_DATA)},
         "records": [{"j": j, "moves": "U", "fail": f} for j, (_d, f, _g) in enumerate(rows)],
         "g6_gates": {str(d): {"gates_failed": ["x"] if g else []} for d, f, g in rows if f is None},
         "g6_gates_failed": [str(d) for d, f, g in rows if f is None and g]}
    p = base / name
    p.write_text(json.dumps(s))
    return {"path": name, "sha256": _sha(p)}


def spec(base, seed, r, status):
    p = base / f"spec_{seed}_{r}.json"
    p.write_text(json.dumps({"g6": {"trial_seed": seed, "r": r, "draw_seed": draw(seed, r), "status": status}}))
    return {"spec": p.name, "spec_sha256": _sha(p)}


def trial(seed, r):
    return {"tid": f"t{seed}", "seed": seed, "r": r, "draw_rule": RULE, "draw_seed": draw(seed, r)}


@pytest.fixture
def good(tmp_path):
    """Trial 34000 at r = 3 after a planner failure (spec), a compile failure and a gate failure; trials 34001-34059
    at r = 0 (60 trials, 3 skipped draws = 4.8 % <= 5 %)."""
    others = [trial(s, 0) for s in range(34001, 34060)]
    cs = summary(tmp_path, "sum1.json", [(draw(34000, 1), {"kind": "ik", "why": "x"}, False),
                                         (draw(34000, 2), None, True), (draw(34000, 3), None, False)]
                 + [(t["draw_seed"], None, False) for t in others])
    doc = {"mode": "scored", "compile_summaries": [cs], "trials": [trial(34000, 3)] + others,
           "skipped_draws": [
               {"seed": 34000, "r": 0, "draw_seed": draw(34000, 0), "reason": "planner_failure",
                "evidence": spec(tmp_path, 34000, 0, "PLANNER_FAILURE")},
               {"seed": 34000, "r": 1, "draw_seed": draw(34000, 1), "reason": "compile_failure",
                "evidence": {"compile_summary": "sum1.json"}},
               {"seed": 34000, "r": 2, "draw_seed": draw(34000, 2), "reason": "g6_gate_failure",
                "evidence": {"compile_summary": "sum1.json"}}]}
    return tmp_path, doc


def probs(base, doc, mode=None):
    return GD.skipped_draw_problems(doc, base, mode)


def test_a_complete_listed_chain_passes(good):
    base, doc = good
    assert probs(base, doc) == ([], [])


def test_unlisted_skip_is_a_problem(good):
    base, doc = good
    doc["skipped_draws"].pop(1)
    p, _ = probs(base, doc)
    assert any("draws r = [1] before its draw r = 3 are not listed" in x for x in p), p


def test_listing_a_draw_at_or_after_the_trials_r(good):
    base, doc = good
    doc["skipped_draws"].append({"seed": 34000, "r": 3, "draw_seed": draw(34000, 3), "reason": "g6_gate_failure",
                                 "evidence": {"compile_summary": "sum1.json"}})
    p, _ = probs(base, doc)
    assert any("r is not below its trial's r" in x for x in p) and any("compiled cleanly" in x for x in p), p


def test_reason_outside_the_rule(good):
    base, doc = good
    doc["skipped_draws"][1]["reason"] = "looked_hard"
    p, _ = probs(base, doc)
    assert any("'looked_hard' is not a permitted skip reason" in x for x in p), p


def test_a_clean_compile_cannot_be_listed_as_failed(good):
    """The R4 hole: a draw whose plan compiled and passed the gate listed as skipped and replaced."""
    base, doc = good
    s2 = summary(base, "sum2.json", [(draw(34100, 0), None, False), (draw(34100, 1), None, False)])
    doc["compile_summaries"].append(s2)
    doc["trials"].append(trial(34100, 1))
    doc["skipped_draws"].append({"seed": 34100, "r": 0, "draw_seed": draw(34100, 0), "reason": "compile_failure",
                                 "evidence": {"compile_summary": "sum2.json"}})
    p, _ = probs(base, doc)
    assert any("compiled cleanly and passed the G6 gate" in x for x in p), p


def test_harness_compile_exception_is_not_a_permitted_reason(good):
    base, doc = good
    s2 = summary(base, "sum2.json", [(draw(34100, 0), {"kind": "harness", "why": "x"}, False),
                                     (draw(34100, 1), None, False)])
    doc["compile_summaries"].append(s2)
    doc["trials"].append(trial(34100, 1))
    doc["skipped_draws"].append({"seed": 34100, "r": 0, "draw_seed": draw(34100, 0), "reason": "compile_failure",
                                 "evidence": {"compile_summary": "sum2.json"}})
    p, _ = probs(base, doc)
    assert GD.COMPILE_FAIL_KINDS_NOT_PERMITTED == ("harness",)
    assert any("'harness' is not a permitted skip reason" in x for x in p), p


def test_a_draw_compiled_twice_is_a_problem(good):
    base, doc = good
    doc["compile_summaries"].append(summary(base, "sum2.json", [(draw(34000, 1), None, False)]))
    p, _ = probs(base, doc)
    assert any(f"draw {draw(34000, 1)} appears in 2 compile summaries" in x for x in p), p


def test_evidence_must_be_registered_and_hashed(good):
    base, doc = good
    doc["skipped_draws"][1]["evidence"] = {"compile_summary": "other.json"}
    (base / doc["skipped_draws"][0]["evidence"]["spec"]).write_text("{}")
    p, _ = probs(base, doc)
    assert any("not in the registered compile summary 'other.json'" in x for x in p), p
    assert any("evidence spec SHA-256 differs" in x for x in p), p
    (base / "sum1.json").write_text("{}")
    p, _ = probs(base, doc)
    assert any("compile summary SHA-256 differs" in x for x in p), p


def test_spec_status_must_match_the_reason(good):
    base, doc = good
    doc["skipped_draws"][0]["evidence"] = spec(base, 34000, 0, "PLANNED_NOT_COMPILED")
    p, _ = probs(base, doc)
    assert any("status 'PLANNED_NOT_COMPILED' != 'PLANNER_FAILURE'" in x for x in p), p


def test_wrong_draw_and_duplicates(good):
    base, doc = good
    doc["skipped_draws"].append(dict(doc["skipped_draws"][1]))
    doc["skipped_draws"][2] = {**doc["skipped_draws"][2], "draw_seed": 1}
    p, _ = probs(base, doc)
    assert any("listed twice" in x for x in p) and any("!= the trial's rule value" in x for x in p), p


def test_stop_fraction_and_max_r(good):
    base, doc = good
    doc["trials"] = doc["trials"][:20]                       # 3 of 23 draws skipped = 13 %
    doc["compile_summaries"] = [summary(base, "sum3.json", [(draw(34000, 1), {"kind": "ik"}, False),
                                                            (draw(34000, 2), None, True),
                                                            (draw(34000, 3), None, False)]
                                        + [(t["draw_seed"], None, False) for t in doc["trials"][1:]])]
    for s in doc["skipped_draws"][1:]:
        s["evidence"] = {"compile_summary": "sum3.json"}
    p, w = probs(base, doc, "scored")
    assert any("the pre-registration does not freeze" in x for x in p), p
    p, w = probs(base, doc, "smoke")
    assert p == [] and any("does not freeze" in x for x in w)
    doc["trials"][0] = trial(34000, GD.MAX_R + 1)
    p, _ = probs(base, doc, "smoke")
    assert any(f"outside 0..{GD.MAX_R}" in x for x in p), p


def test_trial_draw_must_have_compiled_cleanly(good):
    base, doc = good
    doc["trials"].append(trial(34200, 0))                    # in no summary
    p, _ = probs(base, doc)
    assert any("t34200: its draw" in x and "(0 found)" in x for x in p), p
