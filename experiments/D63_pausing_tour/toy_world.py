"""D63: a TOY in the place of MuJoCo and of G2's / G3's arm, so that the REAL text of G4's ``seq_tour.py``, ``handoff.py`` and ``signals.py`` can run without a simulator (2026-12-24).

**No physics.** Arms go where they are sent, a gripper stops at the width of the cube, the cube turns as told. What is kept is what a pause could disturb: every step depends on the
last one in a way that magnifies the smallest difference (``chaos``), on a warm start (``d.warm``), on two generators of noise, on controller integrals and on a global callback, as in
the real program. A run with one step, one draw or one forward pass more ends in other numbers.
"""
from __future__ import annotations

import copy
import sys
import types
from pathlib import Path

import numpy as np

from rubiknetic.cube_logic import SOLVED, GeometricCube, InconsistentTransition, geometric_to_cubie, infer_move, parse

REPO = Path(__file__).resolve().parents[2]
NS = types.SimpleNamespace
DT, SCALE = 0.01, 0.1
L, HC = 1.0, 0.3
C = np.array([L / 2, 0.0, HC])
QA0 = np.array([0.1, 0.2, -0.1, 0.4, 0.0, 0.3, 0.2])
QB_PRE = np.array([0.2074, -0.2843, -0.2552, 0.0065, 3.1021, 1.2863, -0.0598])        # seq_tour.py line 89
BASE_A, BASE_B, CORE = 0, 1, 2
CAL = {"calib_width_m": 0.085, "theta_at_calib_width_rad": 0.0, "d_opening_d_theta_m_per_rad": -0.1}
TH_CUBE = (0.085 - 0.0555) / 0.1
DATA = ("time", "qpos", "qvel", "ctrl", "warm", "chaos", "xpos", "xmat", "sensordata", "site_xmat", "actuator_force")          # for ``pause.physics_state``


def rx(a: float) -> np.ndarray:
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def names_model(names: dict, n: int):
    find = lambda s: NS(id=names[s])  # noqa: E731
    return NS(opt=NS(timestep=DT), joint=find, body=find, sensor=find, site=find, actuator=find, geom=find, jnt_qposadr=np.arange(n), sensor_adr=np.array([0, 3]), nq=n)


ARM_JOINTS = [f"joint{i}" for i in range(1, 8)]
MODEL = names_model({**{j: i for i, j in enumerate(ARM_JOINTS)}, "left_driver_joint": 14, "B_left_driver_joint": 15, "B_ft_force": 0, "B_ft_torque": 1, "B_ft_site": 0,
                     "xarm_gripper_base_link": 0}, 16)


class Data:
    """The simulator's data of the toy."""

    def __init__(self, m=None):
        self.time, self.warm, self.chaos = 0.0, 0.5, 0.3
        self.qpos, self.qvel, self.ctrl = np.zeros(16), np.zeros(16), np.zeros(16)
        self.xpos, self.xmat = np.zeros((3, 3)), np.tile(np.eye(3).ravel(), (3, 1))
        self.sensordata, self.site_xmat, self.actuator_force = np.zeros(6), np.eye(3).reshape(1, 9).copy(), np.zeros(16)
        self.contact, self.ncon = [], 0


def kinematics(m, d) -> None:
    d.xpos[BASE_A], d.xmat[BASE_A] = C + SCALE * (d.qpos[:3] - QA0[:3]), np.eye(3).ravel()
    d.xpos[BASE_B], d.xmat[BASE_B] = C + [0.04, 0, 0] + SCALE * (d.qpos[7:10] - QB_PRE[:3]), rx(d.qpos[13] - QB_PRE[6]).ravel()


def forward(d) -> None:
    """Like mj_forward on the live data: looks harmless, but leaves another warm start behind and calls the magnets."""
    d.warm = 0.9 * d.warm + 0.01
    CALLBACK[0].apply(d)


