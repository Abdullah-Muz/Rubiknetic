"""D47 step 20 (DEVELOPMENT; UNSCORED): what would the S1 fit have at the 40 (80) planned poses, judged from the four trial pictures? **No picture of set A or B
exists; none is made here.** Planned gripper poses and joint angles (results_step19_reach.json), the drawn robot shapes of the trial moved with the arm, the
planned grasp without its unknown offset. An edge counts as found with the rate seen in the trial for its kind (inner edge, edge at the rim of a face, sticker
seen too flat: never), not at all if any part of it is covered. The lens and light are those of the trial.
  python step20_forecast.py A|B     (B: writes both sets together as well)      results_step20_forecast.json"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step18_render_plan as P  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step19_accept as AC  # noqa: E402
import step19_arm as A  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
import step20_trial_look as L  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402

RATE = {"inner": 57 / 61, "rim": 30 / 44}                                 # trial, nominal sensor (results_step20_trial_look.json)
SIGMA = 0.10                                                             # px, spread of the found, uncovered edges in the trial (0.055-0.149)
RESPONSE = 0.75                                                          # measured response of the native finder in step 19
STATE = HERE / "out" / "step20_forecast_state.npz"


def frames(arm: A.Arm, q) -> list:
    """World frame of link_base, link1-7 and the gripper."""
    (R, t), _ = arm.fk(q)
    Rj, tj = arm.base
    out = [(Rj, tj)]
    for (Rl, tl), a in zip(arm.links, q):
        c, s = np.cos(a), np.sin(a)
        tj, Rj = Rj @ tl + tj, Rj @ Rl @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        out.append((Rj, tj))
    return [*out, (R, t)]


def movable(arm, z, q0):
    """[(vertices in the frame it moves with, triangles, frame index or -1 for what stands still)] of the trial's robot shapes."""
    f0, out = frames(arm, q0), []
    links = ["link_base", *A.CHAIN]
    for i, name in enumerate(z["name"]):
        V = z["vert"][z["vert_start"][i]:z["vert_start"][i + 1]].astype(float) @ z["mat"][0, i].T + z["pos"][0, i]
        F = z["face"][z["face_start"][i]:z["face_start"][i + 1]]
        body = str(name).split("/")[0]
        k = -1 if body.startswith("B_") or body == "stand" else links.index(body) if body in links else 8
        if k >= 0:
            V = (V - f0[k][1]) @ f0[k][0]
        out.append((V, F, k))
    return out


def one_pose(cams, shapes, fr, Rc, tc, cfg):
    """Per camera: (expected, found rate per edge, Jacobian rows, free, flat)."""
    out = []
    W = [(V if k < 0 else V @ fr[k][0].T + fr[k][1], F) for V, F, k in shapes]
    for c in cams:
        e = EP.edge_points(c, SC.DESIGN, Rc, tc, cfg.edges)
        if e is None:
            out.append(None)
            continue
        mid = c.project(tc[None])[0][0]
        reach = float(np.linalg.norm(c.project(EP.cube_corners(SC.DESIGN, Rc, tc))[0] - mid, axis=1).max())
        T = []
        for V, F in W:
            p, d = c.project(V)
            p, d = p[F], d[F]
            T.append(V[F][(d > 0.02).all(1) & (p.max(1) > mid - reach).all(1) & (p.min(1) < mid + reach).all(1)])
        T = np.concatenate(T)
        cen, _, a1, a2 = EP.place(SC.DESIGN, Rc, tc)
        f = e["facelet"]
        o = (e["X"] - cen[f]) / SC.DESIGN.sticker_half
        along = np.where((np.abs((o * a1[f]).sum(1)) > 0.5)[:, None], a2[f], a1[f])
        pts = [e["X"] + 0.35 * 0.013 * u * along + v * o for u, v in ((0, 0.0), (-1, -0.0025), (1, -0.0025), (-1, 0.002), (1, 0.002))]
        free = np.ones(len(f), bool)
        for x in pts:
            free[free] = L.first_hit(c.pos, x[free], T) < 0
        T2 = np.stack([-e["n"][:, 1], e["n"][:, 0]], 1)
        known = (np.abs(T2 @ e["n"].T) * (f[:, None] == f[None])).max(1) > 0.3
        side = ((cen[f] - tc) * o).sum(1)
        rate = np.where(free & known, np.where(side > 0.5 * SC.DESIGN.pitch, RATE["rim"], RATE["inner"]), 0.0)
        out.append((rate, free, known, e))
    return out


