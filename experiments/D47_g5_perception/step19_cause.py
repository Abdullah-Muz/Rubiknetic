"""D47 step 19 section 4 (DEVELOPMENT; UNSCORED; SYNTHETIC): takes possible causes of the too small uncertainty away one at a time.
Edge fit only, started at the true cameras unless said otherwise, so that the start plays no part.
Usage: python step19_cause.py SEEDS VARIANT[,VARIANT...]      e.g. 0-3 base,exact     appends to results_step19_cause.json"""
from __future__ import annotations

import json
import resource
import sys
import time
from dataclasses import replace

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
import step19_rigs as R  # noqa: E402, I001
import numpy as np  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
import step19_native as NA  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

# rig switches, fit switches
VARIANTS = {
    "base": ({}, {}), "exact": ({"exact": 0.2}, {}), "no_noise": ({"level": "none"}, {}), "no_mosaic": ({"sensor": {"bayer": False}}, {}),
    "no_blur": ({"sensor": {"blur_px": 0.0}}, {}), "no_blur_no_mosaic": ({"sensor": {"bayer": False, "blur_px": 0.0}}, {}),
    "quiet": ({"sensor": dict(full_scale_e=1e7, read_noise_e=0.0, prnu=0.0, dsnu_e=0.0)}, {}),       # blur and mosaic, no random noise
    "no_pattern": ({"sensor": dict(prnu=0.0, dsnu_e=0.0)}, {}),
    "fine": ({"level": "none", "ss": 9}, {}), "no_shade": ({"shade": False}, {}), "no_fingers": ({"fingers": False}, {}),
    "sweeps30": ({}, {"sweeps": 30}), "off_start": ({}, {"off": True}), "wide_cut": ({}, {"tukey": (9.0, 9.0, 9.0, 9.0)}),
    "fixed": ({}, {"response": True}), "fixed10": ({}, {"response": True, "tukey": (2.0, 1.0)}),
    "fixed12": ({}, {"response": True, "tukey": (2.0, 1.2)}), "fixed15": ({}, {"response": True, "tukey": (2.0, 1.5)}),
    "quiet15": ({"sensor": dict(full_scale_e=1e7, read_noise_e=0.0, prnu=0.0, dsnu_e=0.0)}, {"response": True, "tukey": (2.0, 1.5)}),
    "no_mosaic15": ({"sensor": {"bayer": False}}, {"response": True, "tukey": (2.0, 1.5)}),
    "native": ({"crop": NA.NativeCrop}, {"response": True, "tukey": (1.5, 0.4), "per_edge": 1}),
    "native_no_noise": ({"crop": NA.NativeCrop, "level": "none"}, {"response": True, "tukey": (1.5, 0.4), "per_edge": 1}),
    "exact25": ({"exact": 0.25}, {}), "exact25_wide_cut": ({"exact": 0.25}, {"tukey": (9.0, 9.0, 9.0, 9.0)}),
    "ideal": ({"level": "none", "ss": 9, "shade": False, "fingers": False}, {}),
}


def run(seed: int, name: str) -> dict:
    a, b = VARIANTS[name]
    d = R.rig(seed, **a)
    i, t = d["input"], d["truth"]
    e = R.scaled_edges(**({"ranges_px": (2.5, 1.5), "tukey_px": b.get("tukey", (2.0, 0.7))} if "response" in b else {"tukey_px": b["tukey"]} if "tukey" in b else {}))
    e = replace(e, per_edge=1, span=0.0) if "per_edge" in b else e
    cfg = replace(RF.RigConfig(), edges=e, sweeps=b.get("sweeps", 5), response=b.get("response", False))
    cams, Rgt, tgt = t["cams"], t["R_gt"], t["t_gt"]
    if b.get("off"):
        w = np.r_[np.radians([0.1, -0.1, 0.1]), 1e-3, -1e-3, 2e-3, 5e-3]
        cams, tgt = [EP.move_camera(c, w) for c in cams], tgt + 3e-4
    f = RF.fit_rig_edges(i["images"], cams, i["grippers"], SY.DESIGN, Rgt, tgt, cfg)
    g = R.errors(f["cams"], t["cams"])
    sd = np.array(RF.leave_one_out_sd(f, SY.DESIGN, SY.R_CUBE0, SY.T0)["per_camera"])
    z = np.array(g["per_camera"]) / sd
    s = 1 / np.sqrt(np.diag(f["Hk"].sum(0)))
    al = RF.edge_response(i["images"], f["cams"], i["grippers"], f["R_gt"], f["t_gt"], SY.DESIGN, cfg)
    return {"seed": seed, "response": al.round(3).tolist(), "variant": name, "z": z.round(2).tolist(), "pos_err_mm": [p[2] for p in g["per_camera"]], "pos_sd_mm": sd[:, 2].round(3).tolist(),
            "cube_mm": g["cube_mm"], "good": g["good"], "rms": round(f["rms_px"], 3), "points": int(f["info"][..., 1].sum()),
            "gradient": round(float(np.abs(s * f["gk"].sum(0)).max()), 4)}


def main() -> None:
    a, b = (int(x) for x in sys.argv[1].split("-"))
    path = R.Path(__file__).with_name("results_step19_cause.json")
    res = json.loads(path.read_text()) if path.exists() else {"status": "UNSCORED DEVELOPMENT, SYNTHETIC (D47 step 19)", "rows": []}
    for name in sys.argv[2].split(","):
        rows = []
        for seed in range(a, b + 1):
            t0 = time.time()
            rows.append(run(seed, name))
        z = np.array([r["z"] for r in rows])
        res["rows"] = [r for r in res["rows"] if (r["seed"], r["variant"]) not in {(x["seed"], name) for x in rows}] + rows
        print(f"{name:10s} beyond 3 sd {int((z > 3).sum())}/{z.size}  median z {np.median(z):.2f}  max {z.max():.1f} | pos err",
              np.array([r["pos_err_mm"] for r in rows]).mean(0).round(2), "sd", np.array([r["pos_sd_mm"] for r in rows]).mean(0).round(2), "| rms",
              rows[0]["rms"], "points", rows[0]["points"], "grad", max(r["gradient"] for r in rows), f"{time.time() - t0:.0f} s", flush=True)
        q = np.array([r["response"] for r in rows]).mean(0)
        print("           response per camera: weighted", q[:, 0].round(2), "edge finder", q[:, 1].round(2))
        path.write_text(json.dumps(res), encoding="utf-8")
    print("rss MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)


if __name__ == "__main__":
    main()
