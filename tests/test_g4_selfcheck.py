"""Tests for experiments/E9_scored_g4/selfcheck.py (G4 reproducibility re-run, draft §7.6; freeze-readiness §10 item 3c,
N2; NOT IN FORCE). No simulation: synthetic arrays, and results folders written by run.py's own execute() with fake
executors. The one test that needs a real MuJoCo tour is skipped by design unless G4_SELFCHECK_REAL_SIM=1 is set.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
R = importlib.import_module("experiments.E9_scored_g4.run")
S = importlib.import_module("experiments.E9_scored_g4.selfcheck")
CMP_PREFIX = REPO / "experiments" / "D28_g4_planner" / "cmp_prefix.py"

ENV = {"mujoco": "x", "numpy": "x", "scipy": "x", "python": "3", "cpu": "test"}
CFG = {"min_free_mem_gb": 1.0, "min_free_disk_gb": 1.0, "void_policy": "fail",
       "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"}, "seed_ranges": [[1, 99]]}
NOW = datetime(2026, 12, 10, 1, 2, 3, 456789, tzinfo=timezone.utc)


def _arrays(seed):
    return {"trace": {"tr": np.arange(12.0).reshape(3, 4) * seed, "phases": np.array(["H0", "T"])},
            "signals": {"apB": np.full(5, 55.0 + seed), "t": np.linspace(0, 1, 5)}}


class DetExec:
    """Deterministic fake executor (module level: spawned workers import it). The record carries the worker's view of
    the marker and the scored seeds it was given."""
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
        return {"seed": trial["seed"], "hold": trial["hold"], "void": False,
                "worker_env_mark": os.environ.get(R.RUNNER_ENV), "scored_seeds_seen": scored_seeds}, \
            _arrays(trial["seed"])

    @staticmethod
    def teardown():
        pass


class OneBitExec(DetExec):
    """As DetExec, with the lowest bit of one signal sample flipped (a non-reproducible run)."""

    @classmethod
    def run_tour(cls, trial, scored_seeds):
        rec, arr = super().run_tour(trial, scored_seeds)
        x = arr["signals"]["apB"].copy()
        x.view(np.uint64)[3] ^= 1
        arr["signals"]["apB"] = x
        return rec, arr


def _doc(root: Path, n=2, mode="smoke"):
    root.mkdir(parents=True, exist_ok=True)
    trials = []
    for i, s in enumerate(range(1, n + 1)):
        ds = s + R.DRAW_OFFSET
        seq = R.scramble_string(ds)
        plan = root / "plans" / f"seq_{ds}.json"
        plan.parent.mkdir(exist_ok=True)
        plan.write_text(json.dumps({"meta": {"moves": seq, "seed": ds}, "ops": [{"op": "turn"}], "fail": None}))
        trials.append({"exp": "G4-1" if mode == "scored" else "SMOKE", "tid": f"tour_s{s}", "seed": s,
                       "hold": ("c1", "straddle")[i % 2], "sequence": seq, "plan": f"plans/seq_{ds}.json",
                       "fault": None, "fault_op": None, "scored": mode == "scored", "draw_seed": ds, "r": 0})
    return {"mode": mode, "config": dict(CFG), "skipped_draws": [], "trials": trials}


def _run(tmp_path, mode="smoke"):
    root = tmp_path / "repo"
    doc = R.load_trials(_doc(root, mode=mode), plan_root=root)
    out = tmp_path / "run" / "results"
    R.execute(out, doc, "abc", ENV, "abc", executor=DetExec, arts=dict(doc["plan_hashes"]), check_git=False,
              log=lambda s: None, in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])
    return out


def _git(diff=""):
    def g(*args):
        return diff if args[0] == "diff" else ""
    return g


def _snapshot(d: Path) -> dict:
    return {p: (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in d.rglob("*") if p.is_file()}


KEY = ("SMOKE", "tour_s1")


def _rerun(out, scratch, key=KEY, **kw):
    kw.setdefault("executor", DetExec)
    kw.setdefault("in_process", True)
    kw.setdefault("git", _git())
    kw.setdefault("mem_available", lambda: 64.0)
    return S.rerun(out, key, scratch, head="h", now=NOW, **kw)


# ---- comparison rules on synthetic arrays -------------------------------------------------------------------------------
def _pair():
    a = {"tr": np.arange(40.0).reshape(10, 4), "phases": np.array(["H0", "T"]), "apB": np.linspace(0, 1, 7)}
    return a, {k: v.copy() for k, v in a.items()}


def test_equal_arrays_are_equal_in_both_modes():
    a, b = _pair()
    for mode in S.MODES:
        r = S.compare_arrays(a, b, mode)
        assert r["equal"] and r["diffs"] == {}
    assert S.compare_arrays(a, b, "full")["arrays_compared"] == 3
    assert S.compare_arrays(a, b, "prefix")["arrays_compared"] == 2          # cmp_prefix: "phases" not counted


def test_one_bit_difference_is_found_with_its_row():
    a, b = _pair()
    b["tr"].view(np.uint64)[6, 2] ^= 1
    for mode in S.MODES:
        r = S.compare_arrays(a, b, mode)
        assert not r["equal"] and set(r["diffs"]) == {"tr"} and r["diffs"]["tr"]["first_diff_row"] == 6


def test_missing_array_on_either_side():
    a, b = _pair()
    del b["apB"]
    assert S.compare_arrays(a, b, "full")["diffs"] == {"apB": "missing in reference"}
    assert S.compare_arrays(a, b, "prefix")["diffs"] == {"apB": "missing in reference"}
    assert S.compare_arrays(b, a, "full")["diffs"] == {"apB": "missing in the re-run"}
    assert S.compare_arrays(b, a, "prefix")["equal"]                          # cmp_prefix checks NEW's arrays only


def test_shorter_and_longer_rerun():
    a, b = _pair()
    short = {**a, "tr": a["tr"][:6]}
    assert not S.compare_arrays(short, b, "full")["equal"]                    # §7.6: whole arrays
    assert S.compare_arrays(short, b, "prefix")["equal"]                      # cmp_prefix: a prefix may be shorter
    longer = {**a, "tr": np.vstack([a["tr"], a["tr"][:1]])}
    for mode in S.MODES:
        r = S.compare_arrays(longer, b, mode)
        assert not r["equal"] and r["diffs"]["tr"]["new"] == [11, 4] and r["diffs"]["tr"]["first_diff_row"] is None


def test_full_mode_is_bitwise_prefix_mode_is_value_equality():
    a, b = _pair()
    a["apB"][2], b["apB"][2] = np.nan, np.nan
    assert S.compare_arrays(a, b, "full")["equal"]                            # same NaN bits
    assert not S.compare_arrays(a, b, "prefix")["equal"]                      # np.array_equal: NaN != NaN
    a, b = _pair()
    a["apB"][0], b["apB"][0] = 0.0, -0.0
    assert not S.compare_arrays(a, b, "full")["equal"]                        # signed zero differs bitwise
    assert S.compare_arrays(a, b, "prefix")["equal"]
    a, _ = _pair()
    a32 = {**a, "apB": a["apB"].astype(np.float32)}
    a64 = {**a, "apB": a32["apB"].astype(np.float64)}                       # same values, other dtype
    assert not S.compare_arrays(a32, a64, "full")["equal"] and S.compare_arrays(a32, a64, "prefix")["equal"]
    a, b = _pair()
    b["phases"] = np.array(["H0", "T", "X"])
    assert not S.compare_arrays(a, b, "full")["equal"] and S.compare_arrays(a, b, "prefix")["equal"]
    with pytest.raises(ValueError):
        S.compare_arrays(a, b, "loose")


def _load_cmp_prefix():
    """cmp_prefix.py executed from its source (read only; no import, no bytecode written next to it)."""
    mod = types.ModuleType("g4_selfcheck_cmp_prefix")
    exec(compile(CMP_PREFIX.read_text(encoding="utf-8"), str(CMP_PREFIX), "exec"), mod.__dict__)
    return mod


def test_prefix_mode_agrees_with_cmp_prefix(tmp_path):
    cp = _load_cmp_prefix()
    a, b = _pair()
    nan_a, nan_b = _pair()
    nan_a["apB"][1] = nan_b["apB"][1] = np.nan
    bit = _pair()[1]
    bit["tr"].view(np.uint64)[3, 0] ^= 1
    cases = {"equal": (a, b), "short": ({**a, "tr": a["tr"][:4]}, b), "long": ({**a, "tr": np.vstack([a["tr"]] * 2)}, b),
             "bit": (bit, b), "missing_ref": (a, {k: v for k, v in b.items() if k != "apB"}),
             "missing_new": ({k: v for k, v in a.items() if k != "apB"}, b), "nan": (nan_a, nan_b),
             "phases": ({**a, "phases": np.array(["Z"])}, b), "cols": ({**a, "tr": a["tr"][:, :3]}, b)}
    for name, (new, ref) in cases.items():
        d = tmp_path / name
        d.mkdir()
        np.savez_compressed(d / "trace_new.npz", **new)
        np.savez_compressed(d / "trace_ref.npz", **ref)
        theirs = cp.cmp(d / "trace_new.npz", d / "trace_ref.npz")
        ours = S.compare_files(d / "trace_new.npz", d / "trace_ref.npz", "prefix")
        assert ours["equal"] == theirs["prefix_equal"], name
        assert set(ours["diffs"]) == set(theirs["diffs"]), name
        assert ours["arrays_compared"] == theirs["arrays_compared"], name


# ---- file-name adapter and files ----------------------------------------------------------------------------------------
def test_name_adapter():
    d = Path("/x")
    assert S.runner_file(d, ("G4-1", "tour_s33000"), "trace") == d / "G4-1" / "tour_s33000.trace.npz"
    assert S.cli_file(d, "29899_c1", "signals") == d / "signals_29899_c1.npz"
    assert R.array_path(d, ("G4-1", "t"), "trace") == S.runner_file(d, ("G4-1", "t"), "trace")
    assert S.parse_key("D10/s28145") == ("D10", "s28145")
    for bad in ("D10", "/s1", "D10/", "a/b/c"):
        with pytest.raises(ValueError):
            S.parse_key(bad)


def test_compare_files_missing_and_unreadable(tmp_path):
    a, _ = _pair()
    np.savez_compressed(tmp_path / "a.npz", **a)
    (tmp_path / "bad.npz").write_bytes(b"not an npz")
    assert S.compare_files(tmp_path / "a.npz", tmp_path / "a.npz")["equal"]
    assert S.compare_files(tmp_path / "none.npz", tmp_path / "a.npz")["error"] == "new file missing"
    assert S.compare_files(tmp_path / "a.npz", tmp_path / "none.npz")["error"] == "ref file missing"
    assert "unreadable" in S.compare_files(tmp_path / "bad.npz", tmp_path / "a.npz")["error"]


def test_compare_cli_runner_against_command_line_names(tmp_path, capsys):
    out = _run(tmp_path)
    ref = tmp_path / "dev"
    ref.mkdir()
    for n, arr in _arrays(1).items():
        np.savez_compressed(S.cli_file(ref, "1_c1", n), **arr)
    args = ["compare", "--new", str(out), "--new-key", "SMOKE/tour_s1", "--ref", str(ref), "--ref-tag", "1_c1"]
    assert S.main(args) == 0
    assert '"pass": true' in capsys.readouterr().out
    assert S.main(args + ["--new-tag", "x"]) == 2                              # key and tag both given
    args[4] = "SMOKE/tour_s2"                                                # other seed: arrays differ
    assert S.main(args) == 1


def test_kind_agrees_with_verdict():
    V = importlib.import_module("experiments.E9_scored_g4.verdict")
    assert S.KIND == V.SELFCHECK_KIND


# ---- re-run (fake executors, no simulation) -----------------------------------------------------------------------------
def test_rerun_identical_into_scratch_with_runner_names(tmp_path):
    out = _run(tmp_path)
    before = _snapshot(out)
    scratch = tmp_path / "scratch"
    res = _rerun(out, scratch)
    assert res["identical"] and res["comparison_mode"] == "full" and res["n_record_differences"] == 0
    assert [c["array"] for c in res["comparisons"]] == ["trace", "signals"]
    assert res["worker_marker_set"] is False and res["scored_seeds_passed"] is None
    for n in R.ARRAY_NAMES:
        assert (scratch / "SMOKE" / f"tour_s1.{n}.npz").is_file()
    assert (scratch / "SMOKE" / "tour_s1.json").is_file() and (scratch / R.LEDGER).is_file()
    kept = Path(res["file"])
    assert kept.name == "SELFCHECK_20261210T010203.456789Z_SMOKE_tour_s1.json"
    assert json.loads(kept.read_text())["identical"] is True
    with pytest.raises(FileExistsError):
        S.keep_result(scratch, KEY, res, NOW)                                  # exclusive create
    assert _snapshot(out) == before                                            # results folder untouched
    assert res["manifest_sha256"] == hashlib.sha256((out / R.MANIFEST).read_bytes()).hexdigest()


def test_rerun_one_bit_difference_is_not_identical(tmp_path):
    out = _run(tmp_path)
    res = _rerun(out, tmp_path / "scratch", executor=OneBitExec)
    assert not res["identical"]
    sig = next(c for c in res["comparisons"] if c["array"] == "signals")
    tr = next(c for c in res["comparisons"] if c["array"] == "trace")
    assert set(sig["diffs"]) == {"apB"} and sig["diffs"]["apB"]["first_diff_row"] == 3 and tr["equal"]


def test_rerun_harness_exception_is_not_identical(tmp_path):
    class Boom(DetExec):
        @classmethod
        def run_tour(cls, trial, scored_seeds):
            cls.started = True
            raise RuntimeError("after the first step")
    out = _run(tmp_path)
    res = _rerun(out, tmp_path / "scratch", executor=Boom)
    assert not res["identical"] and res["harness_exception"]
    assert all(c.get("error") == "new file missing" for c in res["comparisons"])


def test_rerun_refusals(tmp_path):
    out = _run(tmp_path)
    with pytest.raises(S.Refused, match="overlaps"):
        _rerun(out, out / "scratch")
    with pytest.raises(S.Refused, match="overlaps"):
        _rerun(out, out.parent)
    with pytest.raises(S.Refused, match="not a manifest trial"):
        _rerun(out, tmp_path / "s0", key=("SMOKE", "tour_s9"))
    _rerun(out, tmp_path / "s1")
    with pytest.raises(S.Refused, match="never overwritten"):
        _rerun(out, tmp_path / "s1")
    with pytest.raises(S.Refused, match="min_free_mem_gb"):
        _rerun(out, tmp_path / "s2", mem_available=lambda: 0.5)
    R.array_path(out, KEY, "trace").write_bytes(b"forged")
    with pytest.raises(S.Refused, match="not intact"):
        _rerun(out, tmp_path / "s3")
    assert not (tmp_path / "s3").exists()


def test_smoke_rerun_records_but_does_not_refuse_a_code_difference(tmp_path):
    out = _run(tmp_path)
    res = _rerun(out, tmp_path / "scratch", git=_git("experiments/D28_g4_planner/seq_tour.py"))
    assert res["identical"] and res["code_problems"]


def test_scored_rerun_refused_without_the_approved_worker_marker(tmp_path):
    out = _run(tmp_path, mode="scored")
    with pytest.raises(S.Refused, match="runner worker"):
        _rerun(out, None, key=("G4-1", "tour_s1"))
    with pytest.raises(S.Refused, match="frozen commit"):
        _rerun(out, None, key=("G4-1", "tour_s1"), as_runner_worker=True,
               git=_git("experiments/D28_g4_planner/seq_tour.py"))
    assert not S.V.selfcheck_dir(out).exists()                      # a refusal writes nothing, logs no attempt


def test_scored_rerun_refuses_a_scratch_folder(tmp_path):
    """§7.6 / R3-60 / review 1 NB3: a scored re-run cannot choose where its result goes."""
    out = _run(tmp_path, mode="scored")
    with pytest.raises(S.Refused, match="registered folder"):
        _rerun(out, tmp_path / "scratch", key=("G4-1", "tour_s1"), as_runner_worker=True)
    assert not (tmp_path / "scratch").exists() and not S.V.selfcheck_dir(out).exists()


def test_scored_rerun_in_a_spawned_worker_with_the_attempt_folder_marker(tmp_path):
    out = _run(tmp_path, mode="scored")
    before = _snapshot(out)
    res = _rerun(out, None, key=("G4-1", "tour_s2"), as_runner_worker=True, in_process=False)
    d = S.V.selfcheck_dir(out)
    att = d / "attempt_0001"
    assert res["identical"] and res["worker_marker_set"] and res["scored_seeds_passed"] == [2]
    assert res["attempt"] == 1 and res["registered_folder"] == str(d) and res["scratch"] == str(att)
    rec = json.loads(R.record_path(att, ("G4-1", "tour_s2")).read_text())
    assert rec["worker_env_mark"] == str(att.resolve()) and rec["scored_seeds_seen"] == [2]
    assert rec["start_k"] == 0 and rec["scored"] is True
    assert R.RUNNER_ENV not in os.environ
    assert res["n_record_differences"] == 2                         # marker and seed list: reported, not judged
    assert _snapshot(out) == before                                 # the results folder is untouched
    kept = Path(res["file"])
    assert kept == d / "SELFCHECK_0001_G4-1_tour_s2.json" and json.loads(kept.read_text())["identical"] is True


def test_registered_log_is_append_only_and_hash_chained(tmp_path):
    out = _run(tmp_path, mode="scored")
    kw = dict(as_runner_worker=True)
    _rerun(out, None, key=("G4-1", "tour_s1"), **kw)
    _rerun(out, None, key=("G4-1", "tour_s2"), executor=OneBitExec, **kw)
    d = S.V.selfcheck_dir(out)
    data = (d / S.V.SELFCHECK_LOG).read_bytes()
    lines = [json.loads(x) for x in data.splitlines()]
    assert [(x["n"], x["event"], x["attempt"], x["key"]) for x in lines] == [
        (1, "start", 1, "G4-1/tour_s1"), (2, "result", 1, "G4-1/tour_s1"),
        (3, "start", 2, "G4-1/tour_s2"), (4, "result", 2, "G4-1/tour_s2")]
    pos = 0
    for raw, x in zip(data.split(b"\n"), lines):                    # prev_sha256 = SHA-256 of the file before the line
        assert x["prev_sha256"] == hashlib.sha256(data[:pos]).hexdigest()
        pos += len(raw) + 1
    assert [x.get("identical") for x in lines if x["event"] == "result"] == [True, False]
    for x in lines[1::2]:
        assert hashlib.sha256((d / x["file"]).read_bytes()).hexdigest() == x["file_sha256"]
    assert S.V.read_selfcheck_log(d)[1] == []
    found = S.V.selfcheck_runs_findings(out, hashlib.sha256((out / R.MANIFEST).read_bytes()).hexdigest())
    assert found["folder_problems"] == [] and len(found["nonidentical"]) == 1 and len(found["attempts"]) == 2
    with pytest.raises(S.Refused, match="already has a result"):     # no re-draw of a key with a result
        _rerun(out, None, key=("G4-1", "tour_s2"), **kw)
    assert (d / S.V.SELFCHECK_LOG).read_bytes() == data             # a refusal appends nothing


def test_result_is_kept_before_any_rerun_file_is_written(tmp_path, monkeypatch):
    """The comparison is made in memory and the result logged before the re-run's arrays reach the disk, so no array
    can be inspected before its result exists."""
    out = _run(tmp_path, mode="scored")
    d = S.V.selfcheck_dir(out)
    seen = {}
    real = R.write_trial_files

    def spy(o, key, rec, arrays, start_k):
        seen["log"] = (d / S.V.SELFCHECK_LOG).read_text().splitlines()
        seen["results"] = sorted(p.name for p in d.glob("SELFCHECK_*.json"))
        return real(o, key, rec, arrays, start_k=start_k)
    monkeypatch.setattr(S.R, "write_trial_files", spy)
    res = _rerun(out, None, key=("G4-1", "tour_s1"), as_runner_worker=True)
    assert [json.loads(x)["event"] for x in seen["log"]] == ["start", "result"]
    assert seen["results"] == ["SELFCHECK_0001_G4-1_tour_s1.json"] and res["identical"]
    for n in R.ARRAY_NAMES:
        assert R.array_path(d / "attempt_0001", ("G4-1", "tour_s1"), n).is_file()


def test_smoke_rerun_without_scratch_uses_the_registered_folder(tmp_path):
    out = _run(tmp_path)
    res = _rerun(out, None)
    assert res["identical"] and res["attempt"] == 1
    assert Path(res["file"]) == S.V.selfcheck_dir(out) / "SELFCHECK_0001_SMOKE_tour_s1.json"


def test_smoke_rerun_worker_has_no_marker_and_the_parent_env_is_restored(tmp_path, monkeypatch):
    out = _run(tmp_path)
    monkeypatch.setenv(R.RUNNER_ENV, "/some/other/run")
    scratch = tmp_path / "scratch"
    res = _rerun(out, scratch, in_process=False)
    rec = json.loads(R.record_path(scratch, KEY).read_text())
    assert res["identical"] and rec["worker_env_mark"] is None and rec["scored_seeds_seen"] is None
    assert os.environ[R.RUNNER_ENV] == "/some/other/run"


# ---- a power cut while the re-runs are logged (P-300, rule 6), threads and python -O (§7.3) ---------------------------------
KEY2, V = "SMOKE/tour_s2", S.V


def _cut(d, how):
    """Leaves the registered folder as a power cut would: ``how`` names the moment, always in the last attempt."""
    log = d / V.SELFCHECK_LOG
    b = log.read_bytes()
    lines = b.splitlines(keepends=True)
    if how == "in the result line":
        log.write_bytes(b"".join(lines[:-1]) + lines[-1][:40])
    elif how == "before the result line":
        log.write_bytes(b"".join(lines[:-1]))
    elif how == "in the result file":
        log.write_bytes(b"".join(lines[:-1]))
        f = next(d.glob("SELFCHECK_0001*.json"))
        f.write_bytes(f.read_bytes()[:50])
    elif how == "in the next start line":
        (d / V.selfcheck_attempt_dir_name(2)).mkdir()
        log.write_bytes(b + b'{"attempt": 2, "eve')
    elif how == "before the next start line":
        (d / V.selfcheck_attempt_dir_name(2)).mkdir()
    elif how == "before the line end":
        log.write_bytes(b[:-1])


@pytest.mark.parametrize("how", ["in the result line", "before the result line", "in the result file", "in the next start line", "before the next start line", "before the line end"])
@pytest.mark.parametrize("same", [True, False])
def test_a_power_cut_is_resumed_and_no_result_is_lost(tmp_path, how, same):
    out = _run(tmp_path)
    first = _rerun(out, None) if same else _rerun(out, None, executor=OneBitExec)
    assert first["identical"] is same
    d, sha = V.selfcheck_dir(out), V.sha256_file(out / R.MANIFEST)
    _cut(d, how)
    cut = V.selfcheck_runs_findings(out, sha)
    assert cut["folder_problems"] == [] and cut["broken_off"] and cut["aborted"] == []            # not INVALID: open until it is mended
    before = _snapshot(d)
    with pytest.raises(S.Refused, match="memory|free"):                                   # a refused attempt changes nothing
        _rerun(out, None, key=S.parse_key(KEY2), mem_available=lambda: 0.1)
    assert _snapshot(d) == before
    second = _rerun(out, None, key=S.parse_key(KEY2))
    got = V.selfcheck_runs_findings(out, sha)
    assert got["folder_problems"] == [] and second["identical"]
    lost = how == "in the result file"                                                    # the only one without a result: broken off, to be named and repeated
    assert [(a["key"], a["identical"]) for a in got["attempts"]] == ([] if lost else [("/".join(KEY), same)]) + [(KEY2, True)]
    assert [a["attempt"] for a in got["aborted"]] == ([1] if lost else [])
    said = [x["set_aside"] for x in V.read_selfcheck_log(d)[0] if x.get("set_aside")]
    kept = sorted(p.read_bytes() for p in (d.parent / "set_aside").iterdir()) if (d.parent / "set_aside").exists() else []
    assert len(kept) == (how in ("in the result line", "in the next start line")) + lost
    assert bool(said) == (how != "before the result line")
    if not lost:
        with pytest.raises(S.Refused, match="already has a result"):                     # it cannot be drawn again
            _rerun(out, None)


def test_a_broken_finished_line_is_still_refused(tmp_path):
    out = _run(tmp_path)
    _rerun(out, None)
    log = V.selfcheck_dir(out) / V.SELFCHECK_LOG
    log.write_bytes(log.read_bytes()[:-9] + b"\n")
    before = _snapshot(log.parent)
    with pytest.raises(S.Refused, match="does not reconcile"):
        _rerun(out, None, key=S.parse_key(KEY2))
    assert _snapshot(log.parent) == before


def test_an_attempt_that_breaks_off_leaves_its_error(tmp_path):
    out = _run(tmp_path)
    d, sha = V.selfcheck_dir(out), V.sha256_file(out / R.MANIFEST)

    class Low(DetExec):
        @classmethod
        def run_tour(cls, trial, scored_seeds):
            cls.started = True
            raise MemoryError("made up")
    with pytest.raises(MemoryError):
        _rerun(out, None, executor=Low)
    x = V.read_selfcheck_log(d)[0][-1]
    assert (x["event"], x["attempt"], x["error"]) == ("end", 1, "MemoryError: made up")
    got = V.selfcheck_runs_findings(out, sha)
    assert got["folder_problems"] == [] and got["broken_off"] == {} and got["aborted"][0]["error"] == x["error"]
    assert _rerun(out, None)["identical"]


def test_an_error_after_the_tour_stands_in_the_log_too(tmp_path, monkeypatch):
    """N3 (second reading): the re-run breaks off while the arrays are compared."""
    out = _run(tmp_path)

    def bad(*a, **k):
        raise KeyError("a bug of ours")
    monkeypatch.setattr(S, "_compare_in_memory", bad)
    with pytest.raises(KeyError):
        _rerun(out, None)
    d = V.selfcheck_dir(out)
    x = V.read_selfcheck_log(d)[0][-1]
    assert (x["event"], x["error"]) == ("end", "KeyError: 'a bug of ours'") and V.own_error(x["error"])


def test_a_result_that_is_mended_keeps_its_word(tmp_path, capsys):
    """N6, N7 (second reading): "not identical" and an error of our own survive the mending; a torn result is set aside and named."""
    out = _run(tmp_path)
    _rerun(out, None)
    d, sha = V.selfcheck_dir(out), V.sha256_file(out / R.MANIFEST)
    log, f = d / V.SELFCHECK_LOG, next(d.glob("SELFCHECK_0001*.json"))
    lines, good = log.read_bytes().splitlines(keepends=True), json.loads(f.read_bytes())
    for change, own in (({"identical": False}, 0), ({"identical": False, "harness_exception": True}, 1)):
        f.write_bytes(json.dumps({**good, **change}).encode())
        log.write_bytes(b"".join(lines[:-1]))
        with pytest.raises(S.Refused, match="already has a result"):
            _rerun(out, None)
        assert "mended after a power cut" in capsys.readouterr().out
        got = V.selfcheck_runs_findings(out, sha)
        assert len(got["nonidentical"]) == 1 and len(got["own_errors"]) == own and got["folder_problems"] == []
    f.write_bytes(f.read_bytes()[:-5])
    log.write_bytes(b"".join(lines[:-1]))
    assert _rerun(out, None)["attempt"] == 2
    got = V.selfcheck_runs_findings(out, sha)
    assert [a["attempt"] for a in got["aborted"]] == [1] and any(f.name in p.name for p in (d.parent / "set_aside").iterdir())


def test_threads_are_pinned_and_optimised_python_is_refused(tmp_path, monkeypatch, capsys):
    for v in R.THREAD_VARS:
        monkeypatch.setenv(v, "7")
    out = _run(tmp_path)
    monkeypatch.setattr(S.R, "optimize_problems", lambda flags=None: ["python runs optimised"])
    assert S.main(["rerun", str(out), "/".join(KEY)]) == 2 and "optimised" in capsys.readouterr().err
    assert os.environ[R.THREAD_VARS[0]] == "7" and not V.selfcheck_dir(out).exists()
    monkeypatch.setattr(S.R, "optimize_problems", lambda flags=None: [])
    S.main(["compare", "--new", str(out), "--new-key", "/".join(KEY), "--ref", str(out), "--ref-key", "/".join(KEY)])
    assert {os.environ[v] for v in R.THREAD_VARS} == {R.THREAD_PIN}
    assert set(_rerun(out, None)["threads"].values()) == {R.THREAD_PIN}


# ---- real simulation: skipped by design --------------------------------------------------------------------------------
@pytest.mark.skipif(os.environ.get("G4_SELFCHECK_REAL_SIM") != "1",
                    reason="skipped by design: re-runs one real MuJoCo tour (about 3 h, seq_tour via run.run_job); "
                           "set G4_SELFCHECK_REAL_SIM=1 (and optionally G4_SELFCHECK_RESULTS, G4_SELFCHECK_KEY) to run "
                           "it on a recorded smoke run, e.g. the D10 pilot")
def test_real_rerun_of_a_recorded_smoke_trial(tmp_path):
    results = Path(os.environ.get("G4_SELFCHECK_RESULTS",
                                  REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results"))
    key = S.parse_key(os.environ.get("G4_SELFCHECK_KEY", "D10/s28145"))
    res = S.rerun(results, key, tmp_path / "scratch", head=R._git("rev-parse", "HEAD"))
    assert res["identical"], res["comparisons"]
