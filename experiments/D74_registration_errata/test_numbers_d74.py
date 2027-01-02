"""D74: the checker reads the frozen text, and a planted error is found."""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("d74_numbers", HERE / "check_numbers.py")
N = importlib.util.module_from_spec(_s)
_s.loader.exec_module(N)
TEXT = HERE.parents[1] / "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md"


def test_the_text_is_the_frozen_one():
    """SHA-256 of the file at the freeze commit caa08d32 (LF line ends)."""
    assert hashlib.sha256(TEXT.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == "5901e7ac8d4c3078f3be60831110d263effed13c802ff4559f8e50b8c0a9dd95"


def test_a_changed_number_is_found():
    N.OUT.clear()
    N.fits("12 item 29", "No tour of the four rounds had more than 33 operations or 20 handoffs", "x")
    N.fits("12 item 29", "No tour of the four rounds had more than 34 operations or 20 handoffs", "x")
    N.check("12 item 29", "No tour of the four rounds had more than 33 operations or 20 handoffs", False, "x")
    assert [x["result"] for x in N.OUT] == ["fits", "SENTENCE NOT FOUND", "DOES NOT FIT"]


def test_every_sentence_of_the_committed_result_stands_in_its_text():
    d = json.loads((HERE / "results/numbers.json").read_text(encoding="utf-8"))
    assert d["counts"] == {"fits": 76, "DOES NOT FIT": 11, "MISSING": 2}
    for x in d["checks"]:
        assert x["result"] == "MISSING" or x["sentence"] in (N.WORDS if x["place"].startswith("WORDS") else N.REG), x["sentence"]


def test_the_two_margins_that_matter():
    d = {(x["place"], x["sentence"]): x for x in json.loads((HERE / "results/numbers.json").read_text(encoding="utf-8"))["checks"]}
    assert "0.974" in d["12 item 7", "The thinnest judged margin of all is the twist of the core in a turn: 1.776° of 2.0° in PR4"]["value"]
    assert "0.175 s" in d["12 item 7", "TF5 +0.04 s against +0.2 s in 28143"]["value"]
