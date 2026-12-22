"""D47 step 18 (DEVELOPMENT; UNSCORED): stage S1 on the renders of R1 or R2, ESTIMATION SIDE. Not run yet: the renders do not exist.
Reads out/step18_<R>_p<P>_images.npz and _inputs.json only (the step-17 guard blocks labels, the design calibration and MuJoCo) and
writes out/step18_s1_<R>_p<P>.json, which render_step18.py accepts with --calibration if the status is CALIBRATED.

Frame per image: the full exposure, unless more than 1 % of the pixels around the coloured stickers are saturated; then the 0.6
exposure. Usage: python step18_s1_from_renders.py R1 0 [none|nominal]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def pick(full, short, regions, clip: int = 250, share: float = 0.01):
    import numpy as np
    b = np.concatenate([v for v in regions.values()]) if regions else np.zeros((0, 3))
    if not len(b):
        return full
    m = np.median(b[:, :2], 0)
    x0, y0 = (int(max(v - 50, 0)) for v in m)
    box = full[y0:y0 + 100, x0:x0 + 100].max(2)
    return short if (box >= clip).mean() > share else full


def main() -> None:
    import step17_estimate as S
    S.install_guard()
    import numpy as np

    import sensor_noise as SN
    import step18_rig_fit as RF
    from rubiknetic.perception.cube_model import CubeDesign
    run, part, level = sys.argv[1], int(sys.argv[2]), (sys.argv[3] if len(sys.argv) > 3 else "nominal")
    assert run in ("R1", "R2")
    stem = f"step18_{run}_p{part}"
    d = json.loads((HERE / "out" / f"{stem}_inputs.json").read_text(encoding="utf-8"))
    rgb = np.load(HERE / "out" / f"{stem}_images.npz")["rgb"]
    images, grippers = [], []
    for s in d["states"]:
        row = []
        for i, r in enumerate(s["rows"].values()):
            f = []
            for j, k in enumerate(r.values()):
                im = rgb[k]
                if level != "none":
                    cfg = SN.LEVELS[level]
                    im = SN.apply(im, cfg, np.random.default_rng([47, 18, 30, int(run[1]), part, s["pose"], i, j]),
                                  SN.pattern_maps(cfg, im.shape, np.random.default_rng([47, 18, 31, int(run[1]), part, i])))
                f.append(im)
            row.append(pick(*f, RF.colour_regions(f[0], S.COLOURS)))
        images.append(row)
        grippers.append((np.array(s["gripper_pose"]["R"]), np.array(s["gripper_pose"]["t"])))
    n = d["nominal_cube_in_gripper"]
    r = RF.calibrate({"images": images, "grippers": grippers, "R_gt0": np.array(n["R"]), "t_gt0": np.array(n["t"])},
                     CubeDesign(**S.SIZES), S.COLOURS)
    out = {"made_by": "step18_rig_fit", "run": run, "part": part, "level": level, "status": r["status"], "reasons": r["reasons"],
           "cams": [c.to_dict() for c in r["cams"]] if r["cams"] else None, "diagnostics": r["diagnostics"]}
    (HERE / "out" / f"step18_s1_{run}_p{part}.json").write_text(json.dumps(out), encoding="utf-8")
    print(r["status"], r["reasons"], {k: v for k, v in r["diagnostics"].items() if k != "rejected_cams"})


if __name__ == "__main__":
    main()
