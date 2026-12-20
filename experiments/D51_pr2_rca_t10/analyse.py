"""D51 (UNSCORED; records only, no simulation): consolidated numbers for the README.

Reads the tables written by extract_tables.py, history_scan.py, closure_settle.py, closure_pose.py and turn_pose.py
(run those first), plus the G2 scored move records (experiments/E8_scored_g2/results/G2-2, G2-3, G2-4; read only),
and writes results/summary.json. All tests are exploratory (decided after seeing the PR2 results; P-203) and are
reported as such; permutation tests use a fixed RNG seed.

Usage (WSL): python -B analyse.py
"""
from __future__ import annotations

import csv
import glob
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
T = HERE / "tables"
WT = HERE.parents[1]
RNG = np.random.default_rng(20261219)
N_PERM = 20000
CORE_ROT_MAX, DRIFT_MAX, BAND_HI = 2.0, 1.0, 56.18


def rd(name):
    with open(T / name, newline="") as f:
        return list(csv.DictReader(f))


def fl(rows, key):
    return np.array([float(r[key]) for r in rows if r[key] not in ("", "None")])


def perm_diff(a, b, n=N_PERM):
    """Two-sided permutation p for the difference of means."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    obs = a.mean() - b.mean()
    pool = np.concatenate([a, b])
    cnt = 0
    for _ in range(n):
        RNG.shuffle(pool)
        if abs(pool[:len(a)].mean() - pool[len(a):].mean()) >= abs(obs) - 1e-12:
            cnt += 1
    return float(obs), (cnt + 1) / (n + 1)


def strat_perm(rows, key, strata_key, n=N_PERM):
    """Permutation test of straddle-minus-c1 mean of `key`, labels shuffled within strata (e.g. side and quarter)."""
    groups = {}
    for r in rows:
        groups.setdefault(strata_key(r), []).append((float(r[key]), r["hold"] == "straddle"))
    vals = [np.array([v for v, _ in g]) for g in groups.values()]
    labs = [np.array([s for _, s in g]) for g in groups.values()]

    def stat(ls):
        v = np.concatenate(vals)
        lab = np.concatenate(ls)
        return v[lab].mean() - v[~lab].mean()
    obs = stat(labs)
    cnt = 0
    for _ in range(n):
        ls = [RNG.permutation(x) for x in labs]
        if abs(stat(ls)) >= abs(obs) - 1e-12:
            cnt += 1
    return float(obs), (cnt + 1) / (n + 1)


def clopper_pearson(k, n, alpha=0.05):
    from math import comb

    def cdf(x, p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, x + 1))

    def solve(f, lo=0.0, hi=1.0):
        for _ in range(200):
            mid = (lo + hi) / 2
            if f(mid):
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else solve(lambda p: 1 - cdf(k - 1, p) >= alpha / 2)
    hi = 1.0 if k == n else solve(lambda p: cdf(k, p) <= alpha / 2)
    return lo, hi


def dist(v, lim=None):
    v = np.asarray(v, float)
    out = {"n": int(len(v)), "mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else None,
           "p95": float(np.percentile(v, 95)), "max": float(v.max())}
    if lim:
        out.update({"n_over_limit": int((v > lim).sum()), "n_over_90pct": int((v > 0.9 * lim).sum()),
                    "n_over_75pct": int((v > 0.75 * lim).sum())})
    return out


def main():
    S = {"label": "FACT = computed from records; tests exploratory (post hoc, after the PR2 interim read, P-203)"}
    turns = rd("turns.csv")
    hist_t = [r for r in rd("history_turns.csv") if "turn_dev1" not in r["src"] and not r["fault"]
              and "pilot_d10" not in r["src"]]
    # G2 scored moves (all at +x, G2's A posture)
    g2 = []
    for g in ("G2-2", "G2-3", "G2-4"):
        for f in sorted(glob.glob(str(WT / "experiments/E8_scored_g2/results" / g / "*.json"))):
            with open(f) as fh:
                rec = json.load(fh)
            g2 += [(m["core_rot_deg"], m["nontarget_drift_deg"]) for m in rec.get("per_move", [])]
    g2 = np.array(g2)
    S["margins"] = {
        "PR2_core_rot": dist(fl([r for r in turns if r["set"] == "PR2"], "core_rot_deg"), CORE_ROT_MAX),
        "PR2_drift": dist(fl([r for r in turns if r["set"] == "PR2"], "drift_deg"), DRIFT_MAX),
        "D10_core_rot": dist(fl([r for r in turns if r["set"] == "D10"], "core_rot_deg"), CORE_ROT_MAX),
        "D10_drift": dist(fl([r for r in turns if r["set"] == "D10"], "drift_deg"), DRIFT_MAX),
        "dev_history_core_rot": dist(fl(hist_t, "core_rot_deg"), CORE_ROT_MAX),
        "dev_history_drift": dist(fl(hist_t, "drift_deg"), DRIFT_MAX),
        "G2_scored_core_rot": dist(g2[:, 0], CORE_ROT_MAX),
        "G2_scored_drift": dist(g2[:, 1], DRIFT_MAX),
        "dev_history_sources": sorted(set(r["src"].split("/")[2] for r in hist_t)),
    }
    # hold comparison, per turn (PR2 + D10)
    st = [r for r in turns if r["hold"] == "straddle"]
    c1 = [r for r in turns if r["hold"] == "c1"]
    hc = {}
    for key in ("core_rot_deg", "drift_deg"):
        d, p = perm_diff(fl(st, key), fl(c1, key))
        ds, ps = strat_perm(turns, key, lambda r: (r["side"], r["q"]))
        hc[key] = {"straddle": dist(fl(st, key)), "c1": dist(fl(c1, key)), "diff_mean": d, "perm_p": p,
                   "diff_mean_stratified_side_q": ds, "perm_p_stratified": ps}
    hist_st = [r for r in hist_t if r["hold"] == "straddle"]
    hist_c1 = [r for r in hist_t if r["hold"] == "c1"]
    for key in ("core_rot_deg", "drift_deg"):
        d, p = perm_diff(fl(hist_st, key), fl(hist_c1, key))
        hc["dev_history_" + key] = {"straddle": dist(fl(hist_st, key)), "c1": dist(fl(hist_c1, key)),
                                    "diff_mean": d, "perm_p": p}
    S["hold_turns"] = hc
    # B closures (A2), PR2 + D10, held closures only
    cl = [r for r in rd("b_closure_settle.csv")]
    a_st, a_c1 = fl([r for r in cl if r["hold"] == "straddle"], "a2_mm"), fl([r for r in cl if r["hold"] == "c1"],
                                                                              "a2_mm")
    d, p = perm_diff(a_st, a_c1)
    S["hold_closures"] = {"straddle": dist(a_st), "c1": dist(a_c1), "diff_mean_mm": d, "perm_p": p,
                          "settle_after_A2_straddle": dist(fl([r for r in cl if r["hold"] == "straddle"],
                                                              "settle_mm")),
                          "settle_after_A2_c1": dist(fl([r for r in cl if r["hold"] == "c1"], "settle_mm")),
                          "band_hi": BAND_HI}
    # normal-model exceedance per straddle closure (first attempts only), and per tour
    first = [r for r in cl if r["hold"] == "straddle" and not r["phase"].endswith("#2")]
    v = fl(first, "a2_mm")
    z = (BAND_HI - v.mean()) / v.std(ddof=1)
    p1 = 0.5 * math.erfc(z / math.sqrt(2))
    S["straddle_A2_exceedance"] = {"n_first_closures": int(len(v)), "mean": float(v.mean()),
                                   "sd": float(v.std(ddof=1)), "z_to_band_hi": float(z),
                                   "p_per_closure_normal": p1,
                                   "observed_over_band": int((v > BAND_HI).sum()),
                                   "p_tour_any_over_10_closures": 1 - (1 - p1) ** 10,
                                   "note": "INFERENCE: normal tail of n=35 values; the retry repeats the cube state "
                                           "(56.255 -> 56.222 mm), so a first failure is likely to be a SAFE_STOP"}
    hb = rd("history_b_closure.csv")
    hb = [r for r in hb if not r["fault"] and 50 < float(r["aperture_end_mm"]) < 60 and "pilot_d10" not in r["src"]]
    S["dev_history_closures"] = {h: dist(fl([r for r in hb if r["hold"] == h], "aperture_end_mm"))
                                 for h in ("c1", "straddle")}
    S["dev_history_closures"]["straddle_over_56"] = sorted(
        [(r["src"], r["seed"], round(float(r["aperture_end_mm"]), 3)) for r in hb
         if r["hold"] == "straddle" and float(r["aperture_end_mm"]) > 56.0])
    S["dev_history_closures"]["c1_over_56"] = sorted(
        [(r["src"], r["seed"], round(float(r["aperture_end_mm"]), 3)) for r in hb
         if r["hold"] == "c1" and float(r["aperture_end_mm"]) > 56.0])
    # closure aperture vs pre-close misalignment about B's approach axis
    cp = rd("b_closure_pose.csv")
    rp = rd("receive_pose_decomp.csv")
    reg = {}
    for h in ("c1", "straddle"):
        R = [r for r in cp if r["hold"] == h]
        a, zz = fl(R, "a2_mm"), fl(R, "resB_H1_z")
        k, c = np.polyfit(zz, a, 1)
        Q = [r for r in rp if r["hold"] == h]
        reg[h] = {"n": len(R), "corr": float(np.corrcoef(a, zz)[0, 1]), "slope_mm_per_deg": float(k),
                  "intercept_mm": float(c),
                  "misBA_z": dist(fl(Q, "misBA_H1_z")), "cubeInA_z": dist(fl(Q, "resA_H1_z"))}
    S["closure_vs_misalignment"] = reg
    # turn: pre-turn offset vs core motion
    tp = rd("turn_pose.csv")
    z0, z1 = fl(tp, "resA_TA_z"), fl(tp, "resA_TURN_z")
    y0, y1 = fl(tp, "resA_TA_y"), fl(tp, "resA_TURN_y")
    dr = fl(tp, "drift_deg")
    px = [i for i, r in enumerate(tp) if r["side"] == "+x"]
    S["turn_reseat"] = {"corr_z0_dz_all": float(np.corrcoef(z0, z1 - z0)[0, 1]),
                        "corr_absdz_drift_all": float(np.corrcoef(np.abs(z1 - z0), dr)[0, 1]),
                        "corr_y0_dy_plus_x": float(np.corrcoef(y0[px], (y1 - y0)[px])[0, 1]),
                        "n_all": len(tp), "n_plus_x": len(px)}
    # tour level
    from math import comb
    S["tours"] = {"PR2_pass": {"c1": "3/3", "straddle": "1/3"},
                  "fisher_one_sided_p": comb(3, 3) * comb(3, 1) / comb(6, 4),
                  "PR2_pass_rate_CI95": clopper_pearson(4, 6),
                  "p_needed_for_80pct_chance_of_10_of_10": 0.8 ** 0.1}
    (HERE / "results").mkdir(exist_ok=True)
    with open(HERE / "results" / "summary.json", "w") as f:
        json.dump(S, f, indent=1, default=float)
    print(json.dumps(S, indent=1, default=float))


if __name__ == "__main__":
    main()
