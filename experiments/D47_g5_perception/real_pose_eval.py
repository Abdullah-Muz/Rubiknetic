"""D47 step 11 item 1 (UNSCORED; DEVELOPMENT PLUMBING; 2026-12-19): real-pose evaluation harness.

Reads a D50 tour recording folder (``experiments/D50_tour_gif/make_tour_gif.py record`` on branch ``g4-tour-gif``):
``model.mjb`` (the exact model that was stepped), ``qpos.npy`` (full qpos every 0.07 s of simulated time) and
``labels.json`` (the executor phase of every pose). It picks evaluation instants around every real handoff (a real
regrip: the giver's fingers leave, the receiver's fingers arrive), renders the four fixed G5 cameras from the saved
state, runs the full current G5 pipeline on each view and fuses the two views of each handoff, then scores against
ground truth computed from the cube's simulated pose.

Nothing here steps physics: poses are set into an MjData and ``mj_forward`` (render side) / ``mj_kinematics``
(ground truth, robot FK) are called; there is no call to the physics step function anywhere in this file. No model or
frozen file is changed; lights are scaled in memory only (camera exposure emulation, as D47 steps 8-10).

EVALUATION RULE (fixed and committed and pushed BEFORE any render of a recording; PROPOSAL, development only)
R1 Instants. For each handoff k in the recording (phase family H1..H6 = A gives the cube to B; R1..R6 = B gives it to
   A; the handoff id is the phase-name text after the first "_"): view 1 = the last recorded pose BEFORE the first pose
   of H1_k (R1_k): the giver holds the cube alone and the receiver is at its pre-grasp; view 2 = the last recorded pose
   of H6_k (R6_k): the receiver holds the cube alone, the giver has released and retreated, after the settle. A
   handoff is used only if its H6_k (R6_k) block spans >= MIN_SETTLE_S of simulated time (the settle was recorded),
   and both poses carry a robot belief (R2). Handoffs are taken in recording order. Nothing else is selected.
R2 Runtime cube pose (the ONLY pose the estimator and the exposure rule read): the robot's belief, from robot joint
   state and the executor phase only (seq_tour's cube_from_A / cube_from_B convention, FK of the holding gripper +
   an in-grip estimate). Custody starts at the first pose of phase H0 (arm A holds after the t0 grasp) with the
   in-grip estimate taken from the design setup pose (the model's compiled qpos0 core pose, orientation snapped to the
   cube lattice: model data defined before any simulation, never a recorded qpos). At the last pose of an H3_k block
   (both arms hold) custody passes to B, at the last pose of an R3_k block to A: the receiver's in-grip estimate is the
   current belief expressed in the receiver's gripper frame. Robot FK: ``mj_kinematics`` on a separate MjData that
   holds only robot joints (cube joints at qpos0, never read). The cube's simulated qpos is NOT an input.
R3 Images. The four fixed cameras of ``calibration.json`` (D47 option B rig), 640 x 480, rendered from the saved full
   qpos with ``mj_forward`` only. Exposure: per camera and view, one metering frame at the design exposure (e = 1),
   ``exposure.choose_exposure`` on it (metering image + calibration + belief pose), and an exposed frame at e if
   e < 1 (D47 step 9 camera model, both views metered; no lag). At most 16 renders per handoff.
R4 Pipeline (unchanged settings): estimator ``evaluate_step9.STEP9`` with the step-10 edge alias check
   (``alias_margin.ALIAS10``), the colour model's gain grid extended to ``GAIN_LOW``, exposure factors as camera
   metadata, the FK robot occlusion mask from the robot joint state; fusion ``fusion.fuse`` with
   ``FusionConfig(max_unknown=8)``, view 1 then view 2, each read with its own belief pose.
R5 Ground truth (scoring only): facelets from the cube's simulated pose by this file's own mapping
   (``TruthModel.truth_facelets``: cubie bodies relative to the core, rounded to the cube lattice, stickers carried to
   their current slots; tested against ``cube_logic`` and the D47 cubie and sticker routes). A view whose worst cubie
   is more than LATTICE_TOL_DEG from the lattice has no ground truth (reported, not scored). Outcomes per view and
   fused: identified (KNOWN and equal to the truth) / UNKNOWN / confident-wrong (KNOWN and different). The fused
   reading is scored against the view-2 truth; a truth change between the views is reported.
R6 Budget: at most 60 renders in ONE process (``--max-renders``, hard cap 60); a handoff is started only if 16 renders
   remain; MemAvailable >= 5 GB before every render (wait, then abort). Labels and results are written after the run;
   the images go to ``out/`` (git-ignored), their SHA-256 to the results file.

Separation (enforced in code and tested, ``tests/test_perception_real_pose.py``): ``split_qpos`` cuts a pose into
the robot joint state (dict of robot joints) and the cube's qpos columns. Runtime functions (``RUNTIME_FUNCTIONS``)
receive only images, robot joint state, phases, the belief and design data; the cube columns go only to
``TruthModel``; the full pose goes only to the renderer (``World``). A static test checks the runtime functions for
forbidden names, and a poison test changes the cube columns and checks that every runtime input is unchanged.

Run (WSL, worktree root; one process; only when ``free -g`` shows >= 5 GB available):
  LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B \\
      experiments/D47_g5_perception/real_pose_eval.py RUN_DIR --name NAME [--max-renders 60] [--dry-run] \\
      [--start-handoff K]   (K: skip the first K eligible handoffs; later shards run as separate, sequential
                             processes, each <= 60 renders; sharding does not change which instants are eligible)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import sys
import time
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------------------------------------------------ constants
MIN_SETTLE_S = 0.84            # H6/R6 nominal settle 1.0 s, poses every 0.07 s: >= 13 poses recorded
LATTICE_TOL_DEG = 15.0         # ground truth defined only if every cubie is within this of a lattice rotation
RENDERS_PER_HANDOFF = 16       # 2 views x 4 cameras x (metering + exposed)
HARD_MAX_RENDERS = 60
MEM_MIN_GB = 5.0
MEM_WAIT_S, MEM_WAIT_MAX_S = 30, 1800
CUSTODY_START = "H0"
TRANSFER_AT = {"H3": "B", "R3": "A"}            # last pose of this block: custody passes to that arm
HANDOFF_FAMILIES = {"H": ("A", "B"), "R": ("B", "A")}   # family -> (giver, receiver)
GRIPPER_BODY = {"A": "xarm_gripper_base_link", "B": "B_xarm_gripper_base_link"}
CUBE_JOINT_PREFIXES = ("core_free", "cubie_")
W, H = 640, 480

# Own copy of the facelet conventions (R5 independence): face normals in the cube frame (+x R, +y B, +z U) and each
# face's (up, right) directions as seen from outside in the standard URFDLB net; facelets row by row, top-left first.
FACE_NORMALS = {"U": (0, 0, 1), "R": (1, 0, 0), "F": (0, -1, 0), "D": (0, 0, -1), "L": (-1, 0, 0), "B": (0, 1, 0)}
NET_UP_RIGHT = {"U": ((0, 1, 0), (1, 0, 0)), "R": ((0, 0, 1), (0, 1, 0)), "F": ((0, 0, 1), (1, 0, 0)),
                "D": ((0, -1, 0), (1, 0, 0)), "L": ((0, 0, 1), (0, -1, 0)), "B": ((0, 0, 1), (-1, 0, 0))}
FACE_ORDER = "URFDLB"


def facelet_order() -> list[tuple[str, tuple[int, int, int]]]:
    """(face letter, slot position in {-1,0,1}^3) of the 54 facelets in URFDLB net order (own implementation)."""
    out = []
    for f in FACE_ORDER:
        n, (up, right) = np.array(FACE_NORMALS[f]), (np.array(v) for v in NET_UP_RIGHT[f])
        for r in (1, 0, -1):
            for c in (-1, 0, 1):
                out.append((f, tuple(int(v) for v in n + c * right + r * up)))
    return out


def cubie_body_name(home) -> str:
    return "cubie_" + "".join("n0p"[int(v) + 1] for v in home)


def home_positions() -> list[tuple[int, int, int]]:
    return [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]


# ------------------------------------------------------------------------------------------------- qpos separation
@dataclass(frozen=True)
class QposLayout:
    robot: tuple[tuple[str, int], ...]      # (joint name, qpos address) of every 1-dof robot joint
    cube_cols: tuple[int, ...]              # qpos columns of the cube's joints (core free joint + cubie joints)
    nq: int


def qpos_layout(m) -> QposLayout:
    robot, cube = [], []
    for j in range(m.njnt):
        name, adr, typ = m.joint(j).name, int(m.jnt_qposadr[j]), int(m.jnt_type[j])
        width = {0: 7, 1: 4, 2: 1, 3: 1}[typ]
        if name.startswith(CUBE_JOINT_PREFIXES):
            cube.extend(range(adr, adr + width))
        else:
            if width != 1:
                raise ValueError(f"robot joint {name} is not 1-dof")
            robot.append((name, adr))
    if len(robot) + len(cube) != m.nq:
        raise ValueError("qpos layout does not cover nq")
    return QposLayout(tuple(robot), tuple(cube), int(m.nq))


def split_qpos(layout: QposLayout, q: np.ndarray) -> tuple[dict, np.ndarray]:
    """(robot joint state {name: value}, cube qpos columns). The ONLY place a recorded pose is cut; the first part is
    runtime-legal (encoders), the second is ground truth for scoring only."""
    q = np.asarray(q, float)
    if q.shape != (layout.nq,):
        raise ValueError(f"pose has shape {q.shape}, expected ({layout.nq},)")
    return {n: float(q[a]) for n, a in layout.robot}, q[list(layout.cube_cols)].copy()


# --------------------------------------------------------------------------------------- RUNTIME side (robot belief)
@dataclass(frozen=True)
class Belief:
    R: np.ndarray            # cube -> world rotation the robot believes
    t: np.ndarray            # cube centre the robot believes
    holder: str


class GripperFK:
    """World poses of the two gripper base links from a ROBOT joint state only (separate MjData; cube joints stay at
    qpos0 and are never read or set; ``mj_kinematics``, no physics)."""

    def __init__(self, m):
        self.m, self.d = m, mujoco.MjData(m)
        self.ids = {k: m.body(v).id for k, v in GRIPPER_BODY.items()}
        self.robot_adr = dict(qpos_layout(m).robot)

    def poses(self, robot_joint_state: dict) -> dict:
        m, d = self.m, self.d
        d.qpos[:] = m.qpos0
        for name, val in robot_joint_state.items():
            d.qpos[self.robot_adr[name]] = val          # KeyError for anything that is not a robot joint
        mujoco.mj_kinematics(m, d)
        return {k: (d.xpos[b].copy(), d.xmat[b].reshape(3, 3).copy()) for k, b in self.ids.items()}


def snap_rotation(R: np.ndarray) -> np.ndarray:
    """Nearest proper lattice rotation (signed permutation, det +1); ValueError if R is far from every one."""
    R = np.asarray(R, float)
    S = np.zeros((3, 3))
    used: set = set()
    for col in np.argsort(-np.abs(R).max(0)):
        for row in np.argsort(-np.abs(R[:, col])):
            if row not in used:
                S[row, col] = np.sign(R[row, col]) or 1.0
                used.add(row)
                break
    if round(np.linalg.det(S)) != 1:
        raise ValueError("rotation is not near a proper lattice rotation")
    return S


def setup_prior(m) -> tuple[np.ndarray, np.ndarray]:
    """Design setup pose of the cube: the model's COMPILED qpos0 core pose (model data fixed before any simulation;
    not a recorded pose), orientation snapped to the lattice."""
    adr = int(m.jnt_qposadr[m.joint("core_free").id])
    R = np.zeros(9)
    mujoco.mju_quat2Mat(R, np.asarray(m.qpos0[adr + 3:adr + 7], float))
    return snap_rotation(R.reshape(3, 3)), np.asarray(m.qpos0[adr:adr + 3], float).copy()


def track_beliefs(gripper_poses: list[dict], phases: list[str], prior_R, prior_t) -> list[Belief | None]:
    """R2: the robot's cube-pose belief at every recorded pose (None before custody starts)."""
    out: list[Belief | None] = [None] * len(phases)
    holder, cin = None, None
    for i, ph in enumerate(phases):
        base = ph.split("_")[0]
        if holder is None:
            if base != CUSTODY_START:
                continue
            holder = "A"
            p, R = gripper_poses[i]["A"]
            cin = (R.T @ (np.asarray(prior_t, float) - p), R.T @ np.asarray(prior_R, float))
        p, R = gripper_poses[i][holder]
        bt, bR = p + R @ cin[0], R @ cin[1]
        out[i] = Belief(bR, bt, holder)
        if base in TRANSFER_AT and (i + 1 == len(phases) or phases[i + 1] != ph):
            holder = TRANSFER_AT[base]
            p2, R2 = gripper_poses[i][holder]
            cin = (R2.T @ (bt - p2), R2.T @ bR)
    return out


