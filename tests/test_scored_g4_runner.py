"""Tests for the G4 scored runner and its run-integrity checker (experiments/E9_scored_g4; pre-registration DRAFT §7).

Every test uses a FAKE executor: no MuJoCo scene, no tour, no simulation. Seeds and config values below are synthetic
test values (no G4 seed is approved, draft §3.4).
"""
from __future__ import annotations

import ast
import importlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
E9 = REPO / "experiments" / "E9_scored_g4"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
# imported by package path (experiments/ is a namespace package) so spawned workers can unpickle run_job
R = importlib.import_module("experiments.E9_scored_g4.run")
I = importlib.import_module("experiments.E9_scored_g4.integrity")

ENV = {"mujoco": "x", "numpy": "x", "scipy": "x", "python": "3", "cpu": "test"}
CFG = {"min_free_mem_gb": 1.0, "min_free_disk_gb": 1.0, "void_policy": "fail",
       "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"}, "seed_ranges": [[1, 99]]}
OPS = [{"op": "b_receive"}, {"op": "turn"}, {"op": "carry"}, {"op": "b_receive"}, {"op": "turn"}]


class _Killed(BaseException):
    """Simulates SIGKILL of the runner at a stop point (files stay as they are)."""


def _kill():
    raise _Killed()


# ---- fake executors ---------------------------------------------------------------------------------------------------
def _arrays(seed):
    return {"trace": {"tr": np.arange(12.0).reshape(3, 4) * seed, "phases": np.array(["H0", "T"])},
            "signals": {"apB": np.full(5, 55.0 + seed), "t": np.linspace(0, 1, 5)}}


def make_exec(behaviour=None):
    """behaviour(trial, calls, cls) -> (rec, arrays) or raises; cls.started marks the first control step."""
    class Exec:
        started = False
        calls = {"n": 0}
        seeds_seen = []

        @classmethod
        def reset_phase(cls):
            cls.started = False

        @classmethod
        def simulation_started(cls):
            return cls.started

        @classmethod
        def run_tour(cls, trial, scored_seeds):
            cls.calls["n"] += 1
            cls.seeds_seen.append(scored_seeds)
            if behaviour is not None:
                return behaviour(trial, cls.calls, cls)
            cls.started = True
            return {"seed": trial["seed"], "hold": trial["hold"], "void": False, "safe_stop": None,
                    "turn_logs": {"t1": {"move": {"core_rot_deg": np.float64(0.5)}}}}, _arrays(trial["seed"])

        @staticmethod
        def teardown():
            pass
    return Exec


class SpawnExec:
    """Module level, so spawned workers can import it."""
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
        return {"seed": trial["seed"], "hold": trial["hold"], "void": False, "worker_pid": os.getpid(),
                "worker_env_mark": os.environ.get(R.RUNNER_ENV)}, _arrays(trial["seed"])

    @staticmethod
    def teardown():
        pass


# ---- trial files --------------------------------------------------------------------------------------------------------
def _doc(root: Path, n=4, mode="smoke", cfg=None, seeds=None, faults=None, exps=None):
    root.mkdir(parents=True, exist_ok=True)
    seeds = seeds or list(range(1, n + 1))
    trials = []
    for i, s in enumerate(seeds):
        ds = s + R.DRAW_OFFSET
        seq = R.scramble_string(ds)
        plan = root / "plans" / f"seq_{ds}.json"
        plan.parent.mkdir(exist_ok=True)
        plan.write_text(json.dumps({"meta": {"moves": seq, "seed": ds}, "ops": OPS, "fail": None}))
        f, fo = (faults[i] if faults else (None, None))
        trials.append({"exp": exps[i] if exps else ("G4-1" if mode == "scored" else "SMOKE"), "tid": f"tour_s{s}",
                       "seed": s, "hold": ("c1", "straddle")[i % 2], "sequence": seq,
                       "plan": f"plans/seq_{ds}.json", "fault": f, "fault_op": fo, "scored": mode == "scored",
                       "draw_seed": ds, "r": 0})
    return {"mode": mode, "config": dict(cfg or CFG), "skipped_draws": [], "trials": trials}


def _arts(root: Path, doc: dict) -> dict:
    a = root / "model.xml"
    if not a.exists():
        a.write_text("<mujoco/>")
    return {"model.xml": R._sha(a.read_bytes()), **doc["plan_hashes"]}


