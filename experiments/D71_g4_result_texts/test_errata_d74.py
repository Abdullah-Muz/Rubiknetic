"""Tests of what was added from D74 and D75 on 2027-01-01: errata page, margin of the early-release tours, start limit. Texts and stored results only."""
import hashlib
import json
import re
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
TEXT = (HERE / "RESULT_REPORT_TEMPLATES.md").read_text(encoding="utf-8")
COMMON = re.sub(r"\s+", " ", re.search(r"^## The fixed block\n(.*?)(?=^## )", TEXT, re.M | re.S)[1].replace("**", "").replace("> ", ""))
SHEET = (EXP / "D70_before_d3/SCORED_START_SHEET.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("words", ["experiments/D74_registration_errata/ERRATA.md", "The frozen text was not changed", "trial A06) it was 0.175 seconds", "without that it would have been 0.215", "names 0.04 seconds as this margin",
                                   "2.85 mm off; beyond 3.0 mm a tour fails", "between almost none and about 3 in 10", "do not rule out 6 in 10"])
def test_the_fixed_block_names_errata_margin_and_start(words):
    assert words in COMMON


def test_the_numbers_are_those_of_d75():
    d = json.loads((EXP / "D75_early_release_margin/results/late_stop.json").read_text(encoding="utf-8"))
    a, c = next(r for r in d["rows"] if r["trial"] == "A06"), d["chance"]
    assert (a["after_s"], a["without the final touch"]["after_s"]) == (0.175, 0.215)
    assert (c["one-layer early releases, held from above"], c["stopped too late"]) == (6, 0) and [round(10 * v) for k, v in c.items() if k.startswith("at least one")] == [6, 3]


def test_approved_passages_and_signoff_row_are_letter_by_letter_the_registration():
    reg = (EXP / "PHASE_4_G4_PREREGISTRATION_DRAFT.md").read_text(encoding="utf-8")
    sentence = re.search(r'"(G4 passed in simulation: 20 of 20 clean tours.*?that has not been shown\.)"', reg)[1]
    scope = re.search(r'"(\(c1 one-layer receives only, narrowed after PR2; arm A aims.*?added after PR3\))"', reg)[1]
    row = (HERE / "SIGNOFF_ROW_R4.md").read_bytes().replace(b"\r\n", b"\n")
    assert sentence in TEXT and scope in TEXT and scope in row.decode("utf-8")
    assert hashlib.sha256(row).hexdigest() == "7fb72d797447f32645fa5613a4fad45c076024a534b1cc146fa8f50d718546d9"


def test_the_start_sheet_holds_e1_to_e3_and_what_stands_beside_the_question():
    flat = re.sub(r"\s+", " ", SHEET.replace("**", ""))
    for words in ('always written down as "not shown", never as "outside"', "never before steps 7 to 9 are done (E2); only after a crash of our own", "compare them by hand (E3)", "D74_registration_errata/ERRATA.md", "D75_early_release_margin/README.md", "Whether one of them needs a new freeze is the user's decision"):
        assert words in flat, words
    assert "For the user" in (EXP / "D75_early_release_margin/README.md").read_text(encoding="utf-8")
