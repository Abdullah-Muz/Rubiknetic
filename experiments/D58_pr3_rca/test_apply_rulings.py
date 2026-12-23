"""Tests of apply_rulings.py (rulings R1-R7 beside the pre-stated readings) on SYNTHETIC records in tmp_path only.

Written 2026-12-22 after PR3 launched (17:16:02Z) and before any PR3 record was read. The cases are the review's
adversarial cases C1-C9 (docs/REVIEW_AFTER_PR3_TOOLS_2026-12-22.md section 3), run through the UNCHANGED checker
check_pr3_readings.py first; each test asserts the checker's reading AND the ruled reading, so the checker's output
is shown not to change. No simulation, no MuJoCo import, nothing under pilot_r2/ or pilot_r3/ is opened.

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D58_pr3_rca/test_apply_rulings.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


CT = load("test_check_pr3_readings_helpers_ar", HERE / "test_check_pr3_readings.py")
C = CT.C
AR = load("apply_rulings", HERE / "apply_rulings.py")
NAN = float("nan")
QUIET = CT.QUIET


def report(failing=(), ids=None):
    ids = ids or []
    return {"a_verdict_criteria": {"per_trial": [{"id": f"SYN/{t}", "pass_": t not in failing} for t in ids]}}


def go(tmp_path, trials, failing=(), report_ids=None, **write_kw):
    """Records -> the unchanged checker -> apply_rulings; returns (checker output, ruled output)."""
    d = CT.write_set(tmp_path / "recs", trials, **write_kw)
    tids = sorted(trials)
    rd = tmp_path / "readings.json"
    assert C.main(["--records", str(d), "--trials", ",".join(tids), "--label", "SYN", "--out", str(rd)]) == 0
    rep = tmp_path / "report.json"
    rep.write_text(json.dumps(report(failing, report_ids or tids)))
    out = tmp_path / "ruled.json"
    assert AR.main(["--readings", str(rd), "--report", str(rep), "--out", str(out)]) == 0
    return json.loads(rd.read_text()), json.loads(out.read_text())


def ruled_events(ru):
    return {(e["trial"], tuple(e["kinds"])): e for e in ru["ruled"]["events"]}


def test_c6_r1_one_turn_over_both_limits_is_one_event_read_by_f2(tmp_path):
    rd, ru = go(tmp_path, {"s29001": {"turns": [("t1", "U", "+x", [0, 0.2, 0], [0, 0, 2.5], 1.5, None)]}},
                failing=["s29001"])
    assert sorted(e["reading"] for e in rd["events"]) == ["DRIFT_WITH_CORE", "NONE"]
    assert rd["set_reading"]["reading"] == "PARTLY_EXPLAINED"                        # the checker, unchanged
    e = ruled_events(ru)[("s29001", ("TURN_CORE", "TURN_DRIFT"))]
    assert e["reading"] == "NONE" and e["class"] == "unexplained" and "R1" in e["rulings"]
    assert ru["ruled"]["set_reading"]["reading"] == "NOT_EXPLAINED_BY_PR2_MECHANISMS"
    assert any(d["item"] == "F6 set reading" for d in ru["differences"])


def test_c7_r1_drift_with_core_motion_is_read_by_f2(tmp_path):
    rd, ru = go(tmp_path, {"s29001": {"turns": [("t1", "U", "+x", [0, 0.2, 0], [0, 0, 1.6], 1.5, None)]}},
                failing=["s29001"])
    assert [e["reading"] for e in rd["events"]] == ["DRIFT_WITH_CORE"]
    assert rd["set_reading"]["reading"] == "EXPLAINED_BY_PR2_MECHANISMS"
    assert ru["ruled"]["events"][0]["reading"] == "NONE"
    assert ru["ruled"]["set_reading"]["reading"] == "NOT_EXPLAINED_BY_PR2_MECHANISMS"


def test_r1_signature_and_low_core_drift(tmp_path):
    rd, ru = go(tmp_path, {
        "s29001": {"turns": [("t2", "R2", "+x", [0, 1.1, 0], [0, -2.3, 0], 1.4, None)]},          # C1, both limits
        "s29002": {"turns": [("t1", "U", "+x", [0, 0.2, 0], [0, 0, 0.5], 1.5, None)]}},          # drift, core 0.5
        failing=["s29001", "s29002"])
    ev = ruled_events(ru)
    assert ev[("s29001", ("TURN_CORE", "TURN_DRIFT"))]["reading"] == "C1"
    assert ev[("s29002", ("TURN_DRIFT",))]["reading"] == "DRIFT_WITHOUT_CORE"
    assert ru["ruled"]["set_reading"]["reading"] == rd["set_reading"]["reading"] == "PARTLY_EXPLAINED"


def test_c2_r2_flag_mismatch_alone_is_no_failure_event(tmp_path):
    d = CT.write_set(tmp_path / "recs", {"s29001": {"turns": [("t1", "U", "+x", [0, 0.2, 0], [0, 0, 0.5], 0.2,
                                                                None)]}})
    rec = json.loads((d / "s29001.json").read_text())
    rec["turn_logs"]["t1"]["move"]["ok_core_rot"] = False                     # flag failed, value within the limit
    (d / "s29001.json").write_text(json.dumps(rec))
    rd = tmp_path / "rd.json"
    assert C.main(["--records", str(d), "--trials", "s29001", "--label", "SYN", "--out", str(rd)]) == 0
    r = json.loads(rd.read_text())
    assert [e["kind"] for e in r["events"]] == ["FLAG_MISMATCH"]
    assert r["set_reading"]["reading"] == "EXPLAINED_BY_PR2_MECHANISMS"           # the checker (C2)
    for failing, want in (([], "NO_FAILURE_EVENT_IN_RECORDS"), (["s29001"], "NOT_EXPLAINED_BY_PR2_MECHANISMS")):
        rep = tmp_path / f"rep{len(failing)}.json"
        rep.write_text(json.dumps(report(failing, ["s29001"])))
        out = tmp_path / f"ru{len(failing)}.json"
        assert AR.main(["--readings", str(rd), "--report", str(rep), "--out", str(out)]) == 0
        ru = json.loads(out.read_text())
        assert ru["ruled"]["set_reading"]["reading"] == want and len(ru["ruled"]["hand_check"]) == 1
        assert "R2" in ru["ruled"]["set_reading"]["rulings"]


def test_c4_r3_second_attempt_uses_its_own_h1_pose(tmp_path):
    d = CT.write_set(tmp_path / "recs", {"s29001": {
        "turns": QUIET, "a2": [("1", 55.1, 0.2), ("2", 55.2, 0.5), ("2#2", 56.30, 3.4)],
        "safe_stop": {"k": 2, "op": 5, "reason": "A2/I1 failed", "state": "KNOWN"}, "ops_completed": 5}})
    rec = json.loads((d / "s29001.json").read_text())
    pe = rec["phase_end_core_pose"]
    pe["H1_2#2"] = {"A": {"R": CT.expm([0, 0, 0]).tolist()}, "B": {"R": CT.expm([0, 0, 3.4]).tolist()}}
    pe["H1_2"] = {"A": {"R": CT.expm([0, 0, 0]).tolist()}, "B": {"R": CT.expm([0, 0, 0.5]).tolist()}}
    rec["online_decisions"][1]["ok"] = True                                       # attempt 1 passed A2 (I1 failed)
    (d / "s29001.json").write_text(json.dumps(rec))
    rd = tmp_path / "rd.json"
    assert C.main(["--records", str(d), "--trials", "s29001", "--label", "SYN", "--out", str(rd)]) == 0
    r = json.loads(rd.read_text())
    stop = [e for e in r["events"] if e["kind"] == "SAFE_STOP_A2I1"][0]
    assert stop["reading"] == "A2_WIDE_BASELINE"                                  # the checker: H1_2's 0.5 deg (C4)
    rep = tmp_path / "rep.json"
    rep.write_text(json.dumps(report(["s29001"], ["s29001"])))
    out = tmp_path / "ru.json"
    assert AR.main(["--readings", str(rd), "--report", str(rep), "--out", str(out)]) == 0
    ru = json.loads(out.read_text())
    e = [x for x in ru["ruled"]["events"] if x["kinds"] == ["SAFE_STOP_A2I1"]][0]
    assert e["reading"] == "A2_WIDE_OFFSET" and e["rulings"] == ["R3"]
    assert e["misB_z_own_pose"] == "H1_2#2" and e["misB_z_own_deg"] == pytest.approx(3.4, abs=1e-6)
    assert e["misB_z_checker_deg"] == pytest.approx(0.5, abs=1e-6)                # both values reported
    assert ru["ruled"]["population"]["P2_no_A2I1_safe_stop"]["readings"] == ["A2_WIDE_OFFSET"]


def test_a1_every_attempt_is_reported_with_its_own_pose(tmp_path):
    """Ruling A1 (second review, finding 4): both closing attempts fail A2; the first decides with its own H1 pose,
    and the second attempt's aperture and own-pose misB_z are reported beside it."""
    d = CT.write_set(tmp_path / "recs", {"s29001": {
        "turns": QUIET, "a2": [("1", 55.1, 0.2), ("2", 56.30, 0.5), ("2#2", 56.47, 3.4)],
        "safe_stop": {"k": 2, "op": 5, "reason": "A2/I1 failed", "state": "KNOWN"}, "ops_completed": 5}})
    rec = json.loads((d / "s29001.json").read_text())
    pe = rec["phase_end_core_pose"]
    pe["H1_2"] = {"A": {"R": CT.expm([0, 0, 0]).tolist()}, "B": {"R": CT.expm([0, 0, 0.5]).tolist()}}
    pe["H1_2#2"] = {"A": {"R": CT.expm([0, 0, 0]).tolist()}, "B": {"R": CT.expm([0, 0, 3.4]).tolist()}}
    (d / "s29001.json").write_text(json.dumps(rec))
    rd = tmp_path / "rd.json"
    assert C.main(["--records", str(d), "--trials", "s29001", "--label", "SYN", "--out", str(rd)]) == 0
    rep = tmp_path / "rep.json"
    rep.write_text(json.dumps(report(["s29001"], ["s29001"])))
    out = tmp_path / "ru.json"
    assert AR.main(["--readings", str(rd), "--report", str(rep), "--out", str(out)]) == 0
    e = [x for x in json.loads(out.read_text())["ruled"]["events"] if x["kinds"] == ["SAFE_STOP_A2I1"]][0]
    assert e["failing_phase"] == "H2_2" and e["rulings"] == []                    # the first failing decision decides
    a = {x["phase"]: x for x in e["attempts"]}
    assert a["H2_2"]["deciding"] and not a["H2_2#2"]["deciding"]
    assert a["H2_2#2"]["aperture_mm"] == pytest.approx(56.47) and a["H2_2#2"]["own_pose"] == "H1_2#2"
    assert a["H2_2#2"]["misB_z_own_deg"] == pytest.approx(3.4, abs=1e-6)
    assert a["H2_2"]["misB_z_own_deg"] == pytest.approx(0.5, abs=1e-6)


