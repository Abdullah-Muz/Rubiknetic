"""Plots for rca_run.py logs (UNSCORED diagnostic). Usage: python rca_plot.py TAG [TAG ...] -> plots/<tag>.png"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
PH = ("idle", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "post")
# HOME_POSITIONS order of rubiknetic.cube_logic.geometric (for logs written before t0_info was recorded)
HOME = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]
SHADE = {"P3": "#e8f0ff", "P4": "#dde8ff", "P5": "#ffe9cc", "P6": "#ffdede", "P7": "#e6f5e6", "P8": "#eeeeee"}


def main():
    (HERE / "plots").mkdir(exist_ok=True)
    for tag in sys.argv[1:]:
        z = dict(np.load(HERE / "runs" / f"{tag}.npz"))
        meta = json.loads((HERE / "runs" / f"{tag}.json").read_text())
        home = np.array(meta["t0_info"]["home"]) if meta.get("t0_info") else np.array(HOME)
        t = z["t"]
        fig, ax = plt.subplots(4, 1, figsize=(12, 12), sharex=True)
        for a in ax:
            ph = z["phase"]
            s = 0
            for i in range(1, len(ph) + 1):
                if i == len(ph) or ph[i] != ph[s]:
                    p = PH[ph[s]] if ph[s] >= 0 else "?"
                    if p in SHADE:
                        a.axvspan(t[s], t[i - 1], color=SHADE[p], lw=0)
                    s = i
        c = z["core_rv"]
        ax[0].plot(t, c[:, 2], label="core about U (z)")
        ax[0].plot(t, c[:, 0], label="core about x")
        ax[0].plot(t, c[:, 1], label="core about y")
        ax[0].plot(t, np.linalg.norm(c, axis=1), "k--", lw=0.8, label="|core rot| since t0")
        Dl = home[:, 2] == -1
        ax[0].plot(t, z["cub_rv"][:, Dl, 2].mean(axis=1), ":", label="D-layer cubies about z (mean)")
        ax[0].set_ylabel("deg rel. arm A, since t0")
        ax[0].legend(fontsize=7, ncol=3)
        ax[0].set_title(f"{tag}: {meta['moves_run']}  pass={meta['pass']}  cf={meta.get('counterfactual')}  "
                        f"per-move core_rot={[round(p['core_rot_deg'], 2) for p in meta['per_move']]}", fontsize=9)
        ax[1].plot(t, z["uq"], label="U-centre hinge angle (U layer vs core), deg")
        ax[1].plot(t, z["j7"] - z["j7"][0], label="J7(B) - J7(t0), deg")
        ax[1].legend(fontsize=7)
        src = meta["sources_H"]
        tz = z["tauH"][:, :, 2]
        for k, s in enumerate(src):
            if s in ("padB", "other", "jU_tot"):
                continue
            ax[2].plot(t, tz[:, k] * 1e3, label=s, lw=0.8)
        ax[2].plot(t, tz[:, [2, 3, 4, 5, 6]].sum(axis=1) * 1e3, "k", lw=1.2, label="U->H coupling total")
        ax[2].set_ylabel("torque on H about U axis, mN.m")
        ax[2].legend(fontsize=7, ncol=4)
        ax[3].plot(t, z["FnA"], label="arm A pad normal force sum (N)")
        ax[3].plot(t, z["FnB"], label="arm B pad normal force sum (N)")
        ax[3].plot(t, z["tauU_padB"][:, 2] * 1e3 / 10, label="arm B tool torque on U about z / 10 (mN.m)")
        ax[3].legend(fontsize=7)
        ax[3].set_xlabel("sim time (s); shading: P3 close, P4 hold, P5 roll, P6 hold, P7 open, P8 roll-back")
        fig.tight_layout()
        fig.savefig(HERE / "plots" / f"{tag}.png", dpi=90)
        plt.close(fig)


if __name__ == "__main__":
    main()
