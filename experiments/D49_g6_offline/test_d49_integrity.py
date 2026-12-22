"""D49 G6 run integrity (review R1, R3; UNSCORED): mutated run folders built with the FAKE executor (replays committed
D10 records; no simulation). Each test changes one thing in a copy of a clean folder and expects the run-level status
INVALID with the named cause; the clean folder has no integrity problem. Does not read any pilot_r2 file."""
from __future__ import annotations

import ast
import json
import os
import shutil

import pytest

import d49_readonly as RO
import g6_exec as X
import g6_fake_executor as F
import d49_relog_testsupport as RELOG
import g6_integrity as GI
import g6_runner as RN

R4 = X.R4
DEV = {t: int(t[1:]) for t in ("s28145", "s28147")}        # s28145 replays a passing tour, s28147 a SAFE_STOP
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}


def clean_git(*args):
    return ""


@pytest.fixture(scope="module")
def clean_run(tmp_path_factory):
    d = tmp_path_factory.mktemp("g6int")
    doc, src = F.d10_fixture_trials(d / "plans", DEV, 500000)
    doc2, info = X.load_g6_trials(doc, base=d / "plans")
    out = d / "run"
    X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(src), code=CODE,
              log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
              find_workers=lambda o: [], load_retry_sleep_s=0.0)
    return d, doc, src, out


@pytest.fixture
def run(clean_run, tmp_path):
    """A private copy of the clean folder and its plans (so a test may change either)."""
    d, doc, src, out = clean_run
    shutil.copytree(d / "plans", tmp_path / "plans")
    shutil.copytree(out, tmp_path / "run")
    return tmp_path / "plans", json.loads(json.dumps(doc)), tmp_path / "run"


def check(run, **kw):
    plans, doc, out = run
    kw.setdefault("registered", doc)
    kw.setdefault("code", CODE)
    kw.setdefault("git", clean_git)
    return GI.integrity(out, plan_root=plans, **kw)


def tid(run, i):
    return run[1]["trials"][i]["tid"]


def rewrite_record(out, t, fn, exp="G6fake"):
    """Change a record and update its ledger line and (REVIEW2 C1) its registry record line, so that the bookkeeping
    stays consistent and only the change itself can make the run INVALID."""
    p = out / exp / f"{t}.json"
    rec = json.loads(p.read_text())
    fn(rec)
    data = json.dumps(rec, sort_keys=True).encode()
    os.chmod(p, 0o644)
    p.write_bytes(data)
    lp = out / R4.LEDGER
    lines = R4.read_lines(lp)
    for x in lines:
        if x["tid"] == t:
            x["sha256"] = R4._sha(data)
    os.chmod(lp, 0o644)
    lp.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))
    RELOG.relog(out)                    # REVIEW2 C1: the registry's record line too (TEST SUPPORT, d49_relog_testsupport)


def assert_invalid(res, needle):
    status, probs = res[0], res[1]
    assert status == "INVALID", probs
    assert any(needle in p for p in probs), probs


# ----------------------------------------------------------------------------------------------- clean baseline
def test_clean_folder_has_no_integrity_problem(run):
    status, probs, man, recs = check(run)
    assert (status, probs) == (None, []) and len(recs) == 2 and man["gate"] == "G6"
    v = X.run_verdict(run[2], trials=run[1], plan_root=run[0], code=CODE, git=clean_git)
    assert v["integrity_status"] is None and v["integrity_problems"] == []
    assert v["aggregate"]["status"] == "REPORTED" and v["aggregate"]["k_success"] == 1