def test_c1_r4_nan_first_closure_makes_p1_undecidable(tmp_path):
    trials = {f"s{29000 + i}": {"turns": QUIET, "a2": [("1", 55.1, 0.1), ("2", 55.3, 0.1)]} for i in range(1, 7)}
    trials["s29001"]["a2"] = [("1", NAN, 0.1), ("2", 55.3, 0.1)]
    rd, ru = go(tmp_path, trials)
    assert rd["population"]["P1_c1_closures_le_55p90"]["outcome"] == "HELD"       # the checker drops the NaN (C1)
    p1 = ru["ruled"]["population"]["P1_c1_closures_le_55p90"]
    assert p1["outcome"] == "UNDECIDABLE" and p1["rulings"] == ["R4"]
    assert p1["nonfinite_first_closures"][0]["trial"] == "s29001"


def test_c8_r7_nan_core_is_not_decidable(tmp_path):
    rd, ru = go(tmp_path, {"s29001": {"turns": [("t1", "U", "+x", [0, 0.2, 0], [0, 0, 0.5], 1.5, NAN)]}},
                failing=["s29001"])
    assert sorted(e["reading"] for e in rd["events"]) == ["DRIFT_WITHOUT_CORE", "UNSCORABLE"]
    assert rd["set_reading"]["reading"] == "NOT_EXPLAINED_BY_PR2_MECHANISMS"      # the checker: "a new mechanism"
    ev = ruled_events(ru)
    assert ev[("s29001", ("TURN_CORE", "TURN_DRIFT"))]["reading"] == "NOT_DECIDABLE"
    assert ru["ruled"]["set_reading"]["reading"] == "NOT_DECIDABLE_FROM_RECORDS"
    assert "R7" in ru["ruled"]["set_reading"]["rulings"]