def forward_on_a_copy(d, moved: float = 0.0) -> None:
    """Like mj_forward on a copy, with the arms ``moved`` metres away (as a compiler or an IK would do it): the live data stay as they are, but the magnets are the same object."""
    c = copy.deepcopy(d)
    c.xpos[BASE_A] = c.xpos[BASE_A] + moved
    CALLBACK[0].apply(c)


CALLBACK: list = []                                          # as mujoco.set_mjcb_passive: one for the whole process


class Magnets:
    """A callback with a memory, as cube_physics/magnets.py 619-631: a list of near pairs, made anew only when something has moved far enough. The force does not depend on the list, but the ORDER of
    the sum does, and with it the last bits. ANY forward calculation in the process calls it, also one on a copy of the data."""
    SKIN = 0.004

    def __init__(self):
        self.n, self.p_ref, self.order, self.stats = 0, None, np.arange(40), {"calls": 0, "list_rebuilds": 0}

    def install(self):
        CALLBACK[:] = [self]

    def apply(self, d) -> float:
        p = np.concatenate([d.xpos[BASE_A], d.xpos[BASE_B]])
        if self.p_ref is None or np.abs(p - self.p_ref).max() > self.SKIN / 2:
            self.p_ref, self.order = p.copy(), np.argsort(np.sin(1e4 * p.sum() + np.arange(40.0) ** 2))
            self.stats["list_rebuilds"] += 1
        self.stats["calls"] += 1
        return float(np.cumsum((1.0 / (0.1 + 0.37 * np.arange(40.0)))[self.order])[-1])


class Readout:
    def __init__(self):
        self.cube = GeometricCube.solved() if hasattr(GeometricCube, "solved") else GeometricCube()

    def observe(self, d):
        return NS(valid=True, cube=self.cube, state=geometric_to_cubie(self.cube))

    def poses(self, d):
        return None, d.chaos


