"""D74: where the words of the G4 registration and its programs part. Made-up runs (helpers of tests/test_g4_verdict.py), no simulation.
Each test states what the program DOES today; the sentence of the text stands in its docstring."""
import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
_s = importlib.util.spec_from_file_location("d74_verdict_helpers", REPO / "tests/test_g4_verdict.py")
T = importlib.util.module_from_spec(_s)
sys.modules[_s.name] = T
_s.loader.exec_module(T)
V = T.V


def says(word, code=0, differs=False):
    return lambda o, t, j: {"word": word, "exit": code, "differs": differs, "said": "made up", "sha256": {}}


def slip(rec, trial):
    if trial["seed"] == 2:
        rec["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2


def test_judges_differ_is_final_without_the_reruns_and_can_be_followed_by_a_second_final_word(tmp_path, monkeypatch):
    """5.6: "One exception: a NOT PASSED by rule 6 ... is final by itself and waits for no input." The program has a second one."""
    out, kw = T._decided(tmp_path, monkeypatch)
    res = V.verdict(out, **{**kw, "second": says("NOT PASSED", 1, True)})
    assert (res["status"], res["final"]) == ("NOT PASSED", True) and not res["rule6"]["failed"]
    assert any("§7.6" in x for x in res["inputs_not_waited_for"])
    T._rerun(out, executor=T._differs(T.make_exec()))                    # afterwards a re-run with another result
    res = V.verdict(out, **{**kw, "second": says("NOT PASSED", 1, True)})
    assert (res["status"], res["final"]) == ("INVALID", True)


@pytest.mark.parametrize("second", [None, says(None, 2), says("PASS", 1, True), says("INVALID", 1)])
def test_a_failed_run_is_final_without_a_result_of_the_second_judge(tmp_path, monkeypatch, second):
    """5.6: "If it gives no result (...), there is no verdict yet." The program waits for it only before a PASS."""
    out, kw = T._decided(tmp_path, monkeypatch, executor=T.make_exec(slip))
    T._rerun(out, executor=T.make_exec(slip))
    res = V.verdict(out, **{**kw, "second": second})
    assert (res["status"], res["final"]) == ("NOT PASSED", True)


def test_a_disagreement_while_records_are_missing_leaves_the_run_open(tmp_path, monkeypatch):
    """5.6: "If the second judge says NOT PASSED or INVALID, or differs on one single tour, the run is NOT PASSED." Not while a tour lacks its record."""
    out, kw = T._decided(tmp_path, monkeypatch)
    T._drop_record(out, ("G4-1", "tour_s3"))
    res = V.verdict(out, **{**kw, "second": says("NOT PASSED", 1, True)})
    assert res["status"] == "INCOMPLETE" and res["final"] is False


@pytest.mark.parametrize("word, want", [("outside", "PASS"), ("not shown", "NOT PASSED")])
def test_the_program_takes_outside_for_ctrl_c(tmp_path, monkeypatch, word, want):
    """7.3: "Not shown: anything else, including Ctrl-C, a closed terminal and a kill by a person, which are never 'outside'." """
    out, kw = T._decided(tmp_path, monkeypatch)
    T._rerun(out)
    for k in (1, 2):
        (out.parent / V.LOGS_DIRNAME / f"start{k}.log").write_text(f"launch {k} {T.T0} boot b\n{T.TB}KeyboardInterrupt\nstart{k} exit 130\n")
    (out.parent / V.LOGS_DIRNAME / "start3.log").write_text(f"launch 3 {T.T0} boot b\nstart 1: commit abc; 4 of 4 trials to run\nstart3 exit 0\n")
    T._cause(out, *[f"start {k}: {word} | the user pressed Ctrl-C" for k in (1, 2)])
    res = V.verdict(out, **kw)
    assert (res["status"], res["final"]) == (want, True)


def test_two_different_words_after_the_stop_are_not_noticed_by_any_program(tmp_path, monkeypatch):
    """5.6: "two runs after the stop with the same inputs and different statuses are reported and make the result INVALID pending review"."""
    out, kw = T._decided(tmp_path, monkeypatch)
    T._rerun(out)
    runs = out.parent / "verdict_runs"
    runs.mkdir()
    (runs / "VERDICT_20270101T000000.000000Z.json").write_text('{"status": "NOT PASSED", "final": true}')
    (runs / "VERDICT_20270101T000000.000000Z.md").write_text("# G4 verdict (scored): **NOT PASSED**\n")
    res, text, _, _ = V.run_and_keep(out, **kw)
    assert res["status"] == "PASS" and "verdict_runs" not in text and "NOT PASSED" not in text
