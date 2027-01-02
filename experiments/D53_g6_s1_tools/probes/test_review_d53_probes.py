"""Tests from the probes of REVIEW_D53_INDEPENDENT.md (independent review of the D53 G6 S1 tools, branch
g6-s1-tools at 9d5f782). UNSCORED; fake ``seq_tour`` / fake compile command only; no simulation, compile or rendering;
no pilot_r2 file read; nothing outside pytest's tmp_path is written (the repository's decision log is only read,
through git, at HEAD).

The review's 13 probes were ``xfail(strict=True)`` while the code did not refuse. Since the fixes (2026-12-20) each is
an ordinary test that asserts the refusal, named by its finding id; where the probe's input would now be refused for
an earlier reason (for example a row without the list hash), the input was completed so that the test isolates the
finding, and a positive control shows what does open the gate.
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
    """As test_d53_executor.started: a throwaway 'G4 freeze' repository with the sign-off row P-900 and the approval
    row P-950 quoting the list hash, its pin, the D49 D10 fixture list, the fake seq_tour (records of round 4, which hold the D42 fields)."""
    if shutil.which("git") is None:
        pytest.skip("git not on PATH")
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    sha = GI.registered_list_sha256(doc)
    r = U.freeze_repo(tmp_path / "repo", U.approval_row("P-950", sha) + "\n")
    pin = tmp_path / "pin.json"
    pin.write_text(json.dumps(G4F.make_pin(r["git"], r["freeze"], "P-900")))
    log = (r["root"] / "docs" / "DECISION_LOG.md").read_text()
    prep = dict(repo=r["root"], enabled=True, pin_path=pin, git=r["git"], texts=[("log", log)], executor=ex(),
                env_fn=lambda: dict(ENV), arts_fn=lambda executor, plan_hashes: {**U.ROUND_FILES, **plan_hashes},
                disk_free_gb=lambda: 100.0, location=False)
    ekw = dict(in_process=True, check_git=False, code=CODE, mem_available=lambda: 10.0, find_workers=lambda o: [],
               load_retry_sleep_s=0.0, attempt_registry=tmp_path / "reg.jsonl")
    return {"r": r, "pin": pin, "d": d, "doc": doc, "prep": prep, "ekw": ekw, "log": log, "tmp": tmp_path,
            "sha": sha, "signoff": U.signoff_row("P-900", r["freeze"]) + "\n"}


def _args(out, approval="P-950"):
    return argparse.Namespace(out=out, approval=approval, workers=None, stop_after=None, stop_point=None)


def _start(s, out, doc=None, approval="P-950", ekw=None, **prep_over):
    doc2, info = X.load_g6_trials(doc or s["doc"], base=s["d"])
    return RS.main_real_start(_args(out, approval), doc2, info, log=lambda m: None, execute_kw=ekw or s["ekw"],
                              **{**s["prep"], **prep_over})


# ------------------------------------------------------------------------------------------- S2 approval gate
def test_H1_rows_that_are_not_a_g6_run_approval_do_not_open_the_gate(started):
    s = started
    doc = X.load_g6_trials(s["doc"], base=s["d"])[0]
    # (a) rows committed in this repository's decision log at HEAD (P-194: memory fixes for the G4 pilot; P-204: G6
    #     judging clarifications; P-204 is on main, not yet at this branch's HEAD) are not a machine-time approval of a
    #     G6 run
    texts = C.decision_log_texts(C.REPO)
    if not texts:
        pytest.skip("git cannot read this checkout's HEAD:docs/DECISION_LOG.md")
    present = [pid for pid in ("P-194", "P-204") if C.find_row(texts, pid)[0] is not None]
    assert present, "neither P-194 nor P-204 is a row at HEAD"
    for pid in present:
        with pytest.raises(X.Refusal, match=f"{pid} does not quote"):
            RS.prepare(s["tmp"] / "run", doc, pid, **{**s["prep"], "texts": texts + [("log", s["signoff"])]})
    # (b) a row that REFUSES the run does not open the gate, even when it quotes the list hash
    for row in (f"| P-951 | **G6 real start NOT approved; deferred until G4 sign-off; list {s['sha']}** |\n",
                "| P-951 | **G6 real start NOT approved; deferred until G4 sign-off** |\n"):
        with pytest.raises(X.Refusal, match="P-951"):
            RS.prepare(s["tmp"] / "run", doc, "P-951", **{**s["prep"], "texts": [("log", s["signoff"] + row)]})
    # positive control: the fixture's approval row quoting the list hash opens it
    assert RS.prepare(s["tmp"] / "run", doc, "P-950", **s["prep"])["env"]["g6_approval"]["id"] == "P-950"


def test_H1_one_approval_row_does_not_open_runs_of_another_trial_list(started):
    s = started
    sha_a = GI.registered_list_sha256(s["doc"])
    log = s["log"] + U.approval_row("P-953", sha_a) + "\n"
    assert _start(s, s["tmp"] / "run_a", approval="P-953", texts=[("log", log)]) == X.EXIT_OK
    d2 = s["tmp"] / "fx_b"
    doc_b, _ = F.d10_fixture_trials(d2, DEV, 500000, compute_cap_h=99.0)       # another list (other config)
    assert GI.registered_list_sha256(doc_b) != sha_a
    doc_b2, info_b = X.load_g6_trials(doc_b, base=d2)
    with pytest.raises(X.Refusal, match="does not quote " + GI.registered_list_sha256(doc_b)):
        RS.main_real_start(_args(s["tmp"] / "run_b", "P-953"), doc_b2, info_b, log=lambda m: None,
                           execute_kw={**s["ekw"], "attempt_registry": s["tmp"] / "reg_b.jsonl"},
                           **{**s["prep"], "texts": [("log", log)]})
    assert not (s["tmp"] / "run_b").exists()


@needs_git
def test_M1_uncommitted_approval_row_is_refused(started):
    s = started
    root = s["r"]["root"]
    with open(root / "docs" / "DECISION_LOG.md", "a", encoding="utf-8") as fh:   # NOT committed
        fh.write(U.approval_row("P-952", s["sha"]) + "\n")
    assert U.git(root, "status", "--porcelain")                                 # the row exists only in the checkout
    doc, _info = X.load_g6_trials(s["doc"], base=s["d"])
    with pytest.raises(X.Refusal, match="P-952 is not a row of the committed"):
        RS.prepare(s["tmp"] / "run", doc, "P-952", **{**s["prep"], "texts": None})   # the real reader (HEAD)
    U.git(root, "commit", "-qam", "approval row committed")                     # positive control
    assert RS.prepare(s["tmp"] / "run", doc, "P-952", **{**s["prep"], "texts": None})["env"]["g6_approval"][
        "source"] == C.DECISION_LOG_HEAD_SOURCE


# --------------------------------------------------------------------------------------- resume / re-run gates
def _rerun_args(s, out, approval):
    tf = s["tmp"] / "trials.json"
    tf.write_text(json.dumps(s["doc"]))
    return argparse.Namespace(out=out, rerun_out=s["tmp"] / "r10", trials=tf, base=s["d"], approval=approval)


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
    log2 = s["log"] + U.signoff_row("P-901", newer["commit"]) + "\n" + U.approval_row("P-954", s["sha"], "G6 R10 "
                                                                                       "re-run approved") + "\n"
    ekw = {**s["ekw"], "attempt_registry": s["tmp"] / "r.jsonl"}
    with pytest.raises(X.Refusal, match="original run was made under another G4 freeze pin"):
        RS.rerun_real_start(_rerun_args(s, out, "P-954"), log=lambda m: None, execute_kw=ekw,
                            **{**s["prep"], "pin_path": p2, "texts": [("log", log2)]})
    # the approval must quote the ORIGINAL list's hash (the subset document's own hash is not enough)
    import g6_rerun as GR
    sub_sha = GI.registered_list_sha256(GR.subset_document(s["doc"], GR.select_subset(s["doc"])))
    assert sub_sha != s["sha"]
    log3 = s["log"] + U.approval_row("P-956", sub_sha, "G6 R10 re-run approved") + "\n"
    with pytest.raises(X.Refusal, match="P-956 does not quote " + s["sha"]):
        RS.rerun_real_start(_rerun_args(s, out, "P-956"), log=lambda m: None, execute_kw=ekw,
                            **{**s["prep"], "texts": [("log", log3)]})
    # no original run: refused
    with pytest.raises(X.Refusal, match="original run: no manifest"):
        RS.rerun_real_start(_rerun_args(s, s["tmp"] / "never_run", "P-950"), log=lambda m: None, execute_kw=ekw,
                            **s["prep"])
    assert not (s["tmp"] / "r10").exists()
    # positive control: the original pin and an approval quoting the original list. Without the newer sign-off row: since 2026-12-24 a pin whose row is
    # not the last sign-off row is refused as well (g4_freeze.signoff_problems)
    with pytest.raises(X.Refusal, match="no longer the last G4 sign-off row"):
        RS.rerun_real_start(_rerun_args(s, out, "P-954"), log=lambda m: None, execute_kw=ekw, **{**s["prep"], "texts": [("log", log2)]})
    log4 = log2.replace(U.signoff_row("P-901", newer["commit"]) + "\n", "")
    assert RS.rerun_real_start(_rerun_args(s, out, "P-954"), log=lambda m: None, execute_kw=ekw,
                               **{**s["prep"], "texts": [("log", log4)]}) == X.EXIT_OK


def test_L1_resume_after_the_approval_row_was_rewritten_is_refused(started):
    s = started
    out = s["tmp"] / "run"
    assert _start(s, out) == X.EXIT_OK
    row = U.approval_row("P-950", s["sha"])
    amended = s["log"].replace(row, row.replace("(test row)", "(test row, amended: one trial only)"))      # the last cell stays the user's yes
    withdrawn = s["log"].replace(row, row[:-2] + " WITHDRAWN |")
    assert amended != s["log"] and withdrawn != s["log"]
    with pytest.raises(X.Refusal, match="changed since the first start"):
        _start(s, out, texts=[("log", amended)])
    with pytest.raises(X.Refusal, match="is not an approval"):
        _start(s, out, texts=[("log", withdrawn)])


def test_L2_malformed_manifest_environment_is_a_refusal(started):
    s = started
    out = s["tmp"] / "run"
    out.mkdir()
    pin = G4F.load_pin(s["pin"])
    doc, _info = X.load_g6_trials(s["doc"], base=s["d"])
    for body, needle in (({"environment": {"g4_freeze": G4F.manifest_entry(pin), "g6_approval": "P-950"}},
                          "g6_approval is not a record"),
                         ([1, 2], "not a JSON object"), ({"environment": "x"}, "environment is not a JSON object")):
        (out / R4.MANIFEST).write_text(json.dumps(body))
        with pytest.raises(X.Refusal, match=needle):
            RS.prepare(out, doc, "P-950", **s["prep"])
    (out / R4.MANIFEST).write_text("{not json")
    with pytest.raises(X.Refusal, match="does not parse"):
        RS.prepare(out, doc, "P-950", **s["prep"])


# ------------------------------------------------------------------------------------------------- G4 freeze pin
@needs_git
def test_M4_pin_decision_row_must_be_a_sign_off(tmp_path):
    r = U.freeze_repo(tmp_path / "repo")
    root = r["root"]
    with open(root / "docs" / "DECISION_LOG.md", "a", encoding="utf-8") as fh:
        fh.write(f"| P-903 | G4 PR2 interim at {r['freeze'][:10]}: 4 pass 2 fail, cannot pass; G4 NOT signed off |\n")
    U.git(root, "commit", "-qam", "interim row")
    pin = G4F.make_pin(r["git"], r["freeze"], "P-903")
    log = (root / "docs" / "DECISION_LOG.md").read_text()
    assert any("not a G4 sign-off row" in x for x in G4F.pin_problems(r["git"], pin, log)), \
        "a non-sign-off row validates the G4 freeze pin"


@needs_git
def test_L3_ignored_stray_file_under_a_frozen_path_is_seen(tmp_path):
    r = U.freeze_repo(tmp_path / "repo")
    root = r["root"]
    U.write(root, ".gitignore", "__pycache__/\n*.pyc\n")                          # a non-frozen path
    U.git(root, "add", ".gitignore")
    U.git(root, "commit", "-qm", "ignore bytecode")
    pin = G4F.make_pin(r["git"], r["freeze"], "P-900")
    assert G4F.pin_problems(r["git"], pin) == []
    (root / "pkg" / "injected.pyc").write_bytes(b"\x00" * 16)                     # sourceless module, importable
    assert any("pkg/injected.pyc" in x for x in G4F.pin_problems(r["git"], pin)), \
        "a stray (ignored) module under a frozen folder passes P6"


# ---------------------------------------------------------------------------------------------- adapter / mapping
def test_M2_records_without_the_d42_fields_do_not_pass(tmp_path, fake_cfg):
    (tmp_path / "fake_seq_tour.json").write_text(json.dumps({"state_dir": str(tmp_path), "robot": "D10"}))     # as that robot wrote them; the replayed tours are of round 4 since f8d237d4
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    doc2, info = X.load_g6_trials(doc, base=d)
    X.execute(tmp_path / "run", doc2, info, "abc+smoke", ENV, "abc", executor=ex(), code=CODE, log=lambda s: None,
              in_process=True, check_git=False, mem_available=lambda: 10.0, find_workers=lambda o: [],
              load_retry_sleep_s=0.0, attempt_registry=tmp_path / "reg.jsonl")
    recs = [json.loads(p.read_text()) for p in sorted((tmp_path / "run").rglob("*.json")) if p.name != R4.MANIFEST]
    assert recs and not any("carry_logs" in r for r in recs)                     # the executor part has no D42 fields
    assert all("lacks the D42 fields" in r.get("harness_exception", "") for r in recs)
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


def test_L4_plan_without_spec_provenance_is_refused(fx):
    summ = json.loads((fx["base"] / "compile_summary.json").read_text())
    assert not (summ.get("meta") or {}).get("specs")                             # nothing ties the plan to its spec
    with pytest.raises(TL.BuildError) as e:
        TL.build(fx["specs"], fx["base"] / "compile_summary.json", fx["base"] / "plans", fx["base"],
                 seed_check="none")
    msgs = e.value.args[0]
    assert any("no g6.spec_sha256 provenance" in m for m in msgs) and any("no meta.specs" in m for m in msgs), msgs


def test_L5_reserved_registry_row_is_not_enough(monkeypatch):
    rows = tuple(e for e in SA.REGISTRY if not (e.space == "seed" and e.lo <= 52000 <= e.hi))
    rows += (SA.Entry(52000, 52099, "seed", "reserved", "G6 development sub-block (patch 0004 as written)", "D53 T-5"),)
    monkeypatch.setattr(SA, "REGISTRY", rows)
    assert any("D53-L5" in p for p in TL.registry_problems([52000])), \
        "a list is built for seeds whose G-7 decision row does not exist"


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
    said = "TEST MODE: R7 block / rule check skipped" in res.stdout
    assert res.returncode == 2 or said, ("out-of-block specs pass the dry run and its report does not say the "
                                         f"block check was skipped: {res.returncode} {res.stdout!r}")
    conf = T3._launch(["--approval", "P-960", "--pins", str(pins), "--confirm-compile", str(tmp_path / "out")], e)
    assert conf.returncode == 2 and "needs S1P2_TEST_CONFIRM=1" in conf.stderr      # no silent test-mode compile
    assert not (tmp_path / "out").exists()