def _setup(tmp_path, **kw):
    root = tmp_path / "repo"
    raw = _doc(root, **kw)
    doc = R.load_trials(raw, plan_root=root)
    return root, raw, doc


def _ex(out, doc, root, executor=None, **kw):
    kw.setdefault("mem_available", lambda: 64.0)
    kw.setdefault("find_workers", lambda out: [])
    kw.setdefault("in_process", True)
    return R.execute(out, doc, "abc", ENV, "abc", executor=executor or make_exec(), arts=_arts(root, doc),
                     check_git=False, log=lambda s: None, **kw)


def _integrity(out, raw, root, mode="smoke", **kw):
    return I.integrity(out, mode=mode, registered=raw["trials"], plan_root=root, repo=root, check_code=False, **kw)


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(R.time, "sleep", lambda s: None)


# ---- copies and static checks -------------------------------------------------------------------------------------------
def test_integrity_copies_agree_with_runner():
    assert I.runner_frozen_paths() == R.FROZEN_PATHS
    assert (I.MANIFEST, I.STARTS, I.LEDGER, I.INTERRUPTED) == (R.MANIFEST, R.STARTS, R.LEDGER, R.INTERRUPTED)
    assert I.ARRAY_NAMES == R.ARRAY_NAMES and I.MAX_STARTS == R.MAX_STARTS == 6
    assert I.TRIAL_FIELDS == R.TRIAL_FIELDS and I.CONFIG_REQUIRED == R.CONFIG_REQUIRED
    assert I.TMP_SUFFIXES == R.TMP_SUFFIXES and R.LOAD_ATTEMPTS == 3


def _literal(path: Path, name: str):
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def test_runner_copies_agree_with_executor_and_validation_plan():
    """Read by parsing the sources: nothing from the executor is imported or run."""
    assert tuple(_literal(REPO / "experiments/D26_handoff_pilot/handoff.py", "HOLDS")) == R.HOLDS
    assert _literal(REPO / "experiments/D28_g4_planner/seq_tour.py", "FAULTS") == R.FAULT_OP_KIND
    vp = (REPO / "docs/VALIDATION_PLAN.md").read_text(encoding="utf-8")
    tax = vp.split("## Failure taxonomy", 1)[1].split("##", 1)[0]
    import re
    assert tuple(re.findall(r"`([A-Z_]+)`", tax)) == R.TAXONOMY


def test_integrity_imports_no_executor_or_runner():
    tree = ast.parse((E9 / "integrity.py").read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0])
    assert not mods & {"seq_tour", "handoff", "signals", "two_arm", "tour", "run", "mujoco", "experiments"}, mods


def test_runner_holds_no_seed_values():
    """§3.4: no seed is approved; the runner must take every seed from the trial file."""
    src = (E9 / "run.py").read_text(encoding="utf-8")
    for bad in ("33000", "33500", "533000", "28145", "SEEDS_OK"):
        assert bad not in src, bad


# ---- trial file validation ----------------------------------------------------------------------------------------------
def _refused(raw, root, match):
    with pytest.raises(SystemExit, match=match) as e:
        R.load_trials(raw, plan_root=root)
    assert e.value.code == 2


