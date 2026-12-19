"""D47 step 8 renders (UNSCORED; 2026-12-19): fresh images for checking the per-camera auto-exposure emulation
(``perception.exposure``, settings ``evaluate_step8.AE8`` / ``STEP8``), frozen and pushed BEFORE these renders.

Same scene, posing and label routes as ``render_step7.py`` (kinematics only: mj_forward, never mj_step; in-memory
visual fields only; free cameras; no model or frozen file changed). The four fixed cameras of design option B
(rig3 + low), 640 x 480. Hard budget: 30 renders, one process, single-threaded llvmpipe, refused below 5 GB available
memory.

Fresh states (not seen before): the development scramble random_scramble(20, s) (D27/D47 development seeds; no new
seed range) followed by 4 face turns from np.random.default_rng([47, s, 10]) (a new stream). Three under the "bright"
condition (every light 1.3-1.7x, headlight 1.2-1.6x, as step 7), then one "light_shade" state (0.6-1.4x).

Per state and camera, as a camera with auto-exposure would do it:
  1. metering frame at the design exposure (e = 1). This is also the fixed-exposure frame (AE off).
  2. ``exposure.choose_exposure`` on that frame (image + calibration file + commanded cube pose only; the same call the
     camera service would make) gives e.
  3. if e < 1: the exposed frame is rendered with every light's diffuse, ambient and specular and the headlight's
     diffuse, ambient and specular multiplied by e (a sensor exposure change for every lit surface; the unlit skybox
     is not scaled), then the lights are restored.
Budget order: the states in PLAN8 order; a state's exposed frames are rendered only if all of them fit in the
remaining budget, otherwise that state is reported as AE-incomplete (metering frames only). The exposure decisions
are written to the inputs file (camera-side data); evaluate_step8.py re-computes them from the stored metering frames
and checks they are equal.

Outputs: out/step8_images.npz (not committed), out/step8_inputs.json (estimator / camera input), out/step8_labels.json
(TEST LABELS ONLY), step8_manifest.json (per-image SHA-256, timing, memory), png/step8_*.png (samples).
Run (WSL, worktree root): LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/render_step8.py [--dry-run]
"""
from __future__ import annotations

import atexit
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
import evaluate_step4 as S4  # noqa: E402  (calibration file, design and colour model: the camera service's inputs)
import evaluate_step8 as E8  # noqa: E402  (frozen exposure settings AE8)
import render_probe as RP  # noqa: E402
import robot_fk as FK  # noqa: E402

from rubiknetic.cube_logic import ALL_MOVES, GeometricCube, random_scramble, to_string  # noqa: E402
from rubiknetic.cube_logic import HOME_POSITIONS  # noqa: E402
from rubiknetic.cube_logic.notation import FACE_NORMAL  # noqa: E402
from rubiknetic.cube_physics.m1_model import cubie_name  # noqa: E402
from rubiknetic.perception import exposure as X  # noqa: E402
from rubiknetic.perception import facelets as FL  # noqa: E402
from rubiknetic.perception.camera import free_camera, free_camera_params  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402

