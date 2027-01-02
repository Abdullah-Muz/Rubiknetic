"""Tests for what the second reading changed (REVIEW_D71_REPAIRS.md). ALL RUNS HERE ARE MADE UP; no simulation."""
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "tests"), str(REPO)]
from test_report_numbers import COMMON, SECTIONS, Made, N, T, d3, good, slip  # noqa: E402
from test_review_cases import filled, letter  # noqa: E402


# ---- R1: which row lets a scored run be reported after an unclear D-3
def test_R1_no_row_that_exists_today_is_taken_for_the_users_yes():
    """On 2027-01-01 ten rows were: each names both, as NOT approved or NOT covered, and was itself approved for something else."""
    log = [x for x in N.DECISIONS.read_text(encoding="utf-8").splitlines() if re.match(r"\| P-(28|29|30|31[012])", x)]
    assert len(log) > 20
    for x in log:
        with pytest.raises(N.Refuse):
            N.row_of_the_user(x.split("|")[1].strip())


@pytest.mark.parametrize("row, fits", [
    ("| P-900 | **The scored G4 run may be started**, at freeze commit x. D-3: INCOMPLETE. | APPROVED BY THE USER (2027-01-09) |", True),
    ("| P-900 | **The scored run may start although one planned-fault tour has no clear result** | **APPROVED (USER DECISION 2027-01-09)** |", True),
    ("| P-900 | **D-3 may be started:** all five planned-fault tours. NOT covered: the scored run | APPROVED by the user 2027-01-02 |", False),
    ("| P-900 | **D-3 is approved.** The scored run may be started later, if the user says so | APPROVED by the user 2027-01-02 |", False),
    ("| P-900 | **The scored G4 run may not be started** because of D-3 | APPROVED by the user 2027-01-02 |", False)])
def test_R1_only_bold_words_that_allow_the_scored_run_count(tmp_path, monkeypatch, row, fits):
    (tmp_path / "L.md").write_text(row + "\n")
    monkeypatch.setattr(N, "DECISIONS", tmp_path / "L.md")
    if fits:
        assert N.row_of_the_user("P-900").startswith("P-900: ")
    else:
        with pytest.raises(N.Refuse):
            N.row_of_the_user("P-900")


# ---- R2: breaks of the planned-fault tours
def reading(tmp_path, **more):
    p = d3(tmp_path, "ALL FIVE PASSED")
    d = json.loads(p.read_text())
    d["per_tour"] = {f"s{t}": {**x, "breaks": ["inside"] if t == "28139" and more else []} for t, x in d["per_tour"].items()}
    p.write_text(json.dumps({**d, **more}))
    return {n: x for n, x, _ in N.d3_values(p)[0]}


def test_R2_a_break_of_our_own_is_told_although_all_five_passed(tmp_path):
    """The form of fault_smoke_d3/reading.py since b657c4ae (branch g4-before-d3)."""
    assert reading(tmp_path, starts_that_broke_off=["start 1, s28139 TF3: inside", "start 2, no tour open: not known"])["D3_BREAKS"] == "start 1, s28139 TF3: inside; start 2, no tour open: not known"
    assert reading(tmp_path, starts_that_broke_off=[])["D3_BREAKS"] == "none" and "{{D3_BREAKS}}" in COMMON


def test_R2_an_older_reading_never_reads_as_none(tmp_path):
    assert reading(tmp_path, older=1)["D3_BREAKS"] == "s28139: inside; a start that broke off with no tour open is not in this reading"
    assert "not in this reading" in reading(tmp_path)["D3_BREAKS"]
    assert {n: x for n, x, _ in N.d3_values(d3(tmp_path, "ALL FIVE PASSED"))[0]}["D3_BREAKS"] == "not given: the reading does not say it"


# ---- R3: a slide that is not known
def test_R3_an_unknown_slide_is_not_called_harmless():
    nc = {"rca_required": [], "not_computable": [{"trial": "G4-1/x"}], "max_post_carry_static_drift_mm": 0.05, "n_carries": 3}
    said, waits = N.cause_analysis({N.CARRIES: nc}, None)
    assert not waits and "NOT KNOWN for G4-1/x" in said and "so no cause analysis is required" not in said
    assert N.cause_analysis({N.CARRIES: {**nc, "not_computable": []}}, None)[0].endswith("no value is above 0.10 mm, so no cause analysis is required")


