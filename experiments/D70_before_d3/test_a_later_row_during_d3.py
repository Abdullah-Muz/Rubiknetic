"""What happens if, after the first start of D-3, a row comes to main that ends the approval? With the kit's own made-up records; no simulation. Linux, in a clone.

  PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider experiments/D70_before_d3/test_a_later_row_during_d3.py"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "experiments/E9_scored_g4/fault_smoke_d3"))
import test_fault_smoke_d3 as K  # noqa: E402
from test_fault_smoke_d3 import clone  # noqa: E402, F401

OTHER = "| P-10000 | **Another matter.** Not approved: D-3 | RECORDED 2027-01-01 |\n"


@K.way
def test_a_row_that_names_d3_locks_the_run_and_only_rewording_it_opens_it(clone):  # noqa: F811
    d, log = clone, clone / "docs/DECISION_LOG.md"
    K.fresh(d, {"1:28137": "killed"})
    assert K.go(d)[0] == 3                                                       # broken off from outside: another start is allowed
    good, old = K._git(d, "rev-parse", "HEAD"), log.read_text(encoding="utf-8")

    def log_committed(text):                                                     # the log alone: the files of the run stay untracked, as in reality
        log.write_text(text, encoding="utf-8")
        K._git(d, "commit", "-q", "-m", "log", "--", "docs/DECISION_LOG.md")
        K.on_github(d)

    def main_says(text):                                                         # main moves on, the clone stays
        log_committed(text)
        K._git(d, "reset", "-q", "--hard", good)
        K._git(d, "update-ref", "refs/remotes/origin/g4-d3-run", good)
    main_says(old + OTHER)
    code, text = K.go(d)
    assert code == 2 and "GitHub's main does not allow" in text, text            # 1. the same command: refused
    again = old + OTHER + K.fill("P-NNN", "P-10001").replace(K.HASH, K.A.freeze_commit(old, K.ROW)) + "\n"
    main_says(again)
    code, text = K.go(d, row="P-10001")
    assert code == 2 and "0 rows are called P-10001" in text, text               # 2. the start row written once more (the run card's way): the clone does not know it
    log_committed(again)
    code, text = K.go(d, row="P-10001")
    assert code == 2 and "another commit than at the first start" in text, text  # 3. brought into the clone: another commit than at the first start
    K._git(d, "reset", "-q", "--hard", good)
    main_says(old + OTHER.replace("**Another matter.** Not approved: D-3", "**D-3, for information only:** another matter; reworded, the first wording is in git"))
    code, text = K.go(d)
    assert code == 0 and "All five tours have ended" in text, text               # 4. the other row reworded on main: the run goes on
