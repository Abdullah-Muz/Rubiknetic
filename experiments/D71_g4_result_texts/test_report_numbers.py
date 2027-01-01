"""Tests of report_numbers.py and of the two text pages. No simulation. ALL RUNS HERE ARE MADE UP, except practice round 4, which is read and never written.

The made-up runs are written by run.py's own writer with a stand-in for the robot (tests/test_g4_verdict.py) and judged by the frozen verdict.py; the second
judge's printout is made up in the form of tools/verify_g4.py."""
import importlib.util
import json
import re
import sys
from math import radians
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(REPO / "tests"), str(REPO)]
import test_g4_verdict as T  # noqa: E402

spec = importlib.util.spec_from_file_location("report_numbers", HERE / "report_numbers.py")
N = importlib.util.module_from_spec(spec)
spec.loader.exec_module(N)
TEXT = (HERE / "RESULT_REPORT_TEMPLATES.md").read_text(encoding="utf-8")
V, H = T.V, T.H


# ---- made-up runs
def full_plan(p: Path, far: bool):
    """Steps and carry paths for a made-up plan, which holds only operations: every b_receive changes the pads once, the first carry goes to 120 degrees."""
    d, axis, steps = json.loads(p.read_text()), "y", []
    for o in d["ops"]:
        if o["op"] == "turn":
            steps.append({"kind": "turn", "edge": ["turn", 0, "g", 2 if o["move"].endswith("2") else 3 if o["move"].endswith("'") else 1], "face_dir": "+x"})
            axis = "y"
        elif o["op"] == "carry":
            steps.append({"kind": "reorient", "edge": []})
            o["plan"] = {**(o.get("plan") or {}), "chosen": {"waypoints": [[0, radians(50)] + [0] * 5, [0, radians(120 if far else 90)] + [0] * 5]}}
            far = False
        else:
            axis = {"y": "z", "z": "y"}[axis] if o["op"] == "b_receive" else axis
            steps.append({"kind": "handoff", "edge": ["handoff", "A" if o["op"] == "b_receive" else "B", 0, 0, f"n+x:y+{axis}"]})
    p.write_text(json.dumps({**d, "steps": steps}))


class Made:
    def __init__(self, tmp, monkeypatch, n=3, **kw):
        doc = T._doc

        def with_steps(root, **k):
            raw = doc(root, **k)
            for i, t in enumerate(raw["trials"]):
                full_plan(root / t["plan"], far=i == 0)
            return raw
        monkeypatch.setattr(T, "_doc", with_steps)
        self.root, self.raw, self.out = T._run(tmp, n=n, mode="scored", **kw)
        self.trials, self.tmp = tmp / "scored_trials.json", tmp
        self.trials.write_text(json.dumps(self.raw))
        rules = {"n_clean": n} if "exps" not in kw else {"blocks": {"G4-1": None, "G4-6": "TF5"}, "n_clean": 1, "seed_sub_blocks": {"G4-1": [1, 99], "G4-6": [1, 99]}, "n_fault_per_tf": 1}
        self.kw = {**T._kw(self.root, self.raw, mode="scored", list_rules=T._rules(**rules)), "registered": None, "trials_file": self.trials}

    def judge(self, name="VERDICT_1", **more):
        v = V.verdict(self.out, **{**self.kw, **more})
        self.v, folder = v, self.out.parent / "verdict_runs"
        folder.mkdir(exist_ok=True)
        self.verdict = folder / f"{name}.json"
        self.verdict.write_text(json.dumps(v, default=list))
        return v

    def second(self, word=None, code=0, other=()):
        """The made-up printout: as the first judge, but for the tours in `other`."""
        tours = {k.split("/")[1]: x["pass"] is not (k.split("/")[1] in other) for k, x in (self.v.get("records") or {}).items()}
        word = word or self.v["status_by_the_records"]
        self.printed = self.tmp / "second.txt"
        man = json.loads((self.out / "MANIFEST.json").read_bytes())
        self.printed.write_text(f"mode: scored (manifest commit {man['commit']}); {len(man['trials'])} registered trials, {len(tours)} records, {self.v['n_starts']} start(s)\n" + "".join(f"  {t} c1       clean {'PASS' if p else 'FAIL; first 5.2 core-slip'}\n" for t, p in tours.items()) + f"re-judged status: {word}; passes {sum(tours.values())}/{len(tours)}\n"
                                + f"comparison with crit.json (criteria.py, separate process): {len(tours) - len(other)} of {len(tours)} tours agree (pass, reason)\n"
                                + "".join(f"  DISAGREE {t}: pass\n" for t in other) + f"exit {1 if other else code}\n")

    def ask(self, capsys, *more):
        code = N.main(["--results", str(self.out), "--trials", str(self.trials), "--verdict", str(self.verdict), "--second", str(self.printed), "--plan-root", str(self.root), *more])
        text = capsys.readouterr().out
        assert "SCORED RUN" not in text.replace("NOT THE SCORED RUN", "")                    # never, for made-up data
        return code, text, {m[1]: m[2] for m in re.finditer(r"^\{\{(\w+)\}\} = (.*?)   \[", text, re.M)}


