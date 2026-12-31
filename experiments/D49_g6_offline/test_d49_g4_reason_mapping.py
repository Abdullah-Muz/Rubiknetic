"""D49: G6 under BOTH G4 Appendix A failure-reason mappings (P-202 (2); docs/G4_REASON_MAPPING_PROPOSAL.md on branch
g4-postpilot-prep, de3e15f; applied only at the G4 freeze). UNSCORED; no simulation; reads no pilot_r2 file.

The proposal's parts A + B are applied to a COPY of this worktree's criteria.py in a temporary directory (never to a
frozen file in a real worktree; the worktree file's SHA-256 is checked unchanged), loaded under a private module name,
and swapped into the G6 modules that hold the criteria module (``g6_verdict.C``, ``g6_reasons.C``, ``g6_integrity.C``)
for the duration of one test (monkeypatch). The affected G6 checks then run against it with the explicit expected
values of each mapping (``g4_reason_mode``): the D10 reasons (test_d49_reasons, test_d49_verdict), the ten stop-rule
cases, the synthetic dry verdict (test_d49_dry_verdict), and the criteria.py line citations (test_d49_reasons,
test_d49_docs_consistency). Whole test files are run against a full patched copy by ``g4_reason_mapping_copy_check.sh``.
"""
from __future__ import annotations

import copy
import hashlib
import json

import pytest

import d49_readonly as RO
import g4_reason_mode as GRM
import g6_integrity as GI
import g6_reasons as M
import g6_verdict as V

D10 = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
TIDS = ("s28145", "s28146", "s28147", "s28148", "s28149", "s28150")
EXPECT = json.loads((RO.HERE / "results" / "d10_g6_reason_expectations.json").read_text(encoding="utf-8"))
STOPS = ("A7d: drop suspected", "A2/I1 failed", "A2/I1 failed (A separated)", "A2/I1 failed (A empty)",
         "carry loss suspected", "carry/transit start discontinuity", "jam_stop", "jam_stop+R2", "R2", "something new")


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def mapped(tmp_path_factory):
    """(criteria module implementing the P-202 (2) mapping, path of its file). If the worktree's criteria.py already
    implements it (after the G4 freeze), that file itself; otherwise a patched temporary copy."""
    if GRM.in_use() == GRM.MAPPED:
        return RO.criteria(), RO.CRITERIA_PATH
    if GRM.in_use() == GRM.MAPPED_D:
        pytest.skip("criteria.py in use already implements A + B + D (no A + B-only file to test)")
    before = _sha(RO.CRITERIA_PATH)
    work = tmp_path_factory.mktemp("p202_2_copy")
    mod = GRM.patched_criteria(RO.CRITERIA_PATH, work)
    assert _sha(RO.CRITERIA_PATH) == before                       # the worktree's frozen file is untouched
    assert RO.REPO not in RO.Path(mod.__file__).resolve().parents
    return mod, RO.Path(mod.__file__)


@pytest.fixture(scope="module")
def mapped_d(tmp_path_factory):
    """Review D4: (criteria module implementing parts A + B + D, its file): the worktree's file if it already does,
    else a temporary copy patched with the missing parts (never a frozen file in a real worktree)."""
    mode = GRM.in_use()
    if mode == GRM.MAPPED_D:
        return RO.criteria(), RO.CRITERIA_PATH
    before = _sha(RO.CRITERIA_PATH)
    work = tmp_path_factory.mktemp("p204_3_copy")
    mod = GRM.patched_criteria(RO.CRITERIA_PATH, work, parts=("D",) if mode == GRM.MAPPED else ("A", "B", "D"))
    assert _sha(RO.CRITERIA_PATH) == before
    assert RO.REPO not in RO.Path(mod.__file__).resolve().parents
    return mod, RO.Path(mod.__file__)


@pytest.fixture(params=["in_use", "mapped", "mapped_d"])
def crit(request, monkeypatch):
    mod = RO.criteria() if request.param == "in_use" else request.getfixturevalue(request.param)[0]
    for m in (V, M, GI):
        monkeypatch.setattr(m, "C", mod)
    return GRM.mapping_of(mod), mod


def judge(rec):
    """The records of round D10 flew before aiming; only tests on them name the old round (``flown_as``)."""
    return V.evaluate_solve(rec, flown_as="D10")


def _adapted():
    assert "pilot_r2" not in str(D10)
    return {t: V.adapt_g4_record(json.loads((D10 / f"{t}.json").read_text(encoding="utf-8"))) for t in TIDS}


def test_patch_files_are_the_proposal_blocks():
    assert GRM.patch_digest_problems() == []
    for name, _ in GRM.PATCHES:
        text = (GRM.PATCH_DIR / name).read_text(encoding="utf-8")
        assert f"diff --git a/{GRM.CRITERIA_REL} b/{GRM.CRITERIA_REL}" in text, name


