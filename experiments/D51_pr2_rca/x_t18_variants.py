"""D51 (UNSCORED, DIAGNOSTIC ONLY; PREPARED 2026-12-20, NOT RUN): checks X6 and X4 of the independent review
(REVIEW_RCA_INDEPENDENT.md section 3, commit 0f71be6) on PR2 s28151 turn t18, with their outcomes stated here before
any run.

DO NOT RUN while the PR2 pilot (or any other MuJoCo job) runs on this machine (one MuJoCo job at a time).

    X4 EDITS THE SIMULATOR STATE BY HAND (the cube is rotated as a rigid body so that its core is square in A's
    grip). This is a DIAGNOSTIC-ONLY COUNTERFACTUAL, outside every evaluation. It must be disclosed wherever its
    result is quoted (CLAUDE.md "Physics and scientific constraints": no free state edits during evaluation), and
    it must never enter any scored path: this file refuses to be imported (unless its own unit tests set
    D51_X_DIAGNOSTIC_IMPORT_OK=1), writes only under experiments/D51_pr2_rca/out/ (X4/, X6/, C5/, C5b/) of this
    worktree, and every output it writes carries "DIAGNOSTIC_STATE_EDIT". C5 (below) is the same edit on s28154
    t4, C5b on s28157 t8. X6's 1e-9 m perturbation is a state edit of the same kind (numerical-sensitivity probe)
    and is disclosed the same way.

How (INFERENCE from D41 replay.py at 2276c24, read 2026-12-20): exactly replay_pr2.py's replay (D41 replay.py loaded
from the detached checkout of the PR2 run commit 2276c24, its module paths pointed at the PR2 pilot, the same hooks,
the same bitwise trace/signal comparison, module blob check, manifest artifact check and AuditedSim) of s28151,
window TA_t18 start .. end of TURN_t18 (sim about 539 s). Before the first step of phase TA_t18 (about 530.81 s) the
process forks once per variant (os.fork: the whole controller state, RNGs included, is inherited; this is the "state
snapshot" the review asks for, without pickling the controller). Each child applies its edit, continues to the end of
TURN_t18 and writes out/<X6|X4>/<variant>/. The parent waits for each child in turn (one simulation advances at a
time), then continues UNEDITED as the control run "control" to the end of TURN_t18; the control is compared with the
pilot record bit for bit over the whole window (V1, as replay_pr2.py). Wall (INFERENCE, 12-18 s per simulated
second): prefix to 530.8 s about 1.8-2.7 h once, plus about 2-3 min per variant and for the control; peak memory
about twice one replay's RSS while a child runs (parent waiting; copy-on-write).

Edits (applied in the child only, before its first TA_t18 step; logged; the AuditedSim integrity check sees the write:
the script appends a disclosure line to sim.violations and refreshes the AuditedSim snapshot of qpos so the run can
continue; any OTHER write would still be caught):
  x6_px, x6_py, x6_pz   the core's free joint position + 1e-9 m along world x, y, z (the cubies are children of the
                        core, so the whole cube moves rigidly). qvel unchanged.
  x4_sq                 the core's free joint orientation is pre-multiplied by R_w = R_A exp(-w) R_A^T, where R_A is
                        A's gripper-base orientation and w the residual rotation of R_A^T R_core from the nearest
                        axis-aligned orientation (the D41 / D51 lattice residual), so that the core is exactly square
                        in A's frame; the rotation is about the core origin (cube centre); the cubies follow rigidly
                        (ball / hinge joints relative to the core, unchanged); the core's angular velocity is kept in
                        world axes. Nothing else changes (arms, pads, controller, RNGs).

Pre-stated outcomes (copied from the review's table, section 3; written before any run; analysed by
`python -B x_t18_variants.py analyse --variant x6|x4`):

  Common validity (any failure voids the variant runs; reported):
    V1p  over the prefix (start .. fork point), the trace and monitor signals are bit-identical to the pilot record,
         no module differs from 2276c24, no exception before the fork.
    V1c  the control run is bit-identical over the whole window (replay_pr2.py's V1) and its t18 core rotation equals
         the record's turn_logs.t18.move.core_rot_deg (2.195 deg, FACT) to 1e-9 deg.
    Vm   every run captured the t18 move() result (two_arm.move; core_rot_deg is its own metric, not recomputed);
         the audit-based rotation (core in A's frame, end of TA_t18 .. end of TURN_t18) agrees with it to 0.05 deg
         (reported if not; the move() value is used).

  X6 (numerical sensitivity; review: "three runs from the TA_t18 snapshot with a 1e-9 m perturbation of the cube
  position"): spread = max - min of t18 core_rot_deg over x6_px, x6_py, x6_pz.
    spread < 0.1 deg   -> "stable": the 2.19 deg is a stable mechanistic quantity (the review's "Under H1" column)
    spread > 0.3 deg   -> "Hns: unstable": then the 2.19 deg is not a stable mechanistic quantity
    otherwise          -> "between" (reported; neither statement made)
    Also reported, not judged: each run's difference from the control, and the drift metric's spread.

  X4 (squared core; review: "Replay variant Q1-sq from a state snapshot at TA_t18, with the core squared in A's grip.
  Under H1: core rotation <= 0.5 deg. Hmc: about 1.2-1.4 deg, mostly about A's pad normal"):
    validity of the edit:
      E1  the core's residual in A's frame right after the edit is <= 0.01 deg;
      E2  the largest penetration of a contact between a cubie and a robot geom right after the edit (mj_forward on a
          scratch copy of the state) is <= 0.5 mm (the G2 cubie penetration limit); otherwise X4 is VOID;
      E3  the core's residual in A's frame at the end of TA_t18 (the turn's start) is <= 0.5 deg (the squared state
          survived A's grip during TA); otherwise X4 is UNDECIDABLE ("the grip re-tilted the cube"); 0.3-0.5 deg is
          valid but flagged.
    verdict on t18 core_rot_deg (rot) and the turn's rotation vector in A's axes (x; y = pad axis = pad normal;
    z = approach axis = face axis):
      rot <= 0.5 deg                                          -> "H1 (cause 1): offset re-seat explains t18"
      1.2 <= rot <= 1.4 deg and |w_y| / |w| >= 0.7            -> "Hmc (cause 5): move-type rotation about A's pad
                                                                  normal"
      otherwise                                               -> "neither as stated" (reported with rot and the
                                                                  axis share; e.g. 0.5-1.2 deg: both causes in part)
    Brief section 1.3 reading (INFERENCE, stated before any run): "<= 0.5 deg means cause 1, about 1.2-1.4 deg about
    A's pad axis means cause 5".

  C5 (added 2026-12-20; the cheapest MuJoCo test of cause 5, the move type; OPTION_DESIGNS.md revision 1): the same
  squaring edit (variant c5_sq) on PR2 s28154 turn t4 (op 5, R2 half turn at -y, c1 hold), forked before TA_t4
  (124.459 s), stopped after TURN_t4 (132.77 s; FACT, record phase_end_core_pose). FACT (tables/turn_pose.csv,
  record): core_rot_deg 1.4812, pre-turn residual in A's axes (+0.17, -0.44, -0.12) deg (|r0| = 0.48 deg), so cause 1
  can account for at most about 0.5 deg of it (its offset is small) while cause 5 predicts about 1.1-1.5 deg for a
  +-y half turn whatever the offset. Wall (INFERENCE): about 27-40 min for the prefix plus a few minutes.
    validity: V1p, V1c (record 1.4812 deg), Vm, E1, E2 as X4; E3 stricter: |r0| at the end of TA_t4 <= 0.2 deg
              (less than half the original 0.48 deg), otherwise UNDECIDABLE.
    verdict on the squared run's t4 core_rot_deg (rot):
      rot <= 0.5 deg   -> "cause 1: the offset drove s28154 t4's rotation"
      rot >= 1.0 deg   -> "cause 5: move-type rotation persists from a squared start"
      otherwise        -> "mixed (0.5-1.0 deg)"
    The pad-normal share |w_y| / |w| is reported, not judged.

  C5b (added 2026-12-20 after PR2 ended and its records were read; stated before any C5b run; the X4-style squared core
  for the third PR2 core-rotation excess): the same squaring edit (variant c5b_sq) on PR2 s28157 turn t8 (op 15, L2
  half turn at +x, straddle; the same A and B grasps as s28153 t2), forked before TA_t8 (255.729 s), stopped after
  TURN_t8 (263.538 s; FACT, record phase_end_core_pose). FACT (record, tables/turn_pose.csv of D51_pr2_rca_t10):
  core_rot_deg 2.262743 (limit 2.0), pre-turn residual in A's axes (+0.346, +1.014, -0.015) deg (|r0| = 1.072),
  end (+0.137, -1.231, -0.204) deg: an overshooting re-seat about A's pad normal (y), rotation axis
  (-0.094, -0.992, -0.086). INFERENCE (post hoc fit over the 9 +x half turns of PR2 and D10,
  docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md section 2.2): dy = -0.55 - 1.53 y0 (r = -0.96); fitted without t8,
  -0.52 - 1.45 y0. Rival readings for a squared start (|r0| <= 0.2): pure cause 1 (re-seat with overshoot, no
  push) gives at most about 0.3 deg; cause 1 plus the fitted push gives about 0.5-0.6 deg, mostly about A's -y; a
  move-type rotation that does not need the offset gives >= 1.0 deg.
  Wall (INFERENCE, 12-18 s per simulated second): prefix to 255.7 s about 51-77 min, plus a few minutes.
    validity: V1p, V1c (record 2.262743 deg to 1e-9), Vm, E1, E2 as X4; E3 as C5: |r0| at the end of TA_t8 <= 0.2 deg
              (under a fifth of the original 1.07 deg), otherwise UNDECIDABLE.
    verdict on the squared run's t8 core_rot_deg (rot) and its rotation vector w in A's axes:
      rot <= 0.3 deg                                        -> "cause 1: the carried pad-normal offset drove s28157 t8"
      rot >= 1.0 deg                                        -> "move type: >= 1.0 deg persists from a squared start"
      0.3 < rot < 1.0, w_y < 0 and |w_y| / |w| >= 0.7       -> "cause 1 + half-turn push: 0.3-1.0 deg about A's -y"
      otherwise                                             -> "mixed (0.3-1.0 deg, not mostly about A's -y)"
    Prediction (INFERENCE, from the post hoc fit): "cause 1 + half-turn push". Either outcome is kept.

Not prepared here: X5 (as X4 with z0 mirrored) and X7 (s28153 k7 squared before H1_7). X7 has a placeholder entry in
tools/after_pilot_option_tests.conf that refuses.

Usage (WSL; through tools/after_pilot_queue.sh --config tools/after_pilot_option_tests.conf --enable x6_t18_perturb,...;
or by hand, one at a time, after `free -g` shows >= 5 GB available; the checkout must be made with Windows git and hold
third_party_cad, AFTER_PILOT_FAIL_PATH.md step 5):
  cd /mnt/c/dev/Rubiknetic_wt_pr2_code && OMP_NUM_THREADS=1 PYTHONPATH=$PWD/src /home/fwdev/.venvs/rubiknetic/bin/python \
    -B -u /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/x_t18_variants.py run --variant x6 --code $PWD
  cd /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca && /home/fwdev/.venvs/rubiknetic/bin/python -B \
    x_t18_variants.py analyse --variant x6
"""
from __future__ import annotations

