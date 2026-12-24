"""D47 step 20 (DEVELOPMENT; UNSCORED): is the trial render technically right? STEP20_R1_PROTOCOL.md section 9.2. One state, 4 pictures, outside
both sets of R1. Labels may be opened; nothing is fitted or scored. Writes four PNG files to look at and prints TRIAL OK or TRIAL FAILED.
  python step20_trial_check.py"""
from __future__ import annotations

import json
import struct
import sys
import zlib
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step17_estimate as S  # noqa: E402  (sizes and colours only)
import step18_rig_fit as RF  # noqa: E402
import step19_accept as AC  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402

MIN_REGIONS, MIN_EDGES, MAX_MEAN_PX, MIN_CAMERAS = 5, 20, 0.15, 3


def write_png(path: Path, im: np.ndarray) -> None:
    h, w, _ = im.shape
    raw = b"".join(b"\0" + im[y].tobytes() for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def check(out: Path = HERE / "out") -> dict:
    stem = "step18_T_p0"
    raw = PI.load("T", [0], "none", AC.R.GAIN, out, n_poses=1)
    noisy = PI.load("T", [0], "nominal", AC.R.GAIN, out, n_poses=1)
    lab = json.loads((out / f"{stem}_labels.json").read_text(encoding="utf-8"))
    shapes, pos, mat = SC.load_shapes(out / f"{stem}_robot_labels.npz")
    cams, s = [Camera.from_dict(c) for c in lab["cameras"]], lab["states"][0]
    Rc, tc = np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"])
    cfg, rows = AC.config("d3"), []
    for i, c in enumerate(cams):
        im = noisy["images"][0][i]
        e = EP.edge_points(im.camera(c), SC.DESIGN, Rc, tc, cfg.edges)
        x, ok = (np.zeros(0), np.zeros(0, bool)) if e is None else im.measure(e, cfg.edges.ranges_px[-1], cfg.edges)
        rows.append({"camera": i, "mean_level": round(float(raw["images"][0][i].im.mean()), 1), "edges": int(ok.sum()), "of": len(ok),
                     "mean_px": round(float(x[ok].mean()), 3) if ok.any() else None,
                     "coloured_regions": int(sum(len(b) for b in RF.colour_regions(raw["images"][0][i].im, S.COLOURS, cfg).values()))})
    enough = [r for r in rows if r["edges"] >= MIN_EDGES]
    f = raw["facts"]["0"]
    tests = {"four different pictures, right size, none black": f["pictures"] == 4 and not f["problems"],
             "coloured stickers in at least three cameras": sum(r["coloured_regions"] >= MIN_REGIONS for r in rows) >= MIN_CAMERAS,
             "sticker edges found in at least three cameras": len(enough) >= MIN_CAMERAS,
             "edges where the label cameras expect them": len(enough) >= MIN_CAMERAS and all(abs(r["mean_px"]) <= MAX_MEAN_PX for r in enough),
             "robot shapes readable": len(shapes) > 0 and pos.shape == (1, len(shapes), 3) and mat.shape == (1, len(shapes), 3, 3)}
    for i in range(4):
        write_png(out / f"{stem}_cam{i}.png", raw["images"][0][i].im)
    return {"ok": all(tests.values()), "tests": tests, "problems": f["problems"], "cameras": rows, "robot_shapes": len(shapes)}


if __name__ == "__main__":
    r = check()
    print(json.dumps(r, indent=1))
    if r["ok"]:
        (HERE / "out" / "step20_trial_ok.json").write_text(json.dumps(r), encoding="utf-8")
    print("TRIAL OK - now look at out/step18_T_p0_cam0.png to cam3.png" if r["ok"] else "TRIAL FAILED - stop, do not render set A")
    sys.exit(0 if r["ok"] else 1)
