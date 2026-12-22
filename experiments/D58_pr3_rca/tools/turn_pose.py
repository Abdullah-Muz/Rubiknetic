"""D58 copy of D51's turn_pose.py (gap G-8; source experiments/D51_pr2_rca/turn_pose.py on g4-pr2-rca, blob 48f5882,
last changed 515dda3; D51's copy is not edited). Changes: SETS (via this folder's closure_pose.py) from pilot_cfg.py,
output to <D58_OUT>/tables/, and the printed summaries skip a hold with fewer than 3 receives. The rest is D51's text:

D51 (UNSCORED; records only, no simulation): orientation state before each turn vs the turn's core rotation and
non-target drift; and the decomposition of the core's misalignment in B's frame before each B receive.

From phase_end_core_pose (P-185): R_A, R_B = core orientation in A's / B's gripper-base frame at a phase end.
  res_A, res_B   residual rotation (deg, rotation vector in that gripper's axes x; y = pad axis; z = approach axis)
                 from the nearest axis-aligned (cube-symmetry) orientation
  mis_BA         residual of R_B R_A^T (the B-from-A gripper orientation, independent of the cube), in B's axes:
                 the part of res_B that would remain with a perfectly aligned cube in A's grip
Turns: at the end of TA_t (B at its turn pre-grasp, before move() starts) and at the end of TURN_t.
B receives: at the end of H1_k (B approached, pads open) - res_B = cube-in-A part + mis_BA part.

Writes tables/turn_pose.csv and tables/receive_pose_decomp.csv; prints summaries.

Usage (WSL): python -B turn_pose.py
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from closure_pose import CFG, SETS, residual  # noqa: E402  (this folder's copy)


def main():
    trows, hrows = [], []
    for set_name, (d, trials) in SETS.items():
        for tid in trials:
            with open(d / f"{tid}.json", "r", encoding="utf-8") as f:
                rec = json.load(f)
            pe = rec["phase_end_core_pose"]
            for tag, t in rec["turn_logs"].items():
                ta, tu = f"TA_{tag}", f"TURN_{tag}"
                if ta not in pe or tu not in pe:
                    continue
                RA, RB = np.array(pe[ta]["A"]["R"]), np.array(pe[ta]["B"]["R"])
                rA, rB, mis = residual(RA), residual(RB), residual(RB @ RA.T)
                rA2 = residual(np.array(pe[tu]["A"]["R"]))
                mv = t["move"]
                trows.append({"set": set_name, "trial": tid, "hold": rec["hold"], "tag": tag, "face": t["face"],
                              "side": t.get("side", "+x"), "core_rot_deg": mv["core_rot_deg"],
                              "drift_deg": mv["nontarget_drift_deg"],
                              **{f"resA_TA_{a}": rA[i] for i, a in enumerate("xyz")},
                              **{f"resB_TA_{a}": rB[i] for i, a in enumerate("xyz")},
                              **{f"misBA_TA_{a}": mis[i] for i, a in enumerate("xyz")},
                              **{f"resA_TURN_{a}": rA2[i] for i, a in enumerate("xyz")},
                              "resB_TA_norm": float(np.linalg.norm(rB)), "misBA_TA_norm": float(np.linalg.norm(mis))})
            for x in rec["online_decisions"]:
                if x["rule"] != "A2" or not x["phase"].startswith("H2_") or x["aperture_end_mm"] < 50:
                    continue
                k = re.sub(r"^H2_", "", x["phase"])
                h1 = "H1_" + k
                if h1 not in pe:
                    continue
                RA, RB = np.array(pe[h1]["A"]["R"]), np.array(pe[h1]["B"]["R"])
                rA, rB, mis = residual(RA), residual(RB), residual(RB @ RA.T)
                hrows.append({"set": set_name, "trial": tid, "hold": rec["hold"], "phase": x["phase"],
                              "a2_mm": x["aperture_end_mm"],
                              **{f"resA_H1_{a}": rA[i] for i, a in enumerate("xyz")},
                              **{f"resB_H1_{a}": rB[i] for i, a in enumerate("xyz")},
                              **{f"misBA_H1_{a}": mis[i] for i, a in enumerate("xyz")}})
    for name, rows in (("turn_pose", trows), ("receive_pose_decomp", hrows)):
        with open(CFG.tables / f"{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            for r in rows:
                w.writerow({k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v)
                            for k, v in r.items()})
    # summaries
    print("B receives: res_B(z) = cube-in-A part + B-vs-A part; std of each z component, and corr with a2")
    for hold in ("c1", "straddle"):
        R = [r for r in hrows if r["hold"] == hold]
        a = np.array([r["a2_mm"] for r in R])
        if len(R) < 3:
            print(f"  {hold:8s} n={len(R)} (summary skipped)")
            continue
        for key in ("resB_H1_z", "misBA_H1_z", "resA_H1_x", "resA_H1_y", "resA_H1_z"):
            v = np.array([r[key] for r in R])
            print(f"  {hold:8s} {key:11s} mean {v.mean():+.2f} sd {v.std(ddof=1):.2f} min {v.min():+.2f} "
                  f"max {v.max():+.2f}  corr(a2) {np.corrcoef(a, v)[0, 1]:+.2f}")
    print(f"turns: corr of core_rot / drift with pre-turn orientation state (all {len(trows)} turns)")
    cr = np.array([r["core_rot_deg"] for r in trows])
    dr = np.array([r["drift_deg"] for r in trows])
    for key in ("resB_TA_norm", "misBA_TA_norm", "resB_TA_x", "resB_TA_y", "resB_TA_z", "resA_TA_x", "resA_TA_y",
                "resA_TA_z"):
        v = np.array([r[key] for r in trows])
        print(f"  {key:14s} corr(core_rot) {np.corrcoef(cr, np.abs(v))[0, 1]:+.2f}  "
              f"corr(drift) {np.corrcoef(dr, np.abs(v))[0, 1]:+.2f}   (|value|)")
    for r in sorted(trows, key=lambda r: -r["core_rot_deg"])[:5]:
        print({k: (round(float(v), 2) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})


if __name__ == "__main__":
    main()
