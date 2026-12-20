"""Probes for REVIEW_D53_INDEPENDENT.md (independent review of the D53 G6 S1 tools, branch g6-s1-tools at 9d5f782).
UNSCORED; fake ``seq_tour`` / fake compile command only; no simulation, compile or rendering; no pilot_r2 file read;
nothing outside pytest's tmp_path is written (the repository's decision log is only read).

Each probe asserts the behaviour the gates should have (README / real_start docstring / S1_PILOT_PLAN.md) and is
marked ``xfail(strict=True)`` with its finding id while the code does not behave that way. A probe that starts to pass
(XPASS) fails the suite, so a fix must remove the marker.
Run (WSL, worktree root): PYTHONPATH=src pytest -q -p no:cacheprovider -o addopts="" experiments/D53_g6_s1_tools/probes
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

D53 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D53))

import d53_common as C  # noqa: E402
import d53_testutil as U  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_integrity as GI  # noqa: E402
import real_start as RS  # noqa: E402
import s1_trial_list as TL  # noqa: E402
import s1p2_preflight as PF  # noqa: E402
import seed_audit as SA  # noqa: E402

from rubiknetic.g6 import g4_freeze as G4F  # noqa: E402
from rubiknetic.g6 import seq_tour_adapter as STA  # noqa: E402

R4 = X.R4
DEV = {t: int(t[1:]) for t in F.D10_TIDS}
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH")


@pytest.fixture(autouse=True)
def _clean_seq_tour():
    sys.modules.pop("seq_tour", None)
    yield
    m = sys.modules.pop("seq_tour", None)
    assert m is None or "fake_seq_tour" in str(getattr(m, "__file__", ""))
    while str(U.FAKE_SEQ_TOUR_DIR) in sys.path:
        sys.path.remove(str(U.FAKE_SEQ_TOUR_DIR))


@pytest.fixture
def fake_cfg(tmp_path, monkeypatch):
    p = tmp_path / "fake_seq_tour.json"
    p.write_text(json.dumps({"outcome": {}, "calls": str(tmp_path / "calls.jsonl"), "state_dir": str(tmp_path)}))
    monkeypatch.setenv("D53_FAKE_SEQ_TOUR", str(p))


def ex():
    return STA.SeqTourG6Executor(U.FAKE_SEQ_TOUR_DIR)


@pytest.fixture
def started(tmp_path, fake_cfg):
    """As test_d53_executor.started: a throwaway 'G4 freeze' repository, its pin, the D49 D10 fixture list."""
    if shutil.which("git") is None:
        pytest.skip("git not on PATH")
    r = U.freeze_repo(tmp_path / "repo", "| P-950 | **G6 preparation run approved (test row)** |\n")
    pin = tmp_path / "pin.json"
    pin.write_text(json.dumps(G4F.make_pin(r["git"], r["freeze"], "P-900")))
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    log = (r["root"] / "docs" / "DECISION_LOG.md").read_text()
    prep = dict(repo=r["root"], enabled=True, pin_path=pin, git=r["git"], texts=[("log", log)], executor=ex(),
                env_fn=lambda: dict(ENV), arts_fn=lambda executor, plan_hashes: dict(plan_hashes),
                disk_free_gb=lambda: 100.0, location=False)
    ekw = dict(in_process=True, check_git=False, code=CODE, mem_available=lambda: 10.0, find_workers=lambda o: [],
               load_retry_sleep_s=0.0, attempt_registry=tmp_path / "reg.jsonl")
    return {"r": r, "pin": pin, "d": d, "doc": doc, "prep": prep, "ekw": ekw, "log": log, "tmp": tmp_path}


def _args(out, approval="P-950"):
    return argparse.Namespace(out=out, approval=approval, workers=None, stop_after=None, stop_point=None)


def _start(s, out, doc=None, approval="P-950", ekw=None, **prep_over):
    doc2, info = X.load_g6_trials(doc or s["doc"], base=s["d"])
    return RS.main_real_start(_args(out, approval), doc2, info, log=lambda m: None, execute_kw=ekw or s["ekw"],
                              **{**s["prep"], **prep_over})


# ------------------------------------------------------------------------------------------- S2 approval gate
@pytest.mark.xfail(strict=True, reason="D53-H1: S2 accepts any decision-log row whose text contains 'G6'")
def test_H1_rows_that_are_not_a_g6_run_approval_do_not_open_the_gate(started):
    s = started
    # (a) rows already committed in this repository's decision log (P-194: memory fixes for the G4 pilot; P-204:
    #     G6 judging clarifications) are not a machine-time approval of a G6 run, yet S2 accepts them
    texts = C.decision_log_texts(C.REPO)
    for pid in ("P-194", "P-204"):
        row, _ = C.find_row(texts, pid)
        if row is not None:
            assert C.approval_problems(texts, pid)[0], f"{pid} opens the G6 real-start approval gate"
    # (b) a row that REFUSES the run opens the gate too
    deny = s["log"] + "| P-951 | **G6 real start NOT approved; deferred until G4 sign-off** |\n"
    with pytest.raises(X.Refusal):
        RS.prepare(s["tmp"] / "run", X.load_g6_trials(s["doc"], base=s["d"])[0], "P-951",
                   **{**s["prep"], "texts": [("log", deny)]})


@pytest.mark.xfail(strict=True, reason="D53-H1: the approval is not bound to the trial list it approves")
def test_H1_one_approval_row_does_not_open_runs_of_another_trial_list(started):
    s = started
    sha_a = GI.registered_list_sha256(s["doc"])
    log = s["log"] + f"| P-953 | **G6 S1 Part 2 run approved: registered list {sha_a}** |\n"
    assert _start(s, s["tmp"] / "run_a", approval="P-953", texts=[("log", log)]) == X.EXIT_OK
    d2 = s["tmp"] / "fx_b"
    doc_b, _ = F.d10_fixture_trials(d2, DEV, 500000, compute_cap_h=99.0)       # another list (other config)
    assert GI.registered_list_sha256(doc_b) != sha_a
    doc_b2, info_b = X.load_g6_trials(doc_b, base=d2)
    with pytest.raises(X.Refusal):
        RS.main_real_start(_args(s["tmp"] / "run_b", "P-953"), doc_b2, info_b, log=lambda m: None,
                           execute_kw={**s["ekw"], "attempt_registry": s["tmp"] / "reg_b.jsonl"},
                           **{**s["prep"], "texts": [("log", log)]})


@needs_git
@pytest.mark.xfail(strict=True, reason="D53-M1: an uncommitted working-copy decision-log row is an approval")
def test_M1_uncommitted_approval_row_is_refused(started):
    s = started
    root = s["r"]["root"]
    with open(root / "docs" / "DECISION_LOG.md", "a", encoding="utf-8") as fh:   # NOT committed
        fh.write("| P-952 | **G6 S1 Part 2 machine time approved** |\n")
    assert U.git(root, "status", "--porcelain")                                 # the row exists only in the checkout
    doc, _info = X.load_g6_trials(s["doc"], base=s["d"])
    with pytest.raises(X.Refusal):
        RS.prepare(s["tmp"] / "run", doc, "P-952", **{**s["prep"], "texts": None})   # the real reader


# --------------------------------------------------------------------------------------- resume / re-run gates
@pytest.mark.xfail(strict=True, reason="D53-M3: the R10 re-run does not check the original run's pin / approval")
def test_M3_rerun_under_another_pin_than_the_original_run_is_refused(started):
    s = started
    out = s["tmp"] / "run"
    assert _start(s, out) == X.EXIT_OK
    root = s["r"]["root"]
    U.write(root, "other.txt", "x\n")
    U.git(root, "commit", "-qam", "later, non-frozen")
    newer = G4F.make_pin(s["r"]["git"], "HEAD", "P-901")
    p2 = s["tmp"] / "pin2.json"
    p2.write_text(json.dumps(newer))
    log2 = s["log"] + f"| P-901 | G4 freeze {newer['commit'][:10]} |\n| P-954 | G6 R10 re-run approved |\n"
    tf = s["tmp"] / "trials.json"
    tf.write_text(json.dumps(s["doc"]))
    a = argparse.Namespace(out=out, rerun_out=s["tmp"] / "r10", trials=tf, base=s["d"], approval="P-954")
    with pytest.raises(X.Refusal):
        RS.rerun_real_start(a, log=lambda m: None, execute_kw={**s["ekw"], "attempt_registry": s["tmp"] / "r.jsonl"},
                            **{**s["prep"], "pin_path": p2, "texts": [("log", log2)]})


@pytest.mark.xfail(strict=True, reason="D53-L1: a resume compares the approval id only, not the recorded row hash")
def test_L1_resume_after_the_approval_row_was_rewritten_is_refused(started):
    s = started
    out = s["tmp"] / "run"
    assert _start(s, out) == X.EXIT_OK
    withdrawn = s["log"].replace("**G6 preparation run approved (test row)**", "G6 preparation run approval WITHDRAWN")
    assert withdrawn != s["log"]
    with pytest.raises(X.Refusal):
        _start(s, out, texts=[("log", withdrawn)])


@pytest.mark.xfail(strict=True, reason="D53-L2: a malformed manifest environment raises instead of refusing")
def test_L2_malformed_manifest_environment_is_a_refusal(started):
    s = started
    out = s["tmp"] / "run"
    out.mkdir()
    pin = G4F.load_pin(s["pin"])
    (out / R4.MANIFEST).write_text(json.dumps({"environment": {"g4_freeze": G4F.manifest_entry(pin),
                                                               "g6_approval": "P-950"}}))
    doc, _info = X.load_g6_trials(s["doc"], base=s["d"])
    with pytest.raises(X.Refusal):
        RS.prepare(out, doc, "P-950", **s["prep"])


# ------------------------------------------------------------------------------------------------- G4 freeze pin
@needs_git
@pytest.mark.xfail(strict=True, reason="D53-M4: P7 accepts any row that mentions G4 and quotes the commit")
def test_M4_pin_decision_row_must_be_a_sign_off(tmp_path):
    r = U.freeze_repo(tmp_path / "repo")
    root = r["root"]
    with open(root / "docs" / "DECISION_LOG.md", "a", encoding="utf-8") as fh:
        fh.write(f"| P-903 | G4 PR2 interim at {r['freeze'][:10]}: 4 pass 2 fail, cannot pass; G4 NOT signed off |\n")
    U.git(root, "commit", "-qam", "interim row")
    pin = G4F.make_pin(r["git"], r["freeze"], "P-903")
    log = (root / "docs" / "DECISION_LOG.md").read_text()
    assert G4F.pin_problems(r["git"], pin, log), "a non-sign-off row validates the G4 freeze pin"


@needs_git
@pytest.mark.xfail(strict=True, reason="D53-L3: git-ignored files under frozen paths are invisible to P6")
def test_L3_ignored_stray_file_under_a_frozen_path_is_seen(tmp_path):
    r = U.freeze_repo(tmp_path / "repo")
    root = r["root"]
    U.write(root, ".gitignore", "__pycache__/\n*.pyc\n")                          # a non-frozen path
    U.git(root, "add", ".gitignore")
    U.git(root, "commit", "-qm", "ignore bytecode")
    pin = G4F.make_pin(r["git"], r["freeze"], "P-900")
    assert G4F.pin_problems(r["git"], pin) == []
    (root / "pkg" / "injected.pyc").write_bytes(b"\x00" * 16)                     # sourceless module, importable
    assert G4F.pin_problems(r["git"], pin), "a stray (ignored) module under a frozen folder passes P6"


# ---------------------------------------------------------------------------------------------- adapter / mapping
@pytest.mark.xfail(strict=True, reason="D53-M2: G6 records without the D42 fields pass (smoke = judged pre-D42)")
def test_M2_records_without_the_d42_fields_do_not_pass(tmp_path, fake_cfg):
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    doc2, info = X.load_g6_trials(doc, base=d)
    X.execute(tmp_path / "run", doc2, info, "abc+smoke", ENV, "abc", executor=ex(), code=CODE, log=lambda s: None,
              in_process=True, check_git=False, mem_available=lambda: 10.0, find_workers=lambda o: [],
              load_retry_sleep_s=0.0, attempt_registry=tmp_path / "reg.jsonl")
    recs = [json.loads(p.read_text()) for p in sorted((tmp_path / "run").rglob("*.json")) if p.name != R4.MANIFEST]
    assert recs and not any("carry_logs" in r for r in recs)                     # the executor part has no D42 fields
    v = X.run_verdict(tmp_path / "run", trials=doc, plan_root=d, code=CODE, git=lambda *a: "")
    assert v["aggregate"]["k_success"] == 0, "records lacking carry_logs / D42 online_rules counted as G6 passes"


# -------------------------------------------------------------------------------------- trial list / compile pins
@pytest.fixture
def fx(tmp_path):
    raw = tmp_path / "raw"
    doc, _ = F.d10_fixture_trials(raw, {t: int(t[1:]) + 400000 for t in F.D10_TIDS}, 100000,
                                  seed_guard="runner_seeds")
    base = tmp_path / "base"
    (base / "specs").mkdir(parents=True)
    (base / "plans").mkdir()
    specs = []
    for t in doc["trials"]:
        sp = base / "specs" / t["plan_spec"]
        shutil.copyfile(raw / t["plan_spec"], sp)
        shutil.copyfile(raw / t["plan"], base / "plans" / f"seq_{t['draw_seed']}.json")
        specs.append(sp)
    shutil.copyfile(raw / "compile_summary.json", base / "compile_summary.json")
    return {"base": base, "specs": specs, "doc": doc}


@pytest.mark.xfail(strict=True, reason="D53-L4: plans without g6_compile's spec_sha256 provenance are accepted")
def test_L4_plan_without_spec_provenance_is_refused(fx):
    summ = json.loads((fx["base"] / "compile_summary.json").read_text())
    assert not (summ.get("meta") or {}).get("specs")                             # nothing ties the plan to its spec
    with pytest.raises(TL.BuildError):
        TL.build(fx["specs"], fx["base"] / "compile_summary.json", fx["base"] / "plans", fx["base"],
                 seed_check="none")


@pytest.mark.xfail(strict=True, reason="D53-L5: a 'reserved' (pre-G-7) registry row satisfies the builder")
def test_L5_reserved_registry_row_is_not_enough(monkeypatch):
    rows = tuple(e for e in SA.REGISTRY if not (e.space == "seed" and e.lo <= 52000 <= e.hi))
    rows += (SA.Entry(52000, 52099, "seed", "reserved", "G6 development sub-block (patch 0004 as written)", "D53 T-5"),)
    monkeypatch.setattr(SA, "REGISTRY", rows)
    assert TL.registry_problems([52000]), "a list is built for seeds whose G-7 decision row does not exist"


@pytest.mark.xfail(strict=True, reason="D53-L6: a boolean r passes the pins-file check as r = 1")
def test_L6_boolean_r_in_a_pinned_spec_is_refused(tmp_path):
    spec = {"meta": {"moves": "R U"}, "g6": {"trial_seed": 52000, "r": True, "draw_seed": 753000,
                                              "status": "PLANNED_NOT_COMPILED", "solution": "R U",
                                              "draw_rule": {"kind": "random_moves", "offset": 700000, "length": 10,
                                                            "step": 1000}}}
    sp = tmp_path / "spec_753000.json"
    sp.write_text(json.dumps(spec))
    pins = tmp_path / "pins.json"
    pins.write_text(json.dumps(PF.make_pins([sp], pins)))
    probs, _ = PF.check_pins(pins)
    assert any("r " in p or "r True" in p for p in probs), probs


@pytest.mark.skipif(not sys.platform.startswith("linux") or shutil.which("git") is None, reason="needs bash, git")
@pytest.mark.xfail(strict=True, reason="D53-L7: the test-only compile override silently drops the R7 block check")
def test_L7_compile_override_does_not_silently_skip_the_block_check(tmp_path):
    import test_d53_s1p2_compile as T3
    specs = tmp_path / "p2" / "specs"
    specs.mkdir(parents=True)
    for f in T3.S0_SPECS:                                                        # seeds 38000-38002: outside 52000-52099
        shutil.copyfile(f, specs / f.name)
    pins = tmp_path / "p2" / "pins.json"
    pins.write_text(json.dumps(PF.make_pins(sorted(specs.glob("*.json")), pins), indent=1))
    sha = C.sha256_file(pins)
    r = U.freeze_repo(tmp_path / "repo", f"| P-960 | **G6: S1 Part-2 compile approved; pins {sha}** |\n")
    U.write(r["root"], "experiments/D53_g6_s1_tools/G4_FREEZE_PIN.json",
            json.dumps(G4F.make_pin(r["git"], r["freeze"], "P-900"), indent=1))
    U.git(r["root"], "add", "-A")
    U.git(r["root"], "commit", "-q", "-m", "pin")
    proc = tmp_path / "proc"
    (proc / "4242").mkdir(parents=True)
    (proc / "4242" / "cmdline").write_bytes(b"python\0train_policy.py\0")
    fake = tmp_path / "fake_compile.py"
    fake.write_text(T3.FAKE_COMPILE)
    fake.with_name("fake_compile.json").write_text(json.dumps({"arglog": str(tmp_path / "a.jsonl"), "rc": 0}))
    e = {"S1P2_COMPILE_CMD": f"{sys.executable} {fake}", "S1P2_REPO": str(r["root"]), "S1P2_PROC": str(proc),
         "S1P2_PY": sys.executable}
    res = T3._launch(["--approval", "P-960", "--pins", str(pins), "--dry-run", str(tmp_path / "out")], e)
    said = "block" in res.stdout.lower() and "skip" in res.stdout.lower()
    assert res.returncode == 2 or said, ("out-of-block specs pass the dry run and its report does not say the "
                                         f"block check was skipped: {res.returncode} {res.stdout!r}")
