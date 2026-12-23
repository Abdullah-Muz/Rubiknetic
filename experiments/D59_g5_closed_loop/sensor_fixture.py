"""D59 W-9: SHA-256 of the sensor model's outputs, made with a given copy of ``sensor_noise.py`` (made-up images; no render).

  python -B sensor_fixture.py FOLDER_WITH_sensor_noise.py OUT.json

``results/sensor_model_71ecb71f.json`` was made with the file of commit 71ecb71f, before the new fields were added. The test makes the same
table with the current file and compares.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np


def image() -> np.ndarray:
    """A made-up picture: ramps, a clipped patch and a dark patch."""
    y, x = np.mgrid[0:96, 0:128]
    im = np.stack([x * 2, y * 2 + 20, 255 - x], -1).clip(0, 255).astype(np.uint8)
    im[10:30, 10:40] = 255
    im[60:80, 90:120] = 3
    return im


def table(sn) -> dict:
    out = {}
    im = image()
    for name, cfg in sn.LEVELS.items():
        pat = sn.pattern_maps(cfg, im.shape, np.random.default_rng(34722))
        for scale in (1.0, 0.37):
            for p, pattern in (("pattern", pat), ("no_pattern", None)):
                rng = np.random.default_rng(34723)
                y = sn.apply(im, cfg, rng, pattern, scale)
                h = hashlib.sha256(y.tobytes() + str((y.shape, y.dtype)).encode()).hexdigest()
                out[f"{name}/{scale}/{p}"] = [h, int(rng.integers(1 << 62))]          # the second value: state of the random stream
    y = sn.apply(im.astype(float), None, np.random.default_rng(34724), None, 0.5)
    out["noiseless"] = [hashlib.sha256(y.tobytes()).hexdigest(), 0]
    return out


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    import sensor_noise
    Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True)
    Path(sys.argv[2]).write_text(json.dumps(table(sensor_noise), indent=1, sort_keys=True) + "\n", newline="\n")
