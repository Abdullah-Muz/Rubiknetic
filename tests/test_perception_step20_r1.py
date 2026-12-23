"""D47 step 20 (DEVELOPMENT, UNSCORED): R1 decision tree, packed pictures, scoring lines. Made-up files and shapes only; no MuJoCo, no render."""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
D47 = ROOT / "experiments" / "D47_g5_perception"
sys.path.insert(0, str(D47))
import step18_render_plan as P  # noqa: E402
import step18_s1_from_renders as S1  # noqa: E402
import step18_synth as SY  # noqa: E402
import step19_native as NA  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step20_score_r1 as SC  # noqa: E402

from rubiknetic.perception import edge_pose as EP  # noqa: E402

CAMS = SY.true_rig(np.random.default_rng(3))


def verdict(out, parts, status, level="nominal"):
    S1.result_path(out, "R1", parts, level).write_text(json.dumps({"status": status}))


# ------------------------------------------------------------------------------------------- decision tree
def test_fit_order(tmp_path):
    S1.allowed(tmp_path, "R1", [0], "nominal")
    for parts in ([1], [0, 1], [1, 0], [0, 0]):                          # B alone, or both before A was refused
        with pytest.raises(SystemExit):
            S1.allowed(tmp_path, "R1", parts, "nominal")
    verdict(tmp_path, [0], "NOT_CALIBRATED", "none")                     # the noiseless run decides nothing
    with pytest.raises(SystemExit):
        S1.allowed(tmp_path, "R1", [0, 1], "nominal")
    verdict(tmp_path, [0], "NOT_CALIBRATED")
    S1.allowed(tmp_path, "R1", [0, 1], "nominal")
    with pytest.raises(SystemExit, match="once"):
        S1.allowed(tmp_path, "R1", [0], "nominal")
    verdict(tmp_path, [0, 1], "NOT_CALIBRATED")
    with pytest.raises(SystemExit, match="once"):
        S1.allowed(tmp_path, "R1", [0, 1], "nominal")
    verdict(tmp_path, [0], "CALIBRATED")
    with pytest.raises(SystemExit):
        S1.allowed(tmp_path, "R1", [0, 1], "none")


def test_levels_have_their_own_files(tmp_path):
    a, b, c = (S1.result_path(tmp_path, "R1", p, lv) for p, lv in (([0], "none"), ([0], "nominal"), ([0, 1], "nominal")))
    assert len({a, b, c}) == 3


def test_labels_stay_closed_until_the_final_verdict(tmp_path):
    with pytest.raises(SystemExit, match="closed"):
        SC.final_parts(tmp_path)
    verdict(tmp_path, [0], "NOT_CALIBRATED")
    with pytest.raises(SystemExit, match="closed"):
        SC.final_parts(tmp_path)
    verdict(tmp_path, [0, 1], "NOT_CALIBRATED")
    assert SC.final_parts(tmp_path) == [0, 1]
    verdict(tmp_path, [0], "CALIBRATED")
    with pytest.raises(SystemExit, match="breaks"):
        SC.final_parts(tmp_path)
    S1.result_path(tmp_path, "R1", [0, 1], "nominal").unlink()
    assert SC.final_parts(tmp_path) == [0]


def test_set_b_is_rendered_only_after_a_refusal(tmp_path):
    import render_step18 as RS
    for make in (lambda: None, lambda: verdict(tmp_path, [0], "CALIBRATED")):
        make()
        with pytest.raises(SystemExit):
            RS.set_b_allowed(tmp_path)
    verdict(tmp_path, [0], "NOT_CALIBRATED")
    RS.set_b_allowed(tmp_path)
    p = P.plan("R1")
    assert [len([x for x in p if x["part"] == k]) for k in (0, 1)] == [40, 40] and {x["seed"] for x in p} == {34722, 34726}
    a, b = (np.array([P.arm_target(s, "R1", k, 0)[0] for k in range(40)]) for s in P.R1_SEEDS)
    assert np.linalg.norm(a[:, None] - b[None], axis=2).min() > 1e-4     # other poses
    assert "P.grip_offset(P.R1_SEEDS[0] if run == \"R1\"" in (D47 / "render_step18.py").read_text(encoding="utf-8")


