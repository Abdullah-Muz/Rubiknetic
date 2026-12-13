"""Tests of experiments/D36_pilot_report/report.py (run from the repo root, WSL):

    python -m pytest -q -p no:cacheprovider experiments/D36_pilot_report/test_report.py

Real records: the committed P-185 seq_tour records (experiments/D28_g4_planner/seq_dev/p185/regress and /faults).
Synthetic runner folder: built in this folder (_fixture_tmp/, removed afterwards) by E9_scored_g4/run.py's OWN
execute() (in_process=True, the unit-test path run.py provides) with a stand-in executor that returns those committed
P-185 records and their arrays instead of simulating. Start 1 is killed by run.py's own stop mechanism at
--stop-point after_link (record linked, no ledger line, temporary hard link left), exactly as run_pilot.sh does; start
2 resumes (orphan moved, ledger reconciled, a fake leftover worker 'stopped'). Logs are written in the format of
run.py's prints plus run_pilot.sh's 'startN exit X' lines (synthetic text). No physics, no MuJoCo.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report as RP  # noqa: E402

REPO = RP.REPO
P185 = REPO / "experiments" / "D28_g4_planner" / "seq_dev" / "p185"
COMPILED = "experiments/D28_g4_planner/results/compiled"
FAKE_PID = 2 ** 31 - 2           # above Linux PID_MAX_LIMIT (2^22): never a real process
# D32 carry_slip.load_chain reads arm A's chain from this robot MJCF (text, no MuJoCo). third_party_cad/ is git-ignored,
# so it exists in the main working tree only: without it the carry-slip tests skip and the other reports are built
# with carry_slip=False (section e "skipped") so that their own checks still run.
ROBOT_XML = Path(RP.mod("carry_slip").ROBOT_XML)
HAVE_XML = ROBOT_XML.is_file()
NEEDS_XML = pytest.mark.skipif(not HAVE_XML, reason=f"git-ignored {RP._rel(ROBOT_XML)} absent "
                               "(third_party_cad/ is in .gitignore; present only in the main working tree): carry slip "
                               "(D32 load_chain) cannot run")

TRIALS = [  # (trial, source record): the committed P-185 records' own seeds, holds, plans, sequences
    ({"exp": "D10", "tid": "s28129", "seed": 28129, "hold": "straddle", "sequence": "U R' B' D2 U F",
      "plan": f"{COMPILED}/dev/seq_178046.json", "fault": None, "fault_op": None, "scored": False,
      "draw_seed": 178046, "r": 0}, P185 / "regress" / "tour_28129_straddle.json"),
    ({"exp": "D10", "tid": "s28131", "seed": 28131, "hold": "c1", "sequence": "U' D R2 B' R2 B2",
      "plan": f"{COMPILED}/dev/seq_178000.json", "fault": "TF2", "fault_op": 2, "scored": False,
      "draw_seed": 178000, "r": 0}, P185 / "faults" / "tour_28131_c1_TF2.json"),
    ({"exp": "D10", "tid": "s29899", "seed": 29899, "hold": "c1", "sequence": "U L R D B F",
      "plan": f"{COMPILED}/d22_tour.json", "fault": None, "fault_op": None, "scored": False,
      "draw_seed": 529899, "r": 0}, P185 / "regress" / "tour_29899_c1.json"),
]
SRC = {t["tid"]: p for t, p in TRIALS}
CONFIG = {"min_free_mem_gb": 2.0, "min_free_disk_gb": 5.0, "void_policy": "fail",
          "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},
          "seed_ranges": [[28129, 29899]], "workers": 1}


class KillSim(Exception):
    """Stands in for os._exit(3) at run.py's --stop-point."""


class StandInExecutor:
    """Returns a committed P-185 record and its arrays (no simulation)."""

    @staticmethod
    def reset_phase():
        pass

    @staticmethod
    def simulation_started():
        return True

    @staticmethod
    def run_tour(trial, scored_seeds):
        src = SRC[trial["tid"]]
        rec = json.loads(src.read_text(encoding="utf-8"))
        rec["plan"] = str(REPO / trial["plan"])     # seq_tour records the absolute plan path it opened (B2 check)
        arrays = {}
        for name in ("trace", "signals"):
            p = src.with_name(src.name.replace("tour_", f"{name}_").replace(".json", ".npz"))
            with np.load(p, allow_pickle=False) as z:
                arrays[name] = {k: np.array(z[k]) for k in z.files}
        return rec, arrays

    @staticmethod
    def teardown():
        pass


def build_fixture(root: Path, resume: bool) -> Path:
    """root/trials.json, root/run/results (run.py layout), root/logs/start*.log. Returns the results folder."""
    R = RP.mod("run")
    out = root / "run" / "results"
    logs = root / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    (root / "run").mkdir(parents=True, exist_ok=True)
    trials = [dict(t) for t, _ in TRIALS]
    (root / "trials.json").write_text(json.dumps({"mode": "smoke", "config": CONFIG, "skipped_draws": [],
                                                  "trials": trials}, indent=1), encoding="utf-8")
    hashes = {t["plan"]: hashlib.sha256((REPO / t["plan"]).read_bytes()).hexdigest() for t in trials}
    doc = {"mode": "smoke", "config": CONFIG, "skipped_draws": [],
           "trials": [{**t, "plan_sha256": hashes[t["plan"]]} for t in trials], "plan_hashes": hashes}
    head = RP._git_ro("rev-parse", "HEAD")
    env = {"mujoco": "stand-in", "numpy": np.__version__, "scipy": "stand-in", "python": "stand-in", "cpu": "stand-in"}
    kw = dict(executor=StandInExecutor, arts=dict(hashes), check_git=False, in_process=True,
              mem_available=lambda: 12.0)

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
def fixture_root():
    base = HERE / "_fixture_tmp"
    base.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="run_", dir=base))
    yield root
    shutil.rmtree(base, ignore_errors=True)


