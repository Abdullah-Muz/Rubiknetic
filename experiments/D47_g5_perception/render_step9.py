"""D47 step 9 renders (UNSCORED; DEVELOPMENT; 2026-12-19): the development battery for a first identification-RATE
estimate of the full current pipeline (four fixed cameras, per-camera auto-exposure from one metering frame, estimator
``evaluate_step8.STEP8`` with exposure metadata and the extended gain grid). Settings, the state-sampling rule, the
seeds and the stopping rule were committed and pushed BEFORE this script was run (see README step 9).

Same scene, posing, exposure emulation and label routes as ``render_step8.py`` (kinematics only: mj_forward, never
mj_step; in-memory visual fields only; free cameras; no model or frozen file changed), 640 x 480.

State-sampling rule (frozen):
  * seed block 34700-34739 (40 seeds), registered here as **G5 development (D47 step 9)**. Checked before use: no
    token 34700-34739 in any text file < 3 MB of this worktree or the G6 tools worktree (pilot_r2 never opened), no
    row of the D49 seed-audit registry overlaps it, and on all local branches the only hits were hex hashes and one
    float wall time (G3 pilot2 episodes.csv 34707.2 s).
  * state i (i = 0..39), seed s = 34700 + i: cube state = random_scramble(25, s) applied to a solved cube (a
    `cube_logic` draw; the scramble itself is never simulated); nuisance stream np.random.default_rng([47, s, 11]).
  * condition = CONDS[i % 4] (clean, light_shade, bright, pose_jitter); whole-cube orientation = ORIENTS[(i // 4) % 4]
    (the 4 development orientations; the other 20 are a held-out axis); arm-B posture = ARMB[i % 3] (development
    postures). Only DEVELOPMENT ranges of design §6 are used; camera jitter is not in the battery (the S2 50 % line is
    defined without camera jitter; calibration error is studied offline in item 3).
  * clean: design lights and sticker colours. light_shade: every light 0.6-1.4x, tint +-8 %, direction 5-20 deg,
    headlight 0.6-1.4x, sticker colour 4 % relative s.d. bright: as light_shade with lights 1.3-1.7x and headlight
    1.2-1.6x (the steps 7-8 development condition). pose_jitter: design lights, cube centre +-1.5 mm and 0.5-2 deg
    rotation, unknown to the estimator.
Per state and camera, as an auto-exposure camera (``render_step8.py``): metering frame at e = 1 (also the AE-off
frame), ``exposure.choose_exposure`` on it (image + calibration + commanded pose only), exposed frame at e if e < 1.

Budget and stopping rule (frozen): at most 160 renders in this one process; state i is started only if at least 8
renders remain (4 metering + at most 4 exposed), so every rendered state is AE-complete; the states are taken in plan
order and the first state that does not fit ends the run (the rule depends only on render counts, never on any
estimator output). Before every render the process waits while MemAvailable < 5 GB (pause, logged).

Outputs: out/step9_images.npz (not committed), out/step9_inputs.json (estimator / camera input), out/step9_labels.json
(TEST LABELS ONLY), step9_manifest.json (per-image SHA-256, timing, memory, pauses), png/step9_*.png (samples).
Run (WSL, worktree root): LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/render_step9.py [--dry-run]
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

from rubiknetic.cube_logic import GeometricCube, random_scramble, to_string  # noqa: E402
from rubiknetic.cube_logic import HOME_POSITIONS  # noqa: E402
from rubiknetic.cube_logic.notation import FACE_NORMAL  # noqa: E402
from rubiknetic.cube_physics.m1_model import cubie_name  # noqa: E402
from rubiknetic.perception import exposure as X  # noqa: E402
from rubiknetic.perception import facelets as FL  # noqa: E402
from rubiknetic.perception.camera import free_camera, free_camera_params  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402

FIXED_NAMES = list(RP.FIXED)
SEED_BLOCK = tuple(range(34700, 34740))        # G5 development seed block (D47 step 9)
SCRAMBLE_LEN = 25
STREAM = 11
CONDS = ("clean", "light_shade", "bright", "pose_jitter")
ORIENTS = ("O0_nominal", "O1_Ry90", "O2_Ry180", "O3_Rx90")
ARMB = ("B_grasp_open", "B_away", "B_mid")
B_BLEND = 0.6
MAX_RENDERS = 160
MIN_REMAINING_TO_START = 8
MEM_MIN_GB = 5.0
MEM_WAIT_S = 30
MEM_WAIT_MAX_S = 4 * 3600


def plan9() -> list[tuple[int, str, str, str]]:
    """(seed, orientation, arm-B posture, condition) for the 40 states, in render order."""
    return [(s, ORIENTS[(i // 4) % 4], ARMB[i % 3], CONDS[i % 4]) for i, s in enumerate(SEED_BLOCK)]


def mem_available_gb() -> float:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024 ** 2
    return 0.0


def main() -> None:
    dry = "--dry-run" in sys.argv
    pauses = []

    def wait_for_memory(tag: str) -> None:
        if dry:
            return
        t0, mem = time.perf_counter(), mem_available_gb()
        if mem >= MEM_MIN_GB:
            return
        print(f"PAUSE ({tag}): MemAvailable {mem:.2f} GB < {MEM_MIN_GB} GB; waiting", flush=True)
        while mem < MEM_MIN_GB:
            if time.perf_counter() - t0 > MEM_WAIT_MAX_S:
                raise RuntimeError("memory did not recover within the wait limit")
            time.sleep(MEM_WAIT_S)
            mem = mem_available_gb()
        pauses.append({"at": tag, "waited_s": round(time.perf_counter() - t0, 1), "mem_after_gb": round(mem, 2)})
        print(f"RESUME ({tag}) after {pauses[-1]['waited_s']} s: MemAvailable {mem:.2f} GB", flush=True)

    wait_for_memory("start")
    mem0 = mem_available_gb()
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
        wait_for_memory(f"render {n_done[0]}")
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
    stop_note = "all 40 planned states rendered"

    def save_partial() -> None:                     # keep whatever was rendered if a later step fails
        if not dry and images and not saved[0]:
            np.savez_compressed(HERE / "out" / "step9_images_partial.npz", rgb=np.stack(images))
    atexit.register(save_partial)
    for si, (seed, oname, bmode, cond) in enumerate(plan9()):
        if MAX_RENDERS - n_done[0] < MIN_REMAINING_TO_START:
            stop_note = (f"stopping rule: state {si} (seed {seed}) not started, {MAX_RENDERS - n_done[0]} renders "
                         f"left < {MIN_REMAINING_TO_START}")
            print(stop_note, flush=True)
            break
        rng = np.random.default_rng([47, seed, STREAM])
        scramble = random_scramble(SCRAMBLE_LEN, seed)
        g = GeometricCube().apply_all(list(scramble))
        js = FK.robot_joint_state(bmode, ik, th, fk.b_qpos0(), B_BLEND)
        pose_robot(js)
        R_cmd = RP.ORIENT[oname] @ R_nom
        dt, dR = np.zeros(3), np.eye(3)
        if cond == "pose_jitter":
            dt = rng.uniform(-1.5e-3, 1.5e-3, 3)
            dR = RP.small_rotation(rng, float(rng.uniform(0.5, 2.0)))
        d.qpos[core_adr:core_adr + 3] = C0 + dt
        d.qpos[core_adr + 3:core_adr + 7] = RP.quat(dR @ R_cmd)
        RP.set_cubies(m, d, g)
        reset_visuals()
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
            vis = {"light_scale": scale.tolist(), "light_tint": tint.tolist(), "headlight_scale": float(hs),
                   "sticker_shade_rel_sd": 0.04}
        mujoco.mj_forward(m, d)                          # kinematics only; no mj_step anywhere
        ta, tb, tc = RP.labels_from_cubies(m, d, design.pitch), RP.labels_from_stickers(m, d, design), FL.from_geometric(g)
        assert ta == tb == tc, "label routes disagree"
        L_cond = get_lights()
        met_rows = {n: render(n, "meter") for n in FIXED_NAMES}          # 1. metering frames (design exposure)
        ex = {}
        for n in FIXED_NAMES:                                            # 2. exposure decisions (camera side)
            if dry:
                ex[n] = {"e": 1.0, "note": "dry run"}
                continue
            _, xinfo = X.choose_exposure(images[met_rows[n]], calib[n], design_cal, R_cmd, C0, model, 1.0, E8.AE8)
            ex[n] = xinfo
        need = [n for n in FIXED_NAMES if ex[n]["e"] < 1.0]
        exp_rows = {}
        for n in need:                                                   # 3. exposed frames (always fit: >= 8 left)
            set_lights(L_cond, ex[n]["e"])
            exp_rows[n] = render(n, f"exposed_e{ex[n]['e']}")
            set_lights(L_cond, 1.0)
        for n in FIXED_NAMES:
            if n not in need:
                exp_rows[n] = None                                       # e = 1: the metering frame is read
        states.append({"set": "B", "index": si, "seed": seed, "scramble": to_string(scramble),
                       "orientation": oname, "arm_B": bmode, "condition": cond, "truth_facelets": "".join(ta),
                       "cube_pose_error": {"dt_mm": (dt * 1e3).round(3).tolist(), "rot_deg": float(np.degrees(
                           np.arccos(np.clip((np.trace(dR) - 1) / 2, -1, 1))))}, "visual": vis})
        inputs.append({"set": "B", "index": si, "assumed_cube_pose": {"R": R_cmd.tolist(), "t": C0.tolist()},
                       "robot_joint_state": js, "cameras": FIXED_NAMES,
                       "metering_rows": [met_rows[n] for n in FIXED_NAMES], "exposed_rows": exp_rows,
                       "ae_complete": True, "exposure": ex})
        print("B", si, seed, oname, bmode, cond, {n[:9]: ex[n]["e"] for n in FIXED_NAMES}, "renders", n_done[0],
              flush=True)
    if dry:
        print(json.dumps({"dry_run": True, "planned_renders_metering_only": n_done[0], "stop": stop_note,
                          "emission_max": emission_max, "wall_s": time.perf_counter() - t_all}))
        return
    ren.close()

    imgs = np.stack(images)
    out = HERE / "out"
    np.savez_compressed(out / "step9_images.npz", rgb=imgs)
    saved[0] = True
    (out / "step9_labels.json").write_text(json.dumps({"note": "TEST LABELS ONLY (simulator truth); never estimator "
                                                       "input", "states": states}, indent=1))
    (out / "step9_inputs.json").write_text(json.dumps({"note": "CAMERA / ESTIMATOR INPUT besides images and "
                                                       "calibration.json: commanded cube pose, robot joint state (FK "
                                                       "occlusion mask), per-camera exposure decisions made from the "
                                                       "metering frames", "states": inputs}, indent=1))
    rs = np.array(render_s)
    manifest = {"status": "UNSCORED DEVELOPMENT renders (D47 step 9 battery; not held-out evidence)",
                "seed_block": [SEED_BLOCK[0], SEED_BLOCK[-1]], "n_states_rendered": len(states),
                "stop": stop_note, "n_renders": int(len(images)), "max_renders": MAX_RENDERS, "kinds": kinds,
                "plan": [list(x) for x in plan9()], "image_size": [RP.W, RP.H], "mujoco_version": mujoco.__version__,
                "renderer": "mujoco.Renderer offscreen, MUJOCO_GL=" + os.environ["MUJOCO_GL"],
                "LP_NUM_THREADS": os.environ.get("LP_NUM_THREADS"), "mem_available_gb_at_start": round(mem0, 2),
                "memory_pauses": pauses, "material_emission_max": emission_max,
                "render_s_median": float(np.median(rs)), "render_s_max": float(rs.max()), "rss_mb_max": rss(),
                "wall_s": time.perf_counter() - t_all,
                "images_sha256_all": hashlib.sha256(imgs.tobytes()).hexdigest(),
                "image_sha256": [hashlib.sha256(np.ascontiguousarray(i).tobytes()).hexdigest() for i in images]}
    (HERE / "step9_manifest.json").write_text(json.dumps(manifest, indent=1))
    png = HERE / "png"
    first_bright = next(x for x in inputs if states[x["index"]]["condition"] == "bright")
    cam = FIXED_NAMES[2]
    RP.write_png(png / "step9_bright_az240_metering.png", images[first_bright["metering_rows"][2]])
    if first_bright["exposed_rows"].get(cam) is not None:
        RP.write_png(png / "step9_bright_az240_exposed.png", images[first_bright["exposed_rows"][cam]])
    RP.write_png(png / "step9_clean_low_az30.png", images[inputs[0]["metering_rows"][3]])
    print(json.dumps({k: v for k, v in manifest.items() if k not in ("image_sha256", "kinds", "plan")}, indent=1))


if __name__ == "__main__":
    main()
