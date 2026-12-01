"""Fresh-seed check: summary CSVs and the mechanical verdict of the rule frozen in FROZEN.md (UNSCORED).
Reads runs/full_<arm>_<seed>.json (set A, 50100-50139) and runs/start_<arm>_<seed>.json (set B, 50200-50299).
Writes starts.csv (all 140 starts x 2 arms), paired_A.csv, verdict.json; prints the verdict and the report numbers."""
from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
A = list(range(50100, 50140))
B = list(range(50200, 50300))
ARMS = ("base", "cage")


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
    for setname, seeds, mode in (("A", A, "full"), ("B", B, "start")):
        for s in seeds:
            for arm in ARMS:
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
    with open(H / "starts.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(starts[0].keys()))
        w.writeheader()
        w.writerows(starts)
    V = {arm: [x for x in starts if x["arm"] == arm] for arm in ARMS}
    void_rate = {arm: sum(x["void"] for x in V[arm]) / len(V[arm]) for arm in ARMS}
    n_starts = {arm: len(V[arm]) for arm in ARMS}
    # paired set A
    rows, guard, new_modes, cage_harness = [], [], [], []
    b0_fail_cats = set()
    for s in A:
        rb, rc = load("full", "base", s), load("full", "cage", s)
        if rb is None or rc is None:
            continue
        if rc.get("guard_stops"):
            guard.append(s)
        if not rc["void"] and (rc.get("harness_error") or rc.get("aborted") or rc.get("audit_violations")
                               or rc.get("numerical_failures")):
            cage_harness.append(s)
        if rb["void"] or rc["void"]:
            continue
        rows.append({"seed": s, "moves": rb["spec"]["moves"], "b0_pass": rb["g2_pass"], "cage_pass": rc["g2_pass"],
                     "b0_delta0": rb["t0"]["delta0_t0_deg"], "cage_delta0": rc["t0"]["delta0_t0_deg"],
                     "b0_split": rb["t0"]["split_frac"], "cage_split": rc["t0"]["split_frac"],
                     "b0_core_rot": [round(p["core_rot_deg"], 3) for p in rb["per_move"]],
                     "cage_core_rot": [round(p["core_rot_deg"], 3) for p in rc["per_move"]],
                     "b0_total": rb["trial"].get("core_rot_total_deg"), "cage_total": rc["trial"].get("core_rot_total_deg"),
                     "b0_fail": " | ".join(rb["fail_reasons"] or []), "cage_fail": " | ".join(rc["fail_reasons"] or [])})
        if not rb["g2_pass"]:
            b0_fail_cats |= {category(x) for x in rb["fail_reasons"] or []}
    for r in rows:
        if not r["cage_pass"]:
            for x in r["cage_fail"].split(" | "):
                if x and category(x) not in b0_fail_cats:
                    new_modes.append((r["seed"], x))
    with open(H / "paired_A.csv", "w", newline="") as f:
        if rows:
            w = csv.DictWriter(f, list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    nb_fail = sum(not r["b0_pass"] for r in rows)
    fixed = sum((not r["b0_pass"]) and r["cage_pass"] for r in rows)
    broken = sum(r["b0_pass"] and not r["cage_pass"] for r in rows)
    cond = {
        "i_cage_breaks_0_B0_passes": broken == 0,
        "ii_cage_fixes_at_least_half_of_B0_failures": fixed >= 0.5 * nb_fail,
        "iii_cage_void_rate_le_B0_plus_5pp": (void_rate["cage"] - void_rate["base"]) * 100 <= 5.0,
        "iv_no_guard_stops_or_new_failure_modes": not guard and not new_modes and not cage_harness,
    }
    verdict = "INCOMPLETE (missing jobs)" if missing else ("HOLDS" if all(cond.values()) else "DOES NOT HOLD")
    mx = {arm: [max(r[f"{'b0' if arm == 'base' else 'cage'}_core_rot"]) for r in rows] for arm in ARMS}
    Bst = {arm: [x for x in V[arm] if x["set"] == "B"] for arm in ARMS}
    frac15 = {arm: sum((x["delta0_t0_deg"] or 0) > 1.5 for x in Bst[arm]) / len(Bst[arm]) for arm in ARMS}
    frac15_valid = {arm: (sum((x["delta0_t0_deg"] or 0) > 1.5 for x in Bst[arm] if not x["void"])
                          / max(1, sum(not x["void"] for x in Bst[arm]))) for arm in ARMS}
    pred = {"b0_fail_and_d0gt15": sum((not r["b0_pass"]) and r["b0_delta0"] > 1.5 for r in rows),
            "b0_fail_and_d0le15": sum((not r["b0_pass"]) and r["b0_delta0"] <= 1.5 for r in rows),
            "b0_pass_and_d0gt15": sum(r["b0_pass"] and r["b0_delta0"] > 1.5 for r in rows),
            "b0_pass_and_d0le15": sum(r["b0_pass"] and r["b0_delta0"] <= 1.5 for r in rows)}
    out = {"verdict": verdict, "conditions": cond, "missing_jobs": missing,
           "n_starts": n_starts, "void_count": {a: sum(x["void"] for x in V[a]) for a in ARMS},
           "void_rate": void_rate, "void_rate_diff_pp": (void_rate["cage"] - void_rate["base"]) * 100,
           "void_A": {a: sum(x["void"] for x in V[a] if x["set"] == "A") for a in ARMS},
           "void_B": {a: sum(x["void"] for x in V[a] if x["set"] == "B") for a in ARMS},
           "paired_n": len(rows), "b0_pass": sum(r["b0_pass"] for r in rows), "cage_pass": sum(r["cage_pass"] for r in rows),
           "b0_failures": nb_fail, "fixed": fixed, "broken": broken, "mcnemar_exact_p": mcnemar_exact(fixed, broken),
           "guard_stop_seeds_cage": guard, "new_failure_modes_cage": new_modes, "cage_harness_or_integrity": cage_harness,
           "per_move_max_core_rot_deg": {a: q(mx[a]) for a in ARMS},
           "B_frac_delta0_gt_1p5_all": frac15, "B_frac_delta0_gt_1p5_valid": frac15_valid,
           "delta0_all_starts": {a: q([x["delta0_t0_deg"] for x in V[a]]) for a in ARMS},
           "split_all_starts": {a: q([x["split_frac"] for x in V[a]]) for a in ARMS},
           "t0_offset_norm_mm": {a: q([x["t0_offset_norm_mm"] for x in V[a]]) for a in ARMS},
           "t0_offset_axial_mm": {a: q([x["t0_offset_axial_mm"] for x in V[a]]) for a in ARMS},
           "t0_offset_norm_gt_2p5": {a: sum((x["t0_offset_norm_mm"] or 0) > 2.5 for x in V[a]) for a in ARMS},
           "delta0_predictor_on_A_paired": pred,
           "void_reason_categories": {a: sorted({category(y) for x in V[a] if x["void"]
                                                 for y in x["void_reasons"].split(" | ") if y}) for a in ARMS}}
    (H / "verdict.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
