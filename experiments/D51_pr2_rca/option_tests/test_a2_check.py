"""Tests of a2_check.py on synthetic tour records (tmp_path only; no MuJoCo, no real record). Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/option_tests/test_a2_check.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a2_check as AC  # noqa: E402  (in process: one Python process)


def rz(deg):
    a = np.radians(deg)
    return [[np.cos(a), -np.sin(a), 0.0], [np.sin(a), np.cos(a), 0.0], [0.0, 0.0, 1.0]]


def tour(aps: dict, mis_deg: float, mode: str | None, t2=None):
    """aps {k: first-attempt aperture}; every B receive gets an H1 pose with mis_BA_z = mis_deg (R_A = I, core in
    B rotated so that R_B R_A^T = Rz(mis))."""
    rec = {"handoff_logs": {str(k): {"attempts": [{"aperture_end_mm": v, "A2_ok": v <= 56.18}],
                                     **({"a2": {"iters": []}} if mode else {})} for k, v in aps.items()},
           "phase_end_core_pose": {f"H1_{k}": {"A": {"R": np.eye(3).tolist()}, "B": {"R": rz(mis_deg)}} for k in aps}}
    if mode:
        rec["a2_match"] = {"mode": mode}
    if t2 is not None:
        rec["turn_logs"] = {"t2": {"move": {"core_rot_deg": t2}}}
    return rec


def write(out: Path, job: str, rec: dict):
    (out / job).mkdir(parents=True, exist_ok=True)
    (out / job / f"tour_{job}.json").write_text(json.dumps(rec))


def run(out, pr2):
    old = sys.argv
    sys.argv = ["a2_check.py", "--out", str(out), "--pr2", str(pr2)]
    try:
        rc = AC.main()
    finally:
        sys.argv = old
    return rc, json.loads((out / "a2_check.json").read_text())


def make(tmp_path, on153, on148, mis=0.2, off_mode=None):
    out, pr2 = tmp_path / "out", tmp_path / "pr2"
    pr2.mkdir(parents=True)
    (pr2 / "s28153.json").write_text(json.dumps(tour({1: 55.7, 3: 55.8, 5: 56.0, 7: 56.255}, 1.5, None)))
    write(out, "a2_s28153_ab", tour(on153, mis, "ab", t2=2.0))
    write(out, "a2_s28148_off", tour({1: 55.6, 3: 56.103}, 1.5, off_mode))
    write(out, "a2_s28148_ab", tour(on148, mis, "ab"))
    return out, pr2


def test_pass(tmp_path):
    out, pr2 = make(tmp_path, {1: 55.45, 3: 55.5, 5: 55.7, 7: 55.9}, {1: 55.3, 3: 55.85})
    rc, r = run(out, pr2)
    assert rc == 0 and r["verdict"] == "PASS", r
    assert r["C4_pairs"] == 6 and -0.5 <= r["C4_mean_on_minus_baseline_mm"] <= -0.15
    assert r["not_a_cure_all_t2_core_rot_above_1p5"] is True


def test_fail_k7_too_wide(tmp_path):
    out, pr2 = make(tmp_path, {1: 55.45, 3: 55.5, 5: 55.7, 7: 56.0}, {1: 55.3, 3: 55.85})
    rc, r = run(out, pr2)
    assert rc == 1 and r["verdict"] == "FAIL" and r["C2"] is False


def test_fail_mismatch_not_removed(tmp_path):
    out, pr2 = make(tmp_path, {1: 55.45, 3: 55.5, 5: 55.7, 7: 55.9}, {1: 55.3, 3: 55.85}, mis=0.6)
    rc, r = run(out, pr2)
    assert rc == 1 and r["C1"] is False


def test_fail_drop_too_large(tmp_path):
    out, pr2 = make(tmp_path, {1: 55.0, 3: 55.0, 5: 55.2, 7: 55.4}, {1: 55.0, 3: 55.3})
    rc, r = run(out, pr2)
    assert rc == 1 and r["C4"] is False and r["C4_mean_on_minus_baseline_mm"] < -0.5


def test_incomplete_and_patch_missing(tmp_path):
    out, pr2 = make(tmp_path, {7: 55.9}, {3: 55.85})
    (out / "a2_s28148_ab" / "tour_a2_s28148_ab.json").unlink()
    rc, r = run(out, pr2)
    assert rc == 2 and r["verdict"] == "INCOMPLETE" and "a2_s28148_ab" in r["missing"]
    out2, pr22 = make(tmp_path / "b", {7: 55.9}, {3: 55.85}, off_mode="ab")
    rc, r = run(out2, pr22)
    assert rc == 2 and any("off run" in p for p in r["problems"])
