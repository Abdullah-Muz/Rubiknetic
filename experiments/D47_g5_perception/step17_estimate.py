"""D47 step 17, ESTIMATION process (DEVELOPMENT; UNSCORED; protocol STEP17_PROTOCOL.md): cameras and cube poses from the
saved images. It never opens a label, a manifest, the calibration file or a render script: ``install_guard`` raises on any
such attempt and blocks MuJoCo. The simulator's camera definition is used by the scoring process only (step17_score.py).

Inputs passed to the estimators: image arrays, the commanded cube pose, the cube's design sizes and its six colours.

Usage: python step17_estimate.py K|T [config]        (K = tuning set only; T = calibrate on K, then the test set, once)
"""
from __future__ import annotations

import json
import math
import resource
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLOCKED_FILES = ("calibration", "labels", "manifest", "render_")
BLOCKED_MODULES = ("mujoco", "render_probe", "robot_fk", "render_step5", "render_step6", "render_step7", "render_step8",
                   "render_step9", "render_step10")


def install_guard() -> None:
    for m in BLOCKED_MODULES:
        sys.modules[m] = None

    def hook(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)):
            name = args[0].decode() if isinstance(args[0], bytes) else args[0]
            base = name.replace("\\", "/").rsplit("/", 1)[-1]
            if any(b in base for b in BLOCKED_FILES):
                raise PermissionError(f"step 17 estimation may not open {base}")
    sys.addaudithook(hook)


# cube product data and colours (typed in; not read from a simulator file)
SIZES = dict(pitch=0.019, gap=5e-5, sticker_half=0.0065, sticker_t=0.0002)
COLOURS = {"U": (1.0, 1.0, 1.0), "R": (0.8, 0.05, 0.05), "F": (0.0, 0.6, 0.15), "D": (1.0, 0.85, 0.0),
           "L": (1.0, 0.45, 0.0), "B": (0.0, 0.25, 0.8)}
F_STARTS = (450.0, 600.0, 800.0)
N_START = 4

# scenes with the four fixed cameras unmoved (protocol §1): set name -> (file prefix, state set letter, indices)
SETS = {"K": {"s2": ("", None, range(8)), "s5": ("step5_", "A", (0, 1, 2, 3, 4, 8, 9)), "s6": ("step6_", "F", (0, 1, 2, 3, 4, 5, 7)),
              "s7": ("step7_", "F", range(5))},
        "T": {"s9": ("step9_", "B", range(22)), "s10": ("step10_", "R", range(22))}}
OFFSET_K = ("s2/4", "s2/5", "s5/0", "s5/1", "s5/2", "s5/8", "s6/0", "s6/4", "s6/7", "s7/4")     # C-off (protocol §4)
N_CAM = 4

# configurations tried on K (protocol §4: at most six); values are EdgeConfig fields
# c1: first start-value method (blobs per image, colours per camera), code replaced before c2; its files are kept.
# c2: start values from the hue spread over scenes and one joint symmetry decision; same EdgeConfig as c1.
CONFIGS = {"c2": {}}
CHOSEN = "c2"


def load(which: str, level: str):
    """[{key, images (4), R, t}]; the images of one scene in a fixed camera order, without names."""
    import numpy as np

    import sensor_noise as SN
    out = []
    for si, (name, (prefix, letter, idx)) in enumerate(SETS[which].items()):
        states = json.loads((HERE / "out" / f"{prefix}inputs.json").read_text(encoding="utf-8"))["states"]
        rgb = np.load(HERE / "out" / f"{prefix}images.npz")["rgb"]
        for s in states:
            if s["index"] not in idx or (letter and s.get("set") != letter):
                continue
            if name == "s2":
                raw = [rgb[s["index"], c] for c in range(N_CAM)]
            elif "exposed_rows" in s:
                ex = list(s["exposed_rows"].values())
                raw = [rgb[m if e is None else e] for m, e in zip(s["metering_rows"], ex)]
            else:
                raw = [rgb[r] for r in s["image_rows"][:N_CAM]]
            ims = []
            for c, im in enumerate(raw):
                if level != "none":
                    cfg = SN.LEVELS[level]
                    key = [47, s["index"], 17, si + (10 if which == "T" else 0), c]
                    im = SN.apply(im, cfg, np.random.default_rng(key), SN.pattern_maps(cfg, im.shape, np.random.default_rng(
                        [47, 17, 999, c])))
                ims.append(im.copy())
            out.append({"key": f"{name}/{s['index']}", "images": ims, "R": np.array(s["assumed_cube_pose"]["R"], float),
                        "t": np.array(s["assumed_cube_pose"]["t"], float)})
        del rgb
    return out