def select_handoffs(phases: list[str], times: list[float]) -> list[dict]:
    """R1: evaluation instants (view 1 = last pose before H1_k / R1_k, view 2 = last pose of H6_k / R6_k)."""
    found: dict = {}
    for i, ph in enumerate(phases):
        base, _, tag = ph.partition("_")
        if len(base) == 2 and base[0] in HANDOFF_FAMILIES and base[1] in "123456" and tag:
            e = found.setdefault((base[0], tag), {"first1": None, "six": []})
            if base[1] == "1" and e["first1"] is None:
                e["first1"] = i
            if base[1] == "6":
                e["six"].append(i)
    out = []
    for (fam, tag), e in found.items():
        rec = {"family": fam, "handoff": tag, "giver": HANDOFF_FAMILIES[fam][0],
               "receiver": HANDOFF_FAMILIES[fam][1], "used": False}
        if e["first1"] is None or e["first1"] == 0 or not e["six"]:
            out.append({**rec, "why_not": "incomplete handoff in the recording"})
            continue
        i1, i2 = e["first1"] - 1, e["six"][-1]
        settle = times[i2] - times[e["six"][0]]
        rec.update({"i1": i1, "i2": i2, "t1": times[i1], "t2": times[i2], "phase1": phases[i1],
                    "phase2": phases[i2], "settle_s": round(settle, 3)})
        if settle < MIN_SETTLE_S - 1e-9:
            out.append({**rec, "why_not": f"settle {settle:.2f} s < {MIN_SETTLE_S} s recorded"})
            continue
        out.append({**rec, "used": True})
    return sorted(out, key=lambda r: r.get("i1", 10 ** 9))