def test_integrity_module_is_independent_of_runner_and_executor():
    """R8: the verdict-side integrity step imports neither the G6 runner (g6_exec) nor the G4 runner (run.py) nor the
    executor; it reuses G4 integrity.py (which imports neither) read-only."""
    tree = ast.parse((RO.HERE / "g6_integrity.py").read_text(encoding="utf-8"))
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not imported & {"g6_exec", "g6_runner", "g6_fake_executor", "seq_tour", "run"}, imported
    calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert "g4_runner" not in calls and "g4_integrity" in calls
    assert GI.TRIAL_FIELDS == RN.TRIAL_FIELDS
    assert set(GI.CONFIG_REQUIRED) == set(RN.CONFIG_REQUIRED) | set(X.G6_CONFIG_REQUIRED)
    assert GI.MAX_STARTS == R4.MAX_STARTS and GI.CODE_FILES == X.CODE_FILES


# ------------------------------------------------------------------------------------- G4 bookkeeping causes
def test_no_manifest_and_unparsable_manifest(run):
    (run[2] / R4.MANIFEST).unlink()
    assert check(run)[:2] == ("INVALID", ["no manifest"])


def test_foreign_file_and_temporary_file(run):
    (run[2] / "G6fake" / "stray.txt").write_text("x")
    assert_invalid(check(run), "foreign file: G6fake/stray.txt")


def test_record_changed_after_ledger(run):
    p = run[2] / "G6fake" / f"{tid(run, 0)}.json"
    os.chmod(p, 0o644)
    p.write_bytes(p.read_bytes().replace(b'"hold"', b'"hold" ', 1))
    assert_invalid(check(run), "ledger SHA-256 differs")


def test_starts_chain_broken(run):
    sp = run[2] / R4.STARTS
    os.chmod(sp, 0o644)
    line = json.loads(sp.read_text().splitlines()[0])
    line["manifest_sha256"] = "0" * 64                     # an edited manifest would not match its start line
    sp.write_text(json.dumps(line, sort_keys=True) + "\n")
    assert_invalid(check(run), "manifest_sha256")


def test_more_than_max_starts(run):
    sp = run[2] / R4.STARTS
    os.chmod(sp, 0o644)
    line = sp.read_text().splitlines()[0]
    sp.write_text("\n".join([line] * (GI.MAX_STARTS + 1)) + "\n")
    assert_invalid(check(run), f"at most {GI.MAX_STARTS} are allowed")


# ----------------------------------------------------------------------------------- manifest / registration
def test_no_registered_list_is_invalid(run):
    assert_invalid(check(run, registered=None), "no registered trial list given")


def test_trial_list_differs_from_registered(run):
    reg = json.loads(json.dumps(run[1]))
    reg["trials"][1]["hold"] = "c1" if reg["trials"][1]["hold"] == "straddle" else "straddle"
    assert_invalid(check(run, registered=reg), "manifest trial list differs from the registered")


def test_config_and_skipped_draws_differ_from_registered(run):
    reg = json.loads(json.dumps(run[1]))
    reg["config"]["compute_cap_h"] = 1.0
    reg["skipped_draws"] = [{"seed": 1, "r": 0, "reason": "compile_failure"}]
    res = check(run, registered=reg)
    assert_invalid(res, "manifest config differs")
    assert_invalid(res, "manifest skipped_draws differs")


def test_manifest_gate_and_mode(run):
    reg = json.loads(json.dumps(run[1]))
    reg["mode"] = "scored"
    assert_invalid(check(run, registered=reg), "registered list mode")


# ------------------------------------------------------------------------------------------ code and frozen paths
def test_frozen_path_drift_and_dirt(run):
    def git(*a):
        return "experiments/D28_g4_planner/seq_tour.py" if a[0] in ("diff", "status") else ""
    res = check(run, git=git)
    assert_invalid(res, "frozen paths differ between the manifest commit and HEAD")
    assert_invalid(res, "frozen paths have uncommitted changes")


def test_git_unreadable_is_invalid(run):
    def git(*a):
        raise OSError("no git")
    assert_invalid(check(run, git=git), "cannot verify the frozen code")


def test_manifest_frozen_path_list_differs_from_run_py(run):
    assert_invalid(check(run, frozen_paths=["x.py"]), "manifest frozen paths differ from run.py FROZEN_PATHS")


