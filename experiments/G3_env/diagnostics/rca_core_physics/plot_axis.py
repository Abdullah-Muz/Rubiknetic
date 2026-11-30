"""Scatter: B0 move-1 core rotation vs the kinematic prediction 2 sin(theta/2) * delta_t0 (t0_axis_vs_b0.csv)."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
H = Path(__file__).resolve().parent
R = list(csv.DictReader(open(H / "t0_axis_vs_b0.csv")))
x = np.array([float(r["rigid_prediction_deg"]) for r in R]); y = np.array([float(r["b0_core_rot_move1_deg"]) for r in R])
ok = np.array([r["b0_pass"] == "True" for r in R]); u2 = np.array([r["move1"] == "U2" for r in R])
fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
for sel, mk, lab in ((ok & ~u2, "o", "pass, U/U'"), (ok & u2, "s", "pass, U2"), (~ok & ~u2, "x", "fail, U/U'"), (~ok & u2, "D", "fail, U2")):
    ax[0].scatter(x[sel], y[sel], marker=mk, label=lab)
k = np.sum(x * y) / np.sum(x * x)
xx = np.linspace(0, x.max() * 1.05, 10)
ax[0].plot(xx, k * xx, "k--", lw=0.8, label=f"y = {k:.2f} x")
ax[0].axhline(2.0, color="r", lw=0.6)
ax[0].set_xlabel("rigid-limit prediction 2 sin(theta/2) * delta_t0 (deg)"); ax[0].set_ylabel("B0 move-1 core rotation (deg)")
ax[0].legend(fontsize=8); ax[0].set_title("33 pilot seeds 50000-50039 (scored B0 starts)", fontsize=9)
d = np.array([float(r["axis_err_vs_B_nominal_deg"]) for r in R]); s = np.array([float(r["settle_rot_deg"]) for r in R])
ax[1].scatter(s[ok], d[ok], label="pass"); ax[1].scatter(s[~ok], d[~ok], marker="x", label="fail")
ax[1].set_xlabel("cube rotation while settling on the stand (deg, start sequence)"); ax[1].set_ylabel("delta_t0: cube U axis vs arm B roll axis (deg)")
ax[1].legend(fontsize=8)
fig.tight_layout(); (H / "plots").mkdir(exist_ok=True); fig.savefig(H / "plots" / "axis_error_vs_core_rotation.png", dpi=90)