def test_trial_file_validation(tmp_path):
    root = tmp_path / "repo"
    raw = _doc(root)
    doc = R.load_trials(raw, plan_root=root)
    assert all(len(t["plan_sha256"]) == 64 for t in doc["trials"]) and len(doc["plan_hashes"]) == 4
    for k in R.CONFIG_REQUIRED:
        bad = json.loads(json.dumps(raw))
        bad["config"][k] = None
        _refused(bad, root, f"{k} is required")
    bad = json.loads(json.dumps(raw))
    bad["config"]["void_policy"] = "replace"                        # D5 (b): not chosen, not implemented
    _refused(bad, root, "not implemented")
    bad = json.loads(json.dumps(raw))
    bad["config"]["failure_reason_map"]["void_start"] = "VOID"
    _refused(bad, root, "taxonomy")
    bad = json.loads(json.dumps(raw))
    bad["trials"][0]["draw_seed"] += 1
    _refused(bad, root, "draw_seed")
    bad = json.loads(json.dumps(raw))
    bad["trials"][1]["sequence"] = "U U U U U U"
    _refused(bad, root, "random_scramble")
    bad = json.loads(json.dumps(raw))
    bad["trials"][2]["seed"] = 500
    _refused(bad, root, "outside the config's seed_ranges")
    bad = json.loads(json.dumps(raw))
    bad["trials"][1]["seed"] = bad["trials"][0]["seed"]
    _refused(bad, root, "used twice")
    bad = json.loads(json.dumps(raw))
    bad["trials"][0]["fault"], bad["trials"][0]["fault_op"] = "TF1", 0      # before any turn
    _refused(bad, root, "at least one turn")
    bad["trials"][0]["fault"], bad["trials"][0]["fault_op"] = "TF3", 3      # op 3 is a b_receive
    _refused(bad, root, "not a turn op")
    bad = json.loads(json.dumps(raw))
    bad["trials"][0]["scored"] = True
    _refused(bad, root, "does not match the file's mode")
    bad = json.loads(json.dumps(raw))
    bad["trials"][0]["hold"] = "c2"
    _refused(bad, root, "hold")
    p = root / raw["trials"][3]["plan"]
    pl = json.loads(p.read_text())
    pl["meta"]["moves"] = "U"
    p.write_text(json.dumps(pl))
    _refused(raw, root, "plan meta")


def test_scored_conditions_and_faults(tmp_path):
    root = tmp_path / "repo"
    raw = _doc(root, n=2, mode="scored", exps=["G4-1", "G4-2"], faults=[(None, None), ("TF1", 3)])
    R.load_trials(raw, plan_root=root)
    raw["trials"][1]["exp"] = "G4-4"                               # TF3's condition with TF1
    _refused(raw, root, "requires fault TF3")
    raw["trials"][1]["exp"] = "SMOKE"
    _refused(raw, root, "not a scored G4 condition")


# ---- run procedure --------------------------------------------------------------------------------------------------------
def test_happy_path_manifest_records_ledger_arrays(tmp_path):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    ex = make_exec()
    assert _ex(out, doc, root, ex) == 4
    man = json.loads((out / R.MANIFEST).read_text())
    assert man["gate"] == "G4" and man["mode"] == "smoke" and man["config"] == CFG
    assert all(t["plan_sha256"] == doc["plan_hashes"][t["plan"]] for t in man["trials"])
    assert set(doc["plan_hashes"]) <= set(man["artifacts"]) and man["frozen_paths"] == R.FROZEN_PATHS
    lines = R.read_lines(out / R.LEDGER)
    assert len(lines) == 4 and len(R.read_lines(out / R.STARTS)) == 1
    for line in lines:
        k = (line["exp"], line["tid"])
        assert R._sha(R.record_path(out, k).read_bytes()) == line["sha256"]
        assert set(line["arrays"]) == {"trace", "signals"}
        for n, h in line["arrays"].items():
            assert R._sha(R.array_path(out, k, n).read_bytes()) == h
        rec = json.loads(R.record_path(out, k).read_text())
        for f in ("experiment", "trial_id", "scored", "smoke", "manifest_commit", "start_head", "draw_seed",
                  "replacement_r", "plan_sha256", "loadavg_start", "free_mem_gb_start", "peak_rss_mb",
                  "failure_reason", "array_files"):
            assert f in rec, f
        assert rec["failure_reason"] is None and rec["smoke"] is True and rec["scored"] is False
        with np.load(R.array_path(out, k, "trace")) as z:
            assert np.array_equal(z["tr"], np.arange(12.0).reshape(3, 4) * rec["seed"])
    assert ex.seeds_seen == [None] * 4                              # smoke: seq_tour's own guard applies
    assert _integrity(out, raw, root)[0] is None


def test_scored_run_passes_manifest_seeds_to_the_executor(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2, mode="scored", exps=["G4-1", "G4-1"])
    ex = make_exec()
    _ex(tmp_path / "results", doc, root, ex)
    assert ex.seeds_seen == [[1, 2], [1, 2]]
    status, probs, _, recs = _integrity(tmp_path / "results", raw, root, mode="scored", frozen_paths=R.FROZEN_PATHS)
    assert status is None, probs
    assert all(r["scored"] and not r["smoke"] for r in recs.values())


