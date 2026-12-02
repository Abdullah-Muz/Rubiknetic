"""B1c stress map (UNSCORED; P-164): per-cell table and the mechanical region selection of FROZEN.md §4.
Reads runs/<cell>_<arm>_<seed>.json; writes cells.csv, episodes.csv, map.json; prints map.json.
Usage: python stress_analyze.py [--extra CELL ...]   (--extra: bisection cells allowed by FROZEN.md §4 rule 3)"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

H = Path(__file__).resolve().parent
SEEDS = list(range(50700, 50712))
ARMS = ("base", "b1c")
MAP_CELLS = ("dist10", "dist20", "dist40", "dist80", "dist160", "mis7", "mis8")
AXIS = {"dist": ("dist10", "dist20", "dist40", "dist80", "dist160"), "mis": ("mis7", "mis8")}
BAND, MIN_FAIL, MIN_VALID, MAX_VOID = (0.10, 0.50), 2, 8, 0.25


def load(cell, arm, s):
    f = H / "runs" / f"{cell}_{arm}_{s}.json"
    return json.loads(f.read_text()) if f.exists() else None


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, c - h), min(1.0, c + h))


def level(cell):
    return float(cell[4:]) if cell.startswith("dist") else float(cell[3:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extra", nargs="*", default=[])
    a = ap.parse_args()
    cells = list(MAP_CELLS) + list(a.extra)
    missing, eps, table = [], [], {}
    for c in cells:
        for arm in ARMS:
            rs = []
            for s in SEEDS:
                r = load(c, arm, s)
                if r is None:
                    missing.append(f"{c}_{arm}_{s}")
                    continue
                rs.append(r)
                pm = r.get("per_move") or []
                eps.append({"cell": c, "arm": arm, "seed": s, "void": r["void"],
                            "void_reasons": " | ".join((r.get("t0") or {}).get("void_reasons") or [])
                            + (" | harness: " + r["harness_error"].splitlines()[0] if r.get("harness_error") else ""),
                            "pass": r.get("g2_pass"), "reachable_failure": r.get("reachable_failure"),
                            "max_core_rot_deg": max((p["core_rot_deg"] for p in pm), default=None),
                            "max_core_slip_mm": max((p.get("core_slip_mm", 0.0) for p in pm), default=None),
                            "guard_stops": len(r.get("guard_stops") or []),
                            "peak_force_N": (r.get("disturbance") or {}).get("peak_force_N"),
                            "fail_reasons": " | ".join(r.get("fail_reasons") or [])})
            valid = [r for r in rs if not r["void"]]
            nv = len(valid)
            fail = sum(not r.get("g2_pass") for r in valid)
            reach = sum(bool(r.get("reachable_failure")) for r in valid)
            table[(c, arm)] = {"cell": c, "arm": arm, "n_run": len(rs), "n_void": len(rs) - nv, "n_valid": nv,
                               "void_rate": (len(rs) - nv) / len(rs) if rs else None, "pass": nv - fail,
                               "fail": fail, "reachable_fail": reach, "other_fail": fail - reach,
                               "fail_rate": fail / nv if nv else None, "reach_rate": reach / nv if nv else None,
                               "reach_wilson95": wilson(reach, nv),
                               "reachable_with_move_slip_gt_3mm": sum(bool(r.get("reachable_failure")) and max(
                                   (p.get("core_slip_mm", 0.0) for p in r.get("per_move") or []), default=0.0) > 3.0
                                   for r in valid)}
    with open(H / "cells.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(next(iter(table.values())).keys()))
        w.writeheader()
        w.writerows(table.values())
    with open(H / "episodes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(eps[0].keys()))
        w.writeheader()
        w.writerows(eps)
    # FROZEN.md §4: rules 1-2 (qualify, choose), rule 3 (bisection), rule 4 (none -> neutral)
    qual = []
    for c in cells:
        t = table[(c, "b1c")]
        ok = (t["n_valid"] >= MIN_VALID and t["reachable_fail"] >= MIN_FAIL and t["void_rate"] is not None
              and t["void_rate"] <= MAX_VOID and BAND[0] <= t["reach_rate"] <= BAND[1])
        t["qualifies"] = ok
        if ok:
            qual.append(c)
    order = sorted(qual, key=lambda c: (abs(table[(c, "b1c")]["reach_rate"] - 0.30), c.startswith("mis"), level(c)))
    bisect = []
    for ax, cs in AXIS.items():
        cs = [c for c in cs] + [c for c in a.extra if c.startswith(ax)]
        cs = sorted(cs, key=level)
        rr = [(c, table[(c, "b1c")]["reach_rate"]) for c in cs]
        for (c1, r1), (c2, r2) in zip(rr, rr[1:]):
            if r1 is not None and r2 is not None and r1 < BAND[0] and r2 > BAND[1]:
                bisect.append((c1, c2))
        if ax == "mis" and rr and rr[0][1] is not None and rr[0][1] > BAND[1]:
            bisect.append(("mis6 (P-148 upper edge)", rr[0][0]))
    if missing:
        verdict = "INCOMPLETE (missing jobs)"
    elif order:
        verdict = f"REGION SELECTED: {order[0]}"
    elif bisect and not a.extra:
        verdict = "NO CELL QUALIFIES; BISECTION ALLOWED (rule 3) between " + "; ".join(f"{x} and {y}" for x, y in bisect)
    else:
        verdict = "NO REGION: G3 is reported as a neutral comparison (rule 4)"
    out = {"verdict": verdict, "missing_jobs": missing, "qualifying_cells_in_order": order, "bisection_pairs": bisect,
           "cells": {f"{c}|{arm}": table[(c, arm)] for c in cells for arm in ARMS}}
    (H / "map.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
