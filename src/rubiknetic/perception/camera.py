"""Pinhole camera model and calibration file I/O (numpy only; no simulator import).

Convention: pixel (u, v) = (column, row) as floats with pixel centres at integer + 0.5 (u right, v down). The camera
frame is given by its world position and three orthonormal world vectors: ``right``, ``up`` and ``forward`` (the
optical axis). Intrinsics: focal length ``f`` in pixels (square pixels) and principal point (cx, cy). No lens
distortion (the MuJoCo renderer has none); a G5 calibration would add it only if a held-out condition introduces it.

``free_camera`` reproduces the geometry of a MuJoCo free camera (lookat, distance, azimuth, elevation in degrees,
negative elevation looking down, vertical field of view ``fovy``). This is a statement about MuJoCo's documented
camera convention; the render probe (D47) checks it against the renderer's own camera and against label centroids.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np


@dataclass
class Camera:
    name: str
    pos: np.ndarray
    right: np.ndarray
    up: np.ndarray
    forward: np.ndarray
    f: float
    cx: float
    cy: float
    width: int
    height: int

    def project(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """World points (..., 3) -> pixel coordinates (..., 2) and depth along the optical axis (...)."""
        r = np.asarray(X, float) - self.pos
        z = r @ self.forward
        with np.errstate(divide="ignore", invalid="ignore"):
            u = self.cx + self.f * (r @ self.right) / z
            v = self.cy - self.f * (r @ self.up) / z
        return np.stack([u, v], -1), z

    def to_dict(self) -> dict:
        d = asdict(self)
        for k in ("pos", "right", "up", "forward"):
            d[k] = [float(x) for x in np.asarray(d[k])]
        return d

    @staticmethod
    def from_dict(d: dict) -> "Camera":
        kw = dict(d)
        for k in ("pos", "right", "up", "forward"):
            kw[k] = np.asarray(kw[k], float)
        return Camera(**kw)


def look_at(name: str, pos, target, width: int, height: int, fovy_deg: float, world_up=(0.0, 0.0, 1.0)) -> Camera:
    pos = np.asarray(pos, float)
    fwd = np.asarray(target, float) - pos
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.asarray(world_up, float))
    if np.linalg.norm(right) < 1e-9:
        raise ValueError("forward is parallel to world_up")
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    f = (height / 2) / np.tan(np.radians(fovy_deg) / 2)
    return Camera(name, pos, right, up, fwd, float(f), width / 2, height / 2, int(width), int(height))


def free_camera(name: str, lookat, distance: float, azimuth_deg: float, elevation_deg: float, width: int, height: int,
                fovy_deg: float) -> Camera:
    a, e = np.radians(azimuth_deg), np.radians(elevation_deg)
    fwd = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    pos = np.asarray(lookat, float) - distance * fwd
    return look_at(name, pos, lookat, width, height, fovy_deg)


def free_camera_params(pos, target) -> dict:
    """(lookat, distance, azimuth, elevation) of the MuJoCo free camera at ``pos`` looking at ``target``."""
    pos, target = np.asarray(pos, float), np.asarray(target, float)
    v = target - pos
    dist = float(np.linalg.norm(v))
    v /= dist
    return {"lookat": target.tolist(), "distance": dist, "azimuth": float(np.degrees(np.arctan2(v[1], v[0]))),
            "elevation": float(np.degrees(np.arcsin(np.clip(v[2], -1, 1))))}


def save_calibration(path: Path, cams: list[Camera], meta: dict | None = None) -> None:
    Path(path).write_text(json.dumps({"meta": meta or {}, "cameras": [c.to_dict() for c in cams]}, indent=1))


def load_calibration(path: Path) -> list[Camera]:
    return [Camera.from_dict(c) for c in json.loads(Path(path).read_text())["cameras"]]
