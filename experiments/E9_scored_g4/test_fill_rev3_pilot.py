"""Tests for fill_rev3_pilot.py (synthetic D36 report JSON only; no simulation, no MuJoCo, no git).

Run (WSL, repo root):
  python -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf experiments/E9_scored_g4/test_fill_rev3_pilot.py
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("fill_rev3_pilot", HERE / "fill_rev3_pilot.py")
F = importlib.util.module_from_spec(_spec)
sys.modules["fill_rev3_pilot"] = F
_spec.loader.exec_module(F)

IDS = [f"D10/s{s}" for s in range(28145, 28151)]
MODEL = [8820.0, 11805.0, 9945.0, 10695.0, 8820.0, 9570.0]          # 375 s per handoff/reorient, 470 s per turn
PEAK = [900.0, 1100.5, 1250.0, 1010.0, 980.0, 1120.0]


def report(state="COMPLETE") -> dict:
    """A synthetic D36 report in report.py's layout (field names as build_report writes them)."""
    present = state == "COMPLETE"
    n = 6 if present else 0
    a_rows = [{"id": i, "present": present, "ledgered": present, "record_error": None,
               **({"kind": "clean", "pass_": True, "n_failures": 0, "failure_ids": {}} if present else {})}
              for i in IDS]
    if present:
        a_rows[2].update(pass_=False, n_failures=2, failure_ids={"5.3 contacts": 1, "5.2 core-slip": 1})
    c_rows = [{"id": i, "present": present, "wall_model_s (brief, all planned ops)": m,
               **({"peak_rss_mb": p, "wall_s": m * 1.1, "sim_time_s": 300.0, "ops_completed": 20, "n_ops": 20}
                  if present else {})} for i, m, p in zip(IDS, MODEL, PEAK)]
    pk = max(PEAK) if present else None
    P = pk / 1024 if present else None
    g_rows = [{"id": i, "fault": None, "safe_stop": None, "retries": 0,
               "turns": [{"tag": "t1", "R2_fired": False, "jam_stop": False}] * 6} for i in IDS] if present else []
    if present:
        g_rows[1]["retries"] = 1
    return {
        "meta": {"tool": "experiments/D36_pilot_report/report.py", "generated_utc": "2026-12-13T00:00:00+00:00"},
        "status": {"n_trials": 6, "n_records": n, "n_ledgered": n,
                   "trials_without_record": [] if present else list(IDS),
                   "run_state": {"state": state, "why": f"{n} of 6 records, {n} ledgered; PILOT_DONE present"}},
        "a_verdict_criteria": {
            "judge_handoff_pose": None,
            "verdict": {"mode": "smoke", "status": "NOT PASSED" if present else "INCOMPLETE"},
            "per_trial": a_rows,
            "d8_summary_reported_only": {"n_handoffs": 30 if present else 0,
                                         "statuses": {"PASS": 30 if present else 0, "FAIL": 0, "NOT_CHECKABLE": 0},
                                         "max_translation_mm": 0.31 if present else None,
                                         "max_rotation_deg": 0.7 if present else None,
                                         "limits": {"translation_mm": 1.0, "rotation_deg": 2.0}}},
        "b_kill_resume": {
            "applicable": True, "n_starts": 2 if present else 1,
            "starts": [{"k": 1, "time": "2026-12-12T04:50:25+00:00", "head": "e3fa63bd6e673b7a" + "0" * 24,
                        "n_present": 0}]
            + ([{"k": 2, "time": "2026-12-12T08:00:00+00:00", "head": "e3fa63bd6e673b7a" + "0" * 24,
                 "n_present": 1}] if present else []),
            "interrupted_trials": [{"key": "D10/s28145", "reconciled_at_start": 2,
                                    "ledger_sha_equals_reconciled_sha": True, "in_present_list_of_resume": True,
                                    "re_run_on_resume": False,
                                    "orphans_of_this_key": [{"sha_equals_record": True}]}] if present else [],
            "orphans_moved_total": 1 if present else 0, "workers_stopped_total": 0,
            "records_without_ledger_line": [],
            "runner_checks_now": {"ledger_problems": [], "ledger_hash_problems": [], "foreign_files": [],
                                  "orphan_arrays": [], "plan_resume_if_resumed_now": {"problems": []}},
            "frozen_paths": {"manifest_commit": "e3fa63bd6e673b7a" + "0" * 24 + "+smoke", "n_frozen_paths": 52,
                             "runner_resume_check": "passed at starts [2]" if present else "no resume yet",
                             "refusals_in_logs": [], "head_now": "b8717e1" + "0" * 33,
                             "diff_by_head": {"e3fa63bd6e673b7a" + "0" * 24: [], "b8717e1" + "0" * 33: []},
                             "integrity_code_problems_now": []}},
        "c_resources": {"per_trial": c_rows, "peak_rss_mb_max": pk, "peak_rss_mb_all": PEAK if present else [],
                        "memory_rule_candidates_gb": {"P_gb": P, "a": F.mem_rule_a(P) if present else None,
                                                      "b": 1.5 * P if present else None, "c": 4.0}},
        "d_stand_contact": {
            "carries": [], "by_edge": {}, "stand_contact_outside_carries": [],
            "highlight": {"planned_uses_D33": {"seq_528146": 2, "seq_528147": 1},
                          "occurrences": [{"id": "D10/s28146", "op_index": 4, "executed": True,
                                           "robot_stand_total": 0},
                                          {"id": "D10/s28146", "op_index": 12, "executed": True,
                                           "robot_stand_total": 2},
                                          {"id": "D10/s28147", "op_index": 4, "executed": True,
                                           "robot_stand_total": 0}] if present else [],
                          "n_executed": 3 if present else 0, "n_robot_stand_contact": 1 if present else 0}},
        "e_carry_slip": {
            "carries": [{"id": "D10/s28146", "carry": 1, "d31_mm": 0.9, "static_over_rca_trigger": False},
                        {"id": "D10/s28146", "carry": 2, "d31_mm": 1.7, "static_over_rca_trigger": True}]
            if present else [],
            "errors": [], "rca_trigger_mm (D32 PROPOSAL, not approved)": 0.1,
            "summary": {"n_carries": 2 if present else 0, "d31_max_mm": 1.7 if present else None,
                        "end_max_mm": 1.5 if present else None, "static_after_carry_max_mm": 0.12 if present else None,
                        "n_static_over_trigger": 1 if present else 0, "segment_max_mm": 2.4 if present else None}},
        "f_d31_ledger": {"rows_with_source": [{"skill": "handoff", "sub": "all", "scope": "all recorded edges",
                                               "source": "D10_pilot", "n": 30, "k": 0, "wilson95": [0.0, 0.114]}]
                         if present else [],
                         "sequence_rows_with_source": [{"source": "D10_pilot"}] if present else [], "warnings": []},
        "g_labels_turns_oracle": {"per_trial": g_rows, "summary": {"n_records": n}},
    }


