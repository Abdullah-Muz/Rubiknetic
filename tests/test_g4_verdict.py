"""Tests for experiments/E9_scored_g4/verdict.py (G4 verdict driver, draft §5.6, §7.4, §7.6; freeze-readiness N1; NOT IN
FORCE). No simulation: results folders are written by run.py's own execute() with a fake executor that returns
criteria-passing synthetic seq_tour records (tests/test_g4_criteria.py clean_record) and small arrays.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib
import importlib.util
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
R = importlib.import_module("experiments.E9_scored_g4.run")
I = importlib.import_module("experiments.E9_scored_g4.integrity")
V = importlib.import_module("experiments.E9_scored_g4.verdict")
S = importlib.import_module("experiments.E9_scored_g4.selfcheck")
C = V.C


def _load_helpers():
    name = "g4_verdict_criteria_helpers"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / "test_g4_criteria.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


H = _load_helpers()                                  # clean_record(seed, hold): a record passing every criterion

ENV = {"mujoco": "x", "numpy": "x", "scipy": "x", "python": "3", "cpu": "test"}
CFG = {"min_free_mem_gb": 1.0, "min_free_disk_gb": 1.0, "void_policy": "fail",
       "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"}, "seed_ranges": [[1, 99]]}
# scored_list rules for the synthetic lists below (seeds 1..n, G4-1 only unless a test adds blocks); every parameter
# decided. _rules(x=None) leaves x undecided.
TEST_RULES = {"seed_range": (1, 99), "blocks": {"G4-1": None}, "n_clean": 2, "n_fault_per_tf": 2,
              "hold_by_seed_parity": {"odd": "c1", "even": "c1"}, "seed_sub_blocks": {"G4-1": [1, 99]},   # P-NEW-B
              "rerun_seeds": [1], "d6_count_source": "manifest",
              "skipped_draw_reasons": {"not_plannable": "excluded", "compile_failure": "compile_failure"},
              "stop_fraction": 0.05}


def _rules(**over):
    return {**TEST_RULES, **over}


def _plan_ops(rec_ops):
    """The compiled-plan ops a record's ops come from (seq_tour encodes turn ops as "turn:<move>")."""
    return H.plan_ops(rec_ops)


NOW = datetime(2026, 12, 10, 1, 2, 3, 456789, tzinfo=timezone.utc)


def _arrays(seed):
    return {"trace": {"tr": np.arange(12.0).reshape(3, 4) * seed, "phases": np.array(["H0", "T"])},
            "signals": {"apB": np.full(5, 55.0 + seed), "t": np.linspace(0, 1, 5)}}


def make_exec(mutate=None, interrupt_seed=None):
    """Fake executor: clean_record for the trial; `mutate(rec, trial)` edits it; `interrupt_seed` raises MemoryError
    (an interruption, §7.3) for that seed."""
    class Exec:
        started = False

        @classmethod
        def reset_phase(cls):
            cls.started = False

        @classmethod
        def simulation_started(cls):
            return cls.started

        @classmethod
        def run_tour(cls, trial, scored_seeds):
            cls.started = True
            if trial["seed"] == interrupt_seed:
                raise MemoryError("synthetic")
            rec = H.d42_record(trial["seed"], trial["hold"])     # the D42 executor's record (P-197: scored needs it)
            rec["plan"] = "/abs/repo/" + trial["plan"]               # seq_tour writes the absolute path it opened
            if trial["fault"] is not None:
                rec["fault"] = {"id": trial["fault"], "op": trial["fault_op"], "op_kind": C.FAULT_OP_KIND[trial["fault"]]}
            if mutate:
                mutate(rec, trial)
            return rec, _arrays(trial["seed"])

        @staticmethod
        def teardown():
            pass
    return Exec


def _doc(root: Path, n=4, mode="smoke", exps=None, faults=None):
    root.mkdir(parents=True, exist_ok=True)
    trials = []
    for i, s in enumerate(range(1, n + 1)):
        ds = s + R.DRAW_OFFSET
        seq = R.scramble_string(ds)
        plan = root / "plans" / f"seq_{ds}.json"
        plan.parent.mkdir(exist_ok=True)
        hold = "c1" if mode == "scored" else ("c1", "straddle")[i % 2]     # P-NEW-B: scored trials are c1 only
        ops = _plan_ops(H.clean_record(s, hold)["ops"])
        plan.write_text(json.dumps({"meta": {"moves": seq, "seed": ds}, "ops": ops, "fail": None}))
        f, fo = faults[i] if faults else (None, None)
        trials.append({"exp": exps[i] if exps else ("G4-1" if mode == "scored" else "SMOKE"), "tid": f"tour_s{s}",
                       "seed": s, "hold": hold, "sequence": seq, "plan": f"plans/seq_{ds}.json",
                       "fault": f, "fault_op": fo, "scored": mode == "scored", "draw_seed": ds, "r": 0})
    doc = {"mode": mode, "config": dict(CFG), "skipped_draws": [], "trials": trials}
    if mode == "scored":
        doc["selfcheck_rerun"] = ["G4-1/tour_s1"]
    return doc


def _run(tmp_path, n=4, mode="smoke", executor=None, starts=1, **dkw):
    root = tmp_path / "repo"
    raw = _doc(root, n=n, mode=mode, **dkw)
    doc = R.load_trials(raw, plan_root=root)
    (root / "model.xml").write_text("<mujoco/>")
    arts = {"model.xml": R._sha((root / "model.xml").read_bytes()), **doc["plan_hashes"]}
    out = tmp_path / "run" / "results"
    for _ in range(starts):
        try:
            R.execute(out, doc, "abc", ENV, "abc", executor=executor or make_exec(), arts=arts, check_git=False,
                      log=lambda s: None, in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])
        except R.Interrupted:
            pass
    return root, raw, out


def _kw(root, raw, mode="smoke", **kw):
    base = dict(mode=mode, registered=raw, plan_root=root, repo=root, check_code=False)
    if mode == "scored":
        base.update(frozen_paths=R.FROZEN_PATHS, list_rules=_rules(rerun_seeds=None, d6_count_source=None,
                                                                   skipped_draw_reasons=None))
    return {**base, **kw}


