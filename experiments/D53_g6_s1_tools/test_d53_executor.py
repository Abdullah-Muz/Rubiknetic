"""D53 T-1: the real adapter ``rubiknetic.g6.seq_tour_adapter.SeqTourG6Executor`` and the real start path
``real_start`` driven by a FAKE ``seq_tour`` module (replays tours of round 4; no MuJoCo, no simulation). The
frozen ``experiments/D28_g4_planner/seq_tour.py`` is only parsed as text, never imported. No pilot_r2 file is read."""
from __future__ import annotations

import argparse
import json
import pickle
import shutil
import sys
import types

import pytest

import d53_common as C
import d53_testutil as U
import g6_exec as X
import g6_fake_executor as F
import g6_integrity as GI
import real_start as RS
from rubiknetic.g6 import g4_freeze as G4F
from rubiknetic.g6 import seq_tour_adapter as STA

R4 = X.R4
DEV = {t: int(t[1:]) for t in F.D10_TIDS}
OUT_OF_GUARD = {t: int(t[1:]) + 400000 for t in F.D10_TIDS}
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
HOST = {"wall_s", "loadavg_start", "free_mem_gb_start", "peak_rss_mb", "array_files", "mem_wait", "start_head",
        "runner", "manifest_commit"}
SEQ_TOUR_FROZEN = C.REPO / STA.FROZEN_DIR_REL / "seq_tour.py"


@pytest.fixture(autouse=True)
def _clean_seq_tour():
    """Each test imports the fake afresh; the frozen seq_tour is never imported."""
    sys.modules.pop("seq_tour", None)
    yield
    m = sys.modules.pop("seq_tour", None)
    assert m is None or "fake_seq_tour" in str(getattr(m, "__file__", ""))
    while str(U.FAKE_SEQ_TOUR_DIR) in sys.path:
        sys.path.remove(str(U.FAKE_SEQ_TOUR_DIR))


@pytest.fixture
def fake_cfg(tmp_path, monkeypatch):
    p = tmp_path / "fake_seq_tour.json"

    def set_(outcome=None, robot=None):
        p.write_text(json.dumps({"outcome": outcome or {}, "calls": str(tmp_path / "calls.jsonl"),
                                 "state_dir": str(tmp_path), "robot": robot}))
        monkeypatch.setenv("D53_FAKE_SEQ_TOUR", str(p))
        return tmp_path / "calls.jsonl"
    return set_


def ex(pre_d42_fixture=False):
    return STA.SeqTourG6Executor(U.FAKE_SEQ_TOUR_DIR, pre_d42_fixture=pre_d42_fixture)


def _run(out, d, doc, executor, **kw):
    doc2, info = X.load_g6_trials(doc, base=d)
    kw.setdefault("in_process", True)
    kw.setdefault("check_git", False)
    kw.setdefault("mem_available", lambda: 10.0)
    kw.setdefault("find_workers", lambda o: [])
    kw.setdefault("load_retry_sleep_s", 0.0)
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=executor, code=CODE,
                     log=lambda s: None, **kw)


def _records(out):
    return {p.name: json.loads(p.read_text()) for p in sorted(out.rglob("*.json")) if p.name != R4.MANIFEST}


# ------------------------------------------------------------------------------------------------ static copies
def test_copies_match_the_frozen_sources():
    st = U.module_constants(SEQ_TOUR_FROZEN)
    assert st["RUNNER_ENV"] == STA.RUNNER_ENV_COPY == X.SEED_GUARD_ENV
    assert tuple(map(tuple, st["SEEDS_OK"])) == STA.SEEDS_OK_COPY == X.SEEDS_OK_COPY
    assert STA.ARRAY_NAMES == tuple(R4.ARRAY_NAMES)
    params = U.function_params(SEQ_TOUR_FROZEN, "scored_tour")
    assert all(k in params for k in STA.SCORED_TOUR_KEYWORDS), params
    fake = U.module_constants(U.FAKE_SEQ_TOUR_DIR / "seq_tour.py")
    assert fake["RUNNER_ENV"] == st["RUNNER_ENV"] and fake["SEEDS_OK"] == st["SEEDS_OK"]
    assert fake["RETRY_MAX_TOUR"] == st["RETRY_MAX_TOUR"] == X.RETRY_MAX_TOUR_IN_FORCE


