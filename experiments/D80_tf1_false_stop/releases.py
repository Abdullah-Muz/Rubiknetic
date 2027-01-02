"""D80: strain between the arms before each release of arm A, and how long the drop check needs.

Reads records only (practice rounds 3 and 4, the five planned-fault tours); no simulation. UNSCORED.
Run from the repository root: python -B experiments/D80_tf1_false_stop/releases.py
"""
import glob
import json
import os

import numpy as np

SOURCES = {"PR3": "experiments/E9_scored_g4/pilot_r3/run/results/*/s*.json",
           "PR4": "experiments/E9_scored_g4/pilot_r4/run/results/*/s*.json",
           "D3": "experiments/E9_scored_g4/fault_smoke_d3/run/results/D3F/s*.json"}
MIN_N, WIN_S = 0.11, 0.15                                             # seq_tour.py A7D_MIN_N, A7D_WIN_S


def mean(t, f, a, b):
    m = (t >= a - 1e-9) & (t < b - 1e-9)
    return float(f[m].mean()) if m.any() else None


def releases():
    for lab, pattern in SOURCES.items():
        for path in sorted(glob.glob(pattern)):
            npz = path[:-5] + ".signals.npz"
            if not os.path.exists(npz):
                print("no signals:", path)
                continue
            with open(path, encoding="utf-8") as fh:
                log = json.load(fh).get("A7d_log", [])
            z = np.load(npz)
            for a in log:
                b = f"H4_{a['k']}"
                if not a.get("windows") or b + "|t" not in z.files:
                    continue
                t, f, ts, w = z[b + "|t"], z[b + "|f"][:, 2], a["t_sep"], a["windows"][0]
                tare = mean(t, f, w["t0"], w["t1"]) - w["mean_N"]
                pre, end = mean(t, f, ts - 0.9, ts - 0.6), mean(t, f, ts + 1.5, ts + 2.0)
                wins = [mean(t, f, ts + i * WIN_S, ts + (i + 1) * WIN_S) for i in range(10)]
                first = next((round((i + 1) * WIN_S, 2) for i, v in enumerate(wins) if v is not None and v - tare >= MIN_N), None)
                yield {"set": lab, "tour": os.path.basename(path)[:-5], "k": a["k"], "check": a["result"],
                       "strain_N": None if pre is None or end is None else round(pre - end, 2),
                       "settled_N": None if end is None else round(end - tare, 2), "first_enough_s": first}


if __name__ == "__main__":
    rows = list(releases())
    for lab in SOURCES:
        x = [r["strain_N"] for r in rows if r["set"] == lab and r["strain_N"] is not None]
        n = sum(r["set"] == lab for r in rows)
        print(f"{lab}: {n} releases, {len(x)} with strain; median {np.median(x):.2f} N, strongest {min(x):.2f} N")
    print("strongest eight:", *sorted((r for r in rows if r["strain_N"] is not None), key=lambda r: r["strain_N"])[:8], sep="\n  ")
    print("needed more than one look:", *[r for r in rows if r["first_enough_s"] != WIN_S], sep="\n  ")
