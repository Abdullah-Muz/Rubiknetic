"""Strict-xfail probes from the independent review REVIEW_T5T7_FILLER.md (2026-12-20). Each probe states the
behaviour the reviewed code SHOULD have and currently does not, so each is expected to fail (xfail, strict=True:
if the code is fixed, the probe XPASSes and the strict marker turns that into a failure, so the probe is removed
deliberately rather than left behind).

Synthetic tables and synthetic report JSONs only (built with the helpers of the reviewed tests); no PR2 record, no
file under pilot_r2/, no simulation. The reviewed code (check_predictions_t5_t7.py, fill_brief.py) is not changed.

Run (WSL, repo root):
  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/probes/test_probes_t5t7_filler.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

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
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="review finding M2: a new-trial turn present in turns.csv but absent from "
                                       "turn_pose.csv (turn_pose.py skips turns without a TA_/TURN_ pose) is dropped "
                                       "without any trace in the output; T7 can read HELD/NOT_TESTED while an "
                                       "unscorable turn > 1.5 deg exists, and T5a (core rotation only) loses it")
def test_turn_missing_from_turn_pose_is_reported(tmp_path):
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


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="review finding L1: --new accepts the in-sample tours s28151-s28156, although "
                                       "README section 7 scores T5-T7 on the new tours (7-10, plus top-ups) only")
def test_new_refuses_in_sample_trials(tmp_path):
    TC.synth(tmp_path)
    assert C.main(["--dir", str(tmp_path), "--new", "s28151,s28157"]) == 2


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


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="review finding L2: a failing tour whose SAFE_STOP is not attributed to an "
                                       "operation contributes nothing to k_any and its 5.1/5.4 stop ids are skipped, "
                                       "so 'any' is NOT marked as a lower bound (silent undercount)")
def test_unattributed_safe_stop_counted_or_flagged():
    r = _report_with_unattributed_stop()
    F.check_report(r)
    rows = F.tour_rows(r)
    C_ = F.compute(r, rows)
    x = next(x for x in rows if x["id"] == "s28159")
    assert x["result"] == "FAIL"
    assert (x["k_end"] + x["k_turn"] + x["k_retry"] >= 1) or C_["tot"]["lower_bound"], \
        "a failed tour's stop is neither counted as an operation failure nor flagged"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="review finding L3: fill_brief checks only new_trials of the T5-T7 file, not "
                                       "new_trials_with_rows / n_new_turns; a new tour with no scorable turn is not "
                                       "mentioned in the filled §1.2")
def test_new_trial_without_rows_is_disclosed(tmp_path):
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
    if rc == 2:
        return                                                     # refusing is an acceptable fix
    lines = [ln for ln in out.read_text(encoding="utf-8").split("\n")
             if ln.startswith(("| T5", "| T6", "| T7")) or ln.startswith("T5-T7 were scored")]
    assert any("s28160" in ln for ln in lines), "the missing tour is not disclosed next to T5-T7"
