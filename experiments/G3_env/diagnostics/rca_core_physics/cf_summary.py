"""Per-run summary (baseline and counterfactual runs): G2 per-move core rotation and the roll-phase (P5) core rotation
components, from runs/*.json and runs/*.npz. Writes runs_summary.csv."""
import csv, json, glob
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
rows = []
for jf in sorted(glob.glob(str(H / "runs" / "*.json"))):
    m = json.load(open(jf)); tag = m["tag"]
    z = np.load(H / "runs" / f"{tag}.npz")
    ph, mv, c = z["phase"], z["move"], z["core_rv"]
    for k, pm in enumerate(m["per_move"]):
        idx = np.where((mv == k) & (ph == 4))[0]
        d5 = c[idx[-1]] - c[idx[0] - 1] if len(idx) else np.full(3, np.nan)
        idx3 = np.where((mv == k) & ((ph == 2) | (ph == 3)))[0]
        d34 = c[idx3[-1]] - c[idx3[0] - 1] if len(idx3) else np.full(3, np.nan)
        rows.append({"tag": tag, "seed": m["seed"], "counterfactual": json.dumps(m.get("counterfactual")),
                     "oracle": ("moment_null" if m.get("oracle_moment_null_gain") is not None else
                                "align_open" if m.get("oracle_align_frac") is not None else
                                "align_closed" if m.get("oracle_align_closed_gain") is not None else ""),
                     "move_index": k + 1, "move": pm["move"], "g2_core_rot_deg": round(pm["core_rot_deg"], 3),
                     "ok_core_rot": pm["ok_core_rot"], "ok_all": pm["ok_all"],
                     "P5_dcore_x": round(float(d5[0]), 3), "P5_dcore_y": round(float(d5[1]), 3),
                     "P5_dcore_z": round(float(d5[2]), 3), "P3P4_dcore_norm": round(float(np.linalg.norm(d34)), 3)})
with open(H / "runs_summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
for r in rows:
    print(r["tag"], r["move_index"], r["move"], r["g2_core_rot_deg"], r["P5_dcore_x"], r["P5_dcore_y"], r["P5_dcore_z"], r["P3P4_dcore_norm"], r["counterfactual"], r["oracle"])