def test_interface_check_of_the_fake_and_of_broken_modules():
    e = ex()
    assert STA.interface_problems(e._mod()) == []
    assert STA.interface_problems(types.SimpleNamespace()) and "lacks" in STA.interface_problems(types.SimpleNamespace())[0]
    good = sys.modules["seq_tour"]
    bad = types.SimpleNamespace(**{n: getattr(good, n) for n in STA.INTERFACE})
    bad.RUNNER_ENV = "OTHER"
    assert any("RUNNER_ENV" in p for p in STA.interface_problems(bad))
    bad = types.SimpleNamespace(**{n: getattr(good, n) for n in STA.INTERFACE})
    bad.scored_tour = lambda seed, hold, plan_path: None
    assert any("no parameter" in p for p in STA.interface_problems(bad))
    bad = types.SimpleNamespace(**{n: getattr(good, n) for n in STA.INTERFACE})
    bad.SEEDS_OK = ((1, 2),)
    assert any("SEEDS_OK" in p for p in STA.interface_problems(bad))


def test_a_seq_tour_from_another_folder_is_a_load_error(tmp_path):
    other = types.ModuleType("seq_tour")
    other.__file__ = str(tmp_path / "seq_tour.py")
    sys.modules["seq_tour"] = other
    with pytest.raises(STA.InterfaceError, match="loaded from"):
        ex()._mod()
    sys.modules.pop("seq_tour")
    assert ex().simulation_started() is False


def test_picklable_and_artifact_paths():
    e = pickle.loads(pickle.dumps(ex()))
    assert e.seq_tour_dir == str(U.FAKE_SEQ_TOUR_DIR.resolve())
    assert e.artifact_paths()[0].endswith("FAKE_MAGNET_TABLE.txt") and e.retry_max_tour() == 3
    assert RS.real_executor().seq_tour_dir.endswith("D28_g4_planner")          # constructed, never loaded


# ----------------------------------------------------------------------------------------- through g6_exec.execute
def test_d42_keys_match_the_frozen_criteria():
    import d49_readonly as RO
    assert STA.D42_ONLINE_RULE_KEYS == tuple(RO.criteria().D42_ONLINE_RULES)


def test_dev_seed_run_equals_the_fake_executor_run(tmp_path, fake_cfg):
    """With the TESTS-ONLY pre_d42_fixture switch (it changes nothing for a record of today's robot), the adapter run equals D49's
    FakeExecutor run record for record."""
    calls = fake_cfg()
    d = tmp_path / "fx"
    doc, src = F.d10_fixture_trials(d, DEV, 500000)
    assert _run(tmp_path / "real", d, doc, ex(pre_d42_fixture=True)) == 6
    assert _run(tmp_path / "fake", d, doc, F.FakeExecutor(src), attempt_registry=tmp_path / "reg2.jsonl") == 6
    a, b = _records(tmp_path / "real"), _records(tmp_path / "fake")
    assert set(a) == set(b) and len(a) == 6
    for k in a:
        assert {f: v for f, v in a[k].items() if f not in HOST} == {f: v for f, v in b[k].items() if f not in HOST}, k
    c = [json.loads(x) for x in calls.read_text().splitlines()]
    assert len(c) == 6 and all(x["scored_seeds"] is None and x["fault"] is None and x["fault_op"] is None for x in c)
    v = X.run_verdict(tmp_path / "real", trials=doc, plan_root=d, code=CODE, git=lambda *a: "")
    assert v["aggregate"]["k_success"] == 2 and v["integrity_status"] is None


