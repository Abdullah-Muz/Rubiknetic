"""D47 step 2 (UNSCORED; G5 groundwork): kinematic rendering probe of candidate camera placements.

No physics step is taken (mj_forward only: kinematics). Nothing in any model, controller or frozen file is changed;
only in-memory visual fields (light, sticker rgba) are varied, and cameras are MuJoCo free cameras (no model change).

Scene: the frozen G2 two-arm scene (experiments/D18_two_arm_m7/two_arm.py `build`, G2 settings L = 1.0 m, H = 0.30 m,
pad mu 0.8; stickers and visual environment on), posed as docs/paper/figs/render_scene.py does:
  * arm A at the grasp-pose IK stored in the committed scored record E8_scored_g2/results/G2-2/U_s30100.json
    (scene.ik.A.q), gripper at the calibrated 57 mm width (fingertips on the cube's gripped faces);
  * arm B either at its stored grasp-pose IK with the gripper open ("B_grasp_open", as just before a turn grasp) or at
    the model's qpos0 posture ("B_away", a stand-in for B parked away; not a planned posture);
  * stand lowered by its drop;
  * cube: core free joint at the nominal centre, whole-cube orientation = one of 4 lattice rotations of the nominal
    grip orientation (a reorient by the robot would produce these), plus an optional small pose error unknown to the
    estimator; the 26 cubie joints set KINEMATICALLY to a reachable scrambled state (ball joints at the core centre
    take the cubie rotation, centre hinges their quarter turns). This is a real physically-scrambled pose of the
    model's pieces (not a sticker re-colouring, unlike D27), but it is only posed, never simulated.
Scrambles: cube_logic.random_scramble(20, s) for s in 29800-29809 (D27's already-used pilot seeds, reused as
development material; no new seed range is consumed). Visual nuisance draws use np.random.default_rng([47, s]).

Labels (TEST LABELS ONLY; never estimator input), three independent routes that must agree:
  (a) cubie body poses relative to the core -> cube_logic.observe -> GeometricCube -> facelets;
  (b) every sticker geom's world pose -> the facelet slot it now covers, with its design colour;
  (c) the logical expectation: the scramble applied to a solved cube_logic cube.
Calibration for the estimator (calibration.json): the nominal (unjittered) camera models, the cube design constants,
and per state the assumed cube pose (nominal centre, commanded orientation) and the wrist-camera extrinsics from the
arms' forward kinematics (body poses of the gripper bases, i.e. FK of joint angles = robot-encoder information).

Outputs: out/images.npz (estimator input; not committed, regenerated deterministically), out/inputs.json
(estimator input: assumed cube pose, wrist-camera FK), out/labels.json (labels only),
calibration.json, out/timing.json, png/ (a few examples).
Run (WSL, worktree root): MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/render_probe.py
"""
from __future__ import annotations

import json
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "experiments" / "D18_two_arm_m7"))
sys.path.insert(0, str(REPO / "experiments" / "D27_colour_reader"))
import two_arm as TA  # noqa: E402
from common import write_png  # noqa: E402  (D27's stdlib PNG writer, read-only import)

from rubiknetic.cube_logic import GeometricCube, HOME_POSITIONS, observe, random_scramble, to_string  # noqa: E402
from rubiknetic.cube_logic.notation import FACE_NORMAL  # noqa: E402
from rubiknetic.cube_physics.m1_model import cubie_name  # noqa: E402
from rubiknetic.perception import facelets as FL  # noqa: E402
from rubiknetic.perception.camera import free_camera, free_camera_params, look_at, save_calibration  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402

RECORD = REPO / "experiments" / "E8_scored_g2" / "results" / "G2-2" / "U_s30100.json"
W, H = 640, 480
LOOKAT = np.array([0.5, 0.0, 0.30])
DIST = 0.6
FIXED = {"rig_az60_el-30": (60, -30), "rig_az270_el15": (270, 15), "rig_az240_el-60": (240, -60),
         "low_az30_el15": (30, 15)}
WRIST = {"wristA": "xarm_gripper_base_link", "wristB": "B_xarm_gripper_base_link"}
WRIST_OFFSET = {"wristA": np.array([0.0, -0.07, 0.09]), "wristB": np.array([0.0, 0.07, 0.09])}  # world, at grasp
SEEDS = list(range(29800, 29810))


def rot(axis: str, deg: float) -> np.ndarray:
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


