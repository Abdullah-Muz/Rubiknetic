"""D47 step 22, stage 1 (DEVELOPMENT; UNSCORED; rigs of step 21, SEEN): two more numbers for the design, nothing is judged. (1) shift of every camera's pictures by quarters of the
pose list, against the joint fit; (2) two s.d. of the place of the cube by distance from the middle, beside the true error.
  python step22_explore2.py N FIRST-LAST KIND,KIND     resumable, stops after 130 s; "r1": test (1) on R1's 80 rendered poses (spent)     results_step22_explore2.json"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step18_rig_fit as RF  # noqa: E402
import step19_accept as AC  # noqa: E402
import step21_blind as B  # noqa: E402
import step22_explore as E1  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

OUT, RADII = HERE / "results_step22_explore2.json", (0, 60, 120, 180, 250)
DIRS = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] + [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
DIRS /= np.linalg.norm(DIRS, axis=1)[:, None]


def quarter_shifts(images, cams, grippers, Rgt, tgt, cfg, parts: int = 4, wide: float = 2.5) -> np.ndarray:
    """(camera, part, 2) px: common shift of a camera's pictures in each part of the pose list, against the joint fit. One pass over the pictures."""
    n = len(images)
    rows = [[[] for _ in range(parts)] for _ in cams]
    for k, (Rg, tg) in enumerate(grippers):
        for i, c in enumerate(cams):
            im = RF.as_crop(images[k][i])
            e = EP.edge_points(im.camera(c), B.SC.DESIGN, Rg @ Rgt, Rg @ tgt + tg, cfg.edges)
            if e is None:
                continue
            d, ok = im.measure(e, wide, cfg.edges, ((e["X"] - tg) @ Rg - tgt) @ Rgt)
            rows[i][k * parts // n].append(np.c_[e["n"][ok], d[ok]])
    out = np.full((len(cams), parts, 2), np.nan)
    for i, a in enumerate(rows):
        for p, r in enumerate(a):
            r = np.concatenate(r) if r else np.zeros((0, 3))
            if len(r) < 20:
                continue
            best = None
            for u0 in [np.zeros(2)] + [m * np.array([np.cos(t), np.sin(t)]) for m in (0.8, 1.6) for t in np.arange(8) * np.pi / 4]:      # a moved camera lies beyond the robust cut
                u = u0
                for cut in (1.2, 0.8, 0.4, 0.4, 0.4, 0.4):
                    w = EP._tukey(r[:, 2] - r[:, :2] @ u, cut)
                    u = np.linalg.solve(r[:, :2].T @ (w[:, None] * r[:, :2]) + 1e-6 * np.eye(2), r[:, :2].T @ (w * r[:, 2]))
                s = EP._tukey(r[:, 2] - r[:, :2] @ u, 0.4).sum()
                if best is None or s > best[0]:
                    best = (s, u)
            out[i, p] = best[1]
    return out


def two_sd_by_distance(fit, middle, R_ref) -> list[float]:
    old = RF.CHECK_OFFSETS
    try:
        out = []
        for r in RADII:
            RF.CHECK_OFFSETS = 1e-3 * r * DIRS if r else np.zeros((1, 3))
            out.append(round(2 * RF.leave_one_out_sd(fit, B.SC.DESIGN, R_ref, middle)["cube_mm"], 4))
        return out
    finally:
        RF.CHECK_OFFSETS = old


def one(seed, kind, n, b, cfg) -> dict:
    d = B.rig(seed, kind, n, b)
    r = B.decide(d, cfg)
    g = r["diagnostics"]
    cams = r["cams"] or [AC.Camera.from_dict(c) for c in g["rejected_cams"]]
    Rgt, tgt = np.array(g["target"]["R"]), np.array(g["target"]["t"])
    im, rec = d["input"]["images"], d["input"]["grippers"]
    u = quarter_shifts(im, cams, rec, Rgt, tgt, cfg)
    step = [round(float(max(np.linalg.norm(a - c) for a in x for c in x)), 3) for x in u]
    Hk, gk, _, _ = RF._edge_blocks(im, cams, rec, Rgt, tgt, B.SC.DESIGN, cfg.edges, cfg.edges.ranges_px[-1], cfg.edges.tukey_px[-1])
    mid = np.mean([R @ tgt + t for R, t in rec], 0)
    sd = two_sd_by_distance({"Hk": Hk, "gk": gk, "cams": cams, "response": np.array(g["response"])}, mid, rec[0][0] @ Rgt)
    true = [round(max(1e3 * AC.R.S17.cube_shift_by_calibration(cams, d["cams"], B.SY.R_CUBE0, mid + 1e-3 * q * v)[0] for v in (DIRS if q else DIRS[:1])), 4) for q in RADII]
    return {"seed": seed, "kind": kind, "n": n, "note": d["note"], "d3": r["status"], "step_px_per_camera": step, "two_sd_mm": sd, "true_mm": true, "pose_mm": g["pose_mm"], "step_mm": g["step_mm"]}


def r1() -> dict:
    import step20_pictures as PI
    g = json.loads((HERE / "out/step18_s1_R1_p0+1_nominal.json").read_text())["diagnostics"]
    inp = PI.load("R1", [0, 1], "nominal", AC.R.GAIN)
    u = quarter_shifts(inp["images"], [AC.Camera.from_dict(c) for c in g["rejected_cams"]], inp["grippers"], np.array(g["target"]["R"]), np.array(g["target"]["t"]), AC.config("d3"))
    return {"step_px_per_camera": [round(float(max(np.linalg.norm(a - c) for a in x for c in x)), 3) for x in u], "by_quarter": u.round(3).tolist()}


def main() -> None:
    if sys.argv[1] == "r1":
        d = json.loads(OUT.read_text())
        d["R1_rendered_80_poses"] = r1()
        OUT.write_text(json.dumps(d), encoding="utf-8")
        print(d["R1_rendered_80_poses"])
        return
    res = json.loads(OUT.read_text()) if OUT.exists() else {"status": "UNSCORED DEVELOPMENT (D47 step 22, stage 1): seen rigs of step 21, for the design only", "radii_mm": RADII, "rows": []}
    t0, n, (a, z), b, cfg = time.time(), int(sys.argv[1]), map(int, sys.argv[2].split("-")), B.base(), AC.config("d3")
    done = {(x["seed"], x["kind"], x["n"]) for x in res["rows"]}
    for kind in sys.argv[3].split(","):
        for seed in range(a, z + 1):
            if (seed, kind, n) in done:
                continue
            if time.time() - t0 > 130:
                print("next", seed, kind)
                break
            x = one(seed, kind, n, b, cfg)
            res["rows"].append(x)
            OUT.write_text(json.dumps(res), encoding="utf-8")
            print(kind, n, x["note"], x["d3"][0], "px", x["step_px_per_camera"], "2sd", x["two_sd_mm"], "true", x["true_mm"], flush=True)


if __name__ == "__main__":
    main()