def _snapshot(d: Path) -> dict:
    return {p: (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in d.rglob("*") if p.is_file()}


def _rewrite_ledger(out, keep):
    (out / R.LEDGER).write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in keep))


# ---- PASS paths, read-only, kept files --------------------------------------------------------------------------------
def test_smoke_pass_is_provisional_read_only_and_kept(tmp_path):
    root, raw, out = _run(tmp_path)
    before = _snapshot(out)
    res, text, md, js = V.run_and_keep(out, now=NOW, **_kw(root, raw))
    assert res["status"] == "PASS", res.get("problems") or res.get("failed")
    assert res["integrity"]["status"] is None and res["clean"]["n"] == 4 and res["clean"]["failures"] == 0
    assert res["blocks"] == {"G4-1": {"n": 4, "pass": 4}}              # smoke: block from the record (no fault)
    assert res["final"] is False and "smoke" in res["final_note"]
    assert _snapshot(out) == before                                   # read-only on the results folder
    assert md.parent == out.parent / "verdict_runs" and md.name == "VERDICT_20261210T010203.456789Z.md"
    assert json.loads(js.read_text())["status"] == "PASS"
    assert "PASS (PROVISIONAL)" in md.read_text()


def test_scored_pass_judges_manifest_blocks_and_is_not_final_while_draft(tmp_path):
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    res = V.verdict(out, **_kw(root, raw, mode="scored"))
    assert res["status"] == "PASS", res.get("problems") or res.get("failed")
    assert res["blocks"] == {"G4-1": {"n": 2, "pass": 2}} and res["clean"]["per_hold"] == {"c1": 2}   # P-NEW-B
    assert res["clean"]["unscored_hold_n"] == 0
    assert res["runner_frozen"] is False and res["final"] is False and "FROZEN" in res["final_note"]
    assert res["plans"]["draws"] == 2 and res["plans"]["skipped_draws_listed"] == 0