def test_d49_code_changed_since_the_manifest(run):
    assert_invalid(check(run, code={**CODE, "experiments/D49_g6_offline/g6_exec.py": "1" * 64}),
                   "D49 code differs from the manifest")


def test_compiled_plan_and_plan_spec_changed(run):
    t = run[1]["trials"][0]
    for f in (t["plan"], t["plan_spec"]):
        p = run[0] / f
        p.write_bytes(p.read_bytes() + b" ")
    res = check(run)
    assert_invalid(res, "plan SHA-256 differs from the manifest")
    assert_invalid(res, "plan spec SHA-256 differs from the manifest")


# ------------------------------------------------------------------------------------------- record-level causes
def test_stored_pass_is_invalid(run):
    rewrite_record(run[2], tid(run, 0), lambda r: r.update({"pass": True}))
    assert_invalid(check(run), "stored pass")


def test_hidden_reset_is_invalid(run):
    def second_start(r):
        r["phases"] = {**r["phases"], "H0#2": dict(next(iter(r["phases"].values())))}
        r["g6"]["execution_order"]["phases"].append("H0#2")     # listed by the writer (review IR-11)
    rewrite_record(run[2], tid(run, 0), second_start)
    assert_invalid(check(run), "H3")
    assert_invalid(check(run), "5.1 hidden-reset")


def test_record_format_problems_are_invalid_ir11(run):
    """Review IR-11: a phase missing from g6.execution_order, or a record without the order block (old format), makes
    the run INVALID with the format reason; H3 is not judged from JSON key order."""
    rewrite_record(run[2], tid(run, 0), lambda r: r["phases"].update({"H0#2": dict(r["phases"]["H0"])}))
    res = check(run)
    assert_invalid(res, "record format")
    assert not any("H3" in str(p) for p in res[1])


def test_old_format_record_is_invalid_ir11(run):
    rewrite_record(run[2], tid(run, 0), lambda r: r["g6"].pop("execution_order"))
    res = check(run)
    assert_invalid(res, "g6.execution_order missing")


def test_edit_audit_violation_is_invalid(run):
    rewrite_record(run[2], tid(run, 0), lambda r: r.update({"audit_violations": [{"kind": "qpos write"}]}))
    assert_invalid(check(run), "5.1 edit-audit")


def _flagged_not_invalid(run, t, failure_id):
    """Decision G-28 / G-26 option (c) (P-202): a cube-state discontinuity fails that solve and flags the run for
    review; the run itself stays scored (no run-level cause)."""
    st, probs, _m, _r = check(run)
    assert st is None and probs == [], probs
    plans, doc, out = run
    v = X.run_verdict(out, trials=doc, plan_root=plans, code=CODE, git=clean_git)
    assert v["integrity_status"] is None and v["aggregate"]["status"] == "REPORTED"
    assert v["trials"][t]["pass"] is False and failure_id in v["trials"][t]["failure_ids"]
    sd = v["state_discontinuities"]
    assert [r["tid"] for r in sd["trials"]] == [t] and sd["flag_for_review"] is True
    assert sd["rule"] == "fail_solve_and_flag" and "never a verdict change" in sd["statement"]
    return v


def test_cube_state_discontinuity_fails_the_solve_and_flags_the_run(run):
    C = RO.criteria()

    def jump(r):
        ents = C.turn_entries(r)
        first, last = ents[0][3]["move"], ents[-1][3]["move"]
        last["observed_state"] = json.loads(json.dumps(first["observed_state"]))
    rewrite_record(run[2], tid(run, 0), jump)
    _flagged_not_invalid(run, tid(run, 0), "5.2 state")