@dataclass
class RuntimeInputs:
    """Everything one view's estimate may read."""
    images: dict                   # camera name -> RGB uint8
    exposures: dict                # camera name -> exposure factor (camera metadata)
    robot_joint_state: dict
    belief: Belief
    info: dict = field(default_factory=dict)


def observe(shoot, cams: dict, belief: Belief, design, model, ae_cfg, names) -> tuple[dict, dict, dict]:
    """Camera side (R3): metering frame, exposure decision, exposed frame. ``shoot(name, e)`` returns an image; it is
    the only connection to the renderer."""
    from rubiknetic.perception import exposure as X
    imgs, exps, info = {}, {}, {}
    for n in names:
        met = shoot(n, 1.0)
        e, xi = X.choose_exposure(met, cams[n], design, belief.R, belief.t, model, 1.0, ae_cfg)
        imgs[n] = shoot(n, e) if e < 1.0 else met
        exps[n], info[n] = float(e), xi
    return imgs, exps, info


def runtime_estimate(ri: RuntimeInputs, ctx: "Pipeline"):
    """R4, one view: the unchanged estimator on images + calibration + belief pose + FK occlusion + exposures."""
    from rubiknetic.perception import estimator as EST
    names = ctx.names
    return EST.estimate([ri.images[n] for n in names], [ctx.cams[n] for n in names], ctx.design, ri.belief.R,
                        ri.belief.t, ctx.model_ext, ctx.cfg, robot_parts=ctx.robot_fk.parts(ri.robot_joint_state),
                        exposures=[ri.exposures[n] for n in names])