@pytest.fixture(scope="module")
def partial(fixture_root):
    """Report on the folder after start 1 only (killed after linking the first record)."""
    out = build_fixture(fixture_root, resume=False)
    before = snapshot(fixture_root)
    rep = RP.build_report(out, name=f"_test_partial_{os.getpid()}", ledger=True, carry_slip=HAVE_XML)
    after = snapshot(fixture_root)
    yield rep, before, after
    (RP.RESULTS / f"_test_partial_{os.getpid()}_d31_ledger.json").unlink(missing_ok=True)


@pytest.fixture(scope="module")
def resumed(partial, fixture_root):
    out = build_fixture(fixture_root, resume=True)
    before = snapshot(fixture_root)
    name = f"_test_resumed_{os.getpid()}"
    rep = RP.build_report(out, name=name, ledger=True, carry_slip=HAVE_XML)
    after = snapshot(fixture_root)
    yield rep, before, after
    (RP.RESULTS / f"{name}_d31_ledger.json").unlink(missing_ok=True)


@pytest.fixture(scope="module")
def cli_regress():
    return RP.build_report(P185 / "regress", name="_test_cli", ledger=False, carry_slip=HAVE_XML)


@pytest.fixture(scope="module")
def cli_fault():
    return RP.build_report(P185 / "faults", name="_test_cli_f", ledger=False, carry_slip=HAVE_XML)


def _no_errors(rep):
    return [k for k, v in rep.items() if isinstance(v, dict) and "error" in v]


# ---- real committed records (seq_tour command-line layout) ----------------------------------------------------------
def test_cli_regress_runs_all_sections(cli_regress):
    assert cli_regress["meta"]["kind"] == "cli"
    assert _no_errors(cli_regress) == []
    assert cli_regress["status"]["n_records"] == 2


def test_cli_criteria_flag_the_prefix_runs(cli_regress):
    per = {r["id"]: r for r in cli_regress["a_verdict_criteria"]["per_trial"]}
    r = per["cli/28129_straddle"]
    assert r["kind"] == "clean" and r["pass_"] is False          # a stop_after prefix run cannot pass a full tour
    assert r["failure_ids"].get("5.1 ops-recorded") and r["failure_ids"].get("5.4 ops-completed")
    assert not any(k.startswith("5.2") or k.startswith("5.3") for k in r["failure_ids"])


def test_cli_d8_reported_only_and_agrees_with_criteria(cli_regress):
    a = cli_regress["a_verdict_criteria"]
    # criteria judges the per-handoff pose since P-186 (4) (None in criteria before that decision was coded)
    assert a["judge_handoff_pose"] == getattr(RP.mod("criteria"), "JUDGE_HANDOFF_POSE", None)
    for r in a["per_trial"]:
        d8 = r["d8_reported_only"]
        assert d8["counts"]["NOT_CHECKABLE"] == 0                  # P-185 pose field present: rotation computable
        ag = d8["agreement_with_criteria"]
        assert ag["n_compared"] == len(d8["handoffs"]) > 0
        assert ag["max_abs_diff_translation_mm"] < 1e-9 and ag["max_abs_diff_rotation_deg"] < 1e-6


@NEEDS_XML
def test_cli_carry_slip_matches_committed_d32(cli_regress, cli_fault):
    d32 = json.loads(RP.D32_RESULTS.read_text(encoding="utf-8"))
    want = {(Path(c["file"]).stem, c["carry"]): c["d31_mm"] for c in d32["carries"] if "/p185/" in c["file"]}
    got = {}
    for rep in (cli_regress, cli_fault):
        for c in rep["e_carry_slip"]["carries"]:
            got[("tour_" + c["id"].split("/", 1)[1], c["carry"])] = c["d31_mm"]
    assert set(got) == set(want) and len(want) == 4
    for k in want:
        assert abs(got[k] - want[k]) < 1e-9


def test_cli_stand_contacts_join_plan_edges(cli_regress):
    d = cli_regress["d_stand_contact"]
    rows = [r for r in d["carries"] if r["id"] == "cli/28129_straddle"]
    assert [r["executed"] for r in rows] == [True, True, False]   # 2 of 3 planned carries before stop_after
    assert all(r["robot_stand_total"] == 0 for r in rows)
    assert rows[0]["edge_key"] == "A COAX-p97:n-y:y+z COAX-p97:n-x:y+y"
    assert abs(rows[0]["d33_static"]["robot_stand_A_no_hull_min_mm"] - 35.18) < 0.01   # D33 README: 35.2 mm
    hl = d["highlight"]
    assert hl["d33_prior_sim"] == {"n": 11, "n_robot_stand_contact": 0}                # D33 README: 0/11
    assert abs(hl["d33_static"]["robot_stand_A_no_hull_min_mm"] - 0.87) < 0.01


def test_cli_turns_vs_oracle(cli_regress):
    g = cli_regress["g_labels_turns_oracle"]
    assert g["summary"]["turns"] == 6 and g["summary"]["turns_state_match"] == 6
    for r in g["per_trial"]:
        assert r["final_state"]["eq_executed_turns"] is True and r["final_state"]["eq_full_sequence"] is False


