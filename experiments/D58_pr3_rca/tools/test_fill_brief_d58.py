"""Tests of the D58 pilot-aware fill_brief.py on SYNTHETIC inputs in tmp_path only (written after PR3 launched,
2026-12-22T17:16:02Z, and before any PR3 record was read; no PR3 record exists here, nothing under pilot_r2/ or
pilot_r3/ is opened, no simulation, no MuJoCo import).

(1) PR2 mode: D51's filler and this copy give byte-identical output on D51's synthetic scenarios and refuse the same
    inputs (the proof on the real PR2 inputs is recorded in the runbook's G-8 row: it reads the PR2 D36 report).
(2) PR3 mode: the PILOT_DONE guard comes before any input is opened; PASS / FAIL / INCOMPLETE briefs; refusals.
(2b) Review findings 5, 8, 10, 12 and rulings V1-V4, R1-R7 (added 2026-12-22 after PR3 launched and before any PR3
    record was read): the real report shape (section-a rows for registered trials without a record), the run-ended
    declaration, the readings' record folder, the ruled readings quoted beside the checker's.
(3) Task-1 evidence: the PR2 predictions T4, T5a, T5b, T6 restated as P3, P4, P6, P5 in check_pr3_readings.py carry
    the same thresholds and minimum counts; the readings checker is the pre-stated one (b5c5f14).
Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D58_pr3_rca/tools/test_fill_brief_d58.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
D51 = REPO / "experiments" / "D51_pr2_rca"
D58 = REPO / "experiments" / "D58_pr3_rca"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FB = load("fill_brief_d58", HERE / "fill_brief.py")
FA = load("fill_brief_d51", D51 / "fill_brief.py")
D51T = load("test_fill_brief_d51_helpers", D51 / "test_fill_brief.py")        # synthetic PR2 scenario builders
CT = load("test_check_pr3_readings_helpers", D58 / "test_check_pr3_readings.py")   # synthetic record builders
CR = CT.C                                                                      # check_pr3_readings.py
AR = load("apply_rulings_d58", D58 / "apply_rulings.py")
NOW = D51T.NOW
PR3_IDS = [f"s{s}" for s in range(28163, 28173)]


# ------------------------------------------------------------------------------------------ (1) PR2 identity
@pytest.fixture
def pr2(tmp_path):
    t10 = tmp_path / "t10"
    D51T.tables(t10)
    p14, p57 = D51T.predictions(tmp_path, str(t10))
    rep = tmp_path / "report.json"
    rep.write_text(json.dumps(D51T.scenario()))
    return {"tmp": tmp_path, "rep": rep, "p14": p14, "p57": p57, "t10": t10}


def both(e, *extra, report=None):
    """Run D51's and D58's filler on the same inputs; return (rc51, rc58, bytes51, bytes58)."""
    outs = []
    for i, mod in enumerate((FA, FB)):
        out = e["tmp"] / f"out{i}" / "FILLED.md"
        rc = mod.main([str(report or e["rep"]), "--predictions", str(e["p14"]), "--predictions-t5t7", str(e["p57"]),
                       "--out", str(out), "--now", NOW, *extra])
        outs.append((rc, out.read_bytes() if out.exists() else None))
    return outs[0][0], outs[1][0], outs[0][1], outs[1][1]


def mutated(e, fn):
    r = D51T.scenario()
    fn(r)
    p = e["tmp"] / "report_mut.json"
    p.write_text(json.dumps(r))
    return p


def _lower_bound(r):
    r["a_verdict_criteria"]["per_trial"][6]["failures"].append("[5.3 contacts] phase C2_carry#2: robot_stand = 1")


def _flip(r):
    r["a_verdict_criteria"]["per_trial"][1]["pass_"] = False
    r["h_round2"]["tours"][1]["pass"] = False
    r["h_round2"]["counting"]["all"].update(n_pass=5, n_fail=5)


@pytest.mark.parametrize("fn", [None, _lower_bound, _flip])
def test_pr2_output_byte_identical_to_d51(pr2, fn):
    rc51, rc58, b51, b58 = both(pr2, report=mutated(pr2, fn) if fn else None)
    assert rc51 == rc58 == 0 and b51 is not None and b51 == b58


def test_pr2_identical_with_replays_and_notes(pr2):
    rd = pr2["tmp"] / "replays"
    (rd / "Q1").mkdir(parents=True)
    (rd / "Q1" / "d51_checks.json").write_text(json.dumps({"V1": {"ok": True}, "V2": {"ok": False},
                                                           "turn": {"P1b": "mixed", "P1b_layer_minus1_dyaw": 0.4,
                                                                    "P1b_core_dz": 1.6}}))
    d = json.loads(pr2["p57"].read_text())
    d["T7"]["outcome_note"] = "NOT_TESTED on scorable turns; 1 unscored new turn(s)"
    d["unscored_new_turns"] = [{"trial": "s28159", "tag": "t9", "core_rot_deg": 2.6}]
    pr2["p57"].write_text(json.dumps(d))
    rc51, rc58, b51, b58 = both(pr2, "--replay-dir", str(rd))
    assert rc51 == rc58 == 0 and b51 == b58
    assert "same as the file in this worktree" in b58.decode("utf-8")    # D58 hashes D51's T5-T7 checker


@pytest.mark.parametrize("fn", [
    lambda r: r["status"]["run_state"].update(state="INCOMPLETE"),
    lambda r: r["pilot"].update(seeds=list(range(28163, 28173))),
    lambda r: r["pilot"].update(label="PR3"),
    lambda r: r["h_round2"]["kill_resume_check"].update(overall="PENDING"),
    lambda r: r["h_round2"]["tours"][6].update(hold="c1"),
    lambda r: [x.update(pass_=True) for x in r["a_verdict_criteria"]["per_trial"]] and None,
])
def test_pr2_refusals_match_d51(pr2, fn):
    rc51, rc58, b51, b58 = both(pr2, report=mutated(pr2, fn))
    assert rc51 == rc58 == 2 or (rc51 == rc58 and b51 == b58)


def test_pr2_mode_refuses_pr3_options_and_pilot_r3_paths(pr2, capsys):
    base = [str(pr2["rep"]), "--predictions", str(pr2["p14"]), "--predictions-t5t7", str(pr2["p57"]), "--now", NOW]
    assert FB.main(base + ["--out", str(pr2["tmp"] / "a.md"), "--outcome", "FAIL"]) == 2
    assert "PR3-mode option" in capsys.readouterr().err
    assert FB.main(base + ["--out", str(pr2["tmp"] / "pilot_r3" / "a.md")]) == 2
    assert not (pr2["tmp"] / "pilot_r3").exists() and not (pr2["tmp"] / "a.md").exists()
    with pytest.raises(SystemExit) as ex:                                     # as D51: argparse "required"
        FB.main([str(pr2["rep"]), "--out", str(pr2["tmp"] / "b.md")])
    assert ex.value.code == 2


# ------------------------------------------------------------------------------------------ (2) PR3 mode
def remap_pr3(r: dict) -> dict:
    """D51's synthetic PR2 report re-labelled as the PR3 block 28163-28172, every hold c1."""
    m = {s: s + 12 for s in range(28151, 28161)}
    r["pilot"].update(label="PR3", seeds=[m[s] for s in r["pilot"]["seeds"]], holds=["c1"] * 10)
    r["h_round2"]["counting"]["trial_seeds"] = [m[s] for s in r["h_round2"]["counting"]["trial_seeds"]]
    for t in r["h_round2"]["tours"]:
        t.update(seed=m[t["seed"]], hold="c1", id=f"PR3/s{m[t['seed']]}")
    for sec in ("a_verdict_criteria", "g_labels_turns_oracle"):
        for x in r[sec]["per_trial"]:
            x["id"] = f"PR3/s{int(x['id'].split('/s')[1]) + 12}"
    r["b_kill_resume"]["logs"]["pilot_done_mtime_utc"] = "2026-12-23T09:00:00+00:00"
    return r


