"""D51 (UNSCORED): mechanical check of the out-of-sample predictions T1-T4 (README section 7) on PR2 tours 7-10.

Written and committed on 2026-12-19, BEFORE tours 7-10 were read (PILOT_DONE absent; the six finished records only,
P-203). The thresholds below are copied from README section 7 and are not to be changed after the new tours are read.

Input: the tables of an offline re-run that includes the new tours (run_offline.sh --out-name D51_pr2_rca_t10 ...):
  <dir>/tables/b_closure_settle.csv  (T1: B's held closure aperture a2_mm by hold)
  <dir>/tables/b_closure_pose.csv    (T2: a2_mm vs resB_H1_z, the misalignment about B's approach axis at H1 end)
  <dir>/tables/turn_pose.csv         (T3: z0 = resA_TA_z, dz = resA_TURN_z - z0; y0, dy likewise; +x subset)
  <dir>/tables/turns.csv             (T4: core_rot_deg > 2.0 or drift_deg > 1.0, the criteria.py section 5.2 limits;
                                      rotation axis axisA_TA_TURN; joined to turn_pose.csv on trial and tag)
Only rows with set == PR2 and trial in --new count ("the new tours"; ASSUMPTION: section 7's heading "for PR2 tours
7-10" makes every prediction new-tour only). Row selection follows analyse.py (all closure rows including retries;
all turn rows). Nothing else is read; no record, no simulation.

Outcomes per prediction: HELD, FALSIFIED, UNDECIDABLE (too few rows: fewer than 1 closure per hold for T1, fewer than
3 points for a correlation), NOT_TESTED (T4 with no new failure). Writes <dir>/results/predictions_T1_T4.json (refuses
an existing file) and prints a table.

Usage (WSL, repo root):
  python -B experiments/D51_pr2_rca/check_predictions.py --dir experiments/D51_pr2_rca_t10 \
      --new s28157,s28158,s28159,s28160[,s28161,s28162]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

T1_MIN_MM = 0.3
T2_MIN_CORR, T2_SLOPE = 0.5, (0.1, 0.35)
T3_MAX_CORR_Z, T3_MAX_CORR_Y_PX = -0.3, -0.5
T4_MIN_OFFSET_DEG = 1.0
CORE_ROT_MAX, DRIFT_MAX = 2.0, 1.0


def rd(d: Path, name: str) -> list[dict]:
    with open(d / "tables" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def new_rows(rows, new):
    return [r for r in rows if r["set"] == "PR2" and r["trial"] in new]


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def t1(cl):
    st = [float(r["a2_mm"]) for r in cl if r["hold"] == "straddle"]
    c1 = [float(r["a2_mm"]) for r in cl if r["hold"] == "c1"]
    out = {"n_straddle": len(st), "n_c1": len(c1), "threshold_mm": T1_MIN_MM}
    if not st or not c1:
        return dict(out, outcome="UNDECIDABLE", why="a hold has no closure in the new tours")
    diff = float(np.mean(st) - np.mean(c1))
    return dict(out, straddle_minus_c1_mm=diff, outcome="HELD" if diff >= T1_MIN_MM else "FALSIFIED")


def t2(cp):
    R = [r for r in cp if r["hold"] == "straddle"]
    a, z = [float(r["a2_mm"]) for r in R], [float(r["resB_H1_z"]) for r in R]
    out = {"n": len(R), "min_corr": T2_MIN_CORR, "slope_range_mm_per_deg": list(T2_SLOPE)}
    c = corr(z, a)
    if c is None:
        return dict(out, outcome="UNDECIDABLE", why="fewer than 3 straddle closures (or no spread)")
    k = float(np.polyfit(z, a, 1)[0])
    ok = c >= T2_MIN_CORR and T2_SLOPE[0] <= k <= T2_SLOPE[1]
    return dict(out, corr=c, slope_mm_per_deg=k, outcome="HELD" if ok else "FALSIFIED")


def t3(tp):
    z0 = np.array([float(r["resA_TA_z"]) for r in tp])
    dz = np.array([float(r["resA_TURN_z"]) for r in tp]) - z0
    px = [r for r in tp if r["side"] == "+x"]
    y0 = np.array([float(r["resA_TA_y"]) for r in px])
    dy = np.array([float(r["resA_TURN_y"]) for r in px]) - y0
    cz, cy = corr(z0, dz), corr(y0, dy)
    out = {"n_all": len(tp), "n_plus_x": len(px), "max_corr_z0_dz": T3_MAX_CORR_Z,
           "max_corr_y0_dy_plus_x": T3_MAX_CORR_Y_PX, "corr_z0_dz": cz, "corr_y0_dy_plus_x": cy}
    if cz is None or cy is None:
        return dict(out, outcome="UNDECIDABLE", why="fewer than 3 turns (all, or at +x)")
    ok = cz < T3_MAX_CORR_Z and cy < T3_MAX_CORR_Y_PX
    return dict(out, outcome="HELD" if ok else "FALSIFIED")


def parse_axis(s: str) -> np.ndarray:
    v = np.array([float(x) for x in re.findall(r"-?\d+(?:\.\d+)?(?:[eE]-?\d+)?", s)])
    if v.shape != (3,):
        raise ValueError(f"axis {s!r}")
    return v / np.linalg.norm(v)


def t4(turns, tp):
    pose = {(r["trial"], r["tag"]): r for r in tp}
    fails = []
    for r in turns:
        cr, dr = float(r["core_rot_deg"]), float(r["drift_deg"])
        if cr <= CORE_ROT_MAX and dr <= DRIFT_MAX:
            continue
        p = pose.get((r["trial"], r["tag"]))
        item = {"trial": r["trial"], "tag": r["tag"], "core_rot_deg": cr, "drift_deg": dr}
        if p is None:
            item.update(offset_along_axis_deg=None, ok=False, why="no turn_pose row")
        else:
            res = np.array([float(p[f"resA_TA_{c}"]) for c in "xyz"])
            off = float(abs(res @ parse_axis(r["axisA_TA_TURN"])))
            item.update(offset_along_axis_deg=off, ok=off >= T4_MIN_OFFSET_DEG)
        fails.append(item)
    out = {"min_offset_deg": T4_MIN_OFFSET_DEG, "limits": {"core_rot_deg": CORE_ROT_MAX, "drift_deg": DRIFT_MAX},
           "new_failures": fails}
    if not fails:
        return dict(out, outcome="NOT_TESTED", why="no new section 5.2 core-rotation or drift failure")
    return dict(out, outcome="HELD" if all(f["ok"] for f in fails) else "FALSIFIED")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", required=True, type=Path, help="folder with tables/ from an offline re-run")
    ap.add_argument("--new", required=True, help="comma-separated new trial ids (tours 7-10, plus any top-up)")
    ap.add_argument("--out", type=Path, default=None, help="output file (default <dir>/results/predictions_T1_T4.json)")
    a = ap.parse_args(argv)
    new = [t for t in a.new.split(",") if t]
    if not new or any(not re.fullmatch(r"s281(5[1-9]|[6-9]\d)", t) for t in new) or len(set(new)) != len(new):
        print(f"REFUSED: --new must be distinct PR2 trial ids s28151-s28199, got {a.new!r}", file=sys.stderr)
        return 2
    out = a.out or a.dir / "results" / "predictions_T1_T4.json"
    if "pilot_r2" in out.resolve().parts:
        print(f"REFUSED: {out} is under pilot_r2/", file=sys.stderr)
        return 2
    if out.exists():
        print(f"REFUSED: {out} exists (never overwritten)", file=sys.stderr)
        return 2
    cl, cp = new_rows(rd(a.dir, "b_closure_settle.csv"), new), new_rows(rd(a.dir, "b_closure_pose.csv"), new)
    tp, tu = new_rows(rd(a.dir, "turn_pose.csv"), new), new_rows(rd(a.dir, "turns.csv"), new)
    seen = sorted({r["trial"] for r in tu} | {r["trial"] for r in cl})
    res = {"label": "UNSCORED; mechanical check of predictions stated before tours 7-10 were read (README section 7)",
           "tables_dir": str(a.dir), "new_trials": new, "new_trials_with_rows": seen,
           "T1": t1(cl), "T2": t2(cp), "T3": t3(tp), "T4": t4(tu, tp)}
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    for k in ("T1", "T2", "T3", "T4"):
        v = res[k]
        nums = {x: (round(y, 4) if isinstance(y, float) else y) for x, y in v.items()
                if x in ("straddle_minus_c1_mm", "corr", "slope_mm_per_deg", "corr_z0_dz", "corr_y0_dy_plus_x",
                         "n", "n_straddle", "n_c1", "n_all", "n_plus_x")}
        if k == "T4":
            nums = {"new_failures": [(f["trial"], f["tag"], f["offset_along_axis_deg"]) for f in v["new_failures"]]}
        print(f"{k}: {v['outcome']:11s} {nums} {v.get('why', '')}")
    print(f"new trials with rows: {seen} (of {new}); written {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