def runtime_fuse(est1, est2, ctx: "Pipeline"):
    from rubiknetic.perception.fusion import fuse
    return fuse(est1, est2, ctx.fusion_cfg)


#: Functions that must never see the cube's simulated state (static test in tests/test_perception_real_pose.py).
RUNTIME_FUNCTIONS = ("track_beliefs", "select_handoffs", "observe", "runtime_estimate", "runtime_fuse", "setup_prior",
                     "snap_rotation")
FORBIDDEN_RUNTIME_NAMES = ("cube_q", "cube_qpos", "cube_cols", "truth", "q_full", "qpos", "qs", "core_R", "core_t",
                           "TruthModel", "World", "split_qpos")


# ------------------------------------------------------------------------------------- GROUND TRUTH side (scoring)
class TruthModel:
    """R5: facelets from the cube's qpos columns (scoring only). Own MjData; robot joints stay at qpos0."""

    def __init__(self, m):
        self.m, self.d = m, mujoco.MjData(m)
        self.layout = qpos_layout(m)
        self.core = m.body("core").id
        self.homes = home_positions()
        self.bodies = [m.body(cubie_body_name(h)).id for h in self.homes]
        self.order = facelet_order()
        self.face_of = {v: k for k, v in FACE_NORMALS.items()}

    def pose(self, cube_q: np.ndarray):
        m, d = self.m, self.d
        d.qpos[:] = m.qpos0
        d.qpos[list(self.layout.cube_cols)] = cube_q
        mujoco.mj_kinematics(m, d)
        return d.xmat[self.core].reshape(3, 3).copy(), d.xpos[self.core].copy()

    def truth_facelets(self, cube_q: np.ndarray) -> dict:
        """{"facelets": 54-letter URFDLB string or None, "max_lattice_dev_deg", "core_R", "core_t", "problem"}."""
        Rc, tc = self.pose(cube_q)
        d = self.d
        slots: dict = {}
        worst = 0.0
        problem = None
        for h, b in zip(self.homes, self.bodies):
            Rrel = Rc.T @ d.xmat[b].reshape(3, 3)
            try:
                L = snap_rotation(Rrel)
            except ValueError:
                return {"facelets": None, "max_lattice_dev_deg": 180.0, "core_R": Rc, "core_t": tc,
                        "problem": f"{cubie_body_name(h)} not near the lattice"}
            dev = float(np.degrees(np.arccos(np.clip((np.trace(L.T @ Rrel) - 1) / 2, -1, 1))))
            worst = max(worst, dev)
            pos = tuple(int(v) for v in np.round(L @ np.array(h, float)))
            for f, n in FACE_NORMALS.items():
                if np.dot(h, n) != 1:
                    continue
                now = tuple(int(v) for v in np.round(L @ np.array(n, float)))
                key = (self.face_of[now], pos)
                if key in slots:
                    problem = f"two stickers on facelet {key}"
                slots[key] = f
        if problem is None and len(slots) != 54:
            problem = f"{len(slots)} stickers placed"
        if problem is None and worst > LATTICE_TOL_DEG:
            problem = f"cubie {worst:.1f} deg from the lattice > {LATTICE_TOL_DEG}"
        fac = "".join(slots[s] for s in self.order) if problem is None else None
        return {"facelets": fac, "max_lattice_dev_deg": round(worst, 3), "core_R": Rc, "core_t": tc,
                "problem": problem}


