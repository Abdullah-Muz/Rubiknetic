"""D51 (UNSCORED): mechanical check of the out-of-sample predictions T5-T7 (README section 7) on PR2 tours 7-10.

Written and committed on 2026-12-20 (about 02:30Z), BEFORE tours 7-10 were read (PILOT_DONE absent; no record and
nothing under pilot_r2/ opened). README section 7 ("T5-T7", commit c770783) says: "No evaluation code for the
new-tours-only subset exists yet: it must be committed before the new tables are opened". This is that code. The
thresholds and the not-testable counts are copied from the README's T5-T7 table and are not to be changed after the
new tables are read; check_predictions.py (T1-T4, a1973d4) is not changed.

Definitions (X1_X3_PRESTATED.md, x_checks.py; joined on set, trial, tag):
  r0 = resA_TA_{x,y,z}, r1 = resA_TURN_{x,y,z} (turn_pose.csv; degrees, A's gripper axes, y = pad axis);
  core rotation = core_rot_deg (turn_pose.csv); q (1 quarter, 2 half, 3 prime) and axisA_TA_TURN (turns.csv);
  side = turn_pose.csv side (+x, +y, -y); "back to square" = -r0 / |r0|.
Only rows with set == PR2 and trial in --new count (as check_predictions.py).

  T5a  mean core rotation of the new ±y half turns (side +y or -y, q = 2) minus that of the new quarter turns (q = 1,
       every side) >= 0.3 deg. UNDECIDABLE if either group has fewer than 3 turns.
       (On the committed 56 six-tour turns these groups give 1.101 deg and 0.487 deg, the README's "1.10 vs 0.49";
       test_check_predictions_t5_t7.py checks it.)
  T5b  within the new +x prime turns (side +x, q = 3), corr(core rotation, |y0|) >= 0.5. UNDECIDABLE if fewer than 4.
  T5c  within the new ±y half turns, corr(core rotation, |r0|) < 0.3. UNDECIDABLE if fewer than 5.
       ASSUMPTION (stated before reading): one correlation over the +y and -y half turns together, as the README's
       wording "within the new ±y half turns" reads; the README's six-tour figures "0.02 / -0.02" are the per-side
       values, which are reported here too (descriptive, no threshold). Pooled six-tour value: -0.03 (n = 19).
  T6   over all new turns, OLS slope of z1 on z0 (with intercept) in [0.5, 0.95] and sd(z1)/sd(z0) < 1 (ddof 1, as
       x_checks.slope_ratio). UNDECIDABLE if fewer than 8 new turns.
  T7   (i) no new turn with core rotation > 1.5 deg has |r1|/|r0| <= 0.5 and cos(axis, -r0) >= 0.8, and (ii) every
       new ±y half turn with core rotation > 1.5 deg has core rotation x sin(angle(axis, -r0)) >= 1.0 deg
       (x_checks X3 "perp_deg"). NOT_TESTED if no new turn exceeds 1.5 deg.
Outcomes: HELD, FALSIFIED, UNDECIDABLE, NOT_TESTED (as check_predictions.py). Writes
<dir>/results/predictions_T5_T7.json (refuses an existing file or a path under pilot_r2/) and prints a table.

Usage (WSL, repo root; after run_offline.sh --out-name D51_pr2_rca_t10 ...):
  python -B experiments/D51_pr2_rca/check_predictions_t5_t7.py --dir experiments/D51_pr2_rca_t10 \
      --new s28157,s28158,s28159,s28160
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

T5A_MIN_DIFF_DEG, T5A_MIN_N = 0.3, 3
T5B_MIN_CORR, T5B_MIN_N = 0.5, 4
T5C_MAX_CORR, T5C_MIN_N = 0.3, 5
T6_SLOPE, T6_MIN_N = (0.5, 0.95), 8
T7_LARGE_DEG, T7_RATIO_MAX, T7_COS_MIN, T7_PERP_MIN_DEG = 1.5, 0.5, 0.8, 1.0


def rd(d: Path, name: str) -> list[dict]:
    with open(d / "tables" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def join_rows(tp: list[dict], turns: list[dict]) -> list[dict]:
    """turn_pose rows joined with turns.csv (q, axis); a pose row without a turns row is an error (x_checks too)."""
    meta = {(r["set"], r["trial"], r["tag"]): r for r in turns}
    out = []
    for p in tp:
        t = meta[(p["set"], p["trial"], p["tag"])]
        out.append({"set": p["set"], "trial": p["trial"], "tag": p["tag"], "side": p["side"], "q": int(t["q"]),
                    "core": float(p["core_rot_deg"]),
                    "r0": np.array([float(p[f"resA_TA_{a}"]) for a in "xyz"]),
                    "r1": np.array([float(p[f"resA_TURN_{a}"]) for a in "xyz"]),
                    "axis": np.array(json.loads(t["axisA_TA_TURN"]), dtype=float)})
    return out


def new_rows(rows: list[dict], new: list[str]) -> list[dict]:
    return [r for r in rows if r["set"] == "PR2" and r["trial"] in new]


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or a.std() == 0 or b.std() == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def is_y_half(r) -> bool:
    return r["side"] in ("+y", "-y") and r["q"] == 2


def t5a(rows):
    h = [r["core"] for r in rows if is_y_half(r)]
    q = [r["core"] for r in rows if r["q"] == 1]
    out = {"n_y_half": len(h), "n_quarter": len(q), "min_diff_deg": T5A_MIN_DIFF_DEG, "min_n": T5A_MIN_N}
    if len(h) < T5A_MIN_N or len(q) < T5A_MIN_N:
        return dict(out, outcome="UNDECIDABLE", why=f"fewer than {T5A_MIN_N} turns in a group")
    mh, mq = float(np.mean(h)), float(np.mean(q))
    return dict(out, mean_y_half_deg=mh, mean_quarter_deg=mq, diff_deg=mh - mq,
                outcome="HELD" if mh - mq >= T5A_MIN_DIFF_DEG else "FALSIFIED")


def t5b(rows):
    R = [r for r in rows if r["side"] == "+x" and r["q"] == 3]
    out = {"n_plus_x_prime": len(R), "min_corr": T5B_MIN_CORR, "min_n": T5B_MIN_N}
    if len(R) < T5B_MIN_N:
        return dict(out, outcome="UNDECIDABLE", why=f"fewer than {T5B_MIN_N} new +x prime turns")
    c = corr([r["core"] for r in R], [abs(r["r0"][1]) for r in R])
    if c is None:
        return dict(out, outcome="UNDECIDABLE", why="no spread")
    return dict(out, corr_core_abs_y0=c, outcome="HELD" if c >= T5B_MIN_CORR else "FALSIFIED")


def t5c(rows):
    R = [r for r in rows if is_y_half(r)]
    out = {"n_y_half": len(R), "max_corr": T5C_MAX_CORR, "min_n": T5C_MIN_N,
           "per_side_descriptive": {s: {"n": len(S), "corr_core_r0": corr([r["core"] for r in S],
                                                                          [np.linalg.norm(r["r0"]) for r in S])}
                                    for s in ("+y", "-y") for S in [[r for r in R if r["side"] == s]]}}
    if len(R) < T5C_MIN_N:
        return dict(out, outcome="UNDECIDABLE", why=f"fewer than {T5C_MIN_N} new ±y half turns")
    c = corr([r["core"] for r in R], [np.linalg.norm(r["r0"]) for r in R])
    if c is None:
        return dict(out, outcome="UNDECIDABLE", why="no spread")
    return dict(out, corr_core_r0=c, outcome="HELD" if c < T5C_MAX_CORR else "FALSIFIED")


def t6(rows):
    out = {"n": len(rows), "slope_range": list(T6_SLOPE), "sd_ratio_max_excl": 1.0, "min_n": T6_MIN_N}
    if len(rows) < T6_MIN_N:
        return dict(out, outcome="UNDECIDABLE", why=f"fewer than {T6_MIN_N} new turns")
    z0 = np.array([r["r0"][2] for r in rows])
    z1 = np.array([r["r1"][2] for r in rows])
    if z0.std() == 0:
        return dict(out, outcome="UNDECIDABLE", why="no spread in z0")
    X = np.column_stack([np.ones_like(z0), z0])
    beta, *_ = np.linalg.lstsq(X, z1, rcond=None)
    slope, ratio = float(beta[1]), float(z1.std(ddof=1) / z0.std(ddof=1))
    ok = T6_SLOPE[0] <= slope <= T6_SLOPE[1] and ratio < 1.0
    return dict(out, slope=slope, sd_ratio=ratio, outcome="HELD" if ok else "FALSIFIED")


def t7_turn(r) -> dict:
    r0, r1 = r["r0"], r["r1"]
    ax = r["axis"] / np.linalg.norm(r["axis"])
    n0 = float(np.linalg.norm(r0))
    if n0 == 0.0:           # no direction back to square: cannot be a re-seat; all rotation counts as perpendicular
        cos, ratio = 0.0, float("inf")
    else:
        cos, ratio = float(ax @ (-r0 / n0)), float(np.linalg.norm(r1) / n0)
    perp = float(r["core"] * np.sqrt(max(0.0, 1.0 - cos ** 2)))
    reseat = ratio <= T7_RATIO_MAX and cos >= T7_COS_MIN
    yh = is_y_half(r)
    return {"trial": r["trial"], "tag": r["tag"], "side": r["side"], "q": r["q"], "core_rot_deg": r["core"],
            "ratio_r1_r0": ratio, "cos_axis_back": cos, "perp_deg": perp, "pure_reseat": reseat,
            "y_half": yh, "perp_ok": (perp >= T7_PERP_MIN_DEG) if yh else None}


def t7(rows):
    big = [t7_turn(r) for r in rows if r["core"] > T7_LARGE_DEG]
    out = {"large_deg": T7_LARGE_DEG, "reseat_rule": {"ratio_max": T7_RATIO_MAX, "cos_min": T7_COS_MIN},
           "perp_min_deg": T7_PERP_MIN_DEG, "turns": big}
    if not big:
        return dict(out, outcome="NOT_TESTED", why=f"no new turn with core rotation > {T7_LARGE_DEG} deg")
    part1 = not any(t["pure_reseat"] for t in big)
    part2 = all(t["perp_ok"] for t in big if t["y_half"])
    return dict(out, part1_no_pure_reseat=part1, part2_y_half_perp=part2,
                outcome="HELD" if part1 and part2 else "FALSIFIED")


def evaluate(rows: list[dict]) -> dict:
    return {"T5a": t5a(rows), "T5b": t5b(rows), "T5c": t5c(rows), "T6": t6(rows), "T7": t7(rows)}


def _jdefault(o):
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    raise TypeError(type(o))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", required=True, type=Path, help="folder with tables/ from an offline re-run")
    ap.add_argument("--new", required=True, help="comma-separated new trial ids (tours 7-10, plus any top-up)")
    ap.add_argument("--out", type=Path, default=None, help="output file (default <dir>/results/predictions_T5_T7.json)")
    a = ap.parse_args(argv)
    new = [t for t in a.new.split(",") if t]
    if not new or any(not re.fullmatch(r"s281(5[1-9]|[6-9]\d)", t) for t in new) or len(set(new)) != len(new):
        print(f"REFUSED: --new must be distinct PR2 trial ids s28151-s28199, got {a.new!r}", file=sys.stderr)
        return 2
    out = a.out or a.dir / "results" / "predictions_T5_T7.json"
    if "pilot_r2" in out.resolve().parts or "pilot_r2" in a.dir.resolve().parts:
        print(f"REFUSED: {out} or {a.dir} is under pilot_r2/", file=sys.stderr)
        return 2
    if out.exists():
        print(f"REFUSED: {out} exists (never overwritten)", file=sys.stderr)
        return 2
    rows = new_rows(join_rows(rd(a.dir, "turn_pose.csv"), rd(a.dir, "turns.csv")), new)
    res = {"label": "UNSCORED; mechanical check of predictions T5-T7 stated before tours 7-10 were read "
                    "(README section 7, c770783; code committed before the new tables were opened)",
           "tables_dir": str(a.dir), "new_trials": new, "new_trials_with_rows": sorted({r["trial"] for r in rows}),
           "n_new_turns": len(rows), **evaluate(rows)}
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=1, default=_jdefault)
        f.write("\n")
    keys = ("diff_deg", "mean_y_half_deg", "mean_quarter_deg", "corr_core_abs_y0", "corr_core_r0", "slope",
            "sd_ratio", "n_y_half", "n_quarter", "n_plus_x_prime", "n", "part1_no_pure_reseat", "part2_y_half_perp")
    for k in ("T5a", "T5b", "T5c", "T6", "T7"):
        v = res[k]
        nums = {x: (round(y, 4) if isinstance(y, float) else y) for x, y in v.items() if x in keys}
        if k == "T7":
            nums["large"] = [(t["trial"], t["tag"], round(t["core_rot_deg"], 3)) for t in v["turns"]]
        print(f"{k}: {v['outcome']:11s} {nums} {v.get('why', '')}")
    print(f"new trials with rows: {res['new_trials_with_rows']} (of {new}); written {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