CAND = """# Title
> note with an example `⟦PILOT:<key> — <what>; from D36 report section x⟧` and `⟦OPEN: x⟧`
A ⟦PILOT:run_summary — summary; from D36 report sections a and b⟧.
B ⟦PILOT:mem_rule — P and threshold; from D36
  report section c⟧ and again ⟦PILOT:mem_rule — same⟧.
C ⟦FILL: field_presence — fields⟧ D ⟦FILL: post_pilot_changes — log⟧ E ⟦PILOT:bogus — x⟧ F ⟦PILOT: no key here⟧
G ⟦FILL: date⟧ H ⟦RESULT: N-R3-7 four-arm replay — x⟧ I ⟦PILOT:field_presence — old key⟧
""" + "".join(f"K{k} ⟦PILOT:{k} — v⟧\n" for k in ("starts", "rank8_stand", "d8", "carry", "wall", "frozen_checks",
                                                    "online_fires", "kill_resume", "d31_rows"))


@pytest.fixture
def files(tmp_path):
    cand = tmp_path / "cand.md"
    cand.write_text(CAND, encoding="utf-8")
    return tmp_path, cand


def write_report(tmp_path, rep, name="rep.json"):
    p = tmp_path / name
    p.write_text(json.dumps(rep), encoding="utf-8")
    return p