def test_calibration_file_for_r3_must_be_r1_nominal(tmp_path):
    import render_step18 as RS
    good = {"made_by": "step18_rig_fit", "settings": "d3", "status": "CALIBRATED", "run": "R1", "parts": [0], "level": "nominal", "cams": [c.to_dict() for c in CAMS]}
    f = tmp_path / "c.json"
    f.write_text(json.dumps(good))
    assert len(RS.load_s1_calibration(str(f))) == 4
    for change in ({"run": "R2"}, {"level": "none"}, {"parts": [1]}, {"settings": "d2"}, {"status": "NOT_CALIBRATED"}):
        f.write_text(json.dumps({**good, **change}))
        with pytest.raises(SystemExit):
            RS.load_s1_calibration(str(f))


# ------------------------------------------------------------------------------------------- no way from the labels to the fit
def test_the_fit_does_not_know_the_scoring_or_the_labels():
    for f in ("step18_s1_from_renders.py", "step20_pictures.py", "step18_rig_fit.py", "step19_native.py", "step19_accept.py"):
        src = (D47 / f).read_text(encoding="utf-8")
        t = ast.parse(src)
        mods = {a.name for n in ast.walk(t) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(t) if isinstance(n, ast.ImportFrom)}
        assert "step20_score_r1" not in mods
        text = {n.value for n in ast.walk(t) if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 80}
        assert not [x for x in text if "labels" in x], f
    code = (f"import sys; sys.path.insert(0, {str(D47)!r}); import step17_estimate as S; S.install_guard()\n"
            "for f in ('step18_R1_p0_labels.json', 'step18_R1_p0_robot_labels.npz', 'calibration.json'):\n"
            "    try: open(f); print('OPENED')\n    except PermissionError: print('blocked')\n")
    r = subprocess.run([sys.executable, "-I", "-B", "-c", code.replace("import sys;", f"import sys; sys.path.insert(0, {str(ROOT / 'src')!r});")], capture_output=True, text=True)
    assert r.stdout.split() == ["blocked"] * 3, r.stdout + r.stderr


# ------------------------------------------------------------------------------------------- pictures
def make_set(out, part, n=PI.N_POSES, exposure=0.4, small=(6, 8, 3)):
    rng = np.random.default_rng(part)
    rgb = rng.integers(0, 255, (4 * n, *small)).astype(np.uint8)
    np.savez_compressed(out / f"step18_R1_p{part}_images.npz", rgb=rgb)
    st = [{"pose": k, "rows": {c: {"e0.4": 4 * k + i} for i, c in enumerate(P.CAMS)}, "exposure": {c: [exposure] for c in P.CAMS},
           "gripper_pose": {"R": np.eye(3).tolist(), "t": [k, part, 0]}} for k in range(n)]
    (out / f"step18_R1_p{part}_inputs.json").write_text(json.dumps({"run": "R1", "part": part, "states": st,
                                                                    "nominal_cube_in_gripper": {"R": np.eye(3).tolist(), "t": [0, 0, 0.17]}}))
    return rgb


def test_pictures_come_back_unchanged_and_in_order(tmp_path):
    a, b = make_set(tmp_path, 0), make_set(tmp_path, 1)
    d = PI.load("R1", [0, 1], "none", 0.4, tmp_path)
    assert len(d["images"]) == len(d["grippers"]) == 80 and d["size"] == (8, 6)
    for k, i in ((0, 0), (39, 3), (40, 0), (79, 2)):
        assert (d["images"][k][i].im == np.concatenate([a, b])[4 * k + i]).all()
    assert d["grippers"][41][1].tolist() == [1, 1, 0]
    x, y = (PI.load("R1", [0], "nominal", 0.4, tmp_path)["images"][3][1].im for _ in range(2))
    assert (x == y).all() and not (x == a[13]).all()                     # one fixed noise draw


def test_wrong_sets_are_refused(tmp_path):
    make_set(tmp_path, 0, n=39)
    with pytest.raises(SystemExit, match="40 poses"):
        PI.load("R1", [0], "none", 0.4, tmp_path)
    make_set(tmp_path, 0, exposure=1.0)
    with pytest.raises(SystemExit, match="exposure"):
        PI.load("R1", [0], "none", 0.4, tmp_path)