def test_final_state_discontinuity_fails_the_solve_and_flags_the_run(run):
    C = RO.criteria()

    def jump(r):
        r["final_observed_state"] = json.loads(json.dumps(C.turn_entries(r)[0][3]["move"]["observed_state"]))
    rewrite_record(run[2], tid(run, 0), jump)
    v = _flagged_not_invalid(run, tid(run, 0), "5.4 final-state")
    assert any("at the end" in w for w in v["state_discontinuities"]["trials"][0]["where"])


def test_discontinuity_rule_is_decided_option_c():
    """P-202 (2026-12-19): G-28 / G-26 option (c). The strict option stays selectable only as a named alternative."""
    assert GI.H3_DISCONTINUITY_RULE == "fail_solve_and_flag" and GI.H3_DISCONTINUITY_RULE in GI.H3_DISCONTINUITY_RULES
    assert GI.PATHS_DISAGREE_RULE == "invalid_run"          # a genuine cubie / facelet disagreement (code fault)
    assert GI.state_discontinuities({"turn_logs": {}}) == []


def test_discontinuity_under_the_old_strict_option_still_voids(run, monkeypatch):
    """The superseded option a stays a working alternative (so the decision is a constant, not a code path)."""
    monkeypatch.setattr(GI, "H3_DISCONTINUITY_RULE", "invalid_run")
    rewrite_record(run[2], tid(run, 0), _slip)
    assert_invalid(check(run), "cube-state discontinuity")


def test_paths_disagree_makes_the_run_invalid(run, monkeypatch):
    real = GI.V.colour_block

    def fake(rec, trial=None):
        out = real(rec, trial)
        return {**out, "status": "PATHS_DISAGREE"} if rec.get("trial_id") == run[1]["trials"][0]["tid"] else out
    monkeypatch.setattr(GI.V, "colour_block", fake)
    assert GI.PATHS_DISAGREE_RULE == "invalid_run"
    assert_invalid(check(run), "PATHS_DISAGREE")


def test_p204_c_paths_disagree_stays_run_invalid_decided(run, monkeypatch):
    """P-204 (4)(c), 2026-12-19: a disagreement between the scorer's own colour paths (cubie vs facelets) keeps making
    the run INVALID (a code fault, not a physical event); no k/N is reported. The constant says it is decided."""
    assert GI.PATHS_DISAGREE_RULE == "invalid_run" and GI.PATHS_DISAGREE_RULE in GI.PATHS_DISAGREE_RULES
    src = (RO.HERE / "g6_integrity.py").read_text(encoding="utf-8")
    assert any(line.startswith('PATHS_DISAGREE_RULE = "invalid_run"') and "P-204 (4)(c) DECIDED" in line
               for line in src.splitlines())
    real = GI.V.colour_block

    def fake(rec, trial=None):
        out = real(rec, trial)
        return {**out, "status": "PATHS_DISAGREE"} if rec.get("trial_id") == run[1]["trials"][0]["tid"] else out
    monkeypatch.setattr(GI.V, "colour_block", fake)
    v = X.run_verdict(run[2], trials=run[1], plan_root=run[0], code=CODE, git=clean_git)
    assert v["integrity_status"] == "INVALID" and v["aggregate"]["status"] == "INVALID"
    assert "solve_success" not in v["aggregate"]


def test_rerun_required_when_checks_do_not_reproduce(run, monkeypatch):
    calls = []
    real = GI.integrity

    def flaky(*a, **kw):
        calls.append(1)
        s = real(*a, **kw)
        return s if len(calls) == 1 else ("INVALID", ["transient"], s[2], s[3])
    monkeypatch.setattr(GI, "integrity", flaky)
    res = GI.check_reproduced(run[2], registered=run[1], plan_root=run[0], code=CODE, git=clean_git)
    assert res["status"] == "RERUN_REQUIRED" and not res["reproduced"]


def test_run_verdict_reports_invalid_over_the_solve_results(run):
    (run[2] / "G6fake" / "stray.txt").write_text("x")
    v = X.run_verdict(run[2], trials=run[1], plan_root=run[0], code=CODE, git=clean_git)
    assert v["integrity_status"] == "INVALID" and v["aggregate"]["status"] == "INVALID"
    assert "solve_success" not in v["aggregate"]          # no k/N is reported for an INVALID run

