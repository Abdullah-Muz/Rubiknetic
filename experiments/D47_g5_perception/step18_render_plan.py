"""D47 step 18, changed in step 19 (DEVELOPMENT; UNSCORED): the lists of states, seeds, cameras and renders for R1-R4
(STEP17_PROTOCOL.md section 7, STEP18_PROTOCOL.md section 4, STEP19_PROTOCOL.md sections 1 and 3) and the check whether rendering is
allowed now. numpy only; this module never imports MuJoCo. ``render_step18.py`` renders from exactly these lists.

Random stream of every draw: ``default_rng([47, seed, 18, R, ...])``. Seeds: the G5 development block 34722-34739 only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np

SEEDS = tuple(range(34722, 34740))              # registered, never rendered before; the only seeds this module may use
CAMS = ("cam0", "cam1", "cam2", "cam3")
MAX_PER_PROCESS = 160
LIMITS = {"T": 4, "R1": 320, "R2": 480, "R3": 288, "R4": 640, "R1b": 640, "R5": 352, "T5": 4, "R5M": 32}
TOTAL_LIMIT = 1732                              # 1568 + set B of R1 + one trial state (STEP20)
S_PER_RENDER = (0.94, 1.21)                     # measured in earlier steps
S1_EXPOSURE = 0.4                               # one fixed exposure (STEP19): metering would need the calibration that S1 makes
N_POSES, MOVE_M, TILT_DEG, CANDIDATES = 40, 0.12, 35.0, 30
RIG_MOVE_DEG, RIG_MOVE_REL = 1.5, 0.015         # below the 2-5 deg and 2-5 % reserved for S8a
R1_SEEDS = (34722, 34726)                       # set A; set B, rendered only if A is refused (STEP20_R1_PROTOCOL.md)
TRIAL_SEED = 34727                              # one state outside both sets, never fitted, never scored (STEP20 section 9.2)
PARTS = {"T": 1, "R1": 2, "R2": 3, "R3": 2, "R4": 4, "R1b": 4, "R5": 3, "T5": 1, "R5M": 1}
R5_POSES = Path(__file__).with_name("results_step23_poses.json")     # STEP23: 80 poses and the first 8 again; T5 is the trial state once more; not part of TOTAL_LIMIT
MOVED = (3, 1.2)                                # R5M: camera 3 stands 1.2 mm to its own right, on purpose, for the first poses shown once more
R1B_POSES = Path(__file__).with_name("results_step21_poses.json")   # STEP21: 160 chosen draws of the R1 stream; not part of TOTAL_LIMIT, it needs its own yes
ARM_B = ("B_grasp_open", "B_away", "B_mid")     # the three development postures
MAIN_REPO = Path("/mnt/c/dev/Rubiknetic")       # its branch main holds the decision log
MEM_MIN_GB = 6.0
# arm A's grasps before and after a carry, as (n, y): gripper axis = -n, pad normal = y (COAX grasps of the compiled plans)
GRASPS = {"n-y:y+z": ((0, -1, 0), (0, 0, 1)), "n-x:y+y": ((-1, 0, 0), (0, 1, 0)), "n+z:y-y": ((0, 0, 1), (0, -1, 0))}
CARRY = {120: ("n-y:y+z", "n-x:y+y"), 180: ("n-y:y+z", "n+z:y-y")}


def rng_for(seed: int, r: str, *key: int):
    if seed not in SEEDS:
        raise ValueError(f"seed {seed} is outside the development block")
    return np.random.default_rng([47, seed, 18, int(r[1]), *key])


def rotation(rng, deg: float) -> np.ndarray:
    ax = rng.normal(size=3)
    ax /= np.linalg.norm(ax)
    a = np.radians(deg)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def lattice_rotations() -> list[np.ndarray]:
    out = []
    for i in range(3):
        for j in range(3):
            for a in (1, -1):
                for b in (1, -1):
                    if i != j:
                        x, y = np.zeros(3), np.zeros(3)
                        x[i], y[j] = a, b
                        out.append(np.stack([x, y, np.cross(x, y)], 1))
    return out


# ------------------------------------------------------------------------------------------------- draws
def arm_target(seed: int, r: str, k: int, attempt: int) -> tuple[np.ndarray, np.ndarray]:
    """Commanded move of the cube centre (m) and tilt about it. ``attempt``: next draw if arm A cannot reach the pose."""
    g = rng_for(seed, r, 1, k, attempt)
    return g.uniform(-MOVE_M, MOVE_M, 3), rotation(g, float(g.uniform(0.3, 1.0) * TILT_DEG))


def grip_offset(seed: int, r: str, *key: int) -> tuple[np.ndarray, np.ndarray]:
    """LABEL SIDE: unknown offset of the cube in the grip, +-1.5 mm per axis and 0.5-2 deg."""
    g = rng_for(seed, r, 2, *key)
    return g.uniform(-1.5e-3, 1.5e-3, 3), rotation(g, float(g.uniform(0.5, 2.0)))


def rig_move(seed: int) -> np.ndarray:
    """LABEL SIDE (R2): (4, 3) azimuth deg, elevation deg, relative distance of every camera."""
    return rng_for(seed, "R2", 3).uniform(-1, 1, (4, 3)) * [RIG_MOVE_DEG, RIG_MOVE_DEG, RIG_MOVE_REL]


def slip(seed: int, k: int, kind: str) -> tuple[np.ndarray, np.ndarray]:
    """LABEL SIDE (R4): movement of the cube in the grip between the two check points."""
    g = rng_for(seed, "R4", 4, k)
    v = g.normal(size=3)
    v /= np.linalg.norm(v)
    mm, deg = {"none": (0.0, 0.0), "allowed": (g.uniform(0, 1), g.uniform(0, 2)), "harmful_move": (g.uniform(2, 4), g.uniform(0, 2)),
               "harmful_turn": (g.uniform(0, 1), g.uniform(4, 8))}[kind]
    return v * mm * 1e-3, rotation(g, float(deg))


def grasp_pose(name: str, centre, hold: float) -> tuple[np.ndarray, np.ndarray]:
    """Gripper pose of a grasp of ``GRASPS`` with the cube centre ``hold`` metres along the gripper axis."""
    n, y = (np.array(v, float) for v in GRASPS[name])
    return np.stack([np.cross(y, -n), y, -n], 1), np.asarray(centre, float) + hold * n


# ------------------------------------------------------------------------------------------------- lists
def plan(r: str) -> list[dict]:
    """One entry per image set of four cameras. ``frames`` are upper bounds for R3 and R4: the exposed frame is
    left out when the metering frame is not over-exposed."""
    out = []
    if r in ("T", "T5", "R1", "R2"):
        for g, seed in enumerate({"T": (TRIAL_SEED,), "T5": (TRIAL_SEED,), "R1": R1_SEEDS, "R2": SEEDS[1:4]}[r]):
            for k in range(1 if r in ("T", "T5") else N_POSES):
                out.append({"id": f"{r}/{g}/{k}", "part": g, "seed": seed, "rig": g, "pose": k, "state": "solved", "arm_B": "B_away",
                            "frames": [(c, f"e{S1_EXPOSURE}") for c in CAMS]})
    elif r == "R1b":                                                     # one set of 160 poses, one grasp; "draw" and "q" as chosen by step21_poses.py
        for i, x in enumerate(json.loads(R1B_POSES.read_text(encoding="utf-8"))["poses"]):
            out.append({"id": f"R1b/{i // N_POSES}/{i % N_POSES}", "part": i // N_POSES, "seed": x["seed"], "pose": i % N_POSES, "draw": x["k"], "q": x["q"], "state": "solved", "arm_B": "B_away",
                        "frames": [(c, f"e{S1_EXPOSURE}") for c in CAMS]})
    elif r in ("R5", "R5M"):                                                      # one set, one grasp; part 2 shows the first poses of part 0 again
        x = json.loads(R5_POSES.read_text(encoding="utf-8"))
        for i, y in enumerate([*(x["poses"] if r == "R5" else []), *x["poses"][:x["again"]]]):
            out.append({"id": f"{r}/{i // N_POSES}/{i % N_POSES}", "part": i // N_POSES, "seed": x["seed"], "pose": i % N_POSES, "draw": y["k"], "q": y["q"], "state": "solved", "arm_B": "B_away",
                        "frames": [(c, f"e{S1_EXPOSURE}") for c in CAMS]})
    elif r == "R3":
        for i, seed in enumerate(SEEDS):
            o = rng_for(seed, r, 0).choice(24, 2, replace=False)
            for v in (0, 1):
                out.append({"id": f"R3/{i}/{v}", "part": i // 9, "seed": seed, "view": v, "state": f"scramble25({seed})",
                            "orientation": int(o[v]), "arm_B": ARM_B[i % 3],
                            "frames": [(c, f) for f in ("meter", "exposed") for c in CAMS]})
    elif r == "R4":
        kinds = ["allowed", "harmful_move", "allowed", "harmful_turn"] * 4 + [
            "none", "allowed", "harmful_move", "none", "allowed", "harmful_turn", "none", "allowed", "harmful_turn", "none", "allowed",
            "harmful_move"] * 2
        for i, kind in enumerate(kinds):
            seed, k = SEEDS[i % len(SEEDS)], i // len(SEEDS)
            carry = 0 if i < 16 else (120 if (i - 16) // 3 % 2 == 0 else 180)
            for c in (0, 1):
                out.append({"id": f"R4/{i}/{c}", "part": i // 10, "seed": seed, "pair": i, "k": k, "check": c, "kind": kind, "carry_deg": carry,
                            "grasp": CARRY[carry][c] if carry else "n-x:y+y", "state": f"scramble25({seed})",
                            "orientation": int(rng_for(seed, r, 0, k).integers(24)), "arm_B": "B_away",
                            "frames": [(x, f) for f in ("meter", "exposed") for x in CAMS]})
    else:
        raise ValueError(r)
    return out


def check(plans: dict[str, list[dict]]) -> dict:
    """Counts against the protocol; raises on any violation."""
    n = {r: sum(len(x["frames"]) for x in p) for r, p in plans.items()}
    for r, p in plans.items():
        if n[r] > LIMITS[r]:
            raise ValueError(f"{r}: {n[r]} renders, limit {LIMITS[r]}")
        if {x["part"] for x in p} != set(range(PARTS[r])):
            raise ValueError(f"{r}: parts")
        for q in range(PARTS[r]):
            if sum(len(x["frames"]) for x in p if x["part"] == q) > MAX_PER_PROCESS:
                raise ValueError(f"{r} part {q}: more than {MAX_PER_PROCESS} renders in one process")
        if {x["seed"] for x in p} - set(SEEDS):
            raise ValueError(f"{r}: seed outside the development block")
        if {c for x in p for c, _ in x["frames"]} - set(CAMS):
            raise ValueError(f"{r}: unknown camera")
    if sum(n.values()) > TOTAL_LIMIT:
        raise ValueError("total")
    return n


# ------------------------------------------------------------------------------------------------- log
class RenderLog:
    """One line per start, picture and stop of a part. A repeated start must give the same pictures as the earlier ones."""

    def __init__(self, path: Path):
        self.path, self.seen, self.n = path, {}, 0
        starts = 0
        for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
            x = json.loads(line)
            starts += "start" in x
            if "picture" in x:
                self.seen[x["picture"]] = x["sha256"]
        self.write(start=starts + 1)

    def write(self, **x) -> None:
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(x) + "\n")

    def picture(self, im: np.ndarray) -> None:
        h = hashlib.sha256(np.ascontiguousarray(im).tobytes()).hexdigest()
        if self.seen.get(self.n, h) != h:
            raise SystemExit(f"picture {self.n} differs from the one of an earlier start of this part")
        if self.n not in self.seen:
            self.write(picture=self.n, sha256=h)
        self.n += 1


# ------------------------------------------------------------------------------------------------- guard
def pr3_closing_row(log: str) -> str | None:
    """Number of the decision-log row that closes PR3, or None. It must say in its title that the PR3 result is recorded (form of P-207),
    in its text that the run state is COMPLETE or that the pilot is closed, and carry a user approval as status."""
    for line in log.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if len(cells) < 3 or not re.fullmatch(r"P-\d+", cells[0]):
            continue
        title = re.match(r"\*\*(.+?)\*\*", cells[1])
        text = " ".join(cells[1:-1])
        if (title and re.match(r".*\bPR3\b.*result recorded", title[1]) and re.match(r"\**APPROVED \(USER", cells[-1])
                and re.search(r"\brun state COMPLETE\b|\bpilot (is )?closed\b", text)):
            return cells[0]
    return None


def main_decision_log(repo: Path) -> str:
    """The decision log as committed on the branch main; empty if it cannot be read."""
    r = subprocess.run(["git", "-C", str(repo), "show", "main:docs/DECISION_LOG.md"], capture_output=True, text=True, encoding="utf-8")
    return r.stdout if r.returncode == 0 else ""


def _ancestors(proc: Path, pid: int) -> set[int]:
    out = set()
    while pid > 0 and pid not in out:
        out.add(pid)
        try:
            pid = int((proc / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            break
    return out


def live_runners(proc: Path = Path("/proc"), me: int | None = None) -> list[str]:
    """Processes of this project that run Python (with or without MuJoCo) or a launcher script, except this one and its parents. One that
    cannot be inspected counts as alive. A pilot between two tours still has its launcher or its main process."""
    mine, out = _ancestors(proc, me or os.getpid()), []
    for d in proc.iterdir():
        if not d.name.isdigit() or int(d.name) in mine:
            continue
        try:
            argv = (d / "cmdline").read_bytes().decode(errors="replace").split("\0")
        except FileNotFoundError:
            continue                                                     # gone
        except OSError:
            out.append(f"{d.name}: cannot be inspected")
            continue
        cmd, name = " ".join(argv).strip(), argv[0].rsplit("/", 1)[-1]
        python = name.startswith("python") or any(a.rsplit("/", 1)[-1].startswith("python") for a in argv[1:3])
        shell = name in ("bash", "sh", "dash", "nohup", "setsid", "timeout", "nice")
        launcher = shell and (any(a.endswith(".sh") for a in argv[1:]) or ("-c" in argv and re.search(r"run\.py|run_pilot|pilot_r", cmd)))
        if not cmd or not (python or launcher):
            continue
        try:
            where = os.readlink(d / "cwd")
        except FileNotFoundError:
            where = ""
        except OSError:
            where = "" if any(a.startswith("/") for a in argv[1:]) else "rubiknetic?"     # hidden and no path to judge by
        if "rubiknetic" in (cmd + " " + where).lower():
            out.append(f"{d.name}: {cmd[:120]}")
    return out


def available_gb(meminfo: Path = Path("/proc/meminfo")) -> float:
    for line in meminfo.read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024 ** 2
    return 0.0


def refusals(repo: Path = MAIN_REPO, proc: Path = Path("/proc"), meminfo: Path = Path("/proc/meminfo"), log: str | None = None) -> list[str]:
    """Reasons not to render now; empty = allowed. Nothing in a pilot folder is looked at; its end marker proves nothing (it was once
    written by a start that crashed)."""
    out = []
    if not pr3_closing_row(main_decision_log(repo) if log is None else log):
        out.append("PR3 is not closed: no approved row in the decision log on main records its result")
    out += ["a runner of this project is alive: " + j for j in live_runners(proc)]
    if available_gb(meminfo) < MEM_MIN_GB:
        out.append(f"less than {MEM_MIN_GB} GB available")
    return out