import os

if __name__ != "__main__" and os.environ.get("D51_X_DIAGNOSTIC_IMPORT_OK") != "1":
    raise ImportError("x_t18_variants.py is DIAGNOSTIC ONLY (X4/X6 edit simulator state): run it as a script; it must "
                      "never be imported by any scored or evaluation code")

import argparse  # noqa: E402
import importlib.util  # noqa: E402
import itertools  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
MAIN = Path("/mnt/c/dev/Rubiknetic")
PR2_RESULTS = MAIN / "experiments/E9_scored_g4/pilot_r2/run/results"
PR2_COMMIT = "2276c247782d8b2cc96298f9b75b7ba79af4352c"
MODEL_REL = "third_party_cad/robot/generated/xarm7_g2_1305+.xml"
TABLE_REL = "experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz"   # git-ignored manifest artifact
TARGET = {"x6": ("s28151", "t18"), "x4": ("s28151", "t18"), "c5": ("s28154", "t4"), "c5b": ("s28157", "t8")}
TID, TURN = "s28151", "t18"
FORK_PHASE, STOP_PHASE_END = f"TA_{TURN}", f"TURN_{TURN}"
EPS_M = 1e-9
VARIANTS = {"x6": ["x6_px", "x6_py", "x6_pz"], "x4": ["x4_sq"], "c5": ["c5_sq"], "c5b": ["c5b_sq"]}
FOLDER = {"x6": "X6", "x4": "X4", "c5": "C5", "c5b": "C5b"}
C5_CAUSE1_MAX_DEG, C5_CAUSE5_MIN_DEG, E3_C5_MAX_DEG = 0.5, 1.0, 0.2
C5B_CAUSE1_MAX_DEG, C5B_MOVE_MIN_DEG, E3_C5B_MAX_DEG = 0.3, 1.0, 0.2


