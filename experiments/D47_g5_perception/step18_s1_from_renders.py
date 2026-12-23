"""D47 step 18 (DEVELOPMENT; UNSCORED): stage S1 on the renders of R1 or R2, ESTIMATION SIDE. Not run yet: the renders do not exist.
Reads out/step18_<R>_p<P>_images.npz and _inputs.json only (the step-17 guard blocks labels, the design calibration and MuJoCo) and
writes out/step18_s1_<R>_p<P>.json, which render_step18.py accepts with --calibration if the status is CALIBRATED.

One frame per image (fixed exposure), edges on native colour samples and the acceptance settings d3 of step 19. Usage: python step18_s1_from_renders.py R1 0 [none|nominal]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main() -> None:
    import step17_estimate as S
    S.install_guard()
    import numpy as np

    import sensor_noise as SN
    import step18_rig_fit as RF
    import step19_accept as AC
    import step19_native as NA
    from rubiknetic.perception.cube_model import CubeDesign
    run, part, level = sys.argv[1], int(sys.argv[2]), (sys.argv[3] if len(sys.argv) > 3 else "nominal")
    assert run in ("R1", "R2")
    stem = f"step18_{run}_p{part}"
    d = json.loads((HERE / "out" / f"{stem}_inputs.json").read_text(encoding="utf-8"))
    rgb = np.load(HERE / "out" / f"{stem}_images.npz")["rgb"]
    if any(x != [AC.R.GAIN] for s in d["states"] for x in s["exposure"].values()):
        raise SystemExit(f"the settings d3 belong to one frame at exposure {AC.R.GAIN}")
    images, grippers = [], []
    for s in d["states"]:
        row = []
        for i, r in enumerate(s["rows"].values()):
            (k,) = r.values()
            im = rgb[k]
            if level != "none":
                cfg = SN.LEVELS[level]
                im = SN.apply(im, cfg, np.random.default_rng([47, 18, 30, int(run[1]), part, s["pose"], i]),
                              SN.pattern_maps(cfg, im.shape, np.random.default_rng([47, 18, 31, int(run[1]), part, i])))
            row.append(NA.NativeCrop(im))
        images.append(row)
        grippers.append((np.array(s["gripper_pose"]["R"]), np.array(s["gripper_pose"]["t"])))
    n = d["nominal_cube_in_gripper"]
    size = (rgb.shape[2], rgb.shape[1])
    r = RF.calibrate({"size": size, "images": images, "grippers": grippers, "R_gt0": np.array(n["R"]), "t_gt0": np.array(n["t"])},
                     CubeDesign(**S.SIZES), S.COLOURS, AC.config("d3"))
    out = {"made_by": "step18_rig_fit", "run": run, "part": part, "level": level, "status": r["status"], "reasons": r["reasons"],
           "cams": [c.to_dict() for c in r["cams"]] if r["cams"] else None, "diagnostics": r["diagnostics"]}
    (HERE / "out" / f"step18_s1_{run}_p{part}.json").write_text(json.dumps(out), encoding="utf-8")
    print(r["status"], r["reasons"], {k: v for k, v in r["diagnostics"].items() if k != "rejected_cams"})


if __name__ == "__main__":
    main()