ORIENT = {"O0_nominal": np.eye(3), "O1_Ry90": rot("y", 90), "O2_Ry180": rot("y", 180), "O3_Rx90": rot("x", 90)}
# state plan: (orientation, arm B, nuisance condition)
PLAN = [("O0_nominal", "B_grasp_open", "clean"), ("O1_Ry90", "B_away", "clean"),
        ("O2_Ry180", "B_grasp_open", "clean"), ("O3_Rx90", "B_away", "clean"),
        ("O0_nominal", "B_away", "pose_jitter"), ("O3_Rx90", "B_grasp_open", "pose_jitter"),
        ("O1_Ry90", "B_grasp_open", "light_shade"), ("O2_Ry180", "B_away", "light_shade"),
        ("O0_nominal", "B_grasp_open", "all_plus_cam_jitter"), ("O1_Ry90", "B_away", "all_plus_cam_jitter")]


def quat(R: np.ndarray) -> np.ndarray:
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(R, float).ravel())
    return q


def small_rotation(rng, deg: float) -> np.ndarray:
    ax = rng.normal(size=3)
    ax /= np.linalg.norm(ax)
    a = np.radians(deg)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def set_cubies(m, d, g: GeometricCube) -> None:
    for i, home in enumerate(HOME_POSITIONS):
        j = m.joint(cubie_name(home) + "_j")
        adr = m.jnt_qposadr[j.id]
        R = g.rotations[i].astype(float)
        if np.count_nonzero(home) == 1:
            ax = np.array(home, float)
            ang = np.arctan2(0.5 * np.dot(ax, [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]),
                             0.5 * (np.trace(R) - 1))
            d.qpos[adr] = ang
        else:
            d.qpos[adr:adr + 4] = quat(R)


def labels_from_cubies(m, d, pitch: float) -> list[str]:
    core = m.body("core").id
    Rc, pc = d.xmat[core].reshape(3, 3), d.xpos[core]
    pos, rots = [], []
    for home in HOME_POSITIONS:
        b = m.body(cubie_name(home)).id
        Rb = Rc.T @ d.xmat[b].reshape(3, 3)
        rots.append(Rb)
        pos.append(Rb @ np.array(home, float))            # cubie geom sits at home*pitch in its body (origin = core)
    ob = observe(np.array(pos), np.array(rots))
    assert ob.valid, ob.problems
    return FL.from_geometric(ob.cube)


def labels_from_stickers(m, d, design: CubeDesign) -> list[str]:
    core = m.body("core").id
    Rc, pc = d.xmat[core].reshape(3, 3), d.xpos[core]
    hh = (design.pitch - design.gap) / 2 + design.sticker_t / 2
    nf = {v: k for k, v in FACE_NORMAL.items()}
    out = {}
    for home in HOME_POSITIONS:
        for f, n in FACE_NORMAL.items():
            if np.dot(home, n) != 1:
                continue
            gid = m.geom(f"{cubie_name(home)}_st{f}").id
            v = Rc.T @ (d.geom_xpos[gid] - pc)
            ax = Rc.T @ d.geom_xmat[gid].reshape(3, 3)[:, int(np.argmin(m.geom_size[gid]))]
            nn = tuple(int(x) for x in np.round(ax * np.sign(ax @ v)))
            p = tuple(int(x) for x in np.round((v - np.array(nn) * hh) / design.pitch))
            key = (nf[nn], p)
            assert key not in out
            out[key] = f                                   # design colour of this sticker = its home face
    return [out[s] for s in FL.SLOTS]