def test_c9_r7_a2_in_band_is_not_decidable(tmp_path):
    d = CT.write_set(tmp_path / "recs", {"s29001": {
        "turns": QUIET, "a2": [("1", 55.5, 0.1)],
        "safe_stop": {"k": 1, "op": 2, "reason": "A2/I1 failed"}, "ops_completed": 2}})
    rec = json.loads((d / "s29001.json").read_text())
    rec["online_decisions"][0]["ok"] = False                                      # failed although in the band
    (d / "s29001.json").write_text(json.dumps(rec))
    rd = tmp_path / "rd.json"
    assert C.main(["--records", str(d), "--trials", "s29001", "--label", "SYN", "--out", str(rd)]) == 0
    r = json.loads(rd.read_text())
    assert [e["reading"] for e in r["events"]] == ["A2_IN_BAND"]
    assert r["set_reading"]["reading"] == "NOT_EXPLAINED_BY_PR2_MECHANISMS"       # the checker (C9)
    rep = tmp_path / "rep.json"
    rep.write_text(json.dumps(report(["s29001"], ["s29001"])))
    out = tmp_path / "ru.json"
    assert AR.main(["--readings", str(rd), "--report", str(rep), "--out", str(out)]) == 0
    ru = json.loads(out.read_text())
    assert ru["ruled"]["events"][0]["reading"] == "NOT_DECIDABLE" and ru["ruled"]["events"][0]["rulings"] == ["R7"]
    assert ru["ruled"]["set_reading"]["reading"] == "NOT_DECIDABLE_FROM_RECORDS"
    assert ru["ruled"]["population"]["P2_no_A2I1_safe_stop"]["readings"] == ["NOT_DECIDABLE"]