def test_records_without_d42_fields_fail_and_with_them_pass_the_adapter(tmp_path, fake_cfg):
    """D53-M2: the default adapter turns every record of a robot before D42 into a failing harness record; the records of
    today's robot pass the adapter (their values are judged by the criteria)."""
    fake_cfg(robot="D10")
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    assert _run(tmp_path / "bare", d, doc, ex()) == 6
    bare = _records(tmp_path / "bare")
    assert all("lacks the D42 fields" in r.get("harness_exception", "") for r in bare.values())
    fake_cfg()
    assert _run(tmp_path / "d42", d, doc, ex(), attempt_registry=tmp_path / "reg2.jsonl") == 6
    good = _records(tmp_path / "d42")
    assert all(not r.get("harness_exception") and isinstance(r.get("carry_logs"), dict) for r in good.values())
    assert STA.d42_field_problems({"carry_logs": {}, "online_rules": {"carry_loss": 1}})


def test_a_record_of_the_robot_before_aiming_fails_in_the_adapter(tmp_path, fake_cfg):
    """P-277: the robot of round 3 wrote every D42 field; without the new ones its records become failing harness records."""
    fake_cfg(robot="PR3")
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, {"s28145": DEV["s28145"], "s28146": DEV["s28146"]}, 500000)
    assert _run(tmp_path / "old", d, doc, ex()) == 2
    old = _records(tmp_path / "old")
    assert len(old) == 2 and all("not one of the robot since round 4" in r.get("harness_exception", "") for r in old.values())
    good = U.todays_record()
    assert STA.round4_field_problems(good) == [] and STA.d42_field_problems(good) == []
    for change in (lambda r: r.pop("aim"), lambda r: r["aim"].pop("not_aimed"), lambda r: r.pop("turn_places"), lambda r: r["online_rules"].update(A7d_fingers=1),
                   lambda r: r["online_rules"].pop("aim"), lambda r: r.update(online_rules=None)):
        r = U.todays_record()
        change(r)
        assert STA.round4_field_problems(r)


def test_a_void_start_is_a_failed_solve_for_being_void_not_a_crash_of_ours(tmp_path, fake_cfg):
    """Second reading, finding 6: the frozen run returns after a void start, before carry_logs and turn_places exist."""
    fake_cfg({str(DEV["s28145"]): "void"})
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, {k: DEV[k] for k in ("s28145", "s28146")}, 500000)
    assert _run(tmp_path / "out", d, doc, ex()) == 2
    tid = f"g6f_{DEV['s28145']}"
    rec = next(r for r in _records(tmp_path / "out").values() if r.get("trial_id") == tid)
    assert rec["void"] is True and not rec.get("harness_exception") and "carry_logs" not in rec
    v = X.run_verdict(tmp_path / "out", trials=doc, plan_root=d, code=CODE, git=lambda *a: "")
    t = v["trials"][tid]
    assert t["pass"] is False and (t["reason_g6"]["rule"], t["reason_g6"]["sub_label"]) == ("M3", "void_start") and v["crashes"]["of_our_own"] == 0
    assert v["aggregate"]["k_success"] == 1 and v["integrity_status"] is None, v["integrity_problems"]


def test_adapter_refuses_g4_reserved_seeds_before_seq_tour(fake_cfg):
    """G6 uses none of 28151-28199 (G4 round-3 proposal rev 2 on P-208): the adapter raises before scored_tour is
    called (the fake seq_tour's SEEDS_OK would admit them), whatever guard_seeds holds."""
    calls = fake_cfg()
    assert STA.G4_RESERVED_SEEDS == X.G4_RESERVED_SEEDS == (28151, 28199)
    for s in (28151, 28163, 28172, 28173, 28199):
        view = {"tid": f"t{s}", "seed": s, "hold": "c1", "plan_path": "unused.json"}
        for guard in (None, [s]):
            with pytest.raises(ValueError, match="G4_RESERVED_SEEDS"):
                ex().run_tour(view, guard)
    assert not calls.exists() and "seq_tour" not in sys.modules                  # never reached the fake


