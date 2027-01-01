"""D47 step 19 section 5 (DEVELOPMENT; UNSCORED; SYNTHETIC): is a calibration accepted when it is good, and only then? A rig is good if
its fit lies inside every S1 line, whatever was done to it.
Usage: python step19_accept.py CONFIG SEED|FIRST-LAST ...     finished rigs are skipped, no rig is started after 95 s: repeat the
call until it prints "all done". Writes results_step19_accept_CONFIG.json after every rig."""
from __future__ import annotations

import json
import os
import resource
import sys
import time

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
import step19_rigs as R  # noqa: E402, I001
import numpy as np  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
import step19_native as NA  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402


def config(name: str) -> RF.RigConfig:
    base = dict(min_start_poses=8, sweeps=5, response=True, val_min=0.12 * R.GAIN, n_sd=3.0)
    if name != "d1":                                                     # edges on native colour samples
        # d3: limits set after 34 tuning rigs with d2. The direct tests of single poses and of a step replace the strict limit on images, and
        # two s.d. are enough now that they are honest (largest error of the 8 rigs of step19_cause2: 1.7 s.d.)
        extra = {"d2": {}, "d3": dict(n_sd=2.0, max_pose_mm=0.25, max_step_mm=0.10, max_bad=0.20, min_share=0.15)}[name]
        return RF.RigConfig(edges=R.scaled_edges(ranges_px=(2.5, 1.5), tukey_px=(1.5, 0.4), per_edge=1, span=0.0), min_points=12, **{**base, **extra})
    cut = 1.5
    return RF.RigConfig(edges=R.scaled_edges(ranges_px=(2.5, 1.5), tukey_px=(2.0, cut)), **base)


def kind_of(seed: int) -> str:
    if seed in range(0, 20) or seed in range(200, 230):
        return "ok"
    a = {20: 20, 300: 300}[20 if seed in range(20, 60) else 300 if seed in range(300, 420) else -1]
    return ("slip", "poses", "narrow")[(seed - a) % 3]


def one(seed: int, cfg) -> dict:
    t0 = time.time()
    kind = kind_of(seed)
    d = R.rig(seed, kind, crop=RF.Crop if cfg.edges.per_edge > 1 else NA.NativeCrop)
    t1 = time.time()
    r = RF.calibrate(d["input"], SY.DESIGN, SY.COLOURS, cfg)
    g = r["diagnostics"]
    cams = r["cams"] or [Camera.from_dict(c) for c in g.pop("rejected_cams", [])]
    e = R.errors(cams, d["truth"]["cams"]) if cams else None
    x = {"seed": seed, "kind": kind, "note": d["note"], "status": r["status"], "reasons": r["reasons"], "good": e and e["good"], "error": e}
    if e:
        sd = np.array(g["sd_per_camera"])
        x["z"] = (np.array(e["per_camera"]) / sd).round(2).tolist()
        x["worst_sd_over_line"] = round(float((sd / np.array(cfg.lines[:5])).max()), 3)
    x["diagnostics"] = {k: g[k] for k in ("tilt_sd_deg", "move_sd_mm", "rms_px", "share", "bad_images", "usable", "sd_cube_mm", "sd_per_camera", "pose_mm", "step_mm", "response",
                                          "target_from_nominal") if k in g}
    x["seconds"] = [round(t1 - t0), round(time.time() - t1)]
    return x


def main() -> None:
    t0, name, seeds = time.time(), sys.argv[1], []
    for a in sys.argv[2:]:
        x = [int(v) for v in a.split("-")]
        seeds += range(x[0], x[-1] + 1)
    path = R.Path(__file__).with_name(f"results_step19_accept_{name}.json")
    for s in seeds:
        res = json.loads(path.read_text()) if path.exists() else {"status": "UNSCORED DEVELOPMENT, SYNTHETIC (D47 step 19)", "config": name, "rows": []}
        if any(r["seed"] == s for r in res["rows"]):
            continue
        if time.time() - t0 > 95:
            print("next:", s)
            return
        x = one(s, config(name))
        res["rows"] = sorted([r for r in res["rows"] if r["seed"] != s] + [x], key=lambda r: r["seed"])
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(res), encoding="utf-8")
        os.replace(tmp, path)
        e, g = x["error"], x["diagnostics"]
        print(s, x["kind"], x["note"], x["status"], "good" if x["good"] else "BAD" if e else "no fit", x["reasons"], "| worst", e and np.max(e["per_camera"], 0).round(2).tolist(),
              "cube", e and e["cube_mm"], "z>3", e and int((np.array(x["z"]) > 3).sum()), "sd/line", x.get("worst_sd_over_line"), "| pose", g.get("pose_mm"), "step",
              g.get("step_mm"), "bad", g.get("bad_images"), x["seconds"], flush=True)
    print("all done, rss", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)


if __name__ == "__main__":
    main()
