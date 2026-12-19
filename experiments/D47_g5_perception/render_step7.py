"""D47 step 7 renders (UNSCORED; 2026-12-19): fresh images for checking the step-7 settings (``evaluate_step7.STEP7``:
the saturated-pair resolution chosen on development images, and ``evaluate_step7.LAYER7``: the relative layer-offset
test), both frozen and committed BEFORE these renders were made.

Same scene, posing and label routes as ``render_step6.py`` (kinematics only: mj_forward, never mj_step; in-memory
visual fields only; free cameras; no model or frozen file changed). The four fixed cameras of design option B
(rig3 + low), 640 x 480. Hard budget: 30 renders, one process, single-threaded llvmpipe, refused below 5 GB available
memory.

  F. 5 fresh states x 4 cameras = 20 renders. Cube states not seen before: the development scramble
     random_scramble(20, s) (D27/D47 development seeds; no new seed range), followed by 4 face turns drawn from
     np.random.default_rng([47, s, 8]) (a new stream). Three of five under the "bright" condition (every light
     1.3-1.7x, headlight 1.2-1.6x; the over-exposure that motivated the saturation rule), one light_shade, one
     pose_jitter; arm-B postures and orientations per PLAN7.
  M. 2 misaligned-layer sets x 4 cameras = 8 renders: fresh states (as F, stream [47, s, 9]) with ONE layer rotated
     5 deg off the lattice (the layer facing arm B, +x world, and the top layer, +z world) AND a whole-cube grip pose
     error (+-1.5 mm, 0.5-2 deg, unknown to the estimator), the case the relative test is meant for. Lattice labels
     are taken before the layer is rotated (the rotated state has no lattice label).

The robot joint state of each image set is the one dict used to pose the arms (FK occlusion-mask input). Outputs:
out/step7_images.npz (not committed), out/step7_inputs.json (estimator input), out/step7_labels.json (TEST LABELS
ONLY), step7_manifest.json (per-image SHA-256, timing, memory), png/step7_*.png (samples).
Run (WSL, worktree root): LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/render_step7.py [--dry-run]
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
# (seed, orientation, arm-B posture, condition)
PLAN7 = [(29808, "O0_nominal", "B_grasp_open", "bright"), (29809, "O1_Ry90", "B_mid", "bright"),
         (29800, "O2_Ry180", "B_away", "bright"), (29801, "O3_Rx90", "B_grasp_open", "light_shade"),
         (29802, "O0_nominal", "B_mid", "pose_jitter")]
# (seed, orientation, arm-B posture, world direction of the rotated layer, angle deg); always with a grip pose error
MISALIGN7 = [(29803, "O1_Ry90", "B_grasp_open", "+x", 5.0), (29804, "O0_nominal", "B_mid", "+z", -5.0)]
B_BLEND = 0.6
MAX_RENDERS = 30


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

    def render(cam_params: dict) -> None:
        n_planned[0] += 1
        if n_planned[0] > MAX_RENDERS:
            raise RuntimeError("render budget exceeded")
        if dry:
            return
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = cam_params["lookat"]
        cam.distance, cam.azimuth, cam.elevation = cam_params["distance"], cam_params["azimuth"], cam_params["elevation"]
        t1 = time.perf_counter()
        ren.update_scene(d, camera=cam)
        images.append(ren.render().copy())
        render_s.append(time.perf_counter() - t1)

    def render_all() -> list[int]:
        first = len(images) if not dry else n_planned[0]
        for n in FIXED_NAMES:
            c = cams_nominal[n]
            render(free_camera_params(c.pos, c.pos + 0.4 * c.forward))
        return list(range(first, first + len(FIXED_NAMES)))

    def pose_state(seed, stream, oname, bmode, jitter, rng):
        extra = [ALL_MOVES[int(k)] for k in rng.integers(0, len(ALL_MOVES), 4)]
        g = GeometricCube().apply_all(list(random_scramble(20, seed)) + extra)
        js = FK.robot_joint_state(bmode, ik, th, fk.b_qpos0(), B_BLEND)
        pose_robot(js)
        R_cmd = RP.ORIENT[oname] @ R_nom
        dt, dR = np.zeros(3), np.eye(3)
        if jitter:
            dt = rng.uniform(-1.5e-3, 1.5e-3, 3)
            dR = RP.small_rotation(rng, float(rng.uniform(0.5, 2.0)))
        d.qpos[core_adr:core_adr + 3] = C0 + dt
        d.qpos[core_adr + 3:core_adr + 7] = RP.quat(dR @ R_cmd)
        RP.set_cubies(m, d, g)
        reset_visuals()
        return g, js, R_cmd, extra, dt, dR

    def labels(g):
        mujoco.mj_forward(m, d)
        ta, tb, tc = RP.labels_from_cubies(m, d, design.pitch), RP.labels_from_stickers(m, d, design), FL.from_geometric(g)
        assert ta == tb == tc, "label routes disagree"
        return "".join(ta)

    def pose_err(dt, dR):
        return {"dt_mm": (dt * 1e3).round(3).tolist(),
                "rot_deg": float(np.degrees(np.arccos(np.clip((np.trace(dR) - 1) / 2, -1, 1))))}

    states, inputs = [], []
    for si, (seed, oname, bmode, cond) in enumerate(PLAN7):
        rng = np.random.default_rng([47, seed, 8])
        g, js, R_cmd, extra, dt, dR = pose_state(seed, 8, oname, bmode, cond == "pose_jitter", rng)
        vis = {}
        if cond in ("light_shade", "bright"):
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
        truth = labels(g)
        rows = render_all()
        states.append({"set": "F", "index": si, "seed": seed, "scramble": to_string(random_scramble(20, seed)),
                       "extra_moves": to_string(extra), "orientation": oname, "arm_B": bmode, "condition": cond,
                       "truth_facelets": truth, "cube_pose_error": pose_err(dt, dR), "visual": vis,
                       "image_rows": rows})
        inputs.append({"set": "F", "index": si, "assumed_cube_pose": {"R": R_cmd.tolist(), "t": C0.tolist()},
                       "robot_joint_state": js, "cameras": FIXED_NAMES, "image_rows": rows})
        print("F", si, seed, to_string(extra), oname, bmode, cond, flush=True)

    world_dir = {"+x": np.array([1.0, 0, 0]), "+z": np.array([0, 0, 1.0])}
    for k, (seed, oname, bmode, wd, ang) in enumerate(MISALIGN7):
        rng = np.random.default_rng([47, seed, 9])
        g, js, R_cmd, extra, dt, dR = pose_state(seed, 9, oname, bmode, True, rng)
        truth = labels(g)                                  # lattice labels, before the layer is rotated
        n_cube = (dR @ R_cmd).T @ world_dir[wd]
        face = [f for f, n in FACE_NORMAL.items() if np.dot(n, n_cube) > 0.9][0]
        nf = np.array(FACE_NORMAL[face], float)
        a = np.radians(ang)
        K = np.array([[0, -nf[2], nf[1]], [nf[2], 0, -nf[0]], [-nf[1], nf[0], 0]])
        Rl = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
        for i, home in enumerate(HOME_POSITIONS):
            if np.dot(g.positions[i], nf) != 1:
                continue
            adr = m.jnt_qposadr[m.joint(cubie_name(home) + "_j").id]
            if np.count_nonzero(home) == 1:                 # the face's own centre (hinge about its home axis)
                d.qpos[adr] += a * float(np.dot(np.array(home, float), nf))
            else:
                d.qpos[adr:adr + 4] = RP.quat(Rl @ g.rotations[i].astype(float))
        mujoco.mj_forward(m, d)
        rows = render_all()
        states.append({"set": "M", "index": k, "seed": seed, "extra_moves": to_string(extra), "orientation": oname,
                       "arm_B": bmode, "condition": "misaligned_layer+pose_jitter", "layer_world": wd,
                       "layer_face": face, "layer_deg": ang, "truth_facelets_lattice_before_misalignment": truth,
                       "cube_pose_error": pose_err(dt, dR), "image_rows": rows})
        inputs.append({"set": "M", "index": k, "assumed_cube_pose": {"R": R_cmd.tolist(), "t": C0.tolist()},
                       "robot_joint_state": js, "cameras": FIXED_NAMES, "image_rows": rows})
        print("M", k, seed, face, wd, ang, flush=True)
    if dry:
        print(json.dumps({"dry_run": True, "planned_renders": n_planned[0], "wall_s": time.perf_counter() - t_all}))
        return
    ren.close()

    imgs = np.stack(images)
    out = HERE / "out"
    np.savez_compressed(out / "step7_images.npz", rgb=imgs)
    (out / "step7_labels.json").write_text(json.dumps({"note": "TEST LABELS ONLY (simulator truth); never estimator "
                                                       "input", "states": states}, indent=1))
    (out / "step7_inputs.json").write_text(json.dumps({"note": "ESTIMATOR INPUT besides images and calibration.json: "
                                                       "assumed cube pose (nominal centre, commanded orientation) and "
                                                       "the robot joint state (encoders) for the FK occlusion mask",
                                                       "states": inputs}, indent=1))
    rs = np.array(render_s)
    manifest = {"status": "UNSCORED development renders (D47 step 7)", "n_renders": int(len(images)),
                "image_size": [RP.W, RP.H], "mujoco_version": mujoco.__version__,
                "renderer": "mujoco.Renderer offscreen, MUJOCO_GL=" + os.environ["MUJOCO_GL"],
                "LP_NUM_THREADS": os.environ.get("LP_NUM_THREADS"), "mem_available_gb_at_start": round(mem0, 2),
                "render_s_median": float(np.median(rs)), "render_s_max": float(rs.max()), "rss_mb_max": rss(),
                "wall_s": time.perf_counter() - t_all,
                "images_sha256_all": hashlib.sha256(imgs.tobytes()).hexdigest(),
                "image_sha256": [hashlib.sha256(np.ascontiguousarray(i).tobytes()).hexdigest() for i in images]}
    (HERE / "step7_manifest.json").write_text(json.dumps(manifest, indent=1))
    png = HERE / "png"
    for row, name in [(states[0]["image_rows"][2], "F0_bright_rig_az240"),
                      (states[-1]["image_rows"][0], "M1_top_layer_5deg_rig_az60")]:
        RP.write_png(png / f"step7_{name}.png", images[row])
    print(json.dumps({k: v for k, v in manifest.items() if k != "image_sha256"}, indent=1))


if __name__ == "__main__":
    main()