def test_failing_record_is_not_passed(tmp_path):
    def slip(rec, trial):
        if trial["seed"] == 2:
            rec["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
    root, raw, out = _run(tmp_path, executor=make_exec(slip))
    res = V.verdict(out, **_kw(root, raw))
    assert res["status"] == "NOT PASSED" and list(res["failed"]) == ["SMOKE/tour_s2"]
    assert any("core-slip" in f for f in res["failed"]["SMOKE/tour_s2"])
    assert "SMOKE/tour_s2" in V.report(res)


# ---- integrity: tampered / missing / extra records ------------------------------------------------------------------
@pytest.mark.parametrize("tamper", ["record_edit", "array_edit", "extra_record", "extra_file", "orphan_tmp",
                                    "ledger_line_dropped", "record_unparsable"])
def test_tampered_or_extra_records_are_invalid(tmp_path, tamper):
    root, raw, out = _run(tmp_path)
    k = ("SMOKE", "tour_s2")
    rp = R.record_path(out, k)
    if tamper == "record_edit":
        rp.write_text(rp.read_text().replace('"hold": "straddle"', '"hold": "c1"'))
    elif tamper == "array_edit":
        R.array_path(out, k, "signals").write_bytes(b"x")
    elif tamper == "extra_record":                                   # a record no manifest trial names
        (out / "SMOKE" / "tour_s9.json").write_bytes(rp.read_bytes())
    elif tamper == "extra_file":
        (out / "notes.txt").write_text("x")
    elif tamper == "orphan_tmp":
        (out / "SMOKE" / ".tour_s1.json.tmp").write_text("{}")
    elif tamper == "ledger_line_dropped":
        _rewrite_ledger(out, [x for x in R.read_lines(out / R.LEDGER) if x["tid"] != k[1]])
    elif tamper == "record_unparsable":
        rp.write_text("{not json")
    res = V.verdict(out, **_kw(root, raw))
    assert res["status"] == "INVALID", (tamper, res)
    assert res["integrity"]["status"] == "INVALID" and res["problems"]
    assert res["final"] is False


def test_missing_record_is_incomplete(tmp_path):
    root, raw, out = _run(tmp_path)
    k = ("SMOKE", "tour_s3")
    R.record_path(out, k).unlink()
    for n in R.ARRAY_NAMES:
        R.array_path(out, k, n).unlink()
    _rewrite_ledger(out, [x for x in R.read_lines(out / R.LEDGER) if x["tid"] != k[1]])
    res = V.verdict(out, **_kw(root, raw))
    assert res["status"] == "INCOMPLETE" and res["integrity"]["status"] == "INCOMPLETE"
    assert "SMOKE/tour_s3" in res["problems"][0]


def test_incomplete_after_max_starts_is_not_passed(tmp_path):
    root, raw, out = _run(tmp_path, executor=make_exec(interrupt_seed=4), starts=R.MAX_STARTS)
    assert len(R.read_lines(out / R.STARTS)) == R.MAX_STARTS
    res = V.verdict(out, **_kw(root, raw))
    assert res["status"] == "NOT PASSED" and res["n_starts"] == R.MAX_STARTS


def _drop_record(out, k):
    R.record_path(out, k).unlink()
    for n in R.ARRAY_NAMES:
        R.array_path(out, k, n).unlink()
    _rewrite_ledger(out, [x for x in R.read_lines(out / R.LEDGER) if x["tid"] != k[1]])


def test_failed_record_while_incomplete_is_reported_first_and_follows_the_rule(tmp_path, monkeypatch):
    """Review 1 NR1: a failing scored record while a trial has no record. Undecided rule (None): INCOMPLETE, never
    final, shown first in the report and listed as unresolved; with 'not_passed' (review option (a)) a frozen, fully
    decided scored run is a final NOT PASSED."""
    def slip(rec, trial):
        if trial["seed"] == 1:
            rec["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
    root, raw, out = _run(tmp_path, n=4, mode="scored", executor=make_exec(slip))
    _drop_record(out, ("G4-1", "tour_s4"))
    tf = tmp_path / "scored_trials.json"
    tf.write_text(json.dumps(raw))
    _decide_all(monkeypatch)
    monkeypatch.setattr(C, "FAILED_WHILE_INCOMPLETE_RULE", None)     # the undecided mechanism (P-192 sets 'not_passed')
    _rerun(out, executor=make_exec(slip))
    kw = {**_kw(root, raw, mode="scored", list_rules=_rules(n_clean=4)), "registered": None, "trials_file": tf}
    res = V.verdict(out, **kw)
    assert res["status"] == "INCOMPLETE" and res["final"] is False
    assert res["failed_while_incomplete"]["failed"] == ["G4-1/tour_s1"]
    assert any(u.startswith("FAILED_WHILE_INCOMPLETE_RULE") for u in res["unresolved"])
    text = V.report(res)
    assert "**FAILED SCORED RECORD(S) WHILE TRIALS LACK A RECORD (review 1 NR1):**" in text.split("Problems:")[0]
    monkeypatch.setattr(C, "FAILED_WHILE_INCOMPLETE_RULE", "not_passed")
    # P-192 NR1 a: NOT PASSED at once (PASS unreachable), but final only once the run has stopped
    res = V.verdict(out, **kw)
    assert res["status"] == "NOT PASSED" and res["final"] is False
    assert res["unresolved_inputs"] == [V.RUN_STOPPED_INPUT] and res["failed_while_incomplete"]["run_stopped"] is None
    assert "Run stopped: not stated" in V.report(res)
    for why in ("compute_cap", "abandoned"):
        res = V.verdict(out, **kw, run_stopped=why)
        assert res["status"] == "NOT PASSED" and res["final"] is True, (res["unresolved"], res["unresolved_inputs"])
        assert res["run_stopped"] == why == res["failed_while_incomplete"]["run_stopped"]
        assert f"Run stopped: {why}." in V.report(res)
    assert V.EXIT[res["status"]] == 1
    monkeypatch.setattr(C, "MAX_STARTS", res["n_starts"])          # the start cap used up is a stop by itself
    res = V.verdict(out, **kw)
    assert res["status"] == "NOT PASSED" and res["final"] is True
    assert res["failed_while_incomplete"]["run_stopped"] == "start_cap"
    with pytest.raises(ValueError, match="run_stopped"):
        V.verdict(out, **kw, run_stopped="start_cap")              # the start cap is read, never stated


def test_run_stopped_never_changes_a_status_or_makes_an_incomplete_run_final(tmp_path, monkeypatch):
    """--run-stopped only lets a NOT PASSED reached with missing records be final (P-192 NR1 a): a run with a missing
    record and no failing record stays INCOMPLETE and not final, with or without it."""
    root, raw, out = _run(tmp_path, n=4, mode="scored")
    _drop_record(out, ("G4-1", "tour_s4"))
    tf = tmp_path / "scored_trials.json"
    tf.write_text(json.dumps(raw))
    _decide_all(monkeypatch)
    _rerun(out)
    kw = {**_kw(root, raw, mode="scored", list_rules=_rules(n_clean=4)), "registered": None, "trials_file": tf}
    for why in (None, "abandoned"):
        res = V.verdict(out, **kw, run_stopped=why)
        assert res["status"] == "INCOMPLETE" and res["final"] is False and "failed_while_incomplete" not in res, \
            res.get("problems")
        assert V.RUN_STOPPED_INPUT not in res["unresolved_inputs"]


def test_no_manifest_is_invalid_and_main_keeps_it(tmp_path):
    out = tmp_path / "run" / "results"
    out.mkdir(parents=True)
    rc = V.main([str(out), "--mode", "smoke", "--trials", str(tmp_path / "none.json")])
    assert rc == V.EXIT["INVALID"] == 4
    runs = list((tmp_path / "run" / "verdict_runs").iterdir())
    assert len(runs) == 2 and not any(out.iterdir())


def test_missing_registered_list_is_invalid(tmp_path):
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    res = V.verdict(out, mode="scored", trials_file=tmp_path / "scored_trials.json", plan_root=root, repo=root,
                    check_code=False, frozen_paths=R.FROZEN_PATHS)
    assert res["status"] == "INVALID" and "no registered trial list given" in res["problems"]
    assert res["integrity"]["note"] == "the registered trial list file does not exist"


def test_integrity_that_does_not_reproduce_is_rerun_required(tmp_path, monkeypatch):
    root, raw, out = _run(tmp_path, n=2)
    real = I.integrity
    seq = iter([lambda o, **kw: ("INVALID", ["record x does not parse"], {}, {}), real])
    monkeypatch.setattr(V.I, "integrity", lambda o, **kw: next(seq)(o, **kw))
    res = V.verdict(out, **_kw(root, raw))
    assert res["status"] == "RERUN_REQUIRED" and res["final"] is False
    assert V.EXIT[res["status"]] == 4


# ---- exclusive create --------------------------------------------------------------------------------------------------
def test_verdict_files_are_exclusive_create_never_overwritten(tmp_path):
    root, raw, out = _run(tmp_path, n=2)
    _, _, md, js = V.run_and_keep(out, now=NOW, **_kw(root, raw))
    first = (md.read_text(), js.read_text())
    with pytest.raises(FileExistsError):
        V.run_and_keep(out, now=NOW, **_kw(root, raw))
    assert (md.read_text(), js.read_text()) == first
    V.run_and_keep(out, now=NOW.replace(microsecond=456790), **_kw(root, raw))
    assert len(list(md.parent.iterdir())) == 4
    assert not (out.parent / "VERDICT.md").exists() and not (out.parent / "verdict.json").exists()


# ---- unresolved items --------------------------------------------------------------------------------------------------
def test_every_tbd_and_unresolved_input_is_reported(tmp_path):
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    res = V.verdict(out, **_kw(root, raw, mode="scored", list_rules=None))   # the registered (real) rules
    assert res["status"] == "INVALID"                                 # seeds 1-2 are outside 33000-33999 (R1)
    assert any(p.startswith("scored list: R1 ") for p in res["problems"])
    res = V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules(
        n_fault_per_tf=None, hold_by_seed_parity=None, seed_sub_blocks=None, rerun_seeds=None, d6_count_source=None,
        skipped_draw_reasons=None)))
    assert res["status"] == "PASS"
    assert res["unresolved"] == C.unresolved()
    assert len(res["unresolved_inputs"]) == len(V.UNRESOLVED_INPUTS) == 3
    text = V.report(res)
    assert "PASS (PROVISIONAL)" in text
    for name in C.TBD:
        if getattr(C, name) is None:                                  # P-187 decided #7-#10: no longer listed
            assert name in text
    for item in V.UNRESOLVED_INPUTS.values():
        assert item in text
    for u in V.SL.undecided(V.SL.current_rules()):                    # each undecided rule names its decision
        assert u.split(":")[0] in text


