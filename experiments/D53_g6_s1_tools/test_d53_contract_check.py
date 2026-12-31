"""D53 T-6: the contract check on a record of today's robot (round 4) and on older ones. No MuJoCo; the committed records are read, never written; no pilot_r2 file is read."""
from __future__ import annotations

import copy
import json

import d53_testutil as U
import s1_contract_check as CC


def test_todays_record_passes_every_check():
    rec = U.todays_record()
    rep = CC.check_record(rec, "s28145")
    assert rep["ok"], rep["problems"]
    assert "carry_logs" in rep["by_status"]["derivable"]
    assert rep["mapped"]["executor_values_changed"] == []
    assert not any(i.startswith("C3") for i in rep["information"])          # the frozen D42 check finds nothing


def test_d10_record_fails_on_the_missing_d42_fields():
    rec = json.loads((U.D10_RECORDS / "s28145.json").read_text(encoding="utf-8"))
    rep = CC.check_record(rec, "s28145")
    assert not rep["ok"]
    joined = "\n".join(rep["problems"])
    assert "carry_logs" in joined and "online_rules[carry_loss]" in joined and "d42_record is false" in joined


def test_a_record_of_an_older_robot_is_noticed():
    """The robot of round 3 wrote the D42 fields, but no aiming and not the more patient drop check (P-277)."""
    rep = CC.check_record(U.older_robot(U.todays_record(), "PR3"))
    c5 = [x for x in rep["problems"] if x.startswith("C5")]
    assert not rep["ok"] and not [x for x in rep["problems"] if x.startswith("C2")]
    for x in ("aim missing", "turn_places missing", "A7d_fingers", "registered SHA-256", "half turns ask for", "executed turn(s)"):
        assert any(x in y for y in c5), x
    for change, text in ((lambda r: r["online_rules"].update(A7d_fingers=1), "A7d_fingers"), (lambda r: r["online_rules"].update(aim="0" * 64), "registered SHA-256"),
                         (lambda r: r["aim"]["angles_deg"].popitem(), "half turns ask for"), (lambda r: r["turn_places"].popitem(), "executed turn(s)")):
        r = U.todays_record()
        change(r)
        assert [text in x for x in CC.check_record(r)["problems"]] == [True], text


def test_each_d42_defect_is_reported():
    base = U.todays_record()
    r = copy.deepcopy(base)
    del r["carry_logs"]["5"]
    assert any("no entry for executed carry op(s) ['5']" in p for p in CC.check_record(r)["problems"])
    r = copy.deepcopy(base)
    r["online_rules"]["start_guard_rad"] = 0.5
    assert any("online_rules[start_guard_rad]" in p for p in CC.check_record(r)["problems"])
    r = copy.deepcopy(base)
    r["online_rules"]["retry_max_tour"] = 10
    assert any("retry_max_tour" in p for p in CC.check_record(r)["problems"])
    r = copy.deepcopy(base)
    del r["carry_logs"]["14"]["start_guard"]
    assert any(p.startswith("C3") and "NOT_CHECKABLE" in p for p in CC.check_record(r)["problems"])
    r = copy.deepcopy(base)
    r["new_executor_field"] = 1
    assert any("outside the contract table" in p for p in CC.check_record(r)["problems"])
    r = copy.deepcopy(base)
    del r["final_observed_state"]
    assert any("final_observed_state" in p for p in CC.check_record(r)["problems"])


def test_a_g4_runner_record_and_an_executor_only_record_both_check():
    rec = U.todays_record()
    ex = CC.executor_part(rec)
    assert "trial_id" in rec and "trial_id" not in ex
    assert CC.check_record(ex)["ok"]


def test_cli(tmp_path, capsys):
    p = tmp_path / "rec.json"
    p.write_text(json.dumps(U.todays_record()))
    out = tmp_path / "rep.json"
    assert CC.main(["--record", str(p), "--json", str(out)]) == 0
    rep = json.loads(out.read_text())
    assert rep["ok"] and len(rep["record"]["sha256"]) == 64
    assert CC.main(["--record", str(p), "--json", str(out)]) == 2               # never overwritten
    bad = tmp_path / "d10.json"
    bad.write_text((U.D10_RECORDS / "s28146.json").read_text(encoding="utf-8"))
    assert CC.main(["--record", str(bad)]) == 1
    capsys.readouterr()
    assert CC.main(["--record", str(tmp_path / "pilot_r2" / "x.json")]) == 2     # refused before any read
    assert "P-203" in capsys.readouterr().err
