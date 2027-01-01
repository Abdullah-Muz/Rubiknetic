"""The made-up cases of REVIEW_D71.md as tests, with what has to come out after the repairs (REPAIRS_D71.md). ALL RUNS HERE ARE MADE UP; no simulation.

The runs are written by run.py's own writer and judged by the frozen verdict.py, as in test_report_numbers.py. In the last tests the real second judge, tools/verify_g4.py, reads such a run."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "tests"), str(REPO)]
from test_report_numbers import COMMON, SECTIONS, TEXT, H, Made, N, T, V, d3, good, heard, slip  # noqa: E402

LOST = ("G4-1", "tour_s3")


def letter(text: str) -> str:
    (x,) = re.findall(r"^TEMPLATE: (\w+)", text, re.M)
    return x


def filled(text: str, x: dict, which: str) -> set:
    """Placeholders of a template and the fixed block that the program did not print (those filled by hand set aside)."""
    hand = set(re.findall(r"^\| `(\w+)` \| by hand", TEXT, re.M))
    return set(re.findall(r"\{\{(\w+)\}\}", SECTIONS[which] + COMMON)) - set(x) - hand


def crash(seed: int, kind: str | None = None):
    base = T.make_exec()

    class Exec(base):
        @classmethod
        def run_tour(cls, trial, scored_seeds):
            if trial["seed"] == seed and trial["fault"] == kind:
                cls.started = True
                raise ValueError("our own program")
            return base.run_tour(trial, scored_seeds)
    return Exec


def resumed(m):
    """A second start that flies the rest."""
    doc = T.R.load_trials(m.raw, plan_root=m.root)
    arts = {"model.xml": T.R._sha((m.root / "model.xml").read_bytes()), **doc["plan_hashes"]}
    T.R.execute(m.out, doc, "abc", T.ENV, "abc", executor=T.make_exec(), arts=arts, check_git=False, log=lambda s: None, in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])
    T._log(m.out, 2, "start2 exit 0")


def change(m, fn):
    d = json.loads(m.verdict.read_text())
    fn(d)
    m.verdict.write_text(json.dumps(d))


# ---- M1, S2: a program error
def test_M1_a_program_error_in_a_tf5_tour_is_reported(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(V.SL, "list_problems", lambda *a: [])
    m = Made(tmp_path, monkeypatch, n=2, executor=crash(2, "TF5"), exps=["G4-1", "G4-6"], faults=[(None, None), ("TF5", 4)])
    T._rerun(m.out)
    assert m.judge()["status"] == "NOT PASSED" and m.v["final"]
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "B" and x["FAULT_GOOD"] == "0 of 1" and x["CLEAN_GOOD"] == "1 of 1"
    assert x["TF5_TIMES"] == "G4-6/tour_s2: no recording, broken off by an error of the program: ValueError: our own program"
    assert x["STOPS_FAULT"].endswith("ValueError: our own program") and "not known for G4-6/tour_s2" in x["J2_FLOWN"] and "not known for G4-6/tour_s2" in x["WRIST_FLOWN"]


def test_M1_a_recording_that_the_record_names_must_be_there(tmp_path):
    rec = {"array_files": {"trace": {}}}
    with pytest.raises(N.Refuse, match="recording of G4-6/x"):
        N.tf5_times(tmp_path, {"G4-6/x": ({}, rec)}, ["G4-6/x"])
    assert "the record names none" in N.tf5_times(tmp_path, {"G4-6/x": ({}, {"array_files": {}})}, ["G4-6/x"])[0]


def test_S2_the_error_is_named_on_one_line(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=crash(2))
    T._rerun(m.out)
    m.judge()
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "B" and x["CLEAN_GOOD"] == "2 of 3" and x["FAILED_TOURS"].endswith("robot: broken off by an error of the program: ValueError: our own program")
    assert x["STOPS_CLEAN"] == "G4-1/tour_s2: broken off by an error of the program: ValueError: our own program" and "Traceback" not in text


# ---- M2: every INVALID is reported
DAMAGE = {"a changed record": lambda m: (m.out / "G4-1/tour_s2.json").write_text((m.out / "G4-1/tour_s2.json").read_text() + " "),
          "an unreadable record": lambda m: (m.out / "G4-1/tour_s2.json").write_text("{not json"),
          "a changed recording": lambda m: (m.out / "G4-1/tour_s2.trace.npz").write_bytes(b"x"),
          "a foreign file": lambda m: (m.out / "notes.txt").write_text("x"),
          "a line of the ledger gone": lambda m: T._rewrite_ledger(m.out, [x for x in T.R.read_lines(m.out / T.R.LEDGER) if x["tid"] != "tour_s2"]),
          "an unreadable line in the ledger": lambda m: (m.out / "LEDGER.txt").write_text("{not json\n" + (m.out / "LEDGER.txt").read_text()),
          "an unreadable line in the starts": lambda m: (m.out / "STARTS.txt").write_text("{not json\n" + (m.out / "STARTS.txt").read_text()),
          "another plan": lambda m: (m.root / m.raw["trials"][1]["plan"]).write_text("{}"),
          "another trial list": lambda m: m.trials.write_text(json.dumps({**m.raw, "trials": m.raw["trials"][::-1]})),
          "an unreadable manifest": lambda m: (m.out / "MANIFEST.json").write_text("{not json")}


@pytest.mark.parametrize("what", sorted(DAMAGE))
def test_M2_damaged_files_are_reported_as_invalid(tmp_path, monkeypatch, capsys, what):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    DAMAGE[what](m)
    m.verdict.unlink()
    try:
        m.judge()
    except Exception as e:  # noqa: BLE001 -- what verdict.py itself cannot read gives no verdict, so there is none to report
        pytest.skip(f"verdict.py gives no verdict here: {type(e).__name__}")
    code, text, x = m.ask(capsys)
    if not m.v["final"]:
        assert code == 0 and letter(text) == "N"
        return
    assert m.v["status"] == "INVALID" and code in (0, 3) and letter(text) == "D" and x["PROBLEMS"] != "none", text[:400]
    assert filled(text, x, "D") == set()
    if "record" in what and "recording" not in what or "gone" in what:
        assert "G4-1/tour_s2" in x["CLEAN_GOOD"] and "NOT COMPLETE, could not be used" in x["J2_FLOWN"]


def test_M2_without_the_second_judges_printout_an_invalid_run_says_so(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    (m.out / "notes.txt").write_text("x")
    m.judge()
    m.printed.write_text("Traceback (most recent call last):\n  ...\nexit 1\n")
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "D" and x["SECOND_JUDGE"].startswith("the second judge gave no word: source incomplete") and x["JUDGES_AGREE"].startswith("not given")


def test_M2_a_crash_goes_before_damage_and_both_are_named(tmp_path, monkeypatch, capsys):
    """S1, too: E1 stands before INVALID, and the causes of an INVALID stay listed."""
    m = Made(tmp_path, monkeypatch)
    T._rerun(m.out, executor=T._differs(T.make_exec()))
    T._log(m.out, 1, "start1 exit 139")
    (m.out / "G4-1/tour_s2.json").write_text("{not json")
    m.judge()
    m.second("INVALID", 1)
    code, text, x = m.ask(capsys)
    assert m.v["status"] == "NOT PASSED" and letter(text) == "E1" and code in (0, 3) and "not bitwise identical" in x["PROBLEMS"] and filled(text, x, "E1") == set()
    assert "{{PROBLEMS}}" in SECTIONS["E1"]


# ---- M3: the required cause analysis
def need(d):
    d[N.CARRIES].update(rca_required=[{"trial": "G4-1/tour_s2", "carry": 1, "post_carry_static_drift_mm": 0.2, "window_ended_by": "B"}], max_post_carry_static_drift_mm=0.2, n_carries=4)


def test_M3_no_pass_is_claimed_before_the_required_analysis(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    assert "whether a cause analysis is required is NOT KNOWN for G4-1/tour_s1" in m.ask(capsys)[2]["CAUSE_ANALYSIS"]      # the made-up recordings hold no carries
    change(m, need)
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "AW" and "CAUSE ANALYSIS REQUIRED for G4-1/tour_s2 carry 1 (0.200 mm); it is NOT REPORTED YET" in x["CAUSE_ANALYSIS"] and filled(text, x, "AW") == set()
    f = tmp_path / "RCA.md"
    f.write_text("about another tour")
    assert m.ask(capsys, "--analysis", str(f))[0] == 2 and m.ask(capsys, "--analysis", str(tmp_path / "none.md"))[0] == 2
    f.write_text("tour_s2, carry 1: the cause")
    code, text, x = m.ask(capsys, "--analysis", str(f))
    assert code == 0 and letter(text) == "A" and "reported in RCA.md, sha256" in x["CAUSE_ANALYSIS"]


def test_M3_the_page_has_no_pass_title_for_it():
    title = re.search(r"^\*\*Title:\*\* (.*)$", SECTIONS["AW"], re.M)[1]
    assert "passed" not in title.lower() and "G4 passed in simulation" not in SECTIONS["AW"] and "{{CAUSE_ANALYSIS}}" in COMMON and "{{CAUSE_ANALYSIS}}" in SECTIONS["AW"]


def test_M3_what_could_not_be_worked_out_is_named():
    said, waits = N.cause_analysis({N.CARRIES: {"rca_required": [], "not_computable": [{"trial": "G4-1/x"}], "max_post_carry_static_drift_mm": None}}, None)
    assert not waits and "NOT WORKED OUT for G4-1/x" in said and "no slide could be worked out" in said


# ---- M4, S3: lost tours, starts
def test_M4_a_tour_lost_in_a_crash_is_named(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(interrupt_seed=3))
    T._rerun(m.out)
    T._log(m.out, 1, "start1 exit 139")
    T._cause(m.out, "start 1: inside | crash")
    m.judge(**heard("INCOMPLETE", 0, False))
    m.second("INCOMPLETE")
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "E1" and x["LOST_TOURS"] == "G4-1/tour_s3 (start1.log), no record and no repeat" and x["MISSING_TOURS"] == "G4-1/tour_s3"


def test_M4_six_starts_that_lost_the_same_tour(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(interrupt_seed=3), starts=6)
    T._rerun(m.out)
    m.judge(**heard("NOT PASSED", 0, False))
    m.second("NOT PASSED")
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "E2" and x["RUN_STOPPED"] == "six starts used" and x["LOST_TOURS"] == f"G4-1/tour_s3 ({', '.join(f'start{k}.log' for k in range(1, 7))}), no record and no repeat"


def test_M4_a_start_that_never_began_lost_no_tour(tmp_path):
    (tmp_path / "scored_logs").mkdir()
    (tmp_path / "scored_logs/start2.log").write_text("launch 2 T boot b\nstart2 exit 1\n")
    r6 = {"lost": [], "events": [{"what": "start2.log"}, {"what": "rerun 1"}]}
    assert N.lost(r6, tmp_path / "results", ["a", "b"], {"a"}) == [] and N.lost({**r6, "events": [{"what": "STARTS 1"}]}, tmp_path / "results", ["a", "b"], {"a"}) == ["b (STARTS 1), no record and no repeat"]


def test_S3_a_start_that_waited_for_memory_in_vain_is_named(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(interrupt_seed=2))
    resumed(m)
    T._log(m.out, 1, "INTERRUPTED after 1 s: low memory before tour G4-1/tour_s2: waited 6 h\nstart1 exit 3")
    T._cause(m.out)
    T._rerun(m.out)
    assert m.judge()["status"] == "PASS"
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "A" and x["INTERRUPTIONS"] == "start1.log: waited for memory in vain, no tour in flight; it used up a start" and x["LOST_TOURS"] == "none" and x["STARTS"] == "2 of at most 6"


# ---- M5, S14: D-3
@pytest.mark.parametrize("whole, tour", [("THE USER DECIDES", "THE JUDGES DISAGREE"), ("INCOMPLETE", "SAYS NOTHING"), ("NOT ALL PASSED", "FAILED")])
def test_M5_a_scored_run_that_the_user_allowed_is_reported_with_the_row(tmp_path, monkeypatch, capsys, whole, tour):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    monkeypatch.setattr(N, "REGISTERED", m.trials)                                          # the label is forced to reach this branch; the data are made up
    log = tmp_path / "LOG.md"
    log.write_text("| P-900 | **The scored run may start although one of the planned-fault tours has no clear result** | **APPROVED (USER DECISION 2027-01-09)** |\n"
                   "| P-901 | **Planned-fault tours and the scored run: nothing decided** | RECORDED |\n| P-902 | the planned-fault tours; the scored run | NOT APPROVED |\n")
    monkeypatch.setattr(N, "DECISIONS", log)

    def ask(*more):
        c = N.main(["--results", str(m.out), "--trials", str(m.trials), "--verdict", str(m.verdict), "--second", str(m.printed), "--plan-root", str(m.root), "--d3", str(d3(tmp_path, whole, tour)), *more])
        return c, capsys.readouterr().out
    assert ask()[0] == 4 and [ask("--d3-row", r)[0] for r in ("P-901", "P-902", "P-999", "x")] == [2] * 4
    code, text = ask("--d3-row", "P-900")
    assert code == 0 and letter(text) == "A" and f"{{{{D3_WORD}}}} = {whole} " in text and "{{D3_ROW}} = P-900: APPROVED (USER DECISION 2027-01-09)" in text and "{{D3_ROW}}" in COMMON


@pytest.mark.parametrize("bad", [{}, {"28135": {"fault": "TF1", "tour": "PASSED"}}, {str(28135 + 2 * i): {"fault": f"TF{i + 1}", "tour": "FAILED" if i == 2 else "PASSED"} for i in range(5)},
                                 {str(28173 + i): {"fault": f"TF{i + 1}", "tour": "PASSED"} for i in range(5)}])
def test_S14_a_reading_that_contradicts_itself_or_is_of_other_tours_is_refused(tmp_path, bad):
    p = tmp_path / "e.json"
    p.write_text(json.dumps({"whole": "ALL FIVE PASSED", "per_tour": bad}))
    with pytest.raises(N.Refuse) as e:
        N.d3_values(p)
    assert e.value.code == 4


# ---- M6, M8, S7, S11: the judges
def test_M6_a_tour_that_fails_at_both_judges_is_named_in_C(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(slip))
    T._rerun(m.out, executor=T.make_exec(slip))
    m.judge(**heard("NOT PASSED", 1, True))
    m.second("NOT PASSED", 1)
    m.printed.write_text(m.printed.read_text().replace("3 of 3 tours agree", "2 of 3 tours agree").replace("exit 1", "  DISAGREE tour_s2: reason CONTACT_SLIP != OTHER\nexit 1"))
    code, text, x = m.ask(capsys)
    assert code == 3 and letter(text) == "C" and x["FAILED_AT_BOTH"] == "1 of 3 tours (tour_s2)" and x["FAILED_AT_ONE"] == "no tour" and x["OTHER_REASON"] == "tour_s2" and filled(text, x, "C") == set()
    assert "{{FAILED_AT_BOTH}}" in re.search(r"^\*\*Title:\*\* (.*)$", SECTIONS["C"], re.M)[1]


def test_M6_a_tour_that_fails_at_one_judge_is_named_as_such(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge(**heard("NOT PASSED", 1, True))
    m.second("NOT PASSED", other=["tour_s2"])
    _, _, x = m.ask(capsys)
    assert x["FAILED_AT_BOTH"] == "0 of 3 tours" and x["FAILED_AT_ONE"] == "tour_s2 (first judge passes, second fails)" and x["OTHER_REASON"] == "no tour"


@pytest.mark.parametrize("word, code, other", [("NOT PASSED", 0, ["tour_s2"]), ("PASS", 1, []), ("INVALID", 1, [])])
def test_M8_a_final_pass_is_not_overruled_by_another_printout(tmp_path, monkeypatch, capsys, word, code, other):
    m = good(tmp_path, monkeypatch)
    assert m.judge(**heard("PASS", 0, False))["status"] == "PASS"
    m.second(word, code, other)
    code, text, x = m.ask(capsys)
    assert code == 4 and "is not what the verdict got" in text and "TEMPLATE" not in text and x == {}


def test_a_second_judge_who_says_invalid_while_all_tours_agree_is_C(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge(**heard("INVALID", 1, False))
    m.second("INVALID", 1)
    code, text, x = m.ask(capsys)
    assert code == 3 and letter(text) == "C" and x["JUDGES_DIFFER"] == "by the records the first judge says PASS, the second INVALID" and x["FAILED_AT_BOTH"] == "0 of 3 tours"


def test_a_failed_run_is_reported_although_the_second_judge_gave_no_word(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(slip))
    T._rerun(m.out, executor=T.make_exec(slip))
    assert m.judge(**heard(None, 2, False))["final"]
    m.second()
    m.printed.write_text("G4 re-judge: INPUTS MISSING (exit 2): x\n")
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "B" and x["JUDGES_AGREE"].startswith("not given: the second judge gave no word") and "made up" in x["SECOND_JUDGE"]


@pytest.mark.parametrize("old, new", [("manifest commit abc", "manifest commit deadbeef"), ("3 registered", "4 registered"), ("3 records", "2 records"), ("1 start", "2 start")])
def test_S7_a_printout_of_another_run_is_refused(tmp_path, monkeypatch, capsys, old, new):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    assert old in m.printed.read_text()
    m.printed.write_text(m.printed.read_text().replace(old, new))
    code, text, x = m.ask(capsys)
    assert code == 4 and "of another run or another state of it" in text and x == {}


def test_S11_in_E1_the_counts_are_named_as_not_given_when_the_judges_differ(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    T._log(m.out, 1, "start1 exit 139")
    m.judge(**heard("NOT PASSED", 1, True))
    m.second("NOT PASSED", other=["tour_s2"])
    code, text, x = m.ask(capsys)
    assert code == 3 and letter(text) == "E1" and all(x[n] == "not given: the judges differ, see the block of template C" for n in N.NEEDED_WHEN_DIFFER) and filled(text, x, "E1") == set() and filled(text, x, "C") == set()


# ---- M7: nothing missing reads as none
@pytest.mark.parametrize("field", [*N.FIELDS, *(f"{f}.{x}" for f, xs in N.SUB.items() for x in xs)])
def test_M7_every_field_of_the_verdict_that_is_missing_is_named(tmp_path_factory, monkeypatch, capsys, field):
    global _good
    if _good is None:
        _good = good(tmp_path_factory.mktemp("m7"), monkeypatch)
        _good.judge()
        _good.second()
    keep, (top, _, low) = _good.verdict.read_bytes(), field.rpartition(".") if field.split(".")[0] in N.SUB and "." in field else ("", "", field)
    change(_good, lambda d: (d[top] if top else d).pop(low))
    code, text, x = _good.ask(capsys)
    _good.verdict.write_bytes(keep)
    assert code == 2 and field in text and x == {}


_good = None


def test_M7_values_that_the_records_lack_are_named():
    """maker_limits and the run's own numbers never count a missing value as 0."""
    got = []
    plan = {"steps": [{"kind": "reorient", "edge": []}], "ops": [{"op": "carry", "plan": {"chosen": {"waypoints": [[0, 1, 0]]}}}]}
    root = Path(__file__).parent
    N_load, N.load = N.load, lambda *a: plan
    try:
        N.maker_limits({"trials": [{"exp": "E", "tid": "t", "plan": "p"}]}, {"E/t": ({}, {"ops": ["carry"]})}, root, lambda *x: got.append(x[:2]))
    finally:
        N.load = N_load
    assert dict(got)["J2_FLOWN"].endswith("not known for E/t: the record does not say what was flown")