class ToyArm:
    """What ``seq_tour`` and ``handoff`` use of FreshArm / TwoArm."""
    TOY = True
    T0 = {"void_reasons": []}
    ABORT_IF_VOID = True

    def __init__(self, *_a, config=None, **_k):
        self.m, self.d, self.ro, self.ms = MODEL, Data(), Readout(), Magnets()
        self.ms.install()
        self.sim, self.model_audit = NS(violations=[], numerical_failures=[], steps=0), {}
        self.qA, self.qB, self.aA, self.aB = np.arange(7), np.arange(7, 14), list(range(7)), list(range(7, 14))
        self.gA, self.gB, self.baseA, self.bodyB, self.core = 14, 15, BASE_A, BASE_B, CORE
        self.tipsA, self.tipsB, self.cubie, self.th_open = [10, 11], [12, 13], np.array([20]), 0.0
        self.RB, self.pB_grasp, self.pB_pre = np.eye(3), C.copy(), C + [0.04, 0, 0]
        self.q0B, self.roll0, self.roll_sign, self.a_d = QB_PRE.copy(), float(QB_PRE[6]), 1.0, np.array([0.0, 0, 1])
        self.j7, self.p_d = [self.roll0, 0.0, 0.0], self.pB_pre.copy()
        self.Ip, self.Ir, self.integ, self.ft_rng, self.commands = np.zeros(3), np.zeros(3), True, np.random.default_rng(29000), []
        self.d.qpos[:7] = self.d.ctrl[:7] = QA0
        self.d.qpos[7:14] = QB_PRE
        self.d.qpos[14] = self.d.ctrl[14] = 0.8
        self.d.qpos[14] = TH_CUBE
        kinematics(self.m, self.d)
        self.d.xpos[CORE] = C
        self.new_acc()

    def new_acc(self):
        self.acc = {k: 0 for k in TA.CONTACT_KEYS} | {"pen_pad": 0.0, "track_err_mm": 0.0}

    def secs(self, s):
        return max(1, int(round(s / DT)))

    def set_roll(self, q, qd=0.0, qdd=0.0):
        self.j7 = [q, qd, qdd]

    def roll_cmd(self):
        return self.j7[0]

    def magnet_stats(self):
        return {"steps": self.sim.steps, "evaluations": self.ms.n, **self.ms.stats}

    def step(self, n=1):
        for _ in range(n):
            d = self.d
            TA.SIM_STARTED = True
            if CALLBACK != [self.ms]:
                raise RuntimeError("the magnets' callback is gone")
            self.ms.n += 1
            self.sim.steps += 1
            d.warm = 0.5 * d.warm + 0.4 * d.chaos
            pull = self.ms.apply(d)
            d.chaos = 3.99 * d.chaos * (1 - d.chaos) * (1 - 1e-9 * d.warm - 1e-3 * (1e9 * pull % 1.0))   # the last bits of the sum count; chaotic: a difference of 1e-16 fills all digits after about 50 steps
            wobble = 1e-6 * d.chaos
            d.qpos[:7] += 0.6 * (d.ctrl[:7] - d.qpos[:7]) + wobble
            err = self.p_d - d.xpos[BASE_B]
            if self.integ:
                self.Ip = np.clip(self.Ip + 0.01 * err, -0.01, 0.01)
            d.qpos[7:10] += (0.6 * err + 0.1 * self.Ip) / SCALE + wobble
            d.qpos[10:13] = self.q0B[3:6]
            d.qpos[13] += 0.6 * (self.j7[0] - d.qpos[13])
            for g in (14, 15):
                d.qpos[g] = min(d.qpos[g] + 0.6 * (d.ctrl[g] - d.qpos[g]), TH_CUBE + 0.02 * wobble)
            kinematics(self.m, d)
            holds = [d.qpos[g] > TH_CUBE - 0.004 for g in (14, 15)]
            d.contact = [NS(geom1=t, geom2=20) for t, on in zip([10, 11, 12, 13], [holds[0]] * 2 + [holds[1]] * 2) if on]
            d.ncon = len(d.contact)
            who = BASE_A if holds[0] else BASE_B
            d.xpos[CORE] = C + 0.001 * d.chaos + 0.0 * d.xpos[who]
            R = d.xmat[BASE_B].reshape(3, 3)
            force = np.array([0.5 * holds[1] * d.qpos[15] / TH_CUBE, 0.0, 0.9 * (holds[1] and not holds[0])]) + 1e-3 * d.chaos
            d.sensordata[:] = np.concatenate([R.T @ force, [0.0, 0.0, 0.01 * d.chaos]])
            d.site_xmat[0] = d.xmat[BASE_B]
            d.time += DT
            self.acc["track_err_mm"] = max(self.acc["track_err_mm"], float(np.linalg.norm(err)) * 1e3)
            self.commands.append(np.concatenate([d.ctrl, self.p_d, self.j7, d.qpos]))

    def move(self, mv):
        start, noise = self.roll_cmd(), 0.0
        self.acc["rolling"] = True
        for i in range(self.secs(1.0)):
            self.d.ctrl[15] = 0.8
            self.set_roll(start + 0.3 * np.sin(np.pi * i / 100))
            self.step(1)
            noise = max(noise, abs(float(self.d.sensordata[5]) + float(self.ft_rng.normal(0.0, 0.01))))
        self.acc["rolling"] = False
        self.d.ctrl[15] = 0.0
        self.set_roll(self.roll0)
        self.step(self.secs(0.5))
        self.ro.cube = self.ro.cube.apply(mv)
        zero = dict.fromkeys(("turn_error_deg", "nontarget_drift_deg", "pen_cubie_mm", "robot_cube_nonpad_max", "arm_arm_max", "robot_table_max", "robot_stand_max", "robot_block_max", "cube_stand_max",
                              "rollback_rot_deg"), 0)
        return {**zero, "move": str(mv), "obs": self.ro.observe(self.d), "drive_impulse_Nms": 1.0, "jam_stop": None, "rollback_state_unchanged": True, "core_rot_deg": float(self.d.chaos),
                "ft_tau_z_max_Nm": noise}


