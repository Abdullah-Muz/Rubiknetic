"""D49 item 3: the synthetic D10 dry verdict (d10_dry_verdict.py) end to end: runner bookkeeping with the FAKE
executor, primary verdict, independent re-score, comparison, G6 reasons; and the committed report equals a fresh run
on the fields that do not depend on time or host. UNSCORED; no simulation; does not read any pilot_r2 file."""
from __future__ import annotations

import json

import d10_dry_verdict as DV
import d49_readonly as RO
import g4_reason_mode as GRM

REPORT = RO.HERE / "results" / "d10_dry_verdict_2026-12-23.json"
STABLE = ("combined_status", "scorers_agree", "disagreements", "fields_compared")


def test_synthetic_d10_dry_verdict(tmp_path):
    rep = DV.dry_verdict(tmp_path / "w")
    assert rep["combined_status"] == "REPORTED" and rep["scorers_agree"] and not rep["disagreements"]
    p, q = rep["primary"], rep["rescore"]
    assert (p["k"], p["N"], q["k_in_scope"], q["N"]) == (2, 6, 2, 6)
    assert p["integrity_status"] is None and q["status"] == "REPORTED" and p["final"] is False
    assert p["reasons_g6"] == {"HANDOFF_FAILURE / a7d_drop": 2, "HANDOFF_FAILURE / carry_drop": 1,
                               "ROBOT_COLLISION / 5.3 contacts": 1}
    mode = GRM.in_use()        # the G4-table reasons depend on the G4 Appendix A mapping in use (P-202 (2))
    assert p["reasons_g4_table"] == GRM.D10_G4_REASON_COUNTS[mode] and p["colour_solved"] == q["colour_solved"] == 2
    assert rep["synthetic"]["experiment"] == "SYNTHETIC_D10" and "SYNTHETIC" in rep["label"]
    assert (tmp_path / "w" / "run" / "SYNTHETIC_D10").is_dir()
    committed = json.loads(REPORT.read_text(encoding="utf-8"))
    for k in STABLE:
        assert committed[k] == rep[k], k
    for k in ("k", "N", "status", "solve_success", "failed_tids", "reasons_g6", "colour_solved"):
        assert committed["primary"][k] == rep["primary"][k], k
    # the committed report was made under the PRE mapping; under the P-202 (2) mapping only the G4-table reason differs
    assert committed["primary"]["reasons_g4_table"] == GRM.D10_G4_REASON_COUNTS[GRM.PRE]
    want = json.loads(json.dumps(committed["per_trial"]))
    for t, row in want.items():
        assert row["reason_g4_table"] == GRM.D10_G4_REASON[GRM.PRE][row["d10_source"]], t
        row["reason_g4_table"] = GRM.D10_G4_REASON[mode][row["d10_source"]]
    assert want == rep["per_trial"]
