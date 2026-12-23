"""D47 step 19 part 4 (DEVELOPMENT; UNSCORED; SCORING SIDE: label pose, design cameras): the edge finder on native colour samples against
the step-17 finder on RENDERED images, saved step-8 states, nominal sensor (STEP19_PROTOCOL.md section 7). Nothing is tuned here.
Writes results_step19_native_saved.json. No MuJoCo."""
from __future__ import annotations

import json
import sys

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
import step19_rigs as R  # noqa: E402, I001
import numpy as np  # noqa: E402
import sensor_noise as SN  # noqa: E402
import step17_estimate as S  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step19_native as NA  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402

HERE, DESIGN = R.Path(__file__).resolve().parent, CubeDesign(**S.SIZES)


def stats(x, ok) -> dict:
    y = x[ok]
    return {"edges": len(x), "found": round(float(ok.mean()), 3), "mean_px": round(float(y.mean()), 3), "median_px": round(float(np.median(y)), 3),
            "spread_px": round(float(1.4826 * np.median(np.abs(y - np.median(y)))), 3), "beyond_0.7px": round(float((np.abs(y) > 0.7).mean()), 3)}


def main() -> None:
    states = json.loads((HERE / "out/step8_inputs.json").read_text())["states"]
    cams = [Camera.from_dict(d) for d in json.loads((HERE / "calibration.json").read_text())["cameras"][:4]]
    rgb, cfg = np.load(HERE / "out/step8_images.npz")["rgb"], SN.LEVELS["nominal"]
    acc: dict = {}
    for s in states:
        P = np.array(s["assumed_cube_pose"]["R"]), np.array(s["assumed_cube_pose"]["t"])
        for i, cam in enumerate(cams):
            name = s["cameras"][i]
            row = s["exposed_rows"][name]
            im, e = (rgb[s["metering_rows"][i]], 1.0) if row is None else (rgb[row], float(s["exposure"][name]["e"]))
            for level, f in (("metered", e), ("0.4", 0.4)):
                if f > e + 1e-9:
                    continue
                a = np.rint(im * (f / e)).astype(np.uint8)
                a = SN.apply(a, cfg, np.random.default_rng([47, s["index"], 19, 4, i, int(100 * f)]),
                             SN.pattern_maps(cfg, a.shape, np.random.default_rng([47, 19, 3, i])))
                for label, cls, kw in (("step 17", RF.Crop, {}), ("native", NA.NativeCrop, dict(per_edge=1, span=0.0))):
                    c = EP.EdgeConfig(contrast_min=0.12 * f, **kw)
                    p = EP.edge_points(cam, DESIGN, *P, c)
                    x, ok = cls(a).measure(p, 1.5, c, None)
                    acc.setdefault((level, label), []).append((x, ok, i))
    out = {}
    for (level, label), v in acc.items():
        x, ok, i = (np.concatenate(q) for q in ([a[0] for a in v], [a[1] for a in v], [np.full(len(a[0]), a[2]) for a in v]))
        out.setdefault(level, {})[label] = {"frames": len(v), **stats(x, ok), "per_camera": [stats(x[i == k], ok[i == k]) for k in range(4) if (i == k).any()]}
        print(level, label, {k: q for k, q in out[level][label].items() if k != "per_camera"})
    for level, q in out.items():
        a, b = q["step 17"], q["native"]
        q["lines"] = {"spread at most half": b["spread_px"] <= 0.5 * a["spread_px"], "mean within 0.1 px": abs(b["mean_px"]) <= 0.1, "found at least 0.8 x": b["found"] >= 0.8 * a["found"]}
        print(level, q["lines"])
    (HERE / "results_step19_native_saved.json").write_text(json.dumps({"status": "UNSCORED DEVELOPMENT (D47 step 19); saved rendered step-8 images", "levels": out}), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