def test_runner_seeds_path_passes_the_manifest_seeds_and_the_marker(tmp_path, fake_cfg):
    calls = fake_cfg()
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, OUT_OF_GUARD, 100000, seed_guard="runner_seeds")
    assert _run(tmp_path / "out", d, doc, ex()) == 6
    c = [json.loads(x) for x in calls.read_text().splitlines()]
    assert all(x["scored_seeds"] == sorted(OUT_OF_GUARD.values()) and x["marker"] for x in c)
    assert X.os.environ.get(X.SEED_GUARD_ENV) is None                            # restored after execute


@pytest.mark.parametrize("outcome,needle", [("harness_error", "controller exception"), ("unbound", "not bound"),
                                            ("bad_arrays", "outside"), ("not_tuple", "not (record, arrays)")])
def test_failures_after_the_first_step_become_harness_records(tmp_path, fake_cfg, outcome, needle):
    fake_cfg({str(DEV["s28145"]): outcome})
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    assert _run(tmp_path / "out", d, doc, ex()) == 6
    rec = next(r for r in _records(tmp_path / "out").values() if r.get("trial_id") == f"g6f_{DEV['s28145']}")
    assert rec.get("harness_exception") and needle in json.dumps(rec["harness_exception"]), rec.get("harness_exception")


def test_load_error_interrupts_without_a_record(tmp_path, fake_cfg):
    fake_cfg({str(DEV["s28145"]): "load_error"})
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    with pytest.raises(X.Interrupted, match="model load failed"):
        _run(tmp_path / "out", d, doc, ex())
    assert not [r for r in _records(tmp_path / "out").values() if r.get("trial_id") == f"g6f_{DEV['s28145']}"]


# ---------------------------------------------------------------------------------------------- real_start (T-1/T-2)
@pytest.fixture
def started(tmp_path, fake_cfg):
    if shutil.which("git") is None:
        pytest.skip("git not on PATH")
    fake_cfg()
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    sha = GI.registered_list_sha256(doc)
    r = U.freeze_repo(tmp_path / "repo", U.approval_row("P-950", sha) + "\n")
    pin = tmp_path / "pin.json"
    pin.write_text(json.dumps(G4F.make_pin(r["git"], r["freeze"], "P-900")))
    texts = [("log", (r["root"] / "docs" / "DECISION_LOG.md").read_text())]
    prep = dict(repo=r["root"], enabled=True, pin_path=pin, git=r["git"], texts=texts, executor=ex(),
                env_fn=lambda: dict(ENV), arts_fn=lambda executor, plan_hashes: {**U.ROUND_FILES, **plan_hashes},
                disk_free_gb=lambda: 100.0, location=False)
    ekw = dict(in_process=True, check_git=False, code=CODE, mem_available=lambda: 10.0, find_workers=lambda o: [],
               load_retry_sleep_s=0.0)
    return {"r": r, "pin": pin, "d": d, "doc": doc, "prep": prep, "ekw": ekw, "sha": sha, "log": texts[0][1]}


def _args(out, approval="P-950", **kw):
    return argparse.Namespace(out=out, approval=approval, workers=None, stop_after=kw.get("stop_after"),
                              stop_point=kw.get("stop_point"))


