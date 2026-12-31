"""What the tiny MuJoCo test loads (UNSCORED; G6_COMPILER_GUARD_2026-12-24.md, section 9): a made-up model, built and asked in the way of the compiler's real scene (D17 ``robot_spec``, D18 ``add_ft_sensor`` and
``layout``, D22 ``reach.Scene``, D33 ``stand_dist``), and in the same phases: everything is built before "ready", one question comes after it. No robot, compiler, planner or private file; no step.
The same file runs inside the guard and, for the numbers to compare with, outside."""
import hashlib
import os
from pathlib import Path

import mujoco
import numpy as np

import g6_compile_inside as I

MODEL = Path(__file__).resolve().parents[2] / "tiny/generated/tiny.xml"
G = mujoco.mjtGeom
KINDS = ("geom_type", "geom_size", "geom_pos", "geom_quat", "geom_rbound", "body_mass", "body_inertia", "body_ipos", "body_iquat", "mesh_vert", "mesh_face", "mesh_normal", "mesh_graph")


def stage(n: int, what: str) -> None:
    """On the error output, which is shown if a signal ends the process. Four lines at most, so that MuJoCo's own words still fit."""
    os.write(2, f"stage {n}: {what}\n".encode())


def arm_spec(tag: str):
    """As ``robot_spec``: read the file, switch the pad off, put a fingertip box in its place."""
    sp = mujoco.MjSpec.from_file(str(MODEL))
    pad = sp.geom("pad")
    pad.contype, pad.conaffinity = 0, 0
    tip = pad.parent.add_geom()
    tip.name, tip.type, tip.size = f"fingertip_{tag}", G.mjGEOM_BOX, [0.02, 0.02, 0.02]
    tip.pos, tip.quat = [float(x) for x in pad.pos], list(pad.quat)
    tip.contype, tip.conaffinity, tip.condim, tip.priority = 1, 1, 4, 1
    tip.friction, tip.mass = [0.8, 0.005, 0.0001], 0.005
    return sp


def sensor(sp) -> None:
    """As ``add_ft_sensor``: a welded body with a disc, a site, a force and a torque sensor."""
    fb = sp.body("link").add_body(name="ft_sensor", pos=[0.01, 0.0, 0.13], quat=[1.0, 0.0, 0.0, 0.0])
    fb.mass, fb.inertia, fb.explicitinertial = 0.1, [1e-5, 1e-5, 1e-5], True
    disc = fb.add_geom()
    disc.name, disc.type, disc.size = "ft_disc", G.mjGEOM_CYLINDER, [0.015, 0.005, 0]
    disc.density = 0.0
    st = sp.body("hand").add_site()
    st.name = "ft_site"
    for name, kind in (("ft_force", mujoco.mjtSensor.mjSENS_FORCE), ("ft_torque", mujoco.mjtSensor.mjSENS_TORQUE)):
        se = sp.add_sensor()
        se.name, se.type, se.objtype, se.objname = name, kind, mujoco.mjtObj.mjOBJ_SITE, "ft_site"


def no_keys(sp) -> None:
    for key in list(sp.keys):
        sp.delete(key)


def scene():
    """As ``reach.Scene``: two arms from two specs joined to one, a table plane, boxes that can be moved, exclusions, margins."""
    parent, bsp = arm_spec("a"), arm_spec("b")
    sensor(bsp)
    for sp in (parent, bsp):
        no_keys(sp)
        for side in ("left", "right"):
            for g in sp.body(f"{side}_finger").geoms:
                if g.type == G.mjGEOM_MESH:
                    g.contype, g.conaffinity = 1, 1
    fr = parent.worldbody.add_frame(pos=[0.08, 0, 0], quat=[0, 0, 0, 1.0])
    fr.attach_body(bsp.body("base"), "B_", "")
    table = parent.worldbody.add_geom()
    table.name, table.type, table.size, table.pos = "table", G.mjGEOM_PLANE, [3, 3, 0.01], [0, 0, 0]
    for name, size in (("cube", [0.03, 0.03, 0.03]), ("stand", [0.02, 0.02, 0.01])):
        b = parent.worldbody.add_body(name=name, pos=[0, 0, 5.0], mocap=True)
        g = b.add_geom()
        g.name, g.type, g.size = name, G.mjGEOM_BOX, size
    for b in ("base", "B_base"):
        ex = parent.add_exclude()
        ex.bodyname1, ex.bodyname2 = "world", b
    m = parent.compile()
    m.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_GRAVITY
    coll = (m.geom_contype != 0) | (m.geom_conaffinity != 0)
    m.geom_margin[coll] = 0.010
    m.geom_gap[:] = 0.0
    return m, mujoco.MjData(m)


def one_arm() -> dict:
    """As ``arm_model`` and the search for a posture in ``layout.py``."""
    sp = arm_spec("a")
    no_keys(sp)
    m = sp.compile()
    d = mujoco.MjData(m)
    b = m.body("hand").id
    jp, jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
    d.qpos[:] = [0.3, 0.2, 0.1, 0.1]
    mujoco.mj_kinematics(m, d)
    mujoco.mj_comPos(m, d)
    mujoco.mj_jacBody(m, d, jp, jr, b)
    return {"hand": [float(x) for x in d.xpos[b]], "jacobian": [float(x) for x in (*jp.ravel(), *jr.ravel())], "model": fingerprint(m)}


def fingerprint(m) -> dict:
    """The finished model in a few numbers: any difference in meshes, hulls or masses shows."""
    return {k: hashlib.sha256(np.ascontiguousarray(getattr(m, k)).tobytes()).hexdigest() for k in KINDS}


def question(m, d) -> dict:
    """As ``Scene.check`` and ``stand_dist``: postures, collisions, one distance."""
    d.qpos[:] = [0.05, 0.02, 0.1, 0.1, -0.05, 0.02, 0.1, 0.1]
    for name, pos in (("cube", [0.04, 0.0, 0.16]), ("stand", [0.04, 0.2, 0.05])):
        d.mocap_pos[m.body_mocapid[m.body(name).id]] = pos
    mujoco.mj_kinematics(m, d)
    mujoco.mj_collision(m, d)
    names = {int(getattr(G, f"mjGEOM_{k.upper()}")): k for k in ("plane", "cylinder", "box", "mesh")}
    kind = lambda g: names.get(int(m.geom_type[g]), "other")  # noqa: E731
    contacts = [[m.geom(int(c.geom1)).name, m.geom(int(c.geom2)).name, float(c.dist), [float(x) for x in c.pos]] for c in (d.contact[i] for i in range(d.ncon))]
    pairs = sorted({" and ".join(sorted((kind(int(d.contact[i].geom1)), kind(int(d.contact[i].geom2))))) for i in range(d.ncon)})
    between = np.zeros(6)
    far = float(mujoco.mj_geomDistance(m, d, m.geom("link_egg").id, m.geom("stand").id, 0.5, between))
    return {"contacts": contacts, "pairs": pairs, "distance": far, "between": [float(x) for x in between]}


def prepare() -> dict:
    I.one_thread()                                     # the very functions of the real start
    I.no_timer()
    stage(1, "MuJoCo imported, threads off, timer set")
    arm = one_arm()
    stage(2, "a model with meshes built and asked for a posture")
    m, d = scene()
    model = fingerprint(m)
    before = question(m, d)
    stage(3, "the scene of two arms built and asked for collisions; next: the files and the clock are closed")

    def loaded() -> dict:
        stage(4, "after ready")
        return {"loaded": True, "arm": arm, "model": model, "before": before, "after": question(m, d)}
    return {"loaded": loaded}
