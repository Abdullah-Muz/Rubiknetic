"""D47 step 20 (DEVELOPMENT; UNSCORED): R1 against its labels, SCORING SIDE. STEP20_R1_PROTOCOL.md sections 4 to 6. No MuJoCo.
Opens the labels only after the final verdict exists (set A accepted, or sets A and B fitted together). Reads the finished S1 result and
never writes to it; nothing here is imported by the fit. A refused fit is scored too.

  python step20_score_r1.py [nominal|none]        writes results_step20_r1_score_<level>.json; ``none`` is a description only
  python step20_score_r1.py R1b                   the second try with 160 poses: results_step21_r1b_score_nominal.json"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step17_estimate as S  # noqa: E402  (sizes only; its guard is not installed on the scoring side)
import step19_rigs as R  # noqa: E402
import step20_pictures as PI  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign, place  # noqa: E402

DESIGN = CubeDesign(**S.SIZES)
LINES = {"across_axis_deg": 0.25, "roll_deg": 0.5, "position_mm": 1.0, "principal_point_px": 2.0, "focal_pct": 0.5, "cube_mm": 0.35, "edge_residual_px": 0.5,
         "sticker_mean_shift_px": 3.0, "sticker_residual_px": 0.5, "silhouette_p99_px": 2.0}
FACING = 0.25                    # stickers seen at a flatter angle do not count, as in step 9
NEAR = 1.5                       # near the cube: this times the largest projected corner distance


# ------------------------------------------------------------------------------------------- what may be opened
def final_parts(out: Path, run: str = "R1") -> list[int]:
    """The parts of the final verdict, or SystemExit while the labels have to stay closed."""
    if run == "R1b":                                                     # one set, one fit (STEP21)
        if not (out / "step18_s1_R1b_p0+1+2+3_nominal.json").exists():
            raise SystemExit("labels stay closed: the 160 poses of R1b have not been fitted")
        return [0, 1, 2, 3]
    if run == "R5":                                                      # 80 poses, one verdict (STEP23); the pictures shown again are part 2
        if not (out / "step18_s1_R5_p0+1_nominal.json").exists():
            raise SystemExit("labels stay closed: R5 has no verdict")
        return [0, 1]
    a, ab = out / "step18_s1_R1_p0_nominal.json", out / "step18_s1_R1_p0+1_nominal.json"
    if not a.exists():
        raise SystemExit("labels stay closed: set A has not been fitted")
    status = json.loads(a.read_text(encoding="utf-8"))["status"]
    if status == "CALIBRATED":
        if ab.exists():
            raise SystemExit("set A was accepted, yet a joint fit exists: this breaks the protocol")
        return [0]
    if not ab.exists():
        raise SystemExit("labels stay closed: set A was refused and the joint fit of A and B is not made")
    return [0, 1]


# ------------------------------------------------------------------------------------------- the two added lines
def sticker_shift(est: Camera, lab: Camera, R_c, t_c) -> tuple[float, float]:
    """(length of the mean shift, largest rest after removing it) in px of the sticker centres that face the label camera."""
    cen, nor, _, _ = place(DESIGN, R_c, t_c)
    v = lab.pos - cen
    front = (nor * v).sum(1) / np.linalg.norm(v, axis=1) >= FACING
    d = est.project(cen[front])[0] - lab.project(cen[front])[0]
    mu = d.mean(0)
    return float(np.linalg.norm(mu)), float(np.linalg.norm(d - mu, axis=1).max())


class Shape:
    """One drawn robot shape in its own frame: vertices (equal ones merged), triangle normals, and for every edge its two triangles (-1: none)."""

    def __init__(self, V: np.ndarray, F: np.ndarray):
        _, first, inv = np.unique(np.round(V, 7), axis=0, return_index=True, return_inverse=True)
        self.V, F = V[first], np.asarray(inv).reshape(-1)[F]
        n = np.cross(self.V[F[:, 1]] - self.V[F[:, 0]], self.V[F[:, 2]] - self.V[F[:, 0]])
        area = np.linalg.norm(n, axis=1)
        keep = area > 1e-14                                               # flat triangles have no side
        F, self.n, self.c = F[keep], n[keep] / area[keep][:, None], self.V[F[keep][:, 0]]
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        tri = np.tile(np.arange(len(F)), 3)
        o = np.lexsort((tri, e[:, 1], e[:, 0]))
        e, tri = e[o], tri[o]
        start = np.flatnonzero(np.r_[True, (np.diff(e, axis=0) != 0).any(1)])
        n_tri = np.diff(np.r_[start, len(e)])
        self.E = e[start]
        self.T = np.c_[tri[start], np.where(n_tri >= 2, tri[np.minimum(start + 1, len(tri) - 1)], -1)]
        self.centre = self.V.mean(0)
        self.radius = float(np.linalg.norm(self.V - self.centre, axis=1).max())


def load_shapes(path: Path) -> tuple[list, np.ndarray, np.ndarray]:
    """(shapes, positions (state, shape, 3), rotations (state, shape, 3, 3)) as saved by render_step18.py."""
    z = np.load(path)
    v, f, vs, fs = z["vert"].astype(float), z["face"], z["vert_start"], z["face_start"]
    return [Shape(v[a:b], f[c:d]) for a, b, c, d in zip(vs, vs[1:], fs, fs[1:])], z["pos"].astype(float), z["mat"].astype(float)


def outline_shift(shape: Shape, Rs, ts, est: Camera, lab: Camera, middle, reach: float) -> tuple[np.ndarray, np.ndarray]:
    """Shift (px) across the outline edges of one shape within ``reach`` px of ``middle``, and the length (px) each value stands for. An outline edge
    has one triangle that faces the label camera and one that does not. To first order the outline moves exactly as these edges do."""
    none = np.zeros(0), np.zeros(0)
    q, z = lab.project((Rs @ shape.centre + ts)[None])
    if z[0] <= shape.radius:
        if z[0] < -shape.radius:
            return none
    elif np.linalg.norm(q[0] - middle) > reach + 1.2 * lab.f * shape.radius / (z[0] - shape.radius):
        return none
    eye = Rs.T @ (lab.pos - ts)
    face = np.append((shape.n * (eye - shape.c)).sum(1) > 0, False)       # the last entry stands for "no triangle" (open edge)
    a, b = face[shape.T[:, 0]], face[shape.T[:, 1]]
    E = shape.E[np.where(shape.T[:, 1] < 0, True, a != b)]
    if not len(E):
        return none
    A, B = (shape.V[E[:, k]] @ Rs.T + ts for k in (0, 1))
    m = np.linalg.norm(B - A, axis=1)
    val, wt = [], []
    for long, frac in ((False, (0.5,)), (True, tuple((np.arange(20) + 0.5) / 20))):
        k = (m > 4e-3) == long
        if not k.any():
            continue
        a2, a3 = lab.project(A[k])
        b2, b3 = lab.project(B[k])
        d = b2 - a2
        length = np.linalg.norm(d, axis=1)
        ok = (a3 > 0.02) & (b3 > 0.02) & (length > 1e-6)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(length, 1e-12)[:, None]
        for x in frac:
            X = A[k] + x * (B[k] - A[k])
            p, _ = lab.project(X)
            s, zs = est.project(X)
            near = ok & (zs > 0.02) & (np.linalg.norm(p - middle, axis=1) <= reach) & (p >= 0).all(1) & (p < [lab.width, lab.height]).all(1)
            val.append(np.abs(((s - p) * nrm).sum(1))[near])
            wt.append(length[near] / len(frac))
    return np.concatenate(val), np.concatenate(wt)


def percentile(v: np.ndarray, w: np.ndarray, q: float) -> float | None:
    if not len(v):
        return None
    o = np.argsort(v)
    c = np.cumsum(w[o])
    return float(v[o][np.searchsorted(c, q / 100 * c[-1], side="left").clip(0, len(v) - 1)])


# ------------------------------------------------------------------------------------------- edges at the true cameras
def edge_scatter(inp: dict, cube_poses: list, lab: list[Camera], cfg) -> list[dict]:
    """Per camera: distance of the measured edge from the true one, and the part of it that repeats from pose to pose at the same sticker edge."""
    out = []
    for i, c in enumerate(lab):
        rows = []
        for k, (Rc, tc) in enumerate(cube_poses):
            im = inp["images"][k][i]
            e = EP.edge_points(im.camera(c), DESIGN, Rc, tc, cfg)
            if e is None:
                continue
            x, ok = im.measure(e, cfg.ranges_px[-1], cfg, None)
            q = (e["X"] - tc) @ Rc - DESIGN.facelet_frames()[0][e["facelet"]]
            j = np.abs(q).argmax(1)
            rows.append(np.c_[np.full(len(x), k), e["facelet"] * 6 + 2 * j + (q[np.arange(len(q)), j] > 0), x, ok])
        if not rows:
            out.append({"found": 0.0})
            continue
        r = np.concatenate(rows)
        y = r[r[:, 3] > 0]
        d = {"found": round(float(r[:, 3].mean()), 3)}
        if len(y) > 20:
            v = y[:, 2]
            d.update(mean_px=round(float(v.mean()), 3), sd_px=round(float(v.std()), 3), spread_px=round(float(1.4826 * np.median(np.abs(v - np.median(v)))), 3))
            g = [y[y[:, 1] == s, 2] for s in np.unique(y[:, 1])]
            g = [x for x in g if len(x) >= 5]
            if len(g) >= 3:
                between = np.var([x.mean() for x in g], ddof=1) - np.mean([x.var(ddof=1) / len(x) for x in g])
                d["repeating_sd_px"] = round(float(np.sqrt(max(between, 0.0))), 3)
        out.append(d)
    return out


# ------------------------------------------------------------------------------------------- score
def camera_errors(e: Camera, c: Camera) -> list[float]:
    """[deg across the axis, deg roll, mm, px, % focal length] without any rounding."""
    B, Be = (np.stack([x.right, x.up, x.forward], 1) for x in (c, e))
    M = B.T @ Be
    axis = np.degrees(np.arctan2(np.linalg.norm(np.cross(c.forward, e.forward)), c.forward @ e.forward))
    return [float(axis), abs(float(np.degrees(np.arctan2(M[1, 0] - M[0, 1], M[0, 0] + M[1, 1])))), 1e3 * float(np.linalg.norm(e.pos - c.pos)),
            float(np.hypot(e.cx - c.cx, e.cy - c.cy)), 100 * abs(float(e.f / c.f - 1))]


def score(level: str = "nominal", out: Path = HERE / "out", exposure: float = R.GAIN, run: str = "R1") -> dict:
    parts = final_parts(out, run)
    path = out / f"step18_s1_{run}_p{'+'.join(map(str, parts))}_{level}.json"
    if not path.exists():
        raise SystemExit(f"no {level} result for the parts of the final verdict")
    raw = path.read_bytes()
    res = json.loads(raw)
    g = res["diagnostics"]
    # ---- from here on the labels are open
    lab, poses, grip, shapes = None, [], None, None
    for p in parts:
        d = json.loads((out / f"step18_{run}_p{p}_labels.json").read_text(encoding="utf-8"))
        c = [Camera.from_dict(x) for x in d["cameras"]]
        if lab is not None and any(np.linalg.norm(x.pos - y.pos) > 1e-9 for x, y in zip(c, lab)):
            raise SystemExit("the sets do not have the same cameras")
        lab = c
        poses += [(np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"])) for s in d["states"]]
        q = [(np.array(s["cube_in_gripper"]["R"]), np.array(s["cube_in_gripper"]["t"])) for s in d["states"]]
        grip = grip or q[0]
        if any(np.linalg.norm(t - grip[1]) > 1e-6 or np.abs(Rq - grip[0]).max() > 1e-6 for Rq, t in q):
            raise SystemExit("the cube is not at one place in the gripper")
    r = {"status": "UNSCORED DEVELOPMENT (D47 step 20)", "level": level, "decides": level == "nominal", "parts": parts, "s1_file_sha256": hashlib.sha256(raw).hexdigest(),
         "d3": res["status"], "reasons": res["reasons"], "lines": LINES}
    cams = res["cams"] or g.get("rejected_cams")
    if not cams:
        r.update(good=None, meaning=meaning(res["status"], None))
        return r
    cams = [Camera.from_dict(c) for c in cams]
    per = np.array([camera_errors(a, b) for a, b in zip(cams, lab)])
    v = dict(zip(("across_axis_deg", "roll_deg", "position_mm", "principal_point_px", "focal_pct"), per.max(0).tolist()))
    v.update(cube_mm=max(1e3 * R.S17.cube_shift_by_calibration(cams, lab, R.SY.R_CUBE0, R.SY.T0 + o)[0] for o in R.RF.CHECK_OFFSETS),
             edge_residual_px=g.get("rms_px_unrounded", g["rms_px"]))
    sh = np.array([[sticker_shift(a, b, *P) for P in poses] for a, b in zip(cams, lab)])                  # (camera, pose, 2)
    v.update(sticker_mean_shift_px=float(sh[..., 0].max()), sticker_residual_px=float(sh[..., 1].max()))
    sil, acc = [], [([], []) for _ in lab]
    for n, p in enumerate(parts):
        f = out / f"step18_{run}_p{p}_robot_labels.npz"
        if not f.exists():
            acc = None
            break
        shapes, pos, mat = load_shapes(f)
        for k in range(len(pos)):
            Rc, tc = poses[n * PI.N_POSES + k]
            for i, (a, b) in enumerate(zip(cams, lab)):
                mid = b.project(tc[None])[0][0]
                reach = NEAR * float(np.linalg.norm(b.project(EP.cube_corners(DESIGN, Rc, tc))[0] - mid, axis=1).max())
                for s, ps, ms in zip(shapes, pos[k], mat[k]):
                    x, w = outline_shift(s, ms, ps, a, b, mid, reach)
                    acc[i][0].append(x)
                    acc[i][1].append(w)
    if acc is not None:
        sil = [percentile(np.concatenate(x), np.concatenate(w), 99) for x, w in acc]
    v["silhouette_p99_px"] = None if not sil or None in sil else max(sil)
    inside = {k: None if v[k] is None else bool(v[k] <= lim) for k, lim in LINES.items()}
    good = None if None in inside.values() and False not in inside.values() else all(inside.values())
    # compared without rounding (STEP20 section 9.7); "values" is for reading
    r.update(values={k: None if x is None else round(x, 4) for k, x in v.items()}, inside=inside, good=good, meaning=meaning(res["status"], good), per_camera=per.round(4).tolist(),
             silhouette_p99_per_camera=[None if x is None else round(x, 3) for x in sil],
             sticker_shift_per_camera=sh.max(1).round(3).tolist())
    sd = np.array(g["sd_per_camera"], float)
    z = per / np.maximum(sd, 1e-9)
    r["errors_in_sd"] = {"per_camera": z.round(2).tolist(), "of": int(z.size), "beyond_2": int((z > 2).sum()), "beyond_3": int((z > 3).sum())}
    Rf, tf = np.array(g["target"]["R"]), np.array(g["target"]["t"])
    r["code"], r["pictures_sha256"] = res.get("code"), res.get("pictures_sha256")
    r["cube_in_gripper_error"] = {"mm": round(1e3 * float(np.linalg.norm(tf - grip[1])), 4), "deg": round(R.S17.angle(Rf @ grip[0].T), 4)}
    import step19_accept as AC
    inp = PI.load(run, parts, level, exposure, out)
    r["edges_at_true_cameras"] = edge_scatter(inp, poses, lab, AC.config("d3").edges)
    return r


def meaning(status: str, good) -> str:
    if status == "CALIBRATED":
        return {True: "accepted and good: S1 worked once, on the design rig, in simulation; no rate follows",
                False: "accepted but NOT good: d3 is not safe on rendered images; the file is not used",
                None: "accepted, but not every line could be measured: S1 is not passed yet"}[good]
    return {True: "refused although the fit was good: S1 not passed", False: "refused, and the fit was not good: S1 not passed",
            None: "refused, and there is no complete score: S1 not passed"}[good]


def save(r: dict, f: Path) -> None:
    """Whole file or no file; a number that is no number is an error here, not later."""
    text = json.dumps(r, allow_nan=False)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, f)


def main() -> None:
    run = "R1b" if sys.argv[1:] == ["R1b"] else "R1"
    level = sys.argv[1] if len(sys.argv) > 1 and run == "R1" else "nominal"
    f = HERE / ("results_step21_r1b_score_nominal.json" if run == "R1b" else f"results_step20_r1_score_{level}.json")
    if f.exists():
        raise SystemExit("scored already")
    r = score(level, run=run)
    if run == "R1b":
        r["second_try"] = "R1 (80 random poses) was refused by d3 before; number and kind of these 160 poses were chosen after that result was seen"
    save(r, f)
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
