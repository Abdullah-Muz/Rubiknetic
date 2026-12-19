"""Real render + estimate executor for the G5 scored runner (WRITTEN, NEVER RUN; DRAFT PROPOSAL; NOT IN FORCE).

``FACT``: no line of ``RealRenderEstimateExecutor.run_trial`` has been executed. It is a thin adapter over the D47
development code as of ``e32ff89`` (``render_step9.py`` per-state body: kinematic posing with ``mj_forward`` only,
per-camera auto-exposure from a metering frame, step-9 nuisance ranges; ``evaluate_step9`` / ``alias_margin``
estimator settings STEP9 + ALIAS10; step-10 rule A3 for the bump's required shift) and is expected to need debugging
at its first real use. ``REAL_EXECUTION_ENABLED = False``: ``run_trial`` raises, and the CLI refuses ``--executor
real`` before any start. Enabling it needs: the G5 placeholders decided (PH-1, PH-2, PH-3, PH-13 at least), the
estimator revision of the parallel D47 work frozen, a reviewed smoke run on development seeds, and the user's
approval. mujoco and the D47 modules are imported lazily inside ``_scene`` (importing this module loads neither).

Per trial (``PROPOSAL``; mirrors render_step9 unless stated):
  1. cube state = ``random_scramble(scramble_len, draw_seed)`` set on the 26 cubie joints; whole-cube orientation
     ``trials.ORIENTATIONS[orientation]`` (world frame) applied before the nominal core rotation; arm B posture
     ``arm_b`` (PH-13; development postures until planner postures exist);
  2. visual nuisance from ``numpy.random.default_rng(visual_stream)`` in the step-9 development ranges per condition
     (S8 held-out ranges: PH-14, not wired: ``NotImplementedError``);
  3. three label routes (cubie bodies, sticker geoms, cube_logic) must agree -> ``labels.truth_facelets`` (test labels,
     attached after the estimate; the verdict re-derives truth independently and requires equality);
  4. bump trial: the bumped camera is RENDERED from its nominal pose rotated by sign * deg about its pan (camera up) or
     tilt (camera right) axis; the estimator gets the nominal calibration (= a camera bumped after calibration);
     ``bump_label.required_shift_px`` = plateau shift with the true (bumped) camera minus the predicted mean
     displacement of the projected sticker centres (README step 10, A3; sign convention to be checked at first use);
  5. metering frame per camera at e = 1, ``exposure.choose_exposure``, exposed frame where e < 1 (PH-2 auto-exposure);
  6. ``estimator.estimate`` with robot FK occlusion parts and exposure metadata -> ``contract.from_estimate(...).record()``;
  7. arrays: the frames read by the estimator (compressed npz), so the record audit can recompute the observation.
"""
from __future__ import annotations

import io
import sys
import time
from pathlib import Path

import numpy as np

from .runio import sha

REAL_EXECUTION_ENABLED = False
NAME = "real_render_estimate_v0"
REPO = Path(__file__).resolve().parents[3]
D47 = REPO / "experiments" / "D47_g5_perception"
B_BLEND = 0.6                                    # render_step9.B_BLEND
ARTIFACTS = ("experiments/D47_g5_perception/calibration.json", "experiments/D47_g5_perception/render_probe.py",
             "experiments/D47_g5_perception/robot_fk.py", "experiments/D47_g5_perception/evaluate_step8.py",
             "experiments/D47_g5_perception/evaluate_step9.py", "experiments/D47_g5_perception/alias_margin.py")