def run(tmp_path, cand, rep, *extra, out="out.md"):
    rp = write_report(tmp_path, rep)
    return F.main([str(rp), "--out", str(tmp_path / out), "--candidate", str(cand), *extra])


def test_complete_fills_every_mechanical_key(files):
    tmp, cand = files
    assert run(tmp, cand, report(), "--list-json", str(tmp / "l.json")) == 0
    out = (tmp / "out.md").read_text(encoding="utf-8")
    lst = json.loads((tmp / "l.json").read_text(encoding="utf-8"))
    assert {x["key"] for x in lst["filled"]} == {k for k, v in F.FIELDS.items() if v is not None}
    assert sorted((x["key"] or "") for x in lst["unfilled"]) == ["", "bogus", "field_presence"]
    assert all(v is not None for v in F.FIELDS.values())                  # every key is mechanical (review 1 NR5)
    reasons = {x["key"]: x["reason"] for x in lst["unfilled"]}
    assert reasons["bogus"].startswith("unknown key") and reasons[None] == "malformed marker"
    assert reasons["field_presence"].startswith("unknown key")            # a FILL marker since review 1 NR5
    assert "run state COMPLETE (6 of 6 records, 6 ledgered)" in out
    assert "5 of 6 records pass" in out and "[5.2 core-slip] x1, [5.3 contacts] x1" in out
    assert "6 of 6 tours completed every planned operation" in out
    p = 1250.0 / 1024
    assert f"P = {p:.3f} GB" in out and "`min_free_mem_gb` = 2.0 GB" in out and "D10/s28147" in out
    assert out.count("`min_free_mem_gb` = 2.0 GB") == 2                      # same key twice, same value
    assert "3 of 3 planned rank-8 carries executed; robot_stand contact in 1 of them" in out
    assert "D10/s28146 op 12: robot_stand 2" in out
    assert "30 handoffs: PASS 30 / FAIL 0 / NOT_CHECKABLE 0; max 0.310 mm / 0.70°" in out
    assert "0.900-1.700 mm" in out and "1 trip(s) (D10/s28146 carry 2" in out
    assert "start k=1 at `e3fa63b`, 2026-12-12T04:50:25+00:00; start k=2" in out
    assert "`e3fa63b` (start head): empty" in out and "`b8717e1` (HEAD at report time): empty" in out
    assert "A2/I1 retries 1 (in 1 tours); R2 fires 0 and `jam_stop` 0 over 36 turns; SAFE_STOP 0" in out
    assert "interrupted trial D10/s28145: reconciled at start 2" in out and "re-run on resume False" in out
    assert "handoff/all (all recorded edges): 0/30, Wilson 95 % [0.000, 0.114]" in out
    # untouched: OPEN, FILL, documentation examples, unfillable markers
    for keep in ("⟦FILL: date⟧", "⟦RESULT: N-R3-7 four-arm replay — x⟧",
                 "`⟦PILOT:<key> — <what>; from D36 report section x⟧`", "⟦FILL: field_presence — fields⟧",
                 "⟦FILL: post_pilot_changes — log⟧", "⟦PILOT:bogus — x⟧", "⟦PILOT: no key here⟧",
                 "⟦PILOT:field_presence — old key⟧"):
        assert keep in out
    assert "[DRAFT]" not in out and out.splitlines()[2].startswith("> **Filled** by `fill_rev3_pilot.py`")
    assert cand.read_text(encoding="utf-8") == CAND                           # candidate unchanged


def test_refuses_incomplete_without_draft(files, capsys):
    tmp, cand = files
    assert run(tmp, cand, report("INCOMPLETE")) == 2
    assert not (tmp / "out.md").exists()
    assert "P-188 O-2 needs COMPLETE" in capsys.readouterr().err