def test_r5_failing_tours_without_an_event(tmp_path):
    rd, ru = go(tmp_path, {"s29001": {"turns": [("t2", "R2", "+x", [0, 1.1, 0], [0, -2.3, 0], 0.3, None)]},
                           "s29002": {"turns": QUIET}}, failing=["s29001", "s29002"])
    assert rd["set_reading"]["reading"] == "EXPLAINED_BY_PR2_MECHANISMS"
    rs = ru["ruled"]["set_reading"]
    assert rs["reading"] == "PARTLY_EXPLAINED" and rs["failing_tours_without_event"] == ["s29002"]
    assert rs["rulings"] == ["R5"]


def test_finding5_a_record_the_readings_do_not_list_as_missing_is_a_refusal(tmp_path, capsys):
    d = CT.write_set(tmp_path / "recs", {"s29001": {"turns": QUIET}, "s29002": {"turns": QUIET}})
    rd = tmp_path / "rd.json"
    assert C.main(["--records", str(d), "--trials", "s29001,s29002", "--label", "SYN", "--out", str(rd)]) == 0
    rep = tmp_path / "rep.json"
    rep.write_text(json.dumps(report([], ["s29001", "s29002"])))
    other = tmp_path / "elsewhere"                                                 # e.g. run from another folder
    other.mkdir()
    assert AR.main(["--readings", str(rd), "--report", str(rep), "--records", str(other),
                    "--out", str(tmp_path / "ru.json")]) == 2
    assert "do not list s29001 as missing" in capsys.readouterr().err and not (tmp_path / "ru.json").exists()


