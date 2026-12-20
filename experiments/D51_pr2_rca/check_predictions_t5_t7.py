"""D51 (UNSCORED): mechanical check of the out-of-sample predictions T5-T7 (README section 7) on PR2 tours 7-10.

Written and committed on 2026-12-20 (02:17Z, commit 99e5617), BEFORE tours 7-10 were read (PILOT_DONE absent; no
record and nothing under pilot_r2/ opened). README section 7 ("T5-T7", commit c770783) says: "No evaluation code for
the new-tours-only subset exists yet: it must be committed before the new tables are opened". This is that code. The
thresholds and the not-testable counts are copied from the README's T5-T7 table and are not to be changed after the
new tables are read; check_predictions.py (T1-T4, a1973d4) is not changed.

Revision 1 (2026-12-20, still before tours 7-10 were opened), after REVIEW_T5T7_FILLER.md: no rule or threshold
changed. It implements the 16 readings of PRESTATED_READINGS.md (markers "R1".."R16" below) and closes M2 (a new
turn in turns.csv without a turn_pose.csv row is listed in the output, T7 is reported "on scorable turns" and flagged),
L1 (--new refuses s28151-s28156), L4 (the output carries this file's SHA-256), L5 (a non-finite input value gives
UNDECIDABLE with a reason, never FALSIFIED) and the T5c reading check (R3).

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
       Reading R3 (stated before reading): one correlation over the +y and -y half turns together is primary; the
       per-side values are reported too. If a side with >= 5 turns has a per-side value on the other side of 0.3
       from the pooled value, the output marks T5c "reading-dependent" (counts for neither cause); the pooled outcome
       is still reported. Pooled six-tour value: -0.03 (n = 19); per side 0.02 / -0.02.
  T6   over all new turns, OLS slope of z1 on z0 (with intercept) in [0.5, 0.95] and sd(z1)/sd(z0) < 1 (ddof 1, as
       x_checks.slope_ratio). UNDECIDABLE if fewer than 8 new turns.
  T7   (i) no new turn with core rotation > 1.5 deg has |r1|/|r0| <= 0.5 and cos(axis, -r0) >= 0.8, and (ii) every
       new ±y half turn with core rotation > 1.5 deg has core rotation x sin(angle(axis, -r0)) >= 1.0 deg
       (x_checks X3 "perp_deg"). NOT_TESTED if no new turn exceeds 1.5 deg. Scored on scorable turns (with a
       turn_pose.csv row); new turns without one are listed and flagged (R16).
Outcomes: HELD, FALSIFIED, UNDECIDABLE, NOT_TESTED (as check_predictions.py). Writes
<dir>/results/predictions_T5_T7.json (refuses an existing file or a path under pilot_r2/) and prints a table.

Usage (WSL, repo root; after run_offline.sh --out-name D51_pr2_rca_t10 ...):
  python -B experiments/D51_pr2_rca/check_predictions_t5_t7.py --dir experiments/D51_pr2_rca_t10 \
      --new s28157,s28158,s28159,s28160
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

T5A_MIN_DIFF_DEG, T5A_MIN_N = 0.3, 3
T5B_MIN_CORR, T5B_MIN_N = 0.5, 4
T5C_MAX_CORR, T5C_MIN_N = 0.3, 5
T6_SLOPE, T6_MIN_N = (0.5, 0.95), 8
T7_LARGE_DEG, T7_RATIO_MAX, T7_COS_MIN, T7_PERP_MIN_DEG = 1.5, 0.5, 0.8, 1.0
NEW_TRIAL_RE = r"s281(5[7-9]|[6-9]\d)"          # R15/L1: new tours only (s28157-s28199); s28151-s28156 refused


def checker_sha256() -> str:
    """L4: SHA-256 of this file, written into the output so the code that scored T5-T7 is identified."""
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def rd(d: Path, name: str) -> list[dict]:
    with open(d / "tables" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def join_rows(tp: list[dict], turns: list[dict]) -> list[dict]:
    """turn_pose rows joined with turns.csv (q, axis); a pose row without a turns row is an error (x_checks too).
    R14: core rotation is turn_pose's core_rot_deg. R13: values used as read from the table (no further rounding)."""
    meta = {(r["set"], r["trial"], r["tag"]): r for r in turns}
    out = []
    for p in tp:
        t = meta[(p["set"], p["trial"], p["tag"])]
        out.append({"set": p["set"], "trial": p["trial"], "tag": p["tag"], "side": p["side"], "q": int(t["q"]),
                    "core": float(p["core_rot_deg"]),
                    "r0": np.array([float(p[f"resA_TA_{a}"]) for a in "xyz"]),
                    "r1": np.array([float(p[f"resA_TURN_{a}"]) for a in "xyz"]),
                    "axis": np.array(json.loads(t["axisA_TA_TURN"]), dtype=float)})   # R10: axisA_TA_TURN
    return out