def test_a_packed_picture_measures_like_the_plain_one():
    im = SY.cast(CAMS[0], SY.R_CUBE0, SY.T0, SY.R_CUBE0, SY.T0, np.array([0, 0, 1.0]))
    cfg = EP.EdgeConfig(per_edge=1, span=0.0)
    r = []
    for x in (NA.NativeCrop(im), PI.PackedPicture(im)):
        e = EP.edge_points(x.camera(CAMS[0]), SY.DESIGN, SY.R_CUBE0, SY.T0, cfg)
        r.append(x.measure(e, 1.5, cfg))
    assert (r[0][0] == r[1][0]).all() and (r[0][1] == r[1][1]).all() and r[0][1].sum() > 10


# ------------------------------------------------------------------------------------------- the added lines
def test_sticker_shift_of_known_camera_errors():
    c = CAMS[0]
    m, r = SC.sticker_shift(replace(c, cx=c.cx + 3.0, cy=c.cy - 4.0), c, SY.R_CUBE0, SY.T0)
    assert abs(m - 5.0) < 1e-9 and r < 1e-9                              # principal point: a pure shift
    m, r = SC.sticker_shift(EP.move_camera(c, np.r_[0, 0, np.radians(1.0), 0, 0, 0, 0]), c, SY.R_CUBE0, SY.T0)
    assert 0.3 < r < 1.2                                                 # roll of 1 deg: about 0.017 x 45 px at the rim


BOX_V = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
BOX_F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def ball(r=0.02, n=40):
    u, v = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False), np.linspace(0, np.pi, n + 1)
    V = np.array([(r * np.sin(b) * np.cos(a), r * np.sin(b) * np.sin(a), r * np.cos(b)) for b in v for a in u])
    i = lambda b, a: b * 2 * n + a % (2 * n)  # noqa: E731
    F = [t for b in range(n) for a in range(2 * n) for t in ((i(b, a), i(b + 1, a), i(b + 1, a + 1)), (i(b, a), i(b + 1, a + 1), i(b, a + 1)))]
    return V, np.array(F)


def test_outline_edges_of_a_box_and_of_split_triangles():
    s = SC.Shape(0.01 * BOX_V, BOX_F)
    assert len(s.V) == 8 and len(s.E) == 18 and (s.T >= 0).all()
    t = SC.Shape((0.01 * BOX_V)[BOX_F].reshape(-1, 3), np.arange(36).reshape(-1, 3))      # an STL file without shared vertices
    assert len(t.V) == 8 and len(t.E) == 18


@pytest.mark.parametrize("change", ["shift", "focal"])
def test_silhouette_shift_equals_the_drawn_outline(change):
    """A ball: the outline is a circle in the picture. A shifted principal point moves it by 3 |cos|, a longer focal length by the growth."""
    c, s = CAMS[1], SC.Shape(*ball())
    mid = c.project(SY.T0[None])[0][0]
    est = replace(c, cx=c.cx + 3.0) if change == "shift" else replace(c, f=1.05 * c.f)
    v, w = SC.outline_shift(s, np.eye(3), SY.T0, est, c, mid, 200.0)
    z = c.project(SY.T0[None])[1][0]
    circle = 2 * np.pi * c.f * 0.02 / z
    assert abs(w.sum() / circle - 1) < 0.12
    if change == "shift":
        assert abs(SC.percentile(v, w, 99) - 3.0) < 0.05 and abs(SC.percentile(v, w, 50) - 3 * np.cos(np.pi / 4)) < 0.15
    else:                                                                # growth about the picture centre: check against the projection itself
        p = mid - [c.cx, c.cy]
        top = 0.05 * (np.linalg.norm(p) + c.f * 0.02 / z)
        assert abs(SC.percentile(v, w, 100) - top) < 0.08 * top


def test_far_shapes_do_not_count_and_equal_cameras_give_zero():
    s, c = SC.Shape(*ball(n=12)), CAMS[1]
    mid = c.project(SY.T0[None])[0][0]
    v, w = SC.outline_shift(s, np.eye(3), SY.T0 + [0.2, 0, 0], c, c, mid, 60.0)
    assert len(v) == 0
    v, w = SC.outline_shift(s, np.eye(3), SY.T0, c, c, mid, 60.0)
    assert len(v) > 10 and v.max() < 1e-9
    assert SC.percentile(np.zeros(0), np.zeros(0), 99) is None


def test_meaning_names_every_case():
    t = {SC.meaning(a, b) for a in ("CALIBRATED", "NOT_CALIBRATED") for b in (True, False, None)}
    assert len(t) == 6 and "no rate" in SC.meaning("CALIBRATED", True) and all("not passed" in SC.meaning("NOT_CALIBRATED", b) for b in (True, False, None))