def test_c5_r6_missing_record_makes_p_outcomes_provisional(tmp_path):
    d = CT.write_set(tmp_path / "recs", {"s29001": {"turns": QUIET}})
    rd = tmp_path / "rd.json"
    assert C.main(["--records", str(d), "--trials", "s29001,s29002", "--label", "SYN", "--out", str(rd)]) == 0
    r = json.loads(rd.read_text())
    assert r["population"]["P2_no_A2I1_safe_stop"]["outcome"] == "HELD"           # the checker (C5)
    rep = tmp_path / "rep.json"
    rep.write_text(json.dumps(report([], ["s29001"])))
    out = tmp_path / "ru.json"
    assert AR.main(["--readings", str(rd), "--report", str(rep), "--out", str(out)]) == 0
    ru = json.loads(out.read_text())
    p2 = ru["ruled"]["population"]["P2_no_A2I1_safe_stop"]
    assert p2["outcome"] == "PROVISIONAL" and p2["on_records_present"] == "HELD" and "R6" in p2["rulings"]
    assert all(v["outcome"] != "HELD" for v in ru["ruled"]["population"].values())


def test_side_by_side_lists_every_difference_and_nothing_else(tmp_path):
    rd, ru = go(tmp_path, {"s29001": {"turns": [("t1", "U", "+x", [0, 0.2, 0], [0, 0, 2.5], 1.5, None)]},
                           "s29002": {"turns": QUIET}}, failing=["s29001", "s29002"])
    assert ru["n_differences"] == len(ru["differences"]) == sum(r["differs"] for r in ru["side_by_side"])
    for r in ru["side_by_side"]:
        if r["item"].startswith("P") and not r["differs"]:
            assert r["checker"] == r["ruled"]
    assert {r["item"] for r in ru["side_by_side"]} >= {"F6 set reading", *rd["population"]}
    assert ru["checker"]["set_reading"] == rd["set_reading"]                       # quoted unchanged
    assert "before any PR3 record was read" in ru["label"]


# ---------------------------------------------------------------- guards (as the checker's G1-G3)
@pytest.fixture
def pr3set(tmp_path, monkeypatch):
    d = CT.write_set(tmp_path / "recs", {f"s{s}": {"turns": QUIET} for s in range(28163, 28173)}, experiment="PR3")
    repo = tmp_path / "main"                                                       # a synthetic main tree
    done = repo / "experiments" / "E9_scored_g4" / "pilot_r3" / "logs" / "PILOT_DONE"
    done.parent.mkdir(parents=True)
    done.write_text("synthetic\n")
    (done.parent / "HEAD_at_launch.txt").write_text("launch_utc 2026-12-22T17:16:02Z\nhead abc1234\n")
    (done.parent / "start1.log").write_text("start1 exit 3\n")                     # ruling V8: the ended test
    (done.parent / "start2.log").write_text("start2 exit 0\n")
    (tmp_path / "proc").mkdir()
    monkeypatch.setattr(AR, "PROC", str(tmp_path / "proc"))
    (repo / "docs").mkdir()
    (repo / "docs" / "DECISION_LOG.md").write_text("| P-219 | ended |\n")
    ended = repo / "experiments" / "D36_pilot_report" / "results" / "pr3_run_ended.json"
    ended.parent.mkdir(parents=True)
    ps = tmp_path / "ps.txt"
    ps.write_text("PID PPID COMMAND\n1 0 /sbin/init\n")
    monkeypatch.setattr(AR, "PR3_DONE", done)
    monkeypatch.setattr(AR, "PR3_ENDED", ended)
    monkeypatch.setattr(AR, "PS_CMD", ["cat", str(ps)])
    rd = tmp_path / "rd.json"
    assert C.main(["--records", str(d), "--pr3-results-exist", "--pilot-done", str(done), "--out", str(rd)]) == 0
    rep = tmp_path / "rep.json"
    rep.write_text(json.dumps(report([], [f"s{s}" for s in range(28163, 28173)])))
    return {"tmp": tmp_path, "rd": rd, "rep": rep, "done": done, "ended": ended, "ps": ps, "recs": d}


