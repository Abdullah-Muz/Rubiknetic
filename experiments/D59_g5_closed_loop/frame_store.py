"""D59 revision 3: camera frames saved by the SIMULATION side (DEVELOPMENT; UNSCORED; 2026-12-23).

One file per tour, ``<run>_frames/<tid>.frames``, append-only and hash-chained. The robot's runtime never gets this object or its path; the
executor's simulation part calls it, and the check number is counted here, not by the runtime.

  file    = entry, entry, ...       entry = one JSON line, then ``bytes`` bytes of payload (0 for entries without a picture)
  scene   {"entry": "scene", "k", "sim_time", "data"}                 joint state, pose from the joint encoders: inputs of the reader
  frame   {"entry": "frame", "k", "view", "camera", "kind", "sim_time", "exposure", "pixel_format", "sensor", "shape", "dtype",
           "clean_sha256", "seen_sha256", "bytes"}
          kind "metering" / "exposed": the last one of a camera is the picture that was read. The payload is the frame BEFORE sensor noise.
          ``seen_sha256``: hash of the picture that was delivered, after the noise. ``sensor``: null, or the level and the two noise keys
  none    {"entry": "none", "k", "view", "camera", "sim_time"}          this camera delivered no picture
Every line carries ``prev``: SHA-256 of all bytes of the file before it.
"""
from __future__ import annotations

import hashlib
import json
import zlib
from pathlib import Path

import numpy as np

CAMERAS = ("rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "low_az30_el15")
SENSOR_KEYS = {"level", "frame_key", "pattern_key"}


def image_sha256(img: np.ndarray) -> str:
    a = np.ascontiguousarray(img)
    return hashlib.sha256(f"{a.shape}{a.dtype}".encode() + a.tobytes()).hexdigest()


def deliver(clean: np.ndarray, sensor: dict | None) -> np.ndarray:
    """The picture that the camera hands over: the clean frame, or the frame after the sensor model (D47 ``sensor_noise``)."""
    if sensor is None:
        return clean
    import sys
    p = str(Path(__file__).resolve().parents[1] / "D47_g5_perception")
    if p not in sys.path:
        sys.path.insert(0, p)
    import sensor_noise as SN
    cfg = SN.LEVELS[sensor["level"]]
    return SN.apply(clean, cfg, np.random.default_rng(sensor["frame_key"]),
                    SN.pattern_maps(cfg, clean.shape, np.random.default_rng(sensor["pattern_key"])))


class FrameStore:
    """Writer. ``new_check`` starts the next check point; ``frame`` returns the delivered picture and its hash."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._f = open(self.path, "xb")
        self._h, self.k, self.n = hashlib.sha256(), -1, 0

    def _write(self, line: dict, payload: bytes = b"") -> None:
        raw = (json.dumps({**line, "bytes": len(payload), "prev": self._h.hexdigest()}, sort_keys=True) + "\n").encode() + payload
        self._f.write(raw)
        self._f.flush()
        self._h.update(raw)
        self.n += 1

    def new_check(self, sim_time: float, data: dict) -> int:
        self.k += 1
        self._write({"entry": "scene", "k": self.k, "sim_time": sim_time, "data": data})
        return self.k

    def frame(self, view: int, camera: str, kind: str, sim_time: float, clean: np.ndarray, *, exposure: float = 1.0, pixel_format: str = "RGB8",
              sensor: dict | None = None) -> tuple[np.ndarray, str]:
        if self.k < 0 or camera not in CAMERAS or kind not in ("metering", "exposed") or view not in (1, 2):
            raise ValueError("a frame needs a check point, a known camera, view 1 or 2, and its kind")
        if sensor is not None and set(sensor) != SENSOR_KEYS:
            raise ValueError("sensor: level, frame_key, pattern_key")
        seen = deliver(clean, sensor)
        sha = image_sha256(seen)
        self._write({"entry": "frame", "k": self.k, "view": view, "camera": camera, "kind": kind, "sim_time": sim_time, "exposure": exposure,
                     "pixel_format": pixel_format, "sensor": sensor, "shape": list(clean.shape), "dtype": str(clean.dtype),
                     "clean_sha256": image_sha256(clean), "seen_sha256": sha}, zlib.compress(np.ascontiguousarray(clean).tobytes(), 6))
        return seen, sha

    def no_frame(self, view: int, camera: str, sim_time: float) -> None:
        self._write({"entry": "none", "k": self.k, "view": view, "camera": camera, "sim_time": sim_time})

    def close(self) -> dict:
        self._f.close()
        return {"file": self.path.name, "sha256": self._h.hexdigest(), "entries": self.n, "checks": self.k + 1}


class NoStore:
    """Stand-in where nothing is to be saved (single calls in tests). Same results, no file."""
    k = -1

    def new_check(self, sim_time, data):
        self.k += 1
        return self.k

    def frame(self, view, camera, kind, sim_time, clean, *, exposure=1.0, pixel_format="RGB8", sensor=None):
        seen = deliver(clean, sensor)
        return seen, image_sha256(seen)

    def no_frame(self, *a):
        pass
