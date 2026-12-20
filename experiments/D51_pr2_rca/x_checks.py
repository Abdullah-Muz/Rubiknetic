"""D51 checks X1-X3 (UNSCORED, exploratory; committed tables only, no record read, no simulation).

Predictions and thresholds: X1_X3_PRESTATED.md (committed with this script, before it was run).

Inputs:  tables/turn_pose.csv (r0 = resA_TA_*, r1 = resA_TURN_*, core_rot_deg), tables/turns.csv (q, side,
         axisA_TA_TURN), joined on (set, trial, tag).
Outputs: results/x1_x3.json, tables/x3_large_turns.csv, tables/x_class_stats.csv (LF line endings).

Usage (WSL): python -B x_checks.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
QNAME = {1: "quarter", 2: "half", 3: "prime"}
MIN_N = 5
LARGE = 1.5


def load():
    with open(HERE / "tables" / "turns.csv", newline="") as f:
        turns = {(r["set"], r["trial"], r["tag"]): r for r in csv.DictReader(f)}
    rows = []
    with open(HERE / "tables" / "turn_pose.csv", newline="") as f:
        for p in csv.DictReader(f):
            t = turns[(p["set"], p["trial"], p["tag"])]
            q = int(t["q"])
            rows.append({
                "set": p["set"], "trial": p["trial"], "tag": p["tag"], "hold": p["hold"], "face": p["face"],
                "side": p["side"], "qtype": QNAME[q], "cls": f"{p['side']} {QNAME[q]}",
                "core": float(p["core_rot_deg"]), "drift": float(p["drift_deg"]),
                "r0": np.array([float(p[f"resA_TA_{a}"]) for a in "xyz"]),
                "r1": np.array([float(p[f"resA_TURN_{a}"]) for a in "xyz"]),
                "axis": np.array(json.loads(t["axisA_TA_TURN"]), dtype=float),
            })
    return rows


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or a.std() == 0 or b.std() == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def ols(X, y):
    X, y = np.asarray(X, float), np.asarray(y, float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ beta
    r2 = 1.0 - float(res @ res) / float(((y - y.mean()) ** 2).sum())
    return beta, r2


def slope_ratio(x0, x1):
    x0, x1 = np.asarray(x0, float), np.asarray(x1, float)
    b, _ = ols(np.column_stack([np.ones_like(x0), x0]), x1)
    return float(b[1]), float(x1.std(ddof=1) / x0.std(ddof=1))


def rnd(v, n=3):
    if v is None:
        return None
    if isinstance(v, (list, tuple)):
        return [rnd(x, n) for x in v]
    return round(float(v), n)


def main():
    rows = load()
    n = len(rows)
    core = np.array([r["core"] for r in rows])
    r0n = np.array([np.linalg.norm(r["r0"]) for r in rows])
    classes = sorted({r["cls"] for r in rows})
    out = {"n_turns": n, "class_n": {c: sum(r["cls"] == c for r in rows) for c in classes}}

    # ---------------- X1
    dummies = np.array([[1.0 if r["cls"] == c else 0.0 for c in classes] for r in rows])
    _, r2_cls = ols(dummies, core)
    b_full, r2_full = ols(np.column_stack([dummies, r0n]), core)
    _, r2_r0 = ols(np.column_stack([np.ones(n), r0n]), core)
    _, r2_z0 = ols(np.column_stack([np.ones(n), np.abs([r["r0"][2] for r in rows])]), core)
    half = [i for i, r in enumerate(rows) if r["qtype"] == "half"]
    x1 = {"r2_class": r2_cls, "r2_class_plus_r0": r2_full, "r2_r0_only": r2_r0, "r2_absz0_only": r2_z0,
          "coef_r0_deg_per_deg": float(b_full[-1]),
          "corr_core_r0_half_all_sides": corr(core[half], r0n[half]), "n_half": len(half)}
    per_q = {}
    for qn in QNAME.values():
        idx = [i for i, r in enumerate(rows) if r["qtype"] == qn]
        per_q[qn] = {"n": len(idx), "mean_core": float(core[idx].mean()), "corr_core_r0": corr(core[idx], r0n[idx])}
    x1["per_quarter_type"] = per_q
    stats_rows, x1_cls = [], {}
    for c in classes:
        idx = [i for i, r in enumerate(rows) if r["cls"] == c]
        d = {"n": len(idx), "mean_core": float(core[idx].mean()), "max_core": float(core[idx].max())}
        if len(idx) >= MIN_N:
            R0 = np.array([rows[i]["r0"] for i in idx])
            R1 = np.array([rows[i]["r1"] for i in idx])
            d["corr_core_r0"] = corr(core[idx], r0n[idx])
            for k, a in enumerate("xyz"):
                d[f"corr_core_abs{a}0"] = corr(core[idx], np.abs(R0[:, k]))
            b, _ = ols(np.column_stack([np.ones(len(idx)), r0n[idx]]), core[idx])
            d["slope_core_on_r0"] = float(b[1])
            for k, a in enumerate("xyz"):
                s, q = slope_ratio(R0[:, k], R1[:, k])
                d[f"persist_slope_{a}"], d[f"persist_sdratio_{a}"] = s, q
            d["median_r1_over_r0"] = float(np.median(np.linalg.norm(R1, axis=1) / np.linalg.norm(R0, axis=1)))
        x1_cls[c] = d
        stats_rows.append({"class": c, **{k: rnd(v) for k, v in d.items()}})
    x1["per_class"] = x1_cls
    cls_ok = {c: d["corr_core_r0"] for c, d in x1_cls.items() if "corr_core_r0" in d}
    h1_rows = [x1["coef_r0_deg_per_deg"] >= 0.3, (x1["corr_core_r0_half_all_sides"] or 0) >= 0.3,
               all(v is not None and v >= 0.3 for v in cls_ok.values())]
    yhalf = {c: v for c, v in cls_ok.items() if c in ("+y half", "-y half")}
    hmc_rows = [abs(x1["coef_r0_deg_per_deg"]) < 0.15, abs(x1["corr_core_r0_half_all_sides"] or 0) < 0.2,
                all(v is not None and abs(v) < 0.3 for v in yhalf.values())]
    x1["rows_H1"], x1["rows_Hmc"] = h1_rows, hmc_rows
    x1["outcome"] = "H1 supported" if all(h1_rows) else "Hmc supported" if all(hmc_rows) else "mixed"
    x1["classes_corr_ge_0.3"] = [c for c, v in cls_ok.items() if v is not None and v >= 0.3]
    x1["classes_corr_lt_0.3"] = [c for c, v in cls_ok.items() if v is None or v < 0.3]
    out["X1"] = x1

    # ---------------- X2
    Z0 = np.array([r["r0"][2] for r in rows])
    Z1 = np.array([r["r1"][2] for r in rows])
    s, q = slope_ratio(Z0, Z1)
    x2 = {"pooled_z": {"slope": s, "sd_ratio": q, "corr_z0_z1": corr(Z0, Z1)}}
    for k, a in enumerate("xy"):
        A0 = np.array([r["r0"][k] for r in rows])
        A1 = np.array([r["r1"][k] for r in rows])
        s2, q2 = slope_ratio(A0, A1)
        x2[f"pooled_{a}"] = {"slope": s2, "sd_ratio": q2, "corr": corr(A0, A1)}

    def shape(sl, ra):
        if sl <= 0.8 and ra < 1:
            return "partial re-seat (H1-compatible)"
        if 0.9 <= sl <= 1.1 and 0.9 <= ra <= 1.1:
            return "exact persistence"
        if abs(sl) < 0.2 and ra >= 0.8:
            return "no relation"
        return "other"

    x2["pooled_z"]["shape"] = shape(s, q)
    reseat_comp = {"+x": "y", "+y": "z", "-y": "z"}
    x2_cls = {}
    for c, d in x1_cls.items():
        if "persist_slope_x" not in d:
            continue
        a = reseat_comp[c.split()[0]]
        x2_cls[c] = {"component": a, "slope": d[f"persist_slope_{a}"], "sd_ratio": d[f"persist_sdratio_{a}"],
                     "shape": shape(d[f"persist_slope_{a}"], d[f"persist_sdratio_{a}"]),
                     "all_components": {b: [d[f"persist_slope_{b}"], d[f"persist_sdratio_{b}"]] for b in "xyz"}}
    x2["per_class_reseat_component"] = x2_cls
    x2["H1_every_class"] = all(v["shape"].startswith("partial") for v in x2_cls.values())
    out["X2"] = x2

    # ---------------- X3
    big, cat_n = [], {"H1": 0, "Hmc": 0, "neither": 0}
    for r in rows:
        if r["core"] <= LARGE:
            continue
        r0, r1, ax = r["r0"], r["r1"], r["axis"] / np.linalg.norm(r["axis"])
        back = -r0 / np.linalg.norm(r0)
        d = r1 - r0
        cos = float(ax @ back)
        cos_sa = float(d @ back / np.linalg.norm(d))
        ratio = float(np.linalg.norm(r1) / np.linalg.norm(r0))
        perp = float(r["core"] * np.sqrt(max(0.0, 1 - cos ** 2)))
        cat = ("H1" if ratio <= 0.5 and cos >= 0.8 else
               "Hmc" if 0.75 <= ratio <= 1.25 and 0.3 <= cos <= 0.7 else "neither")
        cat_n[cat] += 1
        big.append({"set": r["set"], "trial": r["trial"], "tag": r["tag"], "face": r["face"], "class": r["cls"],
                    "hold": r["hold"], "core_rot_deg": rnd(r["core"]), "r0_norm": rnd(np.linalg.norm(r0)),
                    "r1_norm": rnd(np.linalg.norm(r1)), "ratio": rnd(ratio), "cos_axis_back": rnd(cos),
                    "cos_smallangle_back": rnd(cos_sa), "along_back_deg": rnd(r["core"] * cos),
                    "perp_deg": rnd(perp), "r0": rnd(list(r0), 2), "r1": rnd(list(r1), 2),
                    "axis": rnd(list(ax), 2), "category": cat})
    x3 = {"n": len(big), "categories": cat_n,
          "outcome": ("H1 supported" if cat_n["H1"] >= 5 else "Hmc supported" if cat_n["Hmc"] >= 5 else "mixed"),
          "turns": big}
    out["X3"] = x3

    def jdefault(o):
        if isinstance(o, (np.floating, np.integer)):
            return float(o)
        if isinstance(o, np.bool_):
            return bool(o)
        raise TypeError(type(o))

    def roundall(o):
        if isinstance(o, dict):
            return {k: roundall(v) for k, v in o.items()}
        if isinstance(o, list):
            return [roundall(v) for v in o]
        if isinstance(o, float):
            return round(o, 4)
        return o

    with open(HERE / "results" / "x1_x3.json", "w", newline="\n") as f:
        json.dump(roundall(out), f, indent=1, default=jdefault)
        f.write("\n")
    for name, data in (("x3_large_turns", big), ("x_class_stats", stats_rows)):
        keys = []
        for r in data:
            keys += [k for k in r if k not in keys]
        with open(HERE / "tables" / f"{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
            w.writeheader()
            for r in data:
                w.writerow(r)

    print(json.dumps(roundall({k: v for k, v in out.items() if k != "X3"}), indent=1, default=jdefault))
    print("X3", x3["categories"], x3["outcome"])
    for b in big:
        print(b)


if __name__ == "__main__":
    main()