# ------------------------------------------------------------------------------- R3: record bound to its trial
@pytest.mark.parametrize("change, needle", [
    (lambda r: r.update(seed=r["seed"] + 1), "tour ['seed'] missing or != the manifest trial's"),
    (lambda r: r.pop("seed"), "tour ['seed'] missing or != the manifest trial's"),
    (lambda r: r.update(hold="straddle" if r["hold"] == "c1" else "c1"), "tour ['hold'] missing or !="),
    (lambda r: r.update(plan_sha256="0" * 64), "metadata differs from the manifest"),
    (lambda r: r["g6"].update(plan_sha256="0" * 64), "g6 block ['plan_sha256'] != the manifest trial's"),
    (lambda r: r["g6"].update(plan_spec_sha256="0" * 64), "g6 block ['plan_spec_sha256']"),
    (lambda r: r["g6"].update(trial_seed=r["g6"]["trial_seed"] + 1), "g6 block ['trial_seed']"),
    # RS-1 (found by the independent re-scorer, eighth session): the registered scramble MOVES are bound too, not
    # only the scramble cubie state (the docstring listed "scramble"; the code compared the cubie only)
    (lambda r: r["g6"]["scramble"].update(moves="U"), "g6 block ['scramble'] != the manifest trial's"),
    (lambda r: r.update(ops=r["ops"][:-1]), "ops differ from the manifest's hashed plan"),
    (lambda r: r.update(plan="/elsewhere/other_plan.json"), "is not the manifest's"),
    (lambda r: r.update(fault={"id": "TF1", "op": 3, "op_kind": "b_receive"}), "(B2): fault"),
])
def test_record_must_carry_its_manifest_trial(run, change, needle):
    rewrite_record(run[2], tid(run, 0), change)
    assert_invalid(check(run), needle)


def test_g6_block_bound_even_for_a_harness_exception_record(run):
    """A harness-exception record has no tour fields (exempt from seed / hold / ops binding) but its g6 block, written
    by the runner from the manifest, is still bound."""
    def exc(r):
        for f in ("seed", "hold", "ops", "plan", "fault"):
            r.pop(f, None)
        r["harness_exception"] = "Traceback: fake"
    rewrite_record(run[2], tid(run, 1), exc)
    res = check(run)
    assert res[:2] == (None, []), res[1]
    rewrite_record(run[2], tid(run, 1), lambda r: r["g6"].update(draw_seed=1))
    assert_invalid(check(run), "g6 block ['draw_seed']")


# ------------------------------------------------------------------------------------- R2: BEGUN.txt integrity
def test_begun_log_written_and_checked(run):
    lines = R4.read_lines(run[2] / GI.BEGUN)
    assert [(x["start"], x["tid"]) for x in lines] == [(1, tid(run, 0)), (1, tid(run, 1))]


def test_record_without_a_begun_line_is_invalid(run):
    (run[2] / GI.BEGUN).unlink()
    assert_invalid(check(run), "has no BEGUN.txt line")


def test_begun_log_edited_is_invalid(run):
    bp = run[2] / GI.BEGUN
    os.chmod(bp, 0o644)
    raw = bp.read_text().splitlines()
    first = json.loads(raw[0])
    first["time"] = "2000-01-01T00:00:00Z"
    bp.write_text(json.dumps(first, sort_keys=True) + "\n" + raw[1] + "\n")
    assert_invalid(check(run), "hash chain broken")


def test_begun_line_for_a_foreign_trial_is_invalid(run):
    bp = run[2] / GI.BEGUN
    os.chmod(bp, 0o644)
    R4._append_line(bp, {"start": 1, "exp": "G6fake", "tid": "other", "time": "t",
                         "prev_begun_sha256": R4._sha(bp.read_bytes())})
    assert_invalid(check(run), "is not a manifest trial")


