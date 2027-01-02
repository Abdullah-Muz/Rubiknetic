"""Where must the rows of D-3 stand in the REAL decision log, so that approval.py takes them? Standard library only; no simulation.
The answers in here are made up; nothing in this file is an approval.

  python -B -m pytest -q -p no:cacheprovider experiments/D70_before_d3/test_rows_of_the_real_log.py
  python -B experiments/D70_before_d3/test_rows_of_the_real_log.py FILE P-NNN      does the log FILE, as it lies there, let D-3 start by this row? (run it before every push to main)"""
import datetime
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "experiments/E9_scored_g4/fault_smoke_d3"))
import approval as A  # noqa: E402

FREEZE, DAY = "caa08d32bbc847d142f4116644d160e6597dde91", datetime.date(2027, 1, 2)
STEP13 = "| P-9001 | **STEP 13: PASS at the freeze commit caa08d32.** Not approved: the planned-fault tours (D-3), the scored run. | RECORDED (2027-01-01) |"


def log_of_the_freeze():
    """The log as it stood at the freeze: up to P-312, P-15, and what stands behind it. Real rows that came later (P-313 on, wherever they stand) are left out, or they would answer in place of the made-up ones."""
    later = lambda y: (m := re.match(r"\| P-(\d+) \|", y)) and int(m[1]) > 312  # noqa: E731
    x = [y for y in (REPO / "docs/DECISION_LOG.md").read_text(encoding="utf-8").splitlines() if not later(y)]
    at = next(i for i, y in enumerate(x) if y.startswith("| P-312 |"))
    old = next(i for i, y in enumerate(x) if y.startswith("| P-15 |"))
    assert at < old
    return x[:at + 1], [x[old]], x[old + 1:]


def start(name):
    r = A.draft("P-NNN").replace("| P-NNN |", f"| {name} |", 1)
    for place, what in (("<FREEZE>", FREEZE), ("<ANSWER>", "Yes"), ("<DATE>", str(DAY))):
        r = r.replace(place, what)
    return r


def word(*parts, row="P-9002"):
    try:
        return A.freeze_commit("\n".join(y for p in parts for y in p), row, DAY)
    except ValueError as e:
        return str(e)


def test_behind_p312_the_start_row_is_refused_because_p15_names_d3():
    above, p15, below = log_of_the_freeze()
    assert "P-15, later than P-9002" in word(above, [STEP13, start("P-9002")], p15, below)


def test_as_the_last_row_of_the_table_behind_p15_it_holds():
    above, p15, below = log_of_the_freeze()
    assert word(above, [STEP13], p15, [start("P-9002")], below) == FREEZE


def test_the_row_of_step_13_must_come_first():
    above, p15, below = log_of_the_freeze()
    assert "P-9003, later than P-9002" in word(above, [STEP13.replace("P-9001", "P-9003")], p15, [start("P-9002")], below)


def test_what_other_work_may_not_write_while_d3_is_open():
    above, p15, below = log_of_the_freeze()
    for text in ("**G5.** Not approved: D-3, the scored run.", "**G5:** tried on the ten practice tours of round 4", "**G6:** branch made from caa08d32", "**G6:** planned faults"):
        assert "P-9003, later than P-9002" in word(above, [STEP13, f"| P-9003 | {text} | RECORDED |"], p15, [start("P-9002")], below), text
    assert word(above, [STEP13, "| P-9003 | **D-3, for information only:** x | RECORDED (2027-01-02) |"], p15, [start("P-9002")], below) == FREEZE
    assert word(above, [STEP13, "| P-9003 | **G5:** table read. Not approved: the scored run. | RECORDED |"], p15, [start("P-9002")], below) == FREEZE


def test_the_row_of_the_start_sheet_is_the_draft_with_the_freeze_commit():
    sheet = (REPO / "experiments/D70_before_d3/D3_START_SHEET.md").read_text(encoding="utf-8")
    (row,) = [x for x in sheet.splitlines() if x.startswith("| P-NNN | **D-3 may be started")]
    (asked,) = [x[2:] for x in sheet.splitlines() if x.startswith("> May I start the five practice tours")]
    assert row == A.draft("P-NNN").replace("<FREEZE>", FREEZE) and f'Question, <DATE>: "{asked}" Answer:' in row


def test_the_gate_table_stands_behind_every_row_and_can_end_the_approval():
    above, p15, below = log_of_the_freeze()
    at = next(i for i, x in enumerate(below) if x.startswith("| G4 "))

    def says(text):
        return word(above, [STEP13], p15, [start("P-9002")], [*below[:at], f"| G4 Bimanual autonomy | **IN PROGRESS, NOT PASSED.** {text} |", *below[at + 1:]])
    for bad in ("Frozen in `caa08d32`.", "Neither the planned-fault practice tours nor the scored run has flown.", "D-3 comes next."):
        assert "later than P-9002" in says(bad), bad
    assert says("Rules and robot program frozen (P-312); practice round 4 passed 10 of 10 (P-287); the scored run has not flown.") == FREEZE
    for page in ("experiments/E9_scored_g4/fault_smoke_d3/RUN_CARD.md", "experiments/D70_before_d3/D3_START_SHEET.md"):
        assert "The gate table below the decisions counts, too" in (REPO / page).read_text(encoding="utf-8")


if __name__ == "__main__":
    try:
        print("this row lets D-3 start at", A.freeze_commit(Path(sys.argv[1]).read_text(encoding="utf-8"), sys.argv[2]))
    except ValueError as e:
        sys.exit(f"REFUSED: {e}")