def set_target(variant: str) -> None:
    """X6/X4: s28151 t18; C5: s28154 t4; C5b: s28157 t8 (module globals used by run and analyse)."""
    global TID, TURN, FORK_PHASE, STOP_PHASE_END
    TID, TURN = TARGET[variant]
    FORK_PHASE, STOP_PHASE_END = f"TA_{TURN}", f"TURN_{TURN}"
# pre-stated thresholds (docstring; copied from the review's table where it gives them)
X6_STABLE_DEG, X6_UNSTABLE_DEG = 0.1, 0.3
X4_H1_MAX_DEG, X4_HMC_DEG, PADNORMAL_SHARE = 0.5, (1.2, 1.4), 0.7
E1_MAX_DEG, E2_MAX_MM, E3_MAX_DEG, E3_FLAG_DEG = 0.01, 0.5, 0.5, 0.3
VM_TOL_DEG, V1C_TOL_DEG = 0.05, 1e-9
DISCLOSURE = ("DIAGNOSTIC_STATE_EDIT: this run's cube state was edited by hand at the start of the fork phase "
              "(fork_phase in the summary; D51 check {v}); a counterfactual for diagnosis only, outside every evaluation; never part of any scored "
              "path; disclose wherever quoted")
KEEP_COLS = ("t", "phase", "baseA_R", "core_R", "core_rotvec_A", "layer_yawA_deg", "ctrlB", "apA_mm")


# ---- pure helpers (unit-tested without MuJoCo: test_x_t18_variants.py) ------------------------------------------------
def _perms() -> np.ndarray:
    out = []
    for p in itertools.permutations(range(3)):
        for s in itertools.product((1, -1), repeat=3):
            M = np.zeros((3, 3))
            for i in range(3):
                M[i, p[i]] = s[i]
            if np.linalg.det(M) > 0:
                out.append(M)
    return np.array(out)