def pass_report() -> dict:
    T = {s: D51T.tour(s) for s in range(28151, 28161)}
    r = D51T.scenario()
    tours = [T[s][0] for s in range(28151, 28161)]
    r["h_round2"]["tours"] = tours
    r["a_verdict_criteria"]["per_trial"] = [T[s][1] for s in range(28151, 28161)]
    r["g_labels_turns_oracle"]["per_trial"] = [T[s][2] for s in range(28151, 28161)]
    att = sum(sum(v["attempted"] for v in t["per_op_kind"].values()) for t in tours)
    r["h_round2"]["counting"]["all"].update(n_pass=10, n_fail=0, per_op={"all": {"attempted": att, "failed": 0}})
    r["a_verdict_criteria"]["verdict"]["status"] = "PASS"
    return remap_pr3(r)


def incomplete_report() -> dict:
    """The real D36 shape (review finding 5): section a keeps a row for every registered trial; the three without a
    record are present false (report.py section a); sections g and h cover records only."""
    r = remap_pr3(D51T.scenario())
    keep = lambda x: int(str(x.get("id", x.get("seed"))).split("s")[-1]) < 28170   # noqa: E731
    r["h_round2"]["tours"] = [t for t in r["h_round2"]["tours"] if t["seed"] < 28170]
    r["g_labels_turns_oracle"]["per_trial"] = [x for x in r["g_labels_turns_oracle"]["per_trial"] if keep(x)]
    r["a_verdict_criteria"]["per_trial"] = [
        x if keep(x) else {"id": x["id"], "record": None, "present": False, "ledgered": False, "record_error": None}
        for x in r["a_verdict_criteria"]["per_trial"]]
    tours = r["h_round2"]["tours"]
    att = sum(sum(v["attempted"] for v in t["per_op_kind"].values()) for t in tours)
    fail = sum(sum(v["failed"] for v in t["per_op_kind"].values()) for t in tours)
    r["h_round2"]["counting"]["all"].update(n_tours=7, n_pass=sum(t["pass"] is True for t in tours),
                                            n_fail=sum(t["pass"] is False for t in tours),
                                            per_op={"all": {"attempted": att, "failed": fail}})
    r["status"]["run_state"].update(state="INCOMPLETE", why="7 of 10 records")
    r["h_round2"]["kill_resume_check"]["overall"] = "n/a"
    return r


def check_file(outcome: str, failing: list[str], missing: list[str] = ()) -> dict:
    return {"mechanical_outcome": outcome, "undecidable_why": [], "failing_trials": failing,
            "missing_trials": list(missing),
            "fields": {"11_registered_trials": {"n": 10, "labels": ["PR3"], "holds": ["c1"]},
                       "15_run_ended_by": {"pilot_done_present": True}},
            "independent_rejudge": "AGREE"}


INC_MISSING = ["PR3/s28170", "PR3/s28171", "PR3/s28172"]


FAILING = ["PR3/s28163", "PR3/s28165", "PR3/s28169", "PR3/s28171"]          # D51 scenario s28151/3/7/9, remapped


