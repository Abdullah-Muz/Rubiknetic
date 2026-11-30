"""Analysis of rca_run.py logs (UNSCORED diagnostic). Reads runs/<tag>.npz + .json; writes per-phase tables (CSV),
a torque-balance check and plots. Usage: python rca_analyze.py TAG [TAG ...]   (any Python with numpy/matplotlib)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
PH = ("idle", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "post")
PH_NAME = {"P2": "settle", "P3": "B closes", "P4": "hold pre-roll", "P5": "roll", "P6": "hold post-roll",
           "P7": "B opens", "P8": "roll-back", "post": "post", "idle": "idle"}
SRC = ("padA", "padB", "cU_n", "cU_t", "mag", "jU_f", "jU_d", "jU_tot", "grav", "other")


def load(tag):
    z = dict(np.load(RUNS / f"{tag}.npz"))
    meta = json.loads((RUNS / f"{tag}.json").read_text())
    return z, meta


def home_arr(meta):
    return np.array(meta["t0_info"]["home"]) if meta.get("t0_info") else None


def segments(z):
    """(move, phase, i0, i1) runs of constant (move, phase)."""
    mv, ph = z["move"], z["phase"]
    out, s = [], 0
    for i in range(1, len(mv) + 1):
        if i == len(mv) or mv[i] != mv[s] or ph[i] != ph[s]:
            out.append((int(mv[s]), PH[ph[s]] if ph[s] >= 0 else "?", s, i - 1))
            s = i
    return out


def phase_table(tag, z, meta, home):
    seg = segments(z)
    core = z["core_rv"]
    cub = z["cub_rv"]
    if home is None:
        from rubiknetic.cube_logic.geometric import HOME_POSITIONS
        home = np.array(HOME_POSITIONS)
    Dl = home[:, 2] == -1
    El = home[:, 2] == 0
    tz = z["tauH"][:, :, 2]                      # (n, src) torque about the core z (U) axis on H
    rows = []
    for (mv, ph, i0, i1) in seg:
        a = max(i0 - 1, 0)
        dcore = core[i1] - core[a]
        dD = (cub[i1, Dl] - cub[a, Dl]).mean(axis=0)
        dE = (cub[i1, El] - cub[a, El]).mean(axis=0)
        r = {"tag": tag, "move": mv, "phase": ph, "t0": round(float(z["t"][a]), 3), "t1": round(float(z["t"][i1]), 3),
             "dcore_x": dcore[0], "dcore_y": dcore[1], "dcore_z": dcore[2], "dD_z": dD[2], "dE_z": dE[2],
             "dD_x": dD[0], "dD_y": dD[1],
             "FnA_mean": float(z["FnA"][i0:i1 + 1].mean()), "FnB_mean": float(z["FnB"][i0:i1 + 1].mean()),
             "uq_change": float(z["uq"][i1] - z["uq"][a])}
        for k, s in enumerate(SRC):
            r[f"tz_{s}_mean"] = float(tz[i0:i1 + 1, k].mean())
        r["tz_couple_mean"] = float(tz[i0:i1 + 1, [2, 3, 4, 5, 6]].sum(axis=1).mean())
        rows.append(r)
    return rows


def fmt(v):
    return f"{v:.4g}" if isinstance(v, float) else v


def main():
    tags = sys.argv[1:]
    allrows = []
    for tag in tags:
        z, meta = load(tag)
        home = home_arr(meta)
        rows = phase_table(tag, z, meta, home)
        allrows += rows
        print(f"\n=== {tag}: moves {meta['moves_run']} pass {meta['pass']} cf {meta.get('counterfactual')} "
              f"const {meta.get('const_residual')}")
        print("G2 per-move core_rot_deg:", [round(p["core_rot_deg"], 3) for p in meta["per_move"]])
        print(f"{'mv':>2} {'phase':>5} {'t0':>7} {'t1':>7} | {'dcore x':>8} {'y':>7} {'z':>7} | {'dD z':>7} {'dE z':>7}"
              f" | {'uq':>7} | tz: {'padA':>7} {'cU_n':>7} {'cU_t':>7} {'mag':>7} {'jU_f':>7} {'jU_d':>7} {'grav':>7}"
              f" {'FnA':>6}")
        for r in rows:
            if r["phase"] in ("idle",) and r["move"] < 0:
                continue
            print(f"{r['move']:>2} {r['phase']:>5} {r['t0']:>7.3f} {r['t1']:>7.3f} | {r['dcore_x']:>8.3f} {r['dcore_y']:>7.3f}"
                  f" {r['dcore_z']:>7.3f} | {r['dD_z']:>7.3f} {r['dE_z']:>7.3f} | {r['uq_change']:>7.2f} | "
                  f"    {r['tz_padA_mean']:>7.4f} {r['tz_cU_n_mean']:>7.4f} {r['tz_cU_t_mean']:>7.4f} "
                  f"{r['tz_mag_mean']:>7.4f} {r['tz_jU_f_mean']:>7.4f} {r['tz_jU_d_mean']:>7.4f} {r['tz_grav_mean']:>7.4f}"
                  f" {r['FnA_mean']:>6.1f}")
        # torque balance check on H about z: sum of external sources (without jU_tot, which double-counts jU_f+jU_d)
        tz = z["tauH"][:, :, 2]
        s_ext = tz[:, [0, 1, 2, 3, 4, 5, 6, 8, 9]].sum(axis=1)
        s_ext2 = tz[:, [0, 1, 2, 3, 4, 7, 8, 9]].sum(axis=1)
        print("balance |sum_z| (fric+damp joints): median %.2e max %.2e ; with cfrc_int joints: median %.2e max %.2e;"
              " |padA_z| median %.2e" % (np.median(np.abs(s_ext)), np.abs(s_ext).max(), np.median(np.abs(s_ext2)),
                                         np.abs(s_ext2).max(), np.median(np.abs(tz[:, 0]))))
    if allrows:
        keys = list(allrows[0].keys())
        with open(HERE / "phase_table.csv", "a" if (HERE / "phase_table.csv").exists() and len(tags) == 1 else "w",
                  newline="") as f:
            w = csv.DictWriter(f, keys)
            if f.tell() == 0:
                w.writeheader()
            for r in allrows:
                w.writerow({k: fmt(v) for k, v in r.items()})


if __name__ == "__main__":
    main()
