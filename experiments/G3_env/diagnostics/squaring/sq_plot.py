"""Plots (UNSCORED): (1) start-sequence yaw/pad loads for B0 vs the cage start on one seed; (2) per-seed delta0 and
move-1 core rotation, B0 vs candidates (summary_m1.csv). Run with any Python that has matplotlib (drake venv)."""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

H = Path(__file__).resolve().parent
(H / "plots").mkdir(exist_ok=True)

# (1) start traces
tags = sys.argv[1:] or ["t0_base_50033", "t0_cage30_50033"]
fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
for t in tags:
    T = np.load(H / "runs" / f"{t}_start.npy")
    ax[0].plot(T[:, 0], T[:, 2], label=t)
    ax[1].plot(T[:, 0], T[:, 4], label=f"{t} E-row")
    ax[1].plot(T[:, 0], T[:, 5], "--", label=f"{t} D-row")
    if T.shape[1] >= 12:
        ax[2].plot(T[:, 0], T[:, 9], label=f"{t} x (axial)")
        ax[2].plot(T[:, 0], T[:, 10], "--", label=f"{t} y (lateral)")
ax[0].set_ylabel("core yaw about vertical (deg)\nsince the first step")
ax[1].set_ylabel("arm A pad normal force\nby row, both pads (N)")
ax[2].set_ylabel("core - nominal (mm)")
ax[2].set_xlabel("sim time in the start sequence (s)")
for a in ax:
    a.legend(fontsize=7)
fig.tight_layout()
fig.savefig(H / "plots" / "start_trace_50033.png", dpi=90)

# (2) per-seed bars
f = H / "summary_m1.csv"
if f.exists():
    R = list(csv.DictReader(open(f)))
    cands = sorted({r["cand"] for r in R})
    seeds = sorted({int(r["seed"]) for r in R})
    fig, ax = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    w = 0.8 / (len(cands) + 1)
    x = np.arange(len(seeds))
    b0d = {int(r["seed"]): float(r["b0_delta0"]) for r in R}
    b0r = {int(r["seed"]): float(r["b0_core_rot"].strip("[]")) for r in R}
    ax[0].bar(x, [b0d[s] for s in seeds], w, label="B0", color="0.6")
    ax[1].bar(x, [b0r[s] for s in seeds], w, label="B0", color="0.6")
    for k, c in enumerate(cands):
        d = {int(r["seed"]): r for r in R if r["cand"] == c}
        ax[0].bar(x + (k + 1) * w, [float(d[s]["delta0"]) if s in d else np.nan for s in seeds], w, label=c)
        ax[1].bar(x + (k + 1) * w, [float(d[s]["core_rot"].strip("[]")) if s in d else np.nan for s in seeds], w,
                  label=c)
    ax[1].axhline(2.0, color="r", lw=0.7)
    ax[0].set_ylabel("delta0 at t0 (deg)")
    ax[1].set_ylabel("move-1 core rotation (deg)")
    b0p = {int(r["seed"]): r["b0_pass_full"] == "True" for r in R}
    ax[1].set_xticks(x + w * len(cands) / 2, [f"{s}\n{'B0 pass' if b0p[s] else 'B0 FAIL'}" for s in seeds], fontsize=7)
    ax[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(H / "plots" / "m1_screen.png", dpi=90)
