"""D51 (UNSCORED; records only, no simulation): does the core's orientation relative to B's gripper before B closes
explain B's closure aperture at the A2 check?

phase_end_core_pose (P-185 audit field) stores, at every phase end, the core pose in A's and in B's gripper-base frame.
For each B receive k (H2_k, and its retry H2_k#2) in the six finished PR2 records and the six D10 records:
  - the core's residual rotation from the nearest axis-aligned orientation in B's frame at the end of H1_k (B
    approached, pads open) and at the end of H2_k (closed), as a rotation vector in B's gripper axes
    (x; y = pad axis, the closing direction; z = approach axis);
  - the core position in B's frame minus its value for a centred grasp is not known in absolute terms, so only the
    change of the core position in B's frame over H2 is given (dp_H2_mm);
and the A2 aperture (mean of the last 8 H2 samples, from `online_decisions`).
The core frame carries the centre caps; outer cubies can sit up to the lattice residual away from it (stage
residual_max_deg), so this is a proxy for the faces B's pads touch.

Writes tables/b_closure_pose.csv; prints correlations by hold.

Usage (WSL): python -B closure_pose.py
"""
from __future__ import annotations

import csv
import itertools
import json
import os
from pathlib import Path

import numpy as np

PR2_LIST = (os.environ["D51_PR2_TRIALS"].split(",") if os.environ.get("D51_PR2_TRIALS")
            else [f"s{s}" for s in range(28151, 28157)])      # P-203: the six finished records only (default)

HERE = Path(__file__).resolve().parent
SETS = {"PR2": (Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2"),
                PR2_LIST),
        "D10": (Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10"),
                [f"s{s}" for s in range(28145, 28151)])}


def cube_rotations():
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            M = np.zeros((3, 3))
            for i, (p, s) in enumerate(zip(perm, signs)):
                M[i, p] = s
            if np.linalg.det(M) > 0:
                out.append(M)
    return out


ROTS = cube_rotations()


def rotvec(R):
    c = np.clip((np.trace(R) - 1) / 2, -1.0, 1.0)
    a = float(np.arccos(c))
    if a < 1e-12:
        return np.zeros(3)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return w / (2 * np.sin(a)) * a


def residual(R):
    """Residual rotation (deg, vector in the gripper frame) of core orientation R from the nearest cube symmetry."""
    best = None
    for Q in ROTS:
        v = rotvec(R @ Q.T)                  # R = E Q, E small, expressed in the gripper frame
        if best is None or np.linalg.norm(v) < np.linalg.norm(best):
            best = v
    return np.degrees(best)


def main():
    rows = []
    for set_name, (d, trials) in SETS.items():
        for tid in trials:
            with open(d / f"{tid}.json", "r", encoding="utf-8") as f:
                rec = json.load(f)
            pe = rec["phase_end_core_pose"]
            for x in rec["online_decisions"]:
                if x["rule"] != "A2" or not x["phase"].startswith("H2_") or x["aperture_end_mm"] < 50:
                    continue
                ph = x["phase"]
                k = ph.split("_")[1]
                h1 = "H1_" + k
                if h1 not in pe or ph not in pe:
                    continue
                r1 = residual(np.array(pe[h1]["B"]["R"]))
                r2 = residual(np.array(pe[ph]["B"]["R"]))
                dp = (np.array(pe[ph]["B"]["p_mm"]) - np.array(pe[h1]["B"]["p_mm"]))
                rows.append({"set": set_name, "trial": tid, "hold": rec["hold"], "phase": ph,
                             "a2_mm": round(x["aperture_end_mm"], 4),
                             "resB_H1_x": r1[0], "resB_H1_y": r1[1], "resB_H1_z": r1[2],
                             "resB_H1_xz_deg": float(np.hypot(r1[0], r1[2])),
                             "resB_H2_x": r2[0], "resB_H2_y": r2[1], "resB_H2_z": r2[2],
                             "resB_H2_xz_deg": float(np.hypot(r2[0], r2[2])),
                             "dp_H2_x": dp[0], "dp_H2_y": dp[1], "dp_H2_z": dp[2]})
    with open(HERE / "tables" / "b_closure_pose.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    for hold in ("c1", "straddle"):
        R = [r for r in rows if r["hold"] == hold]
        a = np.array([r["a2_mm"] for r in R])
        print(f"{hold}: n={len(R)}")
        for key in ("resB_H1_x", "resB_H1_y", "resB_H1_z", "resB_H1_xz_deg", "resB_H2_x", "resB_H2_z",
                    "resB_H2_xz_deg", "dp_H2_x", "dp_H2_y", "dp_H2_z"):
            v = np.array([r[key] for r in R])
            print(f"   corr(a2, {key:15s}) = {np.corrcoef(a, v)[0, 1]:+.3f}   |v| mean {np.abs(v).mean():.3f}")
    print("widest closures:")
    for r in sorted(rows, key=lambda r: -r["a2_mm"])[:6]:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    main()