# ---- R4: an INVALID that cannot become final
def test_R4_why_no_final_word_can_come_is_named_and_no_outcome(tmp_path, monkeypatch, capsys):
    """The repeat of a damaged record is refused (selfcheck.py), so the repeats stay open for ever; "repeats are missing" alone would hide the cause."""
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(slip))
    (m.out / "G4-1/tour_s1.json").write_text("{not json")
    v = m.judge()
    assert v["status"] == "INVALID" and not v["final"]
    m.second("INVALID", 1)
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "N" and x["STILL_OPEN"].startswith("the files of the run do not hold together, so it would be INVALID: ") and "tour_s1" in x["STILL_OPEN"]
    assert not re.search(r"NOT PASSED|PASS\b|core.slip|tour_s2", text), text


# ---- R5: several final verdicts


def test_R5_a_not_passed_is_not_taken_back_by_a_later_invalid(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(slip))
    T._rerun(m.out, executor=T.make_exec(slip))
    assert m.judge("VERDICT_1")["status"] == "NOT PASSED" and m.v["final"]
    m.second()
    (m.out / "notes.txt").write_text("x")
    assert m.judge("VERDICT_2")["status"] == "INVALID" and m.v["final"]
    code, text, _ = m.ask(capsys)
    assert code == 4 and "VERDICT_1.json, not VERDICT_2.json" in text                            # which one counts is said
    m.verdict = m.verdict.with_name("VERDICT_1.json")
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "B" and "VERDICT_2.json: INVALID, final" in x["VERDICT_FILES"] and "does not take back a 'not passed'" in x["VERDICT_FILES"]


def final(word, **more):
    return {"status": word, "final": True, "n_starts": 1, **more}


@pytest.mark.parametrize("finals, counts", [
    ([final("PASS"), final("NOT PASSED")], None),                                                # the same inputs, another word: section 5.6
    ([final("NOT PASSED"), final("PASS")], None),
    ([final("PASS"), final("INVALID", integrity={"problems": ["x"]})], None),
    ([final("INVALID", integrity={"problems": ["x"]}), final("PASS")], None),
    ([final("NOT PASSED"), final("PASS", n_starts=2)], "0"),
    ([final("NOT PASSED"), final("INVALID", selfcheck={"nonidentical": ["G4-1/s33000"], "attempts": [1]})], None),       # P-303: a repeat that is not identical makes the test invalid
    ([final("PASS"), final("NOT PASSED", failed_by_rule="a crash in a repeat")], "1"),
    ([final("INVALID", integrity={"problems": ["x"]}), final("NOT PASSED", rule6={"failed": ["x"], "events": [1]})], "1"),
    ([final("PASS"), final("PASS", n_starts=2)], "0")])
def test_R5_which_final_verdict_counts(finals, counts):
    assert N.of_record([(str(i), x) for i, x in enumerate(finals)])[0] == counts


# ---- R6: the page
def test_R6_every_outcome_of_a_run_gives_the_hours_and_the_largest_memory():
    """P-303 (4), registration 7.3: the largest memory is reported; section 6: first start and last record with the result."""
    for k in ("A", "B", "C", "D", "E1", "E2"):
        assert {"COMPUTE_HOURS", "FIRST_START", "LAST_RECORD", "MEMORY_MAX"} <= set(re.findall(r"\{\{(\w+)\}\}", SECTIONS[k])), k
    assert {"COMPUTE_HOURS", "FIRST_START", "LAST_RECORD", "MEMORY_MAX", "WAITED_FOR_MEMORY"} <= N.UNDISPUTED


@pytest.mark.parametrize("words", ["the check let all 5 of 5 such drops pass", "passed only just (chance test 0.043", "it is not known either whether an analysis is required"])
def test_R6_the_fixed_block_says_it(words):
    assert words in COMMON


def test_R6_the_places_of_every_letter_are_filled(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    _, text, x = m.ask(capsys, "--d3", str(d3(tmp_path, "ALL FIVE PASSED")))
    assert letter(text) == "A" and filled(text, x, "A") == set()
