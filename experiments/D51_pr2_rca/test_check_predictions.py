"""Tests of check_predictions.py on synthetic tables in tmp_path (no record, no simulation). Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/test_check_predictions.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import csv  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("check_predictions", HERE / "check_predictions.py")
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

NEW = "s28157,s28158"


def write(d: Path, name: str, rows: list[dict]) -> None:
    (d / "tables").mkdir(parents=True, exist_ok=True)
    with open(d / "tables" / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def tables(d: Path, *, st_shift=0.5, slope=0.2, reseat=-0.8, fail_offset=1.5, fail=True):
    cl, cp = [], []
    for i, z in enumerate([0.5, 1.0, 1.5, 2.0, 3.0]):
        a = 55.4 + slope * z + (0.01 if i % 2 else -0.01)
        cl.append({"set": "PR2", "trial": "s28157", "hold": "straddle", "a2_mm": 55.2 + st_shift + 0.01 * i})
        cp.append({"set": "PR2", "trial": "s28157", "hold": "straddle", "a2_mm": a, "resB_H1_z": z})
        cl.append({"set": "PR2", "trial": "s28158", "hold": "c1", "a2_mm": 55.2 + 0.01 * i})
        cp.append({"set": "PR2", "trial": "s28158", "hold": "c1", "a2_mm": 55.1, "resB_H1_z": z})
    # rows of other sets / old trials must be ignored
    cl.append({"set": "PR2", "trial": "s28151", "hold": "c1", "a2_mm": 99.0})
    cl.append({"set": "D10", "trial": "s28157", "hold": "c1", "a2_mm": 99.0})
    cp.append({"set": "PR2", "trial": "s28151", "hold": "straddle", "a2_mm": 10.0, "resB_H1_z": -5.0})
    tp, tu = [], []
    for i, (z0, y0, side) in enumerate([(1.0, 0.5, "+x"), (-1.0, -0.6, "+x"), (0.5, 1.2, "+x"), (-0.4, 0.1, "+y"),
                                        (0.2, -1.0, "+x")]):
        tag = f"t{i}"
        tp.append({"set": "PR2", "trial": "s28157", "hold": "straddle", "tag": tag, "side": side,
                   "resA_TA_x": 0.0, "resA_TA_y": y0, "resA_TA_z": z0,
                   "resA_TURN_y": y0 + reseat * y0 + 0.01 * i, "resA_TURN_z": z0 + reseat * z0 - 0.01 * i})
        bad = fail and i == 0
        tu.append({"set": "PR2", "trial": "s28157", "tag": tag, "core_rot_deg": 2.2 if bad else 0.5,
                   "drift_deg": 0.3, "axisA_TA_TURN": "[0.0, 0.0, 1.0]"})
    if fail:
        tp[0]["resA_TA_z"] = fail_offset
        tp[0]["resA_TURN_z"] = fail_offset * (1 + reseat)
    tu.append({"set": "PR2", "trial": "s28151", "tag": "t18", "core_rot_deg": 2.195, "drift_deg": 1.39,
               "axisA_TA_TURN": "[0.01, -0.57, -0.83]"})
    write(d, "b_closure_settle.csv", cl)
    write(d, "b_closure_pose.csv", cp)
    write(d, "turn_pose.csv", tp)
    write(d, "turns.csv", tu)


def result(d: Path) -> dict:
    return json.loads((d / "results" / "predictions_T1_T4.json").read_text())


def test_all_held(tmp_path):
    tables(tmp_path)
    assert C.main(["--dir", str(tmp_path), "--new", NEW]) == 0
    r = result(tmp_path)
    assert [r[k]["outcome"] for k in ("T1", "T2", "T3", "T4")] == ["HELD"] * 4
    assert abs(r["T1"]["straddle_minus_c1_mm"] - 0.5) < 1e-9
    assert 0.1 <= r["T2"]["slope_mm_per_deg"] <= 0.35
    assert [(f["trial"], f["tag"]) for f in r["T4"]["new_failures"]] == [("s28157", "t0")]


def test_falsified(tmp_path):
    tables(tmp_path, st_shift=0.1, slope=0.5, reseat=0.5, fail_offset=0.4)
    assert C.main(["--dir", str(tmp_path), "--new", NEW]) == 0
    r = result(tmp_path)
    assert [r[k]["outcome"] for k in ("T1", "T2", "T3", "T4")] == ["FALSIFIED"] * 4


def test_t4_not_tested_without_failure(tmp_path):
    tables(tmp_path, fail=False)
    C.main(["--dir", str(tmp_path), "--new", NEW])
    assert result(tmp_path)["T4"]["outcome"] == "NOT_TESTED"


def test_undecidable_when_new_tours_absent(tmp_path):
    tables(tmp_path)
    C.main(["--dir", str(tmp_path), "--new", "s28159"])
    r = result(tmp_path)
    assert [r[k]["outcome"] for k in ("T1", "T2", "T3", "T4")] == ["UNDECIDABLE"] * 3 + ["NOT_TESTED"]


def test_refusals(tmp_path):
    tables(tmp_path)
    assert C.main(["--dir", str(tmp_path), "--new", "s28150"]) == 2
    assert C.main(["--dir", str(tmp_path), "--new", "s28157,s28157"]) == 2
    assert C.main(["--dir", str(tmp_path), "--new", NEW, "--out", str(tmp_path / "pilot_r2" / "x.json")]) == 2
    assert C.main(["--dir", str(tmp_path), "--new", NEW]) == 0
    assert C.main(["--dir", str(tmp_path), "--new", NEW]) == 2          # never overwritten