def ar(e, *extra, out="ru.json"):
    return AR.main(["--readings", str(e["rd"]), "--report", str(e["rep"]), "--out", str(e["tmp"] / out), *extra])


def test_guard_pr3_set_needs_the_flag_and_the_marker(pr3set, capsys):
    assert ar(pr3set) == 2 and "--pr3-results-exist" in capsys.readouterr().err
    pr3set["done"].unlink()
    assert ar(pr3set, "--pr3-results-exist") == 2
    assert "PR3 has not ended" in capsys.readouterr().err
    pr3set["done"].write_text("synthetic\n")
    assert ar(pr3set, "--pr3-results-exist") == 0                                   # default: the fixed PILOT_DONE
    assert json.loads((pr3set["tmp"] / "ru.json").read_text())["is_pr3_set"] is True


def test_guard_only_the_two_named_markers(pr3set, capsys):                         # second review, finding 3
    other = pr3set["tmp"] / "pilot_r2_like" / "PILOT_DONE"                          # e.g. PR2's marker
    other.parent.mkdir()
    other.write_text("DONE\n")
    assert ar(pr3set, "--pr3-results-exist", "--pilot-done", str(other)) == 2
    assert "only the two named markers" in capsys.readouterr().err


def test_guard_refuses_while_a_run_is_alive_or_ps_fails(pr3set, capsys, monkeypatch):   # findings 3 and 8
    pr3set["ps"].write_text("PID PPID COMMAND\n9 1 /x/python -u experiments/E9_scored_g4/run.py smoke --trials t\n")
    assert ar(pr3set, "--pr3-results-exist") == 2 and "is alive" in capsys.readouterr().err
    monkeypatch.setattr(AR, "PS_CMD", ["false"])
    assert ar(pr3set, "--pr3-results-exist") == 2 and "could not be read" in capsys.readouterr().err
    monkeypatch.setattr(AR, "PS_CMD", ["true"])
    assert ar(pr3set, "--pr3-results-exist") == 2 and "could not be read" in capsys.readouterr().err
    assert not (pr3set["tmp"] / "ru.json").exists()


def test_guard_accepts_a_valid_run_ended_declaration_only(pr3set, capsys):
    pr3set["done"].unlink()
    decl = pr3set["ended"]
    decl.write_text(json.dumps({"label": "PR3", "row": "P-219", "pilot_done_present": False, "launch_commit": "a"}))
    assert ar(pr3set, "--pr3-results-exist", "--pilot-done", str(decl)) == 2       # no launch time, other commit
    assert "not a valid declaration" in capsys.readouterr().err
    sys.path.insert(0, str(HERE / "tools"))
    import run_ended
    decl.write_text(json.dumps(run_ended.declare(pr3set["done"].parent, "P-219", "2026-12-23T00:00:00Z")))
    assert ar(pr3set, "--pr3-results-exist", "--pilot-done", str(decl)) == 0
    assert "declaration" in capsys.readouterr().err
    (pr3set["done"].parent / "start3.log").write_text("a later resume\n")
    assert ar(pr3set, "--pr3-results-exist", "--pilot-done", str(decl), out="ru2.json") == 2
    assert "moved after the declaration" in capsys.readouterr().err


