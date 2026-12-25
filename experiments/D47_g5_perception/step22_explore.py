"""D47 step 22, stage 1 (DEVELOPMENT; UNSCORED; the rigs of step 21, which have been SEEN): numbers for the design of the next checker, nothing is judged here.
For the 160-pose rigs ok, arm and joint: errors of the cube in the world and in the hand of arm A; does the known size of the cube show wrong arm lengths; how far from
the middle does the calibration hold.
  python step22_explore.py rigs FIRST-LAST KIND,KIND     resumable, stops after 120 s
  python step22_explore.py r1                            the size of the cube seen by R1's 80 rendered poses (arm exact; spent data)
  python step22_explore.py show"""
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
from rubiknetic.perception import edge_pose as EP  # noqa: E402

OUT = HERE / "results_step22_explore.json"
DISTANCES = (0, 40, 80, 120, 160, 200, 250)


def pulls(images, cams, grippers, Rgt, tgt, cfg, rims: str = "as all"):
    """Per pose the normal equations of the last pass with five more unknowns: size of the cube (relative), and one outward shift of all edges per camera (px).
    ``rims``: "as all"; "own shift": the edges at the rim of a face get one more shift per camera; "left out"."""
    D = 51 if rims == "own shift" else 47
    Hk, gk = np.zeros((len(grippers), D, D)), np.zeros((len(grippers), D))
    rng_px, cut = cfg.edges.ranges_px[-1], cfg.edges.tukey_px[-1]
    for k, (Rg, tg) in enumerate(grippers):
        tc = Rg @ tgt + tg
        for i, c in enumerate(cams):
            im = RF.as_crop(images[k][i])
            c = im.camera(c)
            e = EP.edge_points(c, B.SC.DESIGN, Rg @ Rgt, tc, cfg.edges)
            if e is None:
                continue
            d, ok = im.measure(e, rng_px, cfg.edges, ((e["X"] - tg) @ Rg - tgt) @ Rgt)
            if ok.sum() < 8:
                continue
            X, n, d = e["X"][ok], e["n"][ok], d[ok]
            w = EP._tukey(d, cut)
            q = (X - tg) @ Rg - tgt
            q = q @ Rgt                                                   # cube frame
            rim = np.sort(np.abs(q), axis=1)[:, 1] > 1.2 * B.SC.DESIGN.pitch   # the larger of the two in-plane distances: only the outer edge of an outer sticker
            if rims == "left out":
                w = w * ~rim
            J = np.zeros((len(d), D))
            J[:, 9 * i:9 * i + 7], J[:, 9 * i + 7:9 * i + 9] = EP._cam_jac(c, X, n), n
            Jp = EP._point_jac(c, X, n)
            J[:, 36:39], J[:, 39:42] = Jp @ Rg, np.cross((X - tg) @ Rg - tgt, Jp @ Rg)
            J[:, 42], J[:, 43 + i] = (Jp * (X - tc)).sum(1), 1.0
            if rims == "own shift":
                J[:, 47 + i] = rim
            Hk[k] += J.T @ (w[:, None] * J)
            gk[k] += J.T @ (w * d)
    return Hk, gk


def size(Hk, gk, resp) -> dict:
    """Size of the cube against the arm's lengths (%), one step from the finished fit, with its s.d. from leaving out one pose at a time."""
    r = np.sqrt(np.r_[np.repeat(resp, 9), np.full(7, np.mean(resp)), resp, resp][:Hk.shape[1]])
    Hk = Hk * r[:, None] * r[None]
    H, g = Hk.sum(0), gk.sum(0)
    s = 1 / np.sqrt(np.maximum(np.diag(H), 1e-9))
    sol = lambda H, g: s * (np.linalg.pinv(H * s[:, None] * s[None], rcond=1e-12, hermitian=True) @ (s * g))  # noqa: E731
    x = sol(H, g)
    loo = np.array([sol(H - a, g - b) for a, b in zip(Hk, gk)])
    K = len(Hk)
    sd = np.sqrt(((loo - loo.mean(0)) ** 2).sum(0) * (K - 1) / K)
    return {"size_pct": round(100 * float(x[42]), 4), "sd_pct": round(100 * float(sd[42]), 4), "outward_px": x[43:].round(3).tolist()}