def test_real_start_runs_and_records_pin_and_approval(tmp_path, started):
    s = started
    doc, info = X.load_g6_trials(s["doc"], base=s["d"])
    out = tmp_path / "run"
    rc = RS.main_real_start(_args(out), doc, info, log=lambda m: None, execute_kw=s["ekw"], **s["prep"])
    assert rc == X.EXIT_OK
    man = json.loads((out / R4.MANIFEST).read_text())
    assert man["environment"]["g4_freeze"]["commit"] == s["r"]["freeze"]
    assert man["environment"]["g6_approval"]["id"] == "P-950"
    assert man["environment"]["g6_approval"]["registered_list_sha256"] == s["sha"]
    assert man["commit"] == U.git(s["r"]["root"], "rev-parse", "HEAD") + "+smoke"
    assert len(list(out.rglob("*.json"))) == 7                                    # manifest + 6 records
    # resume with another approval or another pin is refused before anything is written
    with pytest.raises(X.Refusal, match="differs from the first start"):
        RS.main_real_start(_args(out, "P-955"), doc, info, log=lambda m: None, execute_kw=s["ekw"],
                           **{**s["prep"], "texts": [("log", s["log"] + U.approval_row("P-955", s["sha"]) + "\n")]})
    other = json.loads(s["pin"].read_text())
    U.write(s["r"]["root"], "other.txt", "x\n")
    U.git(s["r"]["root"], "commit", "-qam", "later")
    newer = G4F.make_pin(s["r"]["git"], "HEAD", "P-901")
    p2 = tmp_path / "pin2.json"
    p2.write_text(json.dumps(newer))
    log2 = s["log"] + U.signoff_row("P-901", newer["commit"]) + "\n"
    with pytest.raises(X.Refusal, match="G4 freeze pin differs"):
        RS.main_real_start(_args(out), doc, info, log=lambda m: None, execute_kw=s["ekw"],
                           **{**s["prep"], "pin_path": p2, "texts": [("log", log2)]})
    assert other["commit"] != newer["commit"]


def test_real_start_interrupt_and_resume(tmp_path, started, fake_cfg):
    """An out-of-memory error in the tour (once) interrupts the start (exit 3, no record); the same command resumes.
    (--stop-after is not used here: like G4's, it ends the process at the stop point by design.)"""
    s = started
    fake_cfg({str(DEV["s28147"]): "memory_error_once"})
    doc, info = X.load_g6_trials(s["doc"], base=s["d"])
    out = tmp_path / "run"
    assert RS.main_real_start(_args(out), doc, info, log=lambda m: None, execute_kw=s["ekw"],
                              **s["prep"]) == X.EXIT_INTERRUPTED
    assert len(_records(out)) == 2
    assert RS.main_real_start(_args(out), doc, info, log=lambda m: None, execute_kw=s["ekw"], **s["prep"]) == 0
    assert len(R4.read_lines(out / R4.STARTS)) == 2


@pytest.mark.parametrize("change,needle", [
    ({"enabled": False}, "REAL_EXECUTION_ENABLED"),
    ({"texts": [("log", "| P-950 | G4 only, approved SHA |\n")]}, "does not mention G6"),
    ({"texts": [("log", "")]}, "is not a row"),
    ({"texts": [("log", "| P-950 | G6 machine time approved |\n")]}, "does not quote"),
    ({"texts": [("log", "| P-950 | G6 machine time NOT approved; list SHA |\n")]}, "is not an approval"),
    ({"texts": [("log", "| P-950 | G6 machine time for list SHA |\n")]}, "does not say 'approved'"),
    ({"executor": "FIXTURE"}, "pre_d42_fixture"),
    ({"pin_path": "MISSING"}, "no G4 freeze pin"),
])
def test_real_start_gates(tmp_path, started, change, needle):
    s = started
    prep = {**s["prep"], **change}
    if prep["pin_path"] == "MISSING":
        prep["pin_path"] = tmp_path / "none.json"
    if prep["executor"] == "FIXTURE":
        prep["executor"] = ex(pre_d42_fixture=True)
    if "texts" in change:
        signoff = U.signoff_row("P-900", s["r"]["freeze"]) + "\n"            # P7 still holds; only P-950 changes
        prep["texts"] = [(k, signoff + t.replace("SHA", s["sha"])) for k, t in change["texts"]]
    doc, info = X.load_g6_trials(s["doc"], base=s["d"])
    with pytest.raises(X.Refusal, match=needle):
        RS.main_real_start(_args(tmp_path / "run"), doc, info, log=lambda m: None, execute_kw=s["ekw"], **prep)
    assert not (tmp_path / "run").exists()


