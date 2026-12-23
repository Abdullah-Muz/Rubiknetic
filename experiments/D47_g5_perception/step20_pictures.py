"""D47 step 20 (DEVELOPMENT; UNSCORED): pictures of R1 / R2 for the S1 fit. Reads only out/step18_<R>_p<P>_images.npz and _inputs.json, one
picture at a time, adds the sensor noise and keeps every picture packed, so that 80 poses (320 pictures) stay under the memory limit.
The values are those of ``NativeCrop`` on the full picture; nothing is cut or changed. numpy only."""
from __future__ import annotations

import json
import zipfile
import zlib
from pathlib import Path

import numpy as np

import sensor_noise as SN
import step19_native as NA

OUT = Path(__file__).resolve().parent / "out"
N_POSES = 40


class PackedPicture(NA.NativeCrop):
    """``NativeCrop`` of a full picture that is unpacked when it is read. Only the last one read stays unpacked."""
    _last: tuple = (None, None)

    def __init__(self, im: np.ndarray):
        self.shape, self.dtype, self.x0, self.y0 = im.shape, im.dtype, 0, 0
        self._z = zlib.compress(np.ascontiguousarray(im).tobytes(), 1)

    @property
    def im(self) -> np.ndarray:
        if PackedPicture._last[0] is not self:
            PackedPicture._last = (self, np.frombuffer(zlib.decompress(self._z), self.dtype).reshape(self.shape))
        return PackedPicture._last[1]


def stream(path: Path):
    """The pictures of an npz file one after the other."""
    with zipfile.ZipFile(path) as z, z.open("rgb.npy") as f:
        major, _ = np.lib.format.read_magic(f)
        shape, fortran, dtype = (np.lib.format.read_array_header_1_0 if major == 1 else np.lib.format.read_array_header_2_0)(f)
        if fortran or dtype != np.uint8 or len(shape) != 4:
            raise ValueError("unexpected picture array")
        n = int(np.prod(shape[1:]))
        for _ in range(shape[0]):
            b = f.read(n)
            if len(b) != n:
                raise ValueError("picture file ends early")
            yield np.frombuffer(b, np.uint8).reshape(shape[1:])


def load(run: str, parts: list[int], level: str, exposure: float, out: Path = OUT) -> dict:
    """{"images", "grippers", "R_gt0", "t_gt0", "size"} for ``step18_rig_fit.calibrate``; the parts one after the other."""
    images, grippers, nominal, size = [], [], None, None
    for part in parts:
        stem = f"step18_{run}_p{part}"
        d = json.loads((out / f"{stem}_inputs.json").read_text(encoding="utf-8"))
        if d["run"] != run or d["part"] != part or [s["pose"] for s in d["states"]] != list(range(N_POSES)):
            raise SystemExit(f"{stem}: not the {N_POSES} poses of this part")
        if any(x != [exposure] for s in d["states"] for x in s["exposure"].values()):
            raise SystemExit(f"the settings belong to one frame at exposure {exposure}")
        n = d["nominal_cube_in_gripper"]
        n = np.array(n["R"]), np.array(n["t"])
        if nominal is not None and not (np.allclose(nominal[0], n[0], atol=1e-9) and np.allclose(nominal[1], n[1], atol=1e-9)):
            raise SystemExit("the parts do not have the same grasp")
        nominal = n
        pic, count = stream(out / f"{stem}_images.npz"), 0
        cfg = None if level == "none" else SN.LEVELS[level]
        maps = None
        for s in d["states"]:
            row = []
            for i, r in enumerate(s["rows"].values()):
                (k,) = r.values()
                if k != count:
                    raise SystemExit("pictures are not in the order of the inputs file")
                im, count = next(pic), count + 1
                if cfg is not None:
                    if maps is None:
                        maps = [SN.pattern_maps(cfg, im.shape, np.random.default_rng([47, 18, 31, int(run[1]), 0 if run == "R1" else part, c]))
                                for c in range(len(s["rows"]))]
                    im = SN.apply(im, cfg, np.random.default_rng([47, 18, 30, int(run[1]), part, s["pose"], i]), maps[i])
                size = (im.shape[1], im.shape[0])
                row.append(PackedPicture(im))
            images.append(row)
            grippers.append((np.array(s["gripper_pose"]["R"]), np.array(s["gripper_pose"]["t"])))
        if next(pic, None) is not None:
            raise SystemExit("more pictures than the inputs file names")
    return {"images": images, "grippers": grippers, "R_gt0": nominal[0], "t_gt0": nominal[1], "size": size}
