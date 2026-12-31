"""Tests of pr2_progress.py on synthetic pilot folders (standard library + pytest; no MuJoCo, no experiment module).

    python -B -m pytest -q -p no:cacheprovider -o addopts="" experiments/D36_pilot_report/test_pr2_progress.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pr2_progress as PP  # noqa: E402

T0 = datetime(2026, 12, 18, 20, 33, 25, tzinfo=timezone.utc)


def make(tmp: Path, n_done: int, resumed: bool, stop_second: bool = False) -> Path:
    pilot = tmp / "pilot_r2"
    res = pilot / "run" / "results"
    (res / "PR2").mkdir(parents=True)
    (pilot / "logs").mkdir()
    trials = [{"exp": "PR2", "tid": f"s{s}", "seed": s} for s in (28151, 28152, 28153)]
    (res / "MANIFEST.json").write_text(json.dumps({"trials": trials}), encoding="utf-8")
    (pilot / "plan_check.json").write_text(json.dumps({"per_seed": {"28151": {"wall_model_h": 3.0},
                                                                    "28152": {"wall_model_h": 2.0},
                                                                    "28153": {"wall_model_h": 4.0}}}), encoding="utf-8")
    starts = [{"k": 1, "time": T0.isoformat(), "head": "2276c24", "reconciled": []}]
    t_rec = T0 + timedelta(hours=2.7)
    if resumed:
        starts.append({"k": 2, "time": (t_rec + timedelta(seconds=30)).isoformat(), "head": "2276c24",
                       "reconciled": [{"key": ["PR2", "s28151"]}]})
    (res / "STARTS.txt").write_text("".join(json.dumps(s) + "\n" for s in starts), encoding="utf-8")
    led = []
    for i, t in enumerate(trials[:n_done]):
        rec = {"ops": ["b_receive"] * 10, "ops_completed": 10, "safe_stop": None, "wall_s": 3.0 * 3600 * 0.9,
               "start_k": 1 if i == 0 else 2}
        if stop_second and i == 1:
            rec.update(ops_completed=4, wall_s=1800.0,
                       safe_stop={"reason": "carry loss suspected", "op": 4, "k": 3, "state": "UNKNOWN"})
        p = res / "PR2" / f"{t['tid']}.json"
        p.write_text(json.dumps(rec), encoding="utf-8")
        mt = (t_rec + timedelta(hours=0.5 * i)).timestamp()
        os.utime(p, (mt, mt))
        led.append({"exp": "PR2", "tid": t["tid"], "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    (res / "LEDGER.txt").write_text("".join(json.dumps(x) + "\n" for x in led if resumed), encoding="utf-8")
    (pilot / "logs" / "start1.log").write_text("start 1: ...\n" + ("start1 exit 3\n" if n_done else ""),
                                               encoding="utf-8")
    return pilot


def test_no_manifest(tmp_path):
    p = PP.progress(tmp_path)
    assert p["state"].startswith("no MANIFEST.json") and "not a result" in PP.render(p)


def test_first_tour_running(tmp_path):
    pilot = make(tmp_path, 0, False)
    p = PP.progress(pilot, now=T0 + timedelta(hours=1))
    assert p["state"] == "running" and p["n_done"] == 0 and p["current"]["id"] == "PR2/s28151"
    assert abs(p["current"]["elapsed_h"] - 1.0) < 1e-9
    assert abs(p["eta"]["remaining_model_h"] - (9.0 - 1.0)) < 1e-9 and p["eta"]["measured_over_model"] is None
    assert p["safe_stops_so_far"] == []


def test_after_resume_eta_scaled_and_safe_stop(tmp_path):
    pilot = make(tmp_path, 2, True, stop_second=True)
    now = T0 + timedelta(hours=3.5)
    p = PP.progress(pilot, now=now)
    assert p["n_done"] == 2 and p["n_ledgered"] == 2 and p["log_exits"] == {"start1.log": 3}
    assert [s["k"] for s in p["starts"]] == [1, 2] and p["starts"][1]["reconciled"] == [["PR2", "s28151"]]
    assert p["current"]["id"] == "PR2/s28153"
    # current tour since the second record's file time (T0 + 3.2 h), later than start 2 (T0 + 2.7 h + 30 s)
    assert abs(p["current"]["elapsed_h"] - 0.3) < 1e-6
    assert p["safe_stops_so_far"] == [{"id": "PR2/s28152", "reason": "carry loss suspected", "op": 4, "k": 3,
                                       "state": "UNKNOWN"}]
    e = p["eta"]
    assert e["n_full_tours_in_ratio"] == 1 and abs(e["measured_over_model"] - 0.9) < 1e-9   # stopped tour left out
    assert abs(e["remaining_model_h"] - (4.0 - 0.3)) < 1e-6
    assert abs(e["remaining_scaled_h"] - (4.0 * 0.9 - 0.3)) < 1e-6
    txt = PP.render(p)
    assert "SAFE_STOP so far: [{'id': 'PR2/s28152'" in txt and "scaled by measured/model 0.90" in txt


def test_ended(tmp_path):
    pilot = make(tmp_path, 3, True)
    (pilot / "logs" / "PILOT_DONE").write_text("DONE\n", encoding="utf-8")
    p = PP.progress(pilot, now=T0 + timedelta(hours=10))
    assert p["state"].startswith("ended") and p["current"] is None and p["eta"]["remaining_model_h"] is None


def test_reads_only(tmp_path):
    pilot = make(tmp_path, 2, True)
    snap = {q: (q.stat().st_mtime_ns, q.read_bytes()) for q in pilot.rglob("*") if q.is_file()}
    PP.main([str(pilot)])
    PP.main([str(pilot), "--json"])
    assert {q: (q.stat().st_mtime_ns, q.read_bytes()) for q in pilot.rglob("*") if q.is_file()} == snap