def read_cube(est, lab, R, t):
    """The cube as the estimated cameras place it when the true cameras see it at (R, t)."""
    _, shift = AC.R.S17.cube_shift_by_calibration(est, lab, R, t)
    return t + shift


def places(est, lab, middle, rng) -> list[float]:
    """Largest error of the cube (mm) at 14 directions, by distance from the middle of the calibration poses."""
    dirs = np.array([v for v in np.ndindex(3, 3, 3)], float) - 1
    dirs = np.array([v / np.linalg.norm(v) for v in dirs if np.count_nonzero(v) in (1, 3)])
    out = []
    for r in DISTANCES:
        out.append(round(max(1e3 * AC.R.S17.cube_shift_by_calibration(est, lab, B.SY.R_CUBE0, middle + 1e-3 * r * v)[0] for v in (dirs if r else dirs[:1])), 4))
    return out


def one(seed, kind, b, cfg) -> dict:
    n = 160
    d = B.rig(seed, kind, n, b)
    r = B.decide(d, cfg)
    g = r["diagnostics"]
    cams = r["cams"] or [AC.Camera.from_dict(c) for c in g["rejected_cams"]]
    Rgt, tgt = np.array(g["target"]["R"]), np.array(g["target"]["t"])
    rec, im, lab = d["input"]["grippers"], d["input"]["images"], d["cams"]
    x = {"seed": seed, "kind": kind, "note": d["note"], "d3": r["status"]}
    x.update(size(*pulls(im, cams, rec, Rgt, tgt, cfg), np.array(g["response"])))
    world, hand, seen = [], [], []
    for k in range(0, n, 8):                                             # 20 of the poses
        R, t = im[k][0].R, im[k][0].t
        c = read_cube(cams, lab, R, t)
        told = rec[k][0] @ d["t_gt"] + rec[k][1]                         # where arm A believes the cube to be
        world.append(c - t)
        hand.append(c - told)
        seen.append(t)
    world, hand, seen = 1e3 * np.array(world), 1e3 * np.array(hand), np.array(seen)
    x.update(world_mm=round(float(np.linalg.norm(world, axis=1).max()), 3), hand_mm=round(float(np.linalg.norm(hand, axis=1).max()), 3),
             world_between_places_mm=round(float(max(np.linalg.norm(a - b) for a in world for b in world)), 3), hand_between_places_mm=round(float(max(np.linalg.norm(a - b) for a in hand for b in hand)), 3))
    if kind == "ok":
        x["error_by_distance_mm"] = places(cams, lab, seen.mean(0), None)
    return x


def r1() -> dict:
    import step20_pictures as PI
    g = json.loads((HERE / "out/step18_s1_R1_p0+1_nominal.json").read_text())["diagnostics"]
    inp = PI.load("R1", [0, 1], "nominal", AC.R.GAIN)
    a = inp["images"], [AC.Camera.from_dict(c) for c in g["rejected_cams"]], inp["grippers"], np.array(g["target"]["R"]), np.array(g["target"]["t"]), AC.config("d3")
    return {r: size(*pulls(*a, r), np.array(g["response"])) for r in ("as all", "own shift", "left out")}


def main() -> None:
    res = json.loads(OUT.read_text()) if OUT.exists() else {"status": "UNSCORED DEVELOPMENT (D47 step 22, stage 1): seen rigs of step 21, for the design only", "distances_mm": DISTANCES, "rows": []}
    if sys.argv[1] == "r1":
        res["R1_rendered_80_poses"] = r1()
        print(res["R1_rendered_80_poses"])
    elif sys.argv[1] == "rigs":
        t0, (a, z), b, cfg = time.time(), map(int, sys.argv[2].split("-")), B.base(), AC.config("d3")
        done = {(x["seed"], x["kind"]) for x in res["rows"]}
        for kind in sys.argv[3].split(","):
            for seed in range(a, z + 1):
                if (seed, kind) in done:
                    continue
                if time.time() - t0 > 120:
                    OUT.write_text(json.dumps(res))
                    print("next", seed, kind)
                    return
                res["rows"].append(one(seed, kind, b, cfg))
                print(res["rows"][-1], flush=True)
        print("all done")
    OUT.write_text(json.dumps(res), encoding="utf-8")


if __name__ == "__main__":
    main()
