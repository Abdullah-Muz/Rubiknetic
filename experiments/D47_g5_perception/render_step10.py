"""D47 step 10 renders (UNSCORED; DEVELOPMENT; 2026-12-19): the 22 step-9 battery states seen again after ONE commanded
whole-cube reorientation each (view 2), for the paired fusion evaluation of ``evaluate_step10.py``. Settings, plan,
budget and analysis were committed and pushed BEFORE this script was run (see README step 10, item 2).

Same scene, posing, label routes and exposure emulation as ``render_step9.py`` (kinematics only: mj_forward, never
mj_step; in-memory visual fields only; free cameras; no model or frozen file changed), 640 x 480.

Plan (frozen; no new seed is drawn):
  * states: the 22 rendered step-9 battery states, i = 0..21, seed s = 34700 + i (the registered G5-development block;
    the same cube states). Cube state = random_scramble(25, s), as step 9.
  * commanded reorientation: view 1 was ORIENTS[(i // 4) % 4]; view 2 is the NEXT development orientation
    ORIENTS[((i // 4) % 4 + 1) % 4] (O0 -> Ry90 -> Ry180 -> Rx90 -> O0), i.e. the commanded whole-cube rotation
    R_rel = ORIENT[o2] @ ORIENT[o1]^T, with arm A at the same grasp and arm B in the same posture as view 1 (a kinematic
    stand-in for a regrip / carry: the robot's commanded pose change is known, the cube is posed, never simulated).
  * nuisance: lights, light directions, headlight and sticker shades are IDENTICAL to view 1 (stream
    default_rng([47, s, 11]) replayed exactly as render_step9.py; checked against the step-9 labels before rendering).
    pose_jitter states get a NEW cube-in-grip pose error for view 2 (a regrip leaves a new error), same distribution
    (+-1.5 mm, 0.5-2 deg), from the new stream default_rng([47, s, 12]) of the same registered seed; other conditions
    have no pose error, as in step 9.
  * exposure: LAGGED (design Q-AB): each camera keeps the exposure factor its auto-exposure chose at view 1
    (step9_inputs.json); no metering frame is taken for view 2. One frame per camera: 4 renders per state, 88 in all.
  * budget: at most 100 renders in this one process (88 planned; no fresh states: one fresh paired state would cost
    about 11 renders and give no rate information); wait while MemAvailable < 5 GB before every render.

Outputs: out/step10_images.npz (not committed), out/step10_inputs.json (estimator input: commanded view-2 pose, robot
joint state, lagged exposure factors), out/step10_labels.json (TEST LABELS ONLY; must equal the step-9 labels in the
cube frame), step10_manifest.json (per-image SHA-256, timing, memory), png/step10_*.png (samples).
Run (WSL, worktree root): LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/render_step10.py [--dry-run]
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
import render_probe as RP  # noqa: E402
import render_step9 as R9  # noqa: E402  (plan constants only; its main() is not run)
import robot_fk as FK  # noqa: E402

from rubiknetic.cube_logic import GeometricCube, random_scramble  # noqa: E402
from rubiknetic.cube_logic import HOME_POSITIONS  # noqa: E402
from rubiknetic.cube_logic.notation import FACE_NORMAL  # noqa: E402
from rubiknetic.cube_physics.m1_model import cubie_name  # noqa: E402
from rubiknetic.perception import facelets as FL  # noqa: E402
from rubiknetic.perception.camera import free_camera, free_camera_params  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402

FIXED_NAMES = list(RP.FIXED)
N_STATES = 22
STREAM_VIEW2 = 12
MAX_RENDERS = 100
MEM_MIN_GB = 5.0
MEM_WAIT_S = 30
MEM_WAIT_MAX_S = 4 * 3600


def plan10() -> list[dict]:
    """Per state: seed, view-1 and view-2 orientation, arm-B posture, condition."""
    out = []
    for i, (seed, o1, bmode, cond) in enumerate(R9.plan9()[:N_STATES]):
        k = R9.ORIENTS.index(o1)
        out.append({"index": i, "seed": seed, "o1": o1, "o2": R9.ORIENTS[(k + 1) % 4], "arm_B": bmode,
                    "condition": cond})
    return out


def main() -> None:
    dry = "--dry-run" in sys.argv
    pauses = []

    def wait_for_memory(tag: str) -> None:
        if dry:
            return
        t0, mem = time.perf_counter(), R9.mem_available_gb()
        if mem >= MEM_MIN_GB:
            return
        print(f"PAUSE ({tag}): MemAvailable {mem:.2f} GB < {MEM_MIN_GB} GB; waiting", flush=True)
        while mem < MEM_MIN_GB:
            if time.perf_counter() - t0 > MEM_WAIT_MAX_S:
                raise RuntimeError("memory did not recover within the wait limit")
            time.sleep(MEM_WAIT_S)
            mem = R9.mem_available_gb()
        pauses.append({"at": tag, "waited_s": round(time.perf_counter() - t0, 1), "mem_after_gb": round(mem, 2)})
        print(f"RESUME ({tag}) after {pauses[-1]['waited_s']} s: MemAvailable {mem:.2f} GB", flush=True)

    wait_for_memory("start")
    mem0 = R9.mem_available_gb()
    t_all = time.perf_counter()
    rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # noqa: E731
    in9 = json.loads((HERE / "out" / "step9_inputs.json").read_text())["states"]
    lab9 = json.loads((HERE / "out" / "step9_labels.json").read_text())["states"]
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
    for pl in plan10():
        i, seed, cond = pl["index"], pl["seed"], pl["condition"]
        assert in9[i]["index"] == i and lab9[i]["seed"] == seed and lab9[i]["condition"] == cond
        assert lab9[i]["orientation"] == pl["o1"] and lab9[i]["arm_B"] == pl["arm_B"]
        # ---- replay view 1's nuisance stream exactly (render_step9.py order) ----
        rng = np.random.default_rng([47, seed, R9.STREAM])
        g = GeometricCube().apply_all(list(random_scramble(R9.SCRAMBLE_LEN, seed)))
        js = FK.robot_joint_state(pl["arm_B"], ik, th, fk.b_qpos0(), R9.B_BLEND)
        assert all(abs(js[k] - in9[i]["robot_joint_state"][k]) < 1e-12 for k in js), "robot joint state differs"
        pose_robot(js)
        dt1, dR1 = np.zeros(3), np.eye(3)
        if cond == "pose_jitter":
            dt1 = rng.uniform(-1.5e-3, 1.5e-3, 3)
            dR1 = RP.small_rotation(rng, float(rng.uniform(0.5, 2.0)))
            pe = lab9[i]["cube_pose_error"]
            assert np.allclose((dt1 * 1e3).round(3), pe["dt_mm"]), "view-1 pose replay differs"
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
            v9 = lab9[i]["visual"]
            assert np.allclose(scale, v9["light_scale"]) and np.allclose(tint, v9["light_tint"]) and \
                abs(hs - v9["headlight_scale"]) < 1e-12, "view-1 lighting replay differs"
        # ---- view 2: commanded reorientation, new pose error for pose_jitter (stream 12) ----
        R_cmd2 = RP.ORIENT[pl["o2"]] @ R_nom
        dt2, dR2 = np.zeros(3), np.eye(3)
        if cond == "pose_jitter":
            rng2 = np.random.default_rng([47, seed, STREAM_VIEW2])
            dt2 = rng2.uniform(-1.5e-3, 1.5e-3, 3)
            dR2 = RP.small_rotation(rng2, float(rng2.uniform(0.5, 2.0)))
        d.qpos[core_adr:core_adr + 3] = C0 + dt2
        d.qpos[core_adr + 3:core_adr + 7] = RP.quat(dR2 @ R_cmd2)
        RP.set_cubies(m, d, g)
        mujoco.mj_forward(m, d)                          # kinematics only; no mj_step anywhere
        ta, tb, tc = RP.labels_from_cubies(m, d, design.pitch), RP.labels_from_stickers(m, d, design), FL.from_geometric(g)
        assert ta == tb == tc, "label routes disagree"
        assert "".join(ta) == lab9[i]["truth_facelets"], "view-2 cube-frame labels differ from view 1"
        L_cond = get_lights()
        e_lag = {n: float(in9[i]["exposure"][n]["e"]) for n in FIXED_NAMES}
        rows = {}
        for n in FIXED_NAMES:
            set_lights(L_cond, e_lag[n])
            rows[n] = render(n, f"view2_e{e_lag[n]}")
            set_lights(L_cond, 1.0)
        R_rel = RP.ORIENT[pl["o2"]] @ RP.ORIENT[pl["o1"]].T
        states.append({"set": "R", "index": i, "seed": seed, "orientation_view1": pl["o1"],
                       "orientation_view2": pl["o2"], "arm_B": pl["arm_B"], "condition": cond,
                       "truth_facelets": "".join(ta),
                       "cube_pose_error_view2": {"dt_mm": (dt2 * 1e3).round(3).tolist(), "rot_deg": float(np.degrees(
                           np.arccos(np.clip((np.trace(dR2) - 1) / 2, -1, 1))))}, "visual": vis})
        inputs.append({"set": "R", "index": i, "assumed_cube_pose": {"R": R_cmd2.tolist(), "t": C0.tolist()},
                       "commanded_reorientation_world": R_rel.round(12).tolist(),
                       "view1_assumed_cube_pose": in9[i]["assumed_cube_pose"],
                       "robot_joint_state": js, "cameras": FIXED_NAMES, "image_rows": [rows[n] for n in FIXED_NAMES],
                       "exposure": {n: {"e": e_lag[n], "source": "lagged from view 1 (step-9 auto-exposure)"}
                                    for n in FIXED_NAMES}})
        print("R", i, seed, pl["o1"], "->", pl["o2"], pl["arm_B"], cond, {n[:9]: e_lag[n] for n in FIXED_NAMES},
              "renders", n_done[0], flush=True)
    if dry:
        print(json.dumps({"dry_run": True, "planned_renders": n_done[0], "states": len(states),
                          "wall_s": time.perf_counter() - t_all}))
        return
    ren.close()
    imgs = np.stack(images)
    out = HERE / "out"
    np.savez_compressed(out / "step10_images.npz", rgb=imgs)
    (out / "step10_labels.json").write_text(json.dumps({"note": "TEST LABELS ONLY (simulator truth); never estimator "
                                                        "input", "states": states}, indent=1))
    (out / "step10_inputs.json").write_text(json.dumps({"note": "CAMERA / ESTIMATOR INPUT besides images and "
                                                        "calibration.json: commanded view-2 cube pose, the commanded "
                                                        "reorientation, robot joint state (FK occlusion mask), lagged "
                                                        "exposure factors", "states": inputs}, indent=1))
    rs = np.array(render_s)
    manifest = {"status": "UNSCORED DEVELOPMENT renders (D47 step 10: view 2 of the 22 step-9 battery states after one "
                          "commanded reorientation; not held-out evidence)",
                "seed_block": "34700-34721 (registered G5 development, step 9); view-2 pose stream [47, s, 12]",
                "n_states": len(states), "n_renders": int(len(images)), "max_renders": MAX_RENDERS, "kinds": kinds,
                "plan": plan10(), "image_size": [RP.W, RP.H], "mujoco_version": mujoco.__version__,
                "renderer": "mujoco.Renderer offscreen, MUJOCO_GL=" + os.environ["MUJOCO_GL"],
                "LP_NUM_THREADS": os.environ.get("LP_NUM_THREADS"), "mem_available_gb_at_start": round(mem0, 2),
                "memory_pauses": pauses, "render_s_median": float(np.median(rs)), "render_s_max": float(rs.max()),
                "rss_mb_max": rss(), "wall_s": time.perf_counter() - t_all,
                "images_sha256_all": hashlib.sha256(imgs.tobytes()).hexdigest(),
                "image_sha256": [hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest() for x in images]}
    (HERE / "step10_manifest.json").write_text(json.dumps(manifest, indent=1))
    png = HERE / "png"
    RP.write_png(png / "step10_R00_view2_rig_az240.png", images[inputs[0]["image_rows"][2]])
    RP.write_png(png / "step10_R04_view2_low_az30.png", images[inputs[4]["image_rows"][3]])
    print(json.dumps({k: v for k, v in manifest.items() if k not in ("image_sha256", "kinds", "plan")}, indent=1))


if __name__ == "__main__":
    main()
