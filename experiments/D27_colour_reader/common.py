"""D27 shared definitions (UNSCORED; G5 preparation): cameras, facelet indexing, nominal cube geometry, image I/O.

Nothing in this module reads simulator state. The cube geometry here is the DESIGN (pitch, gap, sticker size from the
M7 parameters and D18's sticker constants) and the NOMINAL cube pose from the D18 layout (P-108): centre (L/2, 0, H),
cube +z (U) = world +x, cube +x (R) = world +y, cube +y (B) = world +z. The estimator uses only these, the camera
model and RGB pixels.
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
W, H = 640, 480
LOOKAT = np.array([0.5, 0.0, 0.30])
DIST = 0.6
# D21's recommended set, every camera >= 0.14 m above the table: (azimuth, elevation) in MuJoCo's free-camera
# convention (negative elevation looks down)
CAMERAS = [(60, -30), (270, 15), (240, -60)]

FACES = ("U", "R", "F", "D", "L", "B")
FACE_NORMAL = {"U": (0, 0, 1), "D": (0, 0, -1), "R": (1, 0, 0), "L": (-1, 0, 0), "F": (0, -1, 0), "B": (0, 1, 0)}
NORMAL_FACE = {v: k for k, v in FACE_NORMAL.items()}
# where each cube face points at t0 in the world (P-108 layout); used for reporting only
FACE_WORLD = {"U": "U: world +x, toward arm B", "D": "D: world -x, toward arm A", "R": "R: world +y, gripped",
              "L": "L: world -y, gripped", "B": "B: world +z, top", "F": "F: world -z, bottom (table)"}

# nominal cube pose (layout, not state): columns = cube x, y, z axes in the world
CUBE_R = np.column_stack([[0, 1.0, 0], [0, 0, 1.0], [1.0, 0, 0]])
L_LAYOUT, H_LAYOUT = 1.0, 0.30
CUBE_C = np.array([L_LAYOUT / 2, 0.0, H_LAYOUT])


def facelets() -> list[tuple[str, tuple[int, int, int]]]:
    """The 54 facelet slots: (face, slot position p in {-1,0,1}^3 with p . n_face = 1), in a fixed order."""
    out = []
    for f in FACES:
        n = np.array(FACE_NORMAL[f])
        for x in (-1, 0, 1):
            for y in (-1, 0, 1):
                for z in (-1, 0, 1):
                    p = (x, y, z)
                    if np.dot(p, n) == 1:
                        out.append((f, p))
    assert len(out) == 54
    return out


FACELETS = facelets()
FACELET_INDEX = {k: i for i, k in enumerate(FACELETS)}
CENTRE_IDX = [i for i, (f, p) in enumerate(FACELETS) if np.count_nonzero(p) == 1]


def logical_facelets(g) -> list[str]:
    """Colour shown at every facelet slot (FACELETS order) by a logical cube state (a cube_logic GeometricCube)."""
    at = {tuple(int(v) for v in g.positions[i]): i for i in range(26)}
    out = []
    for f, p in FACELETS:
        n0 = g.rotations[at[p]].T @ np.array(FACE_NORMAL[f])
        out.append(NORMAL_FACE[tuple(int(v) for v in n0)])
    return out


def cube_geometry() -> dict:
    """Design geometry of the cube (m): pitch, gap, sticker half-size and thickness (D18 add_stickers)."""
    import importlib.util
    import sys
    repo = HERE.parents[1]
    sys.path.insert(0, str(repo / "experiments" / "D18_two_arm_m7"))
    import two_arm as TA  # noqa: E402  (read-only import of constants)
    p = TA.H.m7_params()
    return {"pitch": float(p.pitch), "gap": float(p.gap), "sticker_half": float(TA.STICKER_HALF),
            "sticker_t": float(TA.STICKER_T)}


def facelet_frames(geom: dict, centre=CUBE_C, R=CUBE_R) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """World centre, outward normal and two in-plane unit axes of every facelet sticker's outer surface, for the
    given cube pose (the estimator passes the nominal pose)."""
    h = (geom["pitch"] - geom["gap"]) / 2
    cen, nor, ax1, ax2 = [], [], [], []
    for f, p in FACELETS:
        n = np.array(FACE_NORMAL[f], float)
        c = np.array(p, float) * geom["pitch"] + n * (h + geom["sticker_t"])
        a = int(np.argmax(np.abs(n)))
        e1, e2 = [np.eye(3)[k] for k in range(3) if k != a]
        cen.append(centre + R @ c)
        nor.append(R @ n)
        ax1.append(R @ e1)
        ax2.append(R @ e2)
    return np.array(cen), np.array(nor), np.array(ax1), np.array(ax2)


def camera_model(az: float, el: float, dist: float = DIST, lookat=LOOKAT, fovy_deg: float = 45.0) -> dict:
    """Pinhole model of a MuJoCo free camera (extrinsics from lookat/distance/azimuth/elevation; intrinsics from
    fovy and the image size). Checked against the renderer's own scene camera in render.py."""
    a, e = np.radians(az), np.radians(el)
    fwd = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    pos = np.asarray(lookat, float) - dist * fwd
    up0 = np.array([-np.sin(e) * np.cos(a), -np.sin(e) * np.sin(a), np.cos(e)])
    right = np.cross(fwd, up0)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    f = (H / 2) / np.tan(np.radians(fovy_deg) / 2)
    return {"az": az, "el": el, "pos": pos, "fwd": fwd, "right": right, "up": up, "f": f, "cx": W / 2, "cy": H / 2}


def project(cam: dict, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """World points (..., 3) -> pixel (col, row) as floats (pixel centres at integer + 0.5), and depth."""
    r = X - cam["pos"]
    z = r @ cam["fwd"]
    u = cam["cx"] + cam["f"] * (r @ cam["right"]) / z
    v = cam["cy"] - cam["f"] * (r @ cam["up"]) / z
    return np.stack([u, v], -1), z


def write_png(path: Path, img: np.ndarray) -> None:
    """Minimal RGB PNG writer (stdlib zlib only)."""
    img = np.ascontiguousarray(img.astype(np.uint8))
    h, w = img.shape[:2]
    raw = b"".join(b"\x00" + img[i].tobytes() for i in range(h))

    def chunk(t, data):
        c = struct.pack(">I", len(data)) + t + data
        return c + struct.pack(">I", zlib.crc32(t + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    Path(path).write_bytes(png)
