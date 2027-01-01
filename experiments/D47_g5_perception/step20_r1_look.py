"""D47 step 20, AFTER R1 was scored (DEVELOPMENT; sets A and B are spent as a test): why was the uncertainty of camera 3 larger than forecast? The joint fit is taken
as it was saved; its s.d. is rebuilt in steps, from the forecast's assumptions to d3's own number. Nothing is fitted or judged again.
Writes results_step20_r1_look.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step19_accept as AC  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402

D = 42


def position_sd(A, B) -> list[float]:
    """s.d. (mm) of every camera's position from the matrix that holds the unknowns (A) and the scatter of the pull (B)."""
    s = 1 / np.sqrt(np.maximum(np.diag(A), 1e-12))
    I = np.linalg.pinv(A * s[:, None] * s[None], rcond=1e-13, hermitian=True) * s[:, None] * s[None]  # noqa: E741
    C = I @ B @ I
    return [round(1e3 * float(np.sqrt(np.trace(C[9 * i + 3:9 * i + 6, 9 * i + 3:9 * i + 6]))), 3) for i in range(4)]


def main() -> None:
    g = json.loads((HERE / "out/step18_s1_R1_p0+1_nominal.json").read_text())["diagnostics"]
    cams, Rgt, tgt = [Camera.from_dict(c) for c in g["rejected_cams"]], np.array(g["target"]["R"]), np.array(g["target"]["t"])
    cfg, resp = AC.config("d3").edges, np.array(g["response"])
    inp = PI.load("R1", [0, 1], "nominal", AC.R.GAIN)
    rng_px, cut, sig = cfg.ranges_px[-1], cfg.tukey_px[-1], 0.10
    Hw, H1, Bi, Bp, Bk = (np.zeros((D, D)) for _ in range(5))
    within, total = np.zeros(4), np.zeros(4)
    count = np.zeros((4, 2))
    for (Rg, tg), row in zip(inp["grippers"], inp["images"]):
        gk = np.zeros(D)
        for i, (c, im) in enumerate(zip(cams, row)):
            e = EP.edge_points(im.camera(c), SC.DESIGN, Rg @ Rgt, Rg @ tgt + tg, cfg)
            if e is None:
                continue
            d, ok = im.measure(e, rng_px, cfg)
            w = EP._tukey(d, cut) * ok
            J = np.zeros((len(d), D))
            J[:, 9 * i:9 * i + 7], J[:, 9 * i + 7:9 * i + 9] = EP._cam_jac(c, e["X"], e["n"]), e["n"]
            Jg = EP._point_jac(c, e["X"], e["n"]) @ Rg
            J[:, 36:39], J[:, 39:] = Jg, np.cross((e["X"] - tg) @ Rg - tgt, Jg)
            psi = w * d
            u = w > 0.05
            count[i] += u.sum(), len(d)
            H1 += J[u].T @ J[u]
            Hw += J.T @ (w[:, None] * J)
            Bi += J.T @ (psi[:, None] ** 2 * J)
            gi = J.T @ psi
            Bp += np.outer(gi, gi)
            gk += gi
            if u.sum() >= 8:                                             # part of the scatter that a whole picture has in common (shift, scale, turn)
                r = e["uv"][u] - np.array([im.camera(c).project((Rg @ tgt + tg)[None])[0][0]])
                n = e["n"][u]
                M = np.c_[n, (n * r).sum(1) / 40, (n[:, 1] * r[:, 0] - n[:, 0] * r[:, 1]) / 40]
                fit = M @ np.linalg.lstsq(M, d[u], rcond=None)[0]
                within[i] += (fit ** 2).sum() - 4 * ((d[u] - fit) ** 2).sum() / max(u.sum() - 4, 1)
                total[i] += (d[u] ** 2).sum()
        Bk += np.outer(gk, gk)
    q = np.sqrt(np.r_[np.repeat(resp, 9), np.full(6, resp.mean())])
    Hr = Hw * q[:, None] * q[None]
    steps = {"forecast's formula on the edges really used (0.10 px, independent, response 0.75)": position_sd(H1 / sig ** 2 * 0.75, H1 / sig ** 2 * 0.75),
             "real scatter of each edge, robust weights, response as measured, edges independent": position_sd(Hr, Bi),
             "the same, errors of one picture taken together": position_sd(Hr, Bp), "the same, errors of one pose (four pictures) taken together": position_sd(Hr, Bk),
             "d3's own s.d. (one pose left out at a time)": [round(r[2], 3) for r in g["sd_per_camera"]]}
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 20), after the scoring of R1", "position_sd_mm_per_camera": steps, "edges_used_and_expected": count.tolist(),
           "part_of_the_scatter_common_to_a_picture": np.round(within / total, 3).tolist()}
    for k, v in steps.items():
        print(v, k)
    print(out["part_of_the_scatter_common_to_a_picture"], count.tolist())
    (HERE / "results_step20_r1_look.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
