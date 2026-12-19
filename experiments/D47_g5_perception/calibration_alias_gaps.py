"""D47 step 9 item 3 diagnostic (UNSCORED; 2026-12-19): margin of the alignment alias check on the battery images.

For every battery state (AE-on frames, exposure metadata) and camera, ``estimator.align_cameras`` (alignment only: the
occlusion mask is not part of the alignment score, ``occlusion_in_alignment=False``) is run with the nominal
calibration and with each single-axis calibration error at the item-3 bounds (focal +-1 %, principal point +-2 px,
pan / tilt / roll +-0.5 deg, translation +-1 mm along the camera axes), all four cameras perturbed alike. Reported:
the alias gap g = (best in-range score - best out-of-range score) / (best in-range - median) per camera (fault when
g < 0), the plateau shift, and the fault codes. Reads images, calibration, commanded pose and exposure factors only.

Run (WSL, worktree root): OMP_NUM_THREADS=1 PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/calibration_alias_gaps.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_step4 as S4  # noqa: E402
import evaluate_step8 as E8  # noqa: E402
from step9_tools import perturb  # noqa: E402

from rubiknetic.perception.estimator import align_cameras  # noqa: E402

FIX4 = ["rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "low_az30_el15"]
OUT = HERE / "results_step9.json"
BOUNDS = {"nominal": {}, "f+1%": dict(df=0.01), "f-1%": dict(df=-0.01), "pp+2x": dict(dpp=(2, 0)),
          "pp+2y": dict(dpp=(0, 2)), "pan+0.5": dict(rot_axis=(0, 1, 0), rot_deg=0.5),
          "tilt+0.5": dict(rot_axis=(1, 0, 0), rot_deg=0.5), "roll+0.5": dict(rot_axis=(0, 0, 1), rot_deg=0.5),
          "t_right+1mm": dict(dt_cam_mm=(1, 0, 0)), "t_fwd+1mm": dict(dt_cam_mm=(0, 0, 1)),
          "f+0.5%": dict(df=0.005), "f+0.25%": dict(df=0.0025), "f-0.5%": dict(df=-0.005)}


def main() -> None:
    _, _, fixed, design, _, _ = S4.load()
    z = np.load(HERE / "out" / "step9_images.npz")["rgb"]
    inputs = json.loads((HERE / "out" / "step9_inputs.json").read_text())["states"]
    cfg = E8.STEP8
    out = {}
    for name, kw in BOUNDS.items():
        gaps, faults, shifts = [], Counter(), []
        for st in inputs:
            R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
            rows = {n: (st["exposed_rows"][n] if st["exposed_rows"].get(n) is not None else r)
                    for n, r in zip(st["cameras"], st["metering_rows"])}
            imgs = [z[rows[n]] for n in FIX4]
            cams = [perturb(fixed[n], **kw) for n in FIX4]
            _, infos = align_cameras(imgs, cams, design, R, t, cfg, None, [st["exposure"][n]["e"] for n in FIX4])
            for n, inf in zip(FIX4, infos):
                if inf.get("alias") and "gap" in inf["alias"]:
                    gaps.append((n, inf["alias"]["gap"]))
                shifts.append(float(np.hypot(*inf["shift_px"])))
                faults[inf["fault"] or "none"] += 1
        g = np.array([x[1] for x in gaps])
        per_cam = {n: [round(float(np.min([v for c, v in gaps if c == n])), 3),
                       round(float(np.median([v for c, v in gaps if c == n])), 3)] for n in FIX4
                   if any(c == n for c, _ in gaps)}
        out[name] = {"n_cameras": len(shifts), "faults": dict(faults), "gap_min": round(float(g.min()), 3),
                     "gap_p10": round(float(np.percentile(g, 10)), 3), "gap_median": round(float(np.median(g)), 3),
                     "n_gap_below_0.05": int((g < 0.05).sum()), "gap_min_median_per_camera": per_cam,
                     "shift_px_median": round(float(np.median(shifts)), 2), "shift_px_max": round(float(max(shifts)), 2)}
        print(f"{name:12s} faults {dict(faults)} gap min/p10/med {g.min():.3f}/{np.percentile(g, 10):.3f}/"
              f"{np.median(g):.3f} n(g<0.05) {(g < 0.05).sum()} per-camera (min, median) {per_cam} shift med/max "
              f"{np.median(shifts):.2f}/{max(shifts):.2f}", flush=True)
    res = json.loads(OUT.read_text())
    res["C_alias_gaps"] = {"note": "alias-check margin on the battery images (alignment only), nominal and single-axis "
                                   "calibration errors applied to all four cameras", "configs": out}
    OUT.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
