"""D58 copy of D51's closure_settle.py (gap G-8; source experiments/D51_pr2_rca/closure_settle.py on g4-pr2-rca,
blob e8f7767, last changed 515dda3; D51's copy is not edited). Changes: SETS (pilot label, record folder, trials)
from pilot_cfg.py, output to <D58_OUT>/tables/, and the printed summary skips a hold with fewer than 2 closures (PR3 is
c1 only). The rest is D51's text:

D51 (UNSCORED; records only, no simulation): is B's aperture still settling when A2 decides?

For every B receive (phase H2_k, and its retry H2_k#2) in the six finished PR2 records and the six D10 records,
from the monitor's 200 Hz samples in `.signals.npz` (opened read-only; `apB` is computed from B's driver angle, no
noise draw):
  a2_mm          mean of the last 8 H2 samples (signals.Monitor.a2_now: the value A2 judged)
  last_mm        the last H2 sample
  slope_mm_s     least-squares slope of apB over the last 0.2 s of H2 (40 samples)
  h3_mean_mm     mean apB over the following dwell H3_k (only when A2 passed, so H3 ran), and h3_end_mm (last 8)
  settle_mm      h3_end_mm - a2_mm (negative: the aperture kept closing after the decision)
Writes tables/b_closure_settle.csv and prints a summary by hold.

Usage (WSL): python -B closure_settle.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pilot_cfg  # noqa: E402

CFG = pilot_cfg.resolve()                         # refuses (exit 2) before any record is opened
SETS = pilot_cfg.sets(CFG)                        # {label: (records, trials), "D10": (...)}, D51's order
BAND_HI = 56.18


def main():
    rows = []
    for set_name, (d, trials) in SETS.items():
        for tid in trials:
            with open(d / f"{tid}.json", "r", encoding="utf-8") as f:
                rec = json.load(f)
            with open(d / f"{tid}.signals.npz", "rb") as f:
                z = np.load(f)
                names = set(k.split("|")[0] for k in z.files)
                for ph in sorted(names, key=lambda s: (len(s), s)):
                    if not ph.startswith("H2_"):
                        continue
                    t, ap = z[ph + "|t"], z[ph + "|apB"]
                    if len(t) < 40:
                        continue
                    a2 = float(ap[-8:].mean())
                    slope = float(np.polyfit(t[-40:] - t[-40], ap[-40:], 1)[0])
                    k = ph.split("_")[1].split("#")[0]
                    h3 = f"H3_{k}" + ("#2" if ph.endswith("#2") else "")
                    h3m = h3e = None
                    if h3 + "|apB" in z.files:
                        a3 = z[h3 + "|apB"]
                        h3m, h3e = float(a3.mean()), float(a3[-8:].mean())
                    rows.append({"set": set_name, "trial": tid, "hold": rec["hold"], "phase": ph,
                                 "a2_mm": round(a2, 4), "last_mm": round(float(ap[-1]), 4),
                                 "min_last_0p2s_mm": round(float(ap[-40:].min()), 4),
                                 "slope_mm_s": round(slope, 3),
                                 "h3_mean_mm": None if h3m is None else round(h3m, 4),
                                 "h3_end_mm": None if h3e is None else round(h3e, 4),
                                 "settle_mm": None if h3e is None else round(h3e - a2, 4),
                                 "a2_over_band": a2 > BAND_HI})
    rows = [r for r in rows if r["a2_mm"] > 50]          # drop s28149's empty closures (4.37 mm, cube on the floor)
    CFG.tables.mkdir(parents=True, exist_ok=True)
    with open(CFG.tables / "b_closure_settle.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for hold in ("c1", "straddle"):
        R = [r for r in rows if r["hold"] == hold]
        if len(R) < 2:
            print(f"{hold}: n={len(R)} (summary skipped)")
            continue
        s = np.array([r["settle_mm"] for r in R if r["settle_mm"] is not None])
        sl = np.array([r["slope_mm_s"] for r in R])
        a2 = np.array([r["a2_mm"] for r in R])
        h3 = np.array([r["h3_end_mm"] for r in R if r["h3_end_mm"] is not None])
        print(f"{hold}: n={len(R)} A2 mean {a2.mean():.3f} sd {a2.std(ddof=1):.3f} max {a2.max():.3f}; "
              f"H3 end mean {h3.mean():.3f} max {h3.max():.3f}; settle (H3 end - A2) mean {s.mean():+.3f} "
              f"sd {s.std(ddof=1):.3f} min {s.min():+.3f} max {s.max():+.3f}; slope last 0.2 s mean {sl.mean():+.2f} "
              f"min {sl.min():+.2f} max {sl.max():+.2f} mm/s")
    for r in sorted(rows, key=lambda r: -r["a2_mm"])[:8]:
        print(r)


if __name__ == "__main__":
    main()
