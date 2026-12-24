"""Independent review, last check of 6994b207..56eba662: the reviewer's attack tests on the author's walk through the whole path. MuJoCo blocked, made-up
executor, no process is crashed or killed. ``open_``: strict expected failure, the behaviour asked for; FACT: what the code does today.
See ../D49_g6_offline/REVIEW_PLANNED_CODE_2026-12-24.md, last addendum."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402

import pytest  # noqa: E402

import d53_common as C  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_go_rule as RULE  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_rerun as RR  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
import test_d53_whole_path as W  # noqa: E402
from test_d49_planned_code import six  # noqa: E402,F401
from test_d53_whole_path import op  # noqa: E402,F401


def open_(what):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"REVIEW_PLANNED_CODE_2026-12-24, last addendum, {what}")


def was(what):
    """Added by the author with the repairs of L1 and L4: a FACT recorded above that is no longer so. The test itself is unchanged."""
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"no longer so: {what}")


def before_s(op):
    """Preparation, go and the two lists; nothing is frozen yet."""
    for i, s in enumerate(W.PREP):
        f = op.list(f"prep{i}", (s,), "smoke")
        op.announce(f)
        assert op.start("smoke", f, f"prep{i}_run") == 0
    assert GO.main(["--trials", str(op.tmp / "prep0.json"), str(op.tmp / "prep1.json"), "--base", str(op.d)]) == 0
    op.push()
    sha = [x for x in GI.read_registry(op.reg) if x.get("kind") == GO.KIND][0]["result_sha256"]
    s = op.list("S", W.S_LIST, "scored", block="B1", config={"go_result_sha256": sha})
    r = op.list("R", W.R_LIST, "scored", block="B1", stage_s_registered_list_sha256=GI.registered_list_sha256(json.loads(s.read_text())),
                config={"go_result_sha256": sha})
    return s, r


# ---- 1. the freeze ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("pinned", ["none", "the other list"])
def test_L1_a_registered_list_that_the_freeze_does_not_pin_is_refused_at_its_start(op, monkeypatch, pinned):
    s, r = before_s(op)
    W.freeze(monkeypatch, *([] if pinned == "none" else [r]))
    op.announce(s)
    assert op.start("scored", s, "S_run") == X.EXIT_REFUSED


def test_L1_a_freeze_without_the_resume_switch_is_refused_at_the_start(op, monkeypatch):
    s, r = before_s(op)
    W.freeze(monkeypatch, s, r)
    monkeypatch.setattr(X, "RESUME_ENABLED", False)
    op.announce(s)
    assert op.start("scored", s, "S_run") == X.EXIT_REFUSED


@was("the unpinned list is refused at its start (L1)")
def test_FACT_the_unpinned_start_costs_the_list_but_gives_no_result(op, monkeypatch):
    s, r = before_s(op)
    W.freeze(monkeypatch)
    op.announce(s)
    assert op.start("scored", s, "S_run") == 0 and op.rerun(s, "S_run", "S_again") == 0
    assert op.verdict(s, "S_run", "S_again", "--write", str(op.tmp / "v.json")) == 4
    v = json.loads((op.tmp / "v.json").read_text())["verdict"]
    assert v["combined_status"] == "INVALID" and "not a pinned registered list" in json.dumps(v["primary"], default=str)
    W.freeze(monkeypatch, s, r)
    assert op.start("scored", s, "S_new") == X.EXIT_REFUSED                  # and the list cannot be started a second time


def test_FACT_no_registered_start_before_the_freeze_the_go_or_the_announcement(op, monkeypatch, capsys):
    s, r = before_s(op)
    doc = json.loads(s.read_text())
    doc["config"].pop("go_result_sha256")
    bad = op.tmp / "no_go.json"
    bad.write_text(json.dumps(doc))
    W.freeze(monkeypatch, s, r, bad)
    op.announce(bad)
    capsys.readouterr()
    assert op.start("scored", bad, "x") == X.EXIT_REFUSED and "names no result" in capsys.readouterr().err
    assert op.start("scored", s, "S_run") == X.EXIT_REFUSED and "announce" in capsys.readouterr().err
    op.announce(s)
    monkeypatch.setattr(X, "G6_FROZEN", False)
    capsys.readouterr()
    assert op.start("scored", s, "S_run") == X.EXIT_REFUSED and "G6_FROZEN" in capsys.readouterr().err
    monkeypatch.setattr(X, "G6_FROZEN", True)
    now = GO.code_now()
    monkeypatch.setattr(GO, "code_now", lambda: {**now, next(iter(now)): "0" * 64})
    assert op.start("scored", s, "S_run") == X.EXIT_REFUSED and "code has changed" in capsys.readouterr().err
    assert not (op.tmp / "S_run").exists()


# ---- 2. the pinned re-run -----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("what", ["other solve", "other setting", "other list", "smoke copy"])
def test_FACT_a_rerun_cannot_borrow_the_pin(op, monkeypatch, what):
    s, r = before_s(op)
    W.freeze(monkeypatch, s, r)
    op.announce(s)
    assert op.start("scored", s, "S_run") == 0 and op.rerun(s, "S_run", "S_again") == 0
    kw = dict(attempt_registry=op.reg, code=T.CODE, git=lambda *a: "")
    good = json.loads(s.read_text())
    assert RR.compare_runs(op.tmp / "S_run", op.tmp / "S_again", good, op.d, **kw)["status"] == "REPRODUCED"
    man = op.tmp / "S_again" / X.R4.MANIFEST
    if what in ("other solve", "other setting"):                 # the folder of the re-run was made with something else
        m = json.loads(man.read_text())
        if what == "other solve":
            m["trials"][0]["seed"] = 1
        else:
            m["config"]["retry_max_tour"] = 9
        man.chmod(0o644)
        man.write_text(json.dumps(m))
    elif what == "other list":
        good["config"]["compute_cap_h"] = 9999.0
    else:
        good["mode"] = "smoke"
    assert RR.compare_runs(op.tmp / "S_run", op.tmp / "S_again", good, op.d, **kw)["status"] == "NOT_REPRODUCED"


# ---- 3. the verdict handed on ----------------------------------------------------------------------------------------------------
def test_a_verdict_written_before_the_rerun_does_not_open_stage_r_and_the_one_after_it_does(op, monkeypatch, capsys):
    import g6_combined as GC
    s, r = before_s(op)
    W.freeze(monkeypatch, s, r)
    op.announce(s)
    assert op.start("scored", s, "S_run") == 0
    GC.main(["--out", str(op.tmp / "S_run"), "--trials", str(s), "--base", str(op.d), "--attempt-registry", str(op.reg), "--write", str(op.tmp / "early.json")])
    op.push()
    op.announce(r)
    capsys.readouterr()
    assert op.start("scored", r, "R_run", "--stage-s-verdict", str(op.tmp / "early.json")) == X.EXIT_REFUSED
    assert "not final" in capsys.readouterr().err
    assert op.rerun(s, "S_run", "S_again") == 0 and op.verdict(s, "S_run", "S_again", "--write", str(op.tmp / "late.json")) == 0
    assert op.start("scored", r, "R_run", "--stage-s-verdict", str(op.tmp / "early.json")) == X.EXIT_REFUSED
    assert op.start("scored", r, "R_run", "--stage-s-verdict", str(op.tmp / "late.json")) == 0


def test_a_later_copy_of_the_verdict_does_not_spoil_the_rerun_of_stage_r(op, monkeypatch):
    s, r = W.to_stage_s(op, monkeypatch)
    op.announce(r)
    assert op.start("scored", r, "R_run", "--stage-s-verdict", str(op.tmp / "S_verdict.json")) == 0
    assert op.verdict(s, "S_run", "S_again", "--write", str(op.tmp / "S2.json")) == 0
    assert op.rerun(r, "R_run", "R_again", "--stage-s-verdict", str(op.tmp / "S2.json")) == 0
    assert op.verdict(r, "R_run", "R_again") == 0


def test_a_changed_log_line_is_found(op, monkeypatch, capsys):
    s, r = W.to_stage_s(op, monkeypatch)
    op.announce(r)
    raw = op.reg.read_bytes()
    assert raw.count(b'"combined_status":"REPORTED"') + raw.count(b'"combined_status": "REPORTED"') == 1
    op.reg.write_bytes(raw.replace(b'REPORTED', b'REPORTEX'))
    op.push()
    capsys.readouterr()
    assert op.start("scored", r, "R_run", "--stage-s-verdict", str(op.tmp / "S_verdict.json")) == X.EXIT_REFUSED
    print(capsys.readouterr().err[:300])


def test_FACT_a_hand_made_verdict_with_a_hand_made_log_line_is_accepted(op, monkeypatch):
    """The chain shows that and when it was written; nothing compares its counts with the folder of stage S."""
    s, r = W.to_stage_s(op, monkeypatch)
    op.announce(r)
    d = json.loads((op.tmp / "S_verdict.json").read_text())
    d["verdict"]["primary"]["aggregate"]["per_stage"][X.STAGE_S]["k_success"] = 2
    f = op.tmp / "forged.json"
    f.write_text(json.dumps(d))
    GI._append_registry(op.reg, {"seq": len(GI.read_registry(op.reg)) + 1, "kind": X.COMBINED_KIND, "list_sha256": d["registered_list_sha256"],
                                 "file": f.name, "file_sha256": GO._sha(f.read_bytes())})
    op.push()
    assert op.start("scored", r, "R_run", "--stage-s-verdict", str(f)) == 0


# ---- 4. the second re-run -----------------------------------------------------------------------------------------------------------
def spoilt(op, monkeypatch):
    """Stage S and a first re-run that a stray file has spoilt."""
    s, r = before_s(op)
    W.freeze(monkeypatch, s, r)
    op.announce(s)
    assert op.start("scored", s, "S_run") == 0 and op.rerun(s, "S_run", "S_again") == 0
    (op.tmp / "S_again" / "notes.txt").write_text("stray")
    return s, lambda out="S_third", cause="stray_or_partial_file": op.rerun(s, "S_run", out, "--first-rerun-out", str(op.tmp / "S_again"), "--cause", cause,
                                                                            cmd="reattempt")


def tries(op):
    return [x for x in GI.read_registry(op.reg) if x.get("kind") == GI.REATTEMPT_KIND]


def test_FACT_a_refused_second_rerun_runs_nothing_and_a_wrong_cause_or_a_real_difference_is_refused(op, monkeypatch):
    s, second = spoilt(op, monkeypatch)
    op.case.ran.clear()
    assert second(cause="wrong_launch_argument") == X.EXIT_REFUSED
    op.push()
    assert op.case.ran == [] and tries(op) == [] and not (op.tmp / "S_third").exists()
    rec = next((op.tmp / "S_again").rglob("g6f_*.json"))                 # a real difference: never repaired by a second try
    rec.chmod(0o644)
    rec.write_text(json.dumps({**json.loads(rec.read_text()), "safe_stop": {"op": 1}}))
    assert second() == X.EXIT_REFUSED and tries(op) == [] and op.case.ran == []


def interrupted_second(op, monkeypatch):
    s, second = spoilt(op, monkeypatch)
    op.case.ran.clear()
    tid = json.loads((op.tmp / "S_again" / X.R4.MANIFEST).read_text())["trials"][0]["tid"]
    op.case.boom = {tid: [op.case.outside()]}
    if second() != X.EXIT_INTERRUPTED or len(tries(op)) != 1:
        raise RuntimeError("the case was not set up")
    op.case.signal = None
    op.case.machine()
    op.push()
    return s, second


@open_("L2: the program says 'Resume with the same command', and that command is refused")
def test_L2_a_second_rerun_interrupted_from_outside_is_continued_by_the_same_command(op, monkeypatch, capsys):
    _s, second = interrupted_second(op, monkeypatch)
    assert second() == 0, capsys.readouterr().err


def test_FACT_the_command_of_an_ordinary_rerun_continues_it_and_the_verdict_accepts_it(op, monkeypatch):
    s, _second = interrupted_second(op, monkeypatch)
    assert op.rerun(s, "S_run", "S_third") == 0 and len(tries(op)) == 1
    assert op.verdict(s, "S_run", "S_third", "--write", str(op.tmp / "v.json")) == 0
    v = json.loads((op.tmp / "v.json").read_text())["verdict"]
    assert v["final"] and v["rerun_status"] == "REPRODUCED" and v["rerun_reattempt"]["allowed"]


def test_FACT_an_ordinary_rerun_interrupted_from_outside_can_be_continued(op, monkeypatch):
    s, r = before_s(op)
    W.freeze(monkeypatch, s, r)
    op.announce(s)
    assert op.start("scored", s, "S_run") == 0
    tid = RR.select_subset(json.loads(s.read_text()))["tids"][0]
    op.case.boom = {tid: [op.case.outside()]}
    assert op.rerun(s, "S_run", "S_again") == X.EXIT_INTERRUPTED
    op.case.signal = None
    op.case.machine()
    assert op.rerun(s, "S_run", "S_again") == 0 and op.verdict(s, "S_run", "S_again") == 0


# ---- 5. decision rows ---------------------------------------------------------------------------------------------------------------
def ask(row, *more, quote="52000"):
    return C.approval_problems([("log", "\n".join([row, *more]))], "P-950", must_mention=("G6",), must_quote=(quote,))[0]


@pytest.mark.parametrize("row", [
    "| P-950 | **G6: preparation seeds 52000** The runs do not start before the G4 sign-off. | **APPROVED (USER DECISION 2027-01-02)** |",
    pytest.param("| P-950 | **G6: preparation seeds 52000** (user: \"approved\"); P-949 is not changed. | **APPROVED 2027-01-02** |",
                 marks=was("the last cell must name the user's decision (L4, stricter)"))])
def test_FACT_honest_rows_pass(row):
    assert ask(row) == [] and ask(row, "| P-951 | about P-950 and seeds 52000 | **RECORDED 2027-01-03** |") == []


@pytest.mark.parametrize("row,word", [
    ("| P-950 | **G6: preparation seeds 52000** The stage opens later; G-32 stays open. | **APPROVED (USER DECISION 2027-01-02)** |", "open"),
    ("| P-950 | **G6: preparation seeds 52000** as proposed in the draft | **APPROVED (USER DECISION 2027-01-02)** |", "proposed"),
    ("| P-950 | **G6: preparation seeds 52000** | **RECORDED / APPROVED 2027-01-02** |", "last cell")])
def test_FACT_honest_rows_in_the_usual_words_that_are_refused_with_the_reason(row, word):
    assert any(word in p for p in ask(row))


@was("such rows are refused (L4)")
@pytest.mark.parametrize("last", ["APPROVED (USER STANDING APPROVAL, P-214)", "APPROVED 2027-01-02 (conditional)", "APPROVED IN PRINCIPLE 2027-01-02",
                                  "APPROVED unless PR3 fails", "APPROVED, then stopped by the user"])
def test_FACT_rows_that_still_pass(last):
    assert ask(f"| P-950 | **G6: preparation seeds 52000** | **{last}** |") == []


@was("a row without a status cell is refused (L4)")
def test_FACT_a_row_without_a_status_cell_needs_only_the_word_approved():
    """Eight rows of the log on main have no status cell; each passes this check today (none is a G6 approval)."""
    assert ask("| P-950 | **G6: preparation seeds 52000** a result; somebody approved recording it |") == []


def test_FACT_a_withdrawal_in_a_row_of_its_own_is_not_seen():
    """The log changes a decision by a new row; the new row has another number, and one number may stand there only once."""
    assert ask("| P-950 | **G6: preparation seeds 52000** | **APPROVED (USER DECISION 2027-01-02)** |",
               "| P-951 | **P-950 is withdrawn; nothing may start** | **APPROVED (USER DECISION 2027-01-03)** |") == []


# ---- 6. a person ends a solve -------------------------------------------------------------------------------------------------------
def test_FACT_ending_a_bad_preparation_solve_lowers_the_count_of_failures():
    """Three failed operations in one solve count three; the same solve ended by hand counts one, and a further solve adds good operations."""
    ok = {"record": True, "ops": 50, "failed_ops": 0, "solved": True, "not_outside": False}
    some = {**ok, "failed_ops": 1}
    bad = {**ok, "failed_ops": 5, "solved": False}
    ended = {**bad, "record": False, "ops": 0, "failed_ops": 0, "not_outside": True}
    a, b = RULE.decide([some] * 2 + [ok] * 4 + [bad]), RULE.decide([some] * 2 + [ok] * 4 + [ended, ok])
    assert (a["failures"], a["go"], b["failures"], b["go"], b["without_record"]) == (7, False, 3, True, 1)