def test_registered_list_rules_are_rechecked_at_verdict_time(tmp_path):
    """Pre-review B4: a broken decided rule is INVALID even when the run itself is intact."""
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    assert V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules()))["status"] == "PASS"
    res = V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules(n_clean=3)))
    assert res["status"] == "INVALID" and any("R2: G4-1 has 2 trials, registered 3" in p for p in res["problems"])
    res = V.verdict(out, **_kw(root, raw, mode="scored",
                                list_rules=_rules(hold_by_seed_parity={"odd": "straddle", "even": "c1"})))
    assert res["status"] == "INVALID" and any(p.startswith("scored list: R4 ") for p in res["problems"])


def test_manifest_config_and_skipped_draws_compared_with_the_registered_list(tmp_path):
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    for field, value in (("config", {**CFG, "min_free_mem_gb": 9.0}), ("skipped_draws", [{"seed": 1, "r": 0}])):
        reg = copy.deepcopy(raw)
        reg[field] = value
        res = V.verdict(out, **_kw(root, raw, mode="scored", registered=reg))
        assert res["status"] == "INVALID" and f"manifest {field} differs from the registered scored list" in \
            res["problems"], res["problems"]


def test_the_report_says_how_often_a_planned_path_touched(tmp_path):
    """P-278 rule 1: the sentence stands in every report whose rules know the reason, 0 included."""
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    voc = {**TEST_RULES["skipped_draw_reasons"], "path_touches": "separate"}
    res = V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules(skipped_draw_reasons=voc)))
    assert res["plans"]["separate"] == {"path_touches": 0} and res["plans"]["path_touches_note"].startswith("0 draw(s) replaced")
    assert "The planner had accepted each of these plans" in res["plans"]["path_touches_note"]
    assert "path_touches_note" not in V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules()))["plans"]


def test_plan_counts_clear_only_when_known_and_consistent(tmp_path):
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    pc = V.UNRESOLVED_INPUTS["plan_counts"]

    def pending(**kw):
        res = V.verdict(out, **{**_kw(root, raw, mode="scored"), **kw})
        return [u for u in res["unresolved_inputs"] if u.startswith(pc)], res
    p, res = pending(excluded=0, compile_failures=0)                 # source undecided (N-R3-8): stays pending
    assert p
    p, res = pending(list_rules=_rules(d6_count_source="manifest"))   # derived from the manifest: 0 / 0
    assert not p and (res["plans"]["excluded"], res["plans"]["compile_failures"]) == (0, 0)
    p, res = pending(list_rules=_rules(d6_count_source="manifest"), excluded=1, compile_failures=0)
    assert p and "command line excluded 1" in p[0] and "count_note" in res["plans"]
    p, _ = pending(list_rules=_rules(d6_count_source="cli", skipped_draw_reasons=None))
    assert p                                                          # cli: counts not given
    p, _ = pending(list_rules=_rules(d6_count_source="cli", skipped_draw_reasons=None), excluded=0, compile_failures=0)
    assert not p
    p, res = pending(list_rules=_rules(d6_count_source="cli", skipped_draw_reasons=None), excluded=1,
                     compile_failures=0)
    assert p and "count_note" in res["plans"]                         # 1 + 0 != 0 skipped draws listed


def _decide_all(monkeypatch):
    for name, value in (("N_FAULT_PER_TF", 2), ("TF5_EXPECTED_RESTATED", True), ("FAULT_PREFAULT_TURNS_JUDGED", True),
                        ("STORED_PASS_RULE", "invalid_if_present"), ("FAILURE_REASON_TABLE", [])):
        monkeypatch.setattr(C, name, value)
    monkeypatch.setattr(V, "runner_frozen_flag", lambda runner=None: True)


