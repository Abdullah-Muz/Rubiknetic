"""Fresh-seed check of B1c = pre1 (UNSCORED; P-162): summary CSVs and the mechanical verdict of the rule frozen in
FROZEN.md. Adapted from ../fresh_check/fresh_analyze.py (P-159): candidate arm "b1c" instead of "cage", P-162 seeds,
condition (v), cage (P-159) start-only arm on set B reported but not in the rule.
Reads runs/full_<arm>_<seed>.json (set A, 50500-50539; base, b1c) and runs/start_<arm>_<seed>.json (set B,
50600-50699; base, b1c, cage). Writes starts.csv, paired_A.csv, verdict.json; prints the verdict and report numbers."""
from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
A = list(range(50500, 50540))
B = list(range(50600, 50700))
RULE = ("base", "b1c")
SETS = (("A", A, "full", RULE), ("B", B, "start", RULE + ("cage",)))
ALL_ARMS = RULE + ("cage",)
DROP_SHIFT_TXT, T0_OFFSET_TXT = "stand drop shift", "from nominal at t0"


def load(mode, arm, s):
    f = H / "runs" / f"{mode}_{arm}_{s}.json"
    return json.loads(f.read_text()) if f.exists() else None


def category(reason: str) -> str:
    """Failure-reason category: G2's reason text without move numbers, move names and numbers."""
    r = re.sub(r"move \d+ \S+: ", "", reason)
    r = re.sub(r"[-+]?\d+(\.\d+)?", "#", r)
    return r.strip()


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, p)


def q(v):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if not len(v):
        return {}
    return {"n": int(len(v)), "min": float(v.min()), "median": float(np.median(v)), "p95": float(np.percentile(v, 95)),
            "max": float(v.max())}


