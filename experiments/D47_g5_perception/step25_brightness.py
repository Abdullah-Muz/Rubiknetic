"""D47 step 25 (DEVELOPMENT; UNSCORED; spent pictures), made AFTER the tests of sections 5 and 6: is the light that step25_walls.py calculates the light of the rendered pictures? Brightness of the upper surfaces of
free stickers in R5 without sensor noise, divided by what light() says for them. results_step25_brightness.json
  python step25_brightness.py          brightness of the upper surfaces
  python step25_brightness.py walls    the factor of the walls, split by the kind of light that falls on them (key wall_by_kind_of_light)"""
from __future__ import annotations

import json
import sys

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
import numpy as np  # noqa: E402

import step25_edges as E  # noqa: E402
import step25_walls as W  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402


def main(every: int = 2) -> None:
    SC, rows = W.SC, []
    for k, i, s, cam, raw, _ in E.pictures("R5"):
        if k % every:
            continue
        R, t = np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"])
        cen, nor, a1, a2 = SC.place(SC.DESIGN, R, t)
        v = cam.pos - cen
        front = np.flatnonzero((nor * v).sum(1) / np.linalg.norm(v, axis=1) > 0.35)
        col = np.array([W.COLOUR[c] for c in s["truth_facelets"]])[front]
        g = np.array([(x, y) for x in (-.5, 0, .5) for y in (-.5, 0, .5)]) * SC.DESIGN.sticker_half
        X = cen[front][:, None] + g[None, :, :1] * a1[front][:, None] + g[None, :, 1:] * a2[front][:, None]
        px = EP._bilinear(raw / 255.0, cam.project(X.reshape(-1, 3))[0]).reshape(len(front), 9, 3)
        m, spread = np.median(px, 1), px.std(1).max(1)
        ch = col.argmax(1)
        own = m[np.arange(len(m)), ch] / (0.4 * col[np.arange(len(m)), ch])
        other = np.abs(m / np.maximum(m.max(1, keepdims=True), 1e-9) - col / col.max(1, keepdims=True)).max(1)
        ok = (spread < 0.02) & (other < 0.12)                            # one even colour, the right one: free
        lamps = np.stack([np.maximum(0, -(nor[front] @ q)) for q in W.LAMPS], 1)
        rows.append(np.c_[own, W.light(nor[front], cam.forward), np.maximum(0, -(nor[front] @ cam.forward)), lamps, np.full(len(front), i)][ok])
    a = np.concatenate(rows)
    q = a[:, 0] / a[:, 1]
    x, sd, w = E.robust(np.c_[np.ones(len(a)), a[:, 2], a[:, 3], a[:, 4]], a[:, 0], cut=0.3)
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 25), after the tests", "stickers": len(a), "measured_over_calculated": {"median": round(float(np.median(q)), 3), "10_90_pct": np.quantile(q, [.1, .9]).round(3).tolist()},
           "fitted_light": {k: [round(float(p), 3), round(float(e), 3)] for k, p, e in zip(("ambient", "headlight", "lamp_y+", "lamp_y-"), x, sd)}, "assumed_light": {"ambient": W.AMBIENT, "headlight": W.HEAD, "lamps": W.LAMP}, "rest": round(float(np.std((a[:, 0] - np.c_[np.ones(len(a)), a[:, 2:5]] @ x)[w > 0.05])), 4),
           "used": round(float((w > 0.05).mean()), 3)}
    f = E.HERE / "results_step25_brightness.json"
    f.write_text(json.dumps({**(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}), **out}), encoding="utf-8")
    print(json.dumps(out))


def walls() -> None:
    """d (edges as the fit saw them) on the wall in view, with the light on the wall split in two: ambient and headlight, and the two lamps, which cast shadows. Each part over the brightness of the upper surface."""
    SC, res = W.SC, {}
    nor = SC.DESIGN.facelet_frames()[1]
    for name in E.SETS:
        r = np.load(E.OUT / f"step25_edges_{name}.npz")["rows"].astype(float)
        c = {k: r[:, i] for i, k in enumerate(E.COLS)}
        folder, stem, _, _ = E.SETS[name]
        lab = [json.loads((folder / f"{stem.format(p)}_labels.json").read_text(encoding="utf-8")) for p in (0, 1)]
        cams = [SC.Camera.from_dict(x) for x in lab[0]["cameras"]]
        side, part = c["side"].astype(int), np.zeros((len(r), 2))
        wall = np.eye(3)[side // 2] * np.where(side % 2, 1, -1)[:, None]
        for k, s in enumerate(s for x in lab for s in x["states"]):
            R = np.array(s["cube_pose"]["R"])
            for i, cam in enumerate(cams):
                m = (c["pose"] == k) & (c["camera"] == i)
                n, top = wall[m] @ R.T, W.light(nor[c["facelet"][m].astype(int)] @ R.T, cam.forward)
                near = W.light_wall(n, cam.forward, 0.0)
                part[m] = np.stack([near, W.light(n, cam.forward) - near], 1) / top[:, None]
        m = c["ok1"] > 0
        x, sd, _ = E.robust(np.c_[np.eye(4)[c["camera"][m].astype(int)], part[m] * np.maximum(c["wall_px"][m], 0)[:, None], np.minimum(c["wall_px"][m], 0), c["in_face"][m]], c["nominal_native"][m])
        res[name] = {"ambient_and_headlight": [round(float(x[4]), 3), round(float(sd[4]), 3)], "lamps": [round(float(x[5]), 3), round(float(sd[5]), 3)], "hidden": round(float(x[6]), 3)}
        print(name, res[name])
    f = E.HERE / "results_step25_brightness.json"
    f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), "wall_by_kind_of_light": res}), encoding="utf-8")


if __name__ == "__main__":
    walls() if sys.argv[1:] == ["walls"] else main()