@pytest.mark.parametrize("slip", [False, True])
def test_complete_frozen_fully_decided_run_is_final(tmp_path, monkeypatch, slip):
    """Pre-review B1: with every TBD decided, every rule parameter registered, the registered re-run covered by an
    identical selfcheck result and run.py FROZEN, a scored PASS (or NOT PASSED) is final."""
    def mutate(rec, trial):
        if slip and trial["seed"] == 2:
            rec["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
    root, raw, out = _run(tmp_path, n=2, mode="scored", executor=make_exec(mutate))
    tf = tmp_path / "scored_trials.json"
    tf.write_text(json.dumps(raw))
    _decide_all(monkeypatch)
    kw = {**_kw(root, raw, mode="scored", list_rules=_rules()), "registered": None, "trials_file": tf}
    _rerun(out, executor=make_exec(mutate))                           # identical, in the registered folder
    res = V.verdict(out, **kw)
    assert res["status"] == ("NOT PASSED" if slip else "PASS"), res.get("problems")
    assert res["unresolved"] == [] and res["unresolved_inputs"] == [] and res["final"] is True
    assert "(PROVISIONAL)" not in V.report(res)
    if slip:                                                          # _decide_all stubs the table as []
        assert res["failure_reasons"] == {"G4-1/tour_s2": {"reason": None, "first_failing": "5.2 core-slip",
                                                           "criteria": ["5.2 core-slip"]}}


def test_failure_reason_from_the_decided_table_is_reported_only(tmp_path):
    """P-187 #8 a: the verdict reports FRP Q2's reason of the first failing criterion; the status is NOT PASSED either
    way (report only)."""
    def mutate(rec, trial):
        if trial["seed"] == 2:
            rec["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
            rec["phases"]["C2_carry"]["robot_stand"] = 1             # 5.3 contacts: later in section order
    root, raw, out = _run(tmp_path, executor=make_exec(mutate))
    res = V.verdict(out, **_kw(root, raw))
    assert res["status"] == "NOT PASSED"
    assert res["failure_reasons"]["SMOKE/tour_s2"] == {"reason": "CONTACT_SLIP", "first_failing": "5.2 core-slip",
                                                       "criteria": ["5.2 core-slip", "5.3 contacts"]}
    assert "- SMOKE/tour_s2: CONTACT_SLIP (first failing: 5.2 core-slip)" in V.report(res)


def test_stored_pass_record_is_invalid_end_to_end(tmp_path):
    """P-187 #7 a through the verdict driver: a record that carries a pass key makes the run INVALID."""
    def mutate(rec, trial):
        if trial["seed"] == 3:
            rec["pass"] = True
    root, raw, out = _run(tmp_path, executor=make_exec(mutate))
    res = V.verdict(out, **_kw(root, raw))
    assert res["status"] == "INVALID" and any("SMOKE/tour_s3: carries a stored pass" in p for p in res["problems"])


@pytest.mark.parametrize("gap", ["no_selfcheck", "selfcheck_other_key", "tbd_open", "rule_open", "not_frozen",
                                 "rerun_not_registered"])
def test_any_open_item_keeps_the_verdict_provisional(tmp_path, monkeypatch, gap):
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    reg = copy.deepcopy(raw)
    if gap == "rerun_not_registered":
        del reg["selfcheck_rerun"]
    tf = tmp_path / "scored_trials.json"
    tf.write_text(json.dumps(reg))
    _decide_all(monkeypatch)
    rules = _rules()
    if gap == "tbd_open":
        monkeypatch.setattr(C, "FAILURE_REASON_TABLE", None)
    elif gap == "rule_open":
        rules = _rules(seed_sub_blocks=None)
    elif gap == "not_frozen":
        monkeypatch.setattr(V, "runner_frozen_flag", lambda runner=None: False)
    if gap != "no_selfcheck":
        _rerun(out, key="G4-1/tour_s2" if gap == "selfcheck_other_key" else "G4-1/tour_s1")
    kw = {**_kw(root, raw, mode="scored", list_rules=rules), "registered": None, "trials_file": tf}
    res = V.verdict(out, **kw)
    assert res["final"] is False, gap
    assert res["status"] == ("INVALID" if gap == "rerun_not_registered" else "PASS"), res.get("problems")  # R9
    assert res["unresolved"] or res["unresolved_inputs"] or gap == "not_frozen"


def test_fault_entry_whose_record_lacks_its_fault_is_invalid(tmp_path):
    """Pre-review B2 end to end: a G4-4 (TF3) trial whose record says fault null is INVALID, not a clean pass."""
    def drop_fault(rec, trial):
        if trial["fault"] == "TF3":
            rec["fault"] = None
    kw = dict(n=2, mode="scored", exps=["G4-1", "G4-4"], faults=[(None, None), ("TF3", 3)])
    root, raw, out = _run(tmp_path, executor=make_exec(drop_fault), **kw)
    res = V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules(rerun_seeds=None, d6_count_source=None,
                                                                          skipped_draw_reasons=None,
                                                                          blocks={"G4-1": None, "G4-4": "TF3"},
                                                                          n_clean=1, n_fault_per_tf=None,
                                                                          hold_by_seed_parity=None,
                                                                          seed_sub_blocks=None)))
    assert res["status"] == "INVALID" and res["integrity"]["status"] == "INVALID"
    assert any("does not carry its registered trial (B2)" in p and "tour_s2" in p for p in res["problems"])


# ---- §7.6 selfcheck results (addendum R3-60, review 1 NB3: the registered folder) -----------------------------------
def _sc(tmp_path, out, name, **kw):
    """A selfcheck-looking result file OUTSIDE the registered folder (what --selfcheck used to accept)."""
    body = {"kind": V.SELFCHECK_KIND, "manifest_sha256": V.sha256_file(out / R.MANIFEST), "comparison_mode": "full",
            "key": "G4-1/tour_s1", "identical": True}
    body.update(kw)
    p = tmp_path / name
    p.write_text(json.dumps(body))
    return p


def _differs(executor):
    """The executor with one signal sample changed (a non-reproducible re-run)."""
    class Off(executor):
        @classmethod
        def run_tour(cls, trial, scored_seeds):
            rec, arr = super().run_tour(trial, scored_seeds)
            arr["signals"]["apB"] = arr["signals"]["apB"] + 1e-12
            return rec, arr
    return Off


def _rerun(out, key="G4-1/tour_s1", executor=None):
    """selfcheck.py rerun (scored path, fake executor, in process) into the registered folder."""
    return S.rerun(out, S.parse_key(key), as_runner_worker=True, executor=executor or make_exec(), in_process=True,
                   head="h", git=lambda *a: "", mem_available=lambda: 64.0)


def test_selfcheck_folder_is_fixed_by_the_results_folder(tmp_path):
    out = tmp_path / "run" / "results"
    assert V.selfcheck_dir(out) == (tmp_path / "run" / "selfcheck_runs").resolve()
    assert V.selfcheck_dir(out).parent == out.resolve().parent       # beside the results, as verdict_runs
    assert V.selfcheck_result_name(3, "G4-1/tour_s33000") == "SELFCHECK_0003_G4-1_tour_s33000.json"
    assert V.selfcheck_runs_findings(out, "0" * 64)["attempts"] == []          # no folder: no attempt, no problem