PERMS = _perms()


def rotvec(R: np.ndarray) -> np.ndarray:
    """Rotation vector (rad) of a rotation matrix; exact near 0 and near pi."""
    c = np.clip((np.trace(R) - 1) / 2, -1.0, 1.0)
    ang = float(np.arccos(c))
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    if ang < 1e-12:
        return w
    if np.pi - ang < 1e-6:                                  # near a half turn: axis from R + I
        B = (R + np.eye(3)) / 2
        k = int(np.argmax(np.diag(B)))
        ax = B[:, k] / np.sqrt(max(B[k, k], 1e-300))
        if w @ ax < 0:
            ax = -ax
        return ax / np.linalg.norm(ax) * ang
    return w * (ang / np.sin(ang))


def expm_rotvec(w: np.ndarray) -> np.ndarray:
    th = float(np.linalg.norm(w))
    if th < 1e-15:
        return np.eye(3)
    k = np.asarray(w, float) / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def lattice_residual(Rrel: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(w, M): Rrel = expm(w) M with M the nearest axis-aligned orientation (largest trace of Rrel M^T)."""
    E = np.einsum("ij,pkj->pik", Rrel, PERMS)
    best = int(np.argmax(np.trace(E, axis1=1, axis2=2)))
    return rotvec(E[best]), PERMS[best]


def quat_to_mat(q: np.ndarray) -> np.ndarray:
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def mat_to_quat(R: np.ndarray) -> np.ndarray:
    """wxyz, w >= 0 (MuJoCo convention)."""
    t = np.trace(R)
    if t > 0:
        s = np.sqrt(t + 1.0) * 2
        q = np.array([0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s])
    else:
        i = int(np.argmax(np.diag(R)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = np.sqrt(1.0 + R[i, i] - R[j, j] - R[k, k]) * 2
        q = np.zeros(4)
        q[0] = (R[k, j] - R[j, k]) / s
        q[1 + i] = 0.25 * s
        q[1 + j] = (R[j, i] + R[i, j]) / s
        q[1 + k] = (R[k, i] + R[i, k]) / s
    q = q / np.linalg.norm(q)
    return q if q[0] >= 0 else -q


def squared_core(q_core: np.ndarray, angvel_local: np.ndarray, R_A: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict]:
    """X4's edit: the core orientation that is exactly square in A's frame, by the smallest rotation about the core
    origin; the angular velocity is kept in world axes (MuJoCo free joint: local axes). Returns (q_new, angvel_new,
    log)."""
    Rc = quat_to_mat(q_core)
    w, _ = lattice_residual(R_A.T @ Rc)
    Rw = R_A @ expm_rotvec(-w) @ R_A.T
    Rc_new = Rw @ Rc
    q_new = mat_to_quat(Rc_new)
    om_world = Rc @ np.asarray(angvel_local, float)
    av_new = quat_to_mat(q_new).T @ om_world
    w_after, _ = lattice_residual(R_A.T @ quat_to_mat(q_new))
    return q_new, av_new, {"residual_before_deg": np.degrees(w).tolist(),
                           "residual_after_deg": np.degrees(w_after).tolist(),
                           "edit_rotation_world_deg": np.degrees(rotvec(Rw)).tolist()}


def perturbed_pos(pos: np.ndarray, variant: str, eps: float = EPS_M) -> np.ndarray:
    axis = {"x6_px": 0, "x6_py": 1, "x6_pz": 2}[variant]
    out = np.array(pos, float, copy=True)
    out[axis] += eps
    return out


def turn_rotation_A(RA0, Rc0, RA1, Rc1) -> np.ndarray:
    """Rotation vector (deg, A's axes) of the core's rotation in A's frame between two states (as move()'s
    core_rot_deg: R1 R0^T with R = R_A^T R_core)."""
    R0, R1 = RA0.T @ Rc0, RA1.T @ Rc1
    return np.degrees(rotvec(R1 @ R0.T))


def x6_verdict(rots: list[float]) -> dict:
    spread = float(max(rots) - min(rots))
    v = ("stable" if spread < X6_STABLE_DEG else "Hns: unstable" if spread > X6_UNSTABLE_DEG else "between")
    return {"spread_deg": spread, "verdict": v}


def x4_verdict(rot_deg: float, w_deg) -> dict:
    w = np.abs(np.asarray(w_deg, float))
    share = float(w[1] / max(np.linalg.norm(w), 1e-12))
    if rot_deg <= X4_H1_MAX_DEG:
        v = "H1 (cause 1): offset re-seat explains t18"
    elif X4_HMC_DEG[0] <= rot_deg <= X4_HMC_DEG[1] and share >= PADNORMAL_SHARE:
        v = "Hmc (cause 5): move-type rotation about A's pad normal"
    else:
        v = "neither as stated"
    return {"core_rot_deg": float(rot_deg), "pad_normal_share": share, "verdict": v}


def c5_verdict(rot_deg: float, w_deg) -> dict:
    w = np.abs(np.asarray(w_deg, float))
    share = float(w[1] / max(np.linalg.norm(w), 1e-12))
    if rot_deg <= C5_CAUSE1_MAX_DEG:
        v = "cause 1: the offset drove s28154 t4's rotation (squared start <= 0.5 deg)"
    elif rot_deg >= C5_CAUSE5_MIN_DEG:
        v = "cause 5: move-type rotation persists from a squared start (>= 1.0 deg)"
    else:
        v = "mixed (0.5-1.0 deg)"
    return {"core_rot_deg": float(rot_deg), "pad_normal_share": share, "verdict": v}


def c5b_verdict(rot_deg: float, w_deg) -> dict:
    w = np.asarray(w_deg, float)
    share = float(abs(w[1]) / max(np.linalg.norm(w), 1e-12))
    if rot_deg <= C5B_CAUSE1_MAX_DEG:
        v = "cause 1: the carried pad-normal offset drove s28157 t8 (squared start <= 0.3 deg)"
    elif rot_deg >= C5B_MOVE_MIN_DEG:
        v = "move type: >= 1.0 deg persists from a squared start"
    elif w[1] < 0 and share >= PADNORMAL_SHARE:
        v = "cause 1 + half-turn push: 0.3-1.0 deg about A's -y (pad normal)"
    else:
        v = "mixed (0.3-1.0 deg, not mostly about A's -y)"
    return {"core_rot_deg": float(rot_deg), "pad_normal_share": share, "w_y_deg": float(w[1]), "verdict": v}


def out_allowed(out: Path) -> bool:
    """Outputs only under this folder's out/ (never under pilot_r2/)."""
    o = out.resolve()
    base = (HERE / "out").resolve()
    return (o == base or base in o.parents) and "pilot_r2" not in o.parts


# ---- run (MuJoCo; not run when this file was written) -----------------------------------------------------------------
class State:
    role = "parent"
    variant_set = None
    forked = False
    fork_t = None
    prefix = None
    children: dict = {}
    edit: dict | None = None
    moves: list = []


def apply_edit(v: str, arm, R) -> dict:
    import mujoco
    m, d = arm.m, arm.d
    jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "core_free")
    qa, va = int(m.jnt_qposadr[jid]), int(m.jnt_dofadr[jid])

    def scratch(qpos, qvel):                                 # a separate MjData: the tour's d is never recomputed
        d2 = mujoco.MjData(m)
        d2.qpos[:], d2.qvel[:] = qpos, qvel
        if m.na:
            d2.act[:] = d.act
        d2.ctrl[:] = d.ctrl
        mujoco.mj_forward(m, d2)
        return d2

    def max_pen_mm(d2):
        cub = set(int(g) for g in arm.ro.geom_ids)
        robot = set(int(g) for g in list(arm.gA_all) + list(arm.gB_all) + list(arm.tipsA) + list(arm.tipsB))
        pen = 0.0
        for i in range(int(d2.ncon)):
            g1, g2 = int(d2.contact.geom1[i]), int(d2.contact.geom2[i])
            if (g1 in cub and g2 in robot) or (g2 in cub and g1 in robot):
                pen = max(pen, -float(d2.contact.dist[i]) * 1e3)
        return pen

    d0 = scratch(d.qpos, d.qvel)
    RA = d0.xmat[arm.baseA].reshape(3, 3).copy()
    log = {"variant": v, "t": float(d.time), "phase": FORK_PHASE, "joint": "core_free",
           "qpos_before": d.qpos[qa:qa + 7].tolist(), "max_cubie_robot_penetration_before_mm": max_pen_mm(d0)}
    if v.startswith("x6_"):
        d.qpos[qa:qa + 3] = perturbed_pos(d.qpos[qa:qa + 3], v)
        log["edit"] = f"core position + {EPS_M} m along world {v[-1]}"
    elif v in ("x4_sq", "c5_sq", "c5b_sq"):
        q_new, av_new, info = squared_core(d.qpos[qa + 3:qa + 7], d.qvel[va + 3:va + 6], RA)
        d.qpos[qa + 3:qa + 7] = q_new
        d.qvel[va + 3:va + 6] = av_new
        log.update(info)
        log["edit"] = "core orientation squared in A's frame (rigid rotation about the core origin)"
    else:
        raise ValueError(v)
    d1 = scratch(d.qpos, d.qvel)
    w1, _ = lattice_residual(d1.xmat[arm.baseA].reshape(3, 3).T @ d1.xmat[arm.core].reshape(3, 3))
    log.update({"qpos_after": d.qpos[qa:qa + 7].tolist(), "residual_after_edit_deg": np.degrees(w1).tolist(),
                "max_cubie_robot_penetration_after_mm": max_pen_mm(d1),
                "disclosure": DISCLOSURE.format(v=v)})
    msg = f"{DISCLOSURE.format(v=v)} [{log['edit']}, t={log['t']:.4f}]"
    arm.sim.violations.append(msg)                           # visible in every record of this run
    if getattr(arm.sim, "_snap", None) is not None:          # the disclosed edit only; other writes still caught
        arm.sim._snap["qpos"] = np.array(d.qpos, copy=True)
        arm.sim._snap["qvel"] = np.array(d.qvel, copy=True)
    return log


