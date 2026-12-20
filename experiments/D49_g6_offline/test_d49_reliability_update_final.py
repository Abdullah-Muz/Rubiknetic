"""D49: reliability update with the FINAL PR2 records. Reads the committed D10 records, the committed result JSON and
the committed cost-aware study only; never reads any pilot_r2 file or the D36 report (the PR2 part and the
cross-checks are checked for internal consistency from the committed JSON)."""
from __future__ import annotations

import json
import math

import pytest

import reliability_update as RU
import reliability_update_final as RF

RESULT = RF.HERE / "results" / "reliability_update_pr2_final_2026-12-20.json"
INTERIM = RF.HERE / "results" / "reliability_update_pr2_interim_2026-12-19.json"
REPORT = RF.HERE / "RELIABILITY_UPDATE_PR2_FINAL.md"


def _close(a, b) -> bool:
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(_close(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
    return a == b


def _rt(x):
    return json.loads(json.dumps(x))


@pytest.fixture(scope="module")
def res():
    return json.loads(RESULT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def study():
    return json.loads(RF.COST_STUDY.read_text(encoding="utf-8"))


def test_d10_part_equals_recomputation(res):
    recs, _ = RU.load(RU.record_paths(RU.D10_DIR, RU.D10_TIDS, RU.D10_TIDS))
    d10 = {t: RU.tour_ops(r) for t, r in recs.items()}
    assert _rt(d10) == res["tours"]["D10"]
    assert res["tallies"]["D10"] == RU.tally(d10)


def test_pr2_part_is_the_ten_tours_and_consistent(res):
    pr2 = res["tours"]["PR2"]
    assert sorted(pr2) == list(RF.PR2_TIDS_FINAL) and len(pr2) == 10
    assert sorted(res["meta"]["inputs_sha256"]) == sorted(f"{t}.json" for t in RU.D10_TIDS + RF.PR2_TIDS_FINAL)
    assert res["meta"]["inputs_unchanged_after_read"] is True
    interim = json.loads(INTERIM.read_text(encoding="utf-8"))
    for name, h in interim["meta"]["inputs_sha256"].items():     # the six interim inputs are unchanged since then
        assert res["meta"]["inputs_sha256"][name] == h
    for t in RU.PR2_TIDS:                                       # and attributed the same way
        assert pr2[t] == interim["tours"]["PR2"][t]
    assert res["tallies"]["PR2"] == RU.tally(pr2)
    a = res["tallies"]["PR2"]["all"]
    assert (a["k_any"], a["k_end"], a["k_limit"], a["n"]) == (4, 1, 3, 265)
    assert [t for t in pr2 if not pr2[t]["g4_pass"]] == ["s28151", "s28153", "s28157"]
    assert {pr2[t]["hold"] for t in pr2 if int(t[1:]) % 2} == {"straddle"}
    assert {pr2[t]["hold"] for t in pr2 if not int(t[1:]) % 2} == {"c1"}
    assert all(not x["unattributed_phases"] for x in pr2.values())


def test_crosschecks_with_brief_and_d36_report(res):
    bc = res["brief_crosscheck"]
    assert bc["agree"] is True and bc["ours"] == bc["brief_1_1a"]
    assert bc["brief_1_1a"] == {k: list(v) if isinstance(v, tuple) else v for k, v in RF.BRIEF_1_1A.items()}
    assert _rt(RF.brief_crosscheck(res["tallies"], res["tours"]["PR2"])) == bc
    d36 = res["d36_crosscheck"]
    assert d36["tour_results_agree"] is True and d36["tour_ending_agrees"] is True
    assert d36["tour_ending_excl_t0_report"] == [1, 255] and d36["report_sha256"].startswith("25fffdc672720ca3")


def test_whole_output_recomputes_from_committed_inputs(res, study):
    assert res["meta"]["cost_study_sha256"] == RU.sha256(RF.COST_STUDY)
    again = _rt(RF.build_final(res["tours"]["D10"], res["tours"]["PR2"], study))
    for key in again:
        if key == "meta":
            assert {k: res["meta"][k] for k in again["meta"]} == again["meta"]
            continue
        assert _close(again[key], res[key]), key


def test_stage_projection_arithmetic(res, study):
    sops = RF.stage_ops(study)
    for st in RF.STAGES:
        for ch in RF.CHOICES:
            ops, row = sops[st][ch]["ops"], res["projections_stages"][st][ch]
            assert row["mean_ops"] == pytest.approx(sum(ops) / len(ops))
            assert RF.mean_success(row["p_needed_for_80pct"], ops) == pytest.approx(0.8, abs=1e-9)
            z = row["zero_failure_ops_to_show_p_needed"]
            assert RU.stats.upper_bound(0, z) <= row["p_needed_for_80pct"] < RU.stats.upper_bound(0, z - 1)
    s = study["stages"]
    for st in RF.STAGES:                                        # the study's own means (COST_AWARE_SOLVE_STUDY §3)
        assert res["projections_stages"][st]["first"]["mean_ops"] == pytest.approx(
            s[st]["summary"]["first"]["ops_incl_t0"], abs=1e-3)
        assert res["projections_stages"][st]["chosen"]["mean_ops"] == pytest.approx(
            s[st]["summary"]["chosen_ops"]["ops_incl_t0"], abs=1e-3)


def test_small_helpers():
    assert RF.zero_failure_ops(0.0024893) == math.ceil(math.log(0.05) / math.log(1 - 0.0024893))
    assert RF.p_needed_mean([98.4]) == pytest.approx(RU.p_needed(0.8, 98.4), rel=1e-9)
    assert RF.mean_success(0.0, [10, 20]) == 1.0
    assert RF.p_all_pass(0.01, 28.3, 10) == pytest.approx(0.99 ** 283)
    with pytest.raises(ValueError):
        RU.record_paths(RF.HERE, ("s28161",), RF.PR2_TIDS_FINAL)
    with pytest.raises(ValueError):
        RU.record_paths(RF.HERE / "logs", ("s28151",), RF.PR2_TIDS_FINAL)


def test_report_quotes_the_committed_numbers(res):
    text = REPORT.read_text(encoding="utf-8")
    for name in ("PR2", "PR2_c1", "PR2_straddle", "pooled"):
        a = res["tallies"][name]["all"]
        assert f"{a['k_any']}/{a['n']}" in text
    assert "1/265" in text and "1/255" in text and "1/124" in text
    for est, words in (("PR2", ("0.41, 3.82",)), ("PR2_straddle", ("8.05",))):
        r = res["estimates"][est]["any"]
        assert f"{100 * r['p']:.2f} %" in text and all(w in text for w in words)
    c1 = res["estimates"]["PR2_c1"]["any"]
    assert c1["k"] == 0 and f"0/141 = 0 % [0, {100 * c1['cp95'][1]:.2f}]" in text
    assert f"{100 * c1['cp95_upper_one_sided']:.2f} %" in text
    for st in RF.STAGES:
        for ch in RF.CHOICES:
            row = res["projections_stages"][st][ch]
            assert f"{100 * row['rates']['PR2:any']['S']:.1f} %" in text
            assert f"{100 * row['p_needed_for_80pct']:.3f} %" in text
    for heading in ("Option A", "Option B", "Option E", "Option D"):
        assert f"**{heading}" in text
    assert "PROPOSAL" in text and "no recommendation" in text.lower()
    assert "RELIABILITY_UPDATE_PR2_INTERIM.md" in text and "post hoc" in text and "Clopper-Pearson" in text