def test_selfcheck_results_are_read_from_the_registered_folder_only(tmp_path):
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    res = V.verdict(out, selfchecks=[_sc(tmp_path, out, "good.json")], **_kw(root, raw, mode="scored",
                                                                             list_rules=_rules()))
    assert res["status"] == "PASS"                                   # a file outside the folder is a cross-check only
    assert any(u.startswith("§7.6: no identical selfcheck result in the registered folder") for u in
               res["unresolved_inputs"])
    assert "NOT a result logged in the registered folder" in res["selfcheck"]["cross_check"][0]
    r = _rerun(out)
    assert r["identical"] and r["attempt"] == 1 and Path(r["file"]).parent == V.selfcheck_dir(out)
    res = V.verdict(out, **_kw(root, raw, mode="scored"))
    assert res["status"] == "PASS" and res["selfcheck"]["attempts"][0]["identical"] is True
    assert V.UNRESOLVED_INPUTS["selfcheck"] not in res["unresolved_inputs"]
    assert any("not registered" in u for u in res["unresolved_inputs"])          # rerun_seeds undecided
    res = V.verdict(out, selfchecks=[Path(r["file"])], **_kw(root, raw, mode="scored", list_rules=_rules()))
    assert not any(u.startswith("§7.6") for u in res["unresolved_inputs"])      # registered and covered: cleared
    assert "cross-check agrees, it is logged attempt 1" in res["selfcheck"]["cross_check"][0]
    text = V.report(res)
    assert "§7.6 re-runs (registered folder" in text and "attempt 1: G4-1/tour_s1 identical" in text


def test_selfcheck_supplied_files_never_change_the_status(tmp_path):
    """--selfcheck is a cross-check only: a non-identical file outside the registered folder is reported, not used
    (it cannot make a run INVALID, nor can an identical one clear the input)."""
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    _rerun(out)
    files = [_sc(tmp_path, out, "bad.json", identical=False), _sc(tmp_path, out, "other.json", manifest_sha256="0" * 64),
             _sc(tmp_path, out, "prefix.json", comparison_mode="prefix")]
    junk = tmp_path / "junk.json"
    junk.write_text("{")
    res = V.verdict(out, selfchecks=files + [junk], **_kw(root, raw, mode="scored", list_rules=_rules()))
    assert res["status"] == "PASS" and len(res["selfcheck"]["cross_check"]) == 4
    assert not any(u.startswith("§7.6") for u in res["unresolved_inputs"])


@pytest.mark.parametrize("decided", [False, True])
def test_nonidentical_rerun_is_invalid_and_final_when_all_else_is_resolved(tmp_path, monkeypatch, decided):
    """P-188 X-2 b / review 1 NB3: a non-identical result in the registered folder makes the run INVALID and clears
    the selfcheck input, so the INVALID is final once nothing else is open (it was always PROVISIONAL before)."""
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    tf = tmp_path / "scored_trials.json"
    tf.write_text(json.dumps(raw))
    if decided:
        _decide_all(monkeypatch)
    r = _rerun(out, executor=_differs(make_exec()))
    assert r["identical"] is False and r["attempt"] == 1
    kw = {**_kw(root, raw, mode="scored", list_rules=_rules()), "registered": None, "trials_file": tf}
    res = V.verdict(out, **kw)
    assert res["status"] == "INVALID" and any("not bitwise identical" in p and "attempt 1" in p for p in
                                              res["problems"])
    assert not any(u.startswith("§7.6") for u in res["unresolved_inputs"])
    assert res["final"] is decided
    assert "**NOT IDENTICAL**" in V.report(res)


def test_every_attempt_is_read_and_a_repeat_after_a_result_is_refused(tmp_path):
    """An identical attempt cannot hide a non-identical one: every attempt is read; and a further attempt for a key
    with a result is refused (exit 2 from the command line), so a result cannot be re-drawn."""
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    _rerun(out, executor=_differs(make_exec()))
    with pytest.raises(S.Refused, match="already has a result"):
        _rerun(out)
    _rerun(out, key="G4-1/tour_s2")
    res = V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules()))
    assert res["status"] == "INVALID" and [a["identical"] for a in res["selfcheck"]["attempts"]] == [False, True]


def test_scored_rerun_cannot_choose_its_folder(tmp_path, capsys):
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    with pytest.raises(S.Refused, match="registered folder"):
        S.rerun(out, ("G4-1", "tour_s1"), tmp_path / "scratch", as_runner_worker=True, executor=make_exec(),
                in_process=True, head="h", git=lambda *a: "", mem_available=lambda: 64.0)
    assert S.main(["rerun", str(out), "G4-1/tour_s1", "--scratch", str(tmp_path / "s"), "--as-runner-worker"]) == 2
    assert "registered folder" in capsys.readouterr().err
    assert not (tmp_path / "scratch").exists() and not V.selfcheck_dir(out).exists()


def test_aborted_attempt_is_reported_and_a_later_attempt_counts(tmp_path):
    """A re-run that stops before its result (here a MemoryError in the worker) leaves a start line without a result:
    reported, not a result; the key stays pending until an attempt gives a result."""
    class Dies(make_exec()):
        @classmethod
        def run_tour(cls, trial, scored_seeds):
            raise MemoryError("synthetic")
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    with pytest.raises(MemoryError):
        _rerun(out, executor=Dies)
    res = V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules()))
    assert res["status"] == "PASS" and res["selfcheck"]["aborted"][0]["attempt"] == 1
    assert any(u.startswith("§7.6: no identical") for u in res["unresolved_inputs"])
    assert "started" in V.report(res) and "has no result" in V.report(res)
    r = _rerun(out)
    assert r["attempt"] == 2
    res = V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules()))
    assert res["status"] == "PASS" and not any(u.startswith("§7.6") for u in res["unresolved_inputs"])
    assert [a["attempt"] for a in res["selfcheck"]["aborted"]] == [1]


@pytest.mark.parametrize("tamper", ["result_deleted", "result_added", "result_edited", "line_dropped", "log_deleted",
                                    "attempt_dir_deleted", "log_line_edited", "foreign_file"])
