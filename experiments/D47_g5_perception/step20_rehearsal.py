"""D47 step 20 (DEVELOPMENT; UNSCORED): the render script to its very end WITHOUT MuJoCo. ``render_step18._render`` runs unchanged; mujoco, render_probe and
robot_fk are replaced by stand-ins that give the same kinds of objects (numpy arrays with MuJoCo's shapes): arm A from the robot's model file
(step19_arm), pictures from the ray caster of step 18, robot shapes from the real mesh files or, without them, from boxes. Then the trial check and the
walk-through read what was saved. **What this cannot show:** anything MuJoCo itself does (contacts, light, shadows, the renderer).
  python step20_rehearsal.py FOLDER     full size (40 copies, real meshes); the folder must lie outside the experiment folder"""
from __future__ import annotations

import json
import shutil
import sys
import types
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
from scipy.spatial.transform import Rotation  # noqa: E402

import render_step18 as RS  # noqa: E402
import step18_render_plan as P  # noqa: E402
import step18_synth as SY  # noqa: E402
import step19_arm as A  # noqa: E402
from rubiknetic.perception import facelets as FL  # noqa: E402
from rubiknetic.perception.camera import free_camera  # noqa: E402

BOX_V = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
BOX_F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
ARM = [f"joint{i}" for i in range(1, 8)]
JOINTS = {**{n: i for i, n in enumerate(ARM)}, "stand_z": 7, "core_free": 8}          # the last one takes 7 numbers
BODIES = ["world", "link_base", "B_link_base", "core", "xarm_gripper_base_link", *[f"{s}_{p}" for s in ("left", "right") for p in ("finger", "outer_knuckle", "inner_knuckle")]]


def quat(R) -> np.ndarray:
    x, y, z, w = Rotation.from_matrix(R).as_quat()
    return np.array([w, x, y, z])


def matrix(q) -> np.ndarray:
    return Rotation.from_quat([q[1], q[2], q[3], q[0]]).as_matrix()


def stl(path: Path) -> tuple[np.ndarray, np.ndarray]:
    b = path.read_bytes()
    n = int(np.frombuffer(b, "<u4", 1, 80)[0])
    t = np.frombuffer(b, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)["v"].reshape(-1, 3).astype(float)
    v, inv = np.unique(t, axis=0, return_inverse=True)                    # MuJoCo merges equal vertices of an STL file
    f = np.asarray(inv).reshape(-1, 3)
    return v, f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]


def shapes(meshes: bool) -> list[tuple[str, int, np.ndarray, np.ndarray]]:
    """[(name, joint frame 0-7 (7: gripper), vertices, triangles)] of arm A."""
    if meshes:
        import step20_gate as G
        root = G.robot_root()
        a = [(f"link{i}", i - 1, *stl(root / f"src/xarm_ros2/xarm_description/meshes/xarm7_1305/visual/link{i}.stl")) for i in range(1, 8)]
        a += [(n, 7, *stl(root / f"g2_meshes/{n}_g2.stl")) for n in ("base_link", "left_finger", "right_finger")]
        return [(n, k, v * (1e-3 if np.abs(v).max() > 5 else 1.0), f) for n, k, v, f in a]
    boxes = [(np.array(lo), np.array(hi)) for lo, hi in SY.FINGERS]
    return [(f"box{i}", 7, BOX_V * (hi - lo) / 2 + (hi + lo) / 2 @ SY.R_GT0.T + SY.T_GT0, BOX_F) for i, (lo, hi) in enumerate(boxes)]