def new_rows(rows: list[dict], new: list[str]) -> list[dict]:
    return [r for r in rows if r["set"] == "PR2" and r["trial"] in new]          # R14: set PR2, trial in --new


def _float_or_none(s):
    try:
        v = float(s)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def unscored_new_turns(tp: list[dict], turns: list[dict], new: list[str]) -> list[dict]:
    """R16/M2: new PR2 turns present in turns.csv but without a turn_pose.csv row (turn_pose.py skips a turn without
    both poses). They cannot be scored; they are listed with turns.csv's core_rot_deg (None if empty/non-finite)."""
    have = {(p["set"], p["trial"], p["tag"]) for p in tp}
    out = []
    for t in turns:
        if t["set"] == "PR2" and t["trial"] in new and (t["set"], t["trial"], t["tag"]) not in have:
            core = _float_or_none(t.get("core_rot_deg"))
            out.append({"trial": t["trial"], "tag": t["tag"], "side": t.get("side"), "q": t.get("q"),
                        "core_rot_deg": core,
                        "gt_large_or_unknown": core is None or core > T7_LARGE_DEG})
    return out


def _finite(*vals) -> bool:
    return all(np.all(np.isfinite(np.asarray(v, float))) for v in vals)


def _nonfinite(why_what: str, out: dict) -> dict:
    """L5: a NaN/inf input value gives UNDECIDABLE with a reason, never FALSIFIED."""
    return dict(out, outcome="UNDECIDABLE", why=f"non-finite value in {why_what}")