FIXED_NAMES = list(RP.FIXED)
# (seed, orientation, arm-B posture, condition)
PLAN8 = [(29805, "O3_Rx90", "B_grasp_open", "bright"), (29806, "O2_Ry180", "B_mid", "bright"),
         (29807, "O1_Ry90", "B_away", "bright"), (29803, "O0_nominal", "B_grasp_open", "light_shade")]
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
    _, _, calib, design_cal, model, _ = S4.load()         # camera-service inputs (calibration file, priors)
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
              m.vis.headlight.ambient.copy(), m.light_ambient.copy(), m.vis.headlight.specular.copy())
    st_ids = [m.geom(f"{cubie_name(h)}_st{f}").id for h in HOME_POSITIONS for f, n in FACE_NORMAL.items()
              if np.dot(h, n) == 1]
    rgba0 = m.geom_rgba[st_ids].copy()
    emission_max = float(m.mat_emission.max()) if m.nmat else 0.0

    def pose_robot(js: dict) -> None:
        d.qpos[:] = m.qpos0
        for name, val in js.items():
            d.qpos[m.jnt_qposadr[m.joint(name).id]] = val

    def reset_visuals() -> None:
        m.light_diffuse[:], m.light_dir[:], m.light_specular[:] = light0[0], light0[1], light0[2]
        m.vis.headlight.diffuse[:], m.vis.headlight.ambient[:] = light0[3], light0[4]
        m.light_ambient[:], m.vis.headlight.specular[:] = light0[5], light0[6]
        m.geom_rgba[st_ids] = rgba0

    def get_lights():
        return (m.light_diffuse.copy(), m.light_specular.copy(), m.light_ambient.copy(), m.vis.headlight.diffuse.copy(),
                m.vis.headlight.ambient.copy(), m.vis.headlight.specular.copy())

    def set_lights(L, e=1.0):
        m.light_diffuse[:], m.light_specular[:], m.light_ambient[:] = L[0] * e, L[1] * e, L[2] * e
        m.vis.headlight.diffuse[:], m.vis.headlight.ambient[:], m.vis.headlight.specular[:] = L[3] * e, L[4] * e, L[5] * e

    ren = None if dry else mujoco.Renderer(m, RP.H, RP.W)
    cams_nominal = {n: free_camera(n, RP.LOOKAT, RP.DIST, az, el, RP.W, RP.H, fovy) for n, (az, el) in RP.FIXED.items()}
    images, render_s, kinds = [], [], []
    n_done = [0]

    def render(name: str, kind: str) -> int:
        n_done[0] += 1
        if n_done[0] > MAX_RENDERS:
            raise RuntimeError("render budget exceeded")
        kinds.append(f"{kind}:{name}")
        if dry:
            images.append(None)
            return len(images) - 1
        c = cams_nominal[name]
        cp = free_camera_params(c.pos, c.pos + 0.4 * c.forward)
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = cp["lookat"]
        cam.distance, cam.azimuth, cam.elevation = cp["distance"], cp["azimuth"], cp["elevation"]
        t1 = time.perf_counter()
        ren.update_scene(d, camera=cam)
        images.append(ren.render().copy())
        render_s.append(time.perf_counter() - t1)
        return len(images) - 1

    states, inputs = [], []
    saved = [False]

    def save_partial() -> None:                     # keep whatever was rendered if a later step fails
        if not dry and images and not saved[0]:
            np.savez_compressed(HERE / "out" / "step8_images_partial.npz", rgb=np.stack(images))
    atexit.register(save_partial)
    for si, (seed, oname, bmode, cond) in enumerate(PLAN8):
        if MAX_RENDERS - n_done[0] < len(FIXED_NAMES):
            print("budget: state", si, "not rendered", flush=True)
            break
        rng = np.random.default_rng([47, seed, 10])
        extra = [ALL_MOVES[int(k)] for k in rng.integers(0, len(ALL_MOVES), 4)]
        g = GeometricCube().apply_all(list(random_scramble(20, seed)) + extra)
        js = FK.robot_joint_state(bmode, ik, th, fk.b_qpos0(), B_BLEND)
        pose_robot(js)
        R_cmd = RP.ORIENT[oname] @ R_nom
        d.qpos[core_adr:core_adr + 3] = C0
        d.qpos[core_adr + 3:core_adr + 7] = RP.quat(R_cmd)
        RP.set_cubies(m, d, g)
        reset_visuals()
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
        assert ta == tb == tc, "label routes disagree"
        L_cond = get_lights()
        # 1. metering frames (design exposure)
        met_rows = {n: render(n, "meter") for n in FIXED_NAMES}
        # 2. exposure decisions from the metering frames only (camera side)
        ex = {}
        for n in FIXED_NAMES:
            if dry:
                ex[n] = {"e": 1.0, "note": "dry run"}
                continue
            e, xinfo = X.choose_exposure(images[met_rows[n]], calib[n], design_cal, R_cmd, C0, model, 1.0, E8.AE8)
            ex[n] = xinfo
        need = [n for n in FIXED_NAMES if ex[n]["e"] < 1.0]
        exp_rows = {}
        if len(need) <= MAX_RENDERS - n_done[0]:
            for n in need:                                     # 3. exposed frames
                set_lights(L_cond, ex[n]["e"])
                exp_rows[n] = render(n, f"exposed_e{ex[n]['e']}")
                set_lights(L_cond, 1.0)
            complete = True
        else:
            complete = False
        for n in FIXED_NAMES:
            if n not in need:
                exp_rows[n] = None                             # e = 1: the metering frame is the exposed frame
        states.append({"set": "N", "index": si, "seed": seed, "scramble": to_string(random_scramble(20, seed)),
                       "extra_moves": to_string(extra), "orientation": oname, "arm_B": bmode, "condition": cond,
                       "truth_facelets": "".join(ta), "visual": vis})
        inputs.append({"set": "N", "index": si, "assumed_cube_pose": {"R": R_cmd.tolist(), "t": C0.tolist()},
                       "robot_joint_state": js, "cameras": FIXED_NAMES,
                       "metering_rows": [met_rows[n] for n in FIXED_NAMES],
                       "exposed_rows": exp_rows if complete else {}, "ae_complete": complete,
                       "exposure": ex})
        print("N", si, seed, to_string(extra), oname, bmode, cond, {n[:9]: ex[n]["e"] for n in FIXED_NAMES},
              "complete" if complete else "AE-INCOMPLETE (budget)", "renders", n_done[0], flush=True)
    if dry:
        print(json.dumps({"dry_run": True, "planned_renders_min": n_done[0], "max_if_all_exposed": 8 * len(PLAN8),
                          "emission_max": emission_max, "wall_s": time.perf_counter() - t_all}))
        return
    ren.close()

    imgs = np.stack(images)
    out = HERE / "out"
    np.savez_compressed(out / "step8_images.npz", rgb=imgs)
    saved[0] = True
    (out / "step8_labels.json").write_text(json.dumps({"note": "TEST LABELS ONLY (simulator truth); never estimator "
                                                       "input", "states": states}, indent=1))
    (out / "step8_inputs.json").write_text(json.dumps({"note": "CAMERA / ESTIMATOR INPUT besides images and "
                                                       "calibration.json: commanded cube pose, robot joint state (FK "
                                                       "occlusion mask), per-camera exposure decisions made from the "
                                                       "metering frames", "states": inputs}, indent=1))
    rs = np.array(render_s)
    manifest = {"status": "UNSCORED development renders (D47 step 8)", "n_renders": int(len(images)),
                "kinds": kinds, "image_size": [RP.W, RP.H], "mujoco_version": mujoco.__version__,
                "renderer": "mujoco.Renderer offscreen, MUJOCO_GL=" + os.environ["MUJOCO_GL"],
                "LP_NUM_THREADS": os.environ.get("LP_NUM_THREADS"), "mem_available_gb_at_start": round(mem0, 2),
                "material_emission_max": emission_max,
                "render_s_median": float(np.median(rs)), "render_s_max": float(rs.max()), "rss_mb_max": rss(),
                "wall_s": time.perf_counter() - t_all,
                "images_sha256_all": hashlib.sha256(imgs.tobytes()).hexdigest(),
                "image_sha256": [hashlib.sha256(np.ascontiguousarray(i).tobytes()).hexdigest() for i in images]}
    (HERE / "step8_manifest.json").write_text(json.dumps(manifest, indent=1))
    png = HERE / "png"
    n0 = inputs[0]
    cam = FIXED_NAMES[2]
    RP.write_png(png / "step8_N0_bright_az240_metering.png", images[n0["metering_rows"][2]])
    if n0["exposed_rows"].get(cam) is not None:
        RP.write_png(png / "step8_N0_bright_az240_exposed.png", images[n0["exposed_rows"][cam]])
    print(json.dumps({k: v for k, v in manifest.items() if k not in ("image_sha256", "kinds")}, indent=1))


if __name__ == "__main__":
    main()
