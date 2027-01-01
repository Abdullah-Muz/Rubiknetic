"""D59 revision 5: camera frames saved by the SIMULATION side (DEVELOPMENT; UNSCORED; 2026-12-24).

One file per tour, ``<run>_frames/<tid>.frames``, append-only and hash-chained. The executor's simulation part calls it, and the check number is counted
here, not by the runtime. **The robot's runtime must never get this object or its path.** Nothing in this folder enforces that: it is a duty of the real executor (W-6).

  file    = entry, entry, ...       entry = one JSON line, then ``bytes`` bytes of payload (0 for entries without a picture)
  scene   {"entry": "scene", "k", "sim_time", "data", "truth"}        data: joint state, pose from the joint encoders: inputs of the reader. truth: {"slip": [mm, degrees]}, the
          simulator's own change of the cube pose in the holding gripper since the first check of this grasp, beyond the usual slide of the carries since then (the same table, ``expected_slide.py``;
          with two views at the start: since the second), and {"whole": [mm, degrees]}, the whole change with the usual slide; for the scorers only, never for the reader
  frame   {"entry": "frame", "k", "view", "camera", "kind", "sim_time", "exposure", "pixel_format", "sensor", "shape", "dtype",
           "clean_sha256", "seen_sha256", "bytes"}
          kind "metering" / "exposed": the last one of a camera is the picture that was read. The payload is the frame BEFORE sensor noise.
          ``seen_sha256``: hash of the picture that was delivered, after the noise. ``sensor``: null (made-up data only), or
          {level, frame_key, pattern_key} and, where they differ from the level's own values, {wb_error, corner_darkening, dark_offset_dn}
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
KINDS = ("metering", "exposed")
SENSOR_KEYS = {"level", "frame_key", "pattern_key"}
SENSOR_SETTING = ("wb_error", "corner_darkening", "dark_offset_dn")        # what a held-out sensor changes (plan section 3.3)
NOT_CHECKED = object()


def image_sha256(img: np.ndarray) -> str:
    a = np.ascontiguousarray(img)
    return hashlib.sha256(f"{a.shape}{a.dtype}".encode() + a.tobytes()).hexdigest()


def _noise_model():
    import sys
    p = str(Path(__file__).resolve().parents[1] / "D47_g5_perception")
    if p not in sys.path:
        sys.path.insert(0, p)
    import sensor_noise
    return sensor_noise


def setting_of(sensor: dict | None) -> dict | None:
    """The whole setting of a sensor without its noise keys: level, white balance, corners, offset. Values that are not named are those of the level."""
    if sensor is None:
        return None
    cfg = _noise_model().LEVELS[sensor["level"]]
    s = {k: sensor.get(k, getattr(cfg, k)) for k in SENSOR_SETTING}
    return {"level": sensor["level"], "wb_error": [float(x) for x in s["wb_error"]], "corner_darkening": float(s["corner_darkening"]), "dark_offset_dn": float(s["dark_offset_dn"])}


def noise_keys(trial: dict, k: int, view: int, camera: str, kind: str, shot: int = 0) -> dict:
    """{frame_key, pattern_key} of one frame: the streams of plan section 3.5, ``[52, seed, 5, camera, view, kind]`` and ``[52, seed, 6, camera]``. A tour has many
    checks and may meter several times, so the frame stream goes on with the check ``k`` and the ``shot`` (0, 1, ... of the same check, view, camera and kind); PROPOSAL.
    Made-up trials have no seed: [0, number made from the trial's name] stands for [52, seed]."""
    base = [52, trial["seed"]] if trial["seed"] is not None else [0, zlib.crc32(trial["tid"].encode())]
    cam = CAMERAS.index(camera)
    return {"frame_key": [*base, 5, cam, view, KINDS.index(kind), k, shot], "pattern_key": [*base, 6, cam]}


def deliver(clean: np.ndarray, sensor: dict | None) -> np.ndarray:
    """The picture that the camera hands over: the clean frame, or the frame after the sensor model (D47 ``sensor_noise``)."""
    if sensor is None:
        return clean
    from dataclasses import replace
    SN, s = _noise_model(), setting_of(sensor)
    cfg = replace(SN.LEVELS[s["level"]], wb_error=tuple(s["wb_error"]), corner_darkening=s["corner_darkening"], dark_offset_dn=s["dark_offset_dn"])
    return SN.apply(clean, cfg, np.random.default_rng(sensor["frame_key"]),
                    SN.pattern_maps(cfg, clean.shape, np.random.default_rng(sensor["pattern_key"])))


class FrameStore:
    """Writer. ``new_check`` starts the next check point; ``frame`` returns the delivered picture and its hash. ``registered``: the sensor setting that the trial
    list names for this tour (or None); a frame with another one is refused at once."""

    def __init__(self, path: Path, registered=NOT_CHECKED):
        self.path = Path(path)
        self.registered = registered if registered is NOT_CHECKED else setting_of(registered)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._f = open(self.path, "xb")
        self._h, self.k, self.n = hashlib.sha256(), -1, 0

    def _write(self, line: dict, payload: bytes = b"") -> None:
        raw = (json.dumps({**line, "bytes": len(payload), "prev": self._h.hexdigest()}, sort_keys=True) + "\n").encode() + payload
        self._f.write(raw)
        self._f.flush()
        self._h.update(raw)
        self.n += 1

    def new_check(self, sim_time: float, data: dict, truth: dict | None = None) -> int:
        self.k += 1
        self._write({"entry": "scene", "k": self.k, "sim_time": sim_time, "data": data, "truth": truth})
        return self.k

    def frame(self, view: int, camera: str, kind: str, sim_time: float, clean: np.ndarray, *, exposure: float = 1.0, pixel_format: str = "RGB8",
              sensor: dict | None = None) -> tuple[np.ndarray, str]:
        if self.k < 0 or camera not in CAMERAS or kind not in KINDS or view not in (1, 2):
            raise ValueError("a frame needs a check point, a known camera, view 1 or 2, and its kind")
        if sensor is not None and not SENSOR_KEYS <= set(sensor) <= SENSOR_KEYS | set(SENSOR_SETTING):
            raise ValueError("sensor: level, frame_key, pattern_key; wb_error, corner_darkening, dark_offset_dn where they differ from the level")
        if self.registered is not NOT_CHECKED and setting_of(sensor) != self.registered:
            raise ValueError("the sensor setting is not the one registered for this tour")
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

    def new_check(self, sim_time, data, truth=None):
        self.k += 1
        return self.k

    def frame(self, view, camera, kind, sim_time, clean, *, exposure=1.0, pixel_format="RGB8", sensor=None):
        seen = deliver(clean, sensor)
        return seen, image_sha256(seen)

    def no_frame(self, *a):
        pass
