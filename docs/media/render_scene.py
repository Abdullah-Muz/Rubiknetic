"""Render the G2 two-arm scene (the paper's Fig. 1; the paper is kept outside this repository).
Kinematic posing only: no simulation step is taken.

The scene is built by the frozen G2 scene builder (experiments/D18_two_arm_m7/two_arm.py `build`, default G2 settings:
L = 1.0 m, H = 0.30 m, pad mu 0.8, F/T sensor, stickers and visual environment on). Nothing in any model or controller
file is changed; only the in-memory offscreen-buffer size is raised for rendering.
Pose (all from committed data or the builder's own deterministic layout):
  * arm A and arm B joint angles = the grasp-pose IK solution stored in the committed scored record
    experiments/E8_scored_g2/results/G2-2/U_s30100.json (scene.ik.A.q, scene.ik.B.q); checked against the builder's
    own solution;
  * both grippers at the layout's calibrated 57 mm width (gripper calibration theta_at_calib_width_rad, as layout.py's
    grasp-pose contact check), i.e. fingertips on the cube faces;
  * cube solved at the nominal centre; the stand lowered by its 30 mm drop (as after the start sequence).
This is therefore an illustration of the nominal grasp configuration, not a frame from a simulated trial.
Outputs: fig_scene.png (whole scene) and fig_scene_closeup.png (cube and fingertips).
Run (WSL): MUJOCO_GL=egl PYTHONPATH=src python -B docs/media/render_scene.py
"""
from __future__ import annotations

import json
import os
import struct
import sys
import zlib
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]   # docs/media -> repository root (moved from docs/paper/figs 2026-12-20)
sys.path.insert(0, str(REPO / "experiments" / "D18_two_arm_m7"))
import two_arm as TA  # noqa: E402

RECORD = REPO / "experiments" / "E8_scored_g2" / "results" / "G2-2" / "U_s30100.json"


def write_png(path: Path, rgb: np.ndarray) -> None:
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[i].astype(np.uint8).tobytes() for i in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def main() -> None:
    rec = json.loads(RECORD.read_text())
    ikr = rec["scene"]["ik"]
    m, p, info, _, _, half = TA.build(1.0, 0.30, 0.8)
    for arm in ("A", "B"):
        dq = np.max(np.abs(np.array(info["ik"][arm]["q"]) - np.array(ikr[arm]["q"])))
        print(f"arm {arm}: |record q - builder q| max {dq:.2e} rad")
        assert dq < 1e-6, dq
    d = mujoco.MjData(m)
    J = lambda pre: [m.jnt_qposadr[m.joint(pre + j).id] for j in TA.bm.ARM_JOINTS]  # noqa: E731
    d.qpos[J("")] = ikr["A"]["q"]
    d.qpos[J("B_")] = ikr["B"]["q"]
    th = float(TA.LY.calib()["theta_at_calib_width_rad"])
    for pre in ("", "B_"):
        d.qpos[[m.jnt_qposadr[m.joint(pre + j).id] for j in TA.bm.GRIPPER_JOINTS]] = th
    d.qpos[m.jnt_qposadr[m.joint("stand_z").id]] = -TA.STAND_DROP
    mujoco.mj_forward(m, d)               # kinematics + collision detection only; no mj_step
    # report fingertip-cube penetration at this posed configuration (illustration sanity check)
    tips = [m.geom(n).id for n in TA.H.FINGERTIPS] + [m.geom("B_" + n.replace("p97", "c1")).id for n in TA.H.FINGERTIPS]
    cub = set(TA.CubeReadout(m, p.pitch).geom_ids)
    worst = 0.0
    for c in d.contact[: d.ncon]:
        if (c.geom1 in tips and c.geom2 in cub) or (c.geom2 in tips and c.geom1 in cub):
            worst = min(worst, float(c.dist))
    print(f"posed fingertip-cubie contacts: deepest {-worst * 1e3:.2f} mm")

    W, Hh = 2000, 1300
    m.vis.global_.offwidth, m.vis.global_.offheight = W, Hh
    m.vis.quality.offsamples = 8
    C = np.array(info["cube_centre"])
    views = {  # name: (width, height, camera, rows kept after rendering (crops empty sky / floor))
        "fig_scene.png": (W, Hh, dict(lookat=C + np.array([0, 0, 0.06]), distance=1.30, azimuth=-62, elevation=-14), (130, 1200)),
        "fig_scene_closeup.png": (1300, 1300, dict(lookat=C + np.array([0, 0, 0.01]), distance=0.40, azimuth=-70,
                                                   elevation=-38), (300, 1300)),
    }
    for name, (w, h, cam_kw, (r0, r1)) in views.items():
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        for k, v in cam_kw.items():
            setattr(cam, k, v)
        r = mujoco.Renderer(m, height=h, width=w)
        try:
            r.update_scene(d, camera=cam)
            img = r.render()
        finally:
            r.close()
        img = img[r0:r1]
        write_png(HERE / name, img)
        print("wrote", name, img.shape)


if __name__ == "__main__":
    main()
