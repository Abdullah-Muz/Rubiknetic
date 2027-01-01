"""D47 step 19 section 4 (DEVELOPMENT; UNSCORED; SYNTHETIC): which edge points push a camera away from the truth? One linear step from the
true cameras, split by group: the camera error is the sum of the parts. Usage: python step19_parts.py SEED VARIANT CAMERA"""
from __future__ import annotations

import sys

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
import step19_rigs as R  # noqa: E402, I001
import numpy as np  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from step19_cause import VARIANTS  # noqa: E402

seed, name, ci = int(sys.argv[1]), sys.argv[2], int(sys.argv[3])
d = R.rig(seed, **VARIANTS[name][0])
i, t = d["input"], d["truth"]
ecfg = R.scaled_edges()
Js, ds, G = [], [], []
for k, (Rg, tg) in enumerate(i["grippers"]):
    for j, c0 in enumerate(t["cams"]):
        im = i["images"][k][j]
        c = im.camera(c0)
        e = EP.edge_points(c, SY.DESIGN, Rg @ t["R_gt"], Rg @ t["t_gt"] + tg, ecfg)
        if e is None:
            continue
        x, ok = im.measure(e, 1.5, ecfg, ((e["X"] - tg) @ Rg - t["t_gt"]) @ t["R_gt"])
        w = np.sqrt(EP._tukey(x, 0.7) * ok)
        X, n = e["X"], e["n"]
        J = np.zeros((len(x), 42))
        J[:, 9 * j:9 * j + 7], J[:, 9 * j + 7:9 * j + 9] = EP._cam_jac(c, X, n), n
        Jg = EP._point_jac(c, X, n) @ Rg
        J[:, 36:39], J[:, 39:] = Jg, np.cross((X - tg) @ Rg - t["t_gt"], Jg)
        Js.append((J * w[:, None])[w > 0])
        ds.append((x * w)[w > 0])
        z = (X - c0.pos) @ c0.forward
        G.append(np.c_[np.full(len(x), k), np.full(len(x), j), e["facelet"], e["border_px"], e["inside_px"], z, x][w > 0])
J, y, G = np.concatenate(Js).astype(np.float32), np.concatenate(ds), np.concatenate(G)
H = (J.T @ J).astype(float)
s = 1 / np.sqrt(np.diag(H))
Hi = np.linalg.inv(H * s[:, None] * s[None] + 1e-10 * np.eye(42)) * s[:, None] * s[None]
part = (J @ Hi[:, 9 * ci:9 * ci + 7]) * y[:, None]                         # contribution of every point to the camera's 7 values
tot = part.sum(0)
print(name, "seed", seed, "camera", ci, "one step: mm", (1e3 * tot[3:6]).round(3), "f %", round(100 * tot[6], 3), "(third value = along the axis)")
a = 5                                                                       # along the axis: the weak direction
show = lambda lab, key, vals: print(f"  {lab:8s}", "  ".join(f"{v}:{1e3 * part[key == v, a].sum():+.2f}" for v in vals))  # noqa: E731
show("camera", G[:, 1].astype(int), range(4))
show("colour", RF.FACE[G[:, 2].astype(int)], "URFDLB")
near = np.argsort(np.argsort([G[G[:, 0] == k, 5].mean() for k in range(40)])) // 10                  # poses by distance, quarters
show("distance", near[G[:, 0].astype(int)], range(4))
show("width", np.digitize(G[:, 4], (6, 9, 12)), range(4))
p = np.array([1e3 * part[G[:, 0] == k, a].sum() for k in range(40)])
print("   per pose: mean", (p.mean()).round(4), "s.d.", p.std().round(4), "-> s.d. of the sum", (p.std() * np.sqrt(40)).round(3), "largest", np.sort(np.abs(p))[-4:].round(2))