def test_refuses_missing_run_state(files):
    tmp, cand = files
    rep = report()
    del rep["status"]["run_state"]
    assert run(tmp, cand, rep) == 2 and not (tmp / "out.md").exists()


def test_run_state_as_plain_string_is_accepted(files):
    tmp, cand = files
    rep = report()
    rep["status"]["run_state"] = "COMPLETE"
    assert run(tmp, cand, rep) == 0
    assert "run state COMPLETE (6 of 6" in (tmp / "out.md").read_text(encoding="utf-8")


def test_draft_on_incomplete_stamps_and_lists(files):
    tmp, cand = files
    assert run(tmp, cand, report("INCOMPLETE"), "--draft", "--list-json", str(tmp / "l.json")) == 0
    out = (tmp / "out.md").read_text(encoding="utf-8")
    lst = json.loads((tmp / "l.json").read_text(encoding="utf-8"))
    assert "DRAFT fill, not for application" in out and "run state INCOMPLETE" in out
    filled = {x["key"] for x in lst["filled"]}
    assert filled == {"run_summary", "starts", "frozen_checks", "kill_resume"}
    for x in lst["filled"]:
        assert f"[DRAFT] {x['value']}" in out
    reasons = {x["key"]: x["reason"] for x in lst["unfilled"]}
    for k in ("rank8_stand", "d8", "carry", "wall", "mem_rule", "online_fires", "d31_rows"):
        assert "no pilot record" in reasons[k]


def test_mem_rule_refuses_when_a_record_lacks_peak_rss(files):
    tmp, cand = files
    rep = report()
    del rep["c_resources"]["per_trial"][3]["peak_rss_mb"]
    assert run(tmp, cand, rep, "--list-json", str(tmp / "l.json")) == 0
    lst = json.loads((tmp / "l.json").read_text(encoding="utf-8"))
    r = [x for x in lst["unfilled"] if x["key"] == "mem_rule"]
    assert len(r) == 2 and "D10/s28148" in r[0]["reason"] and "goes back to the user" in r[0]["reason"]
    assert "⟦PILOT:mem_rule — same⟧" in (tmp / "out.md").read_text(encoding="utf-8")


def test_mem_rule_rederives_candidate_a(files):
    tmp, cand = files
    rep = report()
    rep["c_resources"]["memory_rule_candidates_gb"]["a"] = 4.0
    assert run(tmp, cand, rep, "--list-json", str(tmp / "l.json")) == 0
    lst = json.loads((tmp / "l.json").read_text(encoding="utf-8"))
    assert any(x["key"] == "mem_rule" and "differs from" in x["reason"] for x in lst["unfilled"])


@pytest.mark.parametrize("p_gb,expect", [(0.5, 2.0), (1.3333, 2.0), (1.34, 2.5), (2.0, 3.0), (3.1, 5.0)])
def test_mem_rule_formula(p_gb, expect):
    assert F.mem_rule_a(p_gb) == expect


def test_bigger_peak_gives_rounded_threshold(files):
    tmp, cand = files
    rep = report()
    rep["c_resources"]["per_trial"][0]["peak_rss_mb"] = 2100.0
    rep["c_resources"]["peak_rss_mb_max"] = 2100.0
    P = 2100.0 / 1024
    rep["c_resources"]["memory_rule_candidates_gb"].update(P_gb=P, a=F.mem_rule_a(P))
    assert run(tmp, cand, rep) == 0
    assert "`min_free_mem_gb` = 3.5 GB" in (tmp / "out.md").read_text(encoding="utf-8")   # 1.5 x 2.05 = 3.08 -> 3.5


