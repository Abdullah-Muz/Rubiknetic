"""D47 step 20, INDEPENDENT REVIEW (DEVELOPMENT, UNSCORED): the R1 score against made-up calibrations just inside and just outside every line,
and the two added lines against separate implementations. Made-up files only; no MuJoCo, no render.

2026-12-23, by the author of step 20 at the coordinator's request: one line that switched MuJoCo off for the whole test process was removed.
No assertion and no other code was changed."""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial import ConvexHull

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "D47_g5_perception"))
import step18_render_plan as P  # noqa: E402
import step18_synth as SY  # noqa: E402
import step20_score_r1 as SC  # noqa: E402

from rubiknetic.perception.camera import free_camera  # noqa: E402
from rubiknetic.perception.edge_pose import move_camera  # noqa: E402

C0 = np.array([0.5, 0.0, 0.3])
RIG = [free_camera(f"cam{i}", C0, 0.6, az, el, 640, 480, 45.0) for i, (az, el) in enumerate(((60, -30), (270, 15), (240, -60), (30, 15)))]
BOX = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * [0.02, 0.01, 0.03]
_H = ConvexHull(BOX)
TRI = np.array([t if np.cross(BOX[t[1]] - BOX[t[0]], BOX[t[2]] - BOX[t[0]]) @ e[:3] > 0 else t[::-1] for t, e in zip(_H.simplices, _H.equations)])   # outward
OFF = np.array([0.0, 0.035, -0.02])                                     # the box beside the cube, fixed to it


def poses(part=0):
    out = []
    for k in range(40):
        dc, dR = P.arm_target(P.R1_SEEDS[part], "R1", k, 0)
        out.append((dR @ SY.R_CUBE0, C0 + dc))
    return out


def files(out: Path, est, rms=0.1, status="CALIBRATED", box=True, part=0):
    """One set of made-up label files and the S1 result ``est``."""
    ps = poses(part)
    g = {"R": np.eye(3).tolist(), "t": [0, 0, 0.17]}
    (out / f"step18_R1_p{part}_labels.json").write_text(json.dumps({"cameras": [c.to_dict() for c in RIG], "states": [
        {"cube_pose": {"R": R.tolist(), "t": t.tolist()}, "cube_in_gripper": g} for R, t in ps]}))
    if box:
        np.savez(out / f"step18_R1_p{part}_robot_labels.npz", vert=BOX, face=TRI, vert_start=[0, 8], face_start=[0, len(TRI)],
                 pos=np.array([[t + R @ OFF] for R, t in ps]), mat=np.array([[R] for R, _ in ps]), name=np.array(["box"]))
    cams = [c.to_dict() for c in est]
    d = {"rms_px": rms, "sd_per_camera": np.ones((4, 5)).tolist(), "target": g, **({} if status == "CALIBRATED" else {"rejected_cams": cams})}
    (out / "step18_s1_R1_p0_nominal.json").write_text(json.dumps(
        {"status": status, "reasons": [], "cams": cams if status == "CALIBRATED" else None, "diagnostics": d}))


@pytest.fixture(autouse=True)
def no_pictures(monkeypatch):
    monkeypatch.setattr(SC.PI, "load", lambda *a: None)
    monkeypatch.setattr(SC, "edge_scatter", lambda *a: [])


def one(change, i=3):
    return [change(c) if k == i else c for k, c in enumerate(RIG)]


def turn(deg, axis):
    d = np.zeros(7)
    d[axis] = np.radians(deg)
    return lambda c: move_camera(c, d)


def shifted(mm):
    return [replace(c, pos=c.pos + [0, 0, 1e-3 * mm]) for c in RIG]


CASES = {
    "across_axis_deg": (lambda x: one(turn(x, 0)), 0.245, 0.255), "roll_deg": (lambda x: one(turn(x, 2)), -0.49, -0.51),
    "position_mm": (lambda x: one(lambda c: replace(c, pos=c.pos + 1e-3 * x * c.forward)), -0.98, -1.02),
    "principal_point_px": (lambda x: one(lambda c: replace(c, cx=c.cx + 0.6 * x, cy=c.cy - 0.8 * x)), 1.98, 2.02),
    "focal_pct": (lambda x: one(lambda c: replace(c, f=c.f * (1 + x / 100))), -0.49, -0.51), "cube_mm": (shifted, 0.345, 0.355),
    "sticker_mean_shift_px": (lambda x: one(lambda c: replace(c, cx=c.cx - x)), 2.98, 3.02),
}


def test_the_exact_calibration_is_good_and_files_without_shapes_are_not(tmp_path):
    files(tmp_path, RIG)
    r = SC.score("nominal", tmp_path)
    assert r["good"] is True and all(r["inside"].values()) and max(v for k, v in r["values"].items() if k != "edge_residual_px") < 1e-6
    (tmp_path / "step18_R1_p0_robot_labels.npz").unlink()
    r = SC.score("nominal", tmp_path)
    assert r["good"] is None and "not passed" in r["meaning"]


@pytest.mark.parametrize("line", CASES)
def test_each_line_switches_at_its_limit(tmp_path, line):
    make, inside, outside = CASES[line]
    for x, ok in ((inside, True), (outside, False)):
        files(tmp_path, make(x))
        r = SC.score("nominal", tmp_path)
        assert r["inside"][line] is ok, r["values"]
        assert abs(r["values"][line] - abs(x)) < 0.006
        if not ok:
            assert r["good"] is False and "NOT good" in r["meaning"]