class Spec:
    def compile(self):
        return names_model({**{j: i for i, j in enumerate(ARM_JOINTS)}, "xarm_gripper_base_link": 0}, 16)


def robot_spec(_path):
    """As hold.robot_spec: making a model takes the magnets' callback away for the whole process."""
    CALLBACK.clear()
    return Spec()


def ik(_m, _d, _body, p, R, seeds):
    q = np.array(seeds[0], float)
    q[:3] = QA0[:3] + (np.asarray(p) - C) / SCALE
    return q, 0.0, 0.0


TA = types.ModuleType("toy_two_arm")
vars(TA).update(APPROACH=0.040, FT_NOISE=0.01, K_P=4000.0, SIM_STARTED=False, OPEN_MIDTURN=False, SOLVED=SOLVED, CORE_ROT_MOVE_DEG=2.0, parse=parse, infer_move=infer_move, InconsistentTransition=InconsistentTransition,
                CONTACT_KEYS=("pen_cubie", "robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand"), T={"turn_error_deg": 5.0, "nontarget_drift_deg": 1.0, "penetration_mm": 0.5},
                lattice_residual_deg=lambda chaos: np.array([chaos]), H=NS(CLOSE_RATE=2.0, robot_spec=robot_spec, G_PAD_A=[0]), LY=NS(calib=lambda: CAL, robot_path=lambda: "", ik=ik),
                bm=NS(DRIVE_RANGE=(0.0, 0.8), ARM_JOINTS=ARM_JOINTS))
TR = NS(L=L, HC=HC, DEFAULTS={"grip": 20.0, "kp": 4000.0}, start_draw=lambda seed: {}, configure=lambda *a: None, MagnetSystem=NS(uninstall=CALLBACK.clear))


def contact_force(m, d, i, f6):
    f6[:] = 0.0
    f6[0] = 20.0


def modules():
    """(handoff, signals) made from G4's own files on top of the toy; a fresh pair, because both keep state in the module."""
    fake = types.ModuleType("mujoco")
    vars(fake).update(MjData=Data, mj_kinematics=kinematics, mj_contactForce=contact_force)
    fr = types.ModuleType("fresh_run")
    vars(fr).update(SQR=NS(SQ={}), RA=NS(RunConfig=lambda **k: NS(**k), ZeroResidual=lambda: None), TA=TA, TR=TR, FROZEN_ARMS={"b1c": {}}, FreshArm=type("FreshArm", (ToyArm,), {}))
    TA.K_P, TA.SIM_STARTED = 4000.0, False
    old = {n: sys.modules.get(n) for n in ("mujoco", "fresh_run", "signals", "handoff")}
    path = list(sys.path)
    try:
        sys.modules.update(mujoco=fake, fresh_run=fr)
        out = []
        for n in ("signals", "handoff"):
            f = REPO / f"experiments/D26_handoff_pilot/{n}.py"
            mod = types.ModuleType(n)
            mod.__file__ = str(f)
            sys.modules[n] = mod
            exec(compile(f.read_text(encoding="utf-8"), str(f), "exec"), mod.__dict__)
            out.append(mod)
        out[1].TOY = True
        return out[1], out[0]
    finally:
        sys.path[:] = path
        for n, m in old.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m