def test_cli_fault_record_labels(cli_fault):
    g = cli_fault["g_labels_turns_oracle"]["per_trial"][0]
    assert g["fault"]["id"] == "TF2" and g["safe_stop"]["reason"] == "A2/I1 failed"
    assert isinstance(g["fault_signals"], list) and len(g["fault_signals"]) == 6
    a = cli_fault["a_verdict_criteria"]["per_trial"][0]
    assert a["kind"] == "TF2"


# ---- synthetic runner folder: partial (after the deliberate kill) ---------------------------------------------------
def test_partial_runs_without_crash_and_reads_only(partial):
    rep, before, after = partial
    assert rep["meta"]["kind"] == "runner"
    assert _no_errors(rep) == []
    assert before == after                                         # nothing written, nothing touched
    assert rep["status"]["n_records"] == 1 and rep["status"]["n_ledgered"] == 0


def test_partial_verdict_reports_in_flight_state(partial):
    rep, _, _ = partial
    v = rep["a_verdict_criteria"]["verdict"]
    assert v["status"] == "INVALID"                                # record without ledger line + temporary file
    probs = " ".join(p for p in v["integrity"]["problems"] if isinstance(p, str))
    assert "has no ledger line" in probs and "temporary file at verdict time" in probs
    b = rep["b_kill_resume"]
    assert b["n_starts"] == 1 and b["records_without_ledger_line"] == ["D10/s28129"]
    pr = b["runner_checks_now"]["plan_resume_if_resumed_now"]
    assert [r["key"] for r in pr["reconciled"]] == [["D10", "s28129"]]
    assert [o["path"] for o in pr["orphans"]] == ["D10/.s28129.json.tmp"]
    assert b["logs"]["files"][0]["exit"] == 3 and b["logs"]["files"][0]["records"] == []
    assert b["logs"]["pilot_done"] is False


def test_partial_ledger_reads_unledgered_record_without_ledger_file(partial):
    """FACT (D31 ledger.py read_runner): it skips unledgered records only when LEDGER.txt exists. After the deliberate
    kill at after_link no ledger line was ever written, so the record is read; the report warns."""
    f = partial[0]["f_d31_ledger"]
    assert f["runners"][0]["records"] == 1 and f["runners"][0]["skipped"] == []
    assert f["warnings"] and "D10/s28129" in f["warnings"][0]


# ---- synthetic runner folder: resumed and complete ------------------------------------------------------------------
def test_resumed_reads_only_and_no_errors(resumed):
    rep, before, after = resumed
    assert _no_errors(rep) == []
    assert before == after
    assert rep["status"]["n_records"] == 3 and rep["status"]["n_ledgered"] == 3


def test_resume_reconciled_not_rerun(resumed):
    b = resumed[0]["b_kill_resume"]
    assert b["n_starts"] == 2
    (x,) = b["interrupted_trials"]
    assert x["key"] == "D10/s28129" and x["reconciled_at_start"] == 2 and x["record_start_k"] == 1
    assert x["written_by_earlier_start"] and x["in_present_list_of_resume"]
    assert x["re_run_on_resume"] is False and x["RECORD_log_lines"] == []
    assert x["ledger_line"] == {"start": 2, "reconciled": True} and x["ledger_sha_equals_reconciled_sha"]
    assert x["resume_todo_line"]["todo"] == 2 and x["resume_todo_line"]["of"] == 3
    (o,) = x["orphans_of_this_key"]
    assert o["moved_to"] == "_interrupted/k2__D10__.s28129.json.tmp" and o["sha_equals_record"] is True
    assert b["interrupted_dir"] == ["k2__D10__.s28129.json.tmp"]
    assert b["workers_stopped_total"] == 1
    rc = b["runner_checks_now"]
    assert rc["ledger_problems"] == [] and rc["ledger_hash_problems"] == [] and rc["foreign_files"] == []
    assert rc["plan_resume_if_resumed_now"]["reconciled"] == [] and rc["plan_resume_if_resumed_now"]["orphans"] == []
    fz = b["frozen_paths"]
    assert fz["runner_resume_check"] == "passed at starts [2]" and fz["refusals_in_logs"] == []
    assert all(v == [] for v in fz["diff_by_head"].values())


def test_resumed_verdict_and_criteria(resumed):
    a = resumed[0]["a_verdict_criteria"]
    v = a["verdict"]
    assert v["integrity"]["status"] is None and v["status"] == "NOT PASSED"   # integrity holds; prefix tours fail
    assert v["final"] is False and v["final_note"].startswith("smoke run")
    per = {r["id"]: r for r in a["per_trial"]}
    assert per["D10/s28131"]["kind"] == "TF2" and per["D10/s28129"]["kind"] == "clean"
    assert all(r["ledgered"] for r in per.values())


def test_resumed_resources_and_memory_rule(resumed):
    c = resumed[0]["c_resources"]
    pk = c["peak_rss_mb_max"]
    assert pk is not None and pk > 0
    assert c["memory_rule_candidates_gb"]["a"] == RP.memory_rule(pk)["a"]
    sims = {r["id"]: r["sim_time_s"] for r in c["per_trial"]}
    assert abs(sims["D10/s28129"] - 191.1054999989369) < 1e-9     # P-185 field carried through the runner


def test_resumed_ledger_includes_runner_source(resumed):
    f = resumed[0]["f_d31_ledger"]
    assert f["runners"][0]["records"] == 3 and f["runners"][0]["skipped"] == []
    assert any(r["source"] == "D10_pilot" for r in f["rows_with_source"])
    assert (RP.RESULTS / Path(f["output"]).name).exists()


