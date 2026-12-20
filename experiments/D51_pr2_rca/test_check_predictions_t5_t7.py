"""Tests of check_predictions_t5_t7.py: (1) its definitions reproduce the README's six-tour values on the committed
six-tour tables (tables/turn_pose.csv, tables/turns.csv: derived tables, no record); (2) outcomes and refusals on
synthetic tables in tmp_path. No record, no simulation. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/test_check_predictions_t5_t7.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import csv  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("check_predictions_t5_t7", HERE / "check_predictions_t5_t7.py")
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)


# ---------------------------------------------------------------- (1) six-tour reproduction (committed tables)
@pytest.fixture(scope="module")
def six():
    return C.join_rows(C.rd(HERE, "turn_pose.csv"), C.rd(HERE, "turns.csv"))


def test_reproduces_readme_six_tour_values(six):
    assert len(six) == 56
    r = C.evaluate(six)
    assert round(r["T5a"]["mean_y_half_deg"], 2) == 1.10 and round(r["T5a"]["mean_quarter_deg"], 2) == 0.49
    assert round(r["T5b"]["corr_core_abs_y0"], 2) == 0.96
    ps = r["T5c"]["per_side_descriptive"]
    assert round(ps["+y"]["corr_core_r0"], 2) == 0.02 and round(ps["-y"]["corr_core_r0"], 2) == -0.02
    assert round(r["T6"]["slope"], 2) == 0.75 and round(r["T6"]["sd_ratio"], 2) == 0.81
    big = r["T7"]["turns"]
    assert len(big) == 7 and not any(t["pure_reseat"] for t in big)
    perp = [t["perp_deg"] for t in big if t["y_half"]]
    assert perp and 1.29 <= min(perp) and max(perp) <= 1.56
    assert all(r[k]["outcome"] == "HELD" for k in ("T5a", "T5b", "T5c", "T6", "T7"))


def test_new_rows_selects_pr2_new_only(six):
    assert C.new_rows(six, ["s28157"]) == []
    got = C.new_rows(six, ["s28151"])
    assert got and {r["trial"] for r in got} == {"s28151"} and {r["set"] for r in got} == {"PR2"}


# ---------------------------------------------------------------- (2) synthetic tables
def write(d: Path, name: str, rows: list[dict]) -> None:
    (d / "tables").mkdir(parents=True, exist_ok=True)
    with open(d / "tables" / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def turn(trial, tag, side, q, core, r0, r1, axis, sset="PR2"):
    tp = {"set": sset, "trial": trial, "hold": "c1", "tag": tag, "face": "U", "side": side, "core_rot_deg": core,
          "drift_deg": 0.1, **{f"resA_TA_{a}": v for a, v in zip("xyz", r0)},
          **{f"resA_TURN_{a}": v for a, v in zip("xyz", r1)}}
    tu = {"set": sset, "trial": trial, "tag": tag, "q": q, "side": side, "core_rot_deg": core,
          "axisA_TA_TURN": json.dumps(list(axis))}
    return tp, tu


def synth(d: Path, *, half_core=1.2, reseat_big=False, few=False):
    rows = []
    n_half = 3 if few else 6
    for i in range(n_half):          # ±y half turns: core independent of |r0|; large one at i == 0
        side = "+y" if i % 2 else "-y"
        r0 = (0.1, 0.0, 0.5 + 0.2 * ((i * 7) % 5))
        core = half_core + (0.5 if i == 0 else 0.03 * ((i * 3) % 4))
        if i == 0 and reseat_big:
            r0, r1, ax = (0.0, 0.0, 2.0), (0.0, 0.0, 0.2), (0.0, 0.0, -1.0)   # pure re-seat: ratio 0.1, cos 1
            core = 1.8
        else:
            r1 = (r0[0], 1.0, 0.8 * r0[2])
            ax = (0.0, 1.0, 0.0)                                          # perpendicular to -r0
        rows.append(turn("s28157", f"h{i}", side, 2, core, r0, r1, ax))
    for i in range(5):               # +x prime turns: core tracks |y0|
        y0 = 0.3 + 0.3 * i
        rows.append(turn("s28158", f"p{i}", "+x", 3, 0.1 + 0.5 * y0, (0.0, y0, 0.2), (0.0, 0.1, 0.18), (0.0, -1.0, 0.0)))
    for i in range(4):               # quarter turns
        rows.append(turn("s28158", f"q{i}", "+y", 1, 0.4 + 0.02 * i, (0.0, 0.0, -0.4 - 0.1 * i),
                         (0.0, 0.0, -0.3 - 0.08 * i), (0.0, 0.0, 1.0)))
    rows.append(turn("s28151", "old", "+y", 2, 9.9, (0, 0, 9), (0, 0, 0), (0, 0, -1)))          # old trial: ignored
    rows.append(turn("s28157", "d10", "+y", 2, 9.9, (0, 0, 9), (0, 0, 0), (0, 0, -1), sset="D10"))  # other set
    write(d, "turn_pose.csv", [r[0] for r in rows])
    write(d, "turns.csv", [r[1] for r in rows])


NEW = "s28157,s28158"


def run(d, *extra):
    return C.main(["--dir", str(d), "--new", NEW, *extra])


def test_all_held(tmp_path):
    synth(tmp_path)
    assert run(tmp_path) == 0
    r = json.loads((tmp_path / "results" / "predictions_T5_T7.json").read_text())
    assert {k: r[k]["outcome"] for k in ("T5a", "T5b", "T5c", "T6", "T7")} == dict.fromkeys(
        ("T5a", "T5b", "T5c", "T6", "T7"), "HELD")
    assert r["new_trials_with_rows"] == ["s28157", "s28158"] and r["n_new_turns"] == 15
    assert r["T7"]["turns"][0]["tag"] == "h0" and len(r["T7"]["turns"]) == 1


def test_falsified_and_undecidable(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    synth(a, half_core=0.45, reseat_big=True)
    assert run(a) == 0
    r = json.loads((a / "results" / "predictions_T5_T7.json").read_text())
    assert r["T5a"]["outcome"] == "FALSIFIED"          # half turns no larger than quarter turns
    assert r["T7"]["outcome"] == "FALSIFIED" and r["T7"]["part1_no_pure_reseat"] is False
    synth(b, few=True)
    assert run(b) == 0
    r = json.loads((b / "results" / "predictions_T5_T7.json").read_text())
    assert r["T5c"]["outcome"] == "UNDECIDABLE" and r["T5a"]["outcome"] == "HELD"


def test_t7_not_tested_without_large_turn(tmp_path):
    synth(tmp_path, half_core=0.6)
    r = C.evaluate(C.new_rows(C.join_rows(C.rd(tmp_path, "turn_pose.csv"), C.rd(tmp_path, "turns.csv")),
                              NEW.split(",")))
    assert r["T7"]["outcome"] == "NOT_TESTED"


def test_refusals(tmp_path):
    synth(tmp_path)
    assert C.main(["--dir", str(tmp_path), "--new", "s28100"]) == 2
    assert C.main(["--dir", str(tmp_path), "--new", "s28157,s28157"]) == 2
    assert run(tmp_path) == 0
    assert run(tmp_path) == 2                           # existing output is never overwritten
    assert run(tmp_path, "--out", str(tmp_path / "pilot_r2" / "x.json")) == 2