def main() -> None:
    t_all = time.perf_counter()
    rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # noqa: E731  (MB, Linux)
    timing = {"rss_mb_start": rss()}
    rec = json.loads(RECORD.read_text())
    ikr = rec["scene"]["ik"]
    t0 = time.perf_counter()
    m, p, info, _, _, _ = TA.build(1.0, 0.30, 0.8)
    timing["build_s"] = time.perf_counter() - t0
    timing["rss_mb_after_build"] = rss()
    design = CubeDesign(float(p.pitch), float(p.gap), float(TA.STICKER_HALF), float(TA.STICKER_T))
    fovy = float(m.vis.global_.fovy)
    d = mujoco.MjData(m)
    J = lambda pre: [m.jnt_qposadr[m.joint(pre + j).id] for j in TA.bm.ARM_JOINTS]  # noqa: E731
    G = lambda pre: [m.jnt_qposadr[m.joint(pre + j).id] for j in TA.bm.GRIPPER_JOINTS]  # noqa: E731
    th = float(TA.LY.calib()["theta_at_calib_width_rad"])
    core_adr = m.jnt_qposadr[m.joint("core_free").id]
    mujoco.mj_forward(m, d)
    R_nom = d.xmat[m.body("core").id].reshape(3, 3).copy()
    C0 = np.array(info["cube_centre"], float)
    light0 = (m.light_diffuse.copy(), m.light_dir.copy(), m.light_specular.copy(), m.vis.headlight.diffuse.copy(),
              m.vis.headlight.ambient.copy())
    st_ids = [m.geom(f"{cubie_name(h)}_st{f}").id for h in HOME_POSITIONS for f, n in FACE_NORMAL.items()
              if np.dot(h, n) == 1]
    rgba0 = m.geom_rgba[st_ids].copy()

    def pose_arms(bmode: str) -> None:
        d.qpos[:] = m.qpos0
        d.qpos[J("")] = ikr["A"]["q"]
        d.qpos[G("")] = th
        if bmode == "B_grasp_open":
            d.qpos[J("B_")] = ikr["B"]["q"]
            d.qpos[G("B_")] = 0.0
        d.qpos[m.jnt_qposadr[m.joint("stand_z").id]] = -TA.STAND_DROP

    # wrist mounts: defined once in each gripper-base frame at the nominal grasp pose (A grasping, B at grasp open)
    pose_arms("B_grasp_open")
    d.qpos[core_adr:core_adr + 3] = C0
    mujoco.mj_forward(m, d)
    mounts = {}
    for k, body in WRIST.items():
        b = m.body(body).id
        Rg, pg = d.xmat[b].reshape(3, 3), d.xpos[b]
        cpos = pg + WRIST_OFFSET[k]
        mounts[k] = (Rg.T @ (cpos - pg), Rg.T @ ((C0 - cpos) / np.linalg.norm(C0 - cpos)), Rg.T @ np.array([0, 0, 1.]))

    ren = mujoco.Renderer(m, H, W)
    timing["rss_mb_after_renderer"] = rss()
    cams_nominal = [free_camera(n, LOOKAT, DIST, az, el, W, H, fovy) for n, (az, el) in FIXED.items()]
    names = list(FIXED) + list(WRIST)
    images = np.zeros((len(PLAN), len(names), H, W, 3), np.uint8)
    states, inputs, render_s, gl_check = [], [], [], []
    for si, (seed, (oname, bmode, cond)) in enumerate(zip(SEEDS, PLAN)):
        rng = np.random.default_rng([47, seed])
        scramble = random_scramble(20, seed)
        g = GeometricCube().apply_all(scramble)
        pose_arms(bmode)
        R_cmd = ORIENT[oname] @ R_nom
        dt, dR = np.zeros(3), np.eye(3)
        if cond in ("pose_jitter", "all_plus_cam_jitter"):
            dt = rng.uniform(-1.5e-3, 1.5e-3, 3)
            dR = small_rotation(rng, float(rng.uniform(0.5, 2.0)))
        d.qpos[core_adr:core_adr + 3] = C0 + dt
        d.qpos[core_adr + 3:core_adr + 7] = quat(dR @ R_cmd)
        set_cubies(m, d, g)
        # visual nuisance (in-memory visual fields only)
        m.light_diffuse[:], m.light_dir[:], m.light_specular[:] = light0[0], light0[1], light0[2]
        m.vis.headlight.diffuse[:], m.vis.headlight.ambient[:] = light0[3], light0[4]
        m.geom_rgba[st_ids] = rgba0
        vis = {}
        if cond in ("light_shade", "all_plus_cam_jitter"):
            scale = rng.uniform(0.6, 1.4, m.nlight)
            tint = 1 + rng.uniform(-0.08, 0.08, 3)
            m.light_diffuse[:] = np.clip(light0[0] * scale[:, None] * tint[None], 0, 1)
            for li in range(m.nlight):
                v = small_rotation(rng, float(rng.uniform(5, 20))) @ light0[1][li]
                m.light_dir[li] = v / np.linalg.norm(v)
            hs = rng.uniform(0.6, 1.4)
            m.vis.headlight.diffuse[:] = np.clip(light0[3] * hs, 0, 1)
            shade = np.clip(rgba0[:, :3] * (1 + rng.normal(0, 0.04, (len(st_ids), 3))), 0, 1)
            m.geom_rgba[st_ids, :3] = shade
            vis = {"light_scale": scale.tolist(), "light_tint": tint.tolist(), "headlight_scale": hs,
                   "sticker_shade_rel_sd": 0.04}
        mujoco.mj_forward(m, d)                          # kinematics only; no mj_step anywhere
        truth_a = labels_from_cubies(m, d, design.pitch)
        truth_b = labels_from_stickers(m, d, design)
        truth_c = FL.from_geometric(g)
        assert truth_a == truth_b == truth_c, (seed, "label routes disagree")
        # cameras: fixed (nominal calibration; optionally jittered for rendering only) + wrist (from arm FK)
        cams_cal = list(cams_nominal)
        for k, body in WRIST.items():
            b = m.body(body).id
            Rg, pg = d.xmat[b].reshape(3, 3), d.xpos[b]
            lp, ld, lu = mounts[k]
            pos = Rg @ lp + pg
            cams_cal.append(look_at(k, pos, pos + 0.4 * (Rg @ ld), W, H, fovy))
        cams_render = []
        cam_jit = []
        for c in cams_cal:
            pos, tgt = c.pos.copy(), c.pos + 0.4 * c.forward
            if cond == "all_plus_cam_jitter":
                dp = rng.uniform(-3e-3, 3e-3, 3)
                fwd = small_rotation(rng, 0.5) @ c.forward
                pos, tgt = pos + dp, pos + dp + 0.4 * fwd
                cam_jit.append({"dpos_mm": (dp * 1e3).round(2).tolist(), "rot_deg": 0.5})
            cams_render.append(free_camera_params(pos, tgt))
        for ci, cp in enumerate(cams_render):
            cam = mujoco.MjvCamera()
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            cam.lookat[:] = cp["lookat"]
            cam.distance, cam.azimuth, cam.elevation = cp["distance"], cp["azimuth"], cp["elevation"]
            t1 = time.perf_counter()
            ren.update_scene(d, camera=cam)
            images[si, ci] = ren.render()
            render_s.append({"state": si, "camera": names[ci], "s": time.perf_counter() - t1})
            if si == 0:                                   # renderer camera vs our model (centre of the two eyes)
                e = ren.scene.camera
                pos_gl = 0.5 * (np.array(e[0].pos) + np.array(e[1].pos))
                gl_check.append({"camera": names[ci], "pos_err_mm": float(np.linalg.norm(pos_gl - cams_cal[ci].pos) * 1e3),
                                 "fwd_err_deg": float(np.degrees(np.arccos(np.clip(
                                     np.dot(np.array(e[0].forward), cams_cal[ci].forward), -1, 1))))})
        states.append({"index": si, "seed": seed, "scramble": to_string(scramble), "orientation": oname,
                       "arm_B": bmode, "condition": cond, "truth_facelets": FL.to_string(truth_a),
                       "label_routes_agree": True, "cube_pose_error": {"dt_mm": (dt * 1e3).round(3).tolist(),
                       "rot_deg": float(np.degrees(np.arccos(np.clip((np.trace(dR) - 1) / 2, -1, 1))))},
                       "visual": vis, "camera_jitter": cam_jit})
        inputs.append({"index": si, "assumed_cube_pose": {"R": R_cmd.tolist(), "t": C0.tolist()},
                       "wrist_cameras_fk": [c.to_dict() for c in cams_cal[len(FIXED):]]})
        print(si, seed, oname, bmode, cond, "labels ok", flush=True)

    # projection check (labels only): segmentation centroids of stickers vs projected centres, state 0, unjittered
    seg = mujoco.Renderer(m, H, W)
    seg.enable_segmentation_rendering()
    # robots hidden for this check only (geom group 5 not drawn), so occlusion does not bias sticker centroids
    robot_roots = {m.body("link_base").id, m.body("B_link_base").id}
    robot_geoms = [k for k in range(m.ngeom) if m.body_rootid[m.geom_bodyid[k]] in robot_roots]
    group0 = m.geom_group[robot_geoms].copy()
    m.geom_group[robot_geoms] = 5
    opt = mujoco.MjvOption()
    for gi in range(6):
        opt.geomgroup[gi] = 1 if gi < 5 else 0
    si = 0
    oname, bmode, cond = PLAN[si]
    g = GeometricCube().apply_all(random_scramble(20, SEEDS[si]))
    pose_arms(bmode)
    d.qpos[core_adr:core_adr + 3] = C0
    d.qpos[core_adr + 3:core_adr + 7] = quat(ORIENT[oname] @ R_nom)
    set_cubies(m, d, g)
    m.light_diffuse[:], m.light_dir[:] = light0[0], light0[1]
    m.geom_rgba[st_ids] = rgba0
    mujoco.mj_forward(m, d)
    from rubiknetic.perception.cube_model import place
    cen, nor, _, _ = place(design, ORIENT[oname] @ R_nom, C0)
    # slot -> sticker geom (labels only)
    core = m.body("core").id
    Rc, pc = d.xmat[core].reshape(3, 3), d.xpos[core]
    hh = (design.pitch - design.gap) / 2 + design.sticker_t / 2
    nf = {v: k for k, v in FACE_NORMAL.items()}
    slot_gid = {}
    for gid in st_ids:
        v = Rc.T @ (d.geom_xpos[gid] - pc)
        ax = Rc.T @ d.geom_xmat[gid].reshape(3, 3)[:, int(np.argmin(m.geom_size[gid]))]
        nn = tuple(int(x) for x in np.round(ax * np.sign(ax @ v)))
        pp = tuple(int(x) for x in np.round((v - np.array(nn) * hh) / design.pitch))
        slot_gid[FL.SLOT_INDEX[(nf[nn], pp)]] = gid
    proj_err = {}
    for ci, c in enumerate(cams_nominal):
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = LOOKAT
        cam.distance, cam.azimuth, cam.elevation = DIST, *FIXED[c.name]
        seg.update_scene(d, camera=cam, scene_option=opt)
        s = seg.render()
        ids = np.where(s[..., 1] == int(mujoco.mjtObj.mjOBJ_GEOM), s[..., 0], -1)
        errs = []
        for i in range(54):
            vv = c.pos - cen[i]
            if np.dot(nor[i], vv) / np.linalg.norm(vv) < 0.5:
                continue
            rr, cc = np.nonzero(ids == slot_gid[i])
            if len(rr) < 60:
                continue
            uv, _ = c.project(cen[i])
            errs.append(float(np.hypot(cc.mean() + 0.5 - uv[0], rr.mean() + 0.5 - uv[1])))
        proj_err[c.name] = {"n": len(errs), "mean_px": float(np.mean(errs)) if errs else None,
                            "max_px": float(np.max(errs)) if errs else None}
    seg.close()
    m.geom_group[robot_geoms] = group0
    ren.close()

    rs = np.array([r["s"] for r in render_s])
    timing.update({"n_images": int(rs.size), "render_s_first": float(rs[0]), "render_s_median": float(np.median(rs[1:])),
                   "render_s_p90": float(np.percentile(rs[1:], 90)), "render_s_max": float(rs[1:].max()),
                   "per_camera_median_s": {n: float(np.median([r["s"] for r in render_s[1:] if r["camera"] == n]))
                                           for n in names},
                   "rss_mb_end": rss(), "wall_s_total": time.perf_counter() - t_all,
                   "image_size": [W, H], "renderer": "mujoco.Renderer offscreen, MUJOCO_GL=" + os.environ["MUJOCO_GL"],
                   "mujoco_version": mujoco.__version__,
                   "git_head": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                                              cwd=REPO).stdout.strip(),
                   "gl_camera_check_state0": gl_check, "projection_vs_segmentation_state0": proj_err,
                   "per_image": render_s})
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    np.savez_compressed(out / "images.npz", rgb=images, cameras=np.array(names))
    (out / "labels.json").write_text(json.dumps({"note": "TEST LABELS ONLY (simulator truth); never estimator input",
                                                 "cameras": names, "states": states}, indent=1))
    (out / "inputs.json").write_text(json.dumps({"note": "ESTIMATOR INPUT besides images and calibration.json: "
                                                 "assumed cube pose (nominal centre, commanded orientation; the "
                                                 "applied pose error is NOT included) and wrist-camera extrinsics "
                                                 "from arm forward kinematics", "states": inputs}, indent=1))
    import hashlib
    timing["images_sha256"] = hashlib.sha256(images.tobytes()).hexdigest()
    (out / "timing.json").write_text(json.dumps(timing, indent=1))
    save_calibration(HERE / "calibration.json", cams_nominal,
                     {"note": "L0 design calibration: fixed free cameras from their declared lookat/distance/azimuth/"
                              "elevation and the model fovy; wrist cameras are per state from arm FK (out/inputs.json "
                              "field wrist_cameras_fk is FK, not cube truth)", "fovy_deg": fovy,
                      "design": design.to_dict(),
                      "colour_scheme": {k: [float(v) for v in TA.FACE_RGBA[k][:3]] for k in "URFDLB"}})
    png = HERE / "png"
    png.mkdir(exist_ok=True)
    for si, ci in [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (1, 5), (6, 0), (8, 2)]:
        write_png(png / f"s{si}_{PLAN[si][0]}_{PLAN[si][1]}_{PLAN[si][2]}_{names[ci]}.png", images[si, ci])
    print(json.dumps({k: v for k, v in timing.items() if k != "per_image"}, indent=1))


if __name__ == "__main__":
    main()
