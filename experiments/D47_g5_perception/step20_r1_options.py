"""D47 step 20, AFTER R1 was scored (DEVELOPMENT; `INFERENCE`, no render): what would other poses, no stand, or a finder that uses more edges do to the uncertainty of
camera 3? The forecast of step20_forecast.py for all 80 planned poses, edge by edge, with covering by the stand kept apart. Its numbers were too small for R1; every
variant is therefore multiplied by the factor between d3's own s.d. and the forecast for the 80 poses of R1.
  python step20_r1_options.py A | B     geometry of one set (about 2 minutes, kept in out/)
  python step20_r1_options.py show      the table; writes results_step20_r1_options.json"""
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
import step19_accept as AC  # noqa: E402
import step19_arm as A  # noqa: E402
import step20_forecast as FC  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402

LINES = np.array([0.25, 0.5, 1.0, 2.0, 0.5])
FULL = {"inner": 57 / 61, "rim": 30 / 44, "flat": 0.0}


def geometry(which: str) -> None:
    cfg, arm = AC.config("d3"), A.Arm()
    lab = json.loads((HERE / "out/step18_T_p0_labels.json").read_text())
    cams = [Camera.from_dict(c) for c in lab["cameras"]]
    z = np.load(HERE / "out/step18_T_p0_robot_labels.npz")
    shapes = FC.movable(arm, z, np.array(lab["states"][0]["joints_A"]))
    stand = [s for s, n in zip(shapes, z["name"]) if str(n).startswith("stand")]
    rest = [s for s, n in zip(shapes, z["name"]) if not str(n).startswith("stand")]
    assert len(stand) == 1
    d = json.loads((HERE / "out/step18_T_p0_inputs.json").read_text())["nominal_cube_in_gripper"]
    Rgt, tgt = np.array(d["R"]), np.array(d["t"])
    rows = []
    for k, r in enumerate(json.loads((HERE / "results_step19_reach.json").read_text())["poses"][f"R1/{P.R1_SEEDS['AB'.index(which)]}"]):
        fr = FC.frames(arm, np.array(r["q"]))
        Rg, tg = fr[-1]
        Rc, tc = Rg @ Rgt, Rg @ tgt + tg
        for i, (x, y) in enumerate(zip(FC.one_pose(cams, rest, fr, Rc, tc, cfg), FC.one_pose(cams, stand, fr, Rc, tc, cfg))):
            if x is None:
                continue
            _, free, known, e = x
            cen = EP.place(SC.DESIGN, Rc, tc)[0][e["facelet"]]
            rim = ((cen - tc) * (e["X"] - cen)).sum(1) / SC.DESIGN.sticker_half > 0.5 * SC.DESIGN.pitch
            J = np.zeros((len(free), 42))
            J[:, 9 * i:9 * i + 7], J[:, 9 * i + 7:9 * i + 9] = EP._cam_jac(cams[i], e["X"], e["n"]), e["n"]
            Jg = EP._point_jac(cams[i], e["X"], e["n"]) @ Rg
            J[:, 36:39], J[:, 39:] = Jg, np.cross((e["X"] - tg) @ Rg - tgt, Jg)
            rows.append(np.c_[np.full(len(free), k), np.full(len(free), i), free, y[1], known, rim, J])
    np.savez_compressed(HERE / f"out/step20_options_state_{which}.npz", rows=np.concatenate(rows).astype(np.float32))
    print(which, "kept")


def two_sd(H: np.ndarray) -> np.ndarray:
    """Two s.d. over the line, per camera and value, by the forecast's formula."""
    H = H / FC.SIGMA ** 2
    s = 1 / np.sqrt(np.diag(H))
    C = np.linalg.inv(H * s[:, None] * s[None]) * s[:, None] * s[None] / FC.RESPONSE
    out = []
    for i in range(4):
        q = np.sqrt(np.diag(C)[9 * i:9 * i + 9])
        out.append([np.degrees(np.hypot(q[0], q[1])), np.degrees(q[2]), 1e3 * np.linalg.norm(q[3:6]), np.hypot(q[7], q[8]), 100 * q[6]])
    return 2 * np.array(out) / LINES


def show() -> None:
    a, b = (np.load(HERE / f"out/step20_options_state_{w}.npz")["rows"].astype(float) for w in "AB")
    b[:, 0] += 40
    r = np.concatenate([a, b])
    k, i, rest, stand, known, rim, J = r[:, 0].astype(int), r[:, 1].astype(int), r[:, 2] > 0, r[:, 3] > 0, r[:, 4] > 0, r[:, 5] > 0, r[:, 6:]
    real = 2 * np.array(json.loads((HERE / "out/step18_s1_R1_p0+1_nominal.json").read_text())["diagnostics"]["sd_per_camera"]) / LINES

    def rate(kind=FULL, stand_there=True):
        free = rest & (stand if stand_there else True)
        return np.where(~free, 0.0, np.where(~known, kind["flat"], np.where(rim, kind["rim"], kind["inner"])))

    def info(w, poses=None, times=1.0):
        m = np.ones(len(k), bool) if poses is None else np.isin(k, poses)
        return times * J[m].T @ (w[m][:, None] * J[m])
    w0 = rate()
    seen = np.array([w0[(k == p) & (i == 3)].sum() for p in range(80)])
    good = np.argsort(-seen)[:40]
    d4 = {"inner": 0.95, "rim": 0.90, "flat": 0.85}                      # assumed for a better finder; the finder of step 17 finds 0.91 of all free points
    base = two_sd(info(w0))
    factor = real / base
    cases = {"R1 as it was, 80 poses": info(w0), "R1's poses, 120": info(w0, None, 1.5), "R1's poses, 160": info(w0, None, 2.0),
             "poses in which camera 3 sees the cube (best half of the 80), 40": info(w0, good), "the same kind of poses, 80": info(w0, good, 2.0),
             "R1's 80 poses, stand taken away": info(rate(stand_there=False)), "R1's 80 poses, better finder (d4)": info(rate(d4)),
             "good poses, 80, better finder": info(rate(d4), good, 2.0), "good poses, 80, stand away": info(rate(stand_there=False), good, 2.0)}
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 20), INFERENCE after R1; no render", "factor_position_per_camera": factor[:, 2].round(2).tolist(),
           "edges_of_camera_3_per_pose": {"all 80, median": round(float(np.median(seen)), 1), "best half, median": round(float(np.median(seen[good])), 1), "poses without any": int((seen < 0.5).sum())}, "cases": {}}
    print(out["factor_position_per_camera"], out["edges_of_camera_3_per_pose"])
    for name, H in cases.items():
        v = two_sd(H) * factor
        out["cases"][name] = {"position_two_sd_mm": v[:, 2].round(2).tolist(), "worst_over_line": round(float(v.max()), 2)}
        print(f"{name:70s} position two s.d. (mm) {v[:, 2].round(2).tolist()}  worst value over its line {v.max():.2f}")
    (HERE / "results_step20_r1_options.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    show() if sys.argv[1] == "show" else geometry(sys.argv[1])