@NEEDS_XML
def test_resumed_carry_slip_runner_naming(resumed):
    e = resumed[0]["e_carry_slip"]
    assert e["errors"] == [] and e["summary"]["n_carries"] == 4
    d = {(c["id"], c["carry"]): c["d31_mm"] for c in e["carries"]}
    assert abs(d[("D10/s28129", 1)] - 1.311527) < 1e-6


def test_markdown_renders(resumed, partial, cli_regress):
    for rep in (resumed[0], partial[0], cli_regress):
        md = RP.render_md(rep)
        assert "## a." in md and "## g." in md and "Section error" not in md


# ---- units ----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("mb,a", [(500, 2.0), (1365.3, 2.0), (1366.4, 2.5), (1536, 2.5), (2048, 3.0), (3000, 4.5)])
def test_memory_rule(mb, a):
    assert RP.memory_rule(mb)["a"] == a
    assert RP.memory_rule(None)["a"] is None


def test_output_guard(tmp_path):
    with pytest.raises(PermissionError):
        RP._guard_output(tmp_path / "x.json", tmp_path)            # outside results/
    with pytest.raises(PermissionError):
        RP._guard_output(RP.PILOT / "x.json", RP.PILOT)
    RP._guard_output(RP.RESULTS / "x.json", RP.PILOT / "run" / "results")


def test_empty_results_dir_no_manifest(fixture_root):
    d = fixture_root / "empty" / "run" / "results"
    d.mkdir(parents=True)
    rep = RP.build_report(d, name="_test_empty", ledger=False, carry_slip=False)
    assert rep["status"]["n_trials"] == 0
    assert any("no MANIFEST.json" in n for n in rep["meta"]["notes"])
    assert RP.render_md(rep)


def test_log_parser_refusal_and_interruption(tmp_path):
    (tmp_path / "start1.log").write_text(
        "start 1: commit abc+smoke; 6 of 6 trials to run; orphans moved 0; ledger lines reconciled 0; workers stopped 0\n"
        "RECORD D10/s1 void=False safe_stop=None exception=False\n"
        "INTERRUPTED after 5 s: MemoryError: x. Resume with the same command.\nstart1 exit 3\n", encoding="utf-8")
    (tmp_path / "start2.log").write_text("REFUSED: refusing resume:\n  frozen paths differ between the manifest commit "
                                         "and HEAD: run.py\nstart2 exit 2\n", encoding="utf-8")
    lg = RP.parse_logs(tmp_path)
    f1, f2 = lg["files"]
    assert f1["start_lines"][0]["todo"] == 6 and f1["records"][0]["key"] == "D10/s1" and f1["exit"] == 3
    assert len(f1["interrupted"]) == 1
    assert f2["exit"] == 2 and len(f2["refused"]) == 2 and "frozen paths differ" in f2["refused"][1]


def test_carry_slip_without_robot_xml_is_a_clear_section_error(monkeypatch, tmp_path):
    """The git-ignored MJCF absent (a fresh worktree): section e reports why; the other sections still run."""
    monkeypatch.setattr(RP.mod("carry_slip"), "ROBOT_XML", tmp_path / "absent.xml")
    rep = RP.build_report(P185 / "regress", name="_test_noxml", ledger=False, carry_slip=True)
    assert _no_errors(rep) == ["e_carry_slip"]
    assert "git-ignored" in rep["e_carry_slip"]["error"] and "--no-carry-slip" in rep["e_carry_slip"]["error"]
    md = RP.render_md(rep)
    assert "## g." in md and md.count("Section error") == 1


def test_run_state(partial, resumed, cli_regress):
    assert partial[0]["status"]["run_state"]["state"] == "INCOMPLETE"
    assert "may still be running" in partial[0]["status"]["run_state"]["why"]
    assert resumed[0]["status"]["run_state"]["state"] == "COMPLETE"
    assert cli_regress["status"]["run_state"]["state"] == "n/a"
    assert "**Run state: INCOMPLETE**" in RP.render_md(partial[0])


def test_render_survives_an_unexpected_section_shape(resumed):
    rep = dict(resumed[0])
    rep["c_resources"] = {"per_trial": [{"id": "x"}]}               # keys missing: _md_c raises inside
    md = RP.render_md(rep)
    assert "**Render error:**" in md and "## g." in md


# ---- low-memory waits (runner branch g4-lowmem-wait) ----------------------------------------------------------------
def test_old_runner_says_no_wait_data(resumed, partial):
    """Pre-lowmem runner: no wait data. Merged runner (g4-lowmem-wait in main since 2026-12-13): every record carries
    mem_wait, and with 12 GB free in the fixture no tour waited."""
    for rep in (resumed[0], partial[0]):
        c = rep["c_resources"]
        present = [r for r in c["per_trial"] if r["present"]]
        if all(r["mem_wait"] == "absent" for r in present):
            assert c["mem_waits"] == {"available": False, "note": RP.NO_WAIT_DATA,
                                      "n_records": rep["status"]["n_records"]}
            assert RP.NO_WAIT_DATA in RP.render_md(rep)
        else:
            assert c["mem_waits"]["available"] is True
            assert all(r["mem_wait"] == "none" for r in present)
            assert c["mem_waits"]["low_memory_interrupts"] == [] and c["mem_waits"]["deferred"] == []


