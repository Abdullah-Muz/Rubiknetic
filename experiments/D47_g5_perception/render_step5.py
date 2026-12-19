"""D47 step 5 renders (UNSCORED; 2026-12-19): fresh images for checking the step-4 estimator, whose settings were frozen
(``evaluate_step4.STEP4``, ``hypothesis.HypothesisConfig()``, ``hypothesis.layer_alignment`` defaults) and committed
BEFORE these renders were made.

Same scene, posing and label routes as ``render_probe.py`` (kinematics only: mj_forward, never mj_step; in-memory
visual fields only; free cameras; no model or frozen file changed). Only the four fixed cameras of design option B
are rendered (rig3 + low), at 640 x 480. Budget: 66 renders, one process, single-threaded llvmpipe.

  A. fresh nuisance set, 40 renders: the 10 development scrambles (random_scramble(20, s), s = 29800-29809, already
     used by D27/D47; no new seed range) in NEW orientation / arm-B / condition combinations (PLAN5) with nuisance
     draws from a NEW stream np.random.default_rng([47, s, 5]) (D47 step 2 used [47, s]).
  B. misaligned layer, 24 renders: the step-2 state-0 configuration (s = 29800, O0_nominal, B_grasp_open, clean)
     with ONE layer rotated off the lattice: the layer facing arm B (+x world) by 5, 10, 20, 45 deg and the top layer
     (+z world) by 10, 20 deg. The rotated cubies are posed kinematically and may visually intersect arm B's open
     fingertips (no contact is computed). Truth: the lattice state is undefined for the rotated layer; recorded as
     (face, angle).
  C. bumped camera, 2 renders: the same state-0 configuration seen by rig_az60_el-30 rotated by 1.0 deg and 2.0 deg
     (calibration file unchanged). The other three cameras' images for this configuration are the step-2 images
     (render determinism on this machine, D47 step 2: identical arrays across processes).

Outputs: out/step5_images.npz (not committed), out/step5_inputs.json (estimator input: assumed pose), out/step5_
labels.json (TEST LABELS ONLY), step5_manifest.json (per-image SHA-256, timing, memory), png/step5_*.png (samples).
Run (WSL, worktree root): LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B \
    experiments/D47_g5_perception/render_step5.py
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
import render_probe as RP  # noqa: E402  (scene, posing, label routes; its main() is not run)

from rubiknetic.cube_logic import GeometricCube, HOME_POSITIONS, random_scramble, to_string  # noqa: E402
from rubiknetic.cube_logic.notation import FACE_NORMAL  # noqa: E402
from rubiknetic.cube_physics.m1_model import cubie_name  # noqa: E402
from rubiknetic.perception import facelets as FL  # noqa: E402
from rubiknetic.perception.camera import free_camera, free_camera_params  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402

FIXED_NAMES = list(RP.FIXED)
PLAN5 = [("O1_Ry90", "B_grasp_open", "pose_jitter"), ("O2_Ry180", "B_away", "pose_jitter"),
         ("O3_Rx90", "B_grasp_open", "pose_jitter"), ("O0_nominal", "B_grasp_open", "light_shade"),
         ("O3_Rx90", "B_away", "light_shade"), ("O2_Ry180", "B_grasp_open", "all_plus_cam_jitter"),
         ("O3_Rx90", "B_grasp_open", "all_plus_cam_jitter"), ("O0_nominal", "B_away", "all_plus_cam_jitter"),
         ("O1_Ry90", "B_away", "pose_jitter"), ("O2_Ry180", "B_grasp_open", "light_shade")]
MISALIGN = [("+x", 5.0), ("+x", 10.0), ("+x", 20.0), ("+x", 45.0), ("+z", 10.0), ("+z", 20.0)]
BUMP = [("rig_az60_el-30", 1.0), ("rig_az60_el-30", 2.0)]
MAX_RENDERS = 66


def mem_available_gb() -> float:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024 ** 2
    return 0.0


def main() -> None:
    if mem_available_gb() < 5.0:
        sys.exit(f"refusing to render: MemAvailable {mem_available_gb():.1f} GB < 5 GB")
    t_all = time.perf_counter()
    rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # noqa: E731
    rec = json.loads(RP.RECORD.read_text())
    ikr = rec["scene"]["ik"]
    m, p, info, _, _, _ = RP.TA.build(1.0, 0.30, 0.8)
    design = CubeDesign(float(p.pitch), float(p.gap), float(RP.TA.STICKER_HALF), float(RP.TA.STICKER_T))
    fovy = float(m.vis.global_.fovy)
    d = mujoco.MjData(m)
    J = lambda pre: [m.jnt_qposadr[m.joint(pre + j).id] for j in RP.TA.bm.ARM_JOINTS]  # noqa: E731
    G = lambda pre: [m.jnt_qposadr[m.joint(pre + j).id] for j in RP.TA.bm.GRIPPER_JOINTS]  # noqa: E731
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

    def pose_arms(bmode: str) -> None:
        d.qpos[:] = m.qpos0
        d.qpos[J("")] = ikr["A"]["q"]
        d.qpos[G("")] = th
        if bmode == "B_grasp_open":
            d.qpos[J("B_")] = ikr["B"]["q"]
            d.qpos[G("B_")] = 0.0
        d.qpos[m.jnt_qposadr[m.joint("stand_z").id]] = -RP.TA.STAND_DROP

    def reset_visuals() -> None:
        m.light_diffuse[:], m.light_dir[:], m.light_specular[:] = light0[0], light0[1], light0[2]
        m.vis.headlight.diffuse[:], m.vis.headlight.ambient[:] = light0[3], light0[4]
        m.geom_rgba[st_ids] = rgba0

    ren = mujoco.Renderer(m, RP.H, RP.W)
    cams_nominal = {n: free_camera(n, RP.LOOKAT, RP.DIST, az, el, RP.W, RP.H, fovy) for n, (az, el) in RP.FIXED.items()}
    images, meta_rows, render_s = [], [], []

    def render(cam_params: dict) -> np.ndarray:
        if len(images) >= MAX_RENDERS:
            raise RuntimeError("render budget exceeded")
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

    states, inputs = [], []
    # ---- A. fresh nuisance set ----
    for si, (seed, (oname, bmode, cond)) in enumerate(zip(RP.SEEDS, PLAN5)):
        rng = np.random.default_rng([47, seed, 5])
        g = GeometricCube().apply_all(random_scramble(20, seed))
        pose_arms(bmode)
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
        if cond in ("light_shade", "all_plus_cam_jitter"):
            scale = rng.uniform(0.6, 1.4, m.nlight)
            tint = 1 + rng.uniform(-0.08, 0.08, 3)
            m.light_diffuse[:] = np.clip(light0[0] * scale[:, None] * tint[None], 0, 1)
            for li in range(m.nlight):
                v = RP.small_rotation(rng, float(rng.uniform(5, 20))) @ light0[1][li]
                m.light_dir[li] = v / np.linalg.norm(v)
            hs = rng.uniform(0.6, 1.4)
            m.vis.headlight.diffuse[:] = np.clip(light0[3] * hs, 0, 1)
            m.geom_rgba[st_ids, :3] = np.clip(rgba0[:, :3] * (1 + rng.normal(0, 0.04, (len(st_ids), 3))), 0, 1)
            vis = {"light_scale": scale.tolist(), "light_tint": tint.tolist(), "headlight_scale": hs}
        mujoco.mj_forward(m, d)
        ta, tb, tc = RP.labels_from_cubies(m, d, design.pitch), RP.labels_from_stickers(m, d, design), FL.from_geometric(g)
        assert ta == tb == tc, (seed, "label routes disagree")
        cam_jit = []
        first = len(images)
        for n in FIXED_NAMES:
            c = cams_nominal[n]
            pos, tgt = c.pos.copy(), c.pos + 0.4 * c.forward
            if cond == "all_plus_cam_jitter":
                dp = rng.uniform(-3e-3, 3e-3, 3)
                fwd = RP.small_rotation(rng, 0.5) @ c.forward
                pos, tgt = pos + dp, pos + dp + 0.4 * fwd
                cam_jit.append({"camera": n, "dpos_mm": (dp * 1e3).round(2).tolist(), "rot_deg": 0.5})
            render(free_camera_params(pos, tgt))
        states.append({"set": "A", "index": si, "seed": seed, "scramble": to_string(random_scramble(20, seed)),
                       "orientation": oname, "arm_B": bmode, "condition": cond, "truth_facelets": "".join(ta),
                       "cube_pose_error": {"dt_mm": (dt * 1e3).round(3).tolist(), "rot_deg": float(np.degrees(
                           np.arccos(np.clip((np.trace(dR) - 1) / 2, -1, 1))))}, "visual": vis,
                       "camera_jitter": cam_jit, "image_rows": list(range(first, len(images)))})
        inputs.append({"set": "A", "index": si, "assumed_cube_pose": {"R": R_cmd.tolist(), "t": C0.tolist()},
                       "cameras": FIXED_NAMES, "image_rows": list(range(first, len(images)))})
        print("A", si, seed, oname, bmode, cond, flush=True)

    # ---- B. misaligned layer (state-0 configuration) ----
    seed = RP.SEEDS[0]
    oname, bmode, _ = RP.PLAN[0]
    R_cmd = RP.ORIENT[oname] @ R_nom
    g = GeometricCube().apply_all(random_scramble(20, seed))
    world_dir = {"+x": np.array([1.0, 0, 0]), "+z": np.array([0, 0, 1.0])}
    for k, (wd, ang) in enumerate(MISALIGN):
        n_cube = R_cmd.T @ world_dir[wd]
        face = [f for f, n in FACE_NORMAL.items() if np.dot(n, n_cube) > 0.9][0]
        nf = np.array(FACE_NORMAL[face], float)
        pose_arms(bmode)
        d.qpos[core_adr:core_adr + 3] = C0
        d.qpos[core_adr + 3:core_adr + 7] = RP.quat(R_cmd)
        RP.set_cubies(m, d, g)
        a = np.radians(ang)
        K = np.array([[0, -nf[2], nf[1]], [nf[2], 0, -nf[0]], [-nf[1], nf[0], 0]])
        Rl = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
        for i, home in enumerate(HOME_POSITIONS):
            if np.dot(g.positions[i], nf) != 1:
                continue
            adr = m.jnt_qposadr[m.joint(cubie_name(home) + "_j").id]
            if np.count_nonzero(home) == 1:            # the face's own centre (hinge about its home axis)
                d.qpos[adr] += a * float(np.dot(np.array(home, float), nf))
            else:
                d.qpos[adr:adr + 4] = RP.quat(Rl @ g.rotations[i].astype(float))
        reset_visuals()
        mujoco.mj_forward(m, d)
        first = len(images)
        for n in FIXED_NAMES:
            c = cams_nominal[n]
            render(free_camera_params(c.pos, c.pos + 0.4 * c.forward))
        states.append({"set": "B", "index": k, "seed": seed, "orientation": oname, "arm_B": bmode,
                       "condition": "misaligned_layer", "layer_world": wd, "layer_face": face, "layer_deg": ang,
                       "truth_facelets_lattice_before_misalignment": "".join(FL.from_geometric(g)),
                       "image_rows": list(range(first, len(images)))})
        inputs.append({"set": "B", "index": k, "assumed_cube_pose": {"R": R_cmd.tolist(), "t": C0.tolist()},
                       "cameras": FIXED_NAMES, "image_rows": list(range(first, len(images)))})
        print("B", k, face, wd, ang, flush=True)

    # ---- C. bumped camera (state-0 configuration, one camera rotated; calibration unchanged) ----
    pose_arms(bmode)
    d.qpos[core_adr:core_adr + 3] = C0
    d.qpos[core_adr + 3:core_adr + 7] = RP.quat(R_cmd)
    RP.set_cubies(m, d, g)
    reset_visuals()
    mujoco.mj_forward(m, d)
    rng = np.random.default_rng([47, seed, 6])
    for k, (n, deg) in enumerate(BUMP):
        c = cams_nominal[n]
        fwd = RP.small_rotation(rng, deg) @ c.forward
        row = len(images)
        render(free_camera_params(c.pos, c.pos + 0.4 * fwd))
        states.append({"set": "C", "index": k, "seed": seed, "condition": "bumped_camera", "camera": n,
                       "bump_deg": deg, "truth_facelets": "".join(FL.from_geometric(g)), "image_rows": [row],
                       "other_cameras_from": "out/images.npz state 0 (step 2)"})
        inputs.append({"set": "C", "index": k, "assumed_cube_pose": {"R": R_cmd.tolist(), "t": C0.tolist()},
                       "cameras": [n], "image_rows": [row]})
        print("C", k, n, deg, flush=True)
    ren.close()

    imgs = np.stack(images)
    out = HERE / "out"
    np.savez_compressed(out / "step5_images.npz", rgb=imgs)
    (out / "step5_labels.json").write_text(json.dumps({"note": "TEST LABELS ONLY (simulator truth); never estimator "
                                                       "input", "states": states}, indent=1))
    (out / "step5_inputs.json").write_text(json.dumps({"note": "ESTIMATOR INPUT besides images and calibration.json: "
                                                       "assumed cube pose (nominal centre, commanded orientation)",
                                                       "states": inputs}, indent=1))
    rs = np.array(render_s)
    manifest = {"status": "UNSCORED development renders (D47 step 5)", "n_renders": int(len(images)),
                "image_size": [RP.W, RP.H], "mujoco_version": mujoco.__version__,
                "renderer": "mujoco.Renderer offscreen, MUJOCO_GL=" + os.environ["MUJOCO_GL"],
                "LP_NUM_THREADS": os.environ.get("LP_NUM_THREADS"), "render_s_median": float(np.median(rs)),
                "render_s_max": float(rs.max()), "rss_mb_max": rss(), "wall_s": time.perf_counter() - t_all,
                "images_sha256_all": hashlib.sha256(imgs.tobytes()).hexdigest(),
                "image_sha256": [hashlib.sha256(np.ascontiguousarray(i).tobytes()).hexdigest() for i in images]}
    (HERE / "step5_manifest.json").write_text(json.dumps(manifest, indent=1))
    png = HERE / "png"
    for row, name in [(states[12]["image_rows"][0], "B_layer+x_20deg_rig_az60"),
                      (states[13]["image_rows"][0], "B_layer+x_45deg_rig_az60"),
                      (states[-1]["image_rows"][0], "C_bumped_2deg_rig_az60")]:
        RP.write_png(png / f"step5_{name}.png", images[row])
    print(json.dumps({k: v for k, v in manifest.items() if k != "image_sha256"}, indent=1))


if __name__ == "__main__":
    main()