# ---- S4: nothing of a tour while the run goes on
def test_S4_while_the_run_goes_on_only_the_open_points_starts_and_hours(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(slip))
    T._drop_record(m.out, LOST)
    assert m.judge(**heard("NOT PASSED", 0, False))["status"] == "NOT PASSED" and not m.v["final"]
    m.second("NOT PASSED")
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "N" and set(x) == {"VERDICT_FINAL", "STILL_OPEN", "STARTS", "COMPUTE_HOURS"} and "1 of 3 tours have no record" in x["STILL_OPEN"]
    assert not re.search(r"NOT PASSED|PASS\b|fail|slip|tour_s2", text, re.I), text
    assert set(re.findall(r"\{\{(\w+)\}\}", SECTIONS["N"])) <= set(x)
    m2 = Made(tmp_path / "b", monkeypatch)
    T._drop_record(m2.out, LOST)
    m2.judge(**heard("INCOMPLETE", 0, False))
    m2.second("INCOMPLETE")
    other = m2.ask(capsys)[1]
    clean = lambda t: re.sub(r"\d+\.\d in", "h in", t)  # noqa: E731
    assert clean(other) == clean(text)                                                       # a run with a failed tour and one without read the same


# ---- S9, S15, S18
def test_S9_two_final_words_and_a_crash(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge("VERDICT_0")
    T._log(m.out, 1, "start1 exit 139")
    m.judge("VERDICT_1")
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "E1" and "VERDICT_0.json: PASS, final" in x["VERDICT_FILES"] and "THIS ONE COUNTS: the first one that rule 6" in x["VERDICT_FILES"]      # until the second reading: D (test_second_review.py)


def test_S15_a_turn_that_the_robot_stopped_has_no_whole_way_back():
    got, plan = [], {"steps": [{"kind": "turn", "edge": ["turn", 0, "g", 2], "face_dir": "+x"}] * 2, "ops": [{"op": "turn"}] * 2}
    rec = {"ops": ["turn:U2"] * 2, "ops_completed": 1, "turn_logs": {"t1": {"move": {"jam_stop": None}}, "t2": {"move": {"jam_stop": None}, "R2": {"fired": {"t": 1.0}}}}}
    N_load, N.load = N.load, lambda *a: plan
    try:
        N.maker_limits({"trials": [{"exp": "E", "tid": "t", "plan": "p"}]}, {"E/t": ({}, rec)}, HERE, lambda *x: got.append(x[:2]))
    finally:
        N.load = N_load
    assert dict(got)["WRIST_FLOWN"].startswith("1 of 1 turns") and dict(got)["WRIST_FLOWN"].endswith("left out: 1 turns that the robot stopped")


def test_S18_a_repeat_made_after_the_verdict_is_seen(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    T._rerun(m.out, key="G4-1/tour_s2")
    assert m.ask(capsys)[2]["REPEATS"] == "G4-1/tour_s1: identical; G4-1/tour_s2: identical (made after the verdict)"
    T._rerun(m.out, key="G4-1/tour_s3", executor=T._differs(T.make_exec()))
    code, text, _ = m.ask(capsys)
    assert code == 4 and "has to be run again" in text and "G4-1/tour_s3" in text
    assert m.judge("VERDICT_2")["status"] == "INVALID"
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "D" and "to be reviewed" in x["PROBLEMS"]


# ---- the texts
@pytest.mark.parametrize("words", ["the first possible place after the first turn", "shared processor and memory with other programs", "Neither number is the true gain", "about 1 in 4", "1 in 3 to nearly 1", "borders of an earlier test",
                                   "only on 2027-01-01", "after results had been seen", "{{D3_ROW}}", "{{RELEASES}}"])
def test_M9_M10_S5_S6_the_fixed_block_says_it(words):
    assert words in COMMON and "it is not the true gain" not in COMMON


def test_S12_S13_every_pass_line_carries_the_approved_phrase():
    page = (HERE / "SIGNOFF_ROW_R4.md").read_text(encoding="utf-8")
    reg = (REPO / "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md").read_text(encoding="utf-8")
    phrase = re.search(r'title and summary of the report\): "(.*?)" \(approved', reg)[1]
    lines = [x for block in re.findall(r"^```text\n(.*?)^```", page, re.M | re.S) for x in block.splitlines() if re.search(r"PASS in simulation|`PASS`|G4 PASSED|G4 passed", x)]
    assert len(lines) == 4 and all(phrase in x for x in lines)
    old = subprocess.run(["git", "-C", str(REPO), "show", "5e9814cb:experiments/D71_g4_result_texts/SIGNOFF_ROW_R4.md"], capture_output=True)
    if old.returncode == 0:                                                                  # the row that was read and found right is not touched
        row = re.search(r"^\| P-NNN \| \*\*G4 signed off;.*$", old.stdout.decode(), re.M)[0]
        assert row in page


# ---- the real second judge on made-up runs
def real(m, name: str):
    """tools/verify_g4.py in a process of its own, as verdict.second_judge() asks it; without git, because a made-up run is in none."""
    root = m.root
    for p in ("src", "tools"):
        if not (root / p).exists():
            (root / p).symlink_to(REPO / p)
    for p in ("experiments/E9_scored_g4", "experiments/D28_g4_planner"):
        (root / p).parent.mkdir(exist_ok=True)
        if not (root / p).exists():
            (root / p).symlink_to(REPO / p)

    def ask(out, trials, judged):
        crit = m.tmp / "crit.json"
        crit.write_text(json.dumps(judged))
        r = subprocess.run([sys.executable, "-B", str(REPO / "tools/verify_g4.py"), "--repo", str(root), "--results", str(out), "--trials", str(trials), "--compare", str(crit), "--skip-git-check"], capture_output=True, text=True)
        m.printed = m.tmp / name
        m.printed.write_text(r.stdout + r.stderr)
        word = re.search(r"^re-judged status: (PASS|NOT PASSED|INCOMPLETE|INVALID)", r.stdout, re.M)
        return {"word": word and word[1], "exit": r.returncode, "differs": "disagreement(s) with criteria.py" in r.stdout, "said": (r.stdout + r.stderr)[-300:], "sha256": {}}
    return {"second": ask}


@pytest.mark.skipif(shutil.which("git") is None, reason="needs the repository")
@pytest.mark.parametrize("bad", [False, True])
def test_the_real_second_judge_reads_a_made_up_run(tmp_path, monkeypatch, capsys, bad):
    ex = T.make_exec(slip if bad else None)
    m = Made(tmp_path, monkeypatch, executor=ex)
    T._rerun(m.out, executor=ex)
    m.judge(**real(m, "real.txt"))
    said = m.printed.read_text()
    code, text, x = m.ask(capsys)
    assert "re-judged status: " in said and "3 of 3 tours agree" in said, said[-1500:]
    assert (code, letter(text)) == (0, "B" if bad else "A"), (m.v["status"], m.v["second_judge"], text[:600])
    assert x["JUDGES_AGREE"] == "3 of 3" and x["CLEAN_GOOD"] == ("2 of 3" if bad else "3 of 3") and x["SECOND_JUDGE"] == ("NOT PASSED, exit 0" if bad else "PASS, exit 0")
    assert H and filled(text, x, letter(text)) == set()


def test_the_real_second_judge_on_a_stopped_and_on_a_damaged_run(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(interrupt_seed=3))
    T._rerun(m.out)
    v = m.judge(run_stopped="abandoned", **real(m, "a.txt"))
    assert v["final"] and v["second_judge"]["word"] == "INCOMPLETE"
    code, text, x = m.ask(capsys)
    assert code == 0 and letter(text) == "E2" and x["LOST_TOURS"] == "G4-1/tour_s3 (start1.log), no record and no repeat"
    (m.out / "G4-1/tour_s2.json").write_text("{not json")
    m.verdict.unlink()
    assert m.judge("VERDICT_2")["status"] == "INVALID"
    real(m, "b.txt")["second"](m.out, m.trials, {})
    code, text, x = m.ask(capsys)
    assert code in (0, 3) and letter(text) == "D" and x["SECOND_JUDGE"], text[:600]