T0, T1 = "2026-12-12T05:00:00+00:00", "2026-12-12T06:00:00+00:00"
MEMLOG1 = f"""start 1: commit abc+smoke; 3 of 3 trials to run; orphans moved 0; ledger lines reconciled 0; \
workers stopped 0
MEMWAIT D10/s1 poll 1: {T0} free 1.20 GB, min_free_mem_gb 2.0 GB, waited 0 s of max 21600 s -> wait 60 s
MEMWAIT D10/s1 poll 2: {T0} free 1.50 GB, min_free_mem_gb 2.0 GB, waited 60 s of max 21600 s -> wait 60 s
MEMWAIT D10/s1 poll 3: {T0} free 3.10 GB, min_free_mem_gb 2.0 GB, waited 120 s of max 21600 s -> continue
RECORD D10/s1 void=False safe_stop=None exception=False
MEMWAIT D10/s2 deferred: {T1} free memory below min_free_mem_gb 2.0 GB with 1 tour(s) in flight; \
checked again when one ends
MEMWAIT D10/s2 poll 1: {T1} free unreadable, min_free_mem_gb 2.0 GB, waited 0 s of max 120 s -> wait 60 s
MEMWAIT D10/s2 poll 2: {T1} free 1.00 GB, min_free_mem_gb 2.0 GB, waited 60 s of max 120 s -> wait 60 s
MEMWAIT D10/s2 poll 3: {T1} free 1.00 GB, min_free_mem_gb 2.0 GB, waited 120 s of max 120 s -> interrupt
INTERRUPTED after 7300 s: low memory before tour D10/s2: free 1.00 GB < min_free_mem_gb 2.0 GB after waiting 120 s \
(3 readings, every 60 s, max 120 s; P-186 (3)); no record written for this tour. Resume with the same command.
start1 exit 3
"""
MEMLOG2 = f"""start 2: commit abc+smoke; 2 of 3 trials to run; orphans moved 0; ledger lines reconciled 0; \
workers stopped 0
MEMWAIT D10/s2 poll 1: {T1} free 0.90 GB, min_free_mem_gb 2.0 GB, waited 0 s of max 21600 s -> wait 60 s
MEMWAIT D10/s2 something else
"""


def _mw(waited, n=3):
    return {"threshold_gb": 2.0, "waited_s": waited, "poll_s": 60.0, "max_s": 21600.0,
            "polls": [{"time": T0, "free_gb": 1.2 + i, "waited_s": 60.0 * i} for i in range(n)]}


def _mem_items(s1_wait):
    return [{"id": "D10/s1", "record": {"start_k": 1, "mem_wait": s1_wait}},
            {"id": "D10/s2", "record": None},
            {"id": "D10/s3", "record": {"start_k": 1, "mem_wait": None}}]


def test_memwait_logs_and_records_synthetic(tmp_path):
    (tmp_path / "start1.log").write_text(MEMLOG1, encoding="utf-8")
    (tmp_path / "start2.log").write_text(MEMLOG2, encoding="utf-8")
    lg = RP.parse_logs(tmp_path)
    assert len(lg["files"][0]["memwait_polls"]) == 6 and len(lg["files"][0]["low_memory_interrupts"]) == 1
    w = RP.mem_wait_summary(_mem_items(_mw(120.0)), lg)
    assert w["available"] is True
    assert w["sources"] == {"records_with_field": 2, "n_records": 2, "memwait_poll_lines": 7,
                            "memwait_deferred_lines": 1}
    ws = w["waits_from_logs"]
    assert [(x["key"], x["log"], x["start_k"], x["n_polls"]) for x in ws] == [
        ("D10/s1", "start1.log", 1, 3), ("D10/s2", "start1.log", 1, 3), ("D10/s2", "start2.log", 2, 1)]
    assert ws[0]["outcome"] == "recovered" and ws[1]["outcome"] == "interrupted (cap reached)"
    assert ws[2]["outcome"].startswith("no outcome logged yet")
    assert ws[1]["n_unreadable"] == 1 and ws[1]["min_free_gb"] == 1.0 and ws[0]["min_free_gb"] == 1.2
    t = w["totals"]
    assert (t["tours_waited_records"], t["wait_s_total_records"], t["recovered"], t["interrupted"],
            t["no_outcome_yet"], t["deferred_submissions"], t["low_memory_interrupt_lines"]) \
        == (1, 120.0, 1, 1, 1, 1, 1)
    assert t["min_free_gb_logged"] == 0.9 and t["wait_s_total_logs"] == 240
    per = {r["id"]: r for r in w["per_record"]}
    assert per["D10/s1"]["agrees_with_log"] is True and per["D10/s3"]["mem_wait"] == "none"
    assert len(w["problems"]) == 1 and "not in the expected format" in w["problems"][0]   # the drifted line
    md = "\n".join(RP._md_mem_waits(w))
    assert "recovered 1, interrupted 1, no outcome yet 1" in md and "memory-wait PROBLEM" in md


def test_memwait_record_log_disagreement(tmp_path):
    (tmp_path / "start1.log").write_text(MEMLOG1, encoding="utf-8")
    lg = RP.parse_logs(tmp_path)
    w = RP.mem_wait_summary(_mem_items(_mw(300.0)), lg)
    assert w["per_record"][0]["agrees_with_log"] is False
    assert any("differs from the log" in p for p in w["problems"])
    w = RP.mem_wait_summary(_mem_items(None), lg)                   # log: recovered wait; record: no wait
    assert any("shows a recovered wait but the record's mem_wait is none" in p for p in w["problems"])


DEFER_FRAGMENTS = ("MEMWAIT {queue[0]['exp']}/{queue[0]['tid']} deferred: {_now()} free memory below ",
                   "min_free_mem_gb {cfg['min_free_mem_gb']} GB with {len(pending)} tour(s) in flight; ",
                   "checked again when one ends")