@pytest.fixture
def pr3(tmp_path, monkeypatch):
    main = tmp_path / "main"                                           # a synthetic main tree (second review)
    done = main / "experiments" / "E9_scored_g4" / "pilot_r3" / "logs" / "PILOT_DONE"
    done.parent.mkdir(parents=True)
    done.write_text("synthetic\n")
    (done.parent / "HEAD_at_launch.txt").write_text("launch_utc 2026-12-22T17:16:02Z\nhead abc1234\n")
    (done.parent / "start1.log").write_text("start1 exit 3\n")                    # ruling V8: the ended test
    (done.parent / "start2.log").write_text("start2 exit 0\n")
    proc = tmp_path / "proc"
    proc.mkdir()
    monkeypatch.setattr(FB, "PR3_PROC", str(proc))
    monkeypatch.setattr(AR, "PROC", str(proc))
    monkeypatch.setattr(FB, "PR3_V8_CAUSE", tmp_path / "no_cause.json")
    (main / "docs").mkdir()
    (main / "docs" / "DECISION_LOG.md").write_text("| P-219 | ended |\n")
    ps = tmp_path / "ps.txt"
    ps.write_text("PID PPID COMMAND\n1 0 /sbin/init\n")
    monkeypatch.setattr(FB, "PR3_PILOT_DONE", done)
    monkeypatch.setattr(FB, "PR3_ENDED", tmp_path / "no_declaration.json")
    monkeypatch.setattr(AR, "PR3_DONE", done)                           # apply_rulings: the fixed markers, fake ps
    monkeypatch.setattr(AR, "PR3_ENDED", tmp_path / "no_declaration.json")
    monkeypatch.setattr(AR, "PS_CMD", ["cat", str(ps)])
    rep = tmp_path / "pr3_report.json"
    rep.write_text(json.dumps(remap_pr3(D51T.scenario())))
    chk = tmp_path / "pr3_check.json"
    chk.write_text(json.dumps(check_file("FAIL", FAILING)))
    # readings: the real (pre-stated) checker on synthetic PR3-like records in tmp_path
    recs = tmp_path / "syn" / "PR3"
    trials = {t: {"turns": CT.QUIET} for t in PR3_IDS}
    trials["s28163"] = {"turns": [("t2", "R2", "+x", [0, 1.1, 0], [0, -2.3, 0], 0.3, None)]}
    CT.write_set(recs, trials, experiment="PR3")
    rd = tmp_path / "readings.json"
    assert CR.main(["--records", str(recs), "--trials", ",".join(PR3_IDS), "--pr3-results-exist",
                    "--pilot-done", str(done), "--out", str(rd)]) == 0
    monkeypatch.setattr(FB, "PR3_RECORDS", {str(recs)})                         # finding 12: the PR3 record folder
    ru = tmp_path / "ruled.json"
    assert AR.main(["--readings", str(rd), "--report", str(rep), "--pr3-results-exist", "--pilot-done", str(done),
                    "--out", str(ru)]) == 0
    return {"tmp": tmp_path, "rep": rep, "chk": chk, "rd": rd, "ru": ru, "out": tmp_path / "brief" / "PR3.md",
            "done": done, "recs": recs, "proc": proc}


def run3(e, outcome="FAIL", *extra, report=None, check=None, readings="default", rulings="default"):
    args = ["--pilot", "PR3", str(report or e["rep"]), "--check", str(check or e["chk"]), "--outcome", outcome,
            "--out", str(e["out"]), "--now", NOW]
    if readings == "default":
        args += ["--readings", str(e["rd"])]
    elif readings is not None:
        args += ["--readings", str(readings)]
    if rulings == "default" and readings is not None:
        args += ["--rulings", str(e["ru"])]
    elif rulings not in ("default", None):
        args += ["--rulings", str(rulings)]
    return FB.main(args + list(extra))


def write(e, name, obj) -> Path:
    p = e["tmp"] / name
    p.write_text(json.dumps(obj))
    return p


def test_pr3_guard_before_any_input_is_opened(pr3, monkeypatch, capsys):
    monkeypatch.setattr(FB, "PR3_PILOT_DONE", pr3["tmp"] / "absent" / "PILOT_DONE")
    nowhere = pr3["tmp"] / "does_not_exist.json"
    assert run3(pr3, report=nowhere, check=nowhere, readings=nowhere) == 2
    err = capsys.readouterr().err
    assert "PILOT_DONE does not exist" in err and "does_not_exist" not in err and not pr3["out"].exists()


def test_pr3_marker_is_the_main_tree_pilot_r3_marker():
    assert str(FB.PR3_PILOT_DONE) == "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE"
    assert FB.PR3_SEEDS == list(range(28163, 28173))


def test_pr3_fail_brief(pr3):
    assert run3(pr3) == 0
    raw = pr3["out"].read_bytes()
    assert b"\r\n" not in raw
    t = raw.decode("utf-8")
    assert t.startswith("# G4 after the round-3 pilot (PR3): scope brief for the user (FAIL)")
    assert "written after PR3 launched (2026-12-22T17:16:02Z) and before any PR3 record was read" in t
    assert "**6 of 10 with a record passed**" in t and "Mechanical reading **FAIL**, accepted as **FAIL**" in t
    assert "failing tours s28163, s28165, s28169, s28171" in t
    assert "n = 283; without the t0 operations (D36's count) n = 273" in t           # P-212 (7)
    assert "any failure 6/283" in t and "tour-ending 2/283" in t and "2/273 without t0" in t
    sec = t[t.index("### 1.1 Per tour"):t.index("### 1.2")]
    assert sec.count("| c1 |") == 10 and "straddle" not in sec
    assert "| **FAIL (this outcome)** |" in t and "| PASS |" in t and "| INCOMPLETE |" in t
    assert "## 3. The decision you would face" in t and "**needs a new amendment** (P-209" in t
    assert f"checker sha256 `{FB.READINGS_CHECKER_SHA[:16]}`" in t
    assert "Set reading (F6): **EXPLAINED_BY_PR2_MECHANISMS**" in t
    assert "| s28163 |" in t and "| C1 | the inherited offset is still the driver at c1" in t
    assert all(f"| P{i} |" in t for i in range(1, 8))
    assert "T3, T5c and T7 were not restated for PR3" in t
    assert "PR2's c1 tours are not pooled with PR3" in t and "P(PR3 10/10) ≈ 0.33-0.38" in t
    assert "recommend" not in t.lower().replace("no recommendation is made here", "")


