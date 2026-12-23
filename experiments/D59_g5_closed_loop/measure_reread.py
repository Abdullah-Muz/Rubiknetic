"""D59 revision 3: size of saved frames and time to read them again, on SAVED step-2 images of D47 as stand-ins (no render; 2026-12-23).

  D59_STAND_IN_IMAGES=<folder with images.npz> PYTHONPATH=src python -B experiments/D59_g5_closed_loop/measure_reread.py

Writes results/reread_measure.json. The images show a cube between two robot arms at 640 x 480; frames of a tour are of the same kind, but no
frame of a tour was available.
"""
from __future__ import annotations

import json
import os
import resource
import sys
import time
import zlib
from pathlib import Path

sys.modules["mujoco"] = None
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reading_log as RL  # noqa: E402
from frame_store import deliver, image_sha256  # noqa: E402
from frozen_reader import FrozenReader, Picture  # noqa: E402

D47 = HERE.parent / "D47_g5_perception"


def stand_ins(which) -> list[dict]:
    """[{"images": {camera: clean frame}, "scene": reader inputs}] from the saved step-2 probe images."""
    folder = Path(os.environ["D59_STAND_IN_IMAGES"])
    z = np.load(folder / "images.npz")
    names = [str(x) for x in z["cameras"]]
    rgb = z["rgb"]
    states = json.loads((D47 / "out/inputs.json").read_text())["states"]
    return [{"images": {c: rgb[i, names.index(c)].copy() for c in RL.CAMERAS},
             "scene": {"cube_pose_from_joints": states[i]["assumed_cube_pose"], "gripper_pose_from_joints": states[i]["assumed_cube_pose"],
                       "joint_state": None}} for i in which]


def noise(k: int, c: int, draw: int = 0) -> dict:
    return {"level": "nominal", "frame_key": [34722, k, c, draw], "pattern_key": [34722, 999, c]}


def main() -> None:
    reader = FrozenReader(D47 / "calibration.json")
    t = {"noise": [], "read": [], "evidence_after_a_turn": [], "slip": []}
    size = {"clean_zlib": [], "delivered_zlib": [], "raw": 640 * 480 * 3}
    for k, s in enumerate(stand_ins(range(4))):
        pics = {}
        for n, (c, im) in enumerate(s["images"].items()):
            t0 = time.perf_counter()
            seen = deliver(im, noise(k, n))
            t["noise"].append(time.perf_counter() - t0)
            size["clean_zlib"].append(len(zlib.compress(im.tobytes(), 6)))
            size["delivered_zlib"].append(len(zlib.compress(seen.tobytes(), 6)))
            pics[c] = Picture(seen, image_sha256(seen), 1.0, "BayerRG8")
        t0 = time.perf_counter()
        r = reader.read(pics, s["scene"])
        t["read"].append(time.perf_counter() - t0)
        solved = "".join(f * 9 for f in "URFDLB")
        t0 = time.perf_counter()
        reader.evidence("post_turn", solved, solved, "U", r, None)
        t["evidence_after_a_turn"].append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        reader.slip(r, r)
        t["slip"].append((time.perf_counter() - t0) / 2)
    out = {"note": "stand-ins: 4 saved step-2 scenes, 4 cameras; loaded machine, one thread, nice 10",
           "median_s": {k: round(float(np.median(v)), 3) for k, v in t.items()}, "largest_s": {k: round(max(v), 3) for k, v in t.items()},
           "bytes_per_frame": {k: (v if isinstance(v, int) else [int(np.median(v)), max(v)]) for k, v in size.items()},
           "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)}
    (HERE / "results/reread_measure.json").write_text(json.dumps(out, indent=1) + "\n", newline="\n")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