def main():
    missing = []
    starts = []
    for setname, seeds, mode, arms in SETS:
        for s in seeds:
            for arm in arms:
                r = load(mode, arm, s)
                if r is None:
                    missing.append(f"{mode}_{arm}_{s}")
                    continue
                t0 = r.get("t0") or {}
                st = t0.get("start", {})
                starts.append({"set": setname, "seed": s, "arm": arm, "void": r["void"],
                               "void_reasons": " | ".join(t0.get("void_reasons") or []) + (
                                   " | harness: " + r["harness_error"].splitlines()[0] if r.get("harness_error") else ""),
                               "delta0_t0_deg": t0.get("delta0_t0_deg"), "split_frac": t0.get("split_frac"),
                               "t0_offset_norm_mm": st.get("core_offset_from_nominal_mm"),
                               "t0_offset_axial_mm": t0.get("t0_offset_axial_mm"),
                               "t0_offset_world_mm": t0.get("t0_offset_world_mm"),
                               "stand_drop_shift_mm": st.get("stand_drop_shift_mm"),
                               "pen_cubie_start_mm": (t0.get("start_contacts") or {}).get("pen_cubie")})
    if not starts:
        print("no records")
        return
    with open(H / "starts.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(starts[0].keys()))
        w.writeheader()
        w.writerows(starts)
    V = {arm: [x for x in starts if x["arm"] == arm] for arm in ALL_ARMS}
    void_rate = {arm: sum(x["void"] for x in V[arm]) / max(1, len(V[arm])) for arm in ALL_ARMS}
    n_starts = {arm: len(V[arm]) for arm in ALL_ARMS}
    # paired set A
    rows, guard, new_modes, cand_harness = [], [], [], []
    b0_fail_cats = set()
    for s in A:
        rb, rc = load("full", "base", s), load("full", "b1c", s)
        if rb is None or rc is None:
            continue
        if rc.get("guard_stops"):
            guard.append(s)
        if not rc["void"] and (rc.get("harness_error") or rc.get("aborted") or rc.get("audit_violations")
                               or rc.get("numerical_failures")):
            cand_harness.append(s)
        if rb["void"] or rc["void"]:
            continue
        rows.append({"seed": s, "moves": rb["spec"]["moves"], "b0_pass": rb["g2_pass"], "b1c_pass": rc["g2_pass"],
                     "b0_delta0": rb["t0"]["delta0_t0_deg"], "b1c_delta0": rc["t0"]["delta0_t0_deg"],
                     "b0_split": rb["t0"]["split_frac"], "b1c_split": rc["t0"]["split_frac"],
                     "b0_core_rot": [round(p["core_rot_deg"], 3) for p in rb["per_move"]],
                     "b1c_core_rot": [round(p["core_rot_deg"], 3) for p in rc["per_move"]],
                     "b0_total": rb["trial"].get("core_rot_total_deg"), "b1c_total": rc["trial"].get("core_rot_total_deg"),
                     "b0_fail": " | ".join(rb["fail_reasons"] or []), "b1c_fail": " | ".join(rc["fail_reasons"] or [])})
        if not rb["g2_pass"]:
            b0_fail_cats |= {category(x) for x in rb["fail_reasons"] or []}
    for r in rows:
        if not r["b1c_pass"]:
            for x in r["b1c_fail"].split(" | "):
                if x and category(x) not in b0_fail_cats:
                    new_modes.append((r["seed"], x))
    with open(H / "paired_A.csv", "w", newline="") as f:
        if rows:
            w = csv.DictWriter(f, list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    nb_fail = sum(not r["b0_pass"] for r in rows)
    fixed = sum((not r["b0_pass"]) and r["b1c_pass"] for r in rows)
    broken = sum(r["b0_pass"] and not r["b1c_pass"] for r in rows)
    # (v): median axial (world x) t0 offset over all 140 starts per arm that have a t0 record (void or not)
    ax = {arm: [x["t0_offset_axial_mm"] for x in V[arm] if x["t0_offset_axial_mm"] is not None] for arm in ALL_ARMS}
    ax_med = {arm: float(np.median(ax[arm])) if ax[arm] else None for arm in ALL_ARMS}
    ax_diff = (ax_med["b1c"] - ax_med["base"]) if ax_med["b1c"] is not None and ax_med["base"] is not None else None
    cond = {
        "i_b1c_breaks_0_B0_passes": broken == 0,
        "ii_b1c_fixes_at_least_half_of_B0_failures": fixed >= 0.5 * nb_fail,
        "iii_b1c_void_rate_le_B0_plus_5pp": (void_rate["b1c"] - void_rate["base"]) * 100 <= 5.0,
        "iv_no_guard_stops_or_new_failure_modes": not guard and not new_modes and not cand_harness,
        "v_b1c_median_axial_t0_offset_within_0p3mm_of_B0": ax_diff is not None and abs(ax_diff) <= 0.3,
    }
    verdict = "INCOMPLETE (missing jobs)" if missing else ("HOLDS" if all(cond.values()) else "DOES NOT HOLD")
    mx = {arm: [max(r[f"{'b0' if arm == 'base' else 'b1c'}_core_rot"]) for r in rows] for arm in RULE}
    Bst = {arm: [x for x in V[arm] if x["set"] == "B"] for arm in ALL_ARMS}
    frac15 = {arm: sum((x["delta0_t0_deg"] or 0) > 1.5 for x in Bst[arm]) / max(1, len(Bst[arm])) for arm in ALL_ARMS}
    frac15_valid = {arm: (sum((x["delta0_t0_deg"] or 0) > 1.5 for x in Bst[arm] if not x["void"])
                          / max(1, sum(not x["void"] for x in Bst[arm]))) for arm in ALL_ARMS}
    pred = {"b0_fail_and_d0gt15": sum((not r["b0_pass"]) and r["b0_delta0"] > 1.5 for r in rows),
            "b0_fail_and_d0le15": sum((not r["b0_pass"]) and r["b0_delta0"] <= 1.5 for r in rows),
            "b0_pass_and_d0gt15": sum(r["b0_pass"] and r["b0_delta0"] > 1.5 for r in rows),
            "b0_pass_and_d0le15": sum(r["b0_pass"] and r["b0_delta0"] <= 1.5 for r in rows)}

    def nvoid(arm, txt, xs=None):
        return sum(txt in x["void_reasons"] for x in (xs if xs is not None else V[arm]))

    def axial_med(xs):
        v = [x["t0_offset_axial_mm"] for x in xs if x["t0_offset_axial_mm"] is not None]
        return float(np.median(v)) if v else None
    out = {"verdict": verdict, "conditions": cond, "missing_jobs": missing,
           "n_starts": n_starts, "void_count": {a: sum(x["void"] for x in V[a]) for a in ALL_ARMS},
           "void_rate": void_rate, "void_rate_diff_pp_b1c_minus_b0": (void_rate["b1c"] - void_rate["base"]) * 100,
           "void_A": {a: sum(x["void"] for x in V[a] if x["set"] == "A") for a in ALL_ARMS},
           "void_B": {a: sum(x["void"] for x in V[a] if x["set"] == "B") for a in ALL_ARMS},
           "void_stand_drop_shift": {a: nvoid(a, DROP_SHIFT_TXT) for a in ALL_ARMS},
           "void_t0_offset": {a: nvoid(a, T0_OFFSET_TXT) for a in ALL_ARMS},
           "void_stand_drop_shift_setB": {a: nvoid(a, DROP_SHIFT_TXT, Bst[a]) for a in ALL_ARMS},
           "void_t0_offset_setB": {a: nvoid(a, T0_OFFSET_TXT, Bst[a]) for a in ALL_ARMS},
           "void_rate_setB": {a: sum(x["void"] for x in Bst[a]) / max(1, len(Bst[a])) for a in ALL_ARMS},
           "paired_n": len(rows), "b0_pass": sum(r["b0_pass"] for r in rows), "b1c_pass": sum(r["b1c_pass"] for r in rows),
           "b0_failures": nb_fail, "fixed": fixed, "broken": broken, "mcnemar_exact_p": mcnemar_exact(fixed, broken),
           "guard_stop_seeds_b1c": guard, "new_failure_modes_b1c": new_modes, "b1c_harness_or_integrity": cand_harness,
           "per_move_max_core_rot_deg": {a: q(mx[a]) for a in RULE},
           "median_axial_t0_offset_mm": ax_med, "median_axial_diff_b1c_minus_b0_mm": ax_diff,
           "median_axial_setB_mm": {a: axial_med(Bst[a]) for a in ALL_ARMS},
           "B_frac_delta0_gt_1p5_all": frac15, "B_frac_delta0_gt_1p5_valid": frac15_valid,
           "delta0_all_starts": {a: q([x["delta0_t0_deg"] for x in V[a]]) for a in ALL_ARMS},
           "split_all_starts": {a: q([x["split_frac"] for x in V[a]]) for a in ALL_ARMS},
           "stand_drop_shift_mm": {a: q([x["stand_drop_shift_mm"] for x in V[a]]) for a in ALL_ARMS},
           "t0_offset_norm_mm": {a: q([x["t0_offset_norm_mm"] for x in V[a]]) for a in ALL_ARMS},
           "t0_offset_axial_mm": {a: q([x["t0_offset_axial_mm"] for x in V[a]]) for a in ALL_ARMS},
           "t0_offset_norm_gt_2p5": {a: sum((x["t0_offset_norm_mm"] or 0) > 2.5 for x in V[a]) for a in ALL_ARMS},
           "delta0_predictor_on_A_paired": pred,
           "void_reason_categories": {a: sorted({category(y) for x in V[a] if x["void"]
                                                 for y in x["void_reasons"].split(" | ") if y}) for a in ALL_ARMS}}
    (H / "verdict.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