def test_registered_folder_tamper_is_invalid(tmp_path, tamper):
    """Review 1 NB3: a deleted, added or edited result, or a log that no longer verifies, is detected (INVALID), and no
    further attempt is accepted into a folder that does not reconcile."""
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    r1 = _rerun(out, executor=_differs(make_exec()))
    _rerun(out, key="G4-1/tour_s2")
    d = V.selfcheck_dir(out)
    log = d / V.SELFCHECK_LOG
    if tamper == "result_deleted":                                    # hide the non-identical result
        Path(r1["file"]).unlink()
    elif tamper == "result_added":
        (d / V.selfcheck_result_name(9, "G4-1/tour_s1")).write_text(Path(r1["file"]).read_text())
    elif tamper == "result_edited":
        p = Path(r1["file"])
        p.write_text(p.read_text().replace('"identical": false', '"identical": true'))
    elif tamper == "line_dropped":                                    # attempt 1's lines removed from the log
        log.write_bytes(b"".join(x + b"\n" for x in log.read_bytes().split(b"\n")[2:-1]))
    elif tamper == "log_deleted":
        log.unlink()
    elif tamper == "attempt_dir_deleted":
        shutil.rmtree(d / V.selfcheck_attempt_dir_name(1))
    elif tamper == "log_line_edited":
        log.write_text(log.read_text().replace('"identical": false', '"identical": true'))
    elif tamper == "foreign_file":
        (d / "notes.txt").write_text("x")
    res = V.verdict(out, **_kw(root, raw, mode="scored", list_rules=_rules()))
    assert res["status"] == "INVALID", (tamper, res["problems"])
    assert res["selfcheck"]["folder_problems"], tamper
    assert any(p.startswith("§7.6 selfcheck folder") for p in res["problems"])
    with pytest.raises(S.Refused, match="does not reconcile|does not verify"):
        _rerun(out, key="G4-1/tour_s2")


def test_selfcheck_folder_is_not_part_of_the_results_folder(tmp_path):
    """The registered folder sits beside the results: the results folder's integrity is unchanged by re-runs."""
    root, raw, out = _run(tmp_path, n=2, mode="scored")
    before = _snapshot(out)
    _rerun(out)
    assert _snapshot(out) == before
    assert V.verdict(out, **_kw(root, raw, mode="scored"))["integrity"]["status"] is None


# ---- TF5 traces -------------------------------------------------------------------------------------------------------
def test_entries_load_the_trace_for_tf5_records_only(tmp_path):
    out = tmp_path / "results"
    (out / "G4-6").mkdir(parents=True)
    tr = np.arange(56.0).reshape(2, 28)
    np.savez_compressed(out / "G4-6" / "t5.trace.npz", tr=tr, phases=np.array(["H0"]))
    np.savez_compressed(out / "G4-6" / "t1.trace.npz", tr=tr, phases=np.array(["H0"]))
    man = {"trials": [{"exp": "G4-6", "tid": "t5", "draw_seed": 5, "sequence": "U", "scored": True},
                      {"exp": "G4-6", "tid": "t1", "draw_seed": 6, "sequence": "R", "scored": True},
                      {"exp": "G4-6", "tid": "t9", "draw_seed": 7, "sequence": "F", "scored": True}]}
    recs = {("G4-6", "t5"): {"fault": {"id": "TF5"}}, ("G4-6", "t1"): {"fault": {"id": "TF1"}}}
    ents = V.entries(out, man, recs, "scored")
    assert np.array_equal(ents[0]["trace"], tr) and "trace" not in ents[1] and ents[2]["record"] is None
    assert "carries" not in ents[0] and "carries" not in ents[2]
    assert ents[1]["carries"]["status"] == "NOT_COMPUTABLE"            # TF1: carry values from its (2-row) trace
    assert [e["block"] for e in ents] == ["G4-6"] * 3 and ents[0]["moves"] == "U" and ents[0]["draw_seed"] == 5
    assert V.load_trace(out / "G4-6" / "missing.trace.npz") is None
    assert "block" not in V.entries(out, man, recs, "smoke")[0]


def test_selfcheck_non_object_json_is_ignored_without_assert(tmp_path):
    """A selfcheck file that parses but is not a JSON object is ignored by an explicit check (not an assert, which
    python -O would strip); no assert statement is left in verdict.py, criteria.py or analyze_faults.py."""
    for i, body in enumerate(("[1, 2]", "3", "null", "\"x\"")):
        p = tmp_path / f"s{i}.json"
        p.write_text(body)
        notes = V.selfcheck_cross_check([p], "0" * 64, {"attempts": [], "folder": "x"})
        assert notes == [f"selfcheck file {p} unreadable: ignored"]
        d = tmp_path / f"run{i}" / V.SELFCHECK_DIRNAME            # the same in a result file of the registered folder
        d.mkdir(parents=True)
        (d / "attempt_0001").mkdir()
        S.append_log(d, {"event": "start", "attempt": 1, "key": "G4-1/t", "manifest_sha256": "0" * 64})
        name = V.selfcheck_result_name(1, "G4-1/t")
        (d / name).write_text(body)
        S.append_log(d, {"event": "result", "attempt": 1, "key": "G4-1/t", "manifest_sha256": "0" * 64, "file": name,
                         "file_sha256": hashlib.sha256(body.encode()).hexdigest(), "identical": True})
        runs = V.selfcheck_runs_findings(d.parent / "results", "0" * 64)
        assert runs["attempts"] == [] and any("does not match its log line" in x for x in runs["folder_problems"])
    for path in (Path(V.__file__), Path(S.__file__)):
        src = path.read_text(encoding="utf-8")
        assert not any(isinstance(n, ast.Assert) for n in ast.walk(ast.parse(src)))
    for path in (Path(C.__file__), C.ANALYZE_FAULTS_PATH):
        assert not any(isinstance(n, ast.Assert) for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))))


