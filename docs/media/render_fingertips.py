"""Run (WSL): MUJOCO_GL=egl PYTHONPATH=src:docs/media python -B docs/media/render_fingertips.py [out_dir]
Outputs used in docs/media: A_az120.png -> fingertips_armA_stabiliser.png, B_az120.png -> fingertips_armB_turner.png,
tips_both_with_cube.png -> fingertips_grasp_cube.png.

Close-up renders of the real fingertips on both G2 grippers, from the frozen G2 scene builder (posed kinematically
from the committed G2 record, as docs/media/render_scene.py; no mj_step). Fingertips tinted for visibility."""
import json, os, sys
from pathlib import Path
os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco, numpy as np
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "experiments" / "D18_two_arm_m7"))
sys.path.insert(0, str(REPO / "docs" / "paper" / "figs"))
import two_arm as TA
from render_scene import write_png
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
rec = json.loads((REPO / "experiments/E8_scored_g2/results/G2-2/U_s30100.json").read_text())
ikr = rec["scene"]["ik"]
m, p, info, _, _, half = TA.build(1.0, 0.30, 0.8)
d = mujoco.MjData(m)
J = lambda pre: [m.jnt_qposadr[m.joint(pre + j).id] for j in TA.bm.ARM_JOINTS]
d.qpos[J("")] = ikr["A"]["q"]; d.qpos[J("B_")] = ikr["B"]["q"]
th = float(TA.LY.calib()["theta_at_calib_width_rad"])
for pre in ("", "B_"):
    d.qpos[[m.jnt_qposadr[m.joint(pre + j).id] for j in TA.bm.GRIPPER_JOINTS]] = th
d.qpos[m.jnt_qposadr[m.joint("stand_z").id]] = -TA.STAND_DROP
mujoco.mj_forward(m, d)
tipA = [m.geom(n).id for n in TA.H.FINGERTIPS]
tipB = [m.geom("B_" + n.replace("p97", "c1")).id for n in TA.H.FINGERTIPS]
for g in tipA: m.geom_rgba[g] = [0.25, 0.45, 0.80, 1]
for g in tipB: m.geom_rgba[g] = [0.95, 0.55, 0.15, 1]
print("tip sizes (half, m):", [list(np.round(m.geom_size[g], 4)) for g in tipA + tipB])
cube_geoms = set(TA.CubeReadout(m, p.pitch).geom_ids)
cube_bodies = {int(m.geom_bodyid[g]) for g in cube_geoms}
allcube = [g for g in range(m.ngeom) if int(m.geom_bodyid[g]) in cube_bodies]
W, H = 1600, 1200
m.vis.global_.offwidth, m.vis.global_.offheight = W, H
m.vis.quality.offsamples = 8
r = mujoco.Renderer(m, H, W)
def shot(name, lookat, dist, az, el, hide_cube):
    saved = m.geom_rgba[allcube].copy()
    if hide_cube: m.geom_rgba[allcube, 3] = 0.0
    cam = mujoco.MjvCamera(); cam.lookat[:] = lookat; cam.distance = dist; cam.azimuth = az; cam.elevation = el
    r.update_scene(d, cam); write_png(OUT / name, r.render())
    m.geom_rgba[allcube] = saved
    print("wrote", name)
cA = d.geom_xpos[tipA].mean(0); cB = d.geom_xpos[tipB].mean(0); C = np.array(info["cube_centre"])
rootA = int(m.body_rootid[m.geom_bodyid[tipA[0]]]); rootB = int(m.body_rootid[m.geom_bodyid[tipB[0]]])
print("roots", rootA, rootB)
def hide_root(root): return [g for g in range(m.ngeom) if int(m.body_rootid[m.geom_bodyid[g]]) == root]
stand = [g for g in range(m.ngeom) if "stand" in (m.body(int(m.geom_bodyid[g])).name or "")]
def shot2(name, lookat, dist, az, el, hide):
    saved = m.geom_rgba.copy()
    m.geom_rgba[hide, 3] = 0.0
    cam = mujoco.MjvCamera(); cam.lookat[:] = lookat; cam.distance = dist; cam.azimuth = az; cam.elevation = el
    r.update_scene(d, cam); write_png(OUT / name, r.render()); m.geom_rgba[:] = saved; print("wrote", name)
hA = allcube + hide_root(rootB) + stand
hB = allcube + hide_root(rootA) + stand
for az in (60, 120):
    shot2(f"A_az{az}.png", cA, 0.16, az, -25, hA)
    shot2(f"B_az{az}.png", cB, 0.16, az + 180, -25, hB)
# Both grippers on the cube (fingertips_grasp_cube.png); same pose, cube shown.
shot("tips_both_with_cube.png", C, 0.34, 140, -18, False)