def test_mode_detection(mapped, mapped_d):
    assert GRM.in_use() in GRM.MODES
    assert GRM.mapping_of(mapped[0]) == GRM.MAPPED
    assert GRM.mapping_of(mapped_d[0]) == GRM.MAPPED_D              # review D4: part D is told apart from A + B
    if GRM.in_use() == GRM.PRE:
        assert GRM.mapping_of(RO.criteria()) == GRM.PRE and not hasattr(RO.criteria(), "reason_detail")


def test_part_d_patch_is_the_g4_lane_patch_and_moves_no_cited_line(mapped, mapped_d):
    """Review D4: patch 09 copied byte for byte (SHA-256 pinned); its criteria.py hunk inserts below every cited line."""
    assert GRM.patch_digest_problems() == []
    text = (GRM.PATCH_DIR / "reason_mapping_D.patch").read_text(encoding="utf-8")
    assert "STOP_RULES_NAMED_FIRST" in text and f"diff --git a/{GRM.CRITERIA_REL}" in text
    a = mapped[1].read_text(encoding="utf-8").splitlines()
    d = mapped_d[1].read_text(encoding="utf-8").splitlines()
    assert a[:GRM.CRITERIA_PART_D_INSERTED_AFTER] == d[:GRM.CRITERIA_PART_D_INSERTED_AFTER]
    assert max(GRM.CRITERIA_LINE_AFTER_P202_2.values()) < GRM.CRITERIA_PART_D_INSERTED_AFTER
    assert GRM.mapping_of(mapped_d[0]) == GRM.MAPPED_D and mapped_d[0].failure_reason(GRM.PROBE_JAM) == "EXCESS_FORCE"


def test_partial_application_is_refused(tmp_path):
    """Part A without part B is neither mapping: detection raises instead of picking a set of expectations."""
    if GRM.in_use() != GRM.PRE:
        pytest.skip("criteria.py in use already implements the mapping (no PRE base to apply part A alone to)")
    with pytest.raises(GRM.MappingUnknown):
        GRM.mapping_of(GRM.patched_criteria(RO.CRITERIA_PATH, tmp_path, parts=("A",)))
    with pytest.raises(GRM.MappingUnknown):                       # review D4: part D without part B is no mode either
        GRM.mapping_of(GRM.patched_criteria(RO.CRITERIA_PATH, tmp_path / "ad", parts=("A", "D")))


def test_d10_reasons_under_both_mappings(crit):
    """Everything G6 reports for D10 is the same under both mappings except the G4-table (secondary) reason, which has
    each mapping's explicit expected value; the G6 primary reason stays the committed expectation (4cb22ed)."""
    mode, C = crit
    ad = _adapted()
    for t in TIDS:
        e, d, ev = EXPECT["expected"][t], M.g6_reason(ad[t], judge(ad[t])), judge(ad[t])
        assert ev["pass"] is e["pass"] and ev["reason_g4_table"] == GRM.D10_G4_REASON[mode][t], (mode, t)
        assert d["secondary_g4_table"] == GRM.D10_G4_REASON[mode][t], (mode, t)
        if not e["pass"]:
            assert (d["reason"], d["sub_label"], d["op"]) == (e["reason"], e["sub_label"], e["op"]), (mode, t, d)
    assert M.summary({t: M.g6_reason(ad[t], judge(ad[t])) for t in TIDS}) == {
        "HANDOFF_FAILURE / a7d_drop": 2, "HANDOFF_FAILURE / carry_drop": 1, "ROBOT_COLLISION / 5.3 contacts": 1}
    first = {t: judge(ad[t])["first_failed_op"] for t in TIDS}
    assert first["s28147"] == {"index": 4, "op": "carry", "kind": "carry", "reason": "ROBOT_COLLISION"}
    assert [first[t] and first[t]["index"] for t in TIDS] == [None, None, 4, 10, 14, 7]
    assert "ROBOT_COLLISION" in M.g6_reason(ad["s28149"], judge(ad["s28149"]))["also"]
    agg = V.aggregate([judge(ad[t]) for t in TIDS], n_registered=6)
    assert (agg["k_success"], agg["n_started"]) == (2, 6)


@pytest.mark.parametrize("stop", STOPS)
def test_stop_rule_cases_under_both_mappings(crit, stop):
    mode, _C = crit
    r = copy.deepcopy(_adapted()["s28148"])
    r["safe_stop"]["reason"] = stop
    d = M.g6_reason(r, judge(r))
    want = {"A7d: drop suspected": ("M6a", "HANDOFF_FAILURE"), "A2/I1 failed": ("M6b", "HANDOFF_FAILURE"),
            "A2/I1 failed (A separated)": ("M6b", "HANDOFF_FAILURE"), "A2/I1 failed (A empty)": ("M6b", "HANDOFF_FAILURE"),
            "carry loss suspected": ("M6c", "HANDOFF_FAILURE"),
            "carry/transit start discontinuity": ("M6d", "HANDOFF_FAILURE"), "jam_stop": ("M6e", "EXCESS_FORCE"),
            "jam_stop+R2": ("M6e", "EXCESS_FORCE"), "R2": ("M6f", "HANDOFF_FAILURE"), "something new": ("M6z", "OTHER")}
    assert (d["rule"], d["reason"], d["op"]) == (*want[stop], 10)
    assert d["secondary_g4_table"] == GRM.STOP_CASE_G4_REASON[mode][stop], (mode, stop)
    if mode == GRM.MAPPED_D:                                      # review D4: part D makes G4's reason equal G6's
        assert d["secondary_g4_table"] == want[stop][1], stop
    assert d["also"] == ([] if want[stop][1] == "HANDOFF_FAILURE" else ["HANDOFF_FAILURE"])