def test_pr3_fail_needs_readings(pr3, capsys):
    assert run3(pr3, readings=None) == 2 and "needs --readings" in capsys.readouterr().err


def test_pr3_pass_brief_without_readings(pr3):
    rep = write(pr3, "pass.json", pass_report())
    chk = write(pr3, "pass_chk.json", check_file("PASS", []))
    assert run3(pr3, "PASS", report=rep, check=chk, readings=None) == 0
    t = pr3["out"].read_text(encoding="utf-8")
    assert "(PASS)" in t.split("\n")[0] and "| **PASS (this outcome)** |" in t
    assert "## 3. The decision you would face" not in t and "the D58 readings were not given" in t
    assert "(c1 one-layer receives only, narrowed after PR2)" in t and "**10 of 10 with a record passed**" in t


def test_pr3_incomplete_brief(pr3):
    rep = write(pr3, "inc.json", incomplete_report())
    chk = write(pr3, "inc_chk.json", check_file("INCOMPLETE", ["PR3/s28163", "PR3/s28165", "PR3/s28169"],
                                                INC_MISSING))
    assert run3(pr3, "INCOMPLETE", report=rep, check=chk, readings=None) == 0          # B1: the real report shape
    t = pr3["out"].read_text(encoding="utf-8")
    assert "| **INCOMPLETE (this outcome)** |" in t and "3 without a record" in t
    assert "3 every per-trial pass: not read (INCOMPLETE)" in t and "only after abandonment" in t
    assert "registered tours without a record s28170, s28171, s28172" in t
    assert t.count("Ruling V2") >= 2 and "cannot pass" in t                            # V2 wherever resume is offered
    assert "gap G-4" not in t


def test_pr3_incomplete_check_file_must_list_the_missing_trials(pr3, capsys):
    rep = write(pr3, "inc.json", incomplete_report())
    chk = write(pr3, "inc_chk.json", check_file("INCOMPLETE", ["PR3/s28163", "PR3/s28165", "PR3/s28169",
                                                               "PR3/s28171"]))   # the old lib: missing = failing
    assert run3(pr3, "INCOMPLETE", report=rep, check=chk, readings=None) == 2
    assert "failing trials" in capsys.readouterr().err


@pytest.mark.parametrize("fn,msg", [
    (lambda r: r["pilot"].update(label="PR2"), "not PR3"),
    (lambda r: r["pilot"].update(seeds=list(range(28151, 28161))), "not exactly 28163-28172"),
    (lambda r: r["h_round2"]["counting"].update(trial_seeds=list(range(28163, 28172)) + [28173]), "not exactly"),
    (lambda r: r["h_round2"]["tours"].pop(), "tour seeds"),
    (lambda r: r["a_verdict_criteria"]["per_trial"].pop(), "ruling V3"),
    (lambda r: r["a_verdict_criteria"]["per_trial"][0].update(present=False), "not the tours' seeds"),
    (lambda r: r["h_round2"]["tours"][2].update(hold="straddle"), "c1 only"),
    (lambda r: r["a_verdict_criteria"]["verdict"].update(status="INVALID"), "outside the P-200 (1) rule"),
    (lambda r: r.update(h_round2={"error": "boom"}), "section error"),
])
def test_pr3_report_refusals(pr3, capsys, fn, msg):
    r = remap_pr3(D51T.scenario())
    fn(r)
    assert run3(pr3, report=write(pr3, "bad.json", r)) == 2
    assert msg in capsys.readouterr().err and not pr3["out"].exists()


def test_pr2_report_refused_in_pr3_mode(pr3, capsys):
    assert run3(pr3, report=write(pr3, "pr2.json", D51T.scenario())) == 2
    assert "not PR3" in capsys.readouterr().err


@pytest.mark.parametrize("outcome,chk,msg", [
    ("PASS", check_file("FAIL", FAILING), "disagrees with the mechanical reading"),
    ("FAIL", dict(check_file("UNDECIDABLE", FAILING), undecidable_why=["x"]), "the user decides"),
    ("PASS", check_file("PASS", []), "this tool reads the report as FAIL"),
    ("FAIL", check_file("FAIL", FAILING[:2]), "failing trials"),
    ("FAIL", dict(check_file("FAIL", FAILING), fields={"11_registered_trials": {"n": 10, "labels": ["PR3"],
                                                                               "holds": ["c1", "straddle"]}}),
     "not the PR3 list"),
    ("UNDECIDABLE", check_file("FAIL", FAILING), "--outcome must be"),
    ("FAIL", dict(check_file("FAIL", FAILING), independent_rejudge="DISAGREE"), "ruling V1"),
    ("FAIL", check_file("FAIL", FAILING, ["PR3/s28172"]), "without a record"),
])
def test_pr3_check_file_refusals(pr3, capsys, outcome, chk, msg):
    assert run3(pr3, outcome, check=write(pr3, "c.json", chk)) == 2
    assert msg in capsys.readouterr().err and not pr3["out"].exists()


@pytest.mark.parametrize("mut,msg", [
    (lambda d: d.update(checker_sha256="0" * 64), "not the pre-stated checker"),
    (lambda d: d.update(trials=["s28151"] + PR3_IDS[1:]), "not the PR3 set"),
    (lambda d: d.update(trials=PR3_IDS[::-1]), "not the PR3 set"),
    (lambda d: d.update(expect_hold="any"), "not the PR3 set"),
    (lambda d: d["population"]["P5_T6_offset_persistence"].pop("outcome"), "P5_T6"),
    (lambda d: d.update(records_dir="/tmp/elsewhere/PR3"), "not the PR3 record folder"),          # finding 12
    (lambda d: d["set_reading"].update(missing_records=["s28172"]), "report is COMPLETE"),         # B2
])
def test_pr3_readings_refusals(pr3, capsys, mut, msg):
    d = json.loads(pr3["rd"].read_text())
    mut(d)
    assert run3(pr3, readings=write(pr3, "r.json", d), rulings=pr3["ru"]) == 2   # readings are checked first
    assert msg in capsys.readouterr().err