def stand_ins(meshes: bool) -> dict[str, types.ModuleType]:
    arm, ik, shape = A.Arm(), A.stored(), shapes(meshes)

    class Data:
        def __init__(self, m):
            self.qpos, self.ncon, self.contact = m.qpos0.copy(), 0, []
            self.xpos, self.xmat = np.zeros((len(BODIES), 3)), np.zeros((len(BODIES), 9))
            self.geom_xpos, self.geom_xmat = np.zeros((len(shape), 3)), np.zeros((len(shape), 9))

    def forward(m, d):
        q = d.qpos[:7]
        (R, t), _ = arm.fk(q)
        frames, Rj, tj = [], *arm.base
        for (Rl, tl), a in zip(arm.links, q):
            tj, Rj = Rj @ tl + tj, Rj @ Rl @ Rotation.from_rotvec([0, 0, a]).as_matrix()
            frames.append((Rj, tj))
        frames.append((R, t))
        b, c = BODIES.index("xarm_gripper_base_link"), BODIES.index("core")
        d.xpos[b], d.xmat[b] = t, R.ravel()
        d.xpos[c], d.xmat[c] = d.qpos[8:11], matrix(d.qpos[11:15]).ravel()
        for i, (_, k, _, _) in enumerate(shape):
            d.geom_xpos[i], d.geom_xmat[i] = frames[k][1], frames[k][0].ravel()
    named = lambda names: lambda n: types.SimpleNamespace(id=names[n] if isinstance(names, dict) else names.index(n))  # noqa: E731
    head = types.SimpleNamespace(diffuse=np.full(3, 0.4, np.float32), ambient=np.full(3, 0.1, np.float32), specular=np.zeros(3, np.float32))
    m = types.SimpleNamespace(
        vis=types.SimpleNamespace(global_=types.SimpleNamespace(fovy=45.0), headlight=head), nlight=2, light_diffuse=np.ones((2, 3), np.float32),
        light_specular=np.zeros((2, 3), np.float32), light_ambient=np.zeros((2, 3), np.float32), jnt_qposadr=np.arange(9), joint=named(JOINTS), body=named(BODIES),
        jnt_range=np.concatenate([arm.lim, np.zeros((2, 2))]), geom_bodyid=np.zeros(len(shape), int), body_rootid=np.arange(len(BODIES)),
        qpos0=np.r_[np.zeros(8), SY.T0, quat(SY.R_CUBE0)])

    class Renderer:
        def __init__(self, model, H, W):
            self.H, self.W = H, W

        def update_scene(self, d, camera):
            c = free_camera("x", camera.lookat, camera.distance, camera.azimuth, camera.elevation, self.W, self.H, 45.0)
            (Rg, tg), _ = arm.fk(d.qpos[:7])
            self.im = SY.cast(c, matrix(d.qpos[11:15]), d.qpos[8:11].copy(), Rg @ SY.R_GT0, Rg @ SY.T_GT0 + tg, np.array([0.3, -0.2, 0.93]), gain=float(m.light_diffuse[0, 0]))

        def render(self):
            return self.im

        def close(self):
            pass
    mj = types.ModuleType("mujoco")
    mj.__version__ = "stand-in"
    mj.MjData, mj.mj_forward, mj.Renderer = Data, forward, Renderer
    mj.MjvCamera = lambda: types.SimpleNamespace(type=0, lookat=np.zeros(3), distance=0.0, azimuth=0.0, elevation=0.0)
    mj.mjtCamera = types.SimpleNamespace(mjCAMERA_FREE=0)

    def solve(model, d, body, t, R, seeds):
        q, ep, er = arm.ik(R, t, seeds[0])
        return q, ep, float(np.degrees(er))
    rp = types.ModuleType("render_probe")
    ta = types.SimpleNamespace(
        build=lambda *a: (m, types.SimpleNamespace(pitch=0.019, gap=5e-5), {"cube_centre": SY.T0.tolist()}, None, None, None), STICKER_HALF=0.0065, STICKER_T=0.0002,
        FACE_RGBA={k: [*v, 1] for k, v in SY.COLOURS.items()}, LY=types.SimpleNamespace(calib=lambda: {"theta_at_calib_width_rad": 0.3}, ik=solve),
        bm=types.SimpleNamespace(ARM_JOINTS=ARM))
    rp.TA, rp.RECORD, rp.quat, rp.W, rp.H, rp.LOOKAT, rp.DIST = ta, A.RECORD, quat, SY.W, SY.H, SY.T0, 0.6
    rp.FIXED = {"rig_az60_el-30": (60, -30), "rig_az270_el15": (270, 15), "rig_az240_el-60": (240, -60), "low_az30_el15": (30, 15)}
    kept = {}
    rp.set_cubies = lambda model, d, cube: kept.update(cube=cube)
    rp.labels_from_cubies = rp.labels_from_stickers = lambda model, d, x: FL.from_geometric(kept["cube"])
    fk = types.ModuleType("robot_fk")
    fk.robot_joint_state = lambda b, ik0, th, q0, blend: {**{j: float(q) for j, q in zip(ARM, ik0["A"]["q"])}, "stand_z": -0.03}
    fk.RobotFK = lambda model: types.SimpleNamespace(b_qpos0=lambda: [0.0] * 7, geoms=list(range(len(shape))), local=[(v, f) for _, _, v, f in shape],
                                                     part_names=[n for n, *_ in shape])
    assert ik["A"]["gripper_base"]
    return {"mujoco": mj, "render_probe": rp, "robot_fk": fk}


def render_trial(home: Path, meshes: bool, setitem, setattr_) -> Path:
    """``render_step18.render("T", 0)`` with stand-ins, writing below ``home``. ``setitem`` / ``setattr_``: undoable setters (pytest's monkeypatch)."""
    (home / "out").mkdir(parents=True)
    shutil.copy(HERE / "results_step19_reach.json", home)
    for k, v in stand_ins(meshes).items():
        setitem(sys.modules, k, v)
    setattr_(RS, "HERE", home)
    setattr_(P, "refusals", lambda: [])
    setattr_(RS.CS, "code_state", lambda: {"commit": "0" * 40, "clean": True, "differs": [], "files": 0})
    RS.render("T", 0, None)
    return home / "out"


def main() -> int:
    home = Path(sys.argv[1]).resolve()
    if HERE in (home, *home.parents) or home.exists():
        raise SystemExit("give a new folder outside the experiment folder")
    out = render_trial(home, True, lambda d, k, v: d.__setitem__(k, v), setattr)
    print({p.name: p.stat().st_size for p in sorted((home).rglob("step18_T*"))})
    import step20_trial_check as TC
    import step20_walk as WK
    r = TC.check(out)
    print(json.dumps(r))
    w = WK.walk(out)
    print(json.dumps(w))
    return 0 if r["ok"] and w["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