def corr(a, b):
    """R5: Pearson (np.corrcoef). R6: zero variance (or n < 3) -> None ("no spread", UNDECIDABLE)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or a.std() == 0 or b.std() == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def is_y_half(r) -> bool:
    return r["side"] in ("+y", "-y") and r["q"] == 2                             # R2: union of +y and -y, q = 2


def t5a(rows):
    h = [r["core"] for r in rows if is_y_half(r)]
    q = [r["core"] for r in rows if r["q"] == 1]                                 # R1: q = 1 on every side
    out = {"n_y_half": len(h), "n_quarter": len(q), "min_diff_deg": T5A_MIN_DIFF_DEG, "min_n": T5A_MIN_N}
    if len(h) < T5A_MIN_N or len(q) < T5A_MIN_N:
        return dict(out, outcome="UNDECIDABLE", why=f"fewer than {T5A_MIN_N} turns in a group")
    if not _finite(h, q):
        return _nonfinite("core rotation", out)
    mh, mq = float(np.mean(h)), float(np.mean(q))
    return dict(out, mean_y_half_deg=mh, mean_quarter_deg=mq, diff_deg=mh - mq,
                outcome="HELD" if mh - mq >= T5A_MIN_DIFF_DEG else "FALSIFIED")


def t5b(rows):
    R = [r for r in rows if r["side"] == "+x" and r["q"] == 3]
    out = {"n_plus_x_prime": len(R), "min_corr": T5B_MIN_CORR, "min_n": T5B_MIN_N}
    if len(R) < T5B_MIN_N:
        return dict(out, outcome="UNDECIDABLE", why=f"fewer than {T5B_MIN_N} new +x prime turns")
    a, b = [r["core"] for r in R], [abs(r["r0"][1]) for r in R]
    if not _finite(a, b):
        return _nonfinite("core rotation or y0", out)
    c = corr(a, b)
    if c is None:
        return dict(out, outcome="UNDECIDABLE", why="no spread")
    return dict(out, corr_core_abs_y0=c, outcome="HELD" if c >= T5B_MIN_CORR else "FALSIFIED")


def _t5c_side(c) -> bool | None:
    """Which side of 0.3 a correlation lies on: True = holds (< 0.3), None if undefined or non-finite."""
    return None if c is None or not math.isfinite(c) else c < T5C_MAX_CORR


def t5c(rows):
    R = [r for r in rows if is_y_half(r)]
    out = {"n_y_half": len(R), "max_corr": T5C_MAX_CORR, "min_n": T5C_MIN_N,
           "per_side_descriptive": {s: {"n": len(S), "corr_core_r0": corr([r["core"] for r in S],
                                                                          [np.linalg.norm(r["r0"]) for r in S])}
                                    for s in ("+y", "-y") for S in [[r for r in R if r["side"] == s]]}}
    if len(R) < T5C_MIN_N:
        return dict(out, outcome="UNDECIDABLE", why=f"fewer than {T5C_MIN_N} new ±y half turns")
    a, b = [r["core"] for r in R], [np.linalg.norm(r["r0"]) for r in R]
    if not _finite(a, b):
        return _nonfinite("core rotation or r0", out)
    c = corr(a, b)                                                               # R3: pooled correlation is primary
    if c is None:
        return dict(out, outcome="UNDECIDABLE", why="no spread")
    pooled = _t5c_side(c)
    # R3: a side with n >= 5 whose per-side value lies on the other side of 0.3 makes T5c reading-dependent
    disagree = [s for s, v in out["per_side_descriptive"].items()
                if v["n"] >= T5C_MIN_N and _t5c_side(v["corr_core_r0"]) is not None
                and _t5c_side(v["corr_core_r0"]) != pooled]
    res = dict(out, corr_core_r0=c, outcome="HELD" if c < T5C_MAX_CORR else "FALSIFIED",      # R4: one-sided
               reading_dependent=bool(disagree), reading_dependent_sides=disagree)
    if disagree:
        res["outcome_note"] = (f"T5c reading-dependent: per-side value of {', '.join(disagree)} (n >= {T5C_MIN_N}) "
                               f"lies on the other side of {T5C_MAX_CORR} from the pooled value; counts for neither "
                               f"cause")
    return res


def t6(rows):
    out = {"n": len(rows), "slope_range": list(T6_SLOPE), "sd_ratio_max_excl": 1.0, "min_n": T6_MIN_N}
    if len(rows) < T6_MIN_N:                                                     # R8: scorable rows, every class
        return dict(out, outcome="UNDECIDABLE", why=f"fewer than {T6_MIN_N} new turns")
    z0 = np.array([r["r0"][2] for r in rows])
    z1 = np.array([r["r1"][2] for r in rows])
    if not _finite(z0, z1):
        return _nonfinite("z0 or z1", out)
    if z0.std() == 0:
        return dict(out, outcome="UNDECIDABLE", why="no spread in z0")
    X = np.column_stack([np.ones_like(z0), z0])                                  # R7: OLS with intercept
    beta, *_ = np.linalg.lstsq(X, z1, rcond=None)
    slope, ratio = float(beta[1]), float(z1.std(ddof=1) / z0.std(ddof=1))
    ok = T6_SLOPE[0] <= slope <= T6_SLOPE[1] and ratio < 1.0                     # R7: [0.5, 0.95] inclusive; < 1
    return dict(out, slope=slope, sd_ratio=ratio, outcome="HELD" if ok else "FALSIFIED")


def t7_turn(r) -> dict:
    r0, r1 = r["r0"], r["r1"]
    ax = r["axis"] / np.linalg.norm(r["axis"])
    n0 = float(np.linalg.norm(r0))
    if n0 == 0.0:           # R11: no direction back to square: not a re-seat; all rotation counts as perpendicular
        cos, ratio = 0.0, float("inf")
    else:
        cos, ratio = float(ax @ (-r0 / n0)), float(np.linalg.norm(r1) / n0)
    perp = float(r["core"] * np.sqrt(max(0.0, 1.0 - cos ** 2)))                 # R10: core x sin(axis, -r0)
    reseat = ratio <= T7_RATIO_MAX and cos >= T7_COS_MIN                         # R9: both inclusive
    yh = is_y_half(r)
    return {"trial": r["trial"], "tag": r["tag"], "side": r["side"], "q": r["q"], "core_rot_deg": r["core"],
            "ratio_r1_r0": ratio, "cos_axis_back": cos, "perp_deg": perp, "pure_reseat": reseat,
            "y_half": yh, "perp_ok": (perp >= T7_PERP_MIN_DEG) if yh else None}  # R9: perpendicular >= 1.0 inclusive


def t7(rows, unscored: list[dict] | None = None):
    unscored = unscored or []
    n_big_un = sum(1 for u in unscored if u["gt_large_or_unknown"])
    out = {"large_deg": T7_LARGE_DEG, "reseat_rule": {"ratio_max": T7_RATIO_MAX, "cos_min": T7_COS_MIN},
           "perp_min_deg": T7_PERP_MIN_DEG, "scope": "scorable turns (new turns with a turn_pose.csv row)",
           "n_unscored_new_turns": len(unscored), "n_unscored_gt_large_or_unknown": n_big_un,
           "unscored_new_turns_present": bool(unscored), "turns": []}
    bad = [f"{r['trial']} {r['tag']}" for r in rows                            # L5: core of every turn; the rest
           if not _finite(r["core"]) or (r["core"] > T7_LARGE_DEG and              # of the turns > 1.5 deg
                                         (not _finite(r["r0"], r["r1"], r["axis"])
                                          or not np.linalg.norm(r["axis"]) > 0))]
    if bad:
        res = _nonfinite("core rotation, r0, r1 or axis (or a zero axis) of " + ", ".join(bad[:6]), out)
    else:
        big = [t7_turn(r) for r in rows if r["core"] > T7_LARGE_DEG]             # R9: > 1.5 strict
        out["turns"] = big
        if not big:
            res = dict(out, outcome="NOT_TESTED", why=f"no new turn with core rotation > {T7_LARGE_DEG} deg")
        else:
            part1 = not any(t["pure_reseat"] for t in big)
            part2 = all(t["perp_ok"] for t in big if t["y_half"])                # R12: vacuously true if none
            res = dict(out, part1_no_pure_reseat=part1, part2_y_half_perp=part2,
                       outcome="HELD" if part1 and part2 else "FALSIFIED")
    if unscored:                                                                 # R16: "<outcome> on scorable turns"
        res["outcome_note"] = (f"{res['outcome']} on scorable turns; {len(unscored)} unscored new turn(s) (no "
                               f"turn_pose.csv row), {n_big_un} of them > {T7_LARGE_DEG} deg or with unknown core "
                               f"rotation")
    return res


def evaluate(rows: list[dict], unscored: list[dict] | None = None) -> dict:
    return {"T5a": t5a(rows), "T5b": t5b(rows), "T5c": t5c(rows), "T6": t6(rows), "T7": t7(rows, unscored)}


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
    if not new or any(not re.fullmatch(NEW_TRIAL_RE, t) for t in new) or len(set(new)) != len(new):
        print(f"REFUSED: --new must be distinct new PR2 trial ids s28157-s28199 (the in-sample tours s28151-s28156 "
              f"are not scored by T5-T7), got {a.new!r}", file=sys.stderr)
        return 2
    out = a.out or a.dir / "results" / "predictions_T5_T7.json"
    if "pilot_r2" in out.resolve().parts or "pilot_r2" in a.dir.resolve().parts:
        print(f"REFUSED: {out} or {a.dir} is under pilot_r2/", file=sys.stderr)
        return 2
    if out.exists():
        print(f"REFUSED: {out} exists (never overwritten)", file=sys.stderr)
        return 2
    tp, turns = rd(a.dir, "turn_pose.csv"), rd(a.dir, "turns.csv")
    rows = new_rows(join_rows(tp, turns), new)
    unscored = unscored_new_turns(tp, turns, new)
    res = {"label": "UNSCORED; mechanical check of predictions T5-T7 stated before tours 7-10 were read "
                    "(README section 7, c770783; code committed before the new tables were opened; readings "
                    "PRESTATED_READINGS.md)",
           "checker": "experiments/D51_pr2_rca/check_predictions_t5_t7.py", "checker_sha256": checker_sha256(),
           "tables_dir": str(a.dir), "new_trials": new, "new_trials_with_rows": sorted({r["trial"] for r in rows}),
           "new_trials_without_rows": [t for t in new if t not in {r["trial"] for r in rows}],
           "n_new_turns": len(rows), "unscored_new_turns": unscored, "n_unscored_new_turns": len(unscored),
           "unscored_new_turns_present": bool(unscored), **evaluate(rows, unscored)}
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
        print(f"{k}: {v['outcome']:11s} {nums} {v.get('why', '')} {v.get('outcome_note', '')}".rstrip())
    print(f"new trials with rows: {res['new_trials_with_rows']} (of {new}); written {out}")
    if unscored:
        print("UNSCORED new turns (in turns.csv, no turn_pose.csv row): " + ", ".join(
            f"{u['trial']} {u['tag']} core {u['core_rot_deg']}" for u in unscored))
    print(f"checker sha256 {res['checker_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