def test_entries_compute_carries_for_clean_and_tf1_and_keep_no_clean_trace(tmp_path):
    """P-187 N-R3-2 A: clean and TF1 records get carry_report() from their trace and phase names; TF2-TF4 get
    nothing; only TF5 keeps its trace rows."""
    out = tmp_path / "results"
    (out / "X").mkdir(parents=True)
    tr, names = H.carry_trace()
    man = {"trials": []}
    recs = {}
    for tid, fault in (("c", None), ("f1", "TF1"), ("f3", "TF3"), ("f5", "TF5")):
        np.savez_compressed(out / "X" / f"{tid}.trace.npz", tr=tr, phases=np.array(names))
        man["trials"].append({"exp": "X", "tid": tid, "draw_seed": 1, "sequence": "U", "scored": True})
        recs[("X", tid)] = dict(H.carry_record(), fault=None if fault is None else {"id": fault})
    ents = {e["id"]: e for e in V.entries(out, man, recs, "smoke")}
    for tid in ("X/c", "X/f1"):
        assert "trace" not in ents[tid] and ents[tid]["carries"]["status"] == "OK"
        assert len(ents[tid]["carries"]["carries"]) == 2
    assert "carries" not in ents["X/f3"] and "trace" not in ents["X/f3"]
    assert "carries" not in ents["X/f5"] and np.array_equal(ents["X/f5"]["trace"], tr)
    assert V.load_trace_arrays(out / "X" / "c.trace.npz")[1] == names
    assert V.load_trace_arrays(out / "X" / "none.trace.npz") == (None, None)


def test_carry_rca_trigger_reported_in_the_verdict_and_never_changes_it(tmp_path):
    """A clean record whose post-carry static drift is 0.15 mm (> 0.10 mm) is flagged RCA REQUIRED per carry in the
    verdict output; the status stays PASS. Records whose trace has no carry layout are listed as not computable."""
    tr, names = H.carry_trace(post1=(0.0, 0.15, 0.0))
    base = make_exec()

    class Exec(base):
        @classmethod
        def run_tour(cls, trial, scored_seeds):
            rec, arr = base.run_tour.__func__(cls, trial, scored_seeds)
            if trial["seed"] == 2:
                arr["trace"] = {"tr": tr, "phases": np.array(names)}
            return rec, arr
    root, raw, out = _run(tmp_path, executor=Exec)
    res = V.verdict(out, **_kw(root, raw))
    assert res["status"] == "PASS", res.get("problems") or res.get("failed")
    cs = res["carries (reported, N-R3-2 A)"]
    assert cs["rca_required"] == [{"trial": "SMOKE/tour_s2", "carry": 1,
                                   "post_carry_static_drift_mm": pytest.approx(0.15), "window_ended_by": "B touch"}]
    assert sorted(x["trial"] for x in cs["not_computable"]) == ["SMOKE/tour_s1", "SMOKE/tour_s3", "SMOKE/tour_s4"]
    assert cs["per_record"]["SMOKE/tour_s2"][1]["rca_required"] is False
    text = V.report(res)
    assert "**RCA REQUIRED**" in text and "SMOKE/tour_s2 carry 1: post-carry static drift 0.15 mm" in text
    assert "PASS (PROVISIONAL)" in text


def test_starts_tree_notes_are_shown_and_never_change_the_verdict(tmp_path, monkeypatch):
    """P-188 D-4 a (report only): the verdict shows integrity.starts_tree_notes for each STARTS line (dirty frozen paths,
    git status not read, or a runner before D-4); every other field of the result is identical whatever the notes."""
    root, raw, out = _run(tmp_path, n=2)
    starts = R.read_lines(out / R.STARTS)

    def with_starts(lines):
        (out / R.STARTS).write_text("".join(json.dumps(s, sort_keys=True) + "\n" for s in lines))
        res = V.verdict(out, **_kw(root, raw))
        return res, V.report(res)

    def rest(res):
        return json.dumps({k: v for k, v in res.items() if k != "starts_tree_notes"}, sort_keys=True, default=str)

    dirty = [" M src/rubiknetic/controllers/x.py", "?? experiments/E9_scored_g4/new.py"]
    base, text = with_starts([{**s, "frozen_porcelain": []} for s in starts])
    assert base["status"] == "PASS" and base["starts_tree_notes"] == []
    assert "clean at every logged start (1 starts)" in text
    cases = {
        "dirty": ([{**s, "frozen_porcelain": dirty} for s in starts],
                  ["start 1: frozen paths dirty at the start (refused by a D-4 runner): " + "; ".join(dirty)]),
        "not_read": ([{**s, "frozen_porcelain": None} for s in starts],
                     ["start 1: frozen-path git status not read (check_git off)"]),
        "older_runner": ([{k: v for k, v in s.items() if k != "frozen_porcelain"} for s in starts],
                         ["start 1: frozen-path git status not logged (runner before P-188 D-4 a)"]),
    }
    for name, (lines, notes) in cases.items():
        res, text = with_starts(lines)
        assert res["starts_tree_notes"] == notes, name
        assert rest(res) == rest(base), name                       # status, final, every other field unchanged
        assert "Frozen-path git status per start (P-188 D-4 a; reported only" in text and notes[0] in text, name
    # also shown when the integrity checks do not reproduce (RERUN_REQUIRED)
    with_starts(cases["dirty"][0])
    real = I.integrity
    seq = iter([lambda o, **kw: ("INVALID", ["record x does not parse"], {}, {}), real])
    monkeypatch.setattr(V.I, "integrity", lambda o, **kw: next(seq)(o, **kw))
    res = V.verdict(out, **_kw(root, raw))
    assert res["status"] == "RERUN_REQUIRED" and res["starts_tree_notes"] == cases["dirty"][1]
    assert cases["dirty"][1][0] in V.report(res)


def test_verdict_imports_nothing_from_the_executor():
    imps = C.module_imports(Path(V.__file__))
    assert not imps & set(C.EXECUTOR_MODULES)
    assert "run" not in imps and not any("seq_tour" in x for x in imps)