def test_real_start_refuses_when_frozen_paths_moved(tmp_path, started):
    s = started
    U.write(s["r"]["root"], "a/x.py", "X = 9\n")
    U.git(s["r"]["root"], "commit", "-qam", "frozen change after the freeze")
    doc, info = X.load_g6_trials(s["doc"], base=s["d"])
    with pytest.raises(X.Refusal, match="changed since the freeze"):
        RS.main_real_start(_args(tmp_path / "run"), doc, info, log=lambda m: None, execute_kw=s["ekw"], **s["prep"])
    with pytest.raises(X.Refusal, match="no --approval"):
        RS.prepare(tmp_path / "run", doc, None, **s["prep"])


def test_real_start_artifact_failure_is_a_refusal(tmp_path, started):
    s = started

    def boom(executor, plan_hashes):
        raise RuntimeError("no model file")
    doc, info = X.load_g6_trials(s["doc"], base=s["d"])
    with pytest.raises(X.Refusal, match="artifact SHA-256s cannot be computed"):
        RS.prepare(tmp_path / "run", doc, "P-950", **{**s["prep"], "arts_fn": boom})


@pytest.mark.parametrize("env,files,needle", [
    ({"numpy": "9.9"}, {}, "numpy is 9.9 here, G4's practice round 4 flew with fake"),
    ({"mujoco": None}, {}, "mujoco is None here"),
    ({}, {"robot/model.xml": "9" * 64}, "robot file is not the one of G4's practice round 4: robot/model.xml"),
    ({}, {"robot/table.npz": None}, "robot file of G4's practice round 4 is missing: robot/table.npz"),
    ({}, {"robot/new.stl": "4" * 64}, "robot file that G4's practice round 4 did not have: robot/new.stl"),
])
def test_real_start_refuses_another_robot_than_the_practice_round_flew(tmp_path, started, fake_cfg, env, files, needle):
    """At a first start, at a resume and at the re-run; nothing is written."""
    s = started
    doc, info = X.load_g6_trials(s["doc"], base=s["d"])
    kw = dict(log=lambda m: None, execute_kw=s["ekw"])
    other = {**s["prep"], "env_fn": lambda: {**ENV, **env}, "arts_fn": lambda executor, plan_hashes: {k: v for k, v in {**U.ROUND_FILES, **files, **plan_hashes}.items() if v}}
    with pytest.raises(X.Refusal) as e:
        RS.main_real_start(_args(tmp_path / "run"), doc, info, **kw, **other)
    assert needle in str(e.value) and not (tmp_path / "run").exists() and not s["ekw"].get("attempt_registry", tmp_path / "none").exists()
    out = tmp_path / "half"
    fake_cfg({str(DEV["s28147"]): "memory_error_once"})                          # interrupts the start once
    assert RS.main_real_start(_args(out), doc, info, **kw, **s["prep"]) == X.EXIT_INTERRUPTED
    before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    with pytest.raises(X.Refusal, match="practice round"):
        RS.main_real_start(_args(out), doc, info, **kw, **other)
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == before
    assert RS.main_real_start(_args(out), doc, info, **kw, **s["prep"]) == 0
    (tmp_path / "trials.json").write_text(json.dumps(s["doc"]))
    a = argparse.Namespace(out=out, rerun_out=tmp_path / "r10", trials=tmp_path / "trials.json", base=s["d"], approval="P-950")
    with pytest.raises(X.Refusal, match="practice round"):
        RS.rerun_real_start(a, log=lambda m: None, execute_kw={**s["ekw"], "attempt_registry": tmp_path / "reg.jsonl"}, **other)
    assert not (tmp_path / "r10").exists()


def test_rerun_real_start_reruns_the_selected_trial(tmp_path, started):
    s = started
    doc, info = X.load_g6_trials(s["doc"], base=s["d"])
    out = tmp_path / "run"
    assert RS.main_real_start(_args(out), doc, info, log=lambda m: None, execute_kw=s["ekw"], **s["prep"]) == 0
    tf = tmp_path / "trials.json"
    tf.write_text(json.dumps(s["doc"]))
    a = argparse.Namespace(out=out, rerun_out=tmp_path / "r10", trials=tf, base=s["d"], approval="P-950")
    ekw = {k: v for k, v in s["ekw"].items()}
    ekw["attempt_registry"] = tmp_path / "reg_r10.jsonl"
    assert RS.rerun_real_start(a, log=lambda m: None, execute_kw=ekw, **s["prep"]) == 0
    again = _records(tmp_path / "r10")
    assert len(again) == 1                                                       # one trial per stage (G-24 (ii))
    (name, rec), = again.items()
    first = _records(out)[name]
    drop = HOST | {"start_k"}
    assert {k: v for k, v in rec.items() if k not in drop} == {k: v for k, v in first.items() if k not in drop}


