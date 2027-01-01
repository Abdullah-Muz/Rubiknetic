"""D47 step 24 (DEVELOPMENT; UNSCORED): which camera setups ("rigs") are calibrated one after the other, and with which files. Trial R6: three rigs whose cameras are moved a little
(STEP24_R6_PROTOCOL.md). A later test can bring a Trial of its own; nothing else here knows how many rigs there are. Never imports MuJoCo, and
step18_render_plan only where pictures are planned: the verdict program loads this file, and its guard refuses every file with "render_" in its name.

Files of one rig lie in <folder>/rig<n>/. The pictures come from the render code that R5 used, called with its run name "R2" (moved cameras), hence the file names step18_R2_p<part>_*."""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN, PARTS, AGAIN = "R2", (40, 40, 8), 8                                 # the third part shows the first 8 poses again
SAVED = ("images.npz", "robot_labels.npz", "labels.json", "inputs.json", "render_log.txt")
VERDICT, SCORE = "verdict_d5.json", "score.json"


@dataclass(frozen=True)
class Trial:
    name: str
    seeds: tuple                                                         # one per rig: poses, grasp and movement of the cameras
    poses: Path                                                          # the lists, made and checked beforehand
    folder: Path
    summary: Path
    max_hours: float                                                     # working time in all, lost time included
    max_starts: int = 6

    def rig(self, n: int) -> Path:
        return self.folder / f"rig{n}"

    def noise(self, n: int, part: int) -> tuple:
        """Random stream of the sensor noise of one part; every rig and part has its own."""
        return (47, 24, 30, self.seeds[n], part)

    def pattern(self, n: int) -> tuple:
        """Random stream of the fixed pattern of the four sensors; the same in all parts of a rig."""
        return (47, 24, 31, self.seeds[n])


# development block, never used as pose seeds or for rendering (34722-34735 have been, or were set aside for something)
R6 = Trial("R6", (34736, 34737, 34738), HERE / "results_step24_r6_poses.json", HERE / "out" / "R6", HERE / "results_step24_r6.json", max_hours=2.0)
TRIALS = {"R6": R6}
# the render code draws up to +-1.5 degrees in azimuth and elevation and +-1.5 % in distance for run R2 (step18_render_plan.rig_move); S8a's 2 to 5 stay unseen
MOVE_LIMIT = (1.5, 1.5, 0.015)


def stem(part: int) -> str:
    return f"step18_{RUN}_p{part}"


def saved(part: int) -> list[str]:
    """Files of a finished part; inputs.json is written last by the render code."""
    return [f"{stem(part)}_{x}" for x in SAVED] + [f"{stem(part)}_manifest.json"]


def lists(trial: Trial) -> list[dict]:
    d = json.loads(trial.poses.read_text(encoding="utf-8"))
    if [r["seed"] for r in d["rigs"]] != list(trial.seeds) or any(len(r["poses"]) != sum(PARTS[:-1]) for r in d["rigs"]):
        raise SystemExit("the pose lists do not belong to this trial")
    return d["rigs"]


def items(trial: Trial, n: int, part: int) -> list[dict]:
    """What the render code needs for one part of one rig."""
    import step18_render_plan as P
    poses = lists(trial)[n]["poses"]
    start = sum(PARTS[:part])
    mine = poses[:PARTS[2]] if part == 2 else poses[start:start + PARTS[part]]
    return [{"id": f"{trial.name}/{n}/{part}/{i}", "part": part, "seed": trial.seeds[n], "rig": n, "pose": i, "draw": x["k"], "state": "solved", "arm_B": "B_away",
             "frames": [(c, f"e{P.S1_EXPOSURE}") for c in P.CAMS]} for i, x in enumerate(mine)]


def reach_file(trial: Trial, n: int) -> dict:
    """The list in the form in which the render code looks up joint angles: by seed and number of the draw."""
    poses = {x["k"]: {"q": x["q"], "attempt": 0} for x in lists(trial)[n]["poses"]}
    return {"poses": {f"{RUN}/{trial.seeds[n]}": [poses.get(k) for k in range(max(poses) + 1)]}, "carries": {}}


def patient(f, tries: int = 20, wait: float = 0.25):
    """``f()``; on a Windows disk another program (virus scan, search index) can hold a file for a moment, so a refusal is tried again for some seconds."""
    for i in range(tries):
        try:
            return f()
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(wait)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with patient(lambda: open(path, "rb")) as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()
