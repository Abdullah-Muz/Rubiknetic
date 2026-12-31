"""D49: reliability update (D10 + PR2 interim). Reads the committed D10 records and the committed result JSON only;
never reads any pilot_r2 file (the PR2 part is checked for internal consistency from the committed JSON)."""
from __future__ import annotations

import json
import math

import pytest
from scipy.stats import beta, binom, fisher_exact

import reliability_update as RU

RESULT = RU.HERE / "results" / "reliability_update_pr2_interim_2026-12-19.json"
REPORT = RU.HERE / "RELIABILITY_UPDATE_PR2_INTERIM.md"


def _close(a, b) -> bool:
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(_close(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
    return a == b


@pytest.fixture(scope="module")
def d10():
    assert "pilot_r2" not in str(RU.D10_DIR)
    recs, _ = RU.load(RU.record_paths(RU.D10_DIR, RU.D10_TIDS, RU.D10_TIDS))
    return {t: RU.tour_ops(r) for t, r in recs.items()}


@pytest.fixture(scope="module")
def res():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_d10_counts_reproduce_the_ledger_and_split(d10):
    t = RU.tally(d10)
    got = {k: (v["k_any"], v["n"]) for k, v in t.items()}
    assert got == {"t0": (0, 6), "a_to_b": (4, 34), "b_to_a": (0, 30), "carry": (2, 22), "turn": (0, 24),
                   "all": (6, 116)}                              # G6 brief §1.3 case A (FACT)
    assert (t["all"]["k_end"], t["all"]["k_limit"]) == (4, 2)  # 3 A7d stops + s28149 A2/I1; 2 carries completed
    assert (RU.tally(d10, "c1")["all"]["k_any"], RU.tally(d10, "c1")["all"]["n"]) == (4, 64)
    assert (RU.tally(d10, "straddle")["all"]["k_any"], RU.tally(d10, "straddle")["all"]["n"]) == (2, 52)
    assert all(not x["unattributed_phases"] for x in d10.values())
    assert [x for x in d10 if d10[x]["g4_pass"]] == ["s28145", "s28146"]


def test_committed_d10_part_equals_recomputation(d10, res):
    assert res["tallies"]["D10"] == RU.tally(d10)
    assert json.loads(json.dumps(d10)) == res["tours"]["D10"]


def test_committed_pr2_part_is_consistent(res):
    pr2 = res["tours"]["PR2"]
    assert sorted(pr2) == list(RU.PR2_TIDS)
    assert sorted(res["meta"]["inputs_sha256"]) == sorted(f"{t}.json" for t in RU.D10_TIDS + RU.PR2_TIDS)
    assert res["meta"]["inputs_unchanged_after_read"] is True and "P-203" in res["meta"]["interim"]
    assert res["tallies"]["PR2"] == RU.tally(pr2)
    assert res["tallies"]["pooled"] == RU.tally({**res["tours"]["D10"], **pr2})
    for name in ("D10", "PR2", "pooled"):
        a = res["tallies"][name]["all"]
        assert a["k_any"] == a["k_end"] + a["k_limit"]
        r = res["estimates"][name]["any"]
        assert _close(r, RU.rate(a["k_any"], a["n"]))
        assert _close(res["projections"][f"{name}:any"], RU.projections(r))


def test_record_paths_refuse_other_tours_and_logs(tmp_path):
    with pytest.raises(ValueError):
        RU.record_paths(tmp_path, ("s28157",), RU.PR2_TIDS)
    with pytest.raises(ValueError):
        RU.record_paths(tmp_path / "logs", ("s28151",), RU.PR2_TIDS)
    assert [p.name for p in RU.record_paths(tmp_path, RU.PR2_TIDS, RU.PR2_TIDS)] == [f"{t}.json" for t in RU.PR2_TIDS]


def test_arithmetic():
    assert RU.N_FULL == pytest.approx(98.4) and RU.OPS_PER_MOVE == pytest.approx(4.87)
    assert RU.p_needed(0.8, RU.N_FULL) == pytest.approx(0.002265, abs=1e-6)          # D48 §3.1: 0.227 %
    assert [x["solves"] for x in RU.clean_run_rule()] == [14, 22, 30]
    assert RU.solve_success(6 / 116, 98) == pytest.approx(0.0055, abs=2e-4)          # brief §7.2: 0.55 %
    for k, n in ((0, 81), (3, 150), (9, 266)):
        lo, hi = RU.jeffreys(k, n)
        assert hi == pytest.approx(beta.ppf(0.975, k + 0.5, n - k + 0.5))
        assert RU.binom_sf(max(k, 1), n, 0.01) == pytest.approx(binom.sf(max(k, 1) - 1, n, 0.01))
    assert RU.fisher_one_sided(3, 69, 0, 81) == pytest.approx(fisher_exact([[3, 66], [0, 81]], "greater")[1])
    assert RU.p_rule_met(0.9, 14, 0) == pytest.approx(0.9 ** 14)
    assert RU.p_rule_met(0.9, 22, 1) == pytest.approx(0.9 ** 22 + 22 * 0.1 * 0.9 ** 21)


def test_per_skill_mc_is_seeded():
    t = {k: {"k_any": 1, "n": 40} for k in RU.KINDS}
    a, b = RU.per_skill_mc(t, draws=2000), RU.per_skill_mc(t, draws=2000)
    assert a == b and a["S_point"] == pytest.approx(math.prod((39 / 40) ** m for m in RU.MIX.values()))


def test_report_quotes_the_committed_numbers(res):
    text = REPORT.read_text(encoding="utf-8")
    for name in ("D10", "PR2", "pooled"):
        a = res["tallies"][name]["all"]
        assert f"{a['k_any']}/{a['n']}" in text and f"{a['k_end']}/{a['n']}" in text
        full = res["projections"][f"{name}:any"]["full solve (about 20 moves)"]
        assert f"{100 * full['S']:.1f} %" in text
    assert "interim" in text and "P-203" in text and "6 of 10" in text