# --------------------------------------------------------------------------- R4: skipped draws checked by code
def test_compile_summary_changed_after_the_run_is_invalid(run):
    p = run[0] / run[1]["compile_summaries"][0]["path"]
    p.write_bytes(p.read_bytes() + b" ")
    assert_invalid(check(run), "skipped-draw rule (R4): compile summary SHA-256 differs")


def test_registered_skipped_draws_must_match_the_manifest(run):
    reg = json.loads(json.dumps(run[1]))
    reg["compile_summaries"] = []
    assert_invalid(check(run, registered=reg), "manifest compile_summaries differs")


# ------------------------------------------------------------------------------------ review R7, R9, R10 (item 2)
def test_declared_hold_is_a_scored_integrity_cause():
    trials = [{"exp": "e", "tid": "a", "seed": 34000, "hold": "straddle"}, {"exp": "e", "tid": "b", "seed": 34001,
                                                                            "hold": "c1"}]
    assert GI.declared_hold_problems(trials) == ["trial e/a: hold straddle != c1 (declared hold, R7)"]
    assert GI.DECLARED_HOLD == RN.DECLARED_HOLD == "c1" and RN.DECLARED_HOLD in R4.HOLDS   # one rule in both modules


def test_verdict_runs_kept_in_exclusive_create_mode(run):
    a = X.run_verdict(run[2], trials=run[1], plan_root=run[0], code=CODE, git=clean_git, keep=True)
    b = X.run_verdict(run[2], trials=run[1], plan_root=run[0], code=CODE, git=clean_git, keep=True)
    kept = sorted((run[2].parent / "verdict_runs").iterdir())
    assert len(kept) == 4 and a["kept"] != b["kept"]


def test_verdict_is_never_final_while_items_are_unresolved(run):
    v = X.run_verdict(run[2], trials=run[1], plan_root=run[0], code=CODE, git=clean_git)
    assert v["final"] is False and any("R10" in u for u in v["unresolved"]) and any("G6_FROZEN" in u
                                                                                 for u in v["unresolved"])


# ------------------------------------------------------------------------------------------ review IR-2 (tenth session)
def _exec(out, plans, doc, src, **kw):
    doc2, info = X.load_g6_trials(doc, base=plans)
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(src), code=CODE,
                     log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
                     find_workers=lambda o: [], load_retry_sleep_s=0.0, **kw)


def test_registered_list_sha256_ignores_layout_and_runner_fields(run):
    plans, doc, out = run
    h = GI.registered_list_sha256(doc)
    doc2, _info = X.load_g6_trials(doc, base=plans)                 # adds plan_hashes
    assert GI.registered_list_sha256(doc2) == h == GI.registered_list_sha256(json.loads(json.dumps(doc, indent=3)))
    assert GI.registered_list_sha256(json.loads((out / R4.MANIFEST).read_text())) == h     # the manifest copy
    doc3 = json.loads(json.dumps(doc))
    doc3["trials"][0]["hold"] = "straddle" if doc3["trials"][0]["hold"] == "c1" else "c1"
    assert GI.registered_list_sha256(doc3) != h


def test_pin_mismatch_is_invalid_and_scored_needs_a_pin(run):
    plans, doc, out = run
    h = GI.registered_list_sha256(doc)
    assert check(run, pinned_sha256=h)[0] is None
    assert_invalid(check(run, pinned_sha256="0" * 64), "not a pinned registered list")
    assert GI.pin_problems(h, "smoke", None) == []
    assert GI.REGISTERED_LIST_SHA256 == () and GI.pin_problems(h, "scored", None)      # nothing frozen: scored fails