def test_edge_residual_and_refused_fit(tmp_path):
    for rms, ok in ((0.499, True), (0.501, False)):
        files(tmp_path, RIG, rms)
        r = SC.score("nominal", tmp_path)
        assert r["inside"]["edge_residual_px"] is ok and r["good"] is ok
    files(tmp_path, one(turn(0.3, 1)), status="NOT_CALIBRATED")
    with pytest.raises(SystemExit, match="closed"):
        SC.score("nominal", tmp_path)


def test_the_worst_camera_decides(tmp_path):
    for i in range(4):
        files(tmp_path, one(lambda c: replace(c, cx=c.cx + 2.5), i))
        r = SC.score("nominal", tmp_path)
        assert r["good"] is False and np.argmax([c[3] for c in r["per_camera"]]) == i


def loop_shift(est, lab, Rc, tc):
    """Mean shift and largest rest, sticker by sticker, from the cube's own dimensions."""
    d = []
    for ax in range(3):
        for s in (-1, 1):
            n = np.zeros(3)
            n[ax] = s
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    x = n * (0.019 + (0.019 - 5e-5) / 2 + 0.0002)
                    x[(ax + 1) % 3], x[(ax + 2) % 3] = 0.019 * a, 0.019 * b
                    X = Rc @ x + tc
                    v = lab.pos - X
                    if (Rc @ n) @ v / np.linalg.norm(v) < 0.25:
                        continue
                    q = []
                    for c in (est, lab):
                        r = X - c.pos
                        q.append(np.array([c.cx + c.f * (r @ c.right) / (r @ c.forward), c.cy - c.f * (r @ c.up) / (r @ c.forward)]))
                    d.append(q[0] - q[1])
    d = np.array(d)
    return np.linalg.norm(d.mean(0)), max(np.linalg.norm(x - d.mean(0)) for x in d)


def test_sticker_lines_against_a_separate_count(tmp_path):
    rng = np.random.default_rng(5)
    est = [move_camera(c, np.r_[rng.normal(size=3) * 2e-3, rng.normal(size=3) * 1e-3, 3e-3]) for c in RIG]
    files(tmp_path, est)
    v = SC.score("nominal", tmp_path)["values"]
    w = np.array([[loop_shift(a, b, *p) for p in poses()] for a, b in zip(est, RIG)]).max((0, 1))
    assert abs(v["sticker_mean_shift_px"] - w[0]) < 2e-2 and abs(v["sticker_residual_px"] - w[1]) < 2e-2


def test_sticker_residual_switches_at_its_limit(tmp_path):
    """Roll makes a rest that grows with the angle: find the angle of 0.5 px with the separate count, then go 2 % inside and outside."""
    f = lambda deg: max(loop_shift(turn(deg, 2)(RIG[2]), RIG[2], *p)[1] for p in poses())  # noqa: E731
    deg = 0.5 / f(0.4) * 0.4
    for x, ok in ((0.98, True), (1.02, False)):
        files(tmp_path, one(turn(x * deg, 2), 2))
        assert SC.score("nominal", tmp_path)["inside"]["sticker_residual_px"] is ok


def hull_shift(est, lab, Rc, tc):
    """[(shift across, length)] of the drawn outline of the box, from the convex hull of its projected corners."""
    X = BOX @ Rc.T + tc + Rc @ OFF
    p, h = lab.project(X)[0], None
    h = ConvexHull(p).vertices
    out = []
    for a, b in zip(h, np.roll(h, -1)):
        d = p[b] - p[a]
        n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
        for s in (np.arange(200) + 0.5) / 200:
            M = X[a] + s * (X[b] - X[a])
            out.append((abs((est.project(M)[0] - lab.project(M)[0]) @ n), np.linalg.norm(d) / 200))
    return np.array(out)


def test_silhouette_against_the_outline_from_the_convex_hull():
    est = [move_camera(c, np.r_[1e-3, -2e-3, 3e-3, 1e-3, 0, 1e-3, 4e-3]) for c in RIG]
    s = SC.Shape(BOX, TRI)
    for a, b in zip(est, RIG):
        for Rc, tc in poses()[:12]:
            v, w = SC.outline_shift(s, Rc, tc + Rc @ OFF, a, b, b.project(tc[None])[0][0], 1e4)
            h = hull_shift(a, b, Rc, tc)
            assert abs(w.sum() / h[:, 1].sum() - 1) < 1e-2
            assert abs(SC.percentile(v, w, 99) - SC.percentile(h[:, 0], h[:, 1], 99)) < 0.03


def test_silhouette_switches_at_its_limit(tmp_path):
    lab, ps = RIG[1], poses()

    def p99(dx):
        h = []
        for Rc, tc in ps:                                                # all of this box is near the cube
            h.append(hull_shift(replace(lab, cx=lab.cx + dx), lab, Rc, tc))
        h = np.concatenate(h)
        return SC.percentile(h[:, 0], h[:, 1], 99)
    dx = 2.0 / p99(1.0)
    for x, ok in ((0.97, True), (1.03, False)):
        files(tmp_path, one(lambda c: replace(c, cx=c.cx + x * dx), 1))
        r = SC.score("nominal", tmp_path)
        assert r["inside"]["silhouette_p99_px"] is ok, r["values"]