def test_pr3_fail_brief_quotes_checker_and_ruled_readings(pr3):
    assert run3(pr3) == 0
    t = pr3["out"].read_text(encoding="utf-8")
    # finding 10 / B3: four tours fail, one has an event; the three others are listed beside the set reading
    assert "Set reading (F6): **EXPLAINED_BY_PR2_MECHANISMS**" in t
    assert "Failing tours without a failure event (review finding 10; ruling R5): s28165, s28169, s28171." in t
    assert "Ruled set reading (F6): **PARTLY_EXPLAINED**" in t and "rulings R5" in t
    assert "| F6 set reading (differs) | EXPLAINED_BY_PR2_MECHANISMS | PARTLY_EXPLAINED | R5 |" in t
    assert "written after PR3 launched and before any PR3 record was read" in t
    ru = json.loads(pr3["ru"].read_text())
    assert f"Differences: {ru['n_differences']}" in t and ru["n_differences"] >= 2


@pytest.mark.parametrize("what,msg", [
    ("missing", "--readings and --rulings go together"),
    ("other_readings", "made from another readings file"),
    ("other_tool", "another apply_rulings.py"),
])
def test_pr3_rulings_refusals(pr3, capsys, what, msg):
    if what == "missing":
        assert run3(pr3, rulings=None) == 2
    else:
        d = json.loads(pr3["ru"].read_text())
        if what == "other_readings":
            d["inputs"]["readings_sha256"] = "0" * 64
        else:
            d["apply_rulings_sha256"] = "0" * 64
        assert run3(pr3, rulings=write(pr3, "ru2.json", d)) == 2
    assert msg in capsys.readouterr().err and not pr3["out"].exists()


def test_pr3_run_ended_declaration_in_place_of_pilot_done(pr3, monkeypatch, capsys):
    """Review finding 8: an interrupted or abandoned run has no PILOT_DONE; the declaration of
    tools/post_pr3.sh --declare-ended is accepted, validated against the run (second review, finding 2), named in the
    brief, and must agree with the check file's run_ended_by (ruling V5)."""
    pr3["done"].unlink()
    decl = pr3["tmp"] / "pr3_run_ended.json"
    monkeypatch.setattr(FB, "PR3_ENDED", decl)
    assert run3(pr3) == 2 and "no valid run-ended declaration" in capsys.readouterr().err
    decl.write_text(json.dumps({"label": "PR3", "row": "P-219", "pilot_done_present": False,
                                "launch_commit": "a" * 40, "declared_utc": "2026-12-23T01:00:00Z"}))
    assert run3(pr3) == 2 and "no valid run-ended declaration" in capsys.readouterr().err   # not this run's
    import run_ended
    decl.write_text(json.dumps(run_ended.declare(pr3["done"].parent, "P-219", "2026-12-23T01:00:00Z")))
    assert run3(pr3) == 2 and "ruling V5" in capsys.readouterr().err        # the check file says PILOT_DONE present
    chk = check_file("FAIL", FAILING)
    chk["fields"]["15_run_ended_by"] = {"pilot_done_present": False, "declaration_row": "P-219",
                                        "declared_utc": "2026-12-23T01:00:00Z"}
    assert run3(pr3, check=write(pr3, "c_decl.json", chk)) == 0
    t = pr3["out"].read_text(encoding="utf-8")
    assert "ended WITHOUT `PILOT_DONE` (interrupted or abandoned), declared under P-219" in t
    pr3["out"].unlink()
    (pr3["done"].parent / "start3.log").write_text("a later resume\n")       # the declaration lapses
    assert run3(pr3, check=write(pr3, "c_decl2.json", chk)) == 2 and "moved after" in capsys.readouterr().err
    (pr3["done"].parent / "start3.log").unlink()
    decl.write_text(json.dumps({"label": "PR3", "row": "P-219", "pilot_done_present": True}))
    assert run3(pr3, check=write(pr3, "c_decl3.json", chk)) == 2


def test_pr3_v7_fail_check_file_with_pending_checks_is_accepted(pr3, capsys):      # ruling V7 (addendum 3)
    r = remap_pr3(D51T.scenario())                                         # COMPLETE, four tours fail
    r["h_round2"]["kill_resume_check"]["overall"] = "PENDING"
    chk = check_file("FAIL", FAILING)
    chk["kill_resume_pending"] = ["start 1 stopped by --stop-after 1 (exit 3): start1.log has no 'start1 exit N' "
                                  "line yet"]
    chk["reading_notes"] = ["V7: ..."]
    rep = write(pr3, "v7.json", r)
    ru = pr3["tmp"] / "ruled_v7.json"
    assert AR.main(["--readings", str(pr3["rd"]), "--report", str(rep), "--pr3-results-exist", "--out", str(ru)]) == 0
    assert run3(pr3, report=rep, check=write(pr3, "v7_chk.json", chk), rulings=ru) == 0, capsys.readouterr().err
    t = pr3["out"].read_text(encoding="utf-8")
    assert "kill-and-resume PENDING" in t and "Kill-and-resume checks not decided (ruling V7" in t
    assert "start1.log has no 'start1 exit N' line yet" in t
    pr3["out"].unlink()
    p = remap_pr3(D51T.scenario())                                         # nothing failing + PENDING: refused (V6)
    for x in p["a_verdict_criteria"]["per_trial"]:
        x["pass_"] = True
    p["h_round2"]["kill_resume_check"]["overall"] = "PENDING"
    assert run3(pr3, report=write(pr3, "v6.json", p), check=write(pr3, "v6_chk.json", check_file("FAIL", []))) == 2
    assert "outside the P-200 (1) rule" in capsys.readouterr().err