def test_omitted_trials_are_treated_as_missing_records(pr3set, capsys):
    """Runbook F4: an exception record the checker cannot read is left out with --trials; the ruled set reading
    treats the omitted PR3 trials as missing records (NOT_DECIDABLE, R6 PROVISIONAL), and a failing omitted tour is
    accepted, not refused."""
    rd9 = pr3set["tmp"] / "rd9.json"
    nine = ",".join(f"s{s}" for s in range(28163, 28172))
    assert C.main(["--records", str(pr3set["recs"]), "--trials", nine, "--pr3-results-exist", "--pilot-done",
                   str(pr3set["done"]), "--out", str(rd9)]) == 0
    rep = pr3set["tmp"] / "rep9.json"
    rep.write_text(json.dumps(report(["s28172"], [f"s{s}" for s in range(28163, 28173)])))
    out = pr3set["tmp"] / "ru9.json"
    assert AR.main(["--readings", str(rd9), "--report", str(rep), "--out", str(out), "--pr3-results-exist"]) == 0
    ru = json.loads(out.read_text())
    assert ru["omitted_trials"] == ["s28172"] and ru["ruled"]["set_reading"]["reading"] == "NOT_DECIDABLE_FROM_RECORDS"
    assert ru["ruled"]["set_reading"]["failing_tours_without_event"] == []
    assert all(v["outcome"] not in ("HELD", "FALSIFIED") for v in ru["ruled"]["population"].values())


def test_guard_outputs_and_checker_identity(pr3set, capsys):
    (pr3set["tmp"] / "ru.json").write_text("user work")
    assert ar(pr3set, "--pr3-results-exist") == 2
    assert (pr3set["tmp"] / "ru.json").read_text() == "user work"
    assert ar(pr3set, "--pr3-results-exist", out="pilot_r3/ru.json") == 2 and not (pr3set["tmp"] / "pilot_r3").exists()
    d = json.loads(pr3set["rd"].read_text())
    d["checker_sha256"] = "0" * 64
    pr3set["rd"].write_text(json.dumps(d))
    assert ar(pr3set, "--pr3-results-exist", out="ru3.json") == 2
    assert "pre-stated checker" in capsys.readouterr().err


def test_fixed_files_unchanged():
    assert hashlib.sha256((HERE / "check_pr3_readings.py").read_bytes()).hexdigest() == AR.CHECKER_SHA
    src = (HERE / "apply_rulings.py").read_text(encoding="utf-8")
    assert "import mujoco" not in src


def test_guard_v8_pilot_done_from_an_earlier_start_is_no_proof(pr3set, capsys):
    """Ruling V8 (added 2026-12-23 after PR3's start 2 was killed, before any PR3 record was opened): PILOT_DONE of
    start 2 stays while start 3 runs; the highest start log needs its exit line and no runner may be alive."""
    logs = pr3set["done"].parent
    (logs / "start3.log").write_text("start 3 commit 49cac47f\n")
    assert ar(pr3set, "--pr3-results-exist") == 2
    err = capsys.readouterr().err
    assert "has not ended (ruling V8)" in err and "start3.log has no 'start3 exit N' line" in err
    (logs / "start3.log").write_text("start 3\nstart3 exit 0\n")
    d = pr3set["tmp"] / "proc" / "61"
    d.mkdir()
    (d / "cmdline").write_bytes(b"bash\0experiments/E9_scored_g4/pilot_r3/run_pilot.sh\0")
    (d / "stat").write_text("61 (bash) S 1 61 61 0\n")
    assert ar(pr3set, "--pr3-results-exist") == 2 and "runner processes are alive" in capsys.readouterr().err
    (d / "cmdline").unlink()
    (d / "stat").unlink()
    d.rmdir()
    assert ar(pr3set, "--pr3-results-exist") == 0 and not (pr3set["tmp"] / "ru.json").read_text() == ""