def load_d41(code: Path, records: Path, manifest: Path):
    replay_py = code / "experiments" / "D41_rca_replay" / "replay.py"
    spec = importlib.util.spec_from_file_location("d41_replay", replay_py)
    R = importlib.util.module_from_spec(spec)
    sys.modules["d41_replay"] = R
    spec.loader.exec_module(R)
    R.REPO = code                                            # as replay_pr2.main
    R.PILOT = code / "experiments" / "E9_scored_g4" / "pilot_r2"
    R.TRIALS = R.PILOT / "trials.json"
    R.REC_DIR = records
    R.MANIFEST = manifest
    R.BLOBS = HERE / "py_blobs_2276c24.tsv"
    R.PILOT_COMMIT = PR2_COMMIT[:7]
    return R


def preflight(code: Path, records: Path, manifest: Path, out: Path) -> list[str]:
    why = []
    if not out_allowed(out):
        why.append(f"--out {out} is not under {HERE / 'out'} (or is under pilot_r2)")
    for p in (code / "experiments" / "D41_rca_replay" / "replay.py", code / ".git", code / MODEL_REL, code / TABLE_REL,
              records / f"{TID}.json", manifest, HERE / "py_blobs_2276c24.tsv"):
        if not p.exists():
            why.append(f"{p} not found")
    return why