def test_second_attempt_invalid_and_both_verdicts_state_both(clean_run, tmp_path):
    """IR-2 (mirrors G4 P-188 D-6 a): attempt 2 over the same registered list is INVALID; attempt 1 stays the result
    and its verdict names attempt 2; both are listed in each verdict."""
    d, doc, src, out = clean_run
    plans = tmp_path / "plans"
    shutil.copytree(d / "plans", plans)
    shutil.copytree(out, tmp_path / "run1")
    _exec(tmp_path / "run2", plans, doc, src)
    v1 = X.run_verdict(tmp_path / "run1", trials=doc, plan_root=plans, code=CODE, git=clean_git)
    v2 = X.run_verdict(tmp_path / "run2", trials=doc, plan_root=plans, code=CODE, git=clean_git)
    assert v1["integrity_status"] is None and v1["aggregate"]["status"] == "REPORTED"
    assert v2["aggregate"]["status"] == "INVALID" and any("repeat attempt 2 of 2" in p for p in v2["integrity_problems"])
    for v, k in ((v1, 1), (v2, 2)):
        ra = v["run_attempts"]
        assert ra["count"] == 2 and ra["ordinal"] == k and [r["this"] for r in ra["attempts"]] == [k == 1, k == 2]
        assert f"attempt {k} of 2" in ra["statement"]
    assert "result of record" in v1["run_attempts"]["statement"]


def test_undeclared_folder_and_broken_registry_are_invalid(run):
    plans, doc, out = run
    reg = GI.registry_path(plans)
    lines = reg.read_text(encoding="utf-8").splitlines(keepends=True)
    assert len(lines) == 1 + len(doc["trials"])                       # the declaration + one record line each (C1)
    assert [i for i, x in enumerate(lines) if "registered_list_sha256" in json.loads(x)] == [0]
    reg.write_text("", encoding="utf-8")                              # the declaration removed
    assert_invalid(check(run), "not declared in the attempt registry")
    obj = json.loads(lines[0])
    obj["folder"] = "/elsewhere"                                      # declaration edited: chain still holds (line 1)
    reg.write_text(json.dumps(obj, sort_keys=True) + "\n", encoding="utf-8")
    assert_invalid(check(run), "attempt registry rewritten")          # review F2: the STARTS line 1 anchor
    assert_invalid(check(run), "no longer match the head")            # review F2: the heads file
    reg.write_text("".join(lines), encoding="utf-8")
    assert check(run)[0] is None                                      # restored byte for byte: valid again
    reg.write_text(lines[0] + json.dumps({"seq": 2, "prev_attempt_sha256": "x"}) + "\n", encoding="utf-8")
    assert_invalid(check(run), "hash chain broken")


def test_folder_without_attempt_id_is_invalid(run):
    plans, doc, out = run
    sp = out / R4.STARTS
    st = R4.read_lines(sp)
    st[0].pop("attempt_id")
    os.chmod(sp, 0o644)
    sp.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in st))
    assert any("no attempt id" in p for p in check(run)[1])


def test_scored_repeat_first_start_is_refused():
    lines = [{"registered_list_sha256": "a" * 64, "folder": "/runs/1"}]
    assert GI.attempt_start_problems(lines, "a" * 64, "scored") and not GI.attempt_start_problems(lines, "b" * 64,
                                                                                                    "scored")
    assert GI.attempt_start_problems(lines, "a" * 64, "smoke") == []       # smoke: declared, then INVALID as a repeat
    assert GI.REPEAT_ATTEMPT_RULE in GI.REPEAT_ATTEMPT_RULES


def test_g30_decided_every_attempt_declared_and_reported_never_best_of():
    """Decision G-30 (P-202, 2026-12-19, option a = G4 P-188 D-6 a): the registry already does exactly this, so the
    constants are the decided values (not placeholders): every first start is declared; a scored re-attempt over the
    same list is refused (a re-attempt needs a new revision and a fresh registered sub-block); any later folder over
    the list (smoke) is INVALID as a result and is listed beside the first, which stays the result of record."""
    assert GI.REPEAT_ATTEMPT_RULES == ("invalid_repeat",) and GI.REPEAT_ATTEMPT_RULE == "invalid_repeat"
    assert GI.SCORED_REPEAT_START_RULE == "refuse"
    one = [{"registered_list_sha256": "a" * 64, "folder": "/runs/1"}]
    assert "new revision" in GI.attempt_start_problems(one, "a" * 64, "scored")[0]


