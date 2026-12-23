"""D47 step 19 (DEVELOPMENT; UNSCORED; SYNTHETIC): the edge finder of step 17 and the one on native colour samples, both at the true pose.
Prints share found, mean and spread (px) of the distance per sticker edge, and the response to a prediction moved by 0.2 px."""
from __future__ import annotations

import sys
import time

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
import step19_rigs as R  # noqa: E402, I001
import numpy as np  # noqa: E402
import step18_synth as SY  # noqa: E402
import step19_native as NA  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

for level in ("none", "nominal"):
    d = R.rig(int(sys.argv[1]), n=8, crop=NA.NativeCrop, level=level)
    i, t = d["input"], d["truth"]
    for name, cls, ppe in (("step 17", R.RF.Crop, 5), ("native", NA.NativeCrop, 1)):
        cfg, a, sl, n, sec = R.scaled_edges(per_edge=ppe, span=0.7 if ppe > 1 else 0.0), [], [], 0, 0.0
        for (Rg, tg), row in zip(i["grippers"], i["images"]):
            for c, im in zip(t["cams"], row):
                e = EP.edge_points(im.camera(c), SY.DESIGN, Rg @ t["R_gt"], Rg @ t["t_gt"] + tg, cfg)
                t0 = time.time()
                (x, k), (y, m) = (cls.measure(im, {**e, "uv": e["uv"] + h * e["n"]}, 1.5, cfg, None) for h in (0.0, 0.2))
                sec += (time.time() - t0) / 2
                n += len(x)
                a.append(x[k])
                sl.append((x - y)[k & m] / 0.2)
        a, sl = np.concatenate(a), np.concatenate(sl)
        print(level, name, "found", round(len(a) / n, 3), "of", n, "mean", a.mean().round(3), "sd", a.std().round(3), "robust sd",
              (1.4826 * np.median(np.abs(a - np.median(a)))).round(3), "over 0.7 px", round(float((np.abs(a) > 0.7).mean()), 3), "response", sl.mean().round(2),
              "| ms per picture", round(1e3 * sec / 32, 1))