def _runner_with_wait():
    """run.py with wait_for_memory: the working tree's if merged, else branch g4-lowmem-wait's source (git show,
    executed as a separate module; nothing checked out). (module, source) or None."""
    path = REPO / "experiments" / "E9_scored_g4" / "run.py"
    R = RP.mod("run")
    if hasattr(R, "wait_for_memory"):
        return R, path.read_text(encoding="utf-8")
    try:
        src = RP._git_ro("show", "g4-lowmem-wait:experiments/E9_scored_g4/run.py")
    except Exception:  # noqa: BLE001
        return None
    m = types.ModuleType("d36_run_lowmem")
    m.__file__ = str(path)
    exec(compile(src, str(path), "exec"), m.__dict__)               # definitions only (no import-time actions)
    return m, src


def test_memwait_format_of_the_runner_itself(tmp_path):
    """Lines and the mem_wait dict produced by the runner's own wait_for_memory (fake memory readings, fake clock)."""
    got = _runner_with_wait()
    if got is None:
        pytest.skip("run.py has no wait_for_memory and branch g4-lowmem-wait is not available")
    R, src = got
    cfg, clock = {"min_free_mem_gb": 2.0}, [0.0]
    stamps = (f"2026-12-12T05:{i:02d}:00+00:00" for i in range(60))
    kw = dict(poll_s=60.0, sleep=lambda s: clock.__setitem__(0, clock[0] + s), clock=lambda: clock[0],
              now=lambda: next(stamps))
    assert R.wait_for_memory(cfg, "D10/s0", mem_available=lambda: 5.0, log=pytest.fail, max_s=600.0, **kw) is None
    free = iter([1.2, None, 1.9, 3.0])
    lines: list[str] = []
    mw = R.wait_for_memory(cfg, "D10/s1", mem_available=lambda: next(free), log=lines.append, max_s=600.0, **kw)
    lines2: list[str] = []
    with pytest.raises(R.Interrupted) as ei:
        R.wait_for_memory(cfg, "D10/s2", mem_available=lambda: 1.0, log=lines2.append, max_s=120.0, **kw)
    assert all(f in src for f in DEFER_FRAGMENTS)                     # execute()'s deferred line, as in the source
    defer = (f"MEMWAIT D10/s2 deferred: {T1} free memory below min_free_mem_gb 2.0 GB with 1 tour(s) in flight; "
             "checked again when one ends")
    (tmp_path / "start1.log").write_text("\n".join(
        ["start 1: commit abc+smoke; 3 of 3 trials to run; orphans moved 0; ledger lines reconciled 0; workers "
         "stopped 0", *lines, "RECORD D10/s1 void=False safe_stop=None exception=False", defer, *lines2,
         f"INTERRUPTED after 400 s: {ei.value}. Resume with the same command.", "start1 exit 3"]) + "\n",
        encoding="utf-8")
    w = RP.mem_wait_summary(_mem_items(mw), RP.parse_logs(tmp_path))
    assert w["problems"] == []                                       # every MEMWAIT line parsed; record = log
    assert w["sources"]["memwait_poll_lines"] == len(lines) + len(lines2) == 4 + 3
    assert w["sources"]["memwait_deferred_lines"] == 1
    assert [x["outcome"] for x in w["waits_from_logs"]] == ["recovered", "interrupted (cap reached)"]
    assert w["waits_from_logs"][0]["n_unreadable"] == 1 and w["waits_from_logs"][0]["waited_s"] == 180
    assert w["per_record"][0]["agrees_with_log"] is True and w["totals"]["wait_s_total_records"] == mw["waited_s"]
    assert w["totals"]["low_memory_interrupt_lines"] == 1


# ---- labels per the recorded decisions (P-186..P-189); existing JSON keys kept ---------------------------------------
KEPT_KEYS = (("status", "run_state"), ("c_resources", "peak_rss_mb_max"), ("c_resources", "memory_rule_candidates_gb"),
             ("c_resources", "provisional_min_free_mem_gb"), ("a_verdict_criteria", "judge_handoff_pose"),
             ("a_verdict_criteria", "d8_summary_reported_only"), ("a_verdict_criteria", "per_trial"),
             ("d_stand_contact", "highlight"), ("b_kill_resume", "starts"))


def test_existing_json_keys_kept_and_decisions_added(resumed, cli_regress):
    rep = resumed[0]
    for sec, key in KEPT_KEYS:
        assert key in rep[sec], (sec, key)
    assert "state" in rep["status"]["run_state"] and "a" in rep["c_resources"]["memory_rule_candidates_gb"]
    assert all("d8_reported_only" in r for r in rep["a_verdict_criteria"]["per_trial"] if r["present"])
    assert set(rep["decisions"]) == {"d8_handoff_pose", "carry_rca_trigger", "rank8_carry", "pilot_closure",
                                     "min_free_mem_gb", "min_free_disk_gb"}
    assert rep["decisions"]["d8_handoff_pose"]["decided_by"] == "P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191"
    for r in (rep, cli_regress):
        md = RP.render_md(r)
        assert "REPORTED ONLY" not in md and "not approved" not in md and "D32 PROPOSAL" not in md
        assert "D8 per-handoff pose: **JUDGED** (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191)" in md