def calibrate(scenes, design, cfg, log):
    """Start values from blobs for each generic focal length, then the joint fit; the start with the smallest rms wins."""
    from rubiknetic.perception import edge_pose as EP
    blobs = [EP.sticker_blobs([s["images"][c] for s in scenes]) for c in range(N_CAM)]
    poses = [(s["R"], s["t"]) for s in scenes]
    cams = []
    H, W = scenes[0]["images"][0].shape[:2]
    for c in range(N_CAM):
        best = None
        hyp = EP.coarse_camera(f"cam{c}", blobs[c], *poses[0], design, F_STARTS[1], W, H, n_best=N_START)
        for score, cam0 in hyp:
            for f in F_STARTS:
                cam = EP.rescale_focal(cam0, poses[0][1], f)
                one = [{"images": [s["images"][c]], "R": s["R"], "t": s["t"]} for s in scenes[:: max(1, len(scenes) // 8)]]
                r = EP.fit_cameras(one, [cam], design, cfg, sweeps=8)
                q = r["n_points"] * math.exp(-3.0 * r["rms_px"])       # many edge points explained, small residual
                log.append({"cam": c, "f0": f, "coarse_score": round(score, 2), "points": r["n_points"],
                            "rms": round(r["rms_px"], 3), "f": round(r["cams"][0].f, 1)})
                if best is None or q > best[0]:
                    best = (q, r["cams"][0])
        if best is None:
            return None
        log.append({"cam": c, "chosen_f": round(best[1].f, 1)})
        cams.append(best[1])
    cams, votes = EP.resolve_symmetry(cams, scenes, design, COLOURS)
    log.append(votes)
    return EP.fit_cameras(scenes, cams, design, cfg, sweeps=14)


def main() -> None:
    install_guard()
    import numpy as np

    from rubiknetic.perception import edge_pose as EP
    from rubiknetic.perception.cube_model import CubeDesign
    which = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else CHOSEN
    assert which in ("K", "T") and (which == "K" or name == CHOSEN)
    design = CubeDesign(**SIZES)
    cfg = replace(EP.EdgeConfig(), **CONFIGS[name])
    res = {"status": "UNSCORED DEVELOPMENT (D47 step 17)", "config": name, "cfg": asdict(cfg), "set": which, "levels": {}}
    for level in ("none", "nominal"):
        t0 = time.time()
        K = load("K", level)
        assert len(K) == 27
        test = K if which == "K" else load("T", level)
        out = {}
        for cal, sc in (("C-all", K), ("C-off", [s for s in K if s["key"] in OFFSET_K])):
            log = []
            r = calibrate(sc, design, cfg, log)
            if r is None:
                out[cal] = {"cams": None, "log": log}
                continue
            poses = {}
            for s in test:
                p = EP.fit_pose(s["images"], r["cams"], design, s["R"], s["t"], cfg)
                poses[s["key"]] = {"ok": p.ok, "why": p.why, "R": p.R.tolist(), "t": p.t.tolist(), "n_points": p.n_points,
                                   "rms_px": p.rms_px, "per_camera": p.per_camera, "R_cmd": s["R"].tolist(),
                                   "t_cmd": s["t"].tolist()}
            out[cal] = {"cams": [c.to_dict() for c in r["cams"]], "rms_px": r["rms_px"], "n_points": r["n_points"],
                        "camera_sd": r["camera_sd"], "n_scenes": len(sc), "log": log, "poses": poses}
            print(level, cal, "rms", round(r["rms_px"], 3), "points", r["n_points"], round(time.time() - t0, 1), "s", flush=True)
        res["levels"][level] = {**out, "wall_s": round(time.time() - t0, 1)}
    res["rss_mb_max"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    (HERE / f"results_step17_estimates_{which}_{name}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main()