# ---- made-up compiled plans in the layout of compile.py -------------------------------------------------------------------------------------
def compiled(steps: list) -> dict:
    """Toy operations for the steps of a REAL plan (D28 layout): its turns, sides, grasps and pads; arm A comes back into the start posture at the end."""
    kind = lambda s: {"turn": "t" if s.get("face_dir") == "+x" else "y", "reorient": "c"}.get(s["kind"]) or ("b" if s["edge"][1] == "A" else "a")  # noqa: E731
    p = plan("".join(map(kind, steps)), home=True)
    for s, o in zip(steps, p["ops"]):
        e = s["edge"]
        o.update({"turn": lambda: {"move": s["move"], "side": s["face_dir"], "A_gid": e[1]}, "carry": lambda: {"A_gid": e[-1]}, "b_receive": lambda: {"A_gid": e[2], "B_gid": e[-1], "pad_axis": e[-1][-1]},
                  "a_receive": lambda: {"B_gid": e[2], "A_gid": e[-1]}}[o["op"]]())
    return {**p, "steps": [{**s, "edge": list(s["edge"])} for s in steps], "meta": {"moves": " ".join(o["move"] for o in p["ops"] if o["op"] == "turn")}}


GRASPS = ("p97:n+z:y-y", "p97:n-x:y+y")                      # made up, only so that every operation names its grasps as compile.py does (aim.py reads them)


def plan(kinds: str, home: bool = False) -> dict:
    """``kinds``: letters: t turn on +x, y turn on +y, b arm B receives, a arm A receives, c carry. Arm A's joints follow each other as compile.py demands (P1)."""
    faces, ops, q = iter("RUFLDBRUFLDB" * 3), [], QA0.copy()
    nom = {"kind": "fk", "q": q.tolist()}
    fk = lambda q: C + SCALE * (np.array(q[:3]) - QA0[:3])  # noqa: E731
    for n, k in enumerate(kinds):
        if k in "ty":
            m = next(faces) + ("", "2", "'")[n % 3]
            wps = [QB_PRE + s * np.array([0.1, 0.05, 0, 0, 0, 0, 0.1]) for s in np.linspace(0, 1, 7)]
            ch = {"q_grasp": q.tolist()} if k == "t" else {"waypoints": [w.tolist() for w in wps], "p_grasp": (C + [0.0, 0.001, 0]).tolist(), "R_grasp": np.eye(3).tolist()}
            ops.append({"op": "turn", "move": m, "side": "+x" if k == "t" else "+y", "A_gid": f"COAX-{GRASPS[0]}", "nomA": nom, "plan": {"chosen": ch}})
        elif k == "b":
            ops.append({"op": "b_receive", "A_gid": f"COAX-{GRASPS[0]}", "B_gid": f"COAX-{GRASPS[1]}", "pad_axis": "yz"[n % 2], "nomA": nom, "plan": {"ok": True}})
        else:
            new = q + np.array([0.01, 0.0, -0.01, 0.3, 0.2, -0.1, 0.1]) * (1 if n % 2 else -1)
            if home and not set(kinds[n + 1:]) & set("ac"):
                new = QA0.copy()
            if k == "a":
                away = q + [0, 0, -0.040 / SCALE, 0, 0, 0, 0]              # arm A has drawn back along its approach axis (handoff.py RETREAT)
                ch = {"waypoints": [(away + s * (new - away)).tolist() for s in np.linspace(0, 1, 4)], "q_app": new.tolist(), "q_grasp": new.tolist(), "p_grasp": fk(new).tolist(), "R_grasp": np.eye(3).tolist()}
                nom = {"kind": "pose", "p": ch["p_grasp"], "R": ch["R_grasp"]}
                ops.append({"op": "a_receive", "A_gid": f"COAX-{GRASPS[0]}", "B_gid": f"COAX-{GRASPS[1]}", "nomA": nom, "plan": {"qA_start": q.tolist(), "qA_retreat": away.tolist(), "chosen": ch}})
            else:
                ch = {"waypoints": [(q + s * (new - q)).tolist() for s in np.linspace(0, 1, 37)], "q_end": new.tolist()}
                nom = {"kind": "fk", "q": new.tolist()}
                ops.append({"op": "carry", "A_gid": f"COAX-{GRASPS[0]}", "nomA": nom, "plan": {"Qc": np.eye(3).tolist(), "chosen": ch}})
            q = new
    return {"meta": {"moves": " ".join(o["move"] for o in ops if o["op"] == "turn")}, "ops": ops, "fail": None}