# ------------------------------------------------------------------------------- review IR-4, IR-13 (tenth session)
def _slip(rec):
    """An unobserved quarter turn after the last observed move (the IR-4 probe's scenario)."""
    from rubiknetic.cube_logic import SOLVED, parse
    from rubiknetic.g6.cube import cubie_record
    obs = [((tl.get("move") or {}).get("observed_move")) for tl in rec["turn_logs"].values()]
    rec["final_observed_state"] = cubie_record(SOLVED.apply_all(parse(" ".join(obs) + " U")))


def test_unobserved_slip_is_one_event_a_failed_solve_and_a_review_flag(run):
    """IR-4, decided by G-28 / G-26 option (c) (P-202): the slip is reported once, as a cube-state discontinuity (the
    recolouring status says STATE_DISCONTINUITY, not PATHS_DISAGREE), the solve fails, the run is scored and flagged
    for review; the flag triggers a root-cause analysis and never changes the verdict."""
    plans, doc, out = run
    t = tid(run, 0)
    rewrite_record(out, t, _slip)
    st, probs, _m, recs = check(run)
    assert st is None and probs == [], probs
    assert GI.V.colour_block(recs[(doc["trials"][0]["exp"], t)])["status"] == "STATE_DISCONTINUITY"
    v = X.run_verdict(out, trials=doc, plan_root=plans, code=CODE, git=clean_git)
    sd = v["state_discontinuities"]
    assert [r["tid"] for r in sd["trials"]] == [t] and sd["rule"] == "fail_solve_and_flag"
    assert sd["flag_for_review"] is True
    for needle in ("slip", "fails", "flagged for review", "never a verdict change", "positive audit evidence"):
        assert needle in sd["statement"], needle
    assert v["trials"][t]["pass"] is False and v["aggregate"]["status"] == "REPORTED"


def test_clean_run_states_no_discontinuity(run):
    plans, doc, out = run
    v = X.run_verdict(out, trials=doc, plan_root=plans, code=CODE, git=clean_git)
    assert v["state_discontinuities"] == {"trials": [], "rule": "fail_solve_and_flag", "flag_for_review": False,
                                          "statement": None}
    assert v["h1"] == {"inverse_of_g4_draw": [{"tid": tid(run, 0), "attempts": 1, "earlier_interrupted_attempts": 0}]}


def test_every_verdict_carries_the_g31_gate_statement(run):
    """G-31 (P-202): the primary and the combined verdict both state that this design does not meet G6 as written."""
    import g6_combined as GC
    from rubiknetic.g6 import recolour as RCL
    plans, doc, out = run
    v = GC.combined_verdict(out, doc, plans, code=CODE, git=clean_git)
    assert v["primary"]["g6_gate_statement"] == v["g6_gate_statement"] == RCL.REPORT_WORDING["gate_status"]
    assert "does NOT meet" in v["g6_gate_statement"]


def test_hidden_reset_in_an_aborted_record_with_tour_data_is_invalid(run):
    """IR-13: a record flagged aborted / harness_error but carrying tour data is checked for H3."""
    def f(r):
        r["aborted"] = True
        r["phases"] = {**r["phases"], "H0#2": dict(next(iter(r["phases"].values())))}
        r["g6"]["execution_order"]["phases"].append("H0#2")
    rewrite_record(run[2], tid(run, 0), f)
    assert_invalid(check(run), "H3 violation")
    assert GI.no_tour_data({"harness_exception": "x", "phases": {"H0": {}}}) and GI.no_tour_data({"aborted": True})
    assert not GI.no_tour_data({"aborted": True, "phases": {"H0": {}}})