def test_pr3_rulings_must_come_from_the_same_report(pr3, capsys):              # second review, finding 10
    d = json.loads(pr3["ru"].read_text())
    d["inputs"]["report_sha256"] = "0" * 64
    assert run3(pr3, rulings=write(pr3, "ru_other_report.json", d)) == 2
    assert "another D36 report" in capsys.readouterr().err


def test_pr3_readings_with_an_explicit_trial_list_name_the_left_out_tours(pr3):   # second review, finding 11
    nine = ",".join(PR3_IDS[:9])
    rd9 = pr3["tmp"] / "readings9.json"
    assert CR.main(["--records", str(pr3["recs"]), "--trials", nine, "--pr3-results-exist", "--pilot-done",
                    str(pr3["done"]), "--out", str(rd9)]) == 0
    ru9 = pr3["tmp"] / "ruled9.json"
    assert AR.main(["--readings", str(rd9), "--report", str(pr3["rep"]), "--pr3-results-exist", "--out",
                    str(ru9)]) == 0
    assert run3(pr3, readings=rd9, rulings=ru9) == 0
    t = pr3["out"].read_text(encoding="utf-8")
    assert "**Tours left out of the readings: s28172**" in t
    assert "Ruled set reading (F6): **NOT_DECIDABLE_FROM_RECORDS**" in t


def test_pr3_brief_lists_every_a2_attempt(pr3):                                # ruling A1 (second review, finding 4)
    ru = json.loads(pr3["ru"].read_text())
    ru["ruled"]["events"].append({"trial": "s28165", "op": 5, "kinds": ["SAFE_STOP_A2I1"], "reading": "A2_WIDE_OFFSET",
                                  "attempts": [{"phase": "H2_2", "aperture_mm": 56.3, "band": [54.5, 56.0], "ok": False,
                                                "misB_z_own_deg": 0.5, "own_pose": "H1_2", "deciding": True},
                                               {"phase": "H2_2#2", "aperture_mm": 56.47, "band": [54.5, 56.0],
                                                "ok": False, "misB_z_own_deg": 3.4, "own_pose": "H1_2#2",
                                                "deciding": False}]})
    lines = FB.block_rulings(ru)
    a1 = [x for x in lines if x.startswith("A2 attempts of s28165")]
    assert a1 and "H2_2 (deciding) aperture 56.300 mm" in a1[0] and "H2_2#2 aperture 56.470 mm" in a1[0]
    assert "misB_z 3.400° (H1_2#2)" in a1[0]


def test_pr3_output_and_path_guards(pr3, capsys):
    pr3["out"].parent.mkdir(parents=True)
    pr3["out"].write_text("user work")
    assert run3(pr3) == 2 and pr3["out"].read_text() == "user work"
    pr3["out"].unlink()
    p = pr3["tmp"] / "pilot_r3" / "run" / "x.json"                       # never created, never opened
    assert run3(pr3, report=p) == 2 and "pilot_r3" in capsys.readouterr().err
    assert FB.main(["--pilot", "PR3", str(pr3["rep"]), "--check", str(pr3["chk"]), "--outcome", "FAIL",
                    "--readings", str(pr3["rd"]), "--rulings", str(pr3["ru"]), "--predictions", str(pr3["rd"]),
                    "--out", str(pr3["out"])]) == 2
    assert "PR2-mode option" in capsys.readouterr().err and not pr3["out"].exists()


# ------------------------------------------------------------------------------------------ (3) task-1 evidence
def test_restated_predictions_have_d51_thresholds():
    P14 = load("check_predictions_d51", D51 / "check_predictions.py")
    P57 = load("check_predictions_t5_t7_d51", D51 / "check_predictions_t5_t7.py")
    assert P14.T4_MIN_OFFSET_DEG == CR.C1_APAR_MIN_DEG                        # T4 -> P3
    assert (P14.CORE_ROT_MAX, P14.DRIFT_MAX) == (CR.CORE_MAX_DEG, CR.DRIFT_MAX_DEG)
    assert (P57.T5A_MIN_DIFF_DEG, P57.T5A_MIN_N) == (CR.P4_MIN_DIFF_DEG, CR.P4_MIN_N)   # T5a -> P4
    assert (P57.T5B_MIN_CORR, P57.T5B_MIN_N) == (CR.P6_MIN_CORR, CR.P6_MIN_N)           # T5b -> P6
    assert (P57.T6_SLOPE, P57.T6_MIN_N) == (CR.P5_SLOPE, CR.P5_MIN_N)                   # T6 -> P5
    assert P57.T7_PERP_MIN_DEG == CR.C5_PERP_MIN_DEG                          # T7 (ii) -> F2 C5 signature


def test_readings_checker_is_the_prestated_one():
    sha = hashlib.sha256((D58 / "check_pr3_readings.py").read_bytes()).hexdigest()
    assert sha == FB.READINGS_CHECKER_SHA
    assert FB.READINGS_CHECKER_SHA in (D58 / "PR3_PRESTATED_READINGS.md").read_text(encoding="utf-8")


def test_d51_files_unchanged_by_this_copy():
    assert hashlib.sha256((D51 / "fill_brief.py").read_bytes()).hexdigest() == \
        "65b669c7f1690daa264c078bdd19ada783577d41404f0d4024b91f815cb7dd37"     # baeb035 (g4-pr2-rca)


