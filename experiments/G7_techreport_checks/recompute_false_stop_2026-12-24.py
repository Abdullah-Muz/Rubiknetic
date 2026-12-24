"""Second, separately written calculation of the chance that the release check (A7d with rule C2c, P-198) stops a clean tour.

Checks experiments/D58_pr3_rca/RELEASE_CHECK_RISK_2026-12-24.md (branch g4-pr3-independent-look, 1e0ed04a); shares no code
with it. Recorded one-layer (c1) tours of PR2 and PR3 only; no simulation; needs numpy.
ASSUMPTIONS as there: the motion stays as recorded; the sensor noise is drawn anew: 0.1 N per 200 Hz sample, one tare error
(mean of 60 samples) for a whole tour. The noise-free force is column 16 of the trace.

Usage: python3 -B recompute_false_stop_2026-12-24.py PR3_REPO > recompute_false_stop_out_2026-12-24.json
"""
import json
import os
import sys
from math import erf, sqrt

import numpy as np

ROOT = os.path.join(os.path.abspath(sys.argv[1]), "experiments", "E9_scored_g4")
SD, LOAD, SLOPE, WIN, NWIN = 0.1, 0.11, 2.5, 30, 4
cdf = np.vectorize(lambda x: 0.5 * (1 + erf(x / sqrt(2))))
s0 = SD / sqrt(60)
tare_err = np.linspace(-4, 4, 81) * s0
weight = np.exp(-tare_err ** 2 / (2 * s0 ** 2))
weight /= weight.sum()


def release(y, x):
    """Chance of a stop for each tare error; y noise-free tared load, x time, from the first sample of the first window."""
    alive, stop = np.ones_like(tare_err), np.zeros_like(tare_err)
    for w in range(NWIN):
        a, b = WIN * w + (w > 0), WIN * (w + 1)
        yy, xx = y[a:b], x[a:b] - x[a:b].mean()
        m, sm = yy.mean() - tare_err, SD / sqrt(len(yy))
        slope, ss = (xx * yy).sum() / (xx * xx).sum(), SD / sqrt((xx * xx).sum())
        ok, rev = 1 - cdf((LOAD - m) / sm), cdf((-LOAD - m) / sm)
        rising = 1 - 0.5 * (1 + erf((SLOPE - slope) / ss / sqrt(2)))
        again = rev + (1 - ok - rev) * rising
        flat = 1 - ok - again
        stop += alive * (flat + (again if w == NWIN - 1 else 0))
        alive = alive * again
    return stop


tours, worst, low_free, low_rec, nrel, still, windows = {}, [], 0, 0, 0, 0, []
for label, folder, seeds in (("PR2", "pilot_r2", range(28151, 28161)), ("PR3", "pilot_r3", range(28163, 28173))):
    for seed in seeds:
        p = os.path.join(ROOT, folder, "run", "results", label, f"s{seed}")
        rec = json.load(open(p + ".json"))
        if rec["hold"] != "c1":
            continue
        tr, sig = np.load(p + ".trace.npz")["tr"], np.load(p + ".signals.npz")
        at = lambda t: tr[np.searchsorted(tr[:, 0], t - 1e-6)]
        tare = at(sig["H0|t"][-60:])[:, 16].mean()
        keep = np.ones_like(tare_err)
        for log in rec["A7d_log"]:
            t = sig[f"H4_{log['k']}|t"]
            i = int(np.argmin(np.abs(t - log["t_sep"])))
            row = at(t[i:])
            y = row[:, 16] - tare
            ps = release(y, t[i:])
            keep *= 1 - ps
            if label == "PR3":
                nrel += 1
                low_free += bool(y[:WIN].mean() < 0.216)
                low_rec += bool(log["windows"][0]["mean_N"] < 0.216)
                windows.append((f"s{seed}", log["k"], log["windows"][0]["mean_N"], len(log["windows"])))
                worst.append((float((ps * weight).sum()), f"s{seed}", log["k"], float(y[:WIN].mean())))
        tours[f"{label}/s{seed}"] = float(1 - (keep * weight).sum())
q = np.array(list(tours.values()))
q3 = np.array([v for k, v in tours.items() if k.startswith("PR3")])
boot = q[np.random.default_rng(5).integers(0, len(q), (100000, len(q)))].mean(1)
lo, hi = (max(0.0, float(v)) for v in np.quantile(boot, [0.025, 0.975]))
least = lambda p, n: 1 - (1 - p) ** n
upto1 = lambda p, n: (1 - p) ** n + n * p * (1 - p) ** (n - 1)
m = float(q.mean())
worst.sort(reverse=True)
json.dump({
    "tours": len(q), "releases_PR3": nrel, "chance_per_tour": tours, "mean_per_tour": m, "bootstrap_95": [lo, hi],
    "at_least_one_in_20": [least(m, 20), least(lo, 20), least(hi, 20)], "at_least_one_in_30": least(m, 30),
    "at_least_one_in_PR3_ten_again": float(1 - np.prod(1 - q3)), "at_most_one_in_20": [upto1(m, 20), upto1(hi, 20)],
    "without_s28166_20": least(float((q.sum() - tours["PR3/s28166"]) / len(q)), 20),
    "bootstrap_samples_without_s28166": (1 - 1 / len(q)) ** len(q),
    "PR3_first_windows_below_0.216N": {"noise_free": low_free, "as_recorded": low_rec},
    "PR3_releases_checked_again": sum(w[3] > 1 for w in windows),
    "PR3_worst": [{"p": a, "tour": b, "k": c, "noise_free_load_N": d} for a, b, c, d in worst[:4]]}, sys.stdout, indent=1)
print()