class RealRenderEstimateExecutor:
    name = NAME

    def __init__(self, root: Path = REPO):
        self.root = Path(root)
        self._s = None

    def describe(self) -> dict:
        arts = {}
        for rel in ARTIFACTS:
            p = self.root / rel
            arts[rel] = sha(p.read_bytes()) if p.exists() else None
        return {"name": NAME, "artifacts": arts, "never_run": True, "enabled": REAL_EXECUTION_ENABLED}

    # ------------------------------------------------------------------------------------------------- scene
    def _scene(self):
        if self._s is not None:
            return self._s
        import json
        import os
        os.environ.setdefault("MUJOCO_GL", "egl")
        import mujoco
        sys.path.insert(0, str(D47))
        import alias_margin as AM            # STEP9 + ALIAS10 (= AM.NEW)
        import evaluate_step8 as E8
        import render_probe as RP
        import robot_fk as FK

        from rubiknetic.perception.camera import free_camera, load_calibration
        from rubiknetic.perception.colour import ColourModel
        from rubiknetic.perception.cube_model import CubeDesign
        from rubiknetic.perception import exposure as X
        cal = json.loads((D47 / "calibration.json").read_text())
        calib = {c.name: c for c in load_calibration(D47 / "calibration.json")}
        scheme = cal["meta"]["colour_scheme"]
        model = ColourModel(tuple(scheme), np.array([scheme[k] for k in scheme], float))
        m, p, info, _, _, _ = RP.TA.build(1.0, 0.30, 0.8)
        d = mujoco.MjData(m)
        mujoco.mj_forward(m, d)
        s = type("Scene", (), {})()
        s.mujoco, s.RP, s.FK, s.X, s.m, s.d = mujoco, RP, FK, X, m, d
        s.cfg, s.ae = AM.NEW, E8.AE8
        s.model = X.extended_gains(model, E8.GAIN_LOW)
        s.model_meter = model
        s.calib, s.design_cal = calib, CubeDesign(**cal["meta"]["design"])
        s.design = CubeDesign(float(p.pitch), float(p.gap), float(RP.TA.STICKER_HALF), float(RP.TA.STICKER_T))
        s.fk = FK.RobotFK(m)
        s.ik = json.loads(RP.RECORD.read_text())["scene"]["ik"]
        s.th = float(RP.TA.LY.calib()["theta_at_calib_width_rad"])
        s.core_adr = m.jnt_qposadr[m.joint("core_free").id]
        s.R_nom = d.xmat[m.body("core").id].reshape(3, 3).copy()
        s.C0 = np.array(info["cube_centre"], float)
        s.fovy = float(m.vis.global_.fovy)
        s.nominal = {n: free_camera(n, RP.LOOKAT, RP.DIST, az, el, RP.W, RP.H, s.fovy) for n, (az, el) in RP.FIXED.items()}
        s.light0 = (m.light_diffuse.copy(), m.light_dir.copy(), m.light_specular.copy(), m.vis.headlight.diffuse.copy(),
                    m.vis.headlight.ambient.copy(), m.light_ambient.copy(), m.vis.headlight.specular.copy())
        from rubiknetic.cube_logic import HOME_POSITIONS
        from rubiknetic.cube_logic.notation import FACE_NORMAL
        from rubiknetic.cube_physics.m1_model import cubie_name
        s.st_ids = [m.geom(f"{cubie_name(h)}_st{f}").id for h in HOME_POSITIONS for f, n in FACE_NORMAL.items()
                    if np.dot(h, n) == 1]
        s.rgba0 = m.geom_rgba[s.st_ids].copy()
        s.ren = mujoco.Renderer(m, RP.H, RP.W)
        self._s = s
        return s

    def _render(self, s, cam) -> np.ndarray:
        from rubiknetic.perception.camera import free_camera_params
        cp = free_camera_params(cam.pos, cam.pos + 0.4 * cam.forward)
        c = s.mujoco.MjvCamera()
        c.type = s.mujoco.mjtCamera.mjCAMERA_FREE
        c.lookat[:] = cp["lookat"]
        c.distance, c.azimuth, c.elevation = cp["distance"], cp["azimuth"], cp["elevation"]
        s.ren.update_scene(s.d, camera=c)
        return s.ren.render().copy()

    # -------------------------------------------------------------------------------------------------- trial
    def run_trial(self, trial: dict, config: dict):
        if not REAL_EXECUTION_ENABLED:
            raise RuntimeError("real execution is disabled (REAL_EXECUTION_ENABLED = False): never run")
        if config.get("camera_model") not in (None, "noiseless_pinhole"):
            raise NotImplementedError("PH-1 sensor model not wired into the real executor")
        if trial["stage"] == "S8":
            raise NotImplementedError("PH-14 held-out visual ranges not wired into the real executor")
        from rubiknetic.cube_logic import GeometricCube, random_scramble
        from rubiknetic.perception import contract as CT
        from rubiknetic.perception import estimator as EST
        from rubiknetic.perception import facelets as FL
        from rubiknetic.perception.cube_model import place

        from . import trials as T
        sys.path.insert(0, str(D47))
        from step9_tools import perturb
        s = self._scene()
        m, d, RP = s.m, s.d, s.RP
        t0 = time.perf_counter()
        rng = np.random.default_rng(trial["visual_stream"])
        g = GeometricCube().apply_all(list(random_scramble(int(config["scramble_len"]), int(trial["draw_seed"]))))
        js = s.FK.robot_joint_state(trial["arm_b"], s.ik, s.th, s.fk.b_qpos0(), B_BLEND)
        d.qpos[:] = m.qpos0
        for name, val in js.items():
            d.qpos[m.jnt_qposadr[m.joint(name).id]] = val
        R_cmd = np.array(T.ORIENTATIONS[trial["orientation"]], float) @ s.R_nom
        dt, dR = np.zeros(3), np.eye(3)
        if trial["condition"] == "pose_jitter":
            dt = rng.uniform(-1.5e-3, 1.5e-3, 3)
            dR = RP.small_rotation(rng, float(rng.uniform(0.5, 2.0)))
        d.qpos[s.core_adr:s.core_adr + 3] = s.C0 + dt
        d.qpos[s.core_adr + 3:s.core_adr + 7] = RP.quat(dR @ R_cmd)
        RP.set_cubies(m, d, g)
        L0 = s.light0
        m.light_diffuse[:], m.light_dir[:], m.light_specular[:] = L0[0], L0[1], L0[2]
        m.vis.headlight.diffuse[:], m.vis.headlight.ambient[:] = L0[3], L0[4]
        m.light_ambient[:], m.vis.headlight.specular[:] = L0[5], L0[6]
        m.geom_rgba[s.st_ids] = s.rgba0
        if trial["condition"] in ("light_shade", "bright"):
            lo, hi = (1.3, 1.7) if trial["condition"] == "bright" else (0.6, 1.4)
            scale = rng.uniform(lo, hi, m.nlight)
            tint = 1 + rng.uniform(-0.08, 0.08, 3)
            m.light_diffuse[:] = np.clip(L0[0] * scale[:, None] * tint[None], 0, 1)
            for li in range(m.nlight):
                v = RP.small_rotation(rng, float(rng.uniform(5, 20))) @ L0[1][li]
                m.light_dir[li] = v / np.linalg.norm(v)
            hs = rng.uniform(1.2, 1.6) if trial["condition"] == "bright" else rng.uniform(0.6, 1.4)
            m.vis.headlight.diffuse[:] = np.clip(L0[3] * hs, 0, 1)
            m.geom_rgba[s.st_ids, :3] = np.clip(s.rgba0[:, :3] * (1 + rng.normal(0, 0.04, (len(s.st_ids), 3))), 0, 1)
        s.mujoco.mj_forward(m, d)                      # kinematics only; never mj_step
        ta = RP.labels_from_cubies(m, d, s.design.pitch)
        tb = RP.labels_from_stickers(m, d, s.design)
        tc = FL.from_geometric(g)
        names = list(config["cameras"])
        true_cam = dict(s.nominal)
        bump = trial.get("bump")
        if bump:
            axis = (0, 1, 0) if bump["axis"] == "pan" else (1, 0, 0)
            true_cam[bump["camera"]] = perturb(s.nominal[bump["camera"]], rot_axis=axis,
                                               rot_deg=float(bump["sign"]) * float(bump["deg"]))
        lights = (m.light_diffuse.copy(), m.light_specular.copy(), m.light_ambient.copy(),
                  m.vis.headlight.diffuse.copy(), m.vis.headlight.ambient.copy(), m.vis.headlight.specular.copy())

        def set_e(e):
            m.light_diffuse[:], m.light_specular[:], m.light_ambient[:] = lights[0] * e, lights[1] * e, lights[2] * e
            m.vis.headlight.diffuse[:], m.vis.headlight.ambient[:], m.vis.headlight.specular[:] = (
                lights[3] * e, lights[4] * e, lights[5] * e)

        frames, exps, n_render = {}, {}, 0
        for n in names:
            img = self._render(s, true_cam[n])
            n_render += 1
            _, xinfo = s.X.choose_exposure(img, s.calib[n], s.design_cal, R_cmd, s.C0, s.model_meter, 1.0, s.ae)
            e = float(xinfo["e"])
            if e < 1.0:
                set_e(e)
                img = self._render(s, true_cam[n])
                n_render += 1
                set_e(1.0)
            frames[n], exps[n] = img, e
        imgs = [frames[n] for n in names]
        parts = s.fk.parts(js)
        t1 = time.perf_counter()
        est = EST.estimate(imgs, [s.calib[n] for n in names], s.design_cal, R_cmd, s.C0, s.model, s.cfg,
                           robot_parts=parts, exposures=[exps[n] for n in names])
        obs = CT.from_estimate(est, imgs, time.perf_counter() - t1).record()
        bump_label = None
        if bump:
            k = names.index(bump["camera"])
            _, infos = EST.align_cameras(imgs, [true_cam[n] if n == bump["camera"] else s.calib[n] for n in names],
                                         s.design_cal, R_cmd, s.C0, s.cfg, parts, [exps[n] for n in names])
            exact = np.array(infos[k]["shift_px"], float)
            X3 = place(s.design_cal, R_cmd, s.C0)[0]
            uv_t, _ = true_cam[bump["camera"]].project(X3)
            uv_c, _ = s.calib[bump["camera"]].project(X3)
            disp = np.mean(uv_t - uv_c, axis=0)
            bump_label = {"camera": bump["camera"], "required_shift_px": (exact - disp).round(3).tolist(),
                          "plateau_shift_true_camera_px": exact.round(3).tolist(),
                          "predicted_mean_displacement_px": disp.round(3).tolist()}
        buf = io.BytesIO()
        np.savez_compressed(buf, rgb=np.stack(imgs), cameras=np.array(names))
        return ({"observation": obs, "labels": {"truth_facelets": "".join(ta), "routes_agree": ta == tb == tc,
                                                "note": "TEST LABELS ONLY; attached after the estimate"},
                 "bump_label": bump_label,
                 "estimator_inputs": {"assumed_cube_pose": {"R": R_cmd.tolist(), "t": s.C0.tolist()},
                                      "robot_joint_state": js, "exposure": exps, "cameras": names},
                 "harness": {"renders": n_render, "wall_s": round(time.perf_counter() - t0, 3),
                             "estimate_s": round(time.perf_counter() - t1, 3),
                             "cube_pose_error": {"dt_mm": (dt * 1e3).round(3).tolist()}}},
                {"images": buf.getvalue()})
