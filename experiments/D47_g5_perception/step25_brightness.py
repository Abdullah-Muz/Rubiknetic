"""D47 step 25 (DEVELOPMENT; UNSCORED; spent pictures), made AFTER the tests of sections 5 and 6: is the light that step25_walls.py calculates the light of the rendered pictures? Brightness of the upper surfaces of
free stickers in R5 without sensor noise, divided by what light() says for them. results_step25_brightness.json"""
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
    (E.HERE / "results_step25_brightness.json").write_text(json.dumps(out), encoding="utf-8")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