def test_section_error_is_listed_not_raised(files):
    tmp, cand = files
    rep = report()
    rep["e_carry_slip"] = {"error": "FileNotFoundError: robot MJCF absent"}
    rep["g_labels_turns_oracle"] = {"per_trial": "not a list"}                  # malformed shape
    assert run(tmp, cand, rep, "--list-json", str(tmp / "l.json")) == 0
    lst = json.loads((tmp / "l.json").read_text(encoding="utf-8"))
    reasons = {x["key"]: x["reason"] for x in lst["unfilled"]}
    assert "failed in D36" in reasons["carry"] and "MJCF" in reasons["carry"]
    assert "online_fires" in reasons


def test_safe_stop_and_a7d_are_counted(files):
    tmp, cand = files
    rep = report()
    rep["g_labels_turns_oracle"]["per_trial"][4]["safe_stop"] = {"reason": "A7d drop", "state": "UNKNOWN"}
    rep["g_labels_turns_oracle"]["per_trial"][5]["turns"] = [{"R2_fired": True, "jam_stop": True}]
    assert run(tmp, cand, rep) == 0
    out = (tmp / "out.md").read_text(encoding="utf-8")
    assert "R2 fires 1 and `jam_stop` 1 over 31 turns; SAFE_STOP 1 (D10/s28149: A7d drop)" in out
    assert "A7d drop stops 1" in out


def test_frozen_diff_files_are_listed(files):
    tmp, cand = files
    rep = report()
    rep["b_kill_resume"]["frozen_paths"]["diff_by_head"]["b8717e1" + "0" * 33] = ["experiments/x.py"]
    assert run(tmp, cand, rep) == 0
    assert "`b8717e1` (HEAD at report time): `experiments/x.py`" in (tmp / "out.md").read_text(encoding="utf-8")


def test_never_overwrites(files):
    tmp, cand = files
    assert run(tmp, cand, report(), out="cand.md") == 2                     # the candidate itself
    assert cand.read_text(encoding="utf-8") == CAND
    (tmp / "exists.md").write_text("keep", encoding="utf-8")
    assert run(tmp, cand, report(), out="exists.md") == 2
    assert (tmp / "exists.md").read_text(encoding="utf-8") == "keep"


def test_refuses_output_in_pilot_folder(files):
    tmp, cand = files
    with pytest.raises(F.Refusal):
        F.check_out_path(F.PILOT_DIR / "run" / "x.md", cand)


def test_real_candidate_keys_are_all_mapped():
    """Every PILOT marker of the committed candidate has a key, and every key has an entry in FIELDS."""
    text = F.CANDIDATE.read_text(encoding="utf-8")
    keys = [m.group("key") for m in F.MARKER.finditer(text) if not F.is_example(text, m.start())]
    assert keys and all(keys) and set(keys) <= set(F.FIELDS)
    # P-193 (2026-12-12): the two mem_rule markers were filled by hand with the recorded 2.0 GB; the other markers now
    # refer to the pre-freeze pilot of record (round 2), so 11 markers over 10 keys remain.
    assert len(keys) == 11 and len(set(keys)) == 10
    assert "mem_rule" not in keys
    stray = [m.group(0) for m in F.ANY_PILOT.finditer(text)
             if not F.MARKER.fullmatch(m.group(0)) and not F.is_example(text, m.start())]
    assert stray == []
    assert not re.search(r"⟦OPEN: (G-1|G-4|D-[1-6]|R3-79|X-[1-3])\b", text)   # decided by P-188


def test_real_candidate_placeholder_types_after_review1():
    """Review 1 NR5: no OPEN marker is left; the N-R3-7 result is a RESULT marker defined in the candidate note;
    field_presence and post_pilot_changes are FILL markers (filled by hand), not PILOT keys."""
    text = F.CANDIDATE.read_text(encoding="utf-8")
    body = [m for m in re.finditer(r"⟦(OPEN|RESULT|FILL|PILOT)[^⟧]*⟧", text) if not F.is_example(text, m.start())]
    kinds = [m.group(1) for m in body]
    assert "OPEN" not in kinds and kinds.count("RESULT") == 1
    assert "`⟦RESULT: <id> — <what>; source⟧`" in text and "`⟦OPEN: <id> — <options>; source⟧`" in text
    result = next(m.group(0) for m in body if m.group(1) == "RESULT")
    assert result.startswith("⟦RESULT: N-R3-7 four-arm replay —")
    fills = [m.group(0) for m in body if m.group(1) == "FILL"]
    assert sum(f.startswith("⟦FILL: field_presence —") for f in fills) == 1
    assert sum(f.startswith("⟦FILL: post_pilot_changes —") for f in fills) == 1
    assert "field_presence" not in F.FIELDS and "post_pilot_changes" not in F.FIELDS


