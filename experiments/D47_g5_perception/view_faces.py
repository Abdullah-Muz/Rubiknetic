"""D47 (UNSCORED): which candidate camera reads which WORLD-facing cube face on the probe images.

For every state and camera, the estimator's RGB-only sample gate (estimator._sample_camera at the assumed pose) is
run and each accepted facelet is counted under the world direction its face points to (toward arm B = +x, toward
arm A = -x, gripped sides = +-y, top = +z, bottom = -z). Accepted = sampled and passed the gates (not necessarily
read correctly). Uses estimator inputs only (images, calibration, inputs.json); no labels.
Run (WSL): OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/view_faces.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from rubiknetic.perception import estimator as E
from rubiknetic.perception.camera import Camera, load_calibration
from rubiknetic.perception.cube_model import CubeDesign, place

HERE = Path(__file__).resolve().parent
DIRS = {"+x toward B": (1, 0, 0), "-x toward A": (-1, 0, 0), "+y gripped": (0, 1, 0), "-y gripped": (0, -1, 0),
        "+z top": (0, 0, 1), "-z bottom": (0, 0, -1)}


def main() -> None:
    z = np.load(HERE / "out" / "images.npz")
    rgb, names = z["rgb"], list(z["cameras"])
    cal = json.loads((HERE / "calibration.json").read_text())
    fixed = {c.name: c for c in load_calibration(HERE / "calibration.json")}
    design = CubeDesign(**cal["meta"]["design"])
    inputs = json.loads((HERE / "out" / "inputs.json").read_text())["states"]
    plan = json.loads((HERE / "out" / "labels.json").read_text())["states"]   # only condition names are used
    cfg = E.EstimatorConfig()
    table = {n: {d: [] for d in DIRS} for n in names}
    for st in inputs:
        si = st["index"]
        wrist = {c["name"]: Camera.from_dict(c) for c in st["wrist_cameras_fk"]}
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        cen, nor, a1, a2 = place(design, R, t)
        dirs = [min(DIRS, key=lambda k: -np.dot(nor[i], DIRS[k])) for i in range(54)]
        for n in names:
            acc, _, _, _ = E._sample_camera(rgb[si, names.index(n)], fixed.get(n) or wrist[n], design, cen, nor, a1,
                                            a2, cfg)
            for d in DIRS:
                table[n][d].append(int(sum(acc[i] for i in range(54) if dirs[i] == d)))
    out = {"note": "accepted facelets (of 9) per world-facing face, per state 0-9; UNSCORED development data",
           "arm_B": [p["arm_B"] for p in plan], "condition": [p["condition"] for p in plan], "table": table}
    (HERE / "view_faces.json").write_text(json.dumps(out, indent=1))
    print(f"{'camera':16s}" + "".join(f"{d:>14s}" for d in DIRS))
    for n in names:
        print(f"{n:16s}" + "".join(f"{np.mean(table[n][d]):8.1f} ({min(table[n][d])}-{max(table[n][d])})"
                                    for d in DIRS))


if __name__ == "__main__":
    main()
