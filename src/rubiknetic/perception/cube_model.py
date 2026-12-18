"""Design geometry of the stickered cube, in the cube (core) frame, and its world placement for an assumed pose.

Design constants are passed in (pitch, gap, sticker half-size, sticker thickness), so this module imports no scene
code. The D47 probe reads them from the M7 parameters and D18's sticker constants and records them in the calibration
file; the estimator then reads only that file.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from rubiknetic.cube_logic.notation import FACE_NORMAL

from .facelets import SLOTS


@dataclass(frozen=True)
class CubeDesign:
    pitch: float
    gap: float
    sticker_half: float
    sticker_t: float

    def facelet_frames(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Cube-frame centre (54,3) of each sticker's outer surface, outward normal, and two in-plane unit axes."""
        h = (self.pitch - self.gap) / 2
        cen, nor, a1, a2 = [], [], [], []
        for f, p in SLOTS:
            n = np.array(FACE_NORMAL[f], float)
            cen.append(np.array(p, float) * self.pitch + n * (h + self.sticker_t))
            k = int(np.argmax(np.abs(n)))
            e1, e2 = [np.eye(3)[j] for j in range(3) if j != k]
            nor.append(n)
            a1.append(e1)
            a2.append(e2)
        return np.array(cen), np.array(nor), np.array(a1), np.array(a2)

    def to_dict(self) -> dict:
        return {"pitch": self.pitch, "gap": self.gap, "sticker_half": self.sticker_half, "sticker_t": self.sticker_t}


def place(design: CubeDesign, R: np.ndarray, t: np.ndarray):
    """World sticker centres, normals and in-plane axes for cube pose (R: cube->world rotation, t: centre)."""
    c, n, a1, a2 = design.facelet_frames()
    R = np.asarray(R, float)
    return c @ R.T + np.asarray(t, float), n @ R.T, a1 @ R.T, a2 @ R.T
