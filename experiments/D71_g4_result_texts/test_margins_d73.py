"""Tests of what was added from D73 on 2027-01-01: drift and start margin in every report. No simulation. ALL RUNS HERE ARE MADE UP, except practice round 4, which is read and never written."""
import json
import math
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_report_numbers as R  # noqa: E402

N, T, V, Made, good = R.N, R.T, R.V, R.Made, R.good
REPO = HERE.parents[1]
TEXT = (HERE / "RESULT_REPORT_TEMPLATES.md").read_text(encoding="utf-8")
SECTIONS = {m[1]: m[2] for m in re.finditer(r"^## (A|AW|B|C|D|E1|E2|N|F)\. .*?\n(.*?)(?=^## |\Z)", TEXT, re.M | re.S)}
COMMON = re.sub(r"\s+", " ", re.search(r"^## The fixed block\n(.*?)(?=^## )", TEXT, re.M | re.S)[1].replace("**", ""))
DIFFER = {"second": lambda *a: {"word": "NOT PASSED", "exit": 1, "differs": True, "said": "made up", "sha256": {}}}


def changed(**k):
    """A stand-in for the robot whose second tour has another drift or start."""
    def tamper(rec, trial):
        if trial["seed"] == 2:
            if "drift" in k:
                rec["turn_logs"]["t2"]["move"]["nontarget_drift_deg"] = k["drift"]
            if "start" in k:
                rec["t0"]["start"]["core_offset_from_nominal_mm"] = k["start"]
            if k.get("without"):
                del rec["t0"]["start"]["core_offset_from_nominal_mm"]
    return T.make_exec(tamper)


def asked(tmp_path, monkeypatch, capsys, exe=None, printed=(), **verdict):
    m = Made(tmp_path, monkeypatch, **({"executor": exe} if exe else {}))
    T._rerun(m.out, **({"executor": exe} if exe else {}))
    m.judge(**verdict)
    m.second(*printed)
    return (*m.ask(capsys), m)


def test_largest_drift_and_start_name_their_tour(tmp_path, monkeypatch, capsys):
    code, text, x, _ = asked(tmp_path, monkeypatch, capsys, changed(drift=0.987, start=2.954))
    assert code == 0 and "TEMPLATE: A (passed)" in text
    assert x["DRIFT_MAX"].startswith("0.987 degrees (G4-1/tour_s2 t2 ") and x["DRIFT_ABOVE"].startswith("0 of ") and x["START_OFFSET_MAX"] == "2.954 mm (G4-1/tour_s2)"


def test_a_drift_or_a_start_beyond_the_limit_fails_and_is_shown(tmp_path, monkeypatch, capsys):
    code, text, x, _ = asked(tmp_path, monkeypatch, capsys, changed(drift=1.2, start=3.4))
    assert code == 0 and "TEMPLATE: B" in text and x["DRIFT_MAX"].startswith("1.200 degrees") and x["DRIFT_ABOVE"].startswith("1 of ") and x["START_OFFSET_MAX"].startswith("3.400 mm")
    assert "5.2 drift" in x["FAILED_TOURS"] and "5.1 pre-t0" in x["FAILED_TOURS"]


def test_a_missing_start_is_named_and_never_read_as_nothing(tmp_path, monkeypatch, capsys):
    code, text, x, _ = asked(tmp_path, monkeypatch, capsys, changed(without=True))
    assert code == 0 and "TEMPLATE: B" in text and x["START_OFFSET_MAX"].endswith("; no value for G4-1/tour_s2") and " mm (" in x["START_OFFSET_MAX"]


def test_no_record_names_the_start(tmp_path, monkeypatch, capsys):
    def tamper(rec, trial):
        del rec["t0"]["start"]["core_offset_from_nominal_mm"]
    _, _, x, _ = asked(tmp_path, monkeypatch, capsys, T.make_exec(tamper))
    assert x["START_OFFSET_MAX"] == "not given: no record names it"


def test_a_verdict_with_another_drift_is_refused(tmp_path, monkeypatch, capsys):
    *_, m = asked(tmp_path, monkeypatch, capsys)
    v = json.loads(m.verdict.read_bytes())
    v["per_turn_max (G4-1)"]["nontarget_drift_deg"] += 0.01
    m.verdict.write_text(json.dumps(v))
    code, text, x = m.ask(capsys)
    assert code == 4 and "largest drift of the other layers" in text and x == {}


