"""D47 step 25 (DEVELOPMENT; UNSCORED; spent pictures only): where are the sticker edges in the rendered pictures, measured against the edges calculated with the TRUE cameras and poses? STEP25_SIZE_PROTOCOL.md.
  python step25_edges.py collect SET       SET: R1 R5 R6-0 R6-1 R6-2; every edge of every picture, kept in out/step25_edges_<SET>.npz (not in git)
  python step25_edges.py show              tables and the straight fit; writes results_step25_edges.json"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import sensor_noise as SN  # noqa: E402
import step19_accept as AC  # noqa: E402
import step19_native as NA  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

OUT = HERE / "out"
SETS = {"R1": (OUT, "step18_R1_p{}", (47, 18, 30, 1, None), (47, 18, 31, 1, 0)), "R5": (OUT, "step18_R5_p{}", (47, 18, 30, 5, None), (47, 18, 31, 5, 0)),
        **{f"R6-{n}": (OUT / f"R6/rig{n}", "step18_R2_p{}", (47, 24, 30, 34736 + n, None), (47, 24, 31, 34736 + n)) for n in range(3)}}
COLS = ("pose", "camera", "facelet", "side", "wall_px", "in_face", "depth", "outer", "border_px", "sticker_px", "from_centre_px", "nominal_native", "ok1", "none_native", "ok2", "nominal_step17", "ok3", "none_step17", "ok4", "nu", "nv")
T_WALL = SC.DESIGN.sticker_t                                              # 0.2 mm, thickness of the drawn sticker
HALF = SC.DESIGN.pitch + (SC.DESIGN.pitch - SC.DESIGN.gap) / 2 + T_WALL     # middle of the cube to the upper surface of a sticker


def pictures(name: str):
    """(labels of the state, true cameras, picture without noise, picture with the noise that the fit saw) for every pose, one camera after the other."""
    folder, stem, noise, pattern = SETS[name]
    cfg, maps, k0 = SN.LEVELS["nominal"], None, 0
    for part in (0, 1):
        lab = json.loads((folder / f"{stem.format(part)}_labels.json").read_text(encoding="utf-8"))
        cams = [SC.Camera.from_dict(c) for c in lab["cameras"]]
        pic = PI.stream(folder / f"{stem.format(part)}_images.npz")
        for j, s in enumerate(lab["states"]):
            for i, c in enumerate(cams):
                im = next(pic)
                if maps is None:
                    maps = [SN.pattern_maps(cfg, im.shape, np.random.default_rng([*pattern, x])) for x in range(4)]
                yield k0 + j, i, s, c, im, SN.apply(im, cfg, np.random.default_rng([*[part if x is None else x for x in noise], j, i]), maps[i])
        k0 += len(lab["states"])


def geometry(c, e: dict, Rc, tc) -> np.ndarray:
    """Per edge: wall, size within the face (1 %), depth of the face (1 %), outermost edge or not. Shifts in px along the outward normal of the edge."""
    D = SC.DESIGN
    cen, nor, _, _ = SC.place(D, Rc, tc)
    n3, J = nor[e["facelet"]], EP._point_jac(c, e["X"], e["n"])
    mid = tc + HALF * n3
    wall = -T_WALL * (J * n3).sum(1)
    in_face, depth = 0.01 * (J * (e["X"] - mid)).sum(1), 0.01 * HALF * (J * n3).sum(1)
    rim = ((cen[e["facelet"]] - mid) * (e["X"] - cen[e["facelet"]])).sum(1) / D.sticker_half > 0.5 * D.pitch
    return np.stack([wall, in_face, depth, rim], 1)


def collect(name: str) -> None:
    ecfg, rows = AC.config("d3").edges, []
    for k, i, s, c, raw, noisy in pictures(name):
        Rc, tc = np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"])
        e = EP.edge_points(c, SC.DESIGN, Rc, tc, ecfg)
        if e is None:
            continue
        q = (e["X"] - tc) @ Rc - SC.DESIGN.facelet_frames()[0][e["facelet"]]
        j = np.abs(q).argmax(1)
        d = []
        for im in (noisy, raw):
            d += NA.NativeCrop(im).measure(e, 1.5, ecfg)
        for im in (noisy, raw):
            d += EP.measure(im.astype(np.float32) / 255, e, 1.5, ecfg)
        far = ((e["uv"] - [c.cx, c.cy]) * e["n"]).sum(1)
        rows.append(np.c_[np.full(len(j), k), np.full(len(j), i), e["facelet"], 2 * j + (q[np.arange(len(q)), j] > 0), geometry(c, e, Rc, tc), e["border_px"], e["inside_px"], far, np.stack(d, 1), e["n"]])
    r = np.concatenate(rows).astype(np.float32)
    assert r.shape[1] == len(COLS)
    np.savez_compressed(OUT / f"step25_edges_{name}.npz", rows=r)
    print(name, r.shape)


def robust(A: np.ndarray, d: np.ndarray, cut: float = 0.4) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Straight fit with the weights of the calibration (Tukey 0.4 px): (values, s.d., weights)."""
    x = np.linalg.lstsq(A, np.clip(d, -0.5, 0.5), rcond=None)[0]
    for _ in range(30):
        w = EP._tukey(d - A @ x, cut)
        x = np.linalg.lstsq(A * np.sqrt(w)[:, None], d * np.sqrt(w), rcond=None)[0]
    H = np.linalg.inv(A.T @ (w[:, None] * A))
    s = (w * (d - A @ x) ** 2).sum() / w.sum()
    return x, np.sqrt(np.diag(H) * s), w