def test_one_tour_per_spawned_worker(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    assert _ex(out, doc, root, SpawnExec, in_process=False) == 2
    recs = [json.loads(R.record_path(out, ("SMOKE", t["tid"])).read_text()) for t in doc["trials"]]
    pids = {r["worker_pid"] for r in recs}
    assert len(pids) == 2 and os.getpid() not in pids
    assert all(r["worker_env_mark"] == str(out.resolve()) for r in recs)
    assert R.RUNNER_ENV not in os.environ
    assert _integrity(out, raw, root)[0] is None


@pytest.mark.parametrize("stop_point", R.STOP_POINTS)
def test_kill_and_resume(tmp_path, stop_point):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    with pytest.raises(_Killed):
        _ex(out, doc, root, stop_after=2, stop_point=stop_point, kill=_kill)
    st = _integrity(out, raw, root)[0]
    assert st == ("INCOMPLETE" if stop_point == "after_ledger" else "INVALID")
    assert _ex(out, doc, root) in (2, 3)
    starts = R.read_lines(out / R.STARTS)
    assert len(starts) == 2
    orphans, rec = starts[1]["orphans"], starts[1]["reconciled"]
    n_orph = {"after_array_tmp": 2, "after_array_link": 3, "after_tmp": 3, "after_link": 1, "after_ledger": 0}
    assert len(orphans) == n_orph[stop_point]
    assert len(rec) == (1 if stop_point == "after_link" else 0)
    assert all(R._sha((out / o["moved_to"]).read_bytes()) == o["sha256"] for o in orphans)
    assert not list(out.glob("*/.*.tmp"))                          # the rerun wrote fresh files in their place
    assert len(R.read_lines(out / R.LEDGER)) == 4
    status, probs, _, recs = _integrity(out, raw, root)
    assert status is None and len(recs) == 4, probs


def test_interrupt_then_resume_completes(tmp_path):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    with pytest.raises(R.Interrupted):
        _ex(out, doc, root, stop_after=1)
    assert _integrity(out, raw, root)[0] == "INCOMPLETE"
    assert _ex(out, doc, root) == 3
    assert _integrity(out, raw, root)[0] is None


def test_load_errors_are_retried_at_most_three_times(tmp_path):
    root, raw, doc = _setup(tmp_path, n=1)
    j = {**doc["trials"][0], "commit": "abc", "head": "abc", "start_k": 1, "scored_seeds": None,
         "failure_reason_map": CFG["failure_reason_map"]}

    def flaky(trial, calls, cls):
        if calls["n"] < 3:
            raise FileNotFoundError("empty mesh file")             # before the first control step
        cls.started = True
        return {"seed": trial["seed"]}, {}
    ex = make_exec(flaky)
    key, rec, arrays = R.run_job(j, ex)
    assert ex.calls["n"] == 3 and len(rec["load_retries"]) == 2 and "harness_exception" not in rec

    def never(trial, calls, cls):
        raise ValueError("ParseXML: empty file")
    ex = make_exec(never)
    with pytest.raises(OSError, match="model load failed 3 times"):
        R.run_job(j, ex)
    assert ex.calls["n"] == 3
    out = tmp_path / "results"
    with pytest.raises(R.Interrupted, match="model load failed"):   # an interruption, never a record
        _ex(out, doc, root, make_exec(never))
    assert not R.record_path(out, ("SMOKE", "tour_s1")).exists() and not R.read_lines(out / R.LEDGER)


@pytest.mark.parametrize("exc", [MemoryError(), OSError("disk"), FileNotFoundError("x.npz")],
                         ids=lambda e: type(e).__name__)
def test_memory_and_os_errors_after_start_interrupt(tmp_path, exc):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"

    def boom(trial, calls, cls):
        cls.started = True
        raise exc
    ex = make_exec(boom)
    with pytest.raises(R.Interrupted, match=type(exc).__name__):
        _ex(out, doc, root, ex)
    assert ex.calls["n"] == 1 and not R.read_lines(out / R.LEDGER)
    assert _ex(out, doc, root) == 2                                  # resumable
    assert _integrity(out, raw, root)[0] is None


def test_other_exception_after_start_is_a_failing_record(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"

    def bug(trial, calls, cls):
        cls.started = True
        if trial["seed"] == 2:
            raise ValueError("a genuine bug")
        return {"seed": trial["seed"]}, _arrays(trial["seed"])
    ex = make_exec(bug)
    assert _ex(out, doc, root, ex) == 2 and ex.calls["n"] == 2          # not retried
    rec = json.loads(R.record_path(out, ("SMOKE", "tour_s2")).read_text())
    assert "ValueError: a genuine bug" in rec["fail_reasons"][0] and "Traceback" in rec["harness_exception"]
    assert rec["failure_reason"] == "OTHER" and rec["array_files"] == {} and rec["load_retries"] == []
    assert _integrity(out, raw, root)[0] is None


def test_tour_record_may_not_carry_runner_fields(tmp_path):
    root, raw, doc = _setup(tmp_path, n=1)

    def clash(trial, calls, cls):
        cls.started = True
        return {"seed": trial["seed"], "experiment": "forged"}, _arrays(1)
    _ex(tmp_path / "results", doc, root, make_exec(clash))
    rec = json.loads(R.record_path(tmp_path / "results", ("SMOKE", "tour_s1")).read_text())
    assert "runner fields" in rec["harness_exception"] and rec["experiment"] == "SMOKE"


def test_void_start_fails_the_trial(tmp_path):
    """P-183 D5 (a): a void start is a failing record (flagged, taxonomy reason), never replaced."""
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"

    def void(trial, calls, cls):
        cls.started = True
        if trial["seed"] == 1:
            return {"seed": 1, "void": True, "t0": {"void_reasons": ["t0 offset"]}}, {}
        return {"seed": trial["seed"], "void": False}, _arrays(trial["seed"])
    ex = make_exec(void)
    assert _ex(out, doc, root, ex) == 2 and ex.calls["n"] == 2
    rec = json.loads(R.record_path(out, ("SMOKE", "tour_s1")).read_text())
    assert rec["void_start"] is True and rec["failure_reason"] == "OTHER"
    assert "void_start" not in json.loads(R.record_path(out, ("SMOKE", "tour_s2")).read_text())
    assert _integrity(out, raw, root)[0] is None


def test_record_never_overwritten(tmp_path):
    out = tmp_path / "results"
    R.write_trial_files(out, ("X", "t1"), {"a": 1}, {}, 1)
    with pytest.raises(FileExistsError):
        R.write_trial_files(out, ("X", "t1"), {"a": 2}, {}, 1)


# ---- refusals -----------------------------------------------------------------------------------------------------------
def test_free_memory_refusal(tmp_path):
    root, raw, doc = _setup(tmp_path, n=1)
    out = tmp_path / "results"
    with pytest.raises(SystemExit, match="memory available < min_free_mem_gb") as e:
        _ex(out, doc, root, mem_available=lambda: 0.5)
    assert e.value.code == 2 and not out.exists()
    with pytest.raises(SystemExit, match="cannot be read"):
        _ex(out, doc, root, mem_available=lambda: None)
    nocfg = json.loads(json.dumps(doc))
    nocfg["config"]["min_free_mem_gb"] = None
    with pytest.raises(SystemExit, match="min_free_mem_gb is required"):
        _ex(out, nocfg, root)
    with pytest.raises(R.Interrupted):
        _ex(out, doc, root, stop_after=1)
    with pytest.raises(SystemExit, match="memory available"):        # a resume is refused as well
        _ex(out, doc, root, mem_available=lambda: 0.9)


def test_first_start_refuses_nonempty_folder(tmp_path):
    root, raw, doc = _setup(tmp_path, n=1)
    out = tmp_path / "results"
    out.mkdir()
    (out / "x.json").write_text("{}")
    with pytest.raises(SystemExit, match="not empty"):
        _ex(out, doc, root)


def test_frozen_scored_main_refuses_nonempty_results(tmp_path, monkeypatch):
    root, raw, doc = _setup(tmp_path, n=2, mode="scored", exps=["G4-1", "G4-1"],
                            cfg={**CFG, "min_free_mem_gb": 0.001, "min_free_disk_gb": 0.001})
    tf = tmp_path / "scored_trials.json"
    tf.write_text(json.dumps(raw))
    out = tmp_path / "scored_results"
    out.mkdir()
    (out / "leftover.json").write_text("{}")
    monkeypatch.setattr(R, "FROZEN", True)
    monkeypatch.setattr(R, "SCORED_TRIALS_FILE", tf)
    monkeypatch.setattr(R, "OUT", out)
    monkeypatch.setattr(R, "REPO", root)                          # plan paths resolve under the synthetic root
    monkeypatch.setattr(R, "_git", lambda *a: "")
    monkeypatch.setattr(R, "environment", lambda: ENV)
    monkeypatch.setattr(R, "location_problems", lambda paths: [])
    monkeypatch.setattr(R, "artifacts", lambda **kw: {})
    monkeypatch.setattr(R, "mem_available_gb", lambda: 64.0)
    monkeypatch.setattr(R.load_trials, "__defaults__", (root, True))
    with pytest.raises(SystemExit, match="not empty") as e:
        R.main(["scored"])
    assert e.value.code == 2 and [p.name for p in out.iterdir()] == ["leftover.json"]


def test_scored_start_refused_until_frozen(monkeypatch):
    monkeypatch.setattr(R, "FROZEN", False)
    with pytest.raises(SystemExit, match="not frozen"):
        R.main(["scored"])
    with pytest.raises(SystemExit, match="smoke' requires"):
        R.main(["smoke"])


def test_smoke_dir_may_not_be_the_scored_folder(tmp_path):
    tf = tmp_path / "t.json"
    tf.write_text("{}")
    with pytest.raises(SystemExit, match="scored folder"):
        R.main(["smoke", "--trials", str(tf), "--smoke-dir", str(R.OUT / "x")])


def test_resume_refusals(tmp_path):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    _ex(out, doc, root)
    fewer = json.loads(json.dumps(doc))
    fewer["trials"] = fewer["trials"][:3]
    with pytest.raises(SystemExit, match="trials differ"):
        _ex(out, fewer, root)
    other = json.loads(json.dumps(doc))
    other["config"]["min_free_mem_gb"] = 2.0
    with pytest.raises(SystemExit, match="config differ"):
        _ex(out, other, root)
    with pytest.raises(SystemExit, match="environment field mujoco"):
        R.execute(out, doc, "abc", {**ENV, "mujoco": "9"}, "abc", executor=make_exec(), arts=_arts(root, doc),
                  check_git=False, log=lambda s: None, in_process=True, mem_available=lambda: 64.0,
                  find_workers=lambda o: [])
    with pytest.raises(SystemExit, match="artifact SHA-256s differ"):
        R.execute(out, doc, "abc", ENV, "abc", executor=make_exec(), arts={"model.xml": "00"}, check_git=False,
                  log=lambda s: None, in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])
    (out / "SMOKE" / "extra.npz").write_text("x")
    with pytest.raises(SystemExit, match="INVALID: SMOKE/extra.npz"):
        _ex(out, doc, root)
    (out / "SMOKE" / "extra.npz").unlink()
    ap = R.array_path(out, ("SMOKE", "tour_s3"), "signals")
    good = ap.read_bytes()
    ap.write_bytes(b"x")
    with pytest.raises(SystemExit, match="array signals missing or differs from the ledger"):
        _ex(out, doc, root)
    ap.write_bytes(good)
    rp = R.record_path(out, ("SMOKE", "tour_s4"))
    good = rp.read_bytes()
    rp.write_bytes(good + b" ")
    with pytest.raises(SystemExit, match="SHA-256 differs from the ledger"):
        _ex(out, doc, root)
    rp.write_bytes(good)
    R.record_path(out, ("SMOKE", "tour_s2")).unlink()
    with pytest.raises(SystemExit, match="has no record"):
        _ex(out, doc, root)


def test_resumes_are_limited_then_not_passed(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"

    def never(trial, calls, cls):
        raise OSError("persistent load error")
    for _ in range(R.MAX_STARTS):
        with pytest.raises(R.Interrupted):
            _ex(out, doc, root, make_exec(never))
    with pytest.raises(SystemExit, match="5 resumes"):
        _ex(out, doc, root)
    assert len(R.read_lines(out / R.STARTS)) == 6
    status, probs, _, _ = _integrity(out, raw, root)
    assert status == "NOT PASSED" and "6 starts" in probs[-1]


@pytest.mark.skipif(not Path("/proc/self/environ").exists(), reason="needs Linux /proc")
def test_leftover_workers_are_stopped_before_a_resume(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    with pytest.raises(R.Interrupted):
        _ex(out, doc, root, stop_after=1)
    env = {**os.environ, R.RUNNER_ENV: str(out.resolve())}
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], env=env)
    try:
        t_end = time.time() + 10
        while time.time() < t_end and not R.leftover_workers(out):
            time.sleep(0.05)
        assert [w["pid"] for w in R.leftover_workers(out)] == [p.pid]
        _ex(out, doc, root, find_workers=R.leftover_workers)
        p.wait(timeout=10)
        assert p.returncode is not None
        assert [w["pid"] for w in R.read_lines(out / R.STARTS)[1]["stopped_workers"]] == [p.pid]
    finally:
        if p.poll() is None:
            p.kill()


# ---- integrity checks --------------------------------------------------------------------------------------------------
def _rewrite_ledger(out, lines):
    (out / R.LEDGER).write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))


