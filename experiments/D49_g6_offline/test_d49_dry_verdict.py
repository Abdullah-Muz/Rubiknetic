"""D49 item 3: the synthetic dry verdict (d10_dry_verdict.py) end to end: runner bookkeeping with the FAKE executor,
primary verdict, independent re-score, comparison, G6 reasons; and the committed report equals a fresh run on the fields
that do not depend on time or host. Since 2026-12-31 on tours of round 4 (four of them cut off by hand). UNSCORED; no
simulation; does not read any pilot_r2 file."""
from __future__ import annotations

import json

import d10_dry_verdict as DV
import d49_readonly as RO
import g4_reason_mode as GRM

REPORT = RO.HERE / "results" / "r4_dry_verdict_2026-12-31.json"
STABLE = ("combined_status", "scorers_agree", "disagreements", "fields_compared")
# the G4-table reason of the four cut-off tours: OTHER before the mapping of P-202 (2), the cause under it
G4_REASON = {GRM.PRE: {t: "OTHER" for t in ("s28147", "s28148", "s28149", "s28150")},
             GRM.MAPPED: {"s28147": "ROBOT_COLLISION", "s28148": "HANDOFF_FAILURE", "s28149": "HANDOFF_FAILURE", "s28150": "HANDOFF_FAILURE"}}
G4_REASON[GRM.MAPPED_D] = G4_REASON[GRM.MAPPED]


def test_synthetic_dry_verdict(tmp_path):
    rep = DV.dry_verdict(tmp_path / "w")
    assert rep["combined_status"] == "REPORTED" and rep["scorers_agree"] and not rep["disagreements"]
    p, q = rep["primary"], rep["rescore"]
    assert (p["k"], p["N"], q["k_in_scope"], q["N"]) == (2, 6, 2, 6)
    assert p["integrity_status"] is None and q["status"] == "REPORTED" and p["final"] is False
    assert p["reasons_g6"] == {"HANDOFF_FAILURE / a7d_drop": 3, "ROBOT_COLLISION / 5.3 contacts": 1}
    mode = GRM.in_use()        # the G4-table reasons depend on the G4 Appendix A mapping in use (P-202 (2))
    assert {r["fixture"]: r["reason_g4_table"] for r in rep["per_trial"].values() if not r["pass"]} == G4_REASON[mode]
    assert p["colour_solved"] == q["colour_solved"] == 2
    assert rep["synthetic"]["experiment"] == "SYNTHETIC_R4" and "SYNTHETIC" in rep["label"]
    assert (tmp_path / "w" / "run" / "SYNTHETIC_R4").is_dir()
    committed = json.loads(REPORT.read_text(encoding="utf-8"))
    for k in STABLE:
        assert committed[k] == rep[k], k
    for k in ("k", "N", "status", "solve_success", "failed_tids", "reasons_g6", "colour_solved"):
        assert committed["primary"][k] == rep["primary"][k], k
    want = json.loads(json.dumps(committed["per_trial"]))      # the committed report was made under the PRE mapping
    for row in want.values():
        row["reason_g4_table"] = G4_REASON[mode].get(row["fixture"])
    assert want == rep["per_trial"]
