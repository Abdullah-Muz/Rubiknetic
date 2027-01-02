"""Tests of scored_ready.py and of the rows and lines in SCORED_START_SHEET.md. No start, no simulation; answers and readings are made up.

  PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider experiments/D70_before_d3/test_scored_ready.py"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO)]
import scored_ready as S  # noqa: E402

SHEET = (HERE / "SCORED_START_SHEET.md").read_text(encoding="utf-8")
LOG = (REPO / "docs/DECISION_LOG.md").read_text(encoding="utf-8")
RESULTS = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/results"


def row(word="ALL FIVE PASSED", answer="Yes"):
    (x,) = [x for x in SHEET.splitlines() if x.startswith("| P-NNN | **The scored G4 run may be started**")]
    for a, b in (("P-NNN", "P-900"), ("<D-3 WORD>", word), ("<STEP 13 ROW>", "P-901"), ("<D-3 ROW>", "P-902"), ("<DATE>", "2027-01-09"), ("<ANSWER>", answer)):
        x = x.replace(a, b)
    (asked,) = [x[2:] for x in SHEET.splitlines() if x.startswith("> May I start the scored G4 test")]
    return x.replace("<QUESTION>", asked)


@pytest.mark.parametrize("word", ["ALL FIVE PASSED", "INCOMPLETE", "THE USER DECIDES", "NOT CLEARLY FROM OUTSIDE"])
def test_the_row_of_the_sheet_is_accepted_and_has_no_place_left(word):
    assert "<" not in row(word) and S.users_yes({"P-900": row(word)}, "P-900", word) is None


def test_a_row_that_names_another_word_or_is_no_yes_is_refused():
    ok = row("INCOMPLETE")
    assert "does not name that" in S.users_yes({"P-900": row()}, "P-900", "INCOMPLETE") and "does not name that" in S.users_yes({"P-900": row()}, "P-900", None)
    for old, new in (("may be started", "may not be started"), ("APPROVED BY THE USER", "RECORDED"), (S.FREEZE, S.FREEZE[:8])):
        assert old in ok and S.users_yes({"P-900": ok.replace(old, new)}, "P-900", "INCOMPLETE"), old
    assert S.users_yes({}, "P-900", "ALL FIVE PASSED")


def test_no_row_of_the_log_so_far_is_a_yes():
    rows = S.rows_of(LOG)
    assert len(rows) > 300 and [n for n in rows if S.users_yes(rows, n, "ALL FIVE PASSED") is None] == []


def test_the_recorder_of_d3_is_not_the_one():
    c = lambda out, res: ["python", "-B", "tools/scored_run_recorder.py", "--out", out, "--results", res, "--stop-when", "x"]  # noqa: E731
    good = c(f"{S.EVIDENCE}/recorder.jsonl", RESULTS)
    assert S.recorders([["bash"], good], RESULTS) is None
    assert "0 recorders" in S.recorders([["bash"]], RESULTS) and "2 recorders" in S.recorders([good, good], RESULTS)
    for bad in (c("/mnt/c/dev/g4_d3_evidence/recorder.jsonl", RESULTS), c(f"{S.EVIDENCE}/r", "/mnt/c/dev/Rubiknetic_d3_run/x")):
        assert "another run" in S.recorders([bad], RESULTS)


def test_other_jobs_by_the_launchers_own_pattern():
    sh = (REPO / "experiments/E9_scored_g4/run_scored.sh").read_text(encoding="utf-8")
    assert S.others([["python", "experiments/D28_g4_planner/seq_tour.py"], ["python", "tools/scored_run_recorder.py", "--results", RESULTS], ["bash", "tools/freeze_tests.sh"]], sh) == ["python experiments/D28_g4_planner/seq_tour.py", "bash tools/freeze_tests.sh"]


def test_the_word_of_d3_is_told_with_its_breaks():
    assert S.d3_word(None)[0] is None and S.d3_word({"whole": "ALL FIVE PASSED"}) == ("ALL FIVE PASSED", "ALL FIVE PASSED; starts that broke off: not in this reading")
    assert S.d3_word({"whole": "ALL FIVE PASSED", "starts_that_broke_off": ["start 1, s28139 TF3: inside"]})[1].endswith("start 1, s28139 TF3: inside")


def test_the_lines_of_the_sheet_name_files_and_options_that_exist():
    for f in set(re.findall(r"(?:experiments|tools)/[\w/]+\.(?:py|sh)", SHEET)):
        assert (REPO / f).is_file() or f.startswith("experiments/D71_g4_result_texts/"), f
    for f, options in (("tools/scored_run_recorder.py", ("--out", "--results", "--stop-when")), ("experiments/E9_scored_g4/selfcheck.py", ("--as-runner-worker",)), ("tools/verify_g4.py", ("--results", "--trials", "--compare")),
                       ("experiments/E9_scored_g4/verdict.py", ("--failed-by-rule", "--run-stopped")), ("tools/check_lost_tour_reruns.py", ("--results", "--logs")), ("experiments/E9_scored_g4/run_scored.sh", ("--resume",))):
        assert all(o in (REPO / f).read_text(encoding="utf-8") and o in SHEET for o in options), f


def test_the_line_that_watches_shows_no_outcome(tmp_path):
    """The start log names safe stops; the line of the sheet must leave them out."""
    (line,) = re.findall(r"^grep -avE .*$", SHEET, re.M)
    log = tmp_path / "start1.log"
    log.write_text("launch 1 T boot b\nstart 1: commit x\nRECORD G4-1/s33000 void=False safe_stop={'reason': 'x'} exception=True\nCOMPUTE compute used 11.0 h\nREPORT-AND-CONTINUE x\nMEMWAIT G4-1/s33001 poll 1\nINTERRUPTED after 9 s: OSError\nstart1 exit 3\n")
    got = subprocess.run(["bash", "-c", line.replace("scored_logs/start1.log", str(log))], capture_output=True, text=True).stdout
    assert got == "launch 1 T boot b\nstart 1: commit x\nMEMWAIT G4-1/s33001 poll 1\nINTERRUPTED after 9 s: OSError\nstart1 exit 3\n"


def test_the_forms_of_the_interruption_lines_are_those_that_the_verdict_reads():
    from experiments.E9_scored_g4 import verdict as V
    lines = re.search(r"<!-- interruption lines -->\n```\n(.*?)```", SHEET, re.S)[1].splitlines()
    assert len(lines) == 4 and all(V.CAUSE_RE.match(x) for x in lines), lines
