"""D47 step 18 (DEVELOPMENT; UNSCORED; SYNTHETIC GEOMETRY, no image): how well can 20 target poses fix each camera at all? Covariance of
the joint S1 fit from the edges a camera would see, for other numbers and ranges of poses. The error of one sticker edge is
taken as 0.2 px and independent between edges (from the residual of the synthetic runs); visible edges are thinned to the share
explained there. Added after the tuning runs showed that the per-camera lines are missed. Writes results_step18_s1_design.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

SHARE = (0.70, 0.79, 0.85, 0.42)
SIGMA = 0.2


def one(seed: int, n: int, move: float, tilt: float, fix_pp: bool) -> np.ndarray:
    rng = np.random.default_rng([47, seed, 18, 50])
    cams, grip = SY.true_rig(rng), SY.gripper_poses(rng, n, move, tilt)
    H = np.zeros((42, 42))
    for Rg, tg in grip:
        for i, c in enumerate(cams):
            e = EP.edge_points(c, SY.DESIGN, Rg @ SY.R_GT0, Rg @ SY.T_GT0 + tg, EP.EdgeConfig(per_edge=1))
            if e is None:
                continue
            k = rng.random(len(e["X"])) < SHARE[i]
            X, nn = e["X"][k], e["n"][k]
            J = np.zeros((k.sum(), 42))
            J[:, 9 * i:9 * i + 7] = EP._cam_jac(c, X, nn)
            if not fix_pp:
                J[:, 9 * i + 7:9 * i + 9] = nn
            Jg = EP._point_jac(c, X, nn) @ Rg
            J[:, -6:-3], J[:, -3:] = Jg, np.cross((X - tg) @ Rg - SY.T_GT0, Jg)
            H += J.T @ J / SIGMA ** 2
    s = 1 / np.sqrt(np.maximum(np.diag(H), 1e-9))
    C = np.linalg.pinv(H * s[:, None] * s[None], rcond=1e-13, hermitian=True) * s[:, None] * s[None]
    per = []
    for i in range(4):
        q = np.sqrt(np.diag(C)[9 * i:9 * i + 9])
        per.append([np.degrees(np.hypot(q[0], q[1])), np.degrees(q[2]), 1e3 * np.linalg.norm(q[3:6]), np.hypot(q[7], q[8]), 100 * q[6]])
    return np.array(per)


def main() -> None:
    out = {}
    for n, move, tilt, fix in ((20, .06, 25, False), (20, .06, 25, True), (40, .06, 25, False), (40, .06, 25, True), (20, .09, 25, False),
                               (40, .09, 35, False), (80, .09, 35, False), (40, .12, 35, False)):
        q = np.median([one(s, n, move, tilt, fix) for s in range(8)], 0)
        name = f"{n} poses, +-{1e3 * move:.0f} mm, {tilt} deg, principal point {'known' if fix else 'fitted'}"
        out[name] = (2 * q).round(3).tolist()
        print(name, "| 2 s.d. per camera (deg across, deg roll, mm, px, % f):")
        for r in out[name]:
            print("   ", r)
    (HERE / "results_step18_s1_design.json").write_text(json.dumps(
        {"status": "UNSCORED DEVELOPMENT, SYNTHETIC GEOMETRY (D47 step 18)", "lines": RF.RigConfig().lines[:5], "sigma_px": SIGMA,
         "two_sd_per_camera": out}), encoding="utf-8")


if __name__ == "__main__":
    main()
