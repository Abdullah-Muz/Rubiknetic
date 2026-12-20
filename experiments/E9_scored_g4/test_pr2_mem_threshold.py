"""Tests of pr2_mem_threshold.py (P-200 (2)): synthetic runner folders and the committed D10 records (read-only).

Stdlib + pytest only; no MuJoCo. Run (WSL, repo root):
    python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/E9_scored_g4/test_pr2_mem_threshold.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("pr2_mem_threshold_t", HERE / "pr2_mem_threshold.py")
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

D10_RESULTS = HERE / "pilot_d10" / "run" / "results"


def make_run(tmp: Path, peaks, *, ledger_skip=(), drop_record=(), tamper=(), pilot_done=True, exp="X1") -> Path:
    """A minimal runner layout: <tmp>/pilot/run/results/{MANIFEST.json, LEDGER.txt, <exp>/<tid>.json}, logs/."""
    res = tmp / "pilot" / "run" / "results"
    (res / exp).mkdir(parents=True)
    (tmp / "pilot" / "logs").mkdir(parents=True)
    if pilot_done:
        (tmp / "pilot" / "logs" / "PILOT_DONE").write_text("done\n")
    trials, ledger = [], []
    for i, pk in enumerate(peaks):
        tid = f"s{900 + i}"
        trials.append({"exp": exp, "tid": tid, "draw_seed": 900 + i, "sequence": ["U"]})
        if i in drop_record:
            continue
        rec = {"tid": tid, "peak_rss_mb": pk, "wall_s": 10.0}
        b = json.dumps(rec).encode()
        (res / exp / f"{tid}.json").write_bytes(b)
        if i not in ledger_skip:
            sha = hashlib.sha256(b).hexdigest()
            if i in tamper:
                sha = "0" * 64
            ledger.append(json.dumps({"exp": exp, "tid": tid, "sha256": sha, "start": 1}))
    (res / "MANIFEST.json").write_text(json.dumps({"trials": trials, "commit": "abc"}))
    (res / "LEDGER.txt").write_text("\n".join(ledger) + ("\n" if ledger else ""))
    return res


@pytest.mark.parametrize("p_gb,expected", [
    (0.0, 2.0), (1.0, 2.0), (1.1113777, 2.0), (4 / 3, 2.0),       # 1.5 P <= 2.0 -> floor
    (1.34, 2.5), (5 / 3, 2.5), (1.6670, 3.0),                      # 1.5 P = 2.5005 rounds up
    (2.0, 3.0), (2.1, 3.5), (3.0, 4.5),
])
def test_rule_value(p_gb, expected):
    assert T.rule_value(p_gb) == expected


def test_rule_value_rejects_bad_input():
    for bad in (float("nan"), -1.0, None, True):
        with pytest.raises(ValueError):
            T.rule_value(bad)


def test_rule_agrees_with_d36_memory_rule():
    d36 = T.load_d36()
    for mb in (500.0, 1138.05078125, 1365.33333, 1400.0, 2048.0, 2100.0, 3500.0):
        assert d36.memory_rule(mb)["a"] == T.rule_value(mb / 1024.0)


def test_complete_run_gives_value(tmp_path):
    res = make_run(tmp_path, [700.0, 1600.0, 1200.0])
    r = T.compute(res)
    assert r["run_state"]["state"] == "COMPLETE"
    assert r["peak_rss_mb_max"] == 1600.0 and r["peak_record"] == "X1/s901"
    assert r["P_gb"] == pytest.approx(1600 / 1024)
    assert r["min_free_mem_gb"] == 2.5 and r["d36_memory_rule_a"] == 2.5     # 1.5 * 1.5625 = 2.34 -> 2.5
    assert all(x["record_sha256_matches_ledger"] for x in r["per_record"])


def test_experiment_subfolder_is_resolved(tmp_path):
    res = make_run(tmp_path, [900.0])
    assert T.compute(res / "X1")["min_free_mem_gb"] == 2.0


def test_refuses_missing_ledger_line(tmp_path):
    res = make_run(tmp_path, [700.0, 1600.0], ledger_skip=(1,))
    with pytest.raises(T.Refused, match="INCOMPLETE"):
        T.compute(res)


def test_refuses_missing_record(tmp_path):
    res = make_run(tmp_path, [700.0, 1600.0], drop_record=(0,), pilot_done=False)
    with pytest.raises(T.Refused, match="INCOMPLETE"):
        T.compute(res)


def test_refuses_without_manifest(tmp_path):
    res = make_run(tmp_path, [700.0])
    (res / "MANIFEST.json").unlink()
    with pytest.raises(T.Refused):
        T.compute(res)


@pytest.mark.parametrize("bad", [None, "1000", 0, -5.0, True])
def test_refuses_bad_peak(tmp_path, bad):
    res = make_run(tmp_path, [700.0, bad])
    with pytest.raises(T.Refused, match="peak_rss_mb"):
        T.compute(res)


def test_refuses_sha_mismatch(tmp_path):
    res = make_run(tmp_path, [700.0, 800.0], tamper=(1,))
    with pytest.raises(T.Refused, match="SHA-256"):
        T.compute(res)


def test_rule_disagreement_stops(tmp_path):
    res = make_run(tmp_path, [700.0])
    real = T.load_d36()

    class Fake:
        discover, records, run_state = staticmethod(real.discover), staticmethod(real.records), staticmethod(real.run_state)

        @staticmethod
        def memory_rule(_mb):
            return {"a": 99.0}

    with pytest.raises(RuntimeError, match="disagreement"):
        T.compute(res, d36=Fake)


def test_cli_exit_codes_and_out_guard(tmp_path, capsys):
    res = make_run(tmp_path, [700.0, 1600.0])
    out = tmp_path / "elsewhere" / "mem.json"
    assert T.main([str(res), "--out", str(out)]) == T.EXIT_OK
    assert json.loads(out.read_text())["min_free_mem_gb"] == 2.5
    assert T.main([str(res), "--out", str(res / "x.json")]) == T.EXIT_ERROR            # inside the results folder
    assert T.main([str(res), "--out", str(tmp_path / "pilot" / "y.json")]) == T.EXIT_ERROR   # inside the pilot folder
    assert not (res / "x.json").exists() and not (tmp_path / "pilot" / "y.json").exists()
    (res / "LEDGER.txt").write_text("")
    assert T.main([str(res)]) == T.EXIT_REFUSED
    assert T.main([str(tmp_path / "missing")]) == T.EXIT_ERROR
    capsys.readouterr()


def test_input_folder_unchanged(tmp_path):
    res = make_run(tmp_path, [700.0, 1600.0])
    before = {p: p.read_bytes() for p in (tmp_path / "pilot").rglob("*") if p.is_file()}
    T.compute(res)
    after = {p: p.read_bytes() for p in (tmp_path / "pilot").rglob("*") if p.is_file()}
    assert before == after


@pytest.mark.skipif(not (D10_RESULTS / "MANIFEST.json").is_file(), reason="committed D10 records not present")
def test_committed_d10_records_illustration():
    """D10 (P-188 MEM a source before P-200): P = 1138.05 MB / 1024 = 1.111 GB -> 2.0 GB, as d10_pilot_final.json."""
    before = {p: p.stat().st_mtime_ns for p in D10_RESULTS.rglob("*") if p.is_file()}
    r = T.compute(D10_RESULTS / "D10")
    assert r["run_state"]["state"] == "COMPLETE" and r["n_trials"] == 6
    assert r["peak_rss_mb_max"] == pytest.approx(1138.05078125) and r["peak_record"] == "D10/s28146"
    assert r["P_gb"] == pytest.approx(1.1113777160644531) and r["min_free_mem_gb"] == 2.0
    final = json.loads((HERE.parents[1] / "experiments" / "D36_pilot_report" / "results" /
                        "d10_pilot_final.json").read_text(encoding="utf-8"))
    assert final["c_resources"]["memory_rule_candidates_gb"]["a"] == r["min_free_mem_gb"]
    assert before == {p: p.stat().st_mtime_ns for p in D10_RESULTS.rglob("*") if p.is_file()}
