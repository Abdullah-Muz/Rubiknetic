"""Tests of the round-2 (PR2) handling in experiments/D36_pilot_report/report.py and round2.py (run from the repo root,
WSL):

    python -B -m pytest -q -p no:cacheprovider -o addopts="" experiments/D36_pilot_report/test_pr2_report.py

Synthetic PR2-shaped runner folder, built in _fixture_pr2_tmp/ (removed afterwards) by E9_scored_g4/run.py's OWN
execute() (in_process=True) with a stand-in executor. Its records are the real C2c-era record
experiments/D46_c2c_check/s28148/tour_28148_straddle.json (seq_tour.py with the P-195 carry fixes and P-198 C2c, run on
2026-12-13; field names as the merged seq_tour.py writes them) and three edited copies of it that carry the new stop
kinds: a P4 carry-loss stop, an A7d fail-safe drop after C2c re-checks, and a P2 start-guard stop at an A receive (on a
top-up seed, 28161, so that the P-199 core differs from "all"). Every trial uses that record's plan (pilot_d10
seq_528148) so the plan's E_z handoffs line up with the record. Start 1 is killed by run.py's own --stop-after 1
--stop-point after_link; start 2 resumes. No physics, no MuJoCo. These records test plumbing, not the controller.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report as RP  # noqa: E402

R2 = RP.mod("round2")
REPO = RP.REPO
BASE_REC = REPO / "experiments" / "D46_c2c_check" / "s28148" / "tour_28148_straddle.json"
PLAN = "experiments/D28_g4_planner/results/compiled/pilot_d10/seq_528148.json"
FAKE_PID = 2 ** 31 - 2
CONFIG = {"min_free_mem_gb": 2.0, "min_free_disk_gb": 5.0, "void_policy": "fail",
          "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},
          "seed_ranges": [[28151, 28161]], "workers": 1}


def _base() -> dict:
    return json.loads(BASE_REC.read_text(encoding="utf-8"))


def variant(tid: str) -> dict:
    """The D46 record (prefix run to handoff 8, C2c re-check at the E_z release k7) or an edited copy."""
    r = _base()
    r["seed"] = int(tid[1:])
    if tid == "s28151":                    # as recorded, plus a P2 shift on carry op 5 and one carry audit miss
        r["carry_logs"]["5"]["start_guard"].update(shifted=True, shift_rad=[0, 0, 6.283185307179586, 0, 0, 0, 0])
        r["missed_detections"] = [{"k": 4, "op": 5, "carry": "C2_carry", "failed": ["ok_no_stand_block"]}]
    elif tid == "s28152":                  # P4 carry-loss stop in the second carry (op 9)
        fired = {"t": 200.0, "sample": 300, "why": ["B F/T change"], "apA_mm": 55.6, "dF_N": 6.1, "track_mm": 1.0}
        r["carry_logs"]["9"]["fired"] = fired
        r["phases"]["C2_carry#2"]["carry_rule"]["fired"] = fired
        r["A7d_log"] = [a for a in r["A7d_log"] if a["k"] <= 6]
        r.update(safe_stop={"k": 6, "op": 9, "reason": "carry loss suspected", "t": 200.0, "state": "UNKNOWN"},
                 ops_completed=9, handoffs_completed=6, stop_after=10 ** 6, state_label="UNKNOWN")
    elif tid == "s28153":                  # E_z release k7: re-checks until the 0.6 s horizon, fail-safe drop
        a = next(x for x in r["A7d_log"] if x["k"] == 7)
        w0 = a["windows"][0]
        a["windows"] = [dict(w0, t0=a["t_sep"] + 0.15 * i, t1=a["t_sep"] + 0.15 * (i + 1),
                             decision="recheck") for i in range(4)]
        a.update(result="drop", failsafe=True, t_decision=a["t_sep"] + 0.6, mean_N=w0["mean_N"])
        r.update(safe_stop={"k": 7, "op": 10, "reason": "A7d: drop suspected", "t": a["t_decision"],
                            "state": "UNKNOWN"}, ops_completed=10, handoffs_completed=6, stop_after=10 ** 6,
                 state_label="UNKNOWN")
        r["carry_logs"] = {k: v for k, v in r["carry_logs"].items() if int(k) < 10}
    elif tid == "s28161":                  # P2 start guard refuses A's transit at k2 (op 1), before any motion
        r["handoff_logs"] = {"1": r["handoff_logs"]["1"],
                             "2": {"start_guard": {"shift_rad": [0.0] * 7, "shifted": False, "start_dev_rad": 0.91,
                                                   "joint": 3, "ok": False}}}
        r["A7d_log"] = [a for a in r["A7d_log"] if a["k"] == 1]
        r["carry_logs"], r["turn_logs"] = {}, {}
        r.update(safe_stop={"k": 2, "op": 1, "reason": "carry/transit start discontinuity", "t": 30.0,
                            "state": "KNOWN"}, ops_completed=1, handoffs_completed=1, stop_after=10 ** 6,
                 state_label="KNOWN")
    return r


TIDS = ("s28151", "s28152", "s28153", "s28161")


class KillSim(Exception):
    pass


class StandIn:
    @staticmethod
    def reset_phase():
        pass

    @staticmethod
    def simulation_started():
        return True

    @staticmethod
    def run_tour(trial, scored_seeds):
        rec = variant(trial["tid"])
        rec["plan"] = str(REPO / trial["plan"])
        return rec, {}

    @staticmethod
    def teardown():
        pass


def _trials() -> list[dict]:
    moves = json.loads((REPO / PLAN).read_text(encoding="utf-8"))["meta"]["moves"]
    return [{"exp": "PR2", "tid": t, "seed": int(t[1:]), "hold": "straddle" if int(t[1:]) % 2 else "c1",
             "sequence": moves, "plan": PLAN, "fault": None, "fault_op": None, "scored": False,
             "draw_seed": 528148, "r": 0} for t in TIDS]


def build(root: Path, resume: bool) -> Path:
    R = RP.mod("run")
    out, logs = root / "run" / "results", root / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    trials = _trials()
    (root / "trials.json").write_text(json.dumps({"mode": "smoke", "config": CONFIG, "skipped_draws": [],
                                                  "trials": trials}, indent=1), encoding="utf-8")
    h = hashlib.sha256((REPO / PLAN).read_bytes()).hexdigest()
    doc = {"mode": "smoke", "config": CONFIG, "skipped_draws": [],
           "trials": [{**t, "plan_sha256": h} for t in trials], "plan_hashes": {PLAN: h}}
    head = RP._git_ro("rev-parse", "HEAD")
    env = {"mujoco": "stand-in", "numpy": np.__version__, "scipy": "stand-in", "python": "stand-in", "cpu": "stand-in"}
    kw = dict(executor=StandIn, arts={PLAN: h}, check_git=False, in_process=True, mem_available=lambda: 12.0)
    (logs / "HEAD_at_launch.txt").write_text(f"launch_utc x\nhead {head}\nkill_resume 1\n", encoding="utf-8")

    def kill():
        raise KillSim()
    if not (out / "MANIFEST.json").exists():
        lines: list[str] = []
        with pytest.raises(KillSim):
            R.execute(out, doc, head + "+smoke", env, head, log=lines.append, stop_after=1, stop_point="after_link",
                      kill=kill, find_workers=lambda o: [], **kw)
        (logs / "start1.log").write_text("\n".join(lines + ["start1 exit 3"]) + "\n", encoding="utf-8")
    if resume:
        lines = []
        n = R.execute(out, doc, head + "+smoke", env, head, log=lines.append,
                      find_workers=lambda o: [{"pid": FAKE_PID, "cmdline": "stand-in leftover worker"}], **kw)
        lines.append(f"complete: {n} records written this start in 1 s")
        (logs / "start2.log").write_text("\n".join(lines + ["start2 exit 0"]) + "\n", encoding="utf-8")
        (logs / "PILOT_DONE").write_text("DONE\n", encoding="utf-8")
    return out


def snapshot(root: Path) -> dict:
    return {str(p.relative_to(root)): (p.stat().st_size, p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
            for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.fixture(scope="module")
def root():
    base = HERE / "_fixture_pr2_tmp"
    base.mkdir(exist_ok=True)
    r = Path(tempfile.mkdtemp(prefix="run_", dir=base))
    yield r
    shutil.rmtree(base, ignore_errors=True)


@pytest.fixture(scope="module")
def partial(root):
    out = build(root, resume=False)
    before = snapshot(root)
    rep = RP.build_report(out, name=f"_t_pr2p_{os.getpid()}", ledger=False, carry_slip=False)
    assert snapshot(root) == before
    return rep


@pytest.fixture(scope="module")
def resumed(partial, root):
    out = build(root, resume=True)
    before = snapshot(root)
    name = f"_t_pr2r_{os.getpid()}"
    rep = RP.build_report(out, name=name, ledger=True, carry_slip=False)
    assert snapshot(root) == before
    yield rep
    (RP.RESULTS / f"{name}_d31_ledger.json").unlink(missing_ok=True)


def _tours(rep) -> dict:
    return {r["id"]: r for r in rep["h_round2"]["tours"]}


# ---- label, size and texts from the manifest ------------------------------------------------------------------------
def test_label_and_trial_count_from_manifest(resumed):
    p = resumed["pilot"]
    assert p["label"] == "PR2" and p["n_trials"] == 4 and p["source"] == "manifest" and not p["is_d10"]
    assert resumed["status"]["run_state"]["state"] == "COMPLETE"
    errs = [k for k, v in resumed.items() if isinstance(v, dict) and "error" in v]
    assert errs == []
    rule = resumed["status"]["pilot_closure"]["rule"]
    assert "the PR2 pilot" in rule and "(4 records" in rule and "D10" not in rule
    assert "the PR2 plans were compiled with the gate" in resumed["decisions"]["rank8_carry"]["rule"]
    assert "P-183 D10 pilot code" not in resumed["a_verdict_criteria"]["verdict_note"]
    hl = resumed["d_stand_contact"]["highlight"]
    assert hl["planned_uses_D33"] == {} and hl["occurrences"] == [] and hl["n_records_joined"] == 4
    md = RP.render_md(resumed)
    assert "## h. Round-2 tour summaries (PR2" in md and "label **PR2**" in md and "Render error" not in md


def test_ledger_source_is_label_pilot(resumed):
    f = resumed["f_d31_ledger"]
    assert any(r["source"] == "PR2_pilot" for r in f["rows_with_source"])
    assert all("PR2_pilot" in r["source"] and "D10_pilot" != r["source"] for r in f["rows_with_source"])


def test_partial_is_incomplete_and_says_so(partial):
    assert partial["status"]["run_state"]["state"] == "INCOMPLETE"
    assert partial["h_round2"]["partial"] is True
    md = RP.render_md(partial)
    assert "PARTIAL report" in md and "PARTIAL: run state INCOMPLETE" in md
    kr = partial["h_round2"]["kill_resume_check"]
    st = {c["check"]: c["state"] for c in kr["checks"]}
    assert kr["overall"] == "PENDING"
    assert st["start 1 stopped by --stop-after 1 (exit 3)"] == "PASS"
    assert st["start 1 wrote exactly one record"] == "PASS"
    assert st["start 2 reconciled the interrupted record"] == "PENDING"


def test_kill_resume_check_passes_after_resume(resumed):
    kr = resumed["h_round2"]["kill_resume_check"]
    assert kr["expected"] is True
    assert kr["overall"] == "PASS", kr["checks"]
    names = {c["check"] for c in kr["checks"]}
    assert "interrupted record not re-run on resume" in names and "orphan (temporary hard link) SHA equals the record" \
        in names


def test_kill_resume_check_flags_a_rerun():
    b = {"applicable": True, "starts": [{"k": 1, "reconciled": []}, {"k": 2, "reconciled": [{"key": ["PR2", "s1"]}]}],
         "logs": {"files": [{"file": "start1.log", "exit": 3, "records": []},
                            {"file": "start2.log", "exit": 0, "records": [{"key": "PR2/s1"}]}]},
         "interrupted_trials": [{"key": "PR2/s1", "reconciled_at_start": 2, "record_start_k": 1,
                                 "re_run_on_resume": True, "RECORD_log_lines": ["start2.log"],
                                 "ledger_sha_equals_reconciled_sha": True, "orphans_of_this_key": [],
                                 "resume_todo_line": {"todo": 9, "of": 10}}]}
    items = [{"id": "PR2/s1", "key": ("PR2", "s1"), "record": {"start_k": 1}}]
    kr = R2.kill_resume_check(b, items, True)
    st = {c["check"]: c["state"] for c in kr["checks"]}
    assert kr["overall"] == "FAIL" and st["interrupted record not re-run on resume"] == "FAIL"
    assert st["start 2 reconciled the interrupted record"] == "PASS"


# ---- per-tour fields ------------------------------------------------------------------------------------------------
def test_c2c_recheck_and_latency(resumed):
    t = _tours(resumed)["PR2/s28151"]
    c = t["c2c"]
    assert c["available"] and c["c2c_window_log"] and c["n_releases"] == 4 and c["n_decided"] == 4
    assert c["n_recheck"] == 1 and c["recheck_outcomes"][0]["k"] == 7 and c["recheck_outcomes"][0]["e_z"]
    assert c["recheck_outcomes"][0]["outcome"] == "ok after 2 windows"
    assert abs(c["recheck_outcomes"][0]["latency_s"] - 0.30) < 1e-6          # D46 README: 0.30 s after separation
    assert t["e_z_planned"] == 3 and t["e_z_planned_k"] == [7, 13, 15] and t["e_z_releases_executed"] == 1
    assert t["safe_stop"] is None and t["stop_after"] == 8 and not t["complete"]
    assert t["carry"]["start_guard_shifts_carry"] == 1 and t["carry"]["carry_rule_fires"] == 0
    assert t["missed_detections"] == {"n": 1, "turn": 0, "carry": 1, "entries": t["missed_detections"]["entries"]}
    assert t["online_rules_d42"]["A7d_c2c"] == [2.5, 0.6] and t["online_rules_d42"]["a_empty_mm"] == 45.0
    m = t["carry"]["margins"]
    assert m["band_mm (P-195)"] == [55.01, 56.51] and 55.0 < m["apA_min_mm"] <= m["apA_max_mm"] < 57.0


def test_carry_loss_stop(resumed):
    t = _tours(resumed)["PR2/s28152"]
    assert t["safe_stop"]["reason"] == "carry loss suspected" and t["safe_stop"]["op_kind"] == "carry"
    assert t["carry"]["carry_rule_fires"] == 1 and t["carry"]["carry_loss_stop"]
    assert t["per_op_kind"]["carry"] == {"attempted": 2, "failed": 1}
    assert t["per_op_kind"]["b_receive"]["failed"] == 0


def test_a7d_failsafe_drop(resumed):
    t = _tours(resumed)["PR2/s28153"]
    c = t["c2c"]
    assert c["n_failsafe"] == 1 and c["n_drop"] == 1 and c["e_z"]["failsafe"] == 1
    assert c["recheck_outcomes"][0]["outcome"] == "fail-safe drop"
    assert abs(c["latency_s_max"] - 0.6) < 1e-6
    assert t["safe_stop"]["op_kind"] == "b_receive" and t["per_op_kind"]["b_receive"]["failed"] == 1


def test_start_guard_stop(resumed):
    t = _tours(resumed)["PR2/s28161"]
    assert t["carry"]["start_guard_stop"] and t["safe_stop"]["state"] == "KNOWN"
    assert t["per_op_kind"]["a_receive"] == {"attempted": 1, "failed": 1}
    assert t["per_op_kind"]["b_receive"] == {"attempted": 1, "failed": 0}


def test_memory_per_tour_against_2_gb():
    r = _base()
    r.update(peak_rss_mb=1400.0, free_mem_gb_start=1.5)
    it = {"id": "PR2/x", "record": r, "trial": {"seed": 28151}}
    m = R2.tour_summary(it, None, None, 2.0)["memory"]
    assert m["rule_a_gb"] == 2.5 and m["within_recorded_2_0_gb"] is False and m["free_at_start_ge_threshold"] is False
    assert abs(m["headroom_mb_to_2_0_gb_rule"] - (2.0 / 1.5 * 1024 - 1400.0)) < 1e-9
    r["peak_rss_mb"] = 1300.0
    assert R2.tour_summary(it, None, None, 2.0)["memory"]["within_recorded_2_0_gb"] is True


def test_older_record_without_new_fields():
    r = _base()
    for k in ("carry_logs", "A7d_log"):
        del r[k]
    t = R2.tour_summary({"id": "x", "record": r, "trial": {}}, None, None, None)
    assert t["c2c"]["available"] is False and t["carry"]["available"] is False


def test_harness_exception_and_void_records():
    """A runner exception record (no tour fields) and a void-start record (seq_tour returns before any step)."""
    exc = {"harness_exception": "Traceback ...", "failure_reason": "OTHER", "start_k": 1, "peak_rss_mb": 300.0}
    t = R2.tour_summary({"id": "PR2/e", "record": exc, "trial": {"seed": 28151}}, None, {"pass_": False}, 2.0)
    assert t["harness_exception"] and t["n_ops"] == 0 and t["ops_completed"] is None and t["safe_stop"] is None
    assert t["c2c"]["available"] is False and t["carry"]["available"] is False
    void = {k: v for k, v in _base().items() if k in ("seed", "hold", "void", "ops", "online_rules", "plan")}
    void["void"] = True
    t2 = R2.tour_summary({"id": "PR2/v", "record": void, "trial": {"seed": 28152}}, None, None, 2.0)
    assert t2["ops_completed"] is None and sum(v["attempted"] for v in t2["per_op_kind"].values()) == 0
    f = R2.figures([t, t2])
    assert f["n_fail"] == 1 and f["n_not_evaluated"] == 1 and f["n_harness_exception"] == 1
    assert f["tour_failure_cp95"] == list(R2.clopper_pearson(1, 1))


# ---- counting, aggregates, comparison -------------------------------------------------------------------------------
def test_p199_counting_all_and_core(resumed):
    cnt = resumed["h_round2"]["counting"]
    assert cnt["rule"]["decided_by"] == "P-199 (1)" and cnt["topup_seeds_in_trials"] == [28161]
    assert cnt["core_equals_all"] is False
    assert cnt["all"]["n_tours"] == 4 and cnt["core"]["n_tours"] == 3
    assert cnt["all"]["stop_reasons"] == {"carry loss suspected": 1, "A7d: drop suspected": 1,
                                          "carry/transit start discontinuity": 1}
    assert cnt["core"]["stop_reasons"] == {"carry loss suspected": 1, "A7d: drop suspected": 1}
    po = cnt["all"]["per_op"]
    assert po["all"]["failed"] == 3 and po["handoff"]["failed"] == 2 and po["carry"]["failed"] == 1
    assert po["all"]["attempted"] == sum(po[k]["attempted"] for k in ("b_receive", "a_receive", "turn", "carry"))
    assert cnt["all"]["c2c"]["failsafe"] == 1 and cnt["all"]["carry"]["carry_rule_fires"] == 1
    assert cnt["all"]["carry"]["start_guard_stops"] == 1 and cnt["all"]["missed_detections"] == 1
    assert resumed["h_round2"]["e_z_planned_all_trials"]["total"] == 12


def test_comparison_with_d10(resumed):
    cmp_ = resumed["h_round2"]["comparison_d10"]
    assert cmp_["available"] and cmp_["d10_verdict"] == "NOT PASSED"
    rows = {r["item"]: r for r in cmp_["rows"]}
    assert rows["tours (records)"]["D10"] == 6 and rows["tours (records)"]["PR2"] == 4
    assert rows["tours passed (criteria; D10 as recorded)"]["D10"] == 2
    assert rows["stop reasons"]["D10"] == {"A7d: drop suspected": 3, "A2/I1 failed": 1}
    assert rows["handoffs completed / planned"]["D10"].startswith("60 / ")
    d = rows["per-op failure b_receive (k/n, exact 95 % CP)"]["D10"]
    assert d["failed"] == 4 and d["attempted"] == 34
    assert rows["E_z releases executed / planned"]["D10"].startswith("8 / ")     # pilot_r2 README: 8 executed in D10
    md = RP.render_md(resumed)
    assert "Side by side with D10" in md and "| per-op failure all (k/n, exact 95 % CP) |" in md


def test_fill_text_for_c2c_d42(resumed):
    s = resumed["h_round2"]["fill_c2c_d42_fires"]
    assert "over 4 records" in s and "PR2/s28153 k7 (E_z) fail-safe drop, 0.60 s" in s
    assert "P4 carry-rule fires 1 (PR2/s28152)" in s and "stops 1 (PR2/s28161)" in s
    assert "carry audits in missed_detections 1 (PR2/s28151 op 5" in s


@pytest.mark.parametrize("k,n,lo,hi", [(0, 10, 0.0, 0.30849710), (10, 10, 0.69150290, 1.0), (3, 8, 0.08523341,
                                                                                              0.75513678),
                                       (4, 110, 0.00999520, 0.09049205)])
def test_clopper_pearson_exact(k, n, lo, hi):
    a, b = R2.clopper_pearson(k, n)
    assert abs(a - lo) < 1e-6 and abs(b - hi) < 1e-6
    try:
        from scipy.stats import beta
    except ImportError:
        return
    if k:
        assert abs(a - beta.ppf(0.025, k, n - k + 1)) < 1e-9
    if k < n:
        assert abs(b - beta.ppf(0.975, k + 1, n - k)) < 1e-9


def test_clopper_pearson_empty():
    assert R2.clopper_pearson(0, 0) == (None, None)


# ---- D10 unchanged, guards, fill helper -----------------------------------------------------------------------------
def test_d10_report_has_no_round2_section_and_same_keys():
    """The committed D10 run gives the same top-level and section keys as its committed report (e522e44) and no
    section h / pilot key; the D10 wording is kept."""
    rep = RP.build_report(RP.DEFAULT_SOURCE, name="_t_d10", ledger=False, carry_slip=False)
    ref = json.loads(RP.D10_REPORT.read_text(encoding="utf-8"))
    assert "h_round2" not in rep and "pilot" not in rep
    assert set(rep) == set(ref)
    for sec in ("status", "b_kill_resume", "c_resources", "d_stand_contact", "g_labels_turns_oracle"):
        assert set(rep[sec]) == set(ref[sec]), sec
    assert rep["decisions"] is RP.DECISIONS
    assert rep["d_stand_contact"]["highlight"] == ref["d_stand_contact"]["highlight"]
    assert rep["g_labels_turns_oracle"]["summary"] == ref["g_labels_turns_oracle"]["summary"]
    assert rep["c_resources"]["peak_rss_mb_max"] == ref["c_resources"]["peak_rss_mb_max"]
    assert rep["status"]["pilot_closure"] == ref["status"]["pilot_closure"]
    assert "P-183 D10 pilot code" in rep["a_verdict_criteria"]["verdict_note"]
    assert "## h." not in RP.render_md(rep)


def test_output_guard_round2(tmp_path):
    with pytest.raises(PermissionError):
        RP._guard_output(RP.PILOT_R2 / "x.json", tmp_path)
    with pytest.raises(PermissionError):
        RP._guard_output(RP.HERE / "x.json", tmp_path)              # not loose in the D36 folder itself
    RP._guard_output(RP.HERE / "out_pr2_partial" / "x.json", RP.PILOT_R2 / "run" / "results")
    with pytest.raises(PermissionError):
        RP._guard_output(RP.HERE / "out" / "x.json", RP.HERE / "out")   # never into the input folder


def _fill():
    spec = importlib.util.spec_from_file_location("fill_rev3_pilot_t", REPO / "experiments" / "E9_scored_g4" /
                                                  "fill_rev3_pilot.py")
    F = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = F
    spec.loader.exec_module(F)
    return F


def test_fill_helper_maps_every_candidate_key_from_a_pr2_report(resumed, tmp_path):
    """Every PILOT key of the committed candidate fills from a COMPLETE PR2-shaped report (rank 8: zero occurrences;
    D8 at the run's commit; ledger rows of source PR2_pilot)."""
    F = _fill()
    rep = json.loads(json.dumps(resumed, default=RP._jd))
    # the stand-in records carry no trace arrays and section e is skipped without the git-ignored MJCF: D8 has no
    # handoff and carry slip no carry here, so those two sections get values in the report's own layout
    a = rep["a_verdict_criteria"]
    a["d8_summary_reported_only"].update(n_handoffs=12, statuses={"PASS": 12, "FAIL": 0, "NOT_CHECKABLE": 0},
                                         max_translation_mm=0.2, max_rotation_deg=0.4)
    a["d8_judged_summary"].update(gate="PASS", n_handoffs_judged=12, n_handoffs_not_completed=0)
    rep["e_carry_slip"] = {"carries": [{"id": "PR2/s28151", "carry": 1, "d31_mm": 0.8, "static_over_rca_trigger": False}],
                           "errors": [], "rca_trigger_mm (D32 PROPOSAL, not approved)": 0.1,
                           "summary": {"n_carries": 1, "end_max_mm": 0.7, "static_after_carry_max_mm": 0.02,
                                       "n_static_over_trigger": 0, "segment_max_mm": 1.0}}
    rp = tmp_path / "rep.json"
    rp.write_text(json.dumps(rep), encoding="utf-8")
    assert F.main([str(rp), "--out", str(tmp_path / "o.md"), "--list-json", str(tmp_path / "l.json")]) == 0
    lst = json.loads((tmp_path / "l.json").read_text(encoding="utf-8"))
    assert lst["unfilled"] == [], lst["unfilled"]
    vals = {x["key"]: x["value"] for x in lst["filled"]}
    assert vals["rank8_stand"].startswith("0 rank-8 carries planned or executed in the 4 tours")
    assert "e3fa63b" not in vals["d8"] and "JUDGED gate PASS over 12 judged handoffs" in vals["d8"]
    assert f"run at `{RP._git_ro('rev-parse', 'HEAD')[:7]}+smoke`" in vals["d8"]
    assert "handoff" in vals["d31_rows"]
    assert "P-199 (1): all 4 tours that ran count" in vals["run_summary"] and "core 28151-28160: 3 tours" in \
        vals["run_summary"]
    assert lst["suggested_fill"]["c2c_d42_fires"] == resumed["h_round2"]["fill_c2c_d42_fires"]
    out = (tmp_path / "o.md").read_text(encoding="utf-8")
    assert "⟦FILL: c2c_d42_fires" in out                          # FILL markers are never touched


def test_fill_helper_refuses_output_in_pilot_r2(tmp_path):
    F = _fill()
    with pytest.raises(F.Refusal):
        F.check_out_path(F.PILOT_R2_DIR / "x.md", tmp_path / "cand.md")


def test_live_pr2_partial_read_only():
    """The PR2 pilot folder of this working tree, if it exists (the main tree while or after the pilot runs): the
    report runs on whatever is there and changes nothing in it (every file under pilot_r2/ compared before and after,
    size, mtime and SHA-256). Files already there when the test starts are allowed, e.g. the kept verdict.py re-judge's
    verdict_runs/ at the freeze (freeze rehearsal 2026-12-19, finding F2)."""
    res = RP.PILOT_R2 / "run" / "results"
    if not (res / "MANIFEST.json").exists():
        pytest.skip("no PR2 manifest in this working tree")
    before = snapshot(RP.PILOT_R2)
    rep = RP.build_report(res, name="_t_live_pr2", ledger=False, carry_slip=False)
    assert rep["pilot"]["label"] == "PR2" and rep["status"]["n_trials"] == 10
    assert rep["status"]["run_state"]["state"] in ("INCOMPLETE", "COMPLETE")
    assert "error" not in rep["h_round2"]
    assert snapshot(RP.PILOT_R2) == before and not list(RP.PILOT_R2.rglob("__pycache__"))


def test_no_mujoco_imported():
    assert "mujoco" not in sys.modules
