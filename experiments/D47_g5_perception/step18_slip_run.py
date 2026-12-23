"""D47 step 18 part B (DEVELOPMENT; UNSCORED): false-alarm and missed-slip rates of the slip monitor on SYNTHETIC pose sequences, and
the apparent slip caused by a poor calibration when the gripper moves. SCORING SIDE: opens the label cameras for the second part.
The synthetic rates are not evidence that slip detection works on images. Writes results_step18_slip.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
from scipy.spatial.transform import Rotation as Rot  # noqa: E402

import step17_score as S17  # noqa: E402
import step18_synth as SY  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception import slip as SL  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402

N = 20000
MEASURED = (0.24, 0.48)                       # published error of the change of pose, set T, C-off, nominal: median, 95 % (mm)
CFG = SL.SlipConfig()
X0 = EP.cube_corners(SY.DESIGN, np.eye(3), np.zeros(3)) * 1e3


def unit(rng, n):
    v = rng.normal(size=(n, 3))
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def corner_change(dt, dr) -> np.ndarray:
    """Largest corner movement (mm) of poses changed by dt (mm) and rotation vectors dr (deg)."""
    R = Rot.from_rotvec(np.radians(dr)).as_matrix()
    return np.linalg.norm(np.einsum("nij,kj->nki", R, X0) - X0[None] + dt[:, None], axis=2).max(1)


def noise_model() -> dict:
    """Per-axis s.d. of one pose: shape from the set-K scatter about its mean error, size matched to MEASURED (the larger of the
    two factors)."""
    rows = json.loads((HERE / "results_step17_score_K_c2.json").read_text())["levels"]["nominal"]["C-off"]["rows"].values()
    st = np.std([r["dt_err_mm"] for r in rows], 0)
    sr = np.std([r["rot_err_deg"] for r in rows], 0)
    rng = np.random.default_rng([47, 18, 20])
    a, b = rng.normal(size=(2, N, 6))
    c = corner_change((a - b)[:, :3] * st, (a - b)[:, 3:] * sr)
    q = (np.median(c), np.percentile(c, 95))
    k = max(MEASURED[0] / q[0], MEASURED[1] / q[1])
    c2 = corner_change(k * (a - b)[:, :3] * st, k * (a - b)[:, 3:] * sr)
    return {"sd_mm": (k * st).tolist(), "sd_deg": (k * sr).tolist(), "factor_on_set_K": float(k),
            "change_mm_median_p95_max": [float(np.median(c2)), float(np.percentile(c2, 95)), float(c2.max())]}


SETTINGS = {"measured": dict(scale=1.0, gross=0.0, missing=0.0), "twice": dict(scale=2.0, gross=0.0, missing=0.0),
            "gross": dict(scale=1.0, gross=0.02, missing=0.10)}


def draw(rng, nm, s, n):
    """Errors of one pose: (translation mm, rotation vector deg, valid)."""
    t, r = rng.normal(size=(n, 3)) * nm["sd_mm"] * s["scale"], rng.normal(size=(n, 3)) * nm["sd_deg"] * s["scale"]
    g = rng.random(n) < s["gross"]
    t[g] += unit(rng, g.sum()) * rng.uniform(1, 5, (g.sum(), 1))
    r[g] += unit(rng, g.sum()) * rng.uniform(1, 5, (g.sum(), 1))
    return t, r, rng.random(n) >= s["missing"]


def flags(ref, chk, st, sr):
    """Flag and validity of one check point against the reference; slip st (mm), sr (rotation vector deg)."""
    moved = np.linalg.norm(st + chk[0] - ref[0], axis=1)
    dR = Rot.from_rotvec(np.radians(chk[1])) * Rot.from_rotvec(np.radians(sr)) * Rot.from_rotvec(np.radians(ref[1])).inv()
    ok = ref[2] & chk[2]
    return ok & ((moved > CFG.flag_mm) | (np.degrees(dR.magnitude()) > CFG.flag_deg)), ok


def run(rng, nm, s, mm, deg) -> dict:
    """Rates for N grasps: reference, slip, check 1, check 2, handoff. ``mm``, ``deg``: slip sizes (N,)."""
    st, sr = unit(rng, N) * np.asarray(mm)[:, None], unit(rng, N) * np.asarray(deg)[:, None]
    ref, c1, c2 = (draw(rng, nm, s, N) for _ in range(3))
    f1, v1 = flags(ref, c1, st, sr)
    f2, v2 = flags(ref, c2, st, sr)
    return {"flag_first": float(f1.mean()), "no_verdict_first": float((~v1).mean()), "slip_confirmed": float((f1 & f2).mean()),
            "stop_warning_kept": float((f1 | f2).mean()), "stop_if_second_ok_clears": float(((f1 & ~(v2 & ~f2)) | f2).mean())}


def module_agrees(nm) -> int:
    """The same flags from the real module on 500 full sequences with a moving gripper; returns the number of differences."""
    rng = np.random.default_rng([47, 18, 22])
    bad = 0
    for i in range(500):
        n1 = draw(rng, nm, SETTINGS["measured"], 2)
        st, sr = unit(rng, 1)[0] * rng.uniform(0, 4), unit(rng, 1)[0] * rng.uniform(0, 6)
        m = SL.SlipMonitor()
        out = []
        for j in (0, 1):
            Rg, tg = SY.gripper_poses(rng, 1)[0]
            R = Rot.from_rotvec(np.radians(n1[1][j])).as_matrix() @ (Rot.from_rotvec(np.radians(sr)).as_matrix() if j else np.eye(3)) @ SY.R_GT0
            t = SY.T_GT0 + 1e-3 * (n1[0][j] + (st if j else 0))
            out.append(m.update(SL.CheckPoint(0, (Rg, tg), (Rg @ R, Rg @ t + tg), f"{i}/{j}")))
        f, _ = flags(tuple(a[:1] for a in n1), tuple(a[1:] for a in n1), st[None], sr[None])
        bad += bool(f[0]) != out[1].flagged
    return bad


def seen_pose(est, lab, R, t):
    """Pose the estimated cameras give for a cube that the label cameras see at (R, t); as step17_score, with the rotation."""
    P0 = EP.cube_corners(SY.DESIGN, R, t)
    uv = [c.project(P0)[0] for c in lab]
    R1, t1 = np.array(R, float), np.array(t, float)
    for _ in range(30):
        X = EP.cube_corners(SY.DESIGN, R1, t1)
        A, b = [], []
        for c, q in zip(est, uv):
            for k, E in enumerate((np.array([[1.0, 0]]), np.array([[0, 1.0]]))):
                J = EP._point_jac(c, X, np.repeat(E, 8, 0))
                A.append(np.concatenate([J, np.cross(X - t1, J)], 1))
                b.append((q - c.project(X)[0])[:, k])
        x = np.linalg.lstsq(np.concatenate(A), np.concatenate(b), rcond=None)[0]
        t1, R1 = t1 + x[:3], EP.exp_so3(x[3:]) @ R1
    return R1, t1


def apparent_slip() -> dict:
    """No slip, no noise, but the gripper moves between the check points: what the monitor would measure with the step-17
    calibrations."""
    lab = [Camera.from_dict(d) for d in json.loads((HERE / "calibration.json").read_text())["cameras"][:4]]
    est = json.loads((HERE / "results_step17_estimates_K_c2.json").read_text())["levels"]
    rng = np.random.default_rng([47, 18, 23])
    moves = {"5 mm": (5, 0), "20 mm": (20, 0), "60 mm": (60, 0), "10 deg": (0, 10), "25 deg": (0, 25)}
    out = {}
    for level in ("none", "nominal"):
        for cal in ("C-off", "C-all"):
            cams = [Camera.from_dict(d) for d in est[level][cal]["cams"]]
            Rg0, tg0 = SY.RG0, SY.T0 - SY.RG0 @ SY.T_GT0
            a = SL.in_gripper((Rg0, tg0), seen_pose(cams, lab, SY.R_CUBE0, SY.T0))
            row = {}
            for name, (mm, deg) in moves.items():
                v = []
                for _ in range(40):
                    dR = SY.random_rotation(rng, deg) if deg else np.eye(3)
                    c = SY.T0 + unit(rng, 1)[0] * mm * 1e-3
                    g = (dR @ Rg0, c - dR @ Rg0 @ SY.T_GT0)
                    v.append(SL.change(a, SL.in_gripper(g, seen_pose(cams, lab, dR @ SY.R_CUBE0, c))))
                v = np.array(v)
                row[name] = {"moved_mm_median_max": np.round([np.median(v[:, 0]), v[:, 0].max()], 2).tolist(),
                             "turned_deg_median_max": np.round([np.median(v[:, 1]), v[:, 1].max()], 2).tolist(),
                             "flagged": f"{int(((v[:, 0] > CFG.flag_mm) | (v[:, 1] > CFG.flag_deg)).sum())} of 40"}
            out[f"{cal} {level}"] = row
    return out


def main() -> None:
    nm = noise_model()
    res = {"status": "UNSCORED DEVELOPMENT, SYNTHETIC SEQUENCES (D47 step 18)", "n_per_cell": N, "limits": [CFG.flag_mm, CFG.flag_deg],
           "noise": nm, "module_differences_of_500": module_agrees(nm), "rates": {}}
    print(json.dumps(nm), "module differences", res["module_differences_of_500"])
    for si, (name, s) in enumerate(SETTINGS.items()):
        rng = np.random.default_rng([47, 18, 21, si])
        z = np.zeros(N)
        half = rng.random(N) < 0.5
        cells = {"allowed_uniform": (rng.uniform(0, 1, N), rng.uniform(0, 2, N)), "allowed_corner_1mm_2deg": (z + 1, z + 2),
                 "harmful_uniform": (np.where(half, rng.uniform(2, 4, N), rng.uniform(0, 1, N)),
                                     np.where(half, rng.uniform(0, 2, N), rng.uniform(4, 8, N))),
                 "harmful_edge_2mm": (z + 2, z), "harmful_edge_4deg": (z, z + 4)}
        cells |= {f"mm_{x:.2f}": (z + x, z) for x in np.arange(0, 4.01, 0.25)}
        cells |= {f"deg_{x:.1f}": (z, z + x) for x in np.arange(0, 8.01, 0.5)}
        res["rates"][name] = {c: {k: round(v, 5) for k, v in run(rng, nm, s, *q).items()} for c, q in cells.items()}
        for c in list(cells)[:5]:
            print(name, c, res["rates"][name][c])
        print(name, "flag rate by mm ", {c[3:]: round(v["flag_first"], 4) for c, v in res["rates"][name].items() if c[:3] == "mm_"})
        print(name, "flag rate by deg", {c[4:]: round(v["flag_first"], 4) for c, v in res["rates"][name].items() if c[:4] == "deg_"})
    res["apparent_slip_when_gripper_moves"] = apparent_slip()
    print(json.dumps(res["apparent_slip_when_gripper_moves"], indent=0))
    (HERE / "results_step18_slip.json").write_text(json.dumps(res), encoding="utf-8")


if __name__ == "__main__":
    main()