@pytest.mark.parametrize("tamper", ["record_edit", "array_edit", "array_edit_rehashed", "duplicate_ledger",
                                    "ledger_sha", "extra_file", "orphan_tmp", "root_tmp", "extra_dir",
                                    "interrupted_unlogged", "starts_emptied", "metadata_rehashed", "plan_changed",
                                    "artifact_changed", "list_changed", "array_unlisted", "start_head"])
def test_tamper_is_detected(tmp_path, tamper):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    _ex(out, doc, root)
    k = ("SMOKE", "tour_s2")
    reg = raw["trials"]
    if tamper == "record_edit":
        p = R.record_path(out, k)
        p.write_text(p.read_text().replace('"hold": "straddle"', '"hold": "c1"'))
    elif tamper == "array_edit":
        R.array_path(out, k, "trace").write_bytes(b"not an npz")
    elif tamper == "array_edit_rehashed":                                 # record and ledger made to agree
        data = b"forged"
        R.array_path(out, k, "trace").write_bytes(data)
        rp = R.record_path(out, k)
        rec = json.loads(rp.read_text())
        rec["array_files"]["trace"]["sha256"] = R._sha(data)
        rb = json.dumps(rec, indent=1).encode()
        rp.write_bytes(rb)
        lines = R.read_lines(out / R.LEDGER)
        for x in lines:
            if x["tid"] == k[1]:
                x["sha256"] = R._sha(rb)
        _rewrite_ledger(out, lines)
    elif tamper == "duplicate_ledger":
        R._append_line(out / R.LEDGER, R.read_lines(out / R.LEDGER)[0])
    elif tamper == "ledger_sha":
        lines = R.read_lines(out / R.LEDGER)
        lines[0]["sha256"] = "0" * 64
        _rewrite_ledger(out, lines)
    elif tamper == "extra_file":
        (out / "SMOKE" / "notes.txt").write_text("x")
    elif tamper == "orphan_tmp":
        (out / "SMOKE" / ".tour_s1.json.tmp").write_text("{}")
    elif tamper == "root_tmp":
        (out / ".x.json.tmp").write_text("{}")
    elif tamper == "extra_dir":
        (out / "G4-9").mkdir()
    elif tamper == "interrupted_unlogged":
        (out / R.INTERRUPTED).mkdir()
        (out / R.INTERRUPTED / "k9__SMOKE__.tour_s1.json.tmp").write_text("{}")
    elif tamper == "starts_emptied":
        (out / R.STARTS).write_text("")
    elif tamper == "metadata_rehashed":                                   # consistent hashes, wrong metadata
        rp = R.record_path(out, k)
        rec = json.loads(rp.read_text())
        rec["draw_seed"] += 1000
        rb = json.dumps(rec, indent=1).encode()
        rp.write_bytes(rb)
        lines = R.read_lines(out / R.LEDGER)
        for x in lines:
            if x["tid"] == k[1]:
                x["sha256"] = R._sha(rb)
        _rewrite_ledger(out, lines)
    elif tamper == "plan_changed":
        p = root / raw["trials"][0]["plan"]
        p.write_text(p.read_text() + " ")
    elif tamper == "artifact_changed":
        (root / "model.xml").write_text("<mujoco></mujoco>")
    elif tamper == "list_changed":
        reg = raw["trials"][:3]
    elif tamper == "array_unlisted":
        rp = R.record_path(out, k)
        rec = json.loads(rp.read_text())
        del rec["array_files"]["signals"]
        rb = json.dumps(rec, indent=1).encode()
        rp.write_bytes(rb)
        lines = R.read_lines(out / R.LEDGER)
        for x in lines:
            if x["tid"] == k[1]:
                x["sha256"] = R._sha(rb)
                del x["arrays"]["signals"]
        _rewrite_ledger(out, lines)
    elif tamper == "start_head":
        lines = R.read_lines(out / R.STARTS)
        lines[0]["head"] = "def"
        (out / R.STARTS).write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))
    status, probs, _, _ = I.integrity(out, mode="smoke", registered=reg, plan_root=root, repo=root, check_code=False)
    assert status == "INVALID", (tamper, probs)


