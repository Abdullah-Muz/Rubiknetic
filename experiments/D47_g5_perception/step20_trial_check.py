"""D47 step 20 (DEVELOPMENT; UNSCORED): is the trial render technically right? STEP20_R1_PROTOCOL.md section 11.1. One state, 4 pictures, outside both sets of
R1. Labels may be opened; nothing is fitted or scored.

**This is the second rule.** The first one was wrong (it did not count covering). This one was written after the trial had stopped and after its pictures had
been seen, its limits included (P-235; wording: second reader, docs/REVIEW_R1_PREPARATION_2026-12-24.md, 7cacaac7, section 2). If it fails: STOP, no third rule.

Which edges and stickers count follows from the labels and the robot shapes only, never from what the finder found.
  python step20_trial_check.py     checks the stored trial once, writes out/step20_trial_rule2.json, and out/step20_trial_ok.json if it passed"""
from __future__ import annotations

import hashlib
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
import step19_accept as AC  # noqa: E402
import step20_code_state as CS  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
import step20_trial_look as LOOK  # noqa: E402  (rays against the robot shapes)
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402

RULE = 2
MIN_CAMERAS = 3
MIN_EDGES, MIN_FOUND = 8, 0.75                                           # 1: edges that count, and the part of them that is found
MAX_COMMON_PX, ARM_PX = 0.25, 40.0                                       # 2: common shift, scale and turn (at this distance from the cube's middle)
MIN_COLOUR = 0.90                                                        # 3: free stickers with the colour of the labels, every camera
TESTS = ("three cameras: 8 or more countable edges, 75 % found", "three cameras: common shift, scale and turn at most 0.25 px",
         "every camera: 90 % of the free stickers have the colour of the labels", "four different pictures, right size, none black, robot shapes readable")
_geometry: dict = {}