def run(a) -> int:
    set_target(a.variant)
    code = Path(a.code).resolve()
    out = Path(a.out) / FOLDER[a.variant]
    why = preflight(code, Path(a.records), Path(a.manifest), out)
    if why:
        print("REFUSED: " + "; ".join(why))
        return 2
    R = load_d41(code, Path(a.records), Path(a.manifest))
    free = R.mem_available_gb()
    if free is not None and free < a.min_free_gb:
        print(f"REFUSED: MemAvailable {free:.1f} GB < {a.min_free_gb} GB")
        return 2
    trials = {t["tid"]: t for t in json.loads(R.TRIALS.read_text())["trials"]}
    t = trials[TID]
    rec_ref = json.loads((R.REC_DIR / f"{TID}.json").read_text())
    trial = {k: t[k] for k in ("exp", "tid", "seed", "hold", "sequence", "plan", "fault", "fault_op", "scored",
                               "draw_seed", "r")}
    trial["plan_sha256"] = rec_ref["plan_sha256"]
    assert trial["fault"] is None and trial["fault_op"] is None and not trial["scored"], trial
    assert R.sha256(R.REPO / trial["plan"]) == rec_ref["plan_sha256"], "plan differs from the pilot's"
    State.variant_set = a.variant
    print(f"D51 {FOLDER[a.variant]} (DIAGNOSTIC): {TID} fork before {FORK_PHASE}, stop after {STOP_PHASE_END}; "
          f"variants {VARIANTS[a.variant]} + control", flush=True)

    spec = importlib.util.spec_from_file_location("e9_run", R.REPO / "experiments" / "E9_scored_g4" / "run.py")
    e9 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e9)
    EX = e9.SeqTourExecutor
    R.AUD = R.Audit(FORK_PHASE, None, STOP_PHASE_END, None)
    EX.reset_phase()
    st = EX._mod()
    hooks = R.install_hooks(st)
    phases = [str(x) for x in st.HO.PHASES]

    orig_move = st.TA.TwoArm.move

    def move_capture(self, mv):                              # read-only: keeps move()'s own result dict
        res = orig_move(self, mv)
        State.moves.append({"t_end": float(self.d.time), "move": res})
        return res
    st.TA.TwoArm.move = move_capture

    orig_before = R.Audit.before

    def before(self, arm):
        if State.role == "parent" and not State.forked and self.h is not None and self.h.phase == FORK_PHASE:
            fork_all(self, arm)
        orig_before(self, arm)

    def fork_all(aud, arm):
        State.forked = True
        State.fork_t = float(arm.d.time)
        State.prefix = R.compare(aud.h, phases, TID)        # read-only: the prefix vs the pilot record (V1p)
        State.moves = []
        ok = bool(State.prefix.get("trace_identical") and State.prefix.get("signals_identical"))
        print(f"FORK at t={State.fork_t:.4f} ({FORK_PHASE}); prefix bit-identical {ok}", flush=True)
        if not ok:
            print("prefix not bit-identical: no variant forked (void); the control continues", flush=True)
            State.role = "control"
            return
        for v in VARIANTS[State.variant_set]:
            sys.stdout.flush()
            sys.stderr.flush()
            pid = os.fork()
            if pid == 0:
                State.role = v
                State.edit = apply_edit(v, arm, R)
                print(f"[{v}] edit applied: {json.dumps(State.edit, default=float)[:400]}", flush=True)
                return
            _, status = os.waitpid(pid, 0)
            State.children[v] = os.waitstatus_to_exitcode(status)
            print(f"child {v} exit {State.children[v]}", flush=True)
        State.role = "control"

    R.Audit.before = before
    prov = R.artifact_check(trial["plan"])
    t0 = time.perf_counter()
    stop, exc = None, None
    try:
        EX.run_tour(trial, None)
        stop = "tour ended before the stop condition"
    except R.StopReplay as e:
        stop = str(e)
    except Exception as e:  # noqa: BLE001
        import traceback
        exc = traceback.format_exc()
        stop = f"exception: {type(e).__name__}: {e}"
    finally:
        EX.teardown()
    rc = finish(R, st, out, trial, prov, hooks, phases, stop, exc, time.perf_counter() - t0, free)
    if State.role not in ("parent", "control"):              # a forked variant: never return into the parent's code
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(rc)
    return rc


