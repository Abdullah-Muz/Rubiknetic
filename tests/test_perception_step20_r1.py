"""D47 step 20 (DEVELOPMENT, UNSCORED): R1 decision tree, packed pictures, scoring lines. Made-up files and shapes only; no MuJoCo, no render."""
from __future__ import annotations

import ast
import hashlib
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
    f, sc = tmp_path / "c.json", tmp_path / "score.json"

    def scored(**kw):
        sc.write_text(json.dumps({"d3": "CALIBRATED", "good": True, "level": "nominal", "decides": True, "s1_file_sha256": hashlib.sha256(f.read_bytes()).hexdigest(), **kw}))
    f.write_text(json.dumps(good))
    with pytest.raises(SystemExit, match="scored good"):                 # no score yet
        RS.load_s1_calibration(str(f), sc)
    scored()
    assert len(RS.load_s1_calibration(str(f), sc)) == 4
    for bad in ({"good": False}, {"good": None}, {"d3": "NOT_CALIBRATED"}, {"level": "none"}, {"decides": False}):
        scored(**bad)
        with pytest.raises(SystemExit, match="scored good"):
            RS.load_s1_calibration(str(f), sc)
    scored(s1_file_sha256="0" * 64)
    with pytest.raises(SystemExit, match="not the calibration file"):
        RS.load_s1_calibration(str(f), sc)
    for change in ({"run": "R2"}, {"level": "none"}, {"parts": [1]}, {"settings": "d2"}, {"status": "NOT_CALIBRATED"}):
        f.write_text(json.dumps({**good, **change}))
        scored()
        with pytest.raises(SystemExit, match="S1|unmoved"):
            RS.load_s1_calibration(str(f), sc)


@pytest.mark.parametrize("run", ["R2", "R3", "R4"])
def test_r2_to_r4_do_not_render_without_a_good_score(run, monkeypatch, tmp_path):
    import render_step18 as RS
    monkeypatch.setattr(P, "refusals", lambda: [])                       # even if everything else allows it
    monkeypatch.setitem(sys.modules, "mujoco", None)                     # an import would be an ImportError, not a SystemExit
    # R1 was scored on 2026-12-24 and refused; its score file must not open the way either
    with pytest.raises(SystemExit, match="scored good"):
        RS.render(run, 0, None)


# ------------------------------------------------------------------------------------------- one verdict, repeats, trial
def test_a_verdict_cannot_be_repeated_even_if_its_file_is_gone(tmp_path):
    S1.note(tmp_path, start=True, run="R1", parts=[0], level="nominal")
    S1.allowed(tmp_path, "R1", [0], "nominal")                           # a start that stopped without a result may be repeated
    S1.note(tmp_path, no_valid_pictures={}, run="R1", parts=[0], level="nominal")
    S1.allowed(tmp_path, "R1", [0], "nominal")
    S1.note(tmp_path, verdict="NOT_CALIBRATED", run="R1", parts=[0], level="nominal")
    with pytest.raises(SystemExit, match="once"):
        S1.allowed(tmp_path, "R1", [0], "nominal")
    S1.allowed(tmp_path, "R1", [0], "none")


def test_bad_pictures_give_no_verdict(tmp_path):
    a = make_set(tmp_path, 0, small=(480, 640, 3), n=1)
    f = PI.load("R1", [0], "none", 0.4, tmp_path, n_poses=1)["facts"]["0"]
    assert f["problems"] == [] and f["pictures"] == 4 and f["sha256"] == hashlib.sha256(a.tobytes()).hexdigest()
    b = a.copy()
    b[1], b[2] = 0, b[0]
    np.savez_compressed(tmp_path / "step18_R1_p0_images.npz", rgb=b)
    p = " ".join(PI.load("R1", [0], "none", 0.4, tmp_path, n_poses=1)["facts"]["0"]["problems"])
    assert "picture 1 is black" in p and "picture 2 is the same as picture 0" in p
    make_set(tmp_path, 0)                                                # 40 poses, but tiny pictures: the program stops without a verdict
    r = subprocess.run([sys.executable, "-B", "-c", f"import sys; sys.path[:0] = [{str(D47)!r}, {str(ROOT / 'src')!r}]; from pathlib import Path; "
                        f"import step18_s1_from_renders as S; S.main(['R1', '0'], Path({str(tmp_path)!r}))"], capture_output=True, text=True)
    assert r.returncode != 0 and "NO VALID PICTURES, this is not a verdict" in r.stderr, r.stderr[-800:]
    assert not S1.result_path(tmp_path, "R1", [0], "nominal").exists() and not [x for x in S1.ledger(tmp_path) if "verdict" in x]
    S1.allowed(tmp_path, "R1", [0], "nominal")


def test_a_repeated_part_must_give_the_same_pictures(tmp_path):
    f, a, b = tmp_path / "log.txt", np.zeros((2, 2, 3), np.uint8), np.ones((2, 2, 3), np.uint8)
    x = P.RenderLog(f)
    x.picture(a)
    x.picture(b)
    x.write(stopped="another runner")
    y = P.RenderLog(f)
    y.picture(a)
    with pytest.raises(SystemExit, match="differs"):
        y.picture(a)
    lines = [json.loads(v) for v in f.read_text().splitlines()]
    assert [v["start"] for v in lines if "start" in v] == [1, 2] and sum("picture" in v for v in lines) == 2


def test_trial_state_is_outside_both_sets_and_cannot_be_fitted(tmp_path):
    (x,) = P.plan("T")
    assert x["seed"] == 34727 and x["seed"] not in P.R1_SEEDS and len(x["frames"]) == 4
    reach = json.loads((D47 / "results_step19_reach.json").read_text())["poses"]
    a = P.arm_target(34727, "R1", 0, reach["T/34727"][0]["attempt"])[0]
    used = [P.arm_target(s, "R1", k, v["attempt"])[0] for s in P.R1_SEEDS for k, v in enumerate(reach[f"R1/{s}"])]
    assert len(used) == 80 and np.linalg.norm(np.array(used) - a, axis=1).min() > 1e-3
    with pytest.raises(SystemExit):
        S1.allowed(tmp_path, "T", [0], "nominal")


@pytest.mark.parametrize("spoil", [None, "flip", "shift", "black"])
def test_trial_check_accepts_a_right_picture_and_refuses_wrong_ones(tmp_path, spoil):
    import step20_made_up as M
    import step20_trial_check as TC
    M.make(tmp_path, 0, "T", 1)
    f = tmp_path / "step18_T_p0_images.npz"
    a = np.load(f)["rgb"]
    a = {None: a, "flip": a[:, ::-1], "shift": np.roll(a, 1, 2), "black": a // 60}[spoil]                       # the second rule, on ray-cast pictures
    np.savez_compressed(f, rgb=a)
    r = TC.check(tmp_path)
    assert r["ok"] is (spoil is None), r
    assert (tmp_path / "step18_T_p0_cam3.png").read_bytes()[:4] == b"\x89PNG"


def test_code_state_names_the_commit_and_changed_files():
    import step20_code_state as CS
    c = CS.code_state()
    assert len(c["commit"]) == 40 and c["files"] > 5 and c["clean"] == (not c["differs"])
    assert CS.blob(b"a\r\nb\n") == CS.blob(b"a\nb\n") == "422c2b7ab3b3c668038da977e4e93a5fc623169c"


def test_values_are_compared_unrounded():
    from dataclasses import replace as rp
    c = CAMS[0]
    e = SC.camera_errors(rp(c, pos=c.pos + 1.0000004e-3 * c.right), c)
    assert e[2] > SC.LINES["position_mm"] and round(e[2], 4) == 1.0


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