def write_png(path: Path, im: np.ndarray) -> None:
    h, w, _ = im.shape
    raw = b"".join(b"\0" + im[y].tobytes() for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def covered(eye, X: np.ndarray, T: np.ndarray) -> np.ndarray:
    return np.zeros(len(X), bool) if not len(T) else LOOK.first_hit(eye, X, T) >= 0


def geometry(shape_file: Path, cam: Camera, Rc, tc, ecfg) -> dict:
    """From labels and robot shapes only: the expected edges, which of them count, which stickers are free."""
    key = (hashlib.sha256(shape_file.read_bytes()).hexdigest(), json.dumps(cam.to_dict()), Rc.tobytes(), tc.tobytes(), ecfg)
    if key in _geometry:
        return _geometry[key]
    mid = cam.project(tc[None])[0][0]
    reach = float(np.linalg.norm(cam.project(EP.cube_corners(SC.DESIGN, Rc, tc))[0] - mid, axis=1).max())
    T = LOOK.near_triangles(shape_file, cam, mid, reach)[0]
    cen, nor, a1, a2 = EP.place(SC.DESIGN, Rc, tc)
    h, e = SC.DESIGN.sticker_half, EP.edge_points(cam, SC.DESIGN, Rc, tc, ecfg)
    out = {"edges": e, "middle": mid}
    if e is not None:
        f = e["facelet"]
        o = (e["X"] - cen[f]) / h                                         # unit vector out of the sticker, across the edge
        along = np.where((np.abs((o * a1[f]).sum(1)) > 0.5)[:, None], a2[f], a1[f])
        free = np.ones(len(f), bool)
        for u in (-1, 0, 1):                                             # nine points: along the edge; inside the sticker, on the edge, on the border
            for v in (-0.0025, 0.0, 0.002):
                free &= ~covered(cam.pos, e["X"] + 0.35 * 2 * h * u * along + v * o, T)
        t = np.stack([-e["n"][:, 1], e["n"][:, 0]], 1)
        flat = (np.abs(t @ e["n"].T) * (f[:, None] == f[None])).max(1) <= 0.3        # no crossing edge is long enough: the sticker is seen too flat
        rim = ((cen[f] - tc) * o).sum(1) > 0.5 * SC.DESIGN.pitch                     # not inside a face
        out.update(free=free, counts=free & ~flat & ~rim)
    ray = cam.pos - cen
    ok = (nor * ray).sum(1) / np.linalg.norm(ray, axis=1) >= ecfg.cos_min
    grid = np.stack([cen + h * (u * a1 + v * a2) for u in (-0.6, 0.0, 0.6) for v in (-0.6, 0.0, 0.6)], 1)                # (54, 9, 3)
    for i in np.flatnonzero(ok):
        ok[i] = not covered(cam.pos, grid[i], T).any()
    out.update(stickers=np.flatnonzero(ok), grid=grid)
    _geometry[key] = out
    return out


def colour(px: np.ndarray) -> str:
    """The sticker colour nearest to a pixel value (0-1), "U" for white or grey, "-" for black or none of them."""
    v = float(px.max())
    if v < 0.04:
        return "-"
    if v - float(px.min()) < 0.3 * v:
        return "U"
    names = [k for k in S.COLOURS if k != "U"]
    d = [float(np.linalg.norm(px / px.sum() - np.array(S.COLOURS[k]) / sum(S.COLOURS[k]))) for k in names]
    return names[int(np.argmin(d))] if min(d) < 0.25 else "-"


def common(d: np.ndarray, n: np.ndarray, r: np.ndarray) -> list[float]:
    """[shift, scale, turn] in px that all edge distances have in common, fitted together; r: place from the cube's middle."""
    A = np.c_[n, (n * r).sum(1) / ARM_PX, (n[:, 1] * r[:, 0] - n[:, 0] * r[:, 1]) / ARM_PX]
    x = np.linalg.lstsq(A, d, rcond=None)[0]
    return [float(np.hypot(x[0], x[1])), abs(float(x[2])), abs(float(x[3]))]


def check(out: Path = HERE / "out") -> dict:
    stem = "step18_T_p0"
    raw = PI.load("T", [0], "none", AC.R.GAIN, out, n_poses=1)
    noisy = PI.load("T", [0], "nominal", AC.R.GAIN, out, n_poses=1)["images"][0]
    lab = json.loads((out / f"{stem}_labels.json").read_text(encoding="utf-8"))
    shape_file, f = out / f"{stem}_robot_labels.npz", raw["facts"]["0"]
    z = np.load(shape_file)
    n_shapes = len(z["vert_start"]) - 1
    readable = n_shapes > 0 and z["pos"].shape == (1, n_shapes, 3) and z["mat"].shape == (1, n_shapes, 3, 3)
    s, cfg, rows = lab["states"][0], AC.config("d3").edges, []
    Rc, tc = np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"])
    for i, c in enumerate(map(Camera.from_dict, lab["cameras"])) if readable else ():
        g, im = geometry(shape_file, c, Rc, tc, cfg), noisy[i]
        row = {"camera": i, "mean_level": round(float(raw["images"][0][i].im.mean()), 1), "expected": 0, "countable": 0, "countable_found": 0, "free_found": 0, "common_px": None}
        e = g["edges"]
        if e is not None:
            d, ok = im.measure(e, cfg.ranges_px[-1], cfg)
            use = ok & g["free"]
            row.update(expected=len(ok), countable=int(g["counts"].sum()), countable_found=int((ok & g["counts"]).sum()), free_found=int(use.sum()))
            if use.sum() >= MIN_EDGES:                                   # four values need more than a handful of edges
                row["common_px"] = common(d[use], e["n"][use], e["uv"][use] - g["middle"])
        px = np.median(EP._bilinear(im.im / 255.0, c.project(g["grid"][g["stickers"]])[0]), 1) if len(g["stickers"]) else np.zeros((0, 3))
        row.update(stickers=len(px), colours_right=sum(colour(p) == s["truth_facelets"][k] for p, k in zip(px, g["stickers"])))
        row["ok"] = [row["countable"] >= MIN_EDGES and row["countable_found"] >= MIN_FOUND * row["countable"],
                     row["common_px"] is not None and max(row["common_px"]) <= MAX_COMMON_PX, len(px) > 0 and row["colours_right"] >= MIN_COLOUR * len(px)]
        rows.append(row)
    tests = dict(zip(TESTS, (sum(r["ok"][0] for r in rows) >= MIN_CAMERAS, sum(r["ok"][1] for r in rows) >= MIN_CAMERAS, len(rows) == 4 and all(r["ok"][2] for r in rows),
                             f["pictures"] == 4 and not f["problems"] and readable)))
    for i in range(4):
        png = out / f"{stem}_cam{i}.png"
        if not png.exists():
            write_png(png, raw["images"][0][i].im)
    return {"rule": RULE, "ok": all(tests.values()), "tests": tests, "problems": f["problems"], "cameras": rows, "robot_shapes": n_shapes, "pictures_sha256": f["sha256"],
            "check_blob": CS.blob(Path(__file__).read_bytes())}


def main() -> int:
    out = HERE / "out"
    once = out / "step20_trial_rule2.json"
    if once.exists():
        raise SystemExit("the second rule was applied already; it is applied once")
    if not (out / "step18_T_p0_inputs.json").exists():
        raise SystemExit("the stored trial is missing; there is no new trial render (P-235)")
    r = check(out)
    if r["pictures_sha256"] != json.loads((HERE / "step18_T_p0_manifest.json").read_text())["images_sha256"]:
        raise SystemExit("these are not the four pictures of the trial")
    print(json.dumps(r, indent=1))
    once.write_text(json.dumps(r, allow_nan=False), encoding="utf-8")
    if r["ok"]:
        (out / "step20_trial_ok.json").write_text(json.dumps(r, allow_nan=False), encoding="utf-8")
    print("TRIAL OK by the second rule. It says that rendering, labels and cameras fit together, nothing about R1." if r["ok"]
          else "TRIAL FAILED by the second rule - STOP. There is no third rule.")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
