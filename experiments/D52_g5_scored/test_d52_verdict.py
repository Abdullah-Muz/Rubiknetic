"""D52 item 3: the primary verdict on FAKE runs (no render): outcomes, H1 / H2 per cell, intervals, UNKNOWN cap,
camera faults, bumps, INVALID / INCOMPLETE / REPORTED, truth never taken from the executor."""
from __future__ import annotations

import json

import pytest

import d52_testkit as K
from fake_executor import FakeExecutor
from rubiknetic.g5_scoring import placeholders as P
from rubiknetic.g5_scoring import runio as IO
from rubiknetic.g5_scoring import stats as S
from rubiknetic.g5_scoring import verdict as V
from rubiknetic.perception import contract as CT


def _tids(doc, cell):
    return [t["tid"] for t in doc["trials"] if t["cell"] == cell]


def test_reported_verdict_counts_and_criteria(tmp_path):
    doc = K.small_doc()
    nb, br, bu = _tids(doc, "non_bright"), _tids(doc, "bright"), _tids(doc, "bump")
    script = {nb[0]: "identify", nb[1]: "identify_completed", nb[2]: "unknown", nb[3]: "identify", nb[4]: "raise",
              nb[5]: "unknown_camera_fault", br[0]: "identify", br[1]: "unknown", br[2]: "identify",
              bu[0]: "bump_flag", bu[1]: "bump_comp", bu[2]: "bump_miss"}
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor(script), doc)
    v = K.verdict(out, doc, reg)
    assert v["status"] == "REPORTED" and v["in_force"] is False and "NOT IN FORCE" in v["statement"]
    c = v["cells"]["non_bright"]
    assert (c["n"], c["identified"], c["unknown"], c["void"], c["confident_wrong"], c["reported"]) == (6, 3, 2, 1, 0, 3)
    assert c["unknown_by_reason"] == {"camera_fault": 1, "too_many_unknown": 1}
    assert c["identified_ci"] == S.cp_interval(3, 6)
    assert c["h1_upper"] == S.upper_one_sided(0, 3)
    assert c["unperturbed_faults"] == 1 and c["criteria"]["camera_faults"] == "FAIL"
    assert c["criteria"]["H1"] == "UNDERPOWERED"              # 0 confident-wrong but 3 < PH-6 (300) reported
    assert c["criteria"]["H2"] == "UNDERPOWERED"              # n 6 < PH-8 (100)
    assert c["criteria"]["unknown_cap"] == "REPORTED"         # PH-UNK proposal: none
    assert set(c["by_condition"]) == {"clean", "light_shade", "pose_jitter"}
    b = v["cells"]["bump"]
    assert b["bump_by_outcome"] == {"flagged": 1, "compensated": 1, "missed": 1} and b["bump_caught"] == 2
    assert b["criteria"]["bump_rule"] == "FAIL" and b["criteria"]["H2"] == "REPORTED"
    assert v["cells"]["bright"]["criteria"]["H2"] == "REPORTED"   # PH-BRIGHT proposal: no pass line
    assert v["stage_result"] == "FAIL"
    assert v["placeholders"]["PH-7"]["basis"] == "proposal_smoke_only"


def test_cells_are_never_pooled(tmp_path):
    doc = K.small_doc()
    script = {t: "identify" for t in _tids(doc, "non_bright")}
    script.update({t: "unknown" for t in _tids(doc, "bright")})
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor(script), doc)
    v = K.verdict(out, doc, reg)
    assert v["cells"]["non_bright"]["identified"] == 6 and v["cells"]["bright"]["identified"] == 0
    assert v["cells"]["non_bright"]["identified_ci"] == S.cp_interval(6, 6)
    assert v["cells"]["bright"]["identified_ci"] == S.cp_interval(0, 3)


def test_confident_wrong_fails_h1_regardless_of_n(tmp_path):
    doc = K.small_doc()
    t = _tids(doc, "bright")[0]
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor({t: "wrong"}), doc)
    v = K.verdict(out, doc, reg)
    assert v["status"] == "REPORTED" and v["trials"][t]["outcome"] == "confident_wrong"
    c = v["cells"]["bright"]
    assert c["confident_wrong"] == 1 and c["criteria"]["H1"] == "FAIL"
    assert c["criteria"]["reported_state_wrong_facelets"] == "FAIL" and v["stage_result"] == "FAIL"
    assert v["trials"][t]["facelets_wrong"] > 0


