"""D47 step 17, SCORING process (DEVELOPMENT; UNSCORED; protocol STEP17_PROTOCOL.md): compares results_step17_estimates_*
with the labels. The only step-17 code that opens the simulator's camera definition (calibration.json) and the pose labels.
No MuJoCo. Usage: python step17_score.py K|T CONFIG"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
import numpy as np  # noqa: E402

from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402

HERE = Path(__file__).resolve().parent
DESIGN = CubeDesign(pitch=0.019, gap=5e-5, sticker_half=0.0065, sticker_t=0.0002)
FILES = {"s2": ("", None), "s5": ("step5_", "A"), "s6": ("step6_", "F"), "s7": ("step7_", "F"), "s8": ("step8_", "N"),
         "s9": ("step9_", "B"), "s10": ("step10_", "R")}
STREAM = {"s2": (), "s5": (5,), "s6": (6,), "s7": (8,), "s9": (11,), "s10": (12,)}


def small_rotation(rng, deg: float) -> np.ndarray:                       # as render_probe.small_rotation
    ax = rng.normal(size=3)
    ax /= np.linalg.norm(ax)
    return EP.exp_so3(ax * np.radians(deg))


def true_offset(name: str, s: dict) -> tuple[np.ndarray, np.ndarray]:
    """(dt [m], dR) of a scene, rebuilt from the committed stream and checked against the recorded offset and angle."""
    rec = s.get("cube_pose_error_view2") or s.get("cube_pose_error")
    if rec is None or (rec["rot_deg"] == 0 and not any(rec["dt_mm"])):
        return np.zeros(3), np.eye(3)
    rng = np.random.default_rng([47, s["seed"], *STREAM[name]])
    for skip in range(0, 13):                                            # step 6 / 7 draw extra moves first
        r = np.random.default_rng([47, s["seed"], *STREAM[name]])
        if skip:
            r = _after_moves(name, s, r, skip)
            if r is None:
                break
        dt = r.uniform(-1.5e-3, 1.5e-3, 3)
        dR = small_rotation(r, float(r.uniform(0.5, 2.0)))
        ang = np.degrees(np.arccos(np.clip((np.trace(dR) - 1) / 2, -1, 1)))
        if np.allclose((dt * 1e3).round(3), rec["dt_mm"], atol=1.1e-3) and abs(ang - rec["rot_deg"]) < 1e-6:
            return dt, dR
    del rng
    raise ValueError(f"void label: offset of {name}/{s['index']} not reproduced")


def _after_moves(name, s, r, skip):
    """The stream after ``skip`` draws of the extra face turns (rng.integers(18), as committed in render_step6 / 7)."""
    if name not in ("s6", "s7"):
        return None
    r.integers(18, size=skip)
    return r


def angle(R) -> float:
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))


def rotvec(R) -> np.ndarray:
    a = np.radians(angle(R))
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return np.degrees(v / 2 if a < 1e-6 else v * a / (2 * np.sin(a)))


def cube_shift_by_calibration(est: list[Camera], lab: list[Camera], R, t) -> tuple[float, np.ndarray]:
    """U1: the cube's corners projected by the label cameras, then the cube pose that fits them best in the estimated
    cameras; the largest corner displacement (m) of that pose."""
    P0 = EP.cube_corners(DESIGN, R, t)
    uv = [c.project(P0)[0] for c in lab]
    R1, t1 = np.asarray(R, float).copy(), np.asarray(t, float).copy()
    E = [np.array([[1.0, 0.0]]), np.array([[0.0, 1.0]])]
    for _ in range(30):
        X = EP.cube_corners(DESIGN, R1, t1)
        A, b = [], []
        for c, q in zip(est, uv):
            d = q - c.project(X)[0]
            for k in (0, 1):
                J = EP._point_jac(c, X, np.repeat(E[k], 8, 0))
                A.append(np.concatenate([J, np.cross(X - t1, J)], 1))
                b.append(d[:, k])
        x = np.linalg.lstsq(np.concatenate(A), np.concatenate(b), rcond=None)[0]
        t1 = t1 + x[:3]
        R1 = EP.exp_so3(x[3:]) @ R1
    return EP.displacement(DESIGN, R1, t1, R, t), t1 - t


def camera_errors(e: Camera, c: Camera) -> dict:
    B, Be = np.stack([c.right, c.up, c.forward], 1), np.stack([e.right, e.up, e.forward], 1)
    axis = np.degrees(np.arccos(np.clip(c.forward @ e.forward, -1, 1)))
    M = B.T @ Be
    return {"across_axis_deg": round(float(axis), 3), "roll_deg": round(float(np.degrees(np.arctan2(M[1, 0] - M[0, 1], M[0, 0] + M[1, 1]))), 3),
            "pos_mm": round(float(np.linalg.norm(e.pos - c.pos) * 1e3), 2), "f_rel_pct": round(100 * (e.f / c.f - 1), 3)}


def relative_errors(est_true: list[tuple]) -> list[float]:
    """Slip stand-in: for every pair of scenes with the same commanded pose, the largest corner displacement (mm) between
    the estimated and the true change of pose. ``est_true``: [(R_cmd, (R, t) estimated, (R, t) true)]."""
    out = []
    for i, (Ca, (Ra, ta), (Ta, sa)) in enumerate(est_true):
        for Cb, (Rb, tb), (Tb, sb) in est_true[i + 1:]:
            if not np.allclose(Ca, Cb):
                continue
            dRe, dRt = Rb @ Ra.T, Tb @ Ta.T                              # change applied to scene a's true pose
            est = (dRe @ Ta, dRe @ (sa - ta) + tb)
            tru = (dRt @ Ta, sb)
            out.append(EP.displacement(DESIGN, *est, *tru) * 1e3)
    return out


def main() -> None:
    which, name = sys.argv[1], sys.argv[2]
    est = json.loads((HERE / f"results_step17_estimates_{which}_{name}.json").read_text(encoding="utf-8"))
    lab_cams = [Camera.from_dict(d) for d in json.loads((HERE / "calibration.json").read_text(encoding="utf-8"))["cameras"][:4]]
    labels = {}
    for k, (pre, letter) in FILES.items():
        for s in json.loads((HERE / "out" / f"{pre}labels.json").read_text(encoding="utf-8"))["states"]:
            if letter is None or s.get("set") == letter:
                labels[f"{k}/{s['index']}"] = (k, s)
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 17)", "set": which, "config": name, "levels": {}}
    for level, L in est["levels"].items():
        out["levels"][level] = {}
        for cal in ("C-off", "C-all"):
            r = L[cal]
            if r["cams"] is None:
                out["levels"][level][cal] = {"calibration": "failed"}
                continue
            cams = [Camera.from_dict(d) for d in r["cams"]]
            first = next(iter(r["poses"].values()))
            u1, shift = cube_shift_by_calibration(cams, lab_cams, first["R_cmd"], first["t_cmd"])
            rows, triples = {}, []
            for key, p in r["poses"].items():
                k, s = labels[key]
                dt, dR = true_offset(k, s)
                Rc, tc = np.array(p["R_cmd"]), np.array(p["t_cmd"])
                Rt, tt = dR @ Rc, tc + dt
                belief = EP.displacement(DESIGN, Rc, tc, Rt, tt)
                R, t = np.array(p["R"]), np.array(p["t"])
                U, _, Vt = np.linalg.svd(R)
                R = U @ Vt
                if p["ok"]:
                    triples.append((Rc, (R, t), (Rt, tt)))
                rows[key] = {"offset": bool(belief > 0), "condition": s.get("condition"), "ok": p["ok"], "why": p["why"],
                             "disp_mm": round(EP.displacement(DESIGN, R, t, Rt, tt) * 1e3, 3) if p["ok"] else None,
                             "belief_mm": round(belief * 1e3, 3), "dt_err_mm": ((t - tt) * 1e3).round(3).tolist(),
                             "rot_err_deg": rotvec(R @ Rt.T).round(3).tolist(), "n_points": p["n_points"],
                             "rms_px": round(p["rms_px"], 3), "per_camera": p["per_camera"]}
            off, zero = [v for v in rows.values() if v["offset"]], [v for v in rows.values() if not v["offset"]]

            def inside(v, lim=0.7):
                return sum(1 for x in v if x["ok"] and x["disp_mm"] <= lim)

            def med(v):
                return round(float(np.median([x["disp_mm"] if x["ok"] else np.inf for x in v])), 3) if v else None
            zk = [v for v in zero if v["ok"]]
            rel = np.array(relative_errors(triples))
            out["levels"][level][cal] = {
                "U1_corner_shift_mm": round(u1 * 1e3, 3), "U1_centre_shift_mm": (shift * 1e3).round(3).tolist(),
                "U2_cameras": [camera_errors(e, c) for e, c in zip(cams, lab_cams)], "fit_rms_px": round(r["rms_px"], 3),
                "U3_offset_inside": [inside(off), len(off)], "U4_all_inside": [inside(list(rows.values())), len(rows)],
                "U5_median_offset_mm": [med(off), round(float(np.median([v["belief_mm"] for v in off])), 3)],
                "U6_bias_mm": np.mean([v["dt_err_mm"] for v in zk], 0).round(3).tolist() if zk else None,
                "U6_bias_deg": np.mean([v["rot_err_deg"] for v in zk], 0).round(3).tolist() if zk else None,
                "median_all_mm": med(list(rows.values())), "max_all_mm": max((v["disp_mm"] or 0) for v in rows.values()),
                "relative_pairs": len(rel), "relative_mm_median_p95_max": [round(float(x), 3) for x in (np.median(rel), np.percentile(rel, 95), rel.max())],
                "not_converged": [k for k, v in rows.items() if not v["ok"]], "rows": rows}
            o = out["levels"][level][cal]
            print(level, cal, {k: v for k, v in o.items() if k != "rows"})
    (HERE / f"results_step17_score_{which}_{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
