"""D47 step 25 (DEVELOPMENT; UNSCORED; no MuJoCo): two tests of the explanation "side walls of the stickers", STEP25_SIZE_PROTOCOL.md section 5.
  python step25_walls.py light           (1) brightness of the walls from the known lights of the scene, against the edges collected by step25_edges.py
  python step25_walls.py draw KIND       (2) KIND: flat | boxes, and after the second reading flat_same_body | boxes_in_shadow (see KINDS). R5's 80 poses drawn by a ray caster, through the unchanged fit and d5; writes out/step25_drawn_<KIND>.json
  python step25_walls.py ruler KIND      (section 6) the factor of test 1 on drawn pictures
Results: results_step25_light.json, results_step25_drawn.json"""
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

import sensor_noise as SN  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step19_accept as AC  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
import step22_d5 as D5  # noqa: E402
import step23_score as S23  # noqa: E402
import step25_edges as E  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

# lights of the drawn scene (experiments/D18_two_arm_m7/two_arm.py, add_environment); simulator side, never an input of a fit
LAMPS = [np.array(v) / np.linalg.norm(v) for v in ([0, 0.45, -1.0], [0, -0.45, -1.0])]
LAMP, HEAD, AMBIENT = 0.55, 0.45, 0.35


def light(n: np.ndarray, forward: np.ndarray) -> np.ndarray:
    """Brightness of a matt surface with world normals ``n`` (..., 3), of its own colour = 1, before clipping. The headlight shines along the view."""
    return AMBIENT + HEAD * np.maximum(0, -(n @ forward)) + sum(LAMP * np.maximum(0, -(n @ v)) for v in LAMPS)


