"""D47 step 6 (UNSCORED, 2026-12-19): robot self-model occluders from forward kinematics.

What it computes: for a ROBOT JOINT STATE only (arm A and arm B joint angles, gripper joint angles, the stand's
commanded height), the world-frame vertices of every robot geom (arm links, grippers, knuckles, fingers, pads,
fingertips, the F/T disc) and of the cube stand. These are passed to ``rubiknetic.perception.occlusion`` as convex
occluders. This is robot-encoder information (what the real robot knows through its joint encoders and its own CAD),
never cube state: the cube's joints stay at the model's qpos0 and no cube body, geom or joint is read.

Method: build the frozen G2 scene (``two_arm.build(1.0, 0.30, 0.8)``, as ``render_probe.py``), set only the listed
robot joints in a fresh qpos (qpos0 otherwise), call ``mujoco.mj_kinematics`` (forward kinematics; no physics step,
no contact, no model change), and transform each geom to world as a triangle mesh: mesh geoms -> the compiled mesh
(vertices and faces); boxes -> 8 corners, 12 triangles; cylinders -> 2 x 16 rim points, side and cap triangles.
Only geoms in the groups the renderer draws (0-2, ``max_group``) are used: the group-3 collision meshes duplicate the
visual links, and the group-3 pad boxes are not drawn, so in these renders they hide nothing (a first version that
included them masked correctly read stickers behind the invisible pads). On a real robot the occluder model must be
the physically visible geometry, pads included.
``hull=True`` gives the coarser per-geom convex-hull point sets instead (``scipy.spatial.ConvexHull``).

Used by ``evaluate_step6.py`` (existing images) and ``render_step6.py`` (fresh renders).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco  # noqa: E402
import numpy as np  # noqa: E402
from scipy.spatial import ConvexHull  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_probe as RP  # noqa: E402  (scene builder and the stored grasp IK; its main() is not run)

ROBOT_ROOTS = ("link_base", "B_link_base", "stand")


def robot_joint_state(bmode: str, ik: dict, theta: float, b_qpos0: list[float] | None = None,
                      b_blend: float = 0.0) -> dict:
    """Joint name -> value for the D47 posing (``render_probe``/``render_step5``): arm A at the stored grasp IK with the
    gripper at the calibrated width; arm B at its grasp IK with the gripper open (``B_grasp_open``), left at qpos0
    (``B_away``), or ``b_blend`` of the way from its qpos0 angles ``b_qpos0`` to the grasp IK with the gripper open
    (``B_mid``); stand lowered. Only robot joints."""
    js = {j: float(q) for j, q in zip(RP.TA.bm.ARM_JOINTS, ik["A"]["q"])}
    js.update({j: float(theta) for j in RP.TA.bm.GRIPPER_JOINTS})
    if bmode in ("B_grasp_open", "B_mid"):
        w = 1.0 if bmode == "B_grasp_open" else float(b_blend)
        q0 = b_qpos0 if bmode == "B_mid" else [0.0] * len(RP.TA.bm.ARM_JOINTS)
        js.update({"B_" + j: float(a + w * (q - a)) for j, q, a in zip(RP.TA.bm.ARM_JOINTS, ik["B"]["q"], q0)})
        js.update({"B_" + j: 0.0 for j in RP.TA.bm.GRIPPER_JOINTS})
    elif bmode != "B_away":
        raise ValueError(bmode)
    js["stand_z"] = -float(RP.TA.STAND_DROP)
    return js


class RobotFK:
    """Forward kinematics of the robot geoms of the G2 scene (one model build; reusable for many joint states)."""

    def __init__(self, m=None, hull: bool = False, max_group: int = 2):
        if m is None:
            m, *_ = RP.TA.build(1.0, 0.30, 0.8)
        self.m = m
        self.d = mujoco.MjData(m)
        names = [m.body(i).name for i in range(m.nbody)]

        def root(b):
            while m.body_parentid[b] != 0:
                b = m.body_parentid[b]
            return names[b]

        self.geoms, self.local = [], []
        for g in range(m.ngeom):
            b = int(m.geom_bodyid[g])
            if b == 0 or root(b) not in ROBOT_ROOTS:
                continue
            tp = int(m.geom_type[g])
            if int(m.geom_group[g]) > max_group:
                continue
            if tp == mujoco.mjtGeom.mjGEOM_MESH:
                mid = int(m.geom_dataid[g])
                v = m.mesh_vert[m.mesh_vertadr[mid]:m.mesh_vertadr[mid] + m.mesh_vertnum[mid]].astype(float)
                f = m.mesh_face[m.mesh_faceadr[mid]:m.mesh_faceadr[mid] + m.mesh_facenum[mid]].astype(int)
            elif tp == mujoco.mjtGeom.mjGEOM_BOX:
                sx, sy, sz = m.geom_size[g]
                v = np.array([[x * sx, y * sy, z * sz] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
                f = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6],
                              [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
            elif tp == mujoco.mjtGeom.mjGEOM_CYLINDER:
                r, hz = m.geom_size[g][:2]
                a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
                ring = np.stack([r * np.cos(a), r * np.sin(a)], 1)
                v = np.concatenate([np.c_[ring, np.full(16, -hz)], np.c_[ring, np.full(16, hz)]])
                k = np.arange(16)
                k1 = (k + 1) % 16
                f = np.concatenate([np.c_[k, k1, k + 16], np.c_[k1, k1 + 16, k + 16], np.c_[np.zeros(14, int), k[1:15],
                                    k[2:16]], np.c_[np.full(14, 16), k[1:15] + 16, k[2:16] + 16]])
            else:
                raise ValueError(f"unsupported robot geom type {tp} ({m.geom(g).name})")
            if hull:
                v, f = v[ConvexHull(v).vertices], None
            self.geoms.append(g)
            self.local.append((v, f))
        self.part_names = [f"{names[m.geom_bodyid[g]]}/{m.geom(g).name or g}" for g in self.geoms]

    def b_qpos0(self) -> list[float]:
        return [float(self.m.qpos0[self.m.jnt_qposadr[self.m.joint("B_" + j).id]]) for j in RP.TA.bm.ARM_JOINTS]

    def parts(self, joint_state: dict) -> list:
        """One world-frame part per robot geom for ``joint_state``: (V, F) triangle meshes (or hull point arrays if
        ``hull``). The cube's joints stay at qpos0 and are never read."""
        m, d = self.m, self.d
        d.qpos[:] = m.qpos0
        for name, val in joint_state.items():
            d.qpos[m.jnt_qposadr[m.joint(name).id]] = val
        mujoco.mj_kinematics(m, d)
        out = []
        for g, (v, f) in zip(self.geoms, self.local):
            w = d.geom_xpos[g] + v @ d.geom_xmat[g].reshape(3, 3).T
            out.append(w if f is None else (w, f))
        return out