def test_d8_labelled_judged_and_gate_from_values(cli_regress, resumed):
    a = cli_regress["a_verdict_criteria"]
    dd = a["d8_decision"]
    assert dd["label"] == "JUDGED" and dd["judge_handoff_pose_in_loaded_criteria"] is a["judge_handoff_pose"]
    if a["judge_handoff_pose"] is None:                              # the pilot's code (e3fa63b)
        assert dd["verdict_includes_d8"] is False and "does not judge D8" in dd["how_to_read"]
    assert "e3fa63b" in dd["pilot_code"] and "UNSCORED" in dd["pilot_code"]
    js = a["d8_judged_summary"]
    n = sum(len(r["d8_reported_only"]["handoffs"]) for r in a["per_trial"])
    assert js["gate"] == "PASS" and js["n_handoffs_judged"] == n > 0 and js["n_handoffs_not_completed"] == 0
    for r in a["per_trial"]:
        assert r["d8_judged"]["selection_note"].startswith("clean tour: every completed handoff")
    v = resumed[0]["a_verdict_criteria"]
    assert "UNSCORED smoke verdict" in v["verdict_note"]
    assert "UNSCORED smoke verdict" in RP.render_md(resumed[0])
    tf2 = {r["id"]: r for r in v["per_trial"]}["D10/s28131"]["d8_judged"]
    assert "TF2: the completed handoffs before the fault op are judged (P-188 D-2 a, P-191)" == tf2["selection_note"]


def _h(k, status, incomplete=False):
    return {"k": k, "status": status, "reasons": ["handoff incomplete in the trace (close or settle phase missing)"]
            if incomplete else []}


@pytest.mark.parametrize("hs,errors,gate,n", [
    ([_h(1, "PASS"), _h(2, "PASS")], [], "PASS", 2),
    ([_h(1, "PASS"), _h(2, "FAIL"), _h(3, "NOT_CHECKABLE")], [], "FAIL", 3),
    ([_h(1, "PASS"), _h(2, "NOT_CHECKABLE")], [], "NOT_CHECKABLE", 2),
    ([_h(1, "PASS"), _h(2, "NOT_CHECKABLE", incomplete=True)], [], "PASS", 1),   # stopped inside: not completed
    ([_h(1, "PASS")], ["handoff 1 (receiver B) does not match the ops list"], "NOT_CHECKABLE", 1),
    ([], [], "NO_HANDOFF", 0)])
def test_d8_judged_units(hs, errors, gate, n):
    j = RP.d8_judged({"handoffs": hs, "errors": errors, "clean_rule": "x"}, {"fault": None})
    assert j["gate"] == gate and j["n_judged"] == n and j["n_not_completed"] == len(hs) - n
    assert "N-R3-1 b" in RP.d8_judged({"handoffs": []}, {"fault": {"id": "TF1"}})["selection_note"]


def test_pilot_closure_rule(partial, resumed, cli_regress):
    assert partial[0]["status"]["pilot_closure"]["closed"] is False
    assert resumed[0]["status"]["pilot_closure"]["closed"] is True
    assert cli_regress["status"]["pilot_closure"]["closed"] is None
    pc = RP.pilot_closure({"state": "INCOMPLETE", "why": "5 of 6", "pilot_done": True})
    assert pc["closed"] is False and "PILOT_DONE alone does not close the pilot" in pc["why"]
    assert pc["decided_by"] == "P-188 O-2"
    assert "**Pilot closure (P-188 O-2): NOT CLOSED**" in RP.render_md(partial[0])
    assert "**Pilot closure (P-188 O-2): CLOSED**" in RP.render_md(resumed[0])


def test_scored_memory_and_disk_labels(partial, resumed):
    for rep, final in ((resumed[0], True), (partial[0], False)):
        c = rep["c_resources"]
        sm, sd = c["scored_thresholds"]["min_free_mem_gb"], c["scored_thresholds"]["min_free_disk_gb"]
        assert sm["value_gb"] == c["memory_rule_candidates_gb"]["a"] and sm["P_gb"] == c["memory_rule_candidates_gb"]["P_gb"]
        assert sm["decided_by"] == "P-186 (2); P-188 MEM a"
        assert sm["superseded_candidates_gb"] == {"b": c["memory_rule_candidates_gb"]["b"], "c": 4.0}
        assert sm["status"].startswith("run state COMPLETE") is final
        assert ("not the value to record" in sm["status"]) is not final
        assert sd["value_gb"] == 5.0 and sd["decided_by"] == "P-189"
        md = RP.render_md(rep)
        assert "scored min_free_mem_gb (P-186 (2), P-188 MEM a)" in md and "superseded candidates" in md
        assert "scored min_free_disk_gb (P-189): 5.0 GB" in md
    assert "superseded" in RP.memory_rule(1500)["rule_text"] and "ceil(1.5 P) to" not in RP.memory_rule(1500)["rule_text"]


def test_rank8_contacts_are_disclosure_only(cli_regress):
    hl = cli_regress["d_stand_contact"]["highlight"]
    assert hl["role"].startswith("disclosure only") and hl["decision"]["decided_by"] == "P-188 G-1 c"
    assert "DISCLOSURE ONLY, not a decision input" in RP.render_md(cli_regress)


@NEEDS_XML
def test_rca_trigger_labelled_p187(cli_regress, cli_fault):
    for rep in (cli_regress, cli_fault):
        e = rep["e_carry_slip"]
        assert e["rca_trigger_mm (D32 PROPOSAL, not approved)"] == 0.10                 # old key kept, same value
        assert e["rca_trigger"]["decided_by"] == "P-187 N-R3-2 A" and e["rca_trigger"]["trigger_mm"] == 0.10
        assert all(c["rca_required"] == c["static_over_rca_trigger"] for c in e["carries"])
        assert e["summary"]["n_rca_required"] == e["summary"]["n_static_over_trigger"]
        if not hasattr(RP.mod("criteria"), "carry_report"):
            assert e["criteria_carry_report"] == RP.CARRY_REPORT_ABSENT
        assert "pre-registered RCA trigger > 0.1 mm (P-187 N-R3-2 A" in RP.render_md(rep)


