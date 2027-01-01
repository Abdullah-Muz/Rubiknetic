"""D47 step 19 section 2 (DEVELOPMENT; UNSCORED; SCORING SIDE: label pose and design cameras): which exposure keeps the sticker colours
apart and the edges measurable? Saved step-8 images only (outside sets K and T): 16 frames at full exposure, 14 shorter ones of the
same scenes. Shorter frames are scaled down in software where nothing is clipped, then get the nominal sensor noise.
Writes results_step19_exposure.json. No MuJoCo."""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import sensor_noise as SN  # noqa: E402
import step17_estimate as S  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign, place  # noqa: E402

DESIGN = CubeDesign(**S.SIZES)
LEVELS = (0.6, 0.5, 0.4, 0.3, 0.2)


def colours(img, cam, cen, nor, truth) -> list[int]:
    """[regions, right, wrong colour, orange read as yellow]"""
    ray = cam.pos - cen
    vis = np.flatnonzero((nor * ray).sum(1) / np.linalg.norm(ray, axis=1) > 0.1)
    uv, out = cam.project(cen[vis])[0], [0, 0, 0, 0]
    for n, b in RF.colour_regions(img, S.COLOURS).items():
        for q in b:
            d = np.linalg.norm(uv - q[:2], axis=1)
            j = int(d.argmin())
            t = truth[vis[j]]
            out[0] += 1
            out[1] += bool(d[j] < 3 and t == n)
            out[2] += bool(d[j] < 3 and t != n)
            out[3] += bool(d[j] < 3 and t == "L" and n == "D")
    return out


def edges(img, cam, R, t, contrast: float):
    """Per edge point: the brightest channel's level inside the sticker, found or not, distance (px) from the label edge."""
    cfg = replace(EP.EdgeConfig(), contrast_min=contrast)
    e = EP.edge_points(cam, DESIGN, R, t, cfg)
    im = img.astype(np.float32) / 255.0
    d, ok = EP.measure(im, e, 1.5, cfg)
    inside = EP._bilinear(im, e["uv"] - 2.0 * e["n"]).max(1)
    return inside, ok, d


def main() -> None:
    states = json.loads((HERE / "out/step8_inputs.json").read_text())["states"]
    labels = json.loads((HERE / "out/step8_labels.json").read_text())["states"]
    cams = [Camera.from_dict(d) for d in json.loads((HERE / "calibration.json").read_text())["cameras"][:4]]
    rgb = np.load(HERE / "out/step8_images.npz")["rgb"]
    cfg = SN.LEVELS["nominal"]
    acc: dict = {}
    for s, lab in zip(states, labels):
        assert s["set"] == lab["set"] == "N" and s["index"] == lab["index"]
        R, t = np.array(s["assumed_cube_pose"]["R"]), np.array(s["assumed_cube_pose"]["t"])
        cen, nor, _, _ = place(DESIGN, R, t)
        truth = np.array(list(lab["truth_facelets"]))
        light = float(np.mean(lab["visual"]["light_scale"]))
        for i, cam in enumerate(cams):
            full, name = rgb[s["metering_rows"][i]], s["cameras"][i]
            row = s["exposed_rows"][name]
            short, e0 = (full, 1.0) if row is None else (rgb[row], float(s["exposure"][name]["e"]))
            assert short.max() < 250 or row is None or np.mean(short.max(2) >= 250) < 0.35             # background may clip
            frames = [("1.0", full, 1.0), ("metered", short, e0)]
            frames += [(str(x), np.rint(short * (x / e0)).astype(np.uint8), x) for x in LEVELS if x <= e0 + 1e-9]
            base = None
            for lv, im, e in frames:
                im = SN.apply(im, cfg, np.random.default_rng([47, s["index"], 19, 2, i, int(100 * e)]),
                              SN.pattern_maps(cfg, im.shape, np.random.default_rng([47, 19, 3, i])))
                a = acc.setdefault(lv, {"n": 0, "colour": np.zeros(4, int), "light": [], "full_colour": np.zeros(4, int),
                                        "edge": {"full_same_frames": [], "fixed": [], "scaled": []}})
                a["n"] += 1
                a["light"].append(e * light)
                c4 = colours(im, cam, cen, nor, truth)
                if base is None:
                    base = (edges(im, cam, R, t, 0.12), c4)
                a["colour"] += c4
                a["full_colour"] += base[1]
                a["edge"]["full_same_frames"].append(base[0])
                for key, c in (("fixed", 0.12), ("scaled", 0.12 * e)):
                    _, ok, d = edges(im, cam, R, t, c)
                    a["edge"][key].append((base[0][0], ok, d))                   # sorted by brightness at full exposure
    out = {}
    for lv, a in acc.items():
        c = a["colour"]
        r = {"frames": a["n"], "exposure_x_light_range": np.round([min(a["light"]), max(a["light"])], 2).tolist(), "regions": int(c[0]),
             "right_share": round(c[1] / c[0], 4), "wrong_colour": int(c[2]), "orange_as_yellow": int(c[3]), "full_same_frames_regions_right_orange": a["full_colour"][[0, 1, 3]].tolist()}
        for key, v in a["edge"].items():
            b, ok, d = (np.concatenate([x[j] for x in v]) for j in range(3))
            dark = b < np.median(b)
            g = lambda m: {"found": round(float(ok[m].mean()), 3), "sd_px": round(float(1.4826 * np.median(np.abs(d[m & ok] - np.median(d[m & ok])))), 3),  # noqa: E731
                           "mean_px": round(float(d[m & ok].mean()), 3)}
            r[f"edges_{key}"] = {"all": g(np.ones(len(b), bool)), "darker_half": g(dark)}
        out[lv] = r
        print(lv, r, flush=True)
    (HERE / "results_step19_exposure.json").write_text(json.dumps(
        {"status": "UNSCORED DEVELOPMENT (D47 step 19); saved step-8 images, nominal sensor", "levels": out}), encoding="utf-8")


if __name__ == "__main__":
    main()
