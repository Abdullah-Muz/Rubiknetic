"""D47 step 6 renders (UNSCORED; 2026-12-19): fresh images for checking the step-6 estimator (``evaluate_step6.STEP6``:
robot occlusion mask, alignment alias check, saturated orange/yellow rule), whose settings were frozen and committed
BEFORE these renders were made.

Same scene, posing and label routes as ``render_probe.py`` / ``render_step5.py`` (kinematics only: mj_forward, never
mj_step; in-memory visual fields only; free cameras; no model or frozen file changed). The four fixed cameras of
design option B (rig3 + low), 640 x 480. Hard budget: 36 renders, one process, single-threaded llvmpipe, refused
below 5 GB available memory.

  F. 8 fresh states x 4 cameras = 32 renders. Cube states NOT seen before: the development scramble
     random_scramble(20, s), s = 29800-29807 (D27/D47 development seeds; no new seed range), followed by 3 further
     face turns drawn from np.random.default_rng([47, s, 6]) (a new stream), so the colour arrangement differs from
     every earlier image. Orientation, arm-B posture and nuisance condition per state from PLAN6; arm-B posture
     "B_mid" (new: arm B 60 % of the way from qpos0 to its grasp IK, gripper open) gives occlusion patterns not seen
     in development. Conditions: pose_jitter, light_shade (as step 5) and "bright" (new, extrapolation: every light
     1.3-1.7x, headlight 1.2-1.6x, to provoke clipping).
  G. 4 bumped-camera renders: on four F states, one camera's optical axis rotated by 1.5-3 deg about a random axis
     perpendicular to it (calibration unchanged); the other three cameras' images are that state's F images.

The robot joint state of each image set (the input of the FK occlusion mask; robot-encoder information) is the one
dict used to pose the arms, so FK and render cannot disagree. Outputs: out/step6_images.npz (not committed),
out/step6_inputs.json (estimator input: assumed cube pose, robot joint state), out/step6_labels.json (TEST LABELS
ONLY), step6_manifest.json (per-image SHA-256, timing, memory), png/step6_*.png (samples).
Run (WSL, worktree root): LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/render_step6.py [--dry-run]
"""
from __future__ import annotations

import hashlib
import json
import os
import resource
import sys
import time
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_probe as RP  # noqa: E402  (scene, posing helpers, label routes; its main() is not run)
import robot_fk as FK  # noqa: E402

from rubiknetic.cube_logic import ALL_MOVES, GeometricCube, random_scramble, to_string  # noqa: E402
from rubiknetic.cube_logic import HOME_POSITIONS  # noqa: E402
from rubiknetic.cube_logic.notation import FACE_NORMAL  # noqa: E402
from rubiknetic.cube_physics.m1_model import cubie_name  # noqa: E402
from rubiknetic.perception import facelets as FL  # noqa: E402
from rubiknetic.perception.camera import free_camera, free_camera_params  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402

FIXED_NAMES = list(RP.FIXED)
SEEDS6 = list(range(29800, 29808))
PLAN6 = [("O3_Rx90", "B_mid", "pose_jitter"), ("O0_nominal", "B_away", "bright"),
         ("O1_Ry90", "B_grasp_open", "light_shade"), ("O2_Ry180", "B_mid", "bright"),
         ("O0_nominal", "B_grasp_open", "pose_jitter"), ("O3_Rx90", "B_away", "light_shade"),
         ("O1_Ry90", "B_mid", "all_plus_cam_jitter"), ("O2_Ry180", "B_grasp_open", "pose_jitter")]
BUMP6 = [(0, "rig_az270_el15", 2.0), (2, "low_az30_el15", 2.0), (4, "rig_az240_el-60", 1.5), (7, "rig_az60_el-30", 3.0)]
B_BLEND = 0.6
MAX_RENDERS = 36


def mem_available_gb() -> float:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024 ** 2
    return 0.0


