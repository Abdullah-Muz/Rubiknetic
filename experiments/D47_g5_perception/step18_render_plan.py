"""D47 step 18 (DEVELOPMENT; UNSCORED): the lists of states, seeds, cameras and renders for R1-R4 of STEP17_PROTOCOL.md section 7,
with the additions of STEP18_PROTOCOL.md section 4, and the check whether rendering is allowed now. numpy only; this module never
imports MuJoCo. ``render_step18.py`` renders from exactly these lists.

Random stream of every draw: ``default_rng([47, seed, 18, R, ...])``. Seeds: the G5 development block 34722-34739 only.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

SEEDS = tuple(range(34722, 34740))              # registered, never rendered before; the only seeds this module may use
CAMS = ("cam0", "cam1", "cam2", "cam3")
MAX_PER_PROCESS = 160
LIMITS = {"R1": 160, "R2": 480, "R3": 288, "R4": 640}
TOTAL_LIMIT = 1568
S_PER_RENDER = (0.94, 1.21)                     # measured in earlier steps
S1_EXPOSURES = (1.0, 0.6)                       # fixed: metering would need the calibration that S1 makes
N_POSES, MOVE_M, TILT_DEG, CANDIDATES = 20, 0.06, 25.0, 10
RIG_MOVE_DEG, RIG_MOVE_REL = 1.5, 0.015         # below the 2-5 deg and 2-5 % reserved for S8a
PARTS = {"R1": 1, "R2": 3, "R3": 2, "R4": 4}
ARM_B = ("B_grasp_open", "B_away", "B_mid")     # the three development postures
PR3_DONE = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/PILOT_DONE")
MEM_MIN_GB = 5.0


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
    mm, deg = {"allowed": (g.uniform(0, 1), g.uniform(0, 2)), "harmful_move": (g.uniform(2, 4), g.uniform(0, 2)),
               "harmful_turn": (g.uniform(0, 1), g.uniform(4, 8))}[kind]
    return v * mm * 1e-3, rotation(g, float(deg))


# ------------------------------------------------------------------------------------------------- lists
def plan(r: str) -> list[dict]:
    """One entry per image set of four cameras x two frames. ``frames`` are upper bounds for R3 and R4: the exposed frame is
    left out when the metering frame is not over-exposed."""
    out = []
    if r in ("R1", "R2"):
        for g, seed in enumerate(SEEDS[:1] if r == "R1" else SEEDS[1:4]):
            for k in range(N_POSES):
                out.append({"id": f"{r}/{g}/{k}", "part": g, "seed": seed, "rig": g, "pose": k, "state": "solved", "arm_B": "B_away",
                            "frames": [(c, f"e{e}") for e in S1_EXPOSURES for c in CAMS]})
    elif r == "R3":
        for i, seed in enumerate(SEEDS):
            o = rng_for(seed, r, 0).choice(24, 2, replace=False)
            for v in (0, 1):
                out.append({"id": f"R3/{i}/{v}", "part": i // 9, "seed": seed, "view": v, "state": f"scramble25({seed})",
                            "orientation": int(o[v]), "arm_B": ARM_B[i % 3],
                            "frames": [(c, f) for f in ("meter", "exposed") for c in CAMS]})
    elif r == "R4":
        for i in range(40):
            seed, k = SEEDS[i % len(SEEDS)], i // len(SEEDS)
            kind = "allowed" if i % 2 == 0 else ("harmful_move" if i % 8 in (1, 3) else "harmful_turn")
            for c in (0, 1):
                out.append({"id": f"R4/{i}/{c}", "part": i // 10, "seed": seed, "pair": i, "k": k, "check": c, "kind": kind,
                            "gripper_moves": i % 4 >= 2, "state": f"scramble25({seed})",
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


# ------------------------------------------------------------------------------------------------- guard
def other_mujoco_jobs(proc: Path = Path("/proc"), me: int | None = None) -> list[str]:
    """Other processes of this project that have MuJoCo loaded. A project process that cannot be inspected counts too."""
    me, out = me or os.getpid(), []
    for d in proc.iterdir():
        if not d.name.isdigit() or int(d.name) == me:
            continue
        try:
            cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            continue                                                     # gone
        try:
            where = os.readlink(d / "cwd")
        except OSError:
            where = ""
        if "rubiknetic" not in (cmd + " " + where).lower() or "python" not in cmd.lower():
            continue
        try:
            maps = (d / "maps").read_text(errors="replace")
        except FileNotFoundError:
            continue
        except OSError:
            out.append(f"{d.name}: cannot be inspected")
            continue
        if "mujoco" in maps.lower():
            out.append(f"{d.name}: {cmd[:120]}")
    return out


def available_gb(meminfo: Path = Path("/proc/meminfo")) -> float:
    for line in meminfo.read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024 ** 2
    return 0.0


def refusals(done: Path = PR3_DONE, proc: Path = Path("/proc"), meminfo: Path = Path("/proc/meminfo")) -> list[str]:
    """Reasons not to render now; empty = allowed. Only the existence of the PR3 end marker is looked at."""
    out = []
    if not os.path.exists(done):
        out.append("PR3 is not finished (no PILOT_DONE)")
    out += ["another MuJoCo job of this project runs: " + j for j in other_mujoco_jobs(proc)]
    if available_gb(meminfo) < MEM_MIN_GB:
        out.append(f"less than {MEM_MIN_GB} GB available")
    return out
