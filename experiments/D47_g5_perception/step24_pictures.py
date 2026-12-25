"""D47 step 24 (DEVELOPMENT; UNSCORED): pictures of one rig for the fit. As step20_pictures.load, but with random streams given from outside, so that every rig has sensors of its own. Reads only images and inputs."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import sensor_noise as SN
import step20_pictures as PI


def load(folder: Path, run: str, part: int, stem: str, n_poses: int, noise: tuple, pattern: tuple, exposure: float) -> dict:
    """{"images", "grippers", "R_gt0", "t_gt0", "size", "sha256", "problems", "raw"} of one part at the nominal sensor. "raw": checksum of every picture before the noise."""
    d = json.loads((folder / f"{stem}_inputs.json").read_text(encoding="utf-8"))
    if d["run"] != run or d["part"] != part or [s["pose"] for s in d["states"]] != list(range(n_poses)):
        raise SystemExit(f"{stem}: not the {n_poses} poses of this part")
    if any(x != [exposure] for s in d["states"] for x in s["exposure"].values()):
        raise SystemExit(f"the settings belong to one frame at exposure {exposure}")
    cfg, maps, fact, images, grippers, count, size = SN.LEVELS["nominal"], None, PI.Facts(), [], [], 0, None
    pic, raw = PI.stream(folder / f"{stem}_images.npz"), []
    for s in d["states"]:
        row = []
        for i, r in enumerate(s["rows"].values()):
            (k,) = r.values()
            if k != count:
                raise SystemExit("pictures are not in the order of the inputs file")
            im, count = next(pic), count + 1
            fact.add(im)
            raw.append(PI.hashlib.sha256(np.ascontiguousarray(im).tobytes()).hexdigest())
            if maps is None:
                maps = [SN.pattern_maps(cfg, im.shape, np.random.default_rng([*pattern, c])) for c in range(len(s["rows"]))]
            size = (im.shape[1], im.shape[0])
            row.append(PI.PackedPicture(SN.apply(im, cfg, np.random.default_rng([*noise, s["pose"], i]), maps[i])))
        images.append(row)
        grippers.append((np.array(s["gripper_pose"]["R"]), np.array(s["gripper_pose"]["t"])))
    if next(pic, None) is not None:
        raise SystemExit("more pictures than the inputs file names")
    g = d["nominal_cube_in_gripper"]
    return {"images": images, "grippers": grippers, "R_gt0": np.array(g["R"]), "t_gt0": np.array(g["t"]), "size": size, "sha256": fact.all.hexdigest(), "problems": fact.problems, "raw": raw}
