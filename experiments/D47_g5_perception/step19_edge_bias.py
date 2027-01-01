"""D47 step 19 section 4 (DEVELOPMENT; UNSCORED; SYNTHETIC): distance of the measured edge from the TRUE edge (px, outward positive),
sorted by sticker colour and by the width of the black border in the picture. Zero is right; a mean that is not zero repeats in every
pose and cannot be seen by leaving out one pose. Usage: python step19_edge_bias.py SEEDS VARIANT"""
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

BINS = (1.2, 2.0, 3.0, 4.0, 5.0, 9.0)


def collect(seed: int, name: str, every: int = 2, **kw):
    """Columns: facelet, camera, border px, sticker px, distance, found, normal u, normal v, pose."""
    d = R.rig(seed, **VARIANTS[name][0], **kw)
    i, t = d["input"], d["truth"]
    ecfg, out = R.scaled_edges(), []
    for k in range(0, len(i["images"]), every):
        Rg, tg = i["grippers"][k]
        for j, c in enumerate(t["cams"]):
            im = i["images"][k][j]
            e = EP.edge_points(im.camera(c), SY.DESIGN, Rg @ t["R_gt"], Rg @ t["t_gt"] + tg, ecfg)
            if e is not None:
                x, ok = im.measure(e, 1.5, ecfg, ((e["X"] - tg) @ Rg - t["t_gt"]) @ t["R_gt"])
                out.append(np.c_[e["facelet"], np.full(len(x), j), e["border_px"], e["inside_px"], x, ok, e["n"], np.full(len(x), k)])
    return np.concatenate(out)


def main() -> None:
    a, b = (int(x) for x in sys.argv[1].split("-"))
    q = np.concatenate([collect(s, sys.argv[2]) for s in range(a, b + 1)])
    q = q[(q[:, 5] > 0) & (np.abs(q[:, 4]) < 0.7)]
    col = RF.FACE[q[:, 0].astype(int)]
    print(sys.argv[2], "points", len(q), "mean", q[:, 4].mean().round(3), "sd", q[:, 4].std().round(3), "| border px bins", BINS)
    for c in "URFDLB":
        m = col == c
        row = []
        for lo, hi in zip(BINS, BINS[1:]):
            w = q[m & (q[:, 2] >= lo) & (q[:, 2] < hi), 4]
            row.append(f"{w.mean():+.3f} ({len(w)})" if len(w) > 60 else "   -   ")
        print(" ", c, "all", f"{q[m, 4].mean():+.3f}" if m.any() else "-", "|", "  ".join(row))
    for lo, hi in ((3, 6), (6, 9), (9, 12), (12, 20)):
        w = q[(q[:, 3] >= lo) & (q[:, 3] < hi), 4]
        print("  sticker width", lo, hi, f"{w.mean():+.3f} ({len(w)})" if len(w) else "-")


if __name__ == "__main__":
    main()