def test_real_candidate_fills_from_synthetic_complete_report(tmp_path):
    rp = write_report(tmp_path, report())
    assert F.main([str(rp), "--out", str(tmp_path / "o.md"), "--list-json", str(tmp_path / "l.json")]) == 0
    lst = json.loads((tmp_path / "l.json").read_text(encoding="utf-8"))
    assert lst["unfilled"] == []
    assert len(lst["filled"]) == 11
    out = (tmp_path / "o.md").read_text(encoding="utf-8")
    assert len([m for m in F.MARKER.finditer(out) if not F.is_example(out, m.start())]) == 0


def test_fill_text_is_pure():
    rep = report()
    before = copy.deepcopy(rep)
    F.fill_text(CAND, rep)
    assert rep == before


# ---- round-2 (PR2) reports: D36 with section h (branch g4-pr2-report) ------------------------------------------------
def test_refuses_output_in_pilot_r2_folder(files):
    tmp, cand = files
    with pytest.raises(F.Refusal):
        F.check_out_path(F.PILOT_R2_DIR / "x.md", cand)


def test_d8_names_the_run_commit_and_judged_gate_when_present():
    rep = report()
    assert F.fill_d8(rep).endswith("reported only at `e3fa63b`)")          # D10-style report: text unchanged
    rep["meta"]["run_code_commit"] = "2276c247782d8b2cc96298f9b75b7ba79af4352c+smoke"
    rep["a_verdict_criteria"]["d8_judged_summary"] = {"gate": "PASS", "n_handoffs_judged": 30,
                                                      "n_handoffs_not_completed": 0}
    v = F.fill_d8(rep)
    assert "e3fa63b" not in v and v.endswith("JUDGED gate PASS over 30 judged handoffs, 0 not completed and not "
                                             "judged; run at `2276c24+smoke`)")


def test_rank8_zero_when_no_rank8_carry_is_planned():
    rep = report()
    rep["d_stand_contact"]["highlight"] = {"planned_uses_D33": {}, "occurrences": [], "n_executed": 0,
                                           "n_robot_stand_contact": 0, "n_records_joined": 10}
    assert F.fill_rank8_stand(rep) == ("0 rank-8 carries planned or executed in the 10 tours joined to their plans "
                                       "(plans compiled with the G-1 c gate); stand contact outside carries: 0 phase(s)")
    rep["d_stand_contact"]["highlight"]["n_records_joined"] = 0
    with pytest.raises(F.Unfillable):
        F.fill_rank8_stand(rep)


def test_run_summary_adds_p199_counting_and_suggested_fill():
    rep = report()
    assert "P-199" not in F.fill_run_summary(rep)                          # no section h: unchanged
    rep["h_round2"] = {"counting": {"rule": {"decided_by": "P-199 (1)", "core_seeds": [28151, 28160]},
                                    "all": {"n_tours": 11, "n_pass": 9}, "core": {"n_tours": 10, "n_pass": 8},
                                    "topup_seeds_in_trials": [28161]},
                       "fill_c2c_d42_fires": "over 11 records: ..."}
    v = F.fill_run_summary(rep)
    assert v.endswith("; P-199 (1): all 11 tours that ran count (9 pass); core 28151-28160: 10 tours, 8 pass; "
                      "top-up seeds run: 28161")
    assert F.suggested_fills(rep) == {"c2c_d42_fires": "over 11 records: ..."}
    assert F.suggested_fills(report()) == {}
