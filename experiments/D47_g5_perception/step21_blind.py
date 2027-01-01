"""D47 step 21 section 3 (DEVELOPMENT; UNSCORED; SYNTHETIC distances, no picture): does d3 still refuse bad rigs when it gets 160 poses? The planned poses of R1b, errors
of the edges like those measured in R1, eight kinds of disturbance, 80 and 160 poses. The decision code of S1 is the real one; what needs pictures is replaced by a start near the truth.
  python step21_blind.py N FIRST-LAST [KIND,KIND]      N = 80 or 160; resumable, stops after 120 s: repeat until "all done".   results_step21_blind.json
  python step21_blind.py show"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dataclasses import replace  # noqa: E402

import numpy as np  # noqa: E402

import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
import step19_accept as AC  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
import step21_poses as PO  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

KINDS = ("ok", "slip", "poses", "narrow", "drift", "camera", "arm", "joint")
REPEAT = np.array([0.15, 0.11, 0.11, 0.09])                              # px, same sticker edge, same camera (R1)
TOTAL = np.array([0.21, 0.16, 0.14, 0.17])                               # px, s.d. of all found edges at the true cameras (R1: 0.14 to 0.21)
COMMON = np.array([0.04, 0.09, 0.04, 0.15])                              # part of the variance common to a picture (R1)
MEAN = 0.08                                                              # px, outwards (R1: 0.06 to 0.10)
FOLLOW = 1.0                                                             # part of a real distance that the finder reports; with 1.0 the measured response comes out at about 0.5 to 0.6 as in R1
FACELETS = SC.DESIGN.facelet_frames()[0]
BLANK = np.zeros((720, 960, 3), np.uint8)
OUT = HERE / "results_step21_blind.json"


class Edges(RF.Crop):
    """One picture as a list of what its sticker edges would measure. ``err``: px per sticker edge, NaN where it is not found; ``shift``: common to the picture."""

    def __init__(self, shape, cam, R, t, err, shift):
        super().__init__(shape, 0, 0)
        self.true, self.R, self.t, self.err, self.shift = cam, R, t, err, shift

    def measure(self, e, rng_px, cfg, points):
        q = points - FACELETS[e["facelet"]]
        j = np.abs(q).argmax(1)
        err = self.err[e["facelet"] * 6 + 2 * j + (q[np.arange(len(q)), j] > 0)]
        d = FOLLOW * ((self.true.project(points @ self.R.T + self.t)[0] - e["uv"]) * e["n"]).sum(1) + e["n"] @ self.shift + err
        T = np.stack([-e["n"][:, 1], e["n"][:, 0]], 1)
        known = (np.abs(T @ e["n"].T) * (e["facelet"][:, None] == e["facelet"][None])).max(1) > 0.3
        ok = np.isfinite(d) & known
        return np.where(ok, d, 0.0), ok & (np.abs(np.where(ok, d, 0.0)) <= rng_px)


def heavy(rng, shape) -> np.ndarray:
    """Unit variance, a tenth of the values from a wide part: the errors in R1 have a narrow middle (0.10 to 0.12 px) and a larger s.d. (0.14 to 0.21 px)."""
    return rng.normal(size=shape) * np.where(rng.random(shape) < 0.1, 2.86, 0.45)


def unit(rng) -> np.ndarray:
    x = rng.normal(size=3)
    return x / np.linalg.norm(x)


def rig(seed: int, kind: str, n: int, base) -> dict:
    arm, cams, Rgt0, tgt0, q, flag = base
    rng = np.random.default_rng([47, seed, 21, KINDS.index(kind)])
    step = len(q) // n
    q, flag = q[::step], flag[::step]
    Rgt, tgt = SY.random_rotation(rng, float(rng.uniform(0.5, 2.0))) @ Rgt0, tgt0 + rng.uniform(-1.5e-3, 1.5e-3, 3)
    rec, note = [arm.fk(x)[0] for x in q], ""
    if kind == "narrow":                                                 # movements shrunk towards the middle pose; edges seen as before
        f = float(rng.uniform(0.36, 0.65))
        C = np.array([R @ tgt0 + t for R, t in rec])
        R0 = rec[int(np.linalg.norm(C - C.mean(0), axis=1).argmin())][0]
        new = []
        for (R, _), c in zip(rec, C):
            Rn = EP.exp_so3(f * RF.Rotation.from_matrix(R @ R0.T).as_rotvec()) @ R0
            new.append((Rn, C.mean(0) + f * (c - C.mean(0)) - Rn @ tgt0))
        rec, note = new, f"shrunk to {f:.2f}"
    true = list(rec)                                                     # where the gripper really is
    off = np.zeros((n, 3))                                               # movement of the cube in the gripper
    camera_moved = None
    at = float(rng.uniform(0.1, 0.9))                                    # the same part of the way for 80 and 160 poses
    k0 = int(at * n)
    if kind == "slip":
        mm = float(rng.uniform(0.5, 2.0))
        off[k0:], note = mm * 1e-3 * unit(rng), f"slip {mm:.2f} mm at {at:.2f}"
    if kind == "drift":
        mm = float(rng.uniform(0.5, 3.0))
        off, note = np.linspace(0, 1, n)[:, None] * mm * 1e-3 * unit(rng), f"drift {mm:.2f} mm"
    if kind == "poses":
        share, mm = float(rng.uniform(1 / 8, 1 / 2)), float(rng.uniform(1, 5))
        for k in rng.choice(n, int(share * n), replace=False):
            rec[k] = (rec[k][0], rec[k][1] + mm * 1e-3 * unit(rng))
        note = f"{share:.2f} of poses {mm:.2f} mm wrong"
    if kind == "camera":
        i, mm = int(rng.integers(4)), float(rng.uniform(0.5, 3.0))
        camera_moved, note = (i, mm * 1e-3 * unit(rng), k0), f"camera {i} moves {mm:.2f} mm at {at:.2f}"
    if kind in ("arm", "joint"):                                         # the recorded poses come from an arm model that is not the real arm
        if kind == "arm":
            s = float(rng.uniform(0.0005, 0.004)) * rng.choice([-1, 1])
            real = [arm.fk(x)[0] for x in q]
            keep = arm.links, arm.tool
            arm.links, arm.tool = [(R, t * (1 + s)) for R, t in arm.links], (arm.tool[0], arm.tool[1] * (1 + s))
            rec, note = [arm.fk(x)[0] for x in q], f"lengths {100 * s:+.3f} %"
            arm.links, arm.tool = keep
            true = real
        else:
            j, a = int(rng.integers(1, 6)), float(rng.uniform(0.02, 0.2)) * rng.choice([-1, 1])
            true = [arm.fk(np.asarray(x) + np.radians(a) * np.eye(7)[j])[0] for x in q]
            note = f"joint {j + 1} {a:+.3f} deg"
    # what every edge measures
    repeat = REPEAT[:, None] * heavy(rng, (4, PO.KEYS))
    var_common = COMMON * TOTAL ** 2
    rest = np.sqrt(TOTAL ** 2 - REPEAT ** 2 - var_common)
    images = []
    for k in range(n):
        Rg, tg = true[k]
        R, t = Rg @ Rgt, Rg @ (tgt + off[k]) + tg
        row = []
        for i, c in enumerate(cams):
            if camera_moved and camera_moved[0] == i and k >= camera_moved[2]:
                c = replace(c, pos=c.pos + camera_moved[1])
            x = heavy(rng, PO.KEYS)
            found = rng.random(PO.KEYS) < np.where(flag[k, i] == 2, PO.FC.RATE["rim"], np.where(flag[k, i] == 1, PO.FC.RATE["inner"], 0.0))
            row.append(Edges(BLANK, c, R, t, np.where(found, MEAN + repeat[i] + rest[i] * x, np.nan), rng.normal(size=2) * np.sqrt(var_common[i])))
        images.append(row)
    return {"input": {"images": images, "grippers": rec, "R_gt0": Rgt0, "t_gt0": tgt0, "size": (960, 720)}, "cams": cams, "R_gt": Rgt, "t_gt": tgt, "note": note, "rng": rng}


def decide(d: dict, cfg) -> dict:
    """``RF.calibrate`` itself. Colour regions, camera start and point fit need pictures: replaced by a start 2 mm and 0.2 degrees off the truth."""
    rng = d["rng"]
    start = [replace(EP.move_camera(c, np.r_[np.radians(0.2) * unit(rng), 2e-3 * unit(rng), 0.003 * rng.normal()]), cx=c.cx + rng.normal(), cy=c.cy + rng.normal()) for c in d["cams"]]
    n = len(d["input"]["images"])
    old = RF.colour_regions, RF.start_camera, RF.match_stickers, EP.fit_rig_points
    try:
        RF.colour_regions = lambda *a: {}
        RF.start_camera = lambda i, *a, **k: (start[i], "")
        RF.match_stickers = lambda *a: [{"cam": i, "pose": k} for i in range(4) for k in range(n)]
        EP.fit_rig_points = lambda obs, cams, pts, gr, R, t, **k: {"cams": cams, "R_target": R, "t_target": t, "rms_px": 0.0}
        return RF.calibrate(d["input"], SC.DESIGN, SY.COLOURS, cfg)
    finally:
        RF.colour_regions, RF.start_camera, RF.match_stickers, EP.fit_rig_points = old


def errors(cams, truth, middle) -> tuple[list, float]:
    per = AC.R.errors(cams, truth)["per_camera"]
    cube = [1e3 * AC.R.S17.cube_shift_by_calibration(cams, truth, SY.R_CUBE0, middle + o)[0] for o in RF.CHECK_OFFSETS]
    return per, max(cube)


def base():
    arm, cams, _, Rgt, tgt = PO.setting()
    p = json.loads((HERE / "results_step21_poses.json").read_text())["poses"]
    s = np.load(PO.STATE)
    where = {tuple(x): i for i, x in enumerate(s["id"].tolist())}
    return arm, cams, Rgt, tgt, np.array([x["q"] for x in p]), s["flag"][[where[(x["seed"], x["k"])] for x in p]]


def one(seed: int, kind: str, n: int, b, cfg) -> dict:
    d = rig(seed, kind, n, b)
    r = decide(d, cfg)
    g = r["diagnostics"]
    cams = r["cams"] or [AC.Camera.from_dict(c) for c in g.get("rejected_cams", [])]
    x = {"seed": seed, "kind": kind, "n": n, "note": d["note"], "status": r["status"], "reasons": r["reasons"]}
    if cams:
        per, cube = errors(cams, d["cams"], np.mean([R @ d["t_gt"] + t for R, t in d["input"]["grippers"]], 0))
        lines = np.array(cfg.lines[:5])
        x.update(good=bool((np.array(per) <= lines).all() and cube <= cfg.lines[5]), over_line=round(float(max((np.array(per) / lines).max(), cube / cfg.lines[5])), 3),
                 position_mm=[round(p[2], 3) for p in per], cube_mm=round(cube, 3), two_sd_over_line=round(float((cfg.n_sd * np.array(g["sd_per_camera"]) / lines).max()), 3),
                 pose_mm=g["pose_mm"], step_mm=g["step_mm"], bad_images=g["bad_images"], share=g["share"], response=g["response"], rms_px=g["rms_px"], two_sd_mm=[round(2 * v[2], 3) for v in g["sd_per_camera"]])
    return x


def show() -> None:
    rows = json.loads(OUT.read_text())["rows"]
    for n in (80, 160):
        for kind in KINDS:
            r = [x for x in rows if x["kind"] == kind and x["n"] == n]
            if not r:
                continue
            good, bad = [x for x in r if x.get("good")], [x for x in r if not x.get("good")]
            ab = [x for x in bad if x["status"] == "CALIBRATED"]
            print(n, f"{kind:7s} rigs {len(r)} | good {len(good)}, accepted {sum(x['status'] == 'CALIBRATED' for x in good)} | bad {len(bad)}, accepted {len(ab)}",
                  [(x["note"], x["over_line"]) for x in ab], "| median two s.d./line", round(float(np.median([x.get("two_sd_over_line", 99) for x in r])), 2))


def main() -> None:
    if sys.argv[1] == "show":
        return show()
    t0, n, (a, z) = time.time(), int(sys.argv[1]), map(int, sys.argv[2].split("-"))
    cfg, b = AC.config("d3"), base()
    res = json.loads(OUT.read_text()) if OUT.exists() else {"status": "UNSCORED DEVELOPMENT, SYNTHETIC distances (D47 step 21): not evidence about rendered pictures", "rows": []}
    done = {(r["seed"], r["kind"], r["n"]) for r in res["rows"]}
    for seed in range(a, z + 1):
        for kind in (sys.argv[3].split(",") if len(sys.argv) > 3 else KINDS):
            if (seed, kind, n) in done:
                continue
            if time.time() - t0 > 120:
                print("next:", n, seed, kind)
                return
            t1 = time.time()
            x = one(seed, kind, n, b, cfg)
            res["rows"].append(x)
            tmp = OUT.with_suffix(".tmp")
            tmp.write_text(json.dumps(res), encoding="utf-8")
            os.replace(tmp, OUT)
            print(n, seed, kind, x["note"], x["status"], "good" if x.get("good") else "BAD", x.get("over_line"), "2sd", x.get("two_sd_over_line"), "pose", x.get("pose_mm"), "step", x.get("step_mm"), "bad im", x.get("bad_images"),
                  "resp", x.get("response"), "share", x.get("share"), [w[:45] for w in x["reasons"]], round(time.time() - t1, 1), "s", flush=True)
    print("all done")


if __name__ == "__main__":
    main()
