"""D51 option designs (UNSCORED; offline, no simulation): the numbers quoted in OPTION_DESIGNS.md.

Inputs (read only): this folder's committed tables (tables/turns.csv, turn_pose.csv, handoff_decisions.csv,
b_closure_pose.csv, receive_pose_decomp.csv; six finished PR2 tours s28151-s28156 and the six D10 tours) and the D22
static reach map experiments/D22_face_reach/results/reach.json. No record under pilot_r2/ is opened.

Sections (all exploratory, chosen after the PR2 interim read, P-203):
  S1  per-turn margins to every numeric §5.2 limit, by hold (option B: c1 turns within 10 % of a limit)
  S1b B-receive A2 margins by hold
  S2  receive geometries in the D22 map: is the receiver's pad axis parallel or orthogonal to the holder's? (option A3)
  S3  what B's close does to the core's residual, by pad geometry (which axes a closing receiver squares; option A1/A3)
  S4  counterfactual A2 widths if B's gripper-vs-A roll mismatch were removed before the close (option A2)
  S5  pre-turn offset and in-turn re-seat by A axis (in A's pad plane vs about A's pad normal; options A1/A3)
  S6  normal-tail sketch of per-turn / per-tour exceedance by hold (options B and A; INFERENCE)

Writes results/option_numbers.json; prints a summary. Deterministic (no RNG).
Usage (WSL): python -B option_numbers.py
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAB = HERE / "tables"
REACH = HERE.parents[0] / "D22_face_reach" / "results" / "reach.json"

LIMITS = {   # criteria.py constants (§5.2) and the online FT stop; value = (column, limit, absolute?)
    "core_rot_deg": ("core_rot_deg", 2.0, False),
    "drift_deg": ("drift_deg", 1.0, False),
    "turn_error_deg": ("turn_error_deg", 2.0, True),
    "pen_cubie_mm": ("pen_cubie_mm", 0.5, False),
    "core_slip_mm": ("core_slip_mm", 1.0, False),
    "rollback_rot_deg": ("rollback_rot_deg", 1.0, False),
    "ft_tau_z_max_Nm (online FT_STOP)": ("ft_tau_z_max_Nm", 1.0, False),
}
R2_AP_MM = 58.5
A2_HI, A2_LO = 56.18, 54.68


def rd(name):
    with open(TAB / name, newline="") as f:
        return list(csv.DictReader(f))


def fl(x):
    return float(x) if x not in ("", None) else None


def mean(v):
    return sum(v) / len(v) if v else None


def sd(v):
    if len(v) < 2:
        return None
    m = mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def corr(a, b):
    ma, mb = mean(a), mean(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def ols(x, y):
    mx, my = mean(x), mean(y)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sum((a - mx) ** 2 for a in x)
    return my - b * mx, b


def pad_axis(gid):
    """'COAX-p97:n-x:y+y' -> 'y' (world axis of the gripper's pad normal, the third token)."""
    return gid.split(":")[2][-1]


def approach_axis(gid):
    return gid.split(":")[1][-1]


def r4(x):
    return None if x is None else round(x, 4)


def s1_margins(turns):
    out = {}
    for hold in ("c1", "straddle"):
        for sset in ("PR2", "D10", "both"):
            T = [t for t in turns if t["hold"] == hold and (sset == "both" or t["set"] == sset)]
            e = {"n_turns": len(T)}
            for name, (col, lim, ab) in LIMITS.items():
                v = [abs(fl(t[col])) if ab else fl(t[col]) for t in T]
                e[name] = {"limit": lim, "max": r4(max(v)), "frac_of_limit_max": r4(max(v) / lim),
                           "n_ge_90pct": sum(x >= 0.9 * lim for x in v), "n_ge_75pct": sum(x >= 0.75 * lim for x in v),
                           "n_over": sum(x > lim for x in v),
                           "turns_ge_90pct": [f"{t['set']} {t['trial']} {t['tag']} {t['face']} {t['side']}: "
                                              f"{(abs(fl(t[col])) if ab else fl(t[col])):.3f}"
                                              for t in T if (abs(fl(t[col])) if ab else fl(t[col])) >= 0.9 * lim]}
            ap = [fl(t["R2_roll_apB_max_mm"]) for t in T]
            e["R2_aperture_headroom_mm_min"] = r4(R2_AP_MM - max(ap))
            out[f"{hold}/{sset}"] = e
    return out


def s1b_a2(hd):
    rows = [r for r in hd if r["rule"] == "A2" and r["recv"] == "B" and fl(r["aperture_end_mm"]) > 50]
    out = {}
    for hold in ("c1", "straddle"):
        v = [fl(r["aperture_end_mm"]) for r in rows if r["hold"] == hold]
        m, s = mean(v), sd(v)
        out[hold] = {"n": len(v), "mean_mm": r4(m), "sd_mm": r4(s), "max_mm": r4(max(v)),
                     "min_margin_hi_mm": r4(A2_HI - max(v)), "sd_to_upper_edge": r4((A2_HI - m) / s),
                     "n_margin_hi_lt_0p15mm (10 % of the 1.5 mm band)": sum(A2_HI - x < 0.15 for x in v),
                     "n_over": sum(x > A2_HI for x in v)}
    return out


def s2_reach():
    r = json.loads(REACH.read_text())
    used_A = ["COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z", "COAX-p97:n-y:y+z", "COAX-p97:n+z:y-y"]
    out = {}
    for h in r["handoffs"]:
        if not (h["ok"] and h["scenario"] == "FIXED"):
            continue
        key = f"{h['holder']}->{h['receiver']} hold {h['hold_grasp']}"
        if h["holder"] == "A" and h["hold_grasp"] not in used_A:
            continue
        if h["holder"] == "B" and not h["hold_grasp"].startswith("COAX-c1:n+x"):
            continue
        if not (h["recv_grasp"].startswith("COAX")):
            continue
        rel = "parallel" if pad_axis(h["hold_grasp"]) == pad_axis(h["recv_grasp"]) else "orthogonal"
        out.setdefault(key, {"parallel": [], "orthogonal": []})[rel].append(h["recv_grasp"])
    return {k: {g: sorted(set(v[g])) for g in v} for k, v in sorted(out.items())}


def s3_squaring(hd, bcp):
    geo = {(r["set"], r["trial"], r["phase"]): r for r in hd if r["rule"] == "A2" and r["recv"] == "B"}
    out = {}
    for b in bcp:
        g = geo.get((b["set"], b["trial"], b["phase"]))
        if g is None:
            continue
        rel = "parallel" if pad_axis(g["A_gid"]) == pad_axis(g["B_gid"]) else "orthogonal"
        e = out.setdefault(f"{b['hold']}/{rel}", {k: [] for k in ("x1", "x2", "y1", "y2", "z1", "z2", "a2")})
        for ax in "xyz":
            e[ax + "1"].append(abs(fl(b[f"resB_H1_{ax}"])))
            e[ax + "2"].append(abs(fl(b[f"resB_H2_{ax}"])))
        e["a2"].append(fl(b["a2_mm"]))
    res = {}
    for k, e in sorted(out.items()):
        res[k] = {"n": len(e["a2"]), "a2_mean_mm": r4(mean(e["a2"])), "a2_max_mm": r4(max(e["a2"]))}
        for ax in "xyz":
            res[k][f"|res_{ax}| H1 -> H2 (mean deg)"] = [r4(mean(e[ax + "1"])), r4(mean(e[ax + "2"]))]
    res["axes"] = "B gripper axes: x third, y pad normal, z approach (closure_pose.py)"
    return res


def s4_roll(rpd):
    out = {}
    for hold in ("c1", "straddle"):
        R = [r for r in rpd if r["hold"] == hold]
        a2 = [fl(r["a2_mm"]) for r in R]
        z = [fl(r["resB_H1_z"]) for r in R]
        mz = [fl(r["misBA_H1_z"]) for r in R]
        az = [abs(x) for x in z]
        a, b = ols(az, a2)
        cf = [x - m for x, m in zip(z, mz)]                       # the cube-in-A part (small-angle split)
        pred = [w + b * (abs(c) - abs(x)) for w, x, c in zip(a2, z, cf)]
        out[hold] = {"n": len(R), "corr(a2, |resB_z|)": r4(corr(az, a2)), "fit a2 = a + b |resB_z|": [r4(a), r4(b)],
                     "corr(a2, resB_z signed)": r4(corr(z, a2)),
                     "misBA_z mean/sd deg": [r4(mean(mz)), r4(sd(mz))], "resB_z mean/sd deg": [r4(mean(z)), r4(sd(z))],
                     "cube-in-A part mean/sd deg": [r4(mean(cf)), r4(sd(cf))],
                     "observed a2 max / mean mm": [r4(max(a2)), r4(mean(a2))],
                     "counterfactual a2 max / mean mm (mis removed)": [r4(max(pred)), r4(mean(pred))],
                     "counterfactual min margin to 56.18 mm": r4(A2_HI - max(pred)),
                     "counterfactual widest 3": sorted(
                         [[r["trial"], r["phase"], r4(fl(r["a2_mm"])), r4(p)] for r, p in zip(R, pred)],
                         key=lambda x: -x[2])[:3]}
    return out


def s5_turns(tp, turns):
    meta = {(t["set"], t["trial"], t["tag"]): t for t in turns}
    rows = []
    for r in tp:
        t = meta[(r["set"], r["trial"], r["tag"])]
        pre = [fl(r[f"resA_TA_{a}"]) for a in "xyz"]
        post = [fl(r[f"resA_TURN_{a}"]) for a in "xyz"]
        dv = [b - a for a, b in zip(pre, post)]
        rows.append({"id": f"{r['set']} {r['trial']} {r['tag']} {r['face']} {r['side']} {r['hold']}",
                     "core_rot": fl(r["core_rot_deg"]), "drift": fl(r["drift_deg"]), "pre": pre, "d": dv,
                     "d_inplane": math.hypot(dv[0], dv[2]), "d_padnormal": abs(dv[1]), "d_norm": math.sqrt(sum(x * x for x in dv))})
    cr = [x["core_rot"] for x in rows]
    out = {"n": len(rows), "corr(core_rot, |d|)": r4(corr(cr, [x["d_norm"] for x in rows])),
           "axes": "A gripper axes: x third, y pad normal, z approach (= the turned face's axis, COAX); in A's pad plane: x, z"}
    hi = [x for x in rows if x["core_rot"] >= 1.5]
    out["turns_core_rot_ge_1p5"] = [{"id": x["id"], "core_rot": r4(x["core_rot"]), "drift": r4(x["drift"]),
                                     "pre_xyz": [r4(v) for v in x["pre"]], "d_xyz": [r4(v) for v in x["d"]],
                                     "dominant": "pad normal (y)" if x["d_padnormal"] > x["d_inplane"] else "pad plane (x,z)"}
                                    for x in sorted(hi, key=lambda x: -x["core_rot"])]
    # upper-bound counterfactuals: the re-seat component a fix would remove, removed entirely (floor 0.35 deg, the
    # largest tour-start core rotation with no inherited offset, PR2/D10 U' / U / U2 at t0)
    floor = 0.35
    cf_inplane = [max(floor, x["d_padnormal"]) for x in rows]
    cf_padn = [max(floor, x["d_inplane"]) for x in rows]
    out["counterfactual (upper bound) A1: pad-plane re-seat removed"] = {
        "n_ge_1p5": sum(v >= 1.5 for v in cf_inplane), "n_ge_1p8": sum(v >= 1.8 for v in cf_inplane),
        "n_over_2": sum(v > 2.0 for v in cf_inplane), "max": r4(max(cf_inplane))}
    out["counterfactual (upper bound) A3: pad-normal re-seat removed"] = {
        "n_ge_1p5": sum(v >= 1.5 for v in cf_padn), "n_ge_1p8": sum(v >= 1.8 for v in cf_padn),
        "n_over_2": sum(v > 2.0 for v in cf_padn), "max": r4(max(cf_padn))}
    out["observed"] = {"n_ge_1p5": sum(v >= 1.5 for v in cr), "n_ge_1p8": sum(v >= 1.8 for v in cr),
                       "n_over_2": sum(v > 2.0 for v in cr), "max": r4(max(cr))}
    out["by side: mean |pre| x/y/z deg"] = {}
    for side in ("+x", "+y", "-y"):
        S = [x for x, r in zip(rows, tp) if r["side"] == side]
        out["by side: mean |pre| x/y/z deg"][side] = [r4(mean([abs(x["pre"][i]) for x in S])) for i in range(3)] + [len(S)]
    return out


def s6_tails(turns, hd):
    """Normal-tail sketch (INFERENCE; the distributions are skewed and n is small): per-turn P(value > limit) by hold,
    per six-turn tour, and P(all of 10 / 30 tours free of it), each failure mode alone and independent."""
    def tail(m, s, lim):
        return 0.5 * math.erfc((lim - m) / (s * math.sqrt(2)))
    out = {}
    for hold in ("c1", "straddle"):
        for sset in ("PR2", "both"):
            T = [t for t in turns if t["hold"] == hold and (sset == "both" or t["set"] == sset)]
            e = {"n_turns": len(T)}
            for col, lim in (("core_rot_deg", 2.0), ("drift_deg", 1.0)):
                v = [fl(t[col]) for t in T]
                p = tail(mean(v), sd(v), lim)
                pt = 1 - (1 - p) ** 6
                e[col] = {"mean": r4(mean(v)), "sd": r4(sd(v)), "p_turn": r4(p), "p_tour_6_turns": r4(pt),
                          "P_10_of_10": r4((1 - pt) ** 10), "P_30_of_30": r4((1 - pt) ** 30)}
            out[f"{hold}/{sset}"] = e
    rows = [r for r in hd if r["rule"] == "A2" and r["recv"] == "B" and fl(r["aperture_end_mm"]) > 50]
    for hold in ("c1", "straddle"):
        v = [fl(r["aperture_end_mm"]) for r in rows if r["hold"] == hold]
        p = tail(mean(v), sd(v), A2_HI)
        out[f"A2_{hold}"] = {"p_closure": float(f"{p:.3g}"), "p_tour_8_B_receives": float(f"{1 - (1 - p) ** 8:.3g}")}
    return out


def main():
    turns, tp = rd("turns.csv"), rd("turn_pose.csv")
    hd, bcp, rpd = rd("handoff_decisions.csv"), rd("b_closure_pose.csv"), rd("receive_pose_decomp.csv")
    res = {"label": "FACT = computed from the committed D51 tables / D22 reach.json; counterfactuals are INFERENCE "
                    "(observational, after the PR2 interim read, P-203)",
           "S1_turn_margins": s1_margins(turns), "S1b_A2_margins": s1b_a2(hd), "S2_reach_receives": s2_reach(),
           "S3_close_squaring": s3_squaring(hd, bcp), "S4_roll_compensation": s4_roll(rpd),
           "S5_turn_reseat": s5_turns(tp, turns), "S6_normal_tails": s6_tails(turns, hd)}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "option_numbers.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