def pose_error(belief: Belief, Rc, tc) -> dict:
    dR = belief.R.T @ Rc
    return {"rot_deg": round(float(np.degrees(np.arccos(np.clip((np.trace(dR) - 1) / 2, -1, 1)))), 3),
            "dt_mm": ((tc - belief.t) * 1e3).round(3).tolist()}


def outcome(label: str, state, truth) -> str:
    if truth is None:
        return "no_truth"
    if label != "KNOWN":
        return "unknown"
    return "identified" if state == truth else "confident_wrong"


# ------------------------------------------------------------------------------------------- SIMULATOR side (render)
def mem_available_gb() -> float:
    with open("/proc/meminfo") as fh:
        for line in fh:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 ** 2
    return 0.0


class World:
    """Renders the saved full pose (``mj_forward`` only). The only consumer of the full pose besides ground truth."""

    def __init__(self, m, cams: dict, max_renders: int):
        from rubiknetic.perception.camera import free_camera_params
        if max_renders > HARD_MAX_RENDERS:
            raise ValueError(f"max renders {max_renders} > hard cap {HARD_MAX_RENDERS}")
        self.m, self.d = m, mujoco.MjData(m)
        self.max_renders, self.n = max_renders, 0
        self.ren = mujoco.Renderer(m, H, W)
        self.cams = {}
        for name, c in cams.items():
            cp = free_camera_params(c.pos, c.pos + 0.4 * c.forward)
            cam = mujoco.MjvCamera()
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            cam.lookat[:] = cp["lookat"]
            cam.distance, cam.azimuth, cam.elevation = cp["distance"], cp["azimuth"], cp["elevation"]
            self.cams[name] = cam
        self.L0 = (m.light_diffuse.copy(), m.light_specular.copy(), m.light_ambient.copy(),
                   m.vis.headlight.diffuse.copy(), m.vis.headlight.ambient.copy(), m.vis.headlight.specular.copy())
        self.images, self.kinds, self.render_s, self.pauses = [], [], [], []

    def _lights(self, e: float) -> None:
        m, L = self.m, self.L0
        m.light_diffuse[:], m.light_specular[:], m.light_ambient[:] = L[0] * e, L[1] * e, L[2] * e
        m.vis.headlight.diffuse[:], m.vis.headlight.ambient[:], m.vis.headlight.specular[:] = L[3] * e, L[4] * e, L[5] * e

    def _wait_memory(self) -> None:
        t0, mem = time.perf_counter(), mem_available_gb()
        if mem >= MEM_MIN_GB:
            return
        print(f"PAUSE: MemAvailable {mem:.2f} GB < {MEM_MIN_GB}", flush=True)
        while mem < MEM_MIN_GB:
            if time.perf_counter() - t0 > MEM_WAIT_MAX_S:
                raise RuntimeError("memory did not recover; aborting before the render")
            time.sleep(MEM_WAIT_S)
            mem = mem_available_gb()
        self.pauses.append({"at_render": self.n + 1, "waited_s": round(time.perf_counter() - t0, 1)})

    def shooter(self, pose: np.ndarray, tag: str):
        def shoot(name: str, e: float) -> np.ndarray:
            if self.n >= self.max_renders:
                raise RuntimeError("render budget exceeded")
            self._wait_memory()
            self.n += 1
            self.d.qpos[:] = pose
            mujoco.mj_forward(self.m, self.d)          # kinematics for the renderer; no physics step
            self._lights(float(e))
            t1 = time.perf_counter()
            self.ren.update_scene(self.d, camera=self.cams[name])
            img = self.ren.render().copy()
            self.render_s.append(time.perf_counter() - t1)
            self._lights(1.0)
            self.images.append(img)
            self.kinds.append(f"{tag}:{name}:e{float(e)}")
            return img
        return shoot

    def close(self) -> None:
        self.ren.close()