@pytest.mark.parametrize("how", ["record_only", "record_and_ledger_line", "record_and_arrays_and_line"])
def test_missing_record_is_detected(tmp_path, how):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    _ex(out, doc, root)
    _ex(out, doc, root)                                     # a second start logs every record as present
    k = ("SMOKE", "tour_s3")
    R.record_path(out, k).unlink()
    if how != "record_only":
        _rewrite_ledger(out, [x for x in R.read_lines(out / R.LEDGER) if x["tid"] != k[1]])
    if how == "record_and_arrays_and_line":
        for n in R.ARRAY_NAMES:
            R.array_path(out, k, n).unlink()
    status, probs, _, _ = _integrity(out, raw, root)
    assert status == "INVALID" and any("tour_s3" in p for p in probs), probs


def test_scored_integrity_checks_frozen_paths_and_code(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2, mode="scored", exps=["G4-1", "G4-1"])
    out = tmp_path / "results"
    _ex(out, doc, root)
    kw = dict(mode="scored", registered=raw["trials"], plan_root=root, repo=root)
    assert I.integrity(out, check_code=False, frozen_paths=R.FROZEN_PATHS, **kw)[0] is None
    assert I.integrity(out, check_code=False, frozen_paths=["other"], **kw)[0] == "INVALID"
    calls = []

    def fake_git(*args):
        calls.append(args)
        return "experiments/D28_g4_planner/seq_tour.py" if args[0] == "diff" else ""
    st, probs, _, _ = I.integrity(out, frozen_paths=R.FROZEN_PATHS, git=fake_git, **kw)
    assert st == "INVALID" and any("differ between the manifest commit and HEAD" in p for p in probs)
    assert calls[0][:3] == ("diff", "--name-only", "abc")
    assert I.integrity(out, mode="smoke", registered=raw["trials"], plan_root=root, repo=root,
                       check_code=False)[0] == "INVALID"                   # mode differs from the manifest