# ---- (4) ruling V8 (PR3_CRASH_EXCEPTION_BEFORE_READING.md): added 2026-12-23 after PR3's start 2 was killed
# (00:57:19Z) and before any PR3 record was opened. Synthetic reports only; tools/v8.py decides, as in post_pr3_lib.
V8_WAIVED = ["one scripted resume only (no start k >= 3)", "start 2 ended with exit 0"]
V8_OTHER = ["start 1 stopped by --stop-after 1 (exit 3)", "start 1 wrote exactly one record",
            "no RECORD line in start 1 (os._exit inside write_trial_files; D36 finding 2)",
            "start 2 reconciled the interrupted record", "interrupted record not re-run on resume",
            "ledger SHA equals the reconciled SHA", "orphan (temporary hard link) SHA equals the record",
            "resume todo line 'N-1 of N trials to run'"]


V8_BPP = "INTERRUPTED after 17170 s: BrokenProcessPool: x"


def v8_case(r: dict, start4=False, bpp=True, head="abc1234", s3=3, logs=None) -> dict:
    """The V8 shape of the kill-and-resume parts of a report: start 2 killed (exit 3, BrokenProcessPool), start 3;
    with LOGS, the start logs too (start3.log ended at 05:00Z)."""
    r["h_round2"]["kill_resume_check"] = {
        "overall": "FAIL", "checks": [{"check": c, "state": "PASS", "detail": ""} for c in V8_OTHER]
        + [{"check": c, "state": "FAIL", "detail": ""} for c in V8_WAIVED]}
    ks = [1, 2, 3] + ([4] if start4 else [])
    b = r["b_kill_resume"]
    b["starts"] = [{"k": k, "head": head, "frozen_tree": "clean"} for k in ks]
    b["logs"]["files"] = [{"file": f"start{k}.log", "exit": {1: 3, 2: 3}.get(k, 0),
                           "interrupted": [V8_BPP] if k == 2 and bpp else []} for k in ks]
    b["ledger"] = [{"start": {28163: 1, 28164: 2}.get(s, s3 if s == 28165 else 3), "key": f"PR3/s{s}"}
                   for s in range(28163, 28173)]
    if logs is not None:
        (logs / "start2.log").write_text(V8_BPP + "\nstart2 exit 3\n")
        (logs / "start3.log").write_text("start3 exit 0\n")
        os.utime(logs / "start3.log", (1798002000, 1798002000))           # 2026-12-23T05:00:00Z
    return r


def v8_cause(pr3, monkeypatch, status="external confirmed", when="2026-12-23T02:05:00 +0000", **upd):
    """A cause file in the format of runbook list F step 2, committed on g4-post-pr3-plan of a synthetic repository
    (the tools read its commit time there)."""
    d = {"ruling": "V8", "event": "PR3 start 2 killed 2026-12-23T00:57:19Z", "status": status,
         "written_utc": "2026-12-23T02:00:00Z", "read_by": "the user",
         "kernel_log": {"source": "/var/log/kern.log", "covers_crash_time": True, "clock_offset_min": -21,
                        "lines": ["Dec 23 00:36:01 host kernel: Out of memory: Killed process 81234 (python) "
                                  "anon-rss:641234kB"], "oom_kills_found": 1, "oom_kills_counted": 9},
         "victim": {"name": "python", "anon_rss_kb": 641234, "time_utc": "2026-12-23T00:57:02Z",
                    "matched_by": "name, size, time"},
         "python_crash_line": None, "project_share_pct": 7, "other_projects_share_pct": 86,
         "evidence": ["polypanda_v43train held most of the memory"], **upd}
    p = pr3["tmp"] / "cause" / "PR3_V8_CAUSE.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(d))
    repo = pr3["tmp"] / "causerepo"
    e = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
         "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
         "GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when}
    if not repo.exists():
        subprocess.run(["git", "init", "-q", "-b", "g4-post-pr3-plan", str(repo)], check=True, env=e)
    q = repo / "experiments" / "D58_pr3_rca" / "PR3_V8_CAUSE.json"
    q.parent.mkdir(parents=True, exist_ok=True)
    q.write_bytes(p.read_bytes())
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=e)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "cause"], check=True, env=e)
    monkeypatch.setattr(FB, "PR3_V8_CAUSE", p)
    monkeypatch.setattr(FB, "PR3_GIT_REPO", repo)
    return p


def v8_check(outcome, decision, failing=(), cause=None):
    c = check_file(outcome, list(failing))
    sha = None if cause is None else hashlib.sha256(Path(cause).read_bytes()).hexdigest()
    c["v8"] = {"decision": decision, "cause_sha256": sha}
    c["v8_cause_sha256"] = sha
    return c


def test_pr3_v8_guard_pilot_done_while_start3_runs(pr3, capsys):
    (pr3["done"].parent / "start3.log").write_text("start 3 commit 49cac47f 8 of 10 trials to run\n")
    nowhere = pr3["tmp"] / "does_not_exist.json"
    assert run3(pr3, report=nowhere, check=nowhere, readings=nowhere) == 2
    err = capsys.readouterr().err
    assert "exists but PR3 has not ended (ruling V8" in err and "does_not_exist" not in err
    (pr3["done"].parent / "start3.log").write_text("start3 exit 0\n")
    d = pr3["proc"] / "71"
    d.mkdir()
    (d / "cmdline").write_bytes(b"bash\0experiments/E9_scored_g4/pilot_r3/run_pilot.sh\0")
    (d / "stat").write_text("71 (bash) S 1 71 71 0\n")
    assert run3(pr3, report=nowhere, check=nowhere, readings=nowhere) == 2
    assert "runner processes are alive" in capsys.readouterr().err and not pr3["out"].exists()


