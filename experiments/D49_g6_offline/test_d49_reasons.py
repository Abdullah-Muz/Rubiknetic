"""D49 item 2: G6 failure-reason mapping (g6_reasons.py) on the committed D10 records adapted as G6 solves (read in
place, never modified) against the expectations committed BEFORE the code (results/d10_g6_reason_expectations.json,
commit 4cb22ed), plus synthetic stop reasons and the rule table's file:line citations. UNSCORED. Does not read any
pilot_r2 file."""
from __future__ import annotations

import copy
import json

import pytest

import d49_readonly as RO
import g4_reason_mode as GRM
import g6_reasons as M
import g6_verdict as V

D10 = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
TIDS = ("s28145", "s28146", "s28147", "s28148", "s28149", "s28150")
EXPECT = json.loads((RO.HERE / "results" / "d10_g6_reason_expectations.json").read_text(encoding="utf-8"))
# the G4-table (secondary) reason depends on which G4 Appendix A mapping the criteria.py in use implements (P-202 (2),
# applied at the G4 freeze): explicit expected values for each in g4_reason_mode; every other value is the same in both
MODE = GRM.in_use()


def judge(rec):
    """These records flew in round D10, before aiming; G4 exempts that round by name, and only tests on them name it (``flown_as``)."""
    return V.evaluate_solve(rec, flown_as="D10")


@pytest.fixture(scope="module")
def adapted():
    assert "pilot_r2" not in str(D10)
    return {t: V.adapt_g4_record(json.loads((D10 / f"{t}.json").read_text(encoding="utf-8"))) for t in TIDS}


@pytest.fixture(scope="module")
def derived(adapted):
    return {t: M.g6_reason(r, judge(r)) for t, r in adapted.items()}


@pytest.mark.parametrize("tid", TIDS)
def test_d10_derived_reason_equals_the_committed_expectation(derived, tid):
    e, d = EXPECT["expected"][tid], derived[tid]
    if e["pass"]:
        assert d["reason"] is None and d["rule"] is None
        return
    assert (d["reason"], d["sub_label"], d["op"], d["secondary_g4_table"]) == (
        e["reason"], e["sub_label"], e["op"], GRM.D10_G4_REASON[MODE][tid]), (tid, MODE, d)
    assert e["secondary_g4_table"] == GRM.D10_G4_REASON[GRM.PRE][tid]     # the committed file = the PRE expectation
    # Naming only (recorded, not hidden; the expectation file is unchanged since 4cb22ed): the expectations name the
    # rule family ("M6") where the code names the sub-rule ("M6a"), and the plan op ("b_receive") where the per-op
    # attribution names the handoff direction ("a_to_b" = g6_verdict.OP_KIND["b_receive"]).
    assert d["rule"].startswith(e["rule"]) and d["op_kind"] == V.OP_KIND.get(e["op_kind"], e["op_kind"]), (tid, d)


def test_d10_summary_and_the_g4_table_finding(derived):
    assert M.summary(derived) == {
        "HANDOFF_FAILURE / a7d_drop": 2, "HANDOFF_FAILURE / carry_drop": 1, "ROBOT_COLLISION / 5.3 contacts": 1}
    # the finding (PRE): all stops OTHER; under the P-202 (2) mapping the G4 lane's proposal section 4 values
    assert {t: derived[t]["secondary_g4_table"] for t in TIDS} == GRM.D10_G4_REASON[MODE], MODE
    assert "ROBOT_COLLISION" in derived["s28149"]["also"]                          # arm_arm contact in the same carry


def _with_stop(rec, reason):
    r = copy.deepcopy(rec)
    r["safe_stop"]["reason"] = reason
    return r


@pytest.mark.parametrize("reason, rule, label, sub", [
    ("A7d: drop suspected", "M6a", "HANDOFF_FAILURE", "a7d_drop"),
    ("A2/I1 failed", "M6b", "HANDOFF_FAILURE", "a2i1_failed"),
    ("A2/I1 failed (A separated)", "M6b", "HANDOFF_FAILURE", "a2i1_failed"),
    ("A2/I1 failed (A empty)", "M6b", "HANDOFF_FAILURE", "a2i1_failed"),
    ("carry loss suspected", "M6c", "HANDOFF_FAILURE", "carry_drop"),
    ("carry/transit start discontinuity", "M6d", "HANDOFF_FAILURE", "start_guard"),
    ("jam_stop", "M6e", "EXCESS_FORCE", "jam_stop"),
    ("jam_stop+R2", "M6e", "EXCESS_FORCE", "jam_stop"),
    ("R2", "M6f", "HANDOFF_FAILURE", "r2"),
    ("something new", "M6z", "OTHER", "unknown_stop_reason"),
])
def test_stop_rule_labels(adapted, reason, rule, label, sub):
    r = _with_stop(adapted["s28148"], reason)
    d = M.g6_reason(r, judge(r))       # stop at op 10, the first failed op
    assert (d["rule"], d["reason"], d["sub_label"], d["op"]) == (rule, label, sub, 10)
    assert d["secondary_g4_table"] == GRM.STOP_CASE_G4_REASON[MODE][reason], MODE    # per case (A + B + D, review D4)


@pytest.mark.parametrize("change, rule, label", [
    (lambda r: r.update(harness_exception="Traceback ..."), "M1", "OTHER"),
    (lambda r: r.update(fault={"id": "TF1", "op": 0}), "M2", "OTHER"),
    (lambda r: r.update(void=True), "M3", "OTHER"),
    (lambda r: r.update(numerical_failures=["nan at step 5"]), "M4", "SIM_NUMERICAL_ERROR"),
])
def test_record_level_rules_come_first(adapted, change, rule, label):
    r = copy.deepcopy(adapted["s28148"])
    change(r)
    d = M.g6_reason(r, judge(r))
    assert (d["rule"], d["reason"]) == (rule, label)


def test_tour_level_only_failure_uses_the_g4_table(adapted):
    r = copy.deepcopy(adapted["s28145"])
    r["state_matches_expected"] = False                          # a 5.4 final-state failure attributed to no op
    d = M.g6_reason(r, judge(r))
    assert (d["rule"], d["reason"], d["sub_label"]) == ("M8", "ILLEGAL_CUBE_STATE", "tour_level")


def test_rule_table_citations_point_at_the_named_tokens():
    """Every rule cites the field's source by file:line (line 0 = anywhere in that file); the cited line must still
    contain the named token (read-only static check; catches a stale citation). criteria.py lines are the PRE file's;
    under the P-202 (2) mapping they are translated by the explicit g4_reason_mode table (checked on the patched copy)."""
    for rid, _cond, _reason, _sub, _fields, sources in M.RULES:
        assert sources, rid
        for f, line, token in sources:
            if f == M.CRITERIA:
                line = GRM.criteria_line(line, MODE)
            text = (RO.REPO / f).read_text(encoding="utf-8").splitlines()
            hay = "\n".join(text) if line == 0 else text[line - 1]
            assert token in hay, (rid, f, line, token)
    assert [r[0] for r in M.RULES] == sorted({r[0] for r in M.RULES}, key=[r[0] for r in M.RULES].index)