def test_wrong_facelets_in_unknown_reading_counted(tmp_path):
    doc = K.small_doc()
    t = _tids(doc, "non_bright")[0]
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor({t: "wrong_facelet"}), doc)
    v = K.verdict(out, doc, reg)
    r = v["trials"][t]
    assert r["outcome"] == "unknown" and r["facelets_wrong"] == 1 and r["facelets_read"] < 54
    c = v["cells"]["non_bright"]
    assert c["facelets_wrong"] == 1 and c["reported_wrong_facelets"] == 0
    assert c["criteria"]["wrong_facelets"] == ("PASS" if 1 / c["facelets_read"] <= P.WRONG_FACELET_MAX else "FAIL")


@pytest.mark.parametrize("beh,key,frag", [("illegal_known", "contract_problems", "illegal"),
                                          ("known_without_state", "contract_problems", "54-letter"),
                                          ("label_mismatch", "label_problems", "independent truth"),
                                          ("liar", "label_problems", "independent truth")])
def test_contract_or_label_problem_is_invalid(tmp_path, beh, key, frag):
    doc = K.small_doc()
    t = _tids(doc, "non_bright")[1]
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor({t: beh}), doc)
    v = K.verdict(out, doc, reg)
    assert v["status"] == "INVALID" and "cells" not in v
    assert any(frag in p for p in v[key]), v[key]


def test_liar_executor_cannot_turn_a_wrong_state_into_identified(tmp_path):
    """KNOWN wrong state with a matching executor label: the verdict's truth comes from draw_seed, so the trial is
    confident_wrong (and the run INVALID for the label disagreement), never identified."""
    doc = K.small_doc()
    t = _tids(doc, "non_bright")[2]
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor({t: "liar"}), doc)
    v = K.verdict(out, doc, reg)
    assert v["trials"][t]["outcome"] == "confident_wrong"


def test_incomplete_then_ended_run(tmp_path):
    doc = K.small_doc()
    out, reg = tmp_path / "run", tmp_path / "reg.jsonl"
    K.declare(reg, doc, out)
    tid = doc["trials"][4]["tid"]
    from rubiknetic.g5_scoring import runner as R
    with pytest.raises(R.Interrupted):
        K.run(out, doc, FakeExecutor({tid: "oserror"}), reg)
    v = K.verdict(out, doc, reg)
    assert v["status"] == "INCOMPLETE" and "cells" not in v and v["counts"]["no_record"] == 1
    assert v["counts"]["never_started"] == 7
    v2 = K.verdict(out, doc, reg, run_stopped="abandoned")
    assert v2["status"] == "REPORTED" and v2["run"]["end_reason"] == "abandoned"
    assert v2["trials"][tid]["outcome"] == "no_record"
    assert sum(c["never_started"] for c in v2["cells"].values()) == 7
    nb = v2["cells"][doc["trials"][4]["cell"]]
    assert nb["identified"] + nb["unknown"] + nb["no_record"] + nb["never_started"] + nb["void"] == nb["n"]
    with pytest.raises(ValueError):
        K.verdict(out, doc, reg, run_stopped="tired")


@pytest.mark.parametrize("tamper,frag", [
    ("record", "differs from the ledger"), ("foreign", "foreign file"), ("starts", "STARTS.txt content up to"),
    ("ledger_drop", "no ledger line"), ("code", "code SHA-256s differ"), ("registry", "attempt registry"),
    ("list", "trial list"), ("begun_drop", "BEGUN"),
])
def test_integrity_problems_make_the_run_invalid(tmp_path, tamper, frag):
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor())
    kw = {}
    if tamper == "record":
        p = IO.record_path(out, doc["trials"][0])
        p.write_bytes(p.read_bytes().replace(b'"start": 1', b'"start": 1 '))
    elif tamper == "foreign":
        (out / "non_bright" / "extra.json").write_text("{}")
    elif tamper == "starts":
        s = (out / IO.STARTS).read_bytes()
        (out / IO.STARTS).write_bytes(s.replace(b'"k": 1', b'"k": 2'))
    elif tamper == "ledger_drop":
        lines = (out / IO.LEDGER).read_bytes().splitlines(keepends=True)
        (out / IO.LEDGER).write_bytes(b"".join(lines[:-1]))
    elif tamper == "code":
        kw["code"] = {"other.py": "1" * 64}
    elif tamper == "registry":
        r = reg.read_bytes()
        reg.write_bytes(r.replace(b'"mode": "smoke"', b'"mode": "smoke" '))
    elif tamper == "list":
        doc = json.loads(json.dumps(doc))
        doc["trials"][0]["arm_b"] = "B_mid" if doc["trials"][0]["arm_b"] != "B_mid" else "B_away"
    elif tamper == "begun_drop":
        lines = (out / IO.BEGUN).read_bytes().splitlines(keepends=True)
        (out / IO.BEGUN).write_bytes(b"".join(lines[:-1]))
    v = V.verdict(out, doc, reg, code=kw.get("code", K.FIXED_CODE))
    assert v["status"] == "INVALID", v["status"]
    assert any(frag in p for p in v["integrity_problems"]), v["integrity_problems"]