def slip(rec, trial):
    if trial["seed"] == 2:
        rec["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2


def good(tmp_path, monkeypatch, **kw):
    m = Made(tmp_path, monkeypatch, **kw)
    T._rerun(m.out)
    return m


# ---- one test for every outcome
def test_A_passed(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    assert m.judge()["status"] == "PASS"
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and "TEMPLATE: A (passed)" in text and text.count("MADE-UP OR COPIED DATA, NOT THE SCORED RUN") == 2
    assert (x["CLEAN_GOOD"], x["JUDGES_AGREE"], x["FAILED_TOURS"], x["EXCEPTIONS"], x["LOST_TOURS"]) == ("3 of 3", "3 of 3", "none", "none", "none")
    assert x["REPEATS"] == "G4-1/tour_s1: identical" and x["STARTS"] == "1 of at most 6" and x["CLEAN_RATE_UPPER"] == "63.2 %"
    assert x["J2_PLANNED"].startswith("1 of ") and x["J2_PLANNED"].endswith("in 1 tours; largest angle 120.0 degrees")
    assert json.loads((m.ask(capsys, "--json"))[1])["template"] == "A"


def test_B_a_tour_failed(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(slip))
    T._rerun(m.out, executor=T.make_exec(slip))
    assert m.judge()["status"] == "NOT PASSED"
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and "TEMPLATE: B" in text and x["CLEAN_GOOD"] == "2 of 3" and "G4-1/tour_s2 (clean): first 5.2 core-slip" in x["FAILED_TOURS"] and x["SLIP_MAX"] == "1.200 mm"


def heard(word, code, differs):
    """What the verdict got when it asked the second judge itself (made up)."""
    return {"second": lambda *a: {"word": word, "exit": code, "differs": differs, "said": "made up", "sha256": {}}}


def test_C_the_judges_differ_gives_no_common_number(tmp_path, monkeypatch, capsys):
    """Until 2027-01-01 also with a difference that only the saved printout knows; that is a contradiction now (M8, test_review_cases.py)."""
    m = good(tmp_path, monkeypatch)
    m.judge(**heard("NOT PASSED", 1, True))
    assert m.v["status"] == "NOT PASSED"
    m.second("NOT PASSED", other=["tour_s2"])
    code, text, x = m.ask(capsys)
    assert code == 3 and "REFUSED (exit 3)" in text and "TEMPLATE: C" in text and "tour_s2" in x["JUDGES_DIFFER"]
    assert x["FIRST_PASSES"].startswith("3: ") and x["SECOND_PASSES"].startswith("2: ") and not {"CLEAN_GOOD", "FAULT_GOOD", "TWIST_MAX", "CLEAN_RATE_UPPER", "FAILED_TOURS", "JUDGES_AGREE"} & set(x) and x["STARTS"] == "1 of at most 6" and x["REPEATS"] == "G4-1/tour_s1: identical"


def test_D_a_repeat_that_is_not_identical(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch)
    T._rerun(m.out, executor=T._differs(T.make_exec()))
    v = m.judge()
    assert v["status"] == "INVALID" and v["final"]
    m.second("PASS")
    code, text, x = m.ask(capsys)
    assert code == 0 and "TEMPLATE: D (invalid)" in text and x["REPEATS"] == "G4-1/tour_s1: NOT IDENTICAL" and "not bitwise identical" in x["PROBLEMS"]


@pytest.mark.parametrize("failed", [False, True])
def test_E2_stopped_with_tours_missing(tmp_path, monkeypatch, capsys, failed):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec((lambda r, t: slip(r, {"seed": t["seed"] + 1})) if failed else None, interrupt_seed=3))
    T._rerun(m.out, executor=T.make_exec((lambda r, t: slip(r, {"seed": t["seed"] + 1})) if failed else None))
    says = "NOT PASSED" if failed else "INCOMPLETE"                                         # what tools/verify_g4.py says: nobody tells it of the stop
    v = m.judge(run_stopped="abandoned", second=lambda *a: {"word": says, "exit": 0, "differs": False, "said": "made up", "sha256": {}})
    assert v["status"] == "NOT PASSED" and v["final"], v["unresolved_inputs"]
    m.second(says)
    code, text, x = m.ask(capsys)
    assert code == 0 and "TEMPLATE: E2" in text and x["MISSING_TOURS"] == "G4-1/tour_s3" and x["RUN_STOPPED"] == "abandoned" and x["CLEAN_RATE_UPPER"] == "not given, tours are missing"


def test_E1_our_own_program_crashed(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    T._log(m.out, 1, "start1 exit 139")
    v = m.judge()
    assert v["status"] == "NOT PASSED" and v["status_by_the_records"] == "PASS"
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and "TEMPLATE: E1" in text and "segmentation fault" in x["ENDED_BY"] and "inside" in x["INTERRUPTIONS"] and x["CLEAN_GOOD"] == "3 of 3"


def test_E1_keeps_its_letter_when_the_judges_differ_too(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    T._log(m.out, 1, "start1 exit 139")
    m.judge(**heard("NOT PASSED", 1, True))
    m.second("NOT PASSED", other=["tour_s2"])
    code, text, _ = m.ask(capsys)
    assert code == 3 and "TEMPLATE: E1" in text and "with the judges' block of template C" in text


def test_N_no_result_yet_is_never_called_one(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch)                                                          # the two repeats have not been made
    assert m.judge()["status"] == "INCOMPLETE"
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and "TEMPLATE: N (no result yet)" in text and "no identical selfcheck result" in x["STILL_OPEN"] and x["VERDICT_FINAL"] == "no"


def test_a_tour_lost_from_outside_is_named_with_its_repeat(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch, executor=T.make_exec(interrupt_seed=2))
    doc = T.R.load_trials(m.raw, plan_root=m.root)
    arts = {"model.xml": T.R._sha((m.root / "model.xml").read_bytes()), **doc["plan_hashes"]}
    T.R.execute(m.out, doc, "abc", T.ENV, "abc", executor=T.make_exec(), arts=arts, check_git=False, log=lambda s: None, in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])
    T._log(m.out, 2, "start2 exit 0")
    T._cause(m.out, "start 1: not shown | the window was closed")
    T._rerun(m.out)
    T._rerun(m.out, key="G4-1/tour_s2")
    assert m.judge()["status"] == "PASS"
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and x["LOST_TOURS"] == "G4-1/tour_s2 (start1.log), repeated identically: yes" and x["STARTS"] == "2 of at most 6"
    assert "not shown" in x["INTERRUPTIONS"] and x["EXCEPTIONS"] == "interruption without a shown cause (one is allowed): 1"


@pytest.mark.parametrize("touching", [False, True])
def test_tf5_says_who_stopped_it_when_and_whether_the_exception_was_used(tmp_path, monkeypatch, capsys, touching):
    made, base = H.clean_record, T.make_exec()

    class Exec(base):
        @classmethod
        def run_tour(cls, trial, scored_seeds):
            rec, arr = base.run_tour(trial, scored_seeds)
            if trial["fault"] == "TF5":
                whole = json.loads(json.dumps(rec))
                monkeypatch.setattr(H, "clean_record", lambda *a, **k: json.loads(json.dumps(whole)))
                rec = H.tf5_record()
                monkeypatch.setattr(H, "clean_record", made)
                for x in (*rec["A7d_log"], *rec["handoff_logs"]["3"]["A7d"]):
                    x.update({"mode": "watch", "min_mean_N": 0.0} if x["result"] == "drop" else {})
                tr = H.tf5_trace(t_last=99 if touching else 40.3)
                arr["trace"] = {"tr": tr, "phases": arr["trace"]["phases"]}
            return rec, arr
    monkeypatch.setattr(V.SL, "list_problems", lambda *a: [])                                # the made-up fault stands at the second receive, not at the first as the rule of the list asks
    m = Made(tmp_path, monkeypatch, n=2, executor=Exec, exps=["G4-1", "G4-6"], faults=[(None, None), ("TF5", 4)])
    T._rerun(m.out, executor=Exec)
    m.judge()
    m.second()
    code, text, x = m.ask(capsys)
    assert code == 0 and m.v["status"] == "PASS", (m.v.get("problems"), m.v.get("failed"), m.v["unresolved_inputs"])
    assert x["FAULT_GOOD"].endswith("of 1") and x["FAULT_GOOD_EACH"].startswith("TF5 ") and x["STOPS_FAULT"] == "G4-6/tour_s2 TF5: A7d: drop suspected (the watch)"
    assert x["TF5_TIMES"].startswith("G4-6/tour_s2: PASS, " + ("- s" if touching else "-0.150 s")) and "0.200 s after the cube first lost its support" in x["TF5_TIMES"]
    assert ("P-295" in x["EXCEPTIONS"]) is touching


def d3(tmp_path, whole, tour="PASSED"):
    per = {str(28135 + 2 * i): {"fault": f"TF{i + 1}", "tour": tour if i == 3 else "PASSED", "reaction": "AS EXPECTED", "failing": ["5.2 core-rot"] if i == 3 and tour == "FAILED" else []} for i in range(5)}
    p = tmp_path / "d3.json"
    p.write_text(json.dumps({"whole": whole, "also": {}, "files_do_not_hold_together": [], "per_tour": per, "judges": "AGREE"}))
    return p


def test_F_the_planned_fault_tours_alone(tmp_path, capsys):
    assert N.main(["--d3", str(d3(tmp_path, "NOT ALL PASSED", "FAILED"))]) == 0
    text = capsys.readouterr().out
    assert "TEMPLATE: F" in text and "UNSCORED" in text and "{{D3_PASSED}} = 4 of 5" in text and "28141 TF4: tour FAILED, reaction AS EXPECTED, failing ['5.2 core-rot']" in text
    assert N.main(["--d3", str(d3(tmp_path, "ALL FIVE PASSED"))]) == 0 and "TEMPLATE: none, all five passed" in capsys.readouterr().out


# ---- refusals
def test_every_missing_source_is_refused(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    first = json.loads(m.trials.read_bytes())["trials"][0]
    for p in (m.trials, m.verdict, m.printed, m.out / "MANIFEST.json", m.out / "STARTS.txt", m.out / "LEDGER.txt", m.root / first["plan"]):
        keep = p.read_bytes()
        p.unlink()
        code, text, x = m.ask(capsys)
        assert code == 2 and text.startswith("REFUSED (exit 2): source missing") and x == {}, p
        p.write_bytes(keep)
    assert N.main([]) == N.main(["--d3", str(tmp_path / "no.json")]) == 2
    capsys.readouterr()
    assert m.ask(capsys, "--d3", str(tmp_path / "no.json"))[0] == 2
    m.printed.write_text(m.printed.read_text().replace("comparison with", "no comparison"))
    assert m.ask(capsys)[0] == 2                                                             # the second judge ran without --compare


def test_sources_that_contradict_each_other_are_refused(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    rec = m.out / "G4-1/tour_s2.json"
    for p, old, new in ((rec, b'"', b' "'), (m.out / "MANIFEST.json", b"{", b"{ "), (m.printed, b"exit 0", b"exit 1"), (m.out / "STARTS.txt", b"{", b'{"a": 1}\n{')):
        keep = p.read_bytes()
        p.write_bytes(keep.replace(old, new, 1))
        code, text, x = m.ask(capsys)
        assert code == 4 and x == {}, (p, text)
        p.write_bytes(keep)
    keep = m.verdict.read_bytes()
    m.verdict.write_text(json.dumps({**json.loads(keep), "status": "RERUN_REQUIRED", "records": None}))
    code, text, _ = m.ask(capsys)
    assert code == 4 and "has to be run again" in text
    m.verdict.write_bytes(keep)
    lower = json.loads(m.verdict.read_bytes())
    lower["per_turn_max (G4-1)"]["core_rot_deg"] += 0.1
    m.verdict.write_text(json.dumps(lower))
    assert m.ask(capsys)[0] == 4                                                             # the largest twist is worked out twice


def test_only_the_first_final_verdict_may_be_reported(tmp_path, monkeypatch, capsys):
    m = Made(tmp_path, monkeypatch)
    m.judge("VERDICT_1")                                                                     # not final: repeats missing
    T._rerun(m.out)
    m.judge("VERDICT_2")
    m.second()
    code, _, x = m.ask(capsys)
    assert code == 0 and x["VERDICT_FILES"] == "VERDICT_1.json: INCOMPLETE, not final (open inputs: 1); VERDICT_2.json: PASS, final (open inputs: 0)"
    m.judge("VERDICT_3")
    assert m.ask(capsys)[0] == 4                                                             # a later one
    other = {**m.v, "status": "NOT PASSED", "run_stopped": "abandoned"}
    m.verdict.write_text(json.dumps(other, default=list))
    code, text, x = m.ask(capsys)                                                            # two final words: reported as INVALID, to be reviewed (section 5.6; S9)
    assert code == 0 and "TEMPLATE: D (invalid)" in text and "VERDICT_2.json: PASS" in x["PROBLEMS"] and "VERDICT_3.json: NOT PASSED (run stated as abandoned" in x["PROBLEMS"] and x["VERDICT"] == "INVALID, to be reviewed"


def test_the_program_writes_nothing(tmp_path, monkeypatch, capsys):
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    before = T._snapshot(tmp_path)
    assert m.ask(capsys)[0] == 0 and T._snapshot(tmp_path) == before


def test_a_scored_run_needs_the_planned_fault_tours(tmp_path, monkeypatch, capsys):
    """The label is forced here to reach that branch; the data are made up."""
    m = good(tmp_path, monkeypatch)
    m.judge()
    m.second()
    monkeypatch.setattr(N, "REGISTERED", m.trials)
    ask = lambda *more: N.main(["--results", str(m.out), "--trials", str(m.trials), "--verdict", str(m.verdict), "--second", str(m.printed), "--plan-root", str(m.root), *more])  # noqa: E731
    assert ask() == 2 and ask("--d3", str(d3(tmp_path, "NOT ALL PASSED", "FAILED"))) == 4 and ask("--d3", str(d3(tmp_path, "ALL FIVE PASSED"))) == 0
    capsys.readouterr()


# ---- practice round 4: the numbers that stand in P-287 and in section 12 of the registration
def test_practice_round_4_gives_the_numbers_of_record(tmp_path, capsys):
    at = REPO / "experiments/E9_scored_g4/pilot_r4"
    out, trials = at / "run/results", at / "trials.json"
    v = V.verdict(out, mode="smoke", trials_file=trials, check_artifacts=False, check_code=False)
    (tmp_path / "v.json").write_text(json.dumps(v, default=list))
    printed = REPO / "experiments/D36_pilot_report/results/pr4_pilot_final_rejudge.txt"      # what the second judge printed on 2026-12-29
    assert N.main(["--results", str(out), "--trials", str(trials), "--verdict", str(tmp_path / "v.json"), "--second", str(printed)]) == 0
    text = capsys.readouterr().out
    assert text.splitlines()[0] == text.splitlines()[-1] == "DATA: PRACTICE ROUND, NOT A SCORED RESULT" and "TEMPLATE: none" in text
    for line in ("CLEAN_GOOD}} = 10 of 10 ", "TWIST_MAX}} = 1.776 degrees (PR4/s28181 t18 L2)", "AIMED_HALF_TURNS}} = 27, above 2.0 degrees: 0, mean square 0.73", "HANDOFF_MAX}} = 0.239 mm and 0.731 degrees in 166",
                 "RELEASES}} = 83, looked at more than once: 2", "J2_FLOWN}} = 2 of 47 carries, in 2 tours; largest angle 120.0", "WRIST_FLOWN}} = 34 of 60 turns, 22 back by 180 degrees, 7 back by 270 degrees, 5 back by 360 degrees; largest commanded peak 565"):
        assert line in text, line


def test_the_30_scored_plans_give_the_planned_numbers_of_the_registration():
    """Plans only; no scored tour has flown. Section 12, item 22: 6 of 153 carries in 5 of 30 tours."""
    man, got = json.loads(N.REGISTERED.read_bytes()), []
    N.maker_limits(man, {}, REPO, lambda *x: got.append(x[:2]))
    assert dict(got)["J2_PLANNED"] == "6 of 153 carries, in 5 tours; largest angle 120.0 degrees" and dict(got)["WRIST_FLOWN"].startswith("0 of 0 turns")


# ---- the page
SECTIONS = {m[1]: m[2] for m in re.finditer(r"^## (A|AW|B|C|D|E1|E2|N|F)\. .*?\n(.*?)(?=^## |\Z)", TEXT, re.M | re.S)}
COMMON = re.search(r"^## The fixed block\n(.*?)(?=^## )", TEXT, re.M | re.S)[1]


def test_every_outcome_has_a_report_with_the_fixed_block():
    assert set(SECTIONS) == set(N.NAMES)
    assert all("**[FIXED BLOCK]**" in s for s in SECTIONS.values())


def test_every_placeholder_of_the_page_is_printed_by_the_program():
    printed = set(re.findall(r'add\("(\w+)"', (HERE / "report_numbers.py").read_text(encoding="utf-8"))) | set(re.findall(r'\("(D3_\w+)"', (HERE / "report_numbers.py").read_text(encoding="utf-8")))
    by_hand = set(re.findall(r"^\| `(\w+)` \| by hand", TEXT, re.M))
    used = set(re.findall(r"\{\{(\w+)\}\}", TEXT + (HERE / "SIGNOFF_ROW_R4.md").read_text(encoding="utf-8"))) - {"NAME"}
    assert used and used <= printed | by_hand, used - printed - by_hand
    assert not printed & by_hand


@pytest.mark.parametrize("words", ["Simulation only", "120 degrees", "116", "565 degrees per second", "180 degrees per second", "2026-12-24", "before aiming was decided", "cannot be shown", "the drop check alone did not see the drop", "887114", "2.12 degrees",
                                   "mean square", "21 % smaller", "{{REPLACED}}", "{{LOST_TOURS}}", "{{REPEATS}}", "{{EXCEPTIONS}}", "{{J2_FLOWN}}", "{{WRIST_FLOWN}}"])
def test_the_fixed_block_holds_every_mandatory_statement(words):
    assert words in COMMON


def test_nobody_writes_what_the_registration_forbids():
    body = COMMON + "".join(SECTIONS.values())
    for bad in ("no false alarm ever happened", "the robot measures", "the cube lies straighter", "aiming was shown to prevent failures", "the drop check was shown to work in the practice round", "38 to 58"):
        assert bad not in body
    reg = (REPO / "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md").read_text(encoding="utf-8")
    passed, scope = re.search(r'Pass sentence, approved word for word \(P-282\):\*\* "(.*?)"\n', reg)[1], re.search(r'title and summary of the report\): "(.*?)" \(approved', reg)[1]
    assert passed in SECTIONS["A"] and scope in SECTIONS["A"]
    assert not any(passed in s for k, s in SECTIONS.items() if k != "A")


def test_the_sign_off_row_carries_the_approved_scope():
    page = (HERE / "SIGNOFF_ROW_R4.md").read_text(encoding="utf-8")
    (row,) = re.findall(r"^\| P-NNN \| \*\*G4 signed off;.*\|$", page, re.M)
    reg = (REPO / "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md").read_text(encoding="utf-8")
    assert re.search(r'title and summary of the report\): "(.*?)" \(approved', reg)[1] in row and "FULL-40-CHARACTER-COMMIT" in row
