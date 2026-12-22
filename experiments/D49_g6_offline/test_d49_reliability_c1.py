"""D49: G6 reliability projections on PR2's c1 operations only (reliability_c1.py). Reads only committed result JSON
(the final PR2 reliability result and the cost-aware study); never a pilot_r2 / pilot_r3 file."""
from __future__ import annotations

import json
import math

import pytest

import reliability_c1 as RC
import reliability_update_final as RF

REPORT = RC.HERE / "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md"


def _close(a, b) -> bool:
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(_close(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-10)
    return a == b


@pytest.fixture(scope="module")
def res():
    return json.loads(RC.OUT_C1.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def final():
    return json.loads(RC.FINAL_RESULT.read_text(encoding="utf-8"))


def test_moment_closed_form_matches_quadrature_and_uniform_identity():
    for a, b in ((1.0, 142.0), (0.5, 141.5), (1.0, 424.0), (0.5, 423.5)):
        for m in (1, 28, 49, 100, 1400):
            assert math.isclose(RC.moment(a, b, m), RC.expect(lambda p, m=m: (1 - p) ** m, a, b), rel_tol=1e-8)
    for m in (10, 50, 282):                                   # Beta(1, b): E[(1 - p)^m] = b / (b + m)
        assert math.isclose(RC.moment(1.0, 142.0, m), 142 / (142 + m), rel_tol=1e-12)
    assert math.isclose(RC.expect(lambda p: 1.0, 0.5, 141.5), 1.0, rel_tol=1e-9)


def test_inputs_are_the_c1_tours_of_pr2(final):
    c1 = RC.c1_inputs(final)
    assert c1["tids"] == ["s28152", "s28154", "s28156", "s28158", "s28160"]       # even seeds = c1 (PR2 parity rule)
    assert (c1["k"], c1["n"], c1["tours"], c1["tours_passed"]) == (0, 141, 5, 5)
    assert sum(c1["exec_ops_per_tour"]) == 141 and math.isclose(c1["mean_ops_per_tour"], 28.2)
    assert c1["pr2_tour_pass_iff_no_failing_op"] is True
    sc = RC.scenarios(c1)
    assert sc["pr3_pass_alone"]["n"] == 282 and sc["pr3_pass_pooled"]["n"] == 423
    assert sc["now"]["conditional"] is None and sc["pr3_pass_alone"]["conditional"] == "PR3 passes 10/10"


def test_committed_result_recomputes(res, final):
    study = json.loads(RF.COST_STUDY.read_text(encoding="utf-8"))
    live = json.loads(json.dumps(RC.build(final, study)))
    assert _close(live, res)
    assert all(res["checks"].values()), res["checks"]
    assert res["meta"]["records_read"].startswith("none")


def test_frequentist_ends_and_orderings(res):
    for name in RC.SCENARIOS:
        for st in RF.STAGES:
            for ch in RF.CHOICES:
                r = res["stages"][name][st][ch]
                f = r["frequentist"]
                assert f["S_at_p_zero"] == 1.0
                assert f["S_at_cp95_upper"] < f["S_at_one_sided_upper"] < 1.0
                for prior in RC.PRIORS:
                    b = r["bayes"][prior]
                    lo, hi = b["S_cred90"]
                    assert lo < b["S_mean"] < hi <= 1.0
                    pl = b["pilot"]
                    assert pl["3"]["P_all_pass"] < b["S_mean"] < pl["3"]["P_ge_1_pass"]
                    assert b["P_stage_S_zero_pass"]["20"] < b["P_stage_S_zero_pass"]["10"]
                    assert 0.0 < b[f"P_clean_{RC.CLEAN_RUN}_of_{RC.CLEAN_RUN}"] < b["S_mean"]
                # Jeffreys puts more mass near 0 than the uniform prior: more optimistic with 0 events
                assert r["bayes"]["jeffreys"]["S_mean"] > r["bayes"]["uniform"]["S_mean"]
    now, pooled = res["stages"]["now"]["uniform"]["first"], res["stages"]["pr3_pass_pooled"]["uniform"]["first"]
    assert pooled["bayes"]["uniform"]["S_mean"] > now["bayes"]["uniform"]["S_mean"]       # more clean exposure helps
    assert now["frequentist"]["zero_failure_ops_still_needed"] > pooled["frequentist"]["zero_failure_ops_still_needed"]


def test_known_values(res):
    """Anchors quoted in draft v2 §6.4 (rounded there)."""
    assert math.isclose(res["pr3_predictive_10_of_10"]["uniform"], 142 / 424, rel_tol=1e-12)     # 0.335 (P-211 (c))
    l10 = res["stages"]["now"]["L10"]["first"]
    assert round(100 * l10["frequentist"]["S_at_one_sided_upper"], 1) == 34.4
    assert math.isclose(l10["frequentist"]["p_one_sided_upper"], 0.02102221495123676, rel_tol=1e-9)


def test_v2_quotes_the_result(res):
    """Every percentage in the §6.4 tables of draft v2 comes from the committed result (rounded to 0.1)."""
    text = REPORT.read_text(encoding="utf-8")
    sec = text.split("### 6.4 Reliability basis", 1)[1].split("\n## ", 1)[0]
    for name, st, ch, key, val in _quoted(res):
        assert f"{100 * val:.1f}" in sec, (name, st, ch, key, val)


def _quoted(res):
    out = []
    for name in RC.SCENARIOS:
        for st in ("L10", "uniform"):
            r = res["stages"][name][st]["first"]
            out.append((name, st, "first", "S@ub", r["frequentist"]["S_at_one_sided_upper"]))
            for prior in RC.PRIORS:
                b = r["bayes"][prior]
                out += [(name, st, "first", f"{prior}:mean", b["S_mean"]),
                        (name, st, "first", f"{prior}:lo", b["S_cred90"][0]),
                        (name, st, "first", f"{prior}:P80", b["P_S_ge_80pct"])]
    return out