def test_judge_cell_scored_mode_is_not_judged_and_zero_tolerance_still_fails():
    c = {"n": 100, "reported": 300, "confident_wrong": 0, "identified_ci": [0.6, 0.8], "h1_upper": 0.009,
         "facelets_read": 1000, "facelets_wrong": 0, "reported_wrong_facelets": 0, "unknown": 10,
         "unperturbed_faults": 0, "bump_n": 0, "bump_caught": 0}
    crit = V.judge_cell("non_bright", "S2", c, "scored")
    assert crit["H1"] == "NOT_JUDGED" and crit["H2"] == "NOT_JUDGED" and crit["camera_faults"] == "NOT_JUDGED"
    assert crit["unknown_cap"] == "NOT_JUDGED"
    assert V.judge_cell("non_bright", "S2", dict(c, confident_wrong=1), "scored")["H1"] == "FAIL"
    smoke = V.judge_cell("non_bright", "S2", c, "smoke")
    assert smoke["H1"] == "PASS" and smoke["H2"] == "PASS" and smoke["camera_faults"] == "PASS"
    assert V.judge_cell("non_bright", "S2", dict(c, identified_ci=[0.49, 0.7]), "smoke")["H2"] == "FAIL"
    assert V.judge_cell("non_bright", "S2", dict(c, h1_upper=0.011), "smoke")["H1"] == "UNDERPOWERED"
    assert V.judge_cell("heldout_interp", "S8", dict(c, n=5), "smoke")["H2"] == "PASS"


def test_unknown_cap_and_bright_line_when_decided(monkeypatch):
    ph = P.PLACEHOLDERS["PH-UNK"]
    monkeypatch.setitem(P.PLACEHOLDERS, "PH-UNK", P.Placeholder(ph.pid, ph.text, ph.brief, None, True, 0.2))
    pb = P.PLACEHOLDERS["PH-BRIGHT"]
    monkeypatch.setitem(P.PLACEHOLDERS, "PH-BRIGHT", P.Placeholder(pb.pid, pb.text, pb.brief, None, True, 0.3))
    c = {"n": 30, "reported": 20, "confident_wrong": 0, "identified_ci": [0.45, 0.8], "h1_upper": 0.1,
         "facelets_read": 10, "facelets_wrong": 0, "reported_wrong_facelets": 0, "unknown": 10,
         "unperturbed_faults": 0, "bump_n": 0, "bump_caught": 0}
    crit = V.judge_cell("bright", "S2", c, "smoke")
    assert crit["unknown_cap"] == "FAIL" and crit["H2"] == "PASS"
    assert V.judge_cell("bright", "S2", dict(c, unknown=6), "smoke")["unknown_cap"] == "PASS"


def test_verdict_reason_copies_match_the_contract():
    assert V.KNOWN_REASONS == CT.KNOWN_REASONS and V.UNKNOWN_REASONS == CT.UNKNOWN_REASONS


def test_stats_known_values():
    assert S.cp_interval(0, 10) == [0.0, round(1 - 0.025 ** (1 / 10), 6)]
    assert S.upper_one_sided(0, 300) == round(1 - 0.05 ** (1 / 300), 6) and S.upper_one_sided(0, 300) <= 0.01
    assert S.upper_one_sided(0, 298) > 0.01
    lo, hi = S.cp_interval(61, 100)
    assert lo >= 0.50 and S.cp_interval(60, 100)[0] < 0.50      # draft §1.1: k >= 61/100
    assert S.cp_interval(3, 0) is None and S.upper_one_sided(0, 0) is None