def test_integrity_is_read_only_and_reproducible(tmp_path, monkeypatch):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    _ex(out, doc, root)
    before = {p: (p.stat().st_mtime_ns, R._sha(p.read_bytes())) for p in out.rglob("*") if p.is_file()}
    res = I.check_reproduced(out, mode="smoke", registered=raw["trials"], plan_root=root, repo=root,
                             check_code=False)
    assert res["status"] is None and res["reproduced"] and res["n_records"] == 4
    after = {p: (p.stat().st_mtime_ns, R._sha(p.read_bytes())) for p in out.rglob("*") if p.is_file()}
    assert before == after
    seq = iter([("INVALID", ["record x does not parse"], {}, {}), (None, [], {}, {})])
    monkeypatch.setattr(I, "integrity", lambda out, **kw: next(seq))
    assert I.check_reproduced(out)["status"] == "RERUN_REQUIRED"


def test_verdict_runs_are_exclusive_create(tmp_path):
    out = tmp_path / "results"
    out.mkdir()
    now = datetime(2026, 12, 9, 1, 2, 3, 456789, tzinfo=timezone.utc)
    md, js = I.keep_verdict_run(out, "text", {"status": None}, now)
    assert md.name == "VERDICT_20261209T010203.456789Z.md" and js.name == "VERDICT_20261209T010203.456789Z.json"
    assert md.parent == tmp_path / "verdict_runs"
    with pytest.raises(FileExistsError):
        I.keep_verdict_run(out, "other", {"status": "INVALID"}, now)
    assert md.read_text() == "text\n"
    I.keep_verdict_run(out, "later", {}, now.replace(microsecond=456790))
    assert len(list((tmp_path / "verdict_runs").iterdir())) == 4