def _branch_module(path: str, name: str):
    """A module of branch g4-prereview-fixes (git show; executed as a separate module; nothing checked out)."""
    try:
        src = RP._git_ro("show", f"g4-prereview-fixes:{path}")
    except Exception:  # noqa: BLE001
        return None
    m = types.ModuleType(name)
    m.__file__ = str(REPO / path)
    sys.modules[name] = m
    exec(compile(src, str(REPO / path), "exec"), m.__dict__)
    return m


@NEEDS_XML
def test_criteria_carry_report_of_the_branch_agrees_with_d32(cli_regress):
    """Forward compatibility: with the branch's criteria.carry_report (P-187 N-R3-2 A), section e's extra table is
    filled, and its post-carry static drift equals D32's static_after_carry for the same carries."""
    Cb = _branch_module("experiments/E9_scored_g4/criteria.py", "d36_criteria_branch")
    if Cb is None or not hasattr(Cb, "carry_report"):
        pytest.skip("branch g4-prereview-fixes criteria.carry_report not available")
    ctx = RP.discover(P185 / "regress")
    rows = cli_regress["e_carry_slip"]["carries"]
    cc = RP.criteria_carry_report(RP.records(ctx), Cb, rows)
    n_static = sum(RP._num(r["static_after_carry_mm"]) for r in rows)
    assert cc["rca_trigger_mm"] == 0.10 and cc["n_compared_with_d32"] == n_static > 0
    assert cc["max_abs_diff_vs_d32_static_mm"] < 1e-9
    assert cc["n_rca_required"] == cli_regress["e_carry_slip"]["summary"]["n_rca_required"]


def test_frozen_porcelain_read_when_present(resumed, fixture_root, monkeypatch):
    """The pilot's runner writes no frozen_porcelain: every start shows 'absent (older runner)'. A STARTS file with the
    key (runner P-188 D-4 a, branch g4-prereview-fixes) shows each start's dirty paths."""
    b = resumed[0]["b_kill_resume"]
    got = [s["frozen_porcelain"] for s in b["starts"]]
    if got == [RP.FROZEN_PORCELAIN_ABSENT] * 2:              # runner before P-188 D-4 a
        assert "absent (older runner)" in RP.render_md(resumed[0])
    else:                                                    # merged runner: key written, not read (check_git off)
        assert got == [None, None]
        assert [s["frozen_tree"] for s in b["starts"]] == ["not read (check_git off)"] * 2
    if not hasattr(RP.mod("integrity"), "starts_tree_notes"):
        assert b["starts_tree_notes"] == "absent (integrity.py before P-188 D-4 a)"
    assert RP.frozen_porcelain_of({"frozen_porcelain": []})["frozen_tree"] == "clean"
    assert RP.frozen_porcelain_of({"frozen_porcelain": None})["frozen_tree"] == "not read (check_git off)"
    # a copy of the resumed folder whose STARTS lines carry the key (the pilot folder is never touched)
    src_root = fixture_root                                          # build_fixture's root (resumed, complete)
    assert (src_root / "run" / "results" / "MANIFEST.json").exists()
    root = fixture_root / "porcelain_copy"
    for sub in ("run", "logs"):
        shutil.copytree(src_root / sub, root / sub)
    shutil.copy2(src_root / "trials.json", root / "trials.json")
    out = root / "run" / "results"
    lines = [json.loads(x) for x in (out / "STARTS.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
    lines[0]["frozen_porcelain"], lines[1]["frozen_porcelain"] = [], [" M experiments/E9_scored_g4/criteria.py"]
    (out / "STARTS.txt").write_text("".join(json.dumps(s, sort_keys=True) + "\n" for s in lines), encoding="utf-8")
    monkeypatch.setattr(RP.mod("integrity"), "starts_tree_notes", lambda starts: [f"note {s['k']}" for s in starts],
                        raising=False)
    rep = RP.build_report(out, name="_test_porcelain", ledger=False, carry_slip=False)
    assert _no_errors(rep) == []
    st = rep["b_kill_resume"]["starts"]
    assert [s["frozen_tree"] for s in st] == ["clean", "dirty"]
    assert st[1]["frozen_dirty_paths"] == [" M experiments/E9_scored_g4/criteria.py"]
    assert rep["b_kill_resume"]["starts_tree_notes"] == ["note 1", "note 2"]       # integrity's own, when present
    md = RP.render_md(rep)
    assert "dirty:  M experiments/E9_scored_g4/criteria.py" in md and "| clean |" in md


def test_live_pilot_partial_read_only():
    """The live D10 pilot folder, if it exists: the report runs on whatever is there and creates nothing in it."""
    res = RP.DEFAULT_SOURCE
    if not (res / "MANIFEST.json").exists():
        pytest.skip("no pilot manifest")
    rep = RP.build_report(res, name="_test_live", ledger=False, carry_slip=False)
    assert rep["meta"]["kind"] == "runner"
    assert not (RP.PILOT / "run" / "verdict_runs").exists()
    assert not list(RP.PILOT.rglob("__pycache__"))
    assert rep["status"]["n_trials"] == 6
    assert rep["status"]["run_state"]["state"] in ("INCOMPLETE", "COMPLETE")
    assert "error" not in rep["c_resources"].get("mem_waits", {})
    assert rep["status"]["pilot_closure"]["closed"] is (rep["status"]["run_state"]["state"] == "COMPLETE")
    assert all(s["frozen_porcelain"] == RP.FROZEN_PORCELAIN_ABSENT for s in rep["b_kill_resume"]["starts"])


def test_no_mujoco_imported():
    """Last test: nothing above imported MuJoCo (the report and its fixtures never build a model)."""
    assert "mujoco" not in sys.modules
