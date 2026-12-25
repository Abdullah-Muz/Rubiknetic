"""D47 step 20 (DEVELOPMENT; UNSCORED): pictures of R1 / R2 for the S1 fit. Reads only out/step18_<R>_p<P>_images.npz and _inputs.json, one
picture at a time, adds the sensor noise and keeps every picture packed, so that 80 poses (320 pictures) stay under the memory limit.
The values are those of ``NativeCrop`` on the full picture; nothing is cut or changed. numpy only."""
from __future__ import annotations

import hashlib
import json
import zipfile
import zlib
from pathlib import Path

import numpy as np

import sensor_noise as SN
import step19_native as NA

OUT = Path(__file__).resolve().parent / "out"
N_POSES = 40
SIZE = (480, 640, 3)
MIN_MEAN, MIN_SD = 10.0, 5.0     # a picture below this is black or empty (of 255)


class Facts:
    """What the pictures are, without labels: checksum of all of them, and what is wrong with them (STEP20 section 9.3)."""

    def __init__(self):
        self.all, self.one, self.problems, self.n = hashlib.sha256(), {}, [], 0

    def add(self, im: np.ndarray) -> None:
        b = np.ascontiguousarray(im).tobytes()
        self.all.update(b)
        h = hashlib.sha256(b).hexdigest()
        if h in self.one:
            self.problems.append(f"picture {self.n} is the same as picture {self.one[h]}")
        self.one.setdefault(h, self.n)
        if im.shape != SIZE:
            self.problems.append(f"picture {self.n} has the size {im.shape}")
        if im.mean() < MIN_MEAN or im.std() < MIN_SD:
            self.problems.append(f"picture {self.n} is black or empty (mean {im.mean():.1f}, s.d. {im.std():.1f})")
        self.n += 1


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


def load(run: str, parts: list[int], level: str, exposure: float, out: Path = OUT, n_poses: int = N_POSES) -> dict:
    """{"images", "grippers", "R_gt0", "t_gt0", "size"} for ``step18_rig_fit.calibrate``; the parts one after the other. "facts": per part the
    checksum of the unchanged pictures and their problems."""
    images, grippers, nominal, size, facts = [], [], None, None, {}
    key = {"T": 9, "R1b": 11, "R5M": 12}.get(run) or int(run[1])                               # random stream of the sensor noise
    for part in parts:
        stem = f"step18_{run}_p{part}"
        d = json.loads((out / f"{stem}_inputs.json").read_text(encoding="utf-8"))
        if d["run"] != run or d["part"] != part or [s["pose"] for s in d["states"]] != list(range(n_poses)):
            raise SystemExit(f"{stem}: not the {n_poses} poses of this part")
        if any(x != [exposure] for s in d["states"] for x in s["exposure"].values()):
            raise SystemExit(f"the settings belong to one frame at exposure {exposure}")
        n = d["nominal_cube_in_gripper"]
        n = np.array(n["R"]), np.array(n["t"])
        if nominal is not None and not (np.allclose(nominal[0], n[0], atol=1e-9) and np.allclose(nominal[1], n[1], atol=1e-9)):
            raise SystemExit("the parts do not have the same grasp")
        nominal = n
        pic, count = stream(out / f"{stem}_images.npz"), 0
        cfg = None if level == "none" else SN.LEVELS[level]
        maps, fact = None, Facts()
        for s in d["states"]:
            row = []
            for i, r in enumerate(s["rows"].values()):
                (k,) = r.values()
                if k != count:
                    raise SystemExit("pictures are not in the order of the inputs file")
                im, count = next(pic), count + 1
                fact.add(im)
                if cfg is not None:
                    if maps is None:
                        maps = [SN.pattern_maps(cfg, im.shape, np.random.default_rng([47, 18, 31, 5 if run == "R5M" else key, 0 if run in ("R1", "R1b", "R5", "R5M") else part, c]))
                                for c in range(len(s["rows"]))]
                    im = SN.apply(im, cfg, np.random.default_rng([47, 18, 30, key, part, s["pose"], i]), maps[i])
                size = (im.shape[1], im.shape[0])
                row.append(PackedPicture(im))
            images.append(row)
            grippers.append((np.array(s["gripper_pose"]["R"]), np.array(s["gripper_pose"]["t"])))
        if next(pic, None) is not None:
            raise SystemExit("more pictures than the inputs file names")
        facts[str(part)] = {"pictures": fact.n, "sha256": fact.all.hexdigest(), "problems": fact.problems}
    return {"facts": facts, "images": images, "grippers": grippers, "R_gt0": nominal[0], "t_gt0": nominal[1], "size": size}