def finish(R, st, out, trial, prov, hooks, phases, stop, exc, wall, free) -> int:
    aud, role = R.AUD, State.role
    h = aud.h
    folder = out / role
    folder.mkdir(parents=True, exist_ok=True)
    mods = R.module_check()
    arm = aud.arm
    res = {"check": FOLDER[State.variant_set], "role": role, "trial": trial, "fork_phase": FORK_PHASE,
           "stop_phase_end": STOP_PHASE_END, "fork_t": State.fork_t, "stop": stop, "exception": exc,
           "DIAGNOSTIC_STATE_EDIT": State.edit is not None, "edit": State.edit,
           "disclosure": DISCLOSURE.format(v=role) if State.edit is not None else None,
           "sim_time_end_s": float(h.d.time) if h is not None else None, "wall_s": wall,
           "mem_available_gb_start": free, "peak_rss_mb": R.peak_rss_mb(), "hooks": hooks,
           "prefix_bit_identity": State.prefix, "children_exit": dict(State.children) if role == "control" else None,
           "moves_after_fork": State.moves, "modules": {k: (v if k != "identical_to_pilot_commit" else len(v))
                                                         for k, v in mods.items()},
           "audited_sim_violations": list(getattr(arm.sim, "violations", []) or []) if arm else None,
           "numerical_failures": list(getattr(arm.sim, "numerical_failures", []) or []) if arm else None,
           "provenance": prov}
    if role == "control" and h is not None and h.mon is not None:
        res["bit_identity"] = R.compare(h, phases, trial["tid"])
    if aud.ready and aud.rows:
        cols = aud.col_slices()
        rows = np.array(aud.rows)
        keep = {k: rows[:, cols[k][0]:cols[k][1]] for k in KEEP_COLS if k in cols}
        np.savez_compressed(folder / "rows.npz", phase_names=np.array(aud.phase_names), **keep)
        res["rows"] = int(len(rows))
    (folder / "summary.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    print(f"[{role}] STOP: {stop}; moves captured {len(State.moves)}; exception {exc is not None}; -> {folder}",
          flush=True)
    if role == "control":
        bi = res.get("bit_identity", {})
        ok = bool(bi.get("trace_identical") and bi.get("signals_identical") and not mods["differs"] and exc is None)
        return 0 if ok and all(c == 0 for c in State.children.values()) else 1
    if role == "parent":                                     # the fork point was never reached
        return 1
    return 0 if exc is None and State.moves else 1


# ---- analyse (no MuJoCo) ---------------------------------------------------------------------------------------------
def role_metrics(folder: Path) -> dict:
    S = json.loads((folder / "summary.json").read_text())
    out = {"role": S["role"], "exception": S["exception"], "stop": S["stop"],
           "numerical_failures": S.get("numerical_failures"), "edit": S.get("edit")}
    mv = S.get("moves_after_fork") or []
    out["move_captured"] = bool(mv)
    if mv:
        m = mv[-1]["move"]
        out["core_rot_deg"] = m["core_rot_deg"]
        out["drift_deg"] = m["nontarget_drift_deg"]
    z = folder / "rows.npz"
    if z.exists():
        Z = np.load(z)
        names = [str(x) for x in Z["phase_names"]]
        ph = Z["phase"][:, 0].astype(int)
        last = {names[p]: i for i, p in enumerate(ph) if 0 <= p < len(names)}
        if FORK_PHASE in last and STOP_PHASE_END in last:
            i0, i1 = last[FORK_PHASE], last[STOP_PHASE_END]
            RA0, Rc0 = Z["baseA_R"][i0].reshape(3, 3), Z["core_R"][i0].reshape(3, 3)
            RA1, Rc1 = Z["baseA_R"][i1].reshape(3, 3), Z["core_R"][i1].reshape(3, 3)
            w = turn_rotation_A(RA0, Rc0, RA1, Rc1)
            r0, _ = lattice_residual(RA0.T @ Rc0)
            out.update({"turn_rotvec_A_deg": w.tolist(), "turn_rot_audit_deg": float(np.linalg.norm(w)),
                        "r0_TA_end_deg": np.degrees(r0).tolist(), "r0_TA_end_norm_deg": float(np.degrees(np.linalg.norm(r0)))})
            if "core_rot_deg" in out:
                out["Vm_ok"] = bool(abs(out["turn_rot_audit_deg"] - out["core_rot_deg"]) <= VM_TOL_DEG)
    viol = S.get("audited_sim_violations") or []
    out["violations_other_than_disclosed_edit"] = [x for x in viol if not x.startswith("DIAGNOSTIC_STATE_EDIT")]
    return out, S


