"""Pose-based visibility model for check-point scheduling (DRAFT; UNSCORED; D54, 2026-12-19). Geometry only.

A facelet is VISIBLE at a phase end when
  (1) at least ``min_cameras`` fixed cameras face it: cos(angle between the facelet's world normal and the ray from the
      facelet centre to the camera) >= ``cos_min`` (0.20, the estimator's ``EstimatorConfig.cos_min``), and
  (2) it is not under a fingertip pad of a gripper at the cube (``phases.Grip``; closed or open-in-place).

FACT inputs: the four fixed cameras of option B (positions copied from ``experiments/D47_g5_perception/
calibration.json`` at e32ff89; a test compares them with the file); cube centre C = (0.5, 0, 0.3) (D22
``geometry``: (L/2, 0, Hc); the calibration cameras look at this point; a test checks it against the compiled plans'
nominal A poses); sticker pitch 19 mm and half-size 28.475 mm (D47 design); fingertip pads: P-97 stabiliser
30 x 30 mm (half 15 mm lateral, depth 2 x 15 mm from the approach face; D17 hold.py TIP_HALF), C1 turner 25 mm wide,
inserted 14 mm (D17 turn.py TURNER_TIP_HALF, INSERTION_U); a COAX grasp id "COAX-<tip>:n<axis>:y<axis>" puts the
gripper on the n side with the pads on the +-y faces (D22 reach.world_grasps).

ASSUMPTION (coarse; to be calibrated on S3 renders): a pad covers a facelet when the sticker centre lies inside the
pad's footprint (lateral half-width x insertion depth from the approach face); arm bodies, finger links and an arm
standing near the cube (pre-grasp, approach, parked) block nothing. D47's view table (design §2.2) supports "B open
at its +x grasp leaves the +x face readable by rig (240, -60)" (7/9 accepted), but shows the low camera reading only
3/9 of the face toward arm A: the model is OPTIMISTIC. On the only real-pose run (D47 step 11, n = 1 handoff) the
estimator left 7 and 10 facelets unread (FK occlusion mask 5 / 8, unseen 2 / 2); this model's counts for the same
situations are in the D54 README. The runtime decision never uses this model: the estimator's own FK occlusion mask and sample gates decide what is
read. The scheduler uses it only to say where a check is possible at all.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from rubiknetic.cube_logic.notation import FACE_NORMAL
from rubiknetic.perception.facelets import SLOTS

C_WORLD = (0.5, 0.0, 0.3)
PITCH = 0.019
HALF = 1.5 * 0.019 - 5e-05 / 2           # sticker plane: 1.5 pitch minus half the gap (D22 geometry "half")

#: Option B fixed cameras (FACT: D47 calibration.json positions, e32ff89).
OPTION_B_CAMERAS: dict[str, tuple[float, float, float]] = {
    "rig_az60_el-30": (0.24019237886466832, -0.44999999999999996, 0.5999999999999999),
    "rig_az270_el15": (0.5000000000000001, 0.579555495773441, 0.14470857293848755),
    "rig_az240_el-60": (0.6500000000000001, 0.25980762113533157, 0.8196152422706631),
    "low_az30_el15": (-0.0019097822426847877, -0.28977774788672045, 0.14470857293848755),
}

#: fingertip pad footprint per tip: (lateral half-width, insertion depth from the approach face), metres.
PADS = {"p97": (0.015, 0.030), "c1": (0.0125, 0.014)}

_AX = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}
_N_CUBE = np.array([FACE_NORMAL[f] for f, _ in SLOTS], float)                        # (54, 3) cube-frame normals
_P_CUBE = np.array([np.array(p, float) * PITCH for _, p in SLOTS])                   # lattice positions
_P_CUBE = _P_CUBE + _N_CUBE * (HALF - (_P_CUBE * _N_CUBE).sum(1, keepdims=True))      # move onto the sticker plane


@dataclass(frozen=True)
class VisibilityConfig:
    cos_min: float = 0.20
    min_cameras: int = 1
    pad_margin: float = 0.0          # extra footprint (m) around each pad


def parse_gid(gid: str) -> dict:
    """"COAX-p97:n-x:y+y" -> {"kind", "tip", "n", "y"} (world axes as unit vectors)."""
    kind, rest = gid.split("-", 1)
    parts = rest.split(":")
    if kind != "COAX" or len(parts) != 3 or not parts[1].startswith("n") or not parts[2].startswith("y"):
        raise ValueError(f"unsupported grasp id {gid!r} (COAX only)")
    tip = parts[0]
    if tip not in PADS:
        raise ValueError(f"unknown tip {tip!r} in {gid!r}")
    return {"kind": kind, "tip": tip, "n": np.array(_AX[parts[1][1:]], float), "y": np.array(_AX[parts[2][1:]], float)}


def facelet_frames(R, C=C_WORLD) -> tuple[np.ndarray, np.ndarray]:
    """World centres (54, 3) and unit normals (54, 3) of the stickers for cube -> world rotation R."""
    R = np.asarray(R, float)
    return np.asarray(C, float) + _P_CUBE @ R.T, _N_CUBE @ R.T


def pad_covered(gid: str, R, C=C_WORLD, margin: float = 0.0) -> np.ndarray:
    """(54,) bool: facelets under the two pads of a COAX grasp (sticker-centre-in-footprint rule)."""
    g = parse_gid(gid)
    half_w, depth = PADS[g["tip"]]
    n, y = g["n"], g["y"]
    x = np.cross(y, -n)
    P, N = facelet_frames(R, C)
    q = P - np.asarray(C, float)
    on_pad_face = np.abs(N @ y) > 0.99
    from_face = HALF - q @ n
    lateral = np.abs(q @ x)
    return on_pad_face & (from_face <= depth + margin) & (lateral <= half_w + margin)


def camera_facing(R, cameras=None, C=C_WORLD, cos_min: float = 0.20) -> np.ndarray:
    """(n_cameras, 54) bool: the camera faces the sticker (cos >= cos_min)."""
    cams = OPTION_B_CAMERAS if cameras is None else cameras
    P, N = facelet_frames(R, C)
    out = []
    for pos in cams.values():
        v = np.asarray(pos, float)[None] - P
        out.append((N * v).sum(1) / np.linalg.norm(v, axis=1) >= cos_min)
    return np.array(out)


def visible(R, grips=(), cameras=None, C=C_WORLD, cfg: VisibilityConfig = VisibilityConfig()) -> dict:
    """{"visible": (54,) bool, "covered": (54,) bool, "n_cameras": (54,) int, "per_camera": {name: n}}."""
    cams = OPTION_B_CAMERAS if cameras is None else cameras
    facing = camera_facing(R, cams, C, cfg.cos_min)
    covered = np.zeros(54, bool)
    for gr in grips:
        covered |= pad_covered(gr.gid, R, C, cfg.pad_margin)
    ok = facing & ~covered[None]
    n_cam = ok.sum(0)
    return {"visible": n_cam >= cfg.min_cameras, "covered": covered, "n_cameras": n_cam,
            "per_camera": {name: int(ok[i].sum()) for i, name in enumerate(cams)}}


def world_face_of(R) -> dict:
    """{cube face letter: world direction name} for a cube -> world rotation (e.g. {"U": "+x", ...})."""
    R = np.asarray(R, float)
    inv = {v: k for k, v in _AX.items()}
    return {f: inv[tuple(int(round(c)) for c in R @ np.array(n, float))] for f, n in FACE_NORMAL.items()}