def test_pr3_v8_waived_pass_brief_shows_the_d36_fail_and_the_disclosure(pr3, monkeypatch, capsys):
    c = v8_cause(pr3, monkeypatch)
    rep = write(pr3, "v8.json", v8_case(pass_report(), logs=pr3["done"].parent))
    other = v8_check("PASS", "WAIVED", cause=c)
    other["v8"]["cause_sha256"] = other["v8_cause_sha256"] = "0" * 64       # V8 review H1: another cause file
    assert run3(pr3, "PASS", report=rep, check=write(pr3, "v8_other.json", other), readings=None) == 2
    assert "another V8 cause file" in capsys.readouterr().err
    chk = write(pr3, "v8_chk.json", v8_check("PASS", "WAIVED", cause=c))
    assert run3(pr3, "PASS", report=rep, check=chk, readings=None) == 0
    t = pr3["out"].read_text(encoding="utf-8")
    assert "kill-and-resume FAIL in the D36 report (ruling V8: WAIVED)" in t
    assert "5 kill-and-resume FAIL (D36 report, unchanged), after ruling V8 WAIVED (waived: " + "; ".join(V8_WAIVED) in t
    assert "Mechanical reading **PASS**, accepted as **PASS**" in t
    for s in ("2026-12-23T00:57:19Z", "BrokenProcessPool", "about 0.6 GB", "loosens a rule after launch",
              "decided before any PR3 result was seen", "s28165's first attempt was lost",
              "the D36 report's own FAIL of that check is unchanged", "V8 in this brief: V8: the two items",
              "You wrote down that a manual resume can never pass", "only your word says that nobody had looked",
              "about 7 %", "by choice (P-218)", "seven minutes before", "was itself written after launch and before the crash",
              "changed after the crash", "lines of start2.log were read", "committed before start 3 ended"):
        assert s in t, s


@pytest.mark.parametrize("case", ["no cause", "unconfirmed", "internal", "start 4", "no BrokenProcessPool",
                                  "failing tour", "late cause", "segfault", "s28165 from start 2",
                                  "start 3 at another commit"])
def test_pr3_v8_no_wrong_pass(pr3, monkeypatch, capsys, case):
    """Every attempt to have the brief written as PASS outside V8's conditions is refused."""
    r = pass_report()
    c = None
    if case == "unconfirmed":
        c = v8_cause(pr3, monkeypatch, status="unconfirmed")
    elif case == "internal":
        c = v8_cause(pr3, monkeypatch, status="internal")
    elif case == "late cause":
        c = v8_cause(pr3, monkeypatch, when="2026-12-23T06:00:00 +0000")
    elif case == "segfault":
        c = v8_cause(pr3, monkeypatch, python_crash_line="python[1]: segfault at 0")
    elif case != "no cause":
        c = v8_cause(pr3, monkeypatch)
    if case == "failing tour":
        r = remap_pr3(D51T.scenario())
    r = v8_case(r, start4=case == "start 4", bpp=case != "no BrokenProcessPool", logs=pr3["done"].parent,
                s3=2 if case == "s28165 from start 2" else 3,
                head="fff1234" if case == "start 3 at another commit" else "abc1234")
    rep = write(pr3, "v8.json", r)
    for chk in (v8_check("PASS", "WAIVED", cause=c), v8_check("PASS", None, cause=c), check_file("PASS", [])):
        assert run3(pr3, "PASS", report=rep, check=write(pr3, "c.json", chk), readings=None) == 2, (case, chk)
        assert "REFUSED" in capsys.readouterr().err
    assert not pr3["out"].exists()


def test_pr3_v8_internal_cause_fail_brief_and_check_file_must_agree(pr3, monkeypatch, capsys):
    c = v8_cause(pr3, monkeypatch, status="internal")
    rep = write(pr3, "v8.json", v8_case(pass_report(), logs=pr3["done"].parent))
    assert run3(pr3, "FAIL", report=rep, check=write(pr3, "c.json", v8_check("FAIL", "WAIVED", cause=c))) == 2
    assert "V8 decision 'WAIVED' is not this tool's 'INTERNAL_V2'" in capsys.readouterr().err


def test_pr3_fail_brief_carries_the_v8_disclosure(pr3):
    assert run3(pr3) == 0
    t = pr3["out"].read_text(encoding="utf-8")
    assert "about 0.6 GB" in t and "V8 was not needed in this reading" in t


def test_pr3_v8_dead_start3_declaration_brief_says_v8_does_not_cover_it(pr3, monkeypatch, capsys):   # review H2
    """Start 3 died without its exit line (PILOT_DONE is start 2's): the brief refuses without a declaration, names
    the dead start with one, never reads PASS, and still reports the records."""
    logs = pr3["done"].parent
    (logs / "start2.log").write_text(V8_BPP + "\nstart2 exit 3\n")
    (logs / "start3.log").write_text("start 3 commit 49cac47f 8 of 10 trials to run\n")
    decl = pr3["tmp"] / "pr3_run_ended.json"
    monkeypatch.setattr(FB, "PR3_ENDED", decl)
    assert run3(pr3) == 2 and "no valid run-ended declaration" in capsys.readouterr().err
    import run_ended
    d = run_ended.declare(logs, "P-219", "2026-12-23T06:00:00Z", str(pr3["proc"]))
    assert d["pilot_done_present"] is True and d["dead_start"] == 3
    decl.write_text(json.dumps(d))
    chk = check_file("FAIL", FAILING)
    chk["fields"]["15_run_ended_by"] = {"pilot_done_present": True, "declaration_row": "P-219",
                                        "declared_utc": "2026-12-23T06:00:00Z", "dead_start": 3}
    assert run3(pr3, check=write(pr3, "c_dead.json", chk)) == 0, capsys.readouterr().err
    t = pr3["out"].read_text(encoding="utf-8")
    assert "start 3 died without its exit line (declared under P-219" in t and "V8 does not cover it" in t
    pr3["out"].unlink()
    chk["fields"]["15_run_ended_by"]["pilot_done_present"] = False                # must agree with the declaration
    assert run3(pr3, check=write(pr3, "c_dead2.json", chk)) == 2