# ------------------------------------------------------------------------ the CLIs (patches 0001 / 0003 applied)
# Since the g6-s1-tools merge into g6-offline-tools (2026-12-20) patches 0001 and 0003 are applied on that branch, so
# these tests run unconditionally (a checkout where the wiring is missing fails them instead of skipping).
PATCHED = "D53RS" in (C.D49 / "g6_exec.py").read_text(encoding="utf-8")
PATCHED_RERUN = "D53RS" in (C.D49 / "g6_rerun.py").read_text(encoding="utf-8")


def test_patched_cli_reaches_real_start_and_refuses_without_a_pin(tmp_path, monkeypatch, capsys):
    assert PATCHED, "patch 0001 (g6_exec wiring) is not applied in this checkout"
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    tf = d / "trials.json"
    tf.write_text(json.dumps(doc))
    monkeypatch.setattr(X, "REAL_EXECUTION_ENABLED", True)
    monkeypatch.setattr(RS, "PIN_FILE", tmp_path / "no_pin.json")
    rc = X.main(["smoke", "--trials", str(tf), "--out", str(tmp_path / "run"), "--base", str(d), "--approval",
                 "P-950", "--attempt-registry", str(tmp_path / "reg.jsonl")])
    err = capsys.readouterr().err
    assert rc == X.EXIT_REFUSED and "refusing a real G6 start" in err and "G4 freeze pin" in err
    assert not (tmp_path / "run").exists() and not (tmp_path / "reg.jsonl").exists()


def test_patched_rerun_cli_reaches_real_start_and_refuses_without_a_pin(tmp_path, monkeypatch, capsys):
    import g6_rerun as GR
    assert PATCHED_RERUN, "patch 0003 (g6_rerun wiring) is not applied in this checkout"
    d = tmp_path / "fx"
    doc, _ = F.d10_fixture_trials(d, DEV, 500000)
    tf = d / "trials.json"
    tf.write_text(json.dumps(doc))
    args = ["run", "--out", str(tmp_path / "run"), "--rerun-out", str(tmp_path / "r10"), "--trials", str(tf),
            "--base", str(d), "--approval", "P-950", "--attempt-registry", str(tmp_path / "reg.jsonl")]
    assert GR.main(args) == X.EXIT_REFUSED                                        # REAL_EXECUTION_ENABLED = False
    assert "REAL_EXECUTION_ENABLED = False" in capsys.readouterr().err
    monkeypatch.setattr(X, "REAL_EXECUTION_ENABLED", True)
    monkeypatch.setattr(RS, "PIN_FILE", tmp_path / "no_pin.json")
    assert GR.main(args) == X.EXIT_REFUSED
    err = capsys.readouterr().err
    assert "refusing a real G6 start" in err and "G4 freeze pin" in err
    assert not (tmp_path / "r10").exists() and not (tmp_path / "reg.jsonl").exists()


def test_cli_attempt_registry_reaches_execute(tmp_path):
    """D49 F-4 through real_start: the CLI's --attempt-registry is passed to execute; an explicit execute_kw wins."""
    a = argparse.Namespace(attempt_registry=tmp_path / "reg.jsonl")
    assert RS.cli_execute_kw(a, {"in_process": True}) == {"attempt_registry": tmp_path / "reg.jsonl",
                                                          "in_process": True}
    assert RS.cli_execute_kw(a, {"attempt_registry": tmp_path / "x"})["attempt_registry"] == tmp_path / "x"
    assert RS.cli_execute_kw(argparse.Namespace(out=tmp_path), None) == {}