def main() -> None:
    dry = "--dry-run" in sys.argv
    mem0 = mem_available_gb()
    if not dry and mem0 < 5.0:
        sys.exit(f"refusing to render: MemAvailable {mem0:.1f} GB < 5 GB")
    t_all = time.perf_counter()
    rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # noqa: E731
    ik = json.loads(RP.RECORD.read_text())["scene"]["ik"]
    m, p, info, _, _, _ = RP.TA.build(1.0, 0.30, 0.8)
    fk = FK.RobotFK(m)
    design = CubeDesign(float(p.pitch), float(p.gap), float(RP.TA.STICKER_HALF), float(RP.TA.STICKER_T))
    fovy = float(m.vis.global_.fovy)
    d = mujoco.MjData(m)
    th = float(RP.TA.LY.calib()["theta_at_calib_width_rad"])
    core_adr = m.jnt_qposadr[m.joint("core_free").id]
    mujoco.mj_forward(m, d)
    R_nom = d.xmat[m.body("core").id].reshape(3, 3).copy()
    C0 = np.array(info["cube_centre"], float)
    light0 = (m.light_diffuse.copy(), m.light_dir.copy(), m.light_specular.copy(), m.vis.headlight.diffuse.copy(),
              m.vis.headlight.ambient.copy())
    st_ids = [m.geom(f"{cubie_name(h)}_st{f}").id for h in HOME_POSITIONS for f, n in FACE_NORMAL.items()
              if np.dot(h, n) == 1]
    rgba0 = m.geom_rgba[st_ids].copy()

    def pose_robot(js: dict) -> None:
        d.qpos[:] = m.qpos0
        for name, val in js.items():
            d.qpos[m.jnt_qposadr[m.joint(name).id]] = val

    def reset_visuals() -> None:
        m.light_diffuse[:], m.light_dir[:], m.light_specular[:] = light0[0], light0[1], light0[2]
        m.vis.headlight.diffuse[:], m.vis.headlight.ambient[:] = light0[3], light0[4]
        m.geom_rgba[st_ids] = rgba0

    ren = None if dry else mujoco.Renderer(m, RP.H, RP.W)
    cams_nominal = {n: free_camera(n, RP.LOOKAT, RP.DIST, az, el, RP.W, RP.H, fovy) for n, (az, el) in RP.FIXED.items()}
    images, render_s = [], []
    n_planned = [0]

    def render(cam_params: dict) -> np.ndarray | None:
        n_planned[0] += 1
        if n_planned[0] > MAX_RENDERS:
            raise RuntimeError("render budget exceeded")
        if dry:
            return None
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = cam_params["lookat"]
        cam.distance, cam.azimuth, cam.elevation = cam_params["distance"], cam_params["azimuth"], cam_params["elevation"]
        t1 = time.perf_counter()
        ren.update_scene(d, camera=cam)
        img = ren.render().copy()
        render_s.append(time.perf_counter() - t1)
        images.append(img)
        return img

    states, inputs, scene_of = [], [], {}
    for si, (seed, (oname, bmode, cond)) in enumerate(zip(SEEDS6, PLAN6)):
        rng = np.random.default_rng([47, seed, 6])
        extra = [ALL_MOVES[int(k)] for k in rng.integers(0, len(ALL_MOVES), 3)]
        moves = list(random_scramble(20, seed)) + extra
        g = GeometricCube().apply_all(moves)
        js = FK.robot_joint_state(bmode, ik, th, fk.b_qpos0(), B_BLEND)
        pose_robot(js)
        R_cmd = RP.ORIENT[oname] @ R_nom
        dt, dR = np.zeros(3), np.eye(3)
        if cond in ("pose_jitter", "all_plus_cam_jitter"):
            dt = rng.uniform(-1.5e-3, 1.5e-3, 3)
            dR = RP.small_rotation(rng, float(rng.uniform(0.5, 2.0)))
        d.qpos[core_adr:core_adr + 3] = C0 + dt
        d.qpos[core_adr + 3:core_adr + 7] = RP.quat(dR @ R_cmd)
        RP.set_cubies(m, d, g)
        reset_visuals()
        vis = {}
        if cond in ("light_shade", "all_plus_cam_jitter", "bright"):
            lo, hi = (1.3, 1.7) if cond == "bright" else (0.6, 1.4)
            scale = rng.uniform(lo, hi, m.nlight)
            tint = 1 + rng.uniform(-0.08, 0.08, 3)
            m.light_diffuse[:] = np.clip(light0[0] * scale[:, None] * tint[None], 0, 1)
            for li in range(m.nlight):
                v = RP.small_rotation(rng, float(rng.uniform(5, 20))) @ light0[1][li]
                m.light_dir[li] = v / np.linalg.norm(v)
            hs = rng.uniform(1.2, 1.6) if cond == "bright" else rng.uniform(0.6, 1.4)
            m.vis.headlight.diffuse[:] = np.clip(light0[3] * hs, 0, 1)
            m.geom_rgba[st_ids, :3] = np.clip(rgba0[:, :3] * (1 + rng.normal(0, 0.04, (len(st_ids), 3))), 0, 1)
            vis = {"light_scale": scale.tolist(), "light_tint": tint.tolist(), "headlight_scale": float(hs)}
        mujoco.mj_forward(m, d)
        ta, tb, tc = RP.labels_from_cubies(m, d, design.pitch), RP.labels_from_stickers(m, d, design), FL.from_geometric(g)
        assert ta == tb == tc, (seed, "label routes disagree")
        cam_jit, first = [], len(images)
        rows = {}
        for n in FIXED_NAMES:
            c = cams_nominal[n]
            pos, tgt = c.pos.copy(), c.pos + 0.4 * c.forward
            if cond == "all_plus_cam_jitter":
                dp = rng.uniform(-3e-3, 3e-3, 3)
                fwd = RP.small_rotation(rng, 0.5) @ c.forward
                pos, tgt = pos + dp, pos + dp + 0.4 * fwd
                cam_jit.append({"camera": n, "dpos_mm": (dp * 1e3).round(2).tolist(), "rot_deg": 0.5})
            render(free_camera_params(pos, tgt))
            rows[n] = len(images) - 1 if not dry else -1
        scene_of[si] = (js, dt, dR, R_cmd, g, vis, m.light_diffuse.copy(), m.light_dir.copy(),
                        m.vis.headlight.diffuse.copy(), m.geom_rgba[st_ids].copy())
        states.append({"set": "F", "index": si, "seed": seed, "scramble": to_string(random_scramble(20, seed)),
                       "extra_moves": to_string(extra), "orientation": oname, "arm_B": bmode, "condition": cond,
                       "truth_facelets": "".join(ta), "cube_pose_error": {"dt_mm": (dt * 1e3).round(3).tolist(),
                       "rot_deg": float(np.degrees(np.arccos(np.clip((np.trace(dR) - 1) / 2, -1, 1))))},
                       "visual": vis, "camera_jitter": cam_jit, "image_rows": list(range(first, len(images)))})
        inputs.append({"set": "F", "index": si, "assumed_cube_pose": {"R": R_cmd.tolist(), "t": C0.tolist()},
                       "robot_joint_state": js, "cameras": FIXED_NAMES, "image_rows": list(range(first, len(images)))})
        print("F", si, seed, to_string(extra), oname, bmode, cond, flush=True)

    for k, (si, n, deg) in enumerate(BUMP6):
        js, dt, dR, R_cmd, g, vis, ld, ldir, hd, rg = scene_of[si]
        pose_robot(js)
        d.qpos[core_adr:core_adr + 3] = C0 + dt
        d.qpos[core_adr + 3:core_adr + 7] = RP.quat(dR @ R_cmd)
        RP.set_cubies(m, d, g)
        m.light_diffuse[:], m.light_dir[:], m.vis.headlight.diffuse[:], m.geom_rgba[st_ids] = ld, ldir, hd, rg
        mujoco.mj_forward(m, d)
        assert PLAN6[si][2] != "all_plus_cam_jitter"
        rng = np.random.default_rng([47, SEEDS6[si], 7])
        c = cams_nominal[n]
        ax = rng.normal(size=3)
        ax -= ax.dot(c.forward) * c.forward                  # axis perpendicular to the view: a full deg-degree bump
        ax /= np.linalg.norm(ax)
        a = np.radians(deg)
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        fwd = (np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K) @ c.forward
        row = len(images)
        render(free_camera_params(c.pos, c.pos + 0.4 * fwd))
        states.append({"set": "G", "index": k, "base_index": si, "condition": "bumped_camera", "camera": n,
                       "bump_deg": deg, "truth_facelets": states[si]["truth_facelets"], "image_rows": [row]})
        inputs.append({"set": "G", "index": k, "base_index": si, "assumed_cube_pose": inputs[si]["assumed_cube_pose"],
                       "robot_joint_state": js, "cameras": [n], "image_rows": [row]})
        print("G", k, si, n, deg, flush=True)
    if dry:
        print(json.dumps({"dry_run": True, "planned_renders": n_planned[0], "wall_s": time.perf_counter() - t_all}))
        return
    ren.close()

    imgs = np.stack(images)
    out = HERE / "out"
    np.savez_compressed(out / "step6_images.npz", rgb=imgs)
    (out / "step6_labels.json").write_text(json.dumps({"note": "TEST LABELS ONLY (simulator truth); never estimator "
                                                       "input", "states": states}, indent=1))
    (out / "step6_inputs.json").write_text(json.dumps({"note": "ESTIMATOR INPUT besides images and calibration.json: "
                                                       "assumed cube pose (nominal centre, commanded orientation) and "
                                                       "the robot joint state (encoders) for the FK occlusion mask",
                                                       "states": inputs}, indent=1))
    rs = np.array(render_s)
    manifest = {"status": "UNSCORED development renders (D47 step 6)", "n_renders": int(len(images)),
                "image_size": [RP.W, RP.H], "mujoco_version": mujoco.__version__,
                "renderer": "mujoco.Renderer offscreen, MUJOCO_GL=" + os.environ["MUJOCO_GL"],
                "LP_NUM_THREADS": os.environ.get("LP_NUM_THREADS"), "mem_available_gb_at_start": round(mem0, 2),
                "render_s_median": float(np.median(rs)), "render_s_max": float(rs.max()), "rss_mb_max": rss(),
                "wall_s": time.perf_counter() - t_all,
                "images_sha256_all": hashlib.sha256(imgs.tobytes()).hexdigest(),
                "image_sha256": [hashlib.sha256(np.ascontiguousarray(i).tobytes()).hexdigest() for i in images]}
    (HERE / "step6_manifest.json").write_text(json.dumps(manifest, indent=1))
    png = HERE / "png"
    for row, name in [(states[0]["image_rows"][3], "F0_B_mid_low_az30"), (states[1]["image_rows"][2],
                                                                          "F1_bright_rig_az240"),
                      (states[-1]["image_rows"][0], "G3_bumped_3deg_rig_az60")]:
        RP.write_png(png / f"step6_{name}.png", images[row])
    print(json.dumps({k: v for k, v in manifest.items() if k != "image_sha256"}, indent=1))


if __name__ == "__main__":
    main()