def test_g6_ids_keep_list_order_under_part_b(crit):
    """Part B ranks ids by the section text order but keeps list order when an id is not G4's (G6's '5.4 scramble',
    '5.1 record-format'), so G6's first failing ids do not move (proposal part B)."""
    _mode, C = crit
    assert C.first_failing_criterion(["[5.4 scramble] x", "[5.4 final-state] y"]) == "5.4 scramble"
    assert C.first_failing_criterion(["[5.1 record-format] x", "[5.1 ops-recorded] y"]) == "5.1 record-format"
    tab = V.G6_FAILURE_REASON_TABLE
    assert C.failure_reason(["[5.1 record-format] G4 record without a G6 block"], tab) == "OTHER"
    assert C.failure_reason(["[5.4 scramble] x", "[5.4 final-state] y"], tab) == "OTHER"


def test_dry_verdict_under_the_mapping(mapped, monkeypatch, tmp_path):
    """The synthetic dry verdict (test_d49_dry_verdict) with the mapped criteria: only reasons_g4_table and the
    per-trial reason_g4_table differ from the committed (PRE) report, by the explicit expected values."""
    import d10_dry_verdict as DV
    from test_d49_dry_verdict import G4_REASON, REPORT
    for m in (V, M, GI):
        monkeypatch.setattr(m, "C", mapped[0])
    rep = DV.dry_verdict(tmp_path / "w")
    committed = json.loads(REPORT.read_text(encoding="utf-8"))
    assert rep["combined_status"] == "REPORTED" and rep["scorers_agree"] and not rep["disagreements"]
    assert rep["fields_compared"] == committed["fields_compared"]
    assert rep["primary"]["reasons_g4_table"] == {"ROBOT_COLLISION": 1, "HANDOFF_FAILURE": 3}
    for k in ("k", "N", "status", "solve_success", "failed_tids", "reasons_g6", "colour_solved"):
        assert committed["primary"][k] == rep["primary"][k], k
    want = json.loads(json.dumps(committed["per_trial"]))
    for row in want.values():
        row["reason_g4_table"] = G4_REASON[GRM.MAPPED].get(row["fixture"])
    assert want == rep["per_trial"]


def test_criteria_citations_after_part_d(mapped_d):
    """Review D4: every cited criteria.py line holds its token in the A + B + D file at the line g4_reason_mode gives."""
    import test_d49_docs_consistency as DC
    unregistered, broken = DC.citation_problems(DC.DOCS, DC.ANCHORS, criteria_mode=GRM.MAPPED_D,
                                                criteria_path=mapped_d[1])
    assert not unregistered and not broken, broken
    text = mapped_d[1].read_text(encoding="utf-8").splitlines()
    for *_x, sources in M.RULES:
        for f, line, tok in sources:
            if f == M.CRITERIA and line:
                n = GRM.criteria_line(line, GRM.MAPPED_D)
                assert DC._token_in(text[n - 1:n], tok), (line, n, tok)


def test_criteria_citations_after_the_mapping(mapped):
    """Every criteria.py line cited by g6_reasons.RULES and by the D49 documents (ANCHORS) holds its token in the mapped
    file at the line g4_reason_mode gives; every moved line is listed (no unlisted line at or above the insertion)."""
    import test_d49_docs_consistency as DC
    text = mapped[1].read_text(encoding="utf-8").splitlines()
    cited = [(line, line, tok) for *_x, sources in M.RULES for f, line, tok in sources if f == M.CRITERIA]
    for key, tok in DC.ANCHORS.items():
        if key.startswith("criteria.py:"):
            a, _, b = key.split(":", 1)[1].partition("-")
            cited.append((int(a), int(b or a), tok))
    assert len(cited) >= 15
    for lo, hi, tok in cited:
        for line in (lo, hi):
            assert line < GRM.CRITERIA_UNCHANGED_BELOW or line in GRM.CRITERIA_LINE_AFTER_P202_2, line
        nlo, nhi = GRM.criteria_line(lo, GRM.MAPPED), GRM.criteria_line(hi, GRM.MAPPED)
        assert nhi - nlo == hi - lo and DC._token_in(text[nlo - 1:nhi], tok), (lo, hi, nlo, nhi, tok)
    unregistered, broken = DC.citation_problems(DC.DOCS, DC.ANCHORS, criteria_mode=GRM.MAPPED,
                                                criteria_path=mapped[1])
    assert not unregistered and not broken, broken