def test_light() -> None:
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 25), brightness of the walls from the known lights, no factor fitted", "sets": {}}
    for name in E.SETS:
        r = np.load(E.OUT / f"step25_edges_{name}.npz")["rows"].astype(float)
        c = {k: r[:, i] for i, k in enumerate(E.COLS)}
        folder, stem, _, _ = E.SETS[name]
        lab = [json.loads((folder / f"{stem.format(p)}_labels.json").read_text(encoding="utf-8")) for p in (0, 1)]
        states, cams = [s for x in lab for s in x["states"]], [SC.Camera.from_dict(x) for x in lab[0]["cameras"]]
        ratio = np.zeros(len(r))
        _, nor, a1, a2 = SC.DESIGN.facelet_frames()
        f, side = c["facelet"].astype(int), c["side"].astype(int)
        wall_n = np.eye(3)[side // 2] * np.where(side % 2, 1, -1)[:, None]                      # outward normal of the wall, cube frame
        for k, s in enumerate(states):
            R = np.array(s["cube_pose"]["R"])
            for i, cam in enumerate(cams):
                m = (c["pose"] == k) & (c["camera"] == i)
                ratio[m] = light(wall_n[m] @ R.T, cam.forward) / light(nor[f[m]] @ R.T, cam.forward)
        res = {}
        for v, ok in (("nominal_native", "ok1"), ("none_native", "ok2"), ("nominal_step17", "ok3"), ("none_step17", "ok4")):
            m = c[ok] > 0
            d, w, q = c[v][m], c["wall_px"][m], ratio[m]
            cam, up = np.eye(4)[c["camera"][m].astype(int)], np.maximum(w, 0)
            x, sd, _ = E.robust(np.c_[cam, q * up, np.minimum(w, 0), c["in_face"][m]], d)
            t = {"wall_times_brightness": [round(float(x[4]), 3), round(float(sd[4]), 3)], "hidden": [round(float(x[5]), 3), round(float(sd[5]), 3)]}
            x, sd, _ = E.robust(np.c_[cam, q * up, c["in_face"][m] + c["depth"][m]], d)
            t["size_pct_with_calculated_walls_fitted_factor"] = [round(float(x[5]), 3), round(float(sd[5]), 3)]
            x, sd, _ = E.robust(np.c_[cam, c["in_face"][m] + c["depth"][m]], d - q * up)
            t["size_pct_after_taking_the_calculated_walls_off"] = [round(float(x[4]), 3), round(float(sd[4]), 3)]
            see = w > 0.08
            cut = np.quantile(q[see], [0, .25, .5, .75, 1])
            t["by_brightness"] = [[round(float(q[see & (q >= a) & (q <= b)].mean()), 3), round(E.centre(d[see & (q >= a) & (q <= b)]), 3), round(float(w[see & (q >= a) & (q <= b)].mean()), 3)] for a, b in zip(cut, cut[1:])]
            res[v] = t
        out["sets"][name] = res
        print("=====", name)
        for v, t in res.items():
            print(v, json.dumps(t))
    (HERE / "results_step25_light.json").write_text(json.dumps(out), encoding="utf-8")


# ------------------------------------------------------------------------------------------------- drawing
COLOUR = {"U": (1.0, 1.0, 1.0), "R": (0.8, 0.05, 0.05), "F": (0.0, 0.6, 0.15), "D": (1.0, 0.85, 0.0), "L": (1.0, 0.45, 0.0), "B": (0.0, 0.25, 0.8)}


def light_wall(n: np.ndarray, forward: np.ndarray, lamps: float) -> np.ndarray:
    """Brightness of a wall when the two lamps reach it only with the part ``lamps`` (shadow)."""
    return lamps * light(n, forward) + (1 - lamps) * (AMBIENT + HEAD * np.maximum(0, -(n @ forward)))


def cast(cam, R, t, truth: str, boxes: bool, ss: int = 6, gain: float = 0.4, body_top: bool | None = None, lamps: float = 1.0) -> np.ndarray:
    """The cube alone, uint8. Black body with matt light, stickers flat at the height of their upper surface, or boxes on the body. Lights are dimmed by the exposure and clipped at white, as in the drawn scene.
    ``body_top``: the black faces lie at the height of the upper surface (as the first flat pictures were drawn; standard for flat); False: 0.2 mm lower, as with walls. ``lamps``: part of the lamp light that reaches the walls."""
    D, W, H = SC.DESIGN, cam.width, cam.height
    img = np.full((H, W, 3), 0.35)
    mid, z = cam.project(t[None])
    r = int(np.ceil(0.056 * cam.f / z[0])) + 8
    u0, v0 = max(int(mid[0, 0]) - r, 0), max(int(mid[0, 1]) - r, 0)
    u1, v1 = min(int(mid[0, 0]) + r, W), min(int(mid[0, 1]) + r, H)
    uu, vv = np.meshgrid(u0 + (np.arange((u1 - u0) * ss) + 0.5) / ss, v0 + (np.arange((v1 - v0) * ss) + 0.5) / ss)
    d = (cam.forward + ((uu - cam.cx) / cam.f)[..., None] * cam.right - ((vv - cam.cy) / cam.f)[..., None] * cam.up) @ R
    o = (cam.pos - t) @ R
    sub = np.repeat(np.repeat(img[v0:v1, u0:u1], ss, 0), ss, 1)
    body = D.pitch + (D.pitch - D.gap) / 2                                # the black faces
    top = body + D.sticker_t
    low = top if (not boxes if body_top is None else body_top) else body
    with np.errstate(divide="ignore", invalid="ignore"):
        a, b = (-low - o) / d, (low - o) / d
    near, far = np.minimum(a, b), np.maximum(a, b)
    s, k = near.max(-1), near.argmax(-1)
    hit = (s <= far.min(-1)) & (s > 0)
    p = o + np.where(hit, s, 0)[..., None] * d
    index = {}
    for i, (f, q) in enumerate(E_SLOTS):
        n = SC.DESIGN.facelet_frames()[1][i]
        ax = int(np.abs(n).argmax())
        index[(ax, int(n[ax]), *[int(q[j]) for j in range(3) if j != ax])] = i
    lut = np.zeros((3, 2, 3, 3), int)
    for (ax, sg, x, y), i in index.items():
        lut[ax, (sg + 1) // 2, x + 1, y + 1] = i
    rgb = np.array([COLOUR[c] for c in truth])
    for ax in range(3):
        for sg in (-1, 1):
            if (o[ax] - sg * low) * sg <= 0:
                continue
            m = hit & (k == ax) & (np.sign(p[..., ax]) == sg)
            j = [x for x in range(3) if x != ax]
            n = np.zeros(3)
            n[ax] = sg
            sub[m] = 0.05 * min(1.0, gain * light(R @ n, cam.forward))
            P0, D0 = p[m][:, j], d[m]
            lift = (sg * top - p[m][:, ax]) / D0[:, ax]                    # from the body up to the height of the upper surface
            P1 = P0 + lift[:, None] * D0[:, j]
            ij = np.clip(np.round(P0 / D.pitch), -1, 1)
            g0, g1 = np.abs(P0 - ij * D.pitch), np.abs(P1 - ij * D.pitch)
            up = (g1 <= D.sticker_half).all(1)
            wall = ~up & (g0 <= D.sticker_half).all(1) if boxes else np.zeros(len(up), bool)
            own = rgb[lut[ax, (sg + 1) // 2, ij[:, 0].astype(int) + 1, ij[:, 1].astype(int) + 1]]
            col = sub[m]
            col[up] = np.minimum(1.0, gain * own[up] * light(R @ n, cam.forward))
            if wall.any():                                                # which side it came in through: the one it was farthest outside of at the upper surface
                w = np.flatnonzero(wall)
                out = g1[w] - D.sticker_half
                q = out.argmax(1)
                nn = np.zeros((len(w), 3))
                nn[np.arange(len(w)), np.array(j)[q]] = np.sign((P1 - ij * D.pitch)[w, q])
                col[w] = np.minimum(1.0, gain * own[w] * light_wall(nn @ R.T, cam.forward, lamps)[:, None])
            sub[m] = col
    img[v0:v1, u0:u1] = sub.reshape(v1 - v0, ss, u1 - u0, ss, 3).mean((1, 3))
    return np.rint(np.clip(img, 0, 1) * 255).astype(np.uint8)


from rubiknetic.perception.facelets import SLOTS as E_SLOTS  # noqa: E402


KINDS = {"flat": {"boxes": False}, "boxes": {"boxes": True}, "flat_same_body": {"boxes": False, "body_top": False}, "boxes_in_shadow": {"boxes": True, "lamps": 0.31}}


def draw(kind: str) -> None:
    import step17_estimate as S
    t0 = time.time()
    folder, stem, noise, pattern = E.SETS["R5"]
    cfg, maps, images, states = SN.LEVELS["nominal"], None, [], []
    for part in (0, 1):
        lab = json.loads((folder / f"{stem.format(part)}_labels.json").read_text(encoding="utf-8"))
        cams = [SC.Camera.from_dict(c) for c in lab["cameras"]]
        for j, s in enumerate(lab["states"]):
            row = []
            for i, c in enumerate(cams):
                im = cast(c, np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"]), s["truth_facelets"], **KINDS[kind])
                if maps is None:
                    maps = [SN.pattern_maps(cfg, im.shape, np.random.default_rng([*pattern, x])) for x in range(4)]
                row.append(PI.PackedPicture(SN.apply(im, cfg, np.random.default_rng([47, 25, 30, part, j, i]), maps[i])))
            images.append(row)
        states += lab["states"]
        inp = json.loads((folder / f"{stem.format(part)}_inputs.json").read_text(encoding="utf-8"))
    n = inp["nominal_cube_in_gripper"]
    grip = [(np.array(s["gripper_pose"]["R"]), np.array(s["gripper_pose"]["t"])) for p in (0, 1) for s in json.loads((folder / f"{stem.format(p)}_inputs.json").read_text(encoding="utf-8"))["states"]]
    t1 = time.time()
    r3, dc = RF.calibrate({"images": images, "grippers": grip, "R_gt0": np.array(n["R"]), "t_gt0": np.array(n["t"]), "size": (640, 480)}, SC.DESIGN, S.COLOURS, AC.config("d3")), AC.config("d3").edges
    g = r3["diagnostics"]
    est = r3["cams"] or [SC.Camera.from_dict(c) for c in g["rejected_cams"]]
    Hk, gk = D5.pulls(images, est, grip, np.array(g["target"]["R"]), np.array(g["target"]["t"]), SC.DESIGN, dc)
    size = D5.size_pct(Hk, gk, np.array(g["response"]))
    per = [SC.camera_errors(a, b) for a, b in zip(est, cams)]
    res = {"kind": kind, "size_pct": round(size, 4), "camera_errors": np.round(per, 4).tolist(), "cube_120_mm": round(S23.cube_error([c.to_dict() for c in est], lab["cameras"], [{"states": states}]), 4), "response": g["response"],
           "share": g["share"], "seconds": [round(t1 - t0), round(time.time() - t1)]}
    f = HERE / "results_step25_drawn.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"status": "UNSCORED DEVELOPMENT (D47 step 25): ray-cast pictures of R5's poses, no robot; one difference: walls of the stickers"}
    d[kind] = res
    f.write_text(json.dumps(d), encoding="utf-8")
    print(json.dumps(res))


def ruler(kind: str) -> None:
    """The factor of test 1 on drawn pictures, where the wall is the only cause: same poses and cameras as R5, same finder, only edges that were found in R5's own pictures too."""
    r = np.load(E.OUT / "step25_edges_R5.npz")["rows"].astype(float)
    c = {k: r[:, i] for i, k in enumerate(E.COLS)}
    ecfg, D, rows, n = AC.config("d3").edges, SC.DESIGN, [], 0
    _, nor, _, _ = D.facelet_frames()
    maps = None
    for k, i, s, cam, _, _ in E.pictures("R5"):
        R, t = np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"])
        e = EP.edge_points(cam, D, R, t, ecfg)
        m = slice(n, n + len(e["X"]))
        n = m.stop
        assert (c["pose"][m] == k).all() and (c["camera"][m] == i).all() and (c["facelet"][m] == e["facelet"]).all()
        if k % 2:
            continue
        im = cast(cam, R, t, s["truth_facelets"], **KINDS[kind])
        if maps is None:
            maps = [SN.pattern_maps(SN.LEVELS["nominal"], im.shape, np.random.default_rng([47, 25, 31, x])) for x in range(4)]
        d, ok = AC.NA.NativeCrop(SN.apply(im, SN.LEVELS["nominal"], np.random.default_rng([47, 25, 32, k, i]), maps[i])).measure(e, 1.5, ecfg)
        side = c["side"][m].astype(int)
        q = light((np.eye(3)[side // 2] * np.where(side % 2, 1, -1)[:, None]) @ R.T, cam.forward) / light(nor[e["facelet"]] @ R.T, cam.forward)
        u = ok & (c["ok1"][m] > 0)
        rows.append(np.c_[np.full(u.sum(), i), c["wall_px"][m][u], c["in_face"][m][u], q[u], d[u], c["nominal_native"][m][u]])
    a = np.concatenate(rows)
    cams, up = np.eye(4)[a[:, 0].astype(int)], np.maximum(a[:, 1], 0)
    out = {"edges": len(a)}
    for name, d in (("drawn", a[:, 4]), ("R5_same_edges", a[:, 5])):
        x, sd, _ = E.robust(np.c_[cams, a[:, 3] * up, np.minimum(a[:, 1], 0), a[:, 2]], d)
        y, _, _ = E.robust(np.c_[cams, up, np.minimum(a[:, 1], 0), a[:, 2]], d)
        out[name] = {"wall_times_brightness": [round(float(x[4]), 3), round(float(sd[4]), 3)], "hidden": round(float(x[5]), 3), "wall_seen": round(float(y[4]), 3), "wall_hidden": round(float(y[5]), 3), "const_px": np.round(x[:4], 3).tolist()}
    f = HERE / "results_step25_drawn.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d[f"ruler_{kind}"] = out
    f.write_text(json.dumps(d), encoding="utf-8")
    print(kind, json.dumps(out))


if __name__ == "__main__":
    test_light() if sys.argv[1] == "light" else draw(sys.argv[2]) if sys.argv[1] == "draw" else ruler(sys.argv[2])
