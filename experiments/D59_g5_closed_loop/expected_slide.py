"""D59 revision 8: the slide of the cube that every carry makes, as part of the slip reference (revision 10; PROPOSAL; DEVELOPMENT; UNSCORED; 2026-12-24). numpy only, no simulator.

FACT (D32; ``slip_in_records.py``; ``carry_slide_study.py``): in G4's tours the cube slides 0.7 to 1.8 mm in arm A's gripper in every carry. The slide is the same from tour to tour for the same
kind of carry. A kind = how the gripper points before and after, and how it is rolled: approach axis and pad axis in the room, each time the nearest of the 24 directions. Both come from the joint
encoders, so nothing from the simulator is needed at run time.

``Table`` holds for each kind the mean slide (mm, gripper frame) and the mean turn (rotation vector in degrees, gripper frame) from development records. ``moved_reference`` adds the slides of all
carries since the reference to the reference; the slip is then measured against that, with the plan's own limits (1.5 mm, 3 degrees). **So the cube may sit further from where it was gripped than
the plan allowed before.** Two lines keep that in bounds (U3): a slide of 2 mm or more is never "usual", and a cube that sits more than 4 mm or 4 degrees from its reference is a slip, usual or not, **also when the table has no answer** (V1).
**4 mm is no limit of harm:** it is the most that was seen (3.29 mm) plus the camera's error at the plan's limit (0.70 mm).
A kind that is not in the table, or seen too seldom, or a look without a pose of the gripper on the way (U2), gives None: slip cannot be measured there, and that is said.

The table belongs to one robot model, grip force, carry time, compiler and tour program. It names them (U1), and ``problems`` compares them with those of today: runner and verdict through
``registered_form.py``, the re-scorer with its own code (``rescore_form.py``). Registered data are refused at any difference. After a change the table must be made again.
"""
from __future__ import annotations

import ast
import hashlib
import json
from importlib import metadata
from pathlib import Path

import numpy as np

TABLE = Path(__file__).resolve().parent / "results/expected_slide.json"
SAME_POSE_MM, SAME_POSE_DEG = 5.0, 2.0       # PROPOSAL. Re-centring moved arm A's gripper by at most 2.7 mm in 20 tours (PR2, PR3); carries turn it by 90 degrees and more
SNAP_DEG = 10.0                              # a gripper that points further than this from the 24 directions is at no known place
AT_PLACE_MM = 25.0                           # a carry turns the cube about its own centre; a gripper that moves the held cube further than this makes no known carry
NEW_REFERENCE_AFTER_CARRY = False            # the fallback of revision 7: a carry begins a new reference and nothing is compared across it. OFF. The re-scorer has a switch of its own
USUAL_MAX_MM = 2.0                           # PROPOSAL (U3): from here on a slide is harmful by the plan and never "usual". The largest mean is 1.7 mm, the largest single one 1.84 mm
WHOLE_MM, WHOLE_DEG = 4.0, 4.0               # PROPOSAL (U3): line for the whole way of the cube in one grasp. 3.29 mm (most in 26 tours) + 0.70 mm (camera), rounded up; 4 degrees: harmful by the plan
MIN_CARRIES, MIN_TOURS = 5, 3                # PROPOSAL: a kind seen less often is not used


# ---- what the table was made for -----------------------------------------------------------------------------------------------------------------------
REPO = Path(__file__).resolve().parents[2]
ROBOT = "third_party_cad/robot/generated/xarm7_g2_1305+"         # the robot of the table's records
FOLDER = "third_party_cad/robot/generated"                        # bracket_model.OUT_DIR; the file in it is named by layout.py
PROGRAMS = {"compiler_git_blobs": "experiments/D28_g4_planner/compile.py", "tour_git_blobs": "experiments/D28_g4_planner/seq_tour.py", "handoff_git_blobs": "experiments/D26_handoff_pilot/handoff.py",
            "arms_git_blobs": "experiments/D18_two_arm_m7/two_arm.py", "trial_git_blobs": "experiments/E8_scored_g2/trials.py", "layout_git_blobs": "experiments/D18_two_arm_m7/layout.py",
            "signals_git_blobs": "experiments/D26_handoff_pilot/signals.py", "holder_git_blobs": "experiments/D17_real_holder_m7/hold.py", "residual_arm_git_blobs": "experiments/G3_env/residual/residual_arm.py",
            "fresh_arm_git_blobs": "experiments/G3_env/diagnostics/squaring/fresh_check_b1c/fresh_run.py"}