# ------------------------------------------------------------------------------------------------------- pipeline
@dataclass
class Pipeline:
    cams: dict
    names: list
    design: object
    model: object
    model_ext: object
    cfg: object
    ae_cfg: object
    fusion_cfg: object
    robot_fk: object


def load_pipeline(m) -> Pipeline:
    sys.path.insert(0, str(HERE))
    import alias_margin as AM  # noqa: E402  (settings only)
    import evaluate_step9 as E9  # noqa: E402  (settings only; installs its occlusion memo, a cache)
    import robot_fk as FK  # noqa: E402
    from rubiknetic.perception import exposure as X
    from rubiknetic.perception.camera import load_calibration
    from rubiknetic.perception.colour import ColourModel
    from rubiknetic.perception.cube_model import CubeDesign
    from rubiknetic.perception.fusion import FusionConfig
    cal = json.loads((HERE / "calibration.json").read_text())
    cams = {c.name: c for c in load_calibration(HERE / "calibration.json")}
    scheme = cal["meta"]["colour_scheme"]
    model = ColourModel(tuple(scheme), np.array([scheme[k] for k in scheme], float))
    cfg = replace(E9.STEP9, **AM.ALIAS10)
    return Pipeline(cams=cams, names=list(E9.FIX4), design=CubeDesign(**cal["meta"]["design"]), model=model,
                    model_ext=X.extended_gains(model, E9.GAIN_LOW), cfg=cfg, ae_cfg=E9.AE9,
                    fusion_cfg=FusionConfig(max_unknown=cfg.max_unknown), robot_fk=FK.RobotFK(m))