def test_judges_differ_gives_the_stored_values_only_as_such(tmp_path, monkeypatch, capsys):
    code, text, x, _ = asked(tmp_path, monkeypatch, capsys, changed(drift=0.987, start=2.954), ("NOT PASSED", 0, ["tour_s2"]), **DIFFER)
    assert code == 3 and "TEMPLATE: C" in text and not {"TWIST_MAX", "DRIFT_MAX", "START_OFFSET_MAX", "DRIFT_ABOVE"} & set(x)
    assert all(w in x["STORED_LARGEST"] for w in ("twist ", "drift of the other layers 0.987 degrees (G4-1/tour_s2 t2", "start 2.954 mm (G4-1/tour_s2)"))


def test_practice_round_4(tmp_path, capsys):
    at = REPO / "experiments/E9_scored_g4/pilot_r4"
    v = V.verdict(at / "run/results", mode="smoke", trials_file=at / "trials.json", check_artifacts=False, check_code=False)
    (tmp_path / "v.json").write_text(json.dumps(v, default=list))
    assert N.main(["--results", str(at / "run/results"), "--trials", str(at / "trials.json"), "--verdict", str(tmp_path / "v.json"), "--second", str(REPO / "experiments/D36_pilot_report/results/pr4_pilot_final_rejudge.txt")]) == 0
    text = capsys.readouterr().out
    for line in ("DRIFT_MAX}} = 0.974 degrees (PR4/s28173 t14 R2)", "DRIFT_ABOVE}} = 0 of 60", "START_OFFSET_MAX}} = 2.186 mm (PR4/s28175)"):
        assert line in text, line


# ---- the page
@pytest.mark.parametrize("letter", ["A", "B", "D", "E1", "E2"])
def test_twist_drift_and_start_stand_side_by_side(letter):
    s = SECTIONS[letter]
    a, b, c = (s.index("{{" + n + "}}") for n in ("TWIST_MAX", "DRIFT_MAX", "START_OFFSET_MAX"))
    assert a < b < c < a + 420 and all(f"limit {x}" in s[a:c + 60] for x in ("2.0", "1.0", "3.0 mm"))


def test_template_c_has_them_as_stored_values_only():
    assert "{{STORED_LARGEST}}" in SECTIONS["C"] and "not as a result: {{STORED_LARGEST}}" in SECTIONS["C"] and "{{TWIST_MAX}}" not in SECTIONS["C"]


@pytest.mark.parametrize("words", ["The narrowest margin of round 4 was not the one that the frozen text names.", "drifted by 0.974 degrees; the limit is 1.0", '"the thinnest judged margin of all", with 1.776 of 2.0 degrees', "after the freeze and before any scored tour",
                                   "Aiming does not make the drift smaller", "In round 4 it was up to 2.19 mm off; beyond 3.0 mm a tour fails", "These chances covered the twist only.", "33 %; 4 to 68 % fits the records; by counting 45 %",
                                   "For the drift alone 19 % (0 to 52 %), for the twist alone 23 % (3 to 65 %)", "A start that lies too far off adds next to nothing"])
def test_the_fixed_block_names_both_margins(words):
    assert words in COMMON


def test_the_numbers_of_the_block_are_those_of_d73():
    at = REPO / "experiments/D73_drift_margin/results/drift.json"
    assert at.is_file(), "D73 has to be merged together with this page"
    d = json.loads(at.read_bytes())
    c, start = d["chance, today's robot (aimed half turns; all quarter turns with one layer)"], d["place of the cube at the start"]
    for w, form in (("either", "{} %; {} to {} % fits"), ("drift", "drift alone {} % ({} to {} %)"), ("twist", "twist alone {} % ({} to {} %)")):
        b = c[w]["best curve chosen anew in every draw"]
        assert form.format(*(f"{100 * b[k]:.0f}" for k in ("middle", "2.5 %", "97.5 %"))) in COMMON
    assert f"by counting {100 * c['either']['counting']['at least one']:.0f} %" in COMMON
    c_ = json.loads((REPO / "experiments/D73_drift_margin/results/start_correction.json").read_bytes())["registered range (up to 1 mm per axis)"]
    assert c_["of them above 3.0 mm"] == 0 and c_["worst corner of the draw with the worst scatter of every axis, mm"] < 3.0 and start["void"] == 0      # the 5 % of drift.json counted another start range
    reg = (REPO / "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md").read_text(encoding="utf-8")
    assert "The thinnest judged margin of all is the twist of the core in a turn: 1.776° of 2.0° in PR4" in reg
