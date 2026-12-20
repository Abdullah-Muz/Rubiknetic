"""D52 option A2 (UNSCORED, PROPOSAL, not applied to any frozen file): receiver orientation matched to the giver from
robot kinematics only. Pure numpy helpers, unit-tested without MuJoCo (test_a2_match.py); used by the seq_tour.py
patch experiments/D51_pr2_rca/patches/A2_receiver_roll_match.patch (applied only in a throwaway checkout).

Inputs are gripper orientations from the arms' own joint encoders through forward kinematics (in the simulator:
d.xmat of A's and B's gripper-base bodies, which MuJoCo computes from the joint angles) and B's J7 joint axis (d.xaxis,
also from the joint angles). Nothing here reads, or can read, the cube's pose: the functions take rotation matrices and
an axis only.

Definitions (as D51 turn_pose.py / closure_pose.py, so the controller's number is the D51 audit quantity mis_BA):
  M = R_B^T R_A                  A's gripper orientation seen from B's gripper (cube-independent)
  M = E Q                        Q the nearest of the 24 axis-aligned rotations (the nominal grasp-pair relation:
                                 both COAX grippers have their axes on cube axes), E small, in B's axes
  mis_BA = rotvec(E) (deg)       x third axis, y pad normal, z approach axis of B's gripper
B's body-frame rotation X = E brings M to Q exactly (R_B X)^T R_A = X^T E Q = Q. B can roll only about its J7 axis a
(world); the J7 change that best realises X is the component of X's world rotation vector R_B rotvec(E) along a:
  dq7 = (R_B rotvec(E)) . a      (rad; positive = right-hand rotation about a, MuJoCo's hinge convention)
A receive (option A2, A side): A's grasp orientation target becomes R_B Q', Q' the nearest axis-aligned rotation to
R_B^T R_grasp (B's measured gripper orientation composed with the nominal B->A relation), instead of the compiled
R_grasp (D26 handoff.r1's REGRASP 'kin' construction, orientation part).
"""
from __future__ import annotations

import itertools

import numpy as np

ROLL_MAX_DEG = 4.0       # a larger B roll correction is not acted on (recorded): PR2/D10 straddle mis_BA_z
#                          +1.52 +- 0.38 deg (D51 S4), so 4 deg is > 6 sd; also far from the 45 deg symmetry ambiguity
ROLL_TOL_DEG = 0.05      # below this the loop stops (J7 tracking resolution, ASSUMPTION)
ITERS = 2                # closed loop on B's own encoders, 2 iterations (as recentre / handoff CL_ITERS)
A_TARGET_MAX_DEG = 4.0   # an A-receive target change larger than this is not acted on (compiled R_grasp kept)


def axis_rotations() -> list[np.ndarray]:
    """The 24 proper rotations that map the coordinate axes onto themselves (signed permutation matrices)."""
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1.0, -1.0), repeat=3):
            M = np.zeros((3, 3))
            for i, (p, s) in enumerate(zip(perm, signs)):
                M[i, p] = s
            if np.linalg.det(M) > 0:
                out.append(M)
    return out


AXIS_ROTS = axis_rotations()


def rotvec(R: np.ndarray) -> np.ndarray:
    """Rotation vector (rad) of a rotation matrix, valid over the whole range 0..pi (near pi the axis comes from the
    symmetric part, where the antisymmetric part vanishes)."""
    R = np.asarray(R, float)
    c = float(np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0))
    a = float(np.arccos(c))
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a < 1e-12:
        return np.zeros(3)
    if a < np.pi - 1e-3:
        return w / (2.0 * np.sin(a)) * a
    S = ((R + R.T) / 2.0 - c * np.eye(3)) / (1.0 - c)   # = n n^T exactly (symmetric part of Rodrigues)
    k = int(np.argmax(np.diag(S)))
    n = S[:, k] / np.sqrt(max(S[k, k], 1e-300))
    n = n / np.linalg.norm(n)
    if n @ w < 0:
        n = -n
    return n * a


def nearest_axis_rotation(M: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(Q, e): Q the axis-aligned rotation nearest M (largest trace of M Q^T = smallest angle), e = rotvec(M Q^T) in rad
    (M = E Q, E expressed on the left). Selecting by trace, not by |rotvec|, keeps a candidate exactly 180 deg away
    (whose antisymmetric part vanishes) from ever being taken as nearest."""
    M = np.asarray(M, float)
    Q = max(AXIS_ROTS, key=lambda Q_: float(np.trace(M @ Q_.T)))
    return Q, rotvec(M @ Q.T)


def roll_correction(R_A: np.ndarray, R_B: np.ndarray, j7_axis_world: np.ndarray,
                    max_deg: float = ROLL_MAX_DEG) -> dict:
    """B's J7 correction that removes its gripper-vs-A mismatch about the J7 axis. R_A, R_B: world orientations of A's
    and B's gripper frames (encoder FK); j7_axis_world: B's J7 axis in the world (encoder FK). Returns mis_BA (deg, B's
    axes), dq7 (rad and deg), and act (False when |dq7| > max_deg: not acted on, recorded)."""
    R_A, R_B = np.asarray(R_A, float), np.asarray(R_B, float)
    a = np.asarray(j7_axis_world, float)
    a = a / np.linalg.norm(a)
    Q, e = nearest_axis_rotation(R_B.T @ R_A)
    dq7 = float((R_B @ e) @ a)
    return {"mis_BA_deg": np.degrees(e).tolist(), "Q": Q.astype(int).tolist(), "dq7_rad": dq7,
            "dq7_deg": float(np.degrees(dq7)), "act": bool(abs(np.degrees(dq7)) <= max_deg)}


def a_target_orientation(R_B: np.ndarray, R_grasp: np.ndarray, max_deg: float = A_TARGET_MAX_DEG) -> dict:
    """A-receive orientation target from B's measured gripper orientation R_B and the compiled grasp R_grasp: R_B Q,
    Q the nearest axis-aligned rotation to R_B^T R_grasp. Returns R (the target to use: R_B Q, or R_grasp when the
    change exceeds max_deg), change_deg (angle between R_B Q and R_grasp) and act."""
    R_B, R_grasp = np.asarray(R_B, float), np.asarray(R_grasp, float)
    Q, _ = nearest_axis_rotation(R_B.T @ R_grasp)
    R_new = R_B @ Q
    change = float(np.degrees(np.linalg.norm(rotvec(R_grasp.T @ R_new))))
    act = change <= max_deg
    return {"R": (R_new if act else R_grasp), "change_deg": change, "change_rotvec_deg_grasp_axes":
            np.degrees(rotvec(R_grasp.T @ R_new)).tolist(), "act": bool(act)}