def main() -> None:
    which = sys.argv[1]
    cfg, arm = AC.config("d3"), A.Arm()
    lab = json.loads((HERE / "out/step18_T_p0_labels.json").read_text())
    cams = [Camera.from_dict(c) for c in lab["cameras"]]
    z = np.load(HERE / "out/step18_T_p0_robot_labels.npz")
    shapes = movable(arm, z, np.array(lab["states"][0]["joints_A"]))
    reach = json.loads((HERE / "results_step19_reach.json").read_text())["poses"]
    d = json.loads((HERE / "out/step18_T_p0_inputs.json").read_text())["nominal_cube_in_gripper"]
    Rgt, tgt = np.array(d["R"]), np.array(d["t"])
    n, D = P.N_POSES, 42
    rows, H = np.zeros((n, 4, 5)), np.zeros((n, D, D))
    for k, r in enumerate(reach[f"R1/{P.R1_SEEDS['AB'.index(which)]}"]):
        fr = frames(arm, np.array(r["q"]))
        Rg, tg = fr[-1]
        for i, x in enumerate(one_pose(cams, shapes, fr, Rg @ Rgt, Rg @ tgt + tg, cfg)):
            if x is None:
                continue
            rate, free, known, e = x
            rows[k, i] = len(rate), rate.sum(), free.sum(), (free & ~known).sum(), 0
            J = np.zeros((len(rate), D))
            J[:, 9 * i:9 * i + 7], J[:, 9 * i + 7:9 * i + 9] = EP._cam_jac(cams[i], e["X"], e["n"]), e["n"]
            Jg = EP._point_jac(cams[i], e["X"], e["n"]) @ Rg
            J[:, -6:-3], J[:, -3:] = Jg, np.cross((e["X"] - tg) @ Rg - tgt, Jg)
            H[k] += J.T @ (rate[:, None] * J)
    old = dict(np.load(STATE)) if STATE.exists() else {}
    np.savez(STATE, **{**old, f"rows_{which}": rows, f"H_{which}": H})
    old = dict(np.load(STATE))
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 20), forecast from planned poses and the trial's rates; no picture of set A or B", "rates": RATE, "sigma_px": SIGMA}
    lines = np.array(cfg.lines[:5])
    for name, sets in (("A", "A"), ("B", "B"), ("A+B", "AB")):
        if any(f"rows_{s}" not in old for s in sets):
            continue
        R, Hs = np.concatenate([old[f"rows_{s}"] for s in sets]), np.concatenate([old[f"H_{s}"] for s in sets])
        share = R[..., 1] / np.maximum(R[..., 0], 1)
        med = np.median(share, 0)
        usable = ((R[..., 1] >= cfg.min_points) & (share >= cfg.bad_share * med)).sum(0)
        res = {"share_median": med.round(3).tolist(), "limit_share": cfg.min_share, "usable_images": usable.tolist(), "found_median": np.median(R[..., 1], 0).round(1).tolist(),
               "free_share_mean": (R[..., 2].sum(0) / R[..., 0].sum(0)).round(3).tolist(), "flat_of_free": (R[..., 3].sum(0) / R[..., 2].sum(0)).round(3).tolist(),
               "bad_share_of_images": round(float((share < cfg.bad_share * med).mean()), 3), "images_without_any_edge": (R[..., 1] < 1).sum(0).tolist()}
        S = Hs.sum(0) / SIGMA ** 2
        s = 1 / np.sqrt(np.diag(S))
        C = np.linalg.inv(S * s[:, None] * s[None]) * s[:, None] * s[None] / RESPONSE ** 1
        per = []
        for i in range(4):
            q = np.sqrt(np.diag(C)[9 * i:9 * i + 9])
            per.append([np.degrees(np.hypot(q[0], q[1])), np.degrees(q[2]), 1e3 * np.linalg.norm(q[3:6]), np.hypot(q[7], q[8]), 100 * q[6]])
        res["two_sd_over_line"] = (2 * np.array(per) / lines).round(2).tolist()
        res["two_sd_over_line_worst"] = round(float((2 * np.array(per) / lines).max()), 2)
        out[name] = res
        print(name, json.dumps(res))
    (HERE / "results_step20_forecast.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