CUBE = "src/rubiknetic/cube_physics"                             # the cube's own model: all its programs together


def _constant(path: Path, name: str):
    """The value of a constant in the text of a program, without running it."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def _named(path: Path, function: str, end: str) -> str:
    """The file name that a function of ``layout.py`` gives, read from its text."""
    f = next(n for n in ast.parse(path.read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef) and n.name == function)
    names = [n.value for n in ast.walk(f) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.endswith(end)]
    if len(names) != 1:
        raise ValueError(f"{function} names {len(names)} files")
    return names[0]


def settings_now(repo: Path = REPO, robot: dict | None = None) -> dict:
    """What decides the slide, read from the files of today. A file that is missing gives None. ``robot``: {"file", "sha256"} of the model that was REALLY loaded, as the executor says it
    (``robot_file``); without it, the file that ``layout.robot_path`` names is taken, not one with a fixed name (V4)."""
    def of(f):
        try:
            return f()
        except (OSError, SyntaxError, ValueError, KeyError, TypeError, metadata.PackageNotFoundError):
            return None

    def blob(f):
        b = (repo / f).read_bytes().replace(b"\r\n", b"\n")
        return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
    sha = lambda f: hashlib.sha256((repo / f).read_bytes()).hexdigest()  # noqa: E731
    layout = repo / PROGRAMS["layout_git_blobs"]
    model, grip = of(lambda: _named(layout, "robot_path", ".xml")), of(lambda: _named(layout, "calib", ".json"))
    cube = lambda: hashlib.sha256("".join(f"{p.name} {blob(p.relative_to(repo))}\n" for p in sorted((repo / CUBE).glob("*.py"))).encode()).hexdigest() if any((repo / CUBE).glob("*.py")) else None  # noqa: E731
    loaded = robot or {"file": model, "sha256": of(lambda: sha(f"{FOLDER}/{model}"))}
    trial = lambda k: float(_constant(repo / PROGRAMS["trial_git_blobs"], "DEFAULTS")[k])  # noqa: E731
    tour = lambda k: _constant(repo / PROGRAMS["tour_git_blobs"], k)  # noqa: E731
    return {"robot_model_file": loaded["file"] if loaded["file"] == model else None if model is None else f"{loaded['file']} loaded, {model} in layout.py", "robot_model_sha256": loaded["sha256"],
            "gripper_calibration_sha256": of(lambda: sha(f"{FOLDER}/{grip}")), "cube_model_sha256": of(cube), "grip_force_N": of(lambda: trial("grip")),
            "pad_friction": of(lambda: trial("pad_mu")), "tip_softness_s": of(lambda: trial("tip_solref")), "carry_time_s": of(lambda: float(tour("CARRY_T"))), "carry_waypoints": of(lambda: tour("CARRY_N_WP")),
            "timestep_s": of(lambda: float(_constant(repo / PROGRAMS["trial_git_blobs"], "SIM_DT"))), "mujoco_version": of(lambda: metadata.version("mujoco")),
            **{k: of(lambda f=f: blob(f)) for k, f in PROGRAMS.items()}}


def robot_file(path) -> dict | None:
    """{"file", "sha256"} of the model that an executor loads; it goes into the run's manifest."""
    try:
        return {"file": Path(path).name, "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}
    except (OSError, TypeError):
        return None


def problems(table: dict, now: dict) -> list[str]:
    """Why the table is not one for today's robot; [] if it is. ``*_git_blobs`` in the table are lists: every version with which its records were made."""
    out = []
    for k, x in now.items():
        want = table.get(k)
        if x is None or want is None or (x not in want if k.endswith("_blobs") else x != want):
            out.append(f"the table of the usual slide was made for another {k.replace('_git_blobs', ' program').replace('_', ' ')}" if x is not None and want is not None else
                       f"the table of the usual slide cannot be compared: {k} is missing {'today' if x is None else 'in the table'}")
    return out


def angle_deg(R) -> float:
    s = np.linalg.norm([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    return float(np.degrees(np.arctan2(s, (np.trace(R) - 1) / 2)))


def rotation(v_deg) -> np.ndarray:
    v = np.radians(np.asarray(v_deg, float))
    a = float(np.linalg.norm(v))
    if a < 1e-12:
        return np.eye(3)
    x, y, z = v / a
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def gripper_moved(before, now) -> bool:
    """Has the gripper moved so far that its hold on the cube may have changed, or that a constant error of the cameras could look like slip? Poses (R, t) from the joint encoders."""
    (Ra, ta), (Rb, tb) = (tuple(np.asarray(x, float) for x in p) for p in (before, now))
    return bool(1e3 * np.linalg.norm(tb - ta) > SAME_POSE_MM or angle_deg(Rb @ Ra.T) > SAME_POSE_DEG)


def direction(R) -> str | None:
    """Approach axis and pad axis in the room, for example "+x+y"; None if the gripper does not stand along the axes."""
    R = np.asarray(R, float)
    N = np.zeros((3, 3))
    for j in range(3):
        i = int(np.argmax(np.abs(R[:, j])))
        N[i, j] = np.sign(R[i, j])
    if abs(np.linalg.det(N) - 1) > 1e-9 or angle_deg(R @ N.T) > SNAP_DEG:
        return None
    name = lambda v: ("+" if v.sum() > 0 else "-") + "xyz"[int(np.argmax(np.abs(v)))]  # noqa: E731
    return name(N[:, 2]) + name(N[:, 1])


class Table:
    def __init__(self, rows: dict):
        self.rows = {k: (np.array(v["slide_mm"], float), np.array(v["turn_deg"], float)) for k, v in rows.items() if v["carries"] >= MIN_CARRIES and v["tours"] >= MIN_TOURS and np.linalg.norm(v["slide_mm"]) < USUAL_MAX_MM}

    @classmethod
    def load(cls, path: Path = TABLE) -> "Table":
        return cls(json.loads(Path(path).read_text())["kinds"])

    @staticmethod
    def kind(before, now) -> str | None:
        a, b = direction(before[0]), direction(now[0])
        return None if a is None or b is None or a == b else f"{a}>{b}"

    def slide(self, before, now, hold_mm: float = 0.0):
        """(slide in mm, turn in degrees) of the carry between two poses of the gripper; None: not a known kind. ``hold_mm``: distance from the gripper to the cube along the approach axis; if
        given, the held cube must have stayed at its place."""
        k = self.kind(before, now)
        if k not in self.rows:
            return None
        if hold_mm:
            at = [np.asarray(p[1], float) + np.asarray(p[0], float)[:, 2] * hold_mm * 1e-3 for p in (before, now)]
            if 1e3 * np.linalg.norm(at[1] - at[0]) > AT_PLACE_MM:
                return None
        return self.rows[k]

    def moved_reference(self, reference, grippers: list):
        """The pose of the cube in the gripper that is expected now: ``reference`` (R, t in m) plus the usual slide of every carry on the way. ``grippers``: the poses of the gripper at the reference,
        at every look since, and now. None: a move that is not known, or a look on the way without a pose of the gripper: two carries could then pass for a third kind."""
        if any(g is None for g in grippers):
            return None
        R, t = np.asarray(reference[0], float), np.asarray(reference[1], float)
        hold = 1e3 * float(t[2])
        for a, b in zip(grippers[:-1], grippers[1:]):
            if not gripper_moved(a, b):
                continue
            s = self.slide(a, b, hold)
            if s is None:
                return None
            R, t = rotation(s[1]) @ R, t + s[0] * 1e-3
        return R, t

    def slip(self, reference, now, grippers: list, change):
        """(mm, degrees) of slip beyond the usual slide, or None: the table has no answer. ``now``: the measured pose of the cube in the gripper; ``change``: ``perception.slip.change``."""
        expected = self.moved_reference(reference, grippers)
        return None if expected is None else change(expected, now)


def over_the_line(whole) -> bool:
    """Is the cube too far from where it was gripped, whatever the table says? ``whole``: (mm, degrees) since the reference, or None."""
    return whole is not None and (whole[0] > WHOLE_MM or whole[1] > WHOLE_DEG)