def wrong_read(est, truth) -> list:
    if truth is None:
        return [None, None]
    read = [i for i in range(54) if est.facelets[i] != "?"]
    return [sum(est.facelets[i] != truth[i] for i in read), len(read)]


def run(run_dir: Path, name: str, max_renders: int, dry: bool, start_handoff: int = 0) -> dict:
    t_all = time.perf_counter()
    if not dry and mem_available_gb() < MEM_MIN_GB:
        raise SystemExit(f"MemAvailable {mem_available_gb():.2f} GB < {MEM_MIN_GB}: not starting")
    m = mujoco.MjModel.from_binary_path(str(run_dir / "model.mjb"))
    poses = np.load(run_dir / "qpos.npy")
    lab = json.loads((run_dir / "labels.json").read_text())
    if poses.shape[1] != m.nq or len(lab["phase"]) != len(poses):
        raise ValueError("recording and model do not match")
    layout = qpos_layout(m)
    # ---- the recorded poses are cut once: robot joint states (runtime) | cube columns (ground truth only) ----
    robot_states, cube_columns = zip(*(split_qpos(layout, q) for q in poses))
    gfk = GripperFK(m)
    prior_R, prior_t = setup_prior(m)
    beliefs = track_beliefs([gfk.poses(js) for js in robot_states], list(lab["phase"]), prior_R, prior_t)
    handoffs = select_handoffs(list(lab["phase"]), list(lab["t"]))
    gt_model = TruthModel(m)
    pipe = None if dry else load_pipeline(m)
    world = None if dry else World(m, pipe.cams, max_renders)
    results = []
    n_eligible = 0
    for ho in handoffs:
        if not ho["used"]:
            results.append(ho)
            continue
        n_eligible += 1
        if n_eligible <= start_handoff:                   # sharding: earlier handoffs belong to an earlier process
            results.append({**ho, "used": False, "why_not": f"before --start-handoff {start_handoff} (other shard)"})
            continue
        if beliefs[ho["i1"]] is None or beliefs[ho["i2"]] is None:
            results.append({**ho, "used": False, "why_not": "no robot belief at an instant"})
            continue
        if not dry and world.max_renders - world.n < RENDERS_PER_HANDOFF:
            results.append({**ho, "used": False, "why_not": "render budget: fewer than 16 renders left"})
            continue
        rec = dict(ho)
        ests = []
        for v, i in (("view1", ho["i1"]), ("view2", ho["i2"])):
            b = beliefs[i]
            gt = gt_model.truth_facelets(cube_columns[i])                          # scoring only
            rec[v] = {"index": i, "t": lab["t"][i], "phase": lab["phase"][i], "holder": b.holder,
                      "belief": {"R": b.R.round(6).tolist(), "t": b.t.round(6).tolist()},
                      "truth_facelets": gt["facelets"], "truth_problem": gt["problem"],
                      "max_lattice_dev_deg": gt["max_lattice_dev_deg"],
                      "belief_pose_error": pose_error(b, gt["core_R"], gt["core_t"])}
            if dry:
                continue
            imgs, exps, xinfo = observe(world.shooter(poses[i], f"h{ho['handoff']}_{v}"), pipe.cams, b, pipe.design,
                                        pipe.model, pipe.ae_cfg, pipe.names)
            e = runtime_estimate(RuntimeInputs(imgs, exps, robot_states[i], b), pipe)
            ests.append(e)
            T = gt["facelets"]
            rec[v].update({"exposure": exps, "outcome": outcome(e.label, e.state, T), "reason": e.reason_code,
                           "n_unknown": int(sum(f == "?" for f in e.facelets)), "wrong_read": wrong_read(e, T),
                           "camera_faults": e.camera_faults, "facelets": "".join(e.facelets),
                           "reasons_unread": dict(Counter(r for r in e.reason if r != "ok"))})
        rec["truth_same_both_views"] = rec["view1"]["truth_facelets"] == rec["view2"]["truth_facelets"]
        if not dry:
            fr = runtime_fuse(ests[0], ests[1], pipe)
            rec["fused"] = {"outcome": outcome(fr.label, fr.state, rec["view2"]["truth_facelets"]),
                            "reason": fr.reason_code, "source": fr.source, "n_unknown": fr.n_unknown,
                            "verification": fr.verification}
        results.append(rec)
        print(json.dumps({k: rec[k] for k in ("handoff", "family", "i1", "i2")}),
              {v: (rec[v].get("outcome"), rec[v].get("reason"), rec[v]["belief_pose_error"]) for v in ("view1", "view2")},
              "fused", rec.get("fused", {}).get("outcome"), rec.get("fused", {}).get("reason"), flush=True)
    used = [r for r in results if r.get("used") and "view1" in r]
    summ = {}
    if not dry:
        for v in ("view1", "view2", "fused"):
            summ[v] = dict(Counter(r[v]["outcome"] for r in used))
    out = {"status": "UNSCORED DEVELOPMENT PLUMBING (D47 step 11 item 1); real tour poses, one recording; not "
                     "held-out evidence; no physics step",
           "run_dir": str(run_dir), "name": name, "dry_run": dry, "start_handoff": start_handoff, "rule": "real_pose_eval.py docstring R1-R6",
           "recording": {"n_poses": int(len(poses)), "nq": int(m.nq),
                         "model_sha256": hashlib.sha256((run_dir / "model.mjb").read_bytes()).hexdigest(),
                         "qpos_sha256": hashlib.sha256(poses.tobytes()).hexdigest()},
           "setup_prior": {"R": prior_R.tolist(), "t": prior_t.round(6).tolist()},
           "handoffs": results, "summary": summ, "n_handoffs_used": len(used)}
    if not dry:
        world.close()
        imgs = np.stack(world.images) if world.images else np.zeros((0, H, W, 3), np.uint8)
        (HERE / "out").mkdir(exist_ok=True)
        np.savez_compressed(HERE / "out" / f"real_pose_{name}_images.npz", rgb=imgs)
        rs = np.array(world.render_s) if world.render_s else np.zeros(1)
        out["manifest"] = {"n_renders": world.n, "max_renders": max_renders, "kinds": world.kinds,
                           "mujoco_version": mujoco.__version__, "renderer": "mujoco.Renderer offscreen, MUJOCO_GL="
                           + os.environ.get("MUJOCO_GL", ""), "LP_NUM_THREADS": os.environ.get("LP_NUM_THREADS"),
                           "render_s_median": float(np.median(rs)), "render_s_max": float(rs.max()),
                           "memory_pauses": world.pauses,
                           "rss_mb_max": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
                           "images_sha256_all": hashlib.sha256(imgs.tobytes()).hexdigest(),
                           "image_sha256": [hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
                                            for x in world.images]}
        if world.images:
            sys.path.insert(0, str(HERE))
            import render_probe as RP  # noqa: E402  (PNG writer only)
            for k in (2, 10):
                if k < len(world.images):
                    RP.write_png(HERE / "png" / f"real_pose_{name}_{k:02d}.png", world.images[k])
    out["wall_s"] = round(time.perf_counter() - t_all, 1)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--name", required=True)
    ap.add_argument("--max-renders", type=int, default=HARD_MAX_RENDERS)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--start-handoff", type=int, default=0, help="skip the first K eligible handoffs (sharding into "
                    "several sequential processes of <= 60 renders each)")
    a = ap.parse_args()
    res = run(Path(a.run_dir), a.name, a.max_renders, a.dry_run, a.start_handoff)
    dest = HERE / f"results_real_pose_{a.name}{'_dry' if a.dry_run else ''}.json"
    dest.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({"summary": res["summary"], "n_handoffs_used": res["n_handoffs_used"],
                      "renders": res.get("manifest", {}).get("n_renders"), "wall_s": res["wall_s"]}))


if __name__ == "__main__":
    main()