def centre(v: np.ndarray) -> float:
    """Middle of a class: robust mean with the same cut."""
    return float(robust(np.ones((len(v), 1)), v)[0][0]) if len(v) > 50 else float("nan")


def show() -> None:
    from rubiknetic.perception.facelets import SLOTS
    face = np.array([x[0] for x in SLOTS])
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 25): spent pictures, edges at the true cameras and poses", "sets": {}}
    for name in SETS:
        f = OUT / f"step25_edges_{name}.npz"
        if not f.exists():
            continue
        r = np.load(f)["rows"].astype(float)
        c = {k: r[:, i] for i, k in enumerate(COLS)}
        res = {}
        for v, ok in (("nominal_native", "ok1"), ("none_native", "ok2"), ("nominal_step17", "ok3"), ("none_step17", "ok4")):
            m = c[ok] > 0
            d, w, rim = c[v][m], c["wall_px"][m], c["outer"][m] > 0
            cam = np.eye(4)[c["camera"][m].astype(int)]
            t = {"found": round(float(m.mean()), 3), "mean_px": round(centre(d), 3)}
            for key, sel in (("wall_seen", w > 0.02), ("wall_hidden", w < -0.02), ("wall_seen_inner", (w > 0.02) & ~rim), ("wall_hidden_inner", (w < -0.02) & ~rim), ("wall_seen_outer", (w > 0.02) & rim), ("wall_hidden_outer", (w < -0.02) & rim)):
                t[key] = [round(centre(d[sel]), 3), round(float(w[sel].mean()), 3), int(sel.sum())]
            t["by_wall_px"] = {f"{a:+.2f}..{b:+.2f}": [round(centre(d[(w >= a) & (w < b)]), 3), int(((w >= a) & (w < b)).sum())] for a, b in zip((-.2, -.15, -.1, -.05, 0, .05, .1, .15), (-.15, -.1, -.05, 0, .05, .1, .15, .2))}
            t["by_colour_seen_hidden"] = {x: [round(centre(d[(face[c["facelet"][m].astype(int)] == x) & (w > 0.05)]), 3), round(centre(d[(face[c["facelet"][m].astype(int)] == x) & (w < -0.05)]), 3)] for x in "URFDLB"}
            t["by_sticker_px"] = {f"{a}-{b}": round(centre(d[(c["sticker_px"][m] >= a) & (c["sticker_px"][m] < b)]), 3) for a, b in ((3, 7), (7, 10), (10, 13), (13, 20))}
            A = np.c_[cam, np.maximum(w, 0), np.minimum(w, 0), c["in_face"][m], rim]     # wall and depth have the same direction: a wrong depth gives both slopes the same value, a wall only the first
            x, sd, _ = robust(A, d)
            t["fit"] = {k: [round(float(p), 3), round(float(q), 3)] for k, p, q in zip(("const0", "const1", "const2", "const3", "wall_seen", "wall_hidden", "size_in_face_pct", "outer"), x, sd)}
            for key, B in (("without_walls", np.c_[cam, c["in_face"][m] + c["depth"][m]]), ("size_in_face_and_depth", np.c_[cam, c["in_face"][m], c["depth"][m]]), ("with_walls", np.c_[cam, np.maximum(w, 0), c["in_face"][m] + c["depth"][m]]),
                           ("with_walls_size_in_face_and_depth", np.c_[cam, np.maximum(w, 0), c["in_face"][m], c["depth"][m]])):
                x, sd, _ = robust(B, d)
                t[key] = [[round(float(p), 3), round(float(q), 3)] for p, q in zip(x[4:], sd[4:])]
            res[v] = t
        out["sets"][name] = res
        print("=====", name)
        for v, t in res.items():
            print(v, json.dumps(t))
    (HERE / "results_step25_edges.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    collect(sys.argv[2]) if sys.argv[1] == "collect" else show()
