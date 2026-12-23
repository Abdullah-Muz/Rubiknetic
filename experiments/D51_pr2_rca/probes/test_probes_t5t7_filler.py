"""Tests from the probes of the independent review REVIEW_T5T7_FILLER.md (2026-12-20). The review wrote them as
strict-xfail probes (M2, L1, L2, L3) against check_predictions_t5_t7.py 99e5617 and fill_brief.py 6480c20. After
the fixes (revision 1 of both, before tours 7-10 were opened) the xfail markers were removed and each probe is an
ordinary test that must pass; the original assertions are kept, with a few checks added.

Synthetic tables and synthetic report JSONs only (built with the helpers of the reviewed tests); no PR2 record, no
file under pilot_r2/, no simulation.

Run (WSL, repo root):
  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/probes/test_probes_t5t7_filler.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402


D51 = Path(__file__).resolve().parents[1]


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, D51 / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


C = _load("probe_check_t5t7", "check_predictions_t5_t7.py")
TC = _load("probe_test_check_t5t7", "test_check_predictions_t5_t7.py")     # synthetic-table helpers
F = _load("probe_fill_brief", "fill_brief.py")
TF = _load("probe_test_fill_brief", "test_fill_brief.py")                  # synthetic-report helpers


# ------------------------------------------------------------------------------------- check_predictions_t5_t7.py
def test_turn_missing_from_turn_pose_is_reported(tmp_path):
    """M2: a new turn in turns.csv without a turn_pose.csv row is listed, flagged, and T7 is 'on scorable turns'."""
    TC.synth(tmp_path, half_core=0.6)                      # no scorable turn > 1.5 deg: T7 would be NOT_TESTED
    rows = []
    for name in ("turn_pose.csv", "turns.csv"):
        rows.append(C.rd(tmp_path, name))
    tp, tu = rows
    extra_tp, extra_tu = TC.turn("s28157", "t_big_missing", "+y", 2, 2.6, (0, 0, 1.5), (0, 0, 1.5), (0, 1, 0))
    extra_tu["axisA_TA_TURN"] = ""                         # as extract_tables writes a turn without both poses
    TC.write(tmp_path, "turns.csv", tu + [{k: extra_tu.get(k, "") for k in tu[0]}])
    assert C.main(["--dir", str(tmp_path), "--new", "s28157,s28158"]) == 0
    text = (tmp_path / "results" / "predictions_T5_T7.json").read_text()
    assert "t_big_missing" in text, "the unscored new turn is not listed anywhere in the output"
    d = json.loads(text)
    assert d["unscored_new_turns_present"] is True and d["n_unscored_new_turns"] == 1
    assert d["unscored_new_turns"][0]["core_rot_deg"] == 2.6 and d["unscored_new_turns"][0]["gt_large_or_unknown"]
    assert d["T7"]["outcome"] == "NOT_TESTED" and d["T7"]["unscored_new_turns_present"] is True
    assert d["T7"]["outcome_note"].startswith("NOT_TESTED on scorable turns; 1 unscored new turn(s)")
    assert d["T7"]["n_unscored_gt_large_or_unknown"] == 1
    assert d["n_new_turns"] == 15                                  # the scored set itself is unchanged


def test_new_refuses_in_sample_trials(tmp_path):
    """L1: --new refuses every in-sample tour s28151-s28156."""
    TC.synth(tmp_path)
    assert C.main(["--dir", str(tmp_path), "--new", "s28151,s28157"]) == 2
    for s in range(28151, 28157):
        assert C.main(["--dir", str(tmp_path), "--new", f"s{s}"]) == 2
    assert not (tmp_path / "results").exists()
    assert C.main(["--dir", str(tmp_path), "--new", "s28157,s28158,s28161"]) == 0


# ------------------------------------------------------------------------------------- fill_brief.py
def _report_with_unattributed_stop():
    """The TF scenario with tour s28159's SAFE_STOP carrying no integer op (round2.tour_summary then sets op None and
    op_kind None, so every per_op_kind 'failed' is 0). The tour fails on the stop alone."""
    r = TF.scenario()
    st = {"reason": "FT_STOP", "op": None, "k": 10, "state": "KNOWN", "op_kind": None}
    t, a, g = TF.tour(28159, pass_=False, attempted={"b_receive": 6, "a_receive": 5, "turn": 4, "carry": 5},
                      stop=st, ops_completed=20,
                      failures=["[5.1 ops-recorded] SAFE_STOP x", "[5.4 ops-completed] 20 of 30", "[5.4 safe-stop] y",
                                "[5.4 final-state] z"])
    i = TF.SEEDS.index(28159)
    r["h_round2"]["tours"][i] = t
    r["a_verdict_criteria"]["per_trial"][i] = a
    r["g_labels_turns_oracle"]["per_trial"][i] = g
    tours = r["h_round2"]["tours"]
    r["h_round2"]["counting"]["all"]["per_op"]["all"] = {
        "attempted": sum(sum(v["attempted"] for v in x["per_op_kind"].values()) for x in tours),
        "failed": sum(sum(v["failed"] for v in x["per_op_kind"].values()) for x in tours)}
    return r


def test_unattributed_safe_stop_counted_or_flagged():
    """L2: a SAFE_STOP counted in no per-op failure is listed, so 'any' is marked as a lower bound."""
    r = _report_with_unattributed_stop()
    F.check_report(r)
    rows = F.tour_rows(r)
    C_ = F.compute(r, rows)
    x = next(x for x in rows if x["id"] == "s28159")
    assert x["result"] == "FAIL"
    assert (x["k_end"] + x["k_turn"] + x["k_retry"] >= 1) or C_["tot"]["lower_bound"], \
        "a failed tour's stop is neither counted as an operation failure nor flagged"
    assert C_["tot"]["lower_bound"] and any("SAFE_STOP" in o and "not attributed" in o for o in x["other"])


def test_new_trial_without_rows_is_disclosed(tmp_path):
    """L3: a new tour with no scorable T5-T7 turn is named next to T5-T7 in the filled §1.2."""
    t10 = tmp_path / "t10"
    TF.tables(t10)
    p14, p57 = TF.predictions(tmp_path, str(t10))
    d = json.loads(p57.read_text())
    d["new_trials_with_rows"] = ["s28157", "s28158", "s28159"]    # s28160 contributed no turn_pose row
    d["n_new_turns"] = 15
    p57.write_text(json.dumps(d))
    rep = tmp_path / "report.json"
    rep.write_text(json.dumps(TF.scenario()))
    out = tmp_path / "out" / "FILLED.md"
    rc = F.main([str(rep), "--predictions", str(p14), "--predictions-t5t7", str(p57), "--out", str(out),
                 "--now", TF.NOW])
    assert rc == 0                                                 # the fix chosen: fill and disclose
    lines = [ln for ln in out.read_text(encoding="utf-8").split("\n")
             if ln.startswith(("| T5", "| T6", "| T7")) or ln.startswith("T5-T7 were scored")]
    assert any("s28160" in ln for ln in lines), "the missing tour is not disclosed next to T5-T7"
    assert any("New tours with no scorable turn: **s28160**" in ln for ln in lines)