def analyse(a) -> int:
    set_target(a.variant)
    folder = Path(a.folder) if a.folder else HERE / "out" / FOLDER[a.variant]
    if not (folder / "control" / "summary.json").exists():
        print(f"NOT RUN: {folder / 'control' / 'summary.json'} not found")
        return 2
    ctrl, Sc = role_metrics(folder / "control")
    rec_rot = None
    p = PR2_RESULTS / "PR2" / f"{TID}.json"
    if p.exists():
        rec_rot = json.loads(p.read_text(encoding="utf-8"))["turn_logs"][TURN]["move"]["core_rot_deg"]
    pre = Sc.get("prefix_bit_identity") or {}
    bi = Sc.get("bit_identity") or {}
    res = {"check": FOLDER[a.variant], "DIAGNOSTIC_STATE_EDIT": True,
           "disclosure": DISCLOSURE.format(v=FOLDER[a.variant]),
           "V1p": bool(pre.get("trace_identical") and pre.get("signals_identical")
                       and not Sc["modules"].get("differs")),
           "V1c": bool(bi.get("trace_identical") and bi.get("signals_identical") and not ctrl["exception"]
                       and rec_rot is not None and "core_rot_deg" in ctrl
                       and abs(ctrl["core_rot_deg"] - rec_rot) <= V1C_TOL_DEG),
           "record_core_rot_deg": rec_rot, "control": ctrl}
    runs = {}
    for v in VARIANTS[a.variant]:
        if (folder / v / "summary.json").exists():
            runs[v], _ = role_metrics(folder / v)
    res["runs"] = runs
    valid = res["V1p"] and res["V1c"]
    complete = len(runs) == len(VARIANTS[a.variant]) and all(
        r["move_captured"] and not r["exception"] and not r["violations_other_than_disclosed_edit"]
        for r in runs.values())
    if not valid:
        res["outcome"] = "VOID (V1p or V1c failed)"
    elif not complete:
        res["outcome"] = "UNDECIDABLE (a variant run is missing, raised, or shows an undisclosed violation)"
    elif a.variant == "x6":
        rots = [runs[v]["core_rot_deg"] for v in VARIANTS["x6"]]
        res["x6"] = {**x6_verdict(rots), "core_rot_deg": rots,
                     "minus_control_deg": [r - ctrl["core_rot_deg"] for r in rots],
                     "drift_spread_deg": float(np.ptp([runs[v]["drift_deg"] for v in VARIANTS["x6"]]))}
        res["outcome"] = res["x6"]["verdict"]
    else:
        r = runs[VARIANTS[a.variant][0]]
        e3max = {"x4": E3_MAX_DEG, "c5": E3_C5_MAX_DEG, "c5b": E3_C5B_MAX_DEG}[a.variant]
        e = r["edit"] or {}
        e1 = float(np.linalg.norm(e.get("residual_after_edit_deg", [np.inf]))) <= E1_MAX_DEG
        e2 = float(e.get("max_cubie_robot_penetration_after_mm", np.inf)) <= E2_MAX_MM
        e3v = r.get("r0_TA_end_norm_deg", np.inf)
        res["edit_checks"] = {"E1": e1, "E2": e2, "E3": bool(e3v <= e3max), "E3_max_deg": e3max,
                              "E3_flag_0p3_0p5": bool(a.variant == "x4" and E3_FLAG_DEG < e3v <= E3_MAX_DEG),
                              "r0_TA_end_norm_deg": e3v}
        if not (e1 and e2):
            res["outcome"] = "VOID (edit check E1 or E2 failed)"
        elif e3v > e3max:
            res["outcome"] = "UNDECIDABLE (E3: the grip re-tilted the cube during TA)"
        else:
            fn = {"x4": x4_verdict, "c5": c5_verdict, "c5b": c5b_verdict}[a.variant]
            res[a.variant] = fn(r["core_rot_deg"], r["turn_rotvec_A_deg"])
            res["outcome"] = res[a.variant]["verdict"]
    (folder / f"{a.variant}_checks.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    print(json.dumps(res, indent=1, default=float)[:6000])
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--variant", required=True, choices=sorted(VARIANTS))
    r.add_argument("--code", required=True, help="detached checkout of the PR2 run commit 2276c24 (Windows git)")
    r.add_argument("--records", default=str(PR2_RESULTS / "PR2"))
    r.add_argument("--manifest", default=str(PR2_RESULTS / "MANIFEST.json"))
    r.add_argument("--out", default=str(HERE / "out"))
    r.add_argument("--min-free-gb", type=float, default=5.0)
    n = sub.add_parser("analyse")
    n.add_argument("--variant", required=True, choices=sorted(VARIANTS))
    n.add_argument("--folder")
    a = ap.parse_args()
    return run(a) if a.cmd == "run" else analyse(a)


if __name__ == "__main__":
    sys.exit(main() or 0)
