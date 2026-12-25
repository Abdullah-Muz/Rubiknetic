"""Trial lists whose start state is read by a camera (route 1 of draft v3.1; UNSCORED; PROPOSAL; NOT IN FORCE).

Standard library only. The rule of defect D2: once a trial is registered, nothing that depends on the camera reading can
refuse, redraw or drop it. The list therefore holds the draw and the scramble X (for the verdict) but no solution and no
plan, and it has no redraws. What follows from the reading is decided by ``start_outcome``, which never sees X:
RUN, or FAILED with a reason, and FAILED is a failed solve in N. A wrong reading that can be solved and planned is run; the
verdict then finds the cube unsolved.

``runtime_request`` is all that the reading, solving and planning side may receive; ``leaks`` searches an object for anything that
gives X away. ``no_reset_problems`` checks that the reading and the tour are one uninterrupted simulation.

The start itself, its files and their binding: ``g6_camera_run.py``. Not built, waits for G5 (``g6_camera_g5.py``): the executor with a pause for
the reading (work item W-6), the painted camera model, the reader, the planner for up to 20 turns and the compiler.
"""
from __future__ import annotations

import json
import math
import re

_HASH = re.compile(r"[0-9a-f]{32}|[0-9a-f]{64}")
START_SOURCE = "camera"                                # list field ``start_source``; absent = the design of draft v2
AFTER_READING = ("solution", "plan_spec", "plan_spec_sha256", "plan", "plan_sha256")   # must be null when registered
REQUEST_KEYS = ("ticket", "views", "calibration_sha256", "robot_joints", "robot_belief")
FAILED_REASONS = ("start_not_read", "start_reading_illegal", "start_read_as_solved", "no_solution", "solution_does_not_solve_reading", "no_plan",
                  "plan_not_compiled", "plan_does_not_match_solution")
# What a planner says when it stops (left: D61 ``g6_wrapper.py`` / ``long_planner.py``, the text before ":"), and the reason of the failed solve. A stop before the
# solver was asked is no longer called "no_solution". Any other text is "planner_stop_not_known".
PLANNER_STOPS = {"planner_files_changed": "planner_files_changed",      # a fault of our own setup, not of the cube or the reading; the solve has failed all the same
                 "malformed_g6_record": "planner_refused_reading", "malformed_reading": "planner_refused_reading", "state_unknown": "planner_refused_reading",
                 "fields_differ_from_logged_reading": "planner_refused_reading", "start_after_second_view_not_supported": "second_view_not_supported",
                 "cube_read_as_solved": "planner_refused_reading",      # the runner never asks about a solved reading: the planner then contradicts it
                 "no_solution_within_limit": "no_solution", "no_solution": "no_solution",
                 "malformed_solution": "solution_refused", "solution_longer_than_20_turns": "solution_refused",
                 "solution_does_not_solve_reading": "solution_does_not_solve_reading", "hold_not_covered_by_g4": "hold_not_covered", "no_plan": "no_plan",
                 "plan_turns_differ_from_solution": "plan_check_failed", "plan_check_failed": "plan_check_failed"}
STOP_NOT_KNOWN, HOLD, HOLD_NOT_COVERED = "planner_stop_not_known", "c1", "hold_not_covered"
# time estimate before a plan exists: the longest planned solve of each stage in cost_aware_solve_study_2026-12-20.json
PLANNING_COUNTS = {"random_moves": {"a_to_b": 17, "b_to_a": 17, "carry": 14, "turn": 10, "t0": 1},
                   "uniform_state": {"a_to_b": 35, "b_to_a": 35, "carry": 18, "turn": 20, "t0": 1}}


def is_camera(doc) -> bool:
    return isinstance(doc, dict) and doc.get("start_source") == START_SOURCE


def registration_problems(t: dict, doc: dict) -> list[str]:
    """Problems of one trial BEFORE any reading exists (these may refuse the list; nothing has been observed yet)."""
    p = [f"{f} must be null: it follows from the reading" for f in AFTER_READING if t.get(f) is not None]
    if t.get("r") != 0:
        p.append(f"r = {t.get('r')!r}: a camera list has no redraws")
    if doc.get("skipped_draws"):
        p.append("skipped_draws is not empty: a camera list has no redraws")
    return p


def runtime_request(ticket: str, views: list, calibration_sha256: str, robot_joints: list, robot_belief) -> dict:
    """``ticket``: a random name, not the trial id. ``robot_belief``: the cube pose the ROBOT assumes from its own joints."""
    return dict(zip(REQUEST_KEYS, (ticket, views, calibration_sha256, robot_joints, robot_belief)))


BELIEF = {"cube_position_m": 3, "cube_rotation": 9, "gripper_opening_m": 2}      # the only fields of ``robot_belief``, with their count of numbers
MAX_JOINTS = 16


def form_problems(req: dict) -> list[str]:
    """A request has one fixed form: names of views and cameras, hashes, and otherwise numbers. No free text, no further field."""
    def numbers(v, n) -> bool:
        return isinstance(v, list) and (len(v) <= MAX_JOINTS if n is None else len(v) == n) and all(
            isinstance(a, (int, float)) and not isinstance(a, bool) and math.isfinite(a) for a in v)
    p = [] if set(req) == set(REQUEST_KEYS) else [f"fields {sorted(req)}"]
    if not all(isinstance(v, dict) and set(v) == {"view", "camera", "sha256"} and v["view"] in (1, 2) and re.fullmatch(r"[a-z0-9_-]{1,24}", str(v["camera"]))
               and _HASH.fullmatch(str(v["sha256"])) for v in req.get("views") or [{}]):
        p.append("a view is more than its number, camera name and picture hash")
    if not all(isinstance(req.get(k), str) and _HASH.fullmatch(req[k]) for k in ("ticket", "calibration_sha256")):
        p.append("ticket or calibration is not a hash")
    if not numbers(req.get("robot_joints"), None):
        p.append(f"robot_joints is not a list of at most {MAX_JOINTS} numbers")
    b = req.get("robot_belief")
    if b is not None and not (isinstance(b, dict) and set(b) <= set(BELIEF) and all(numbers(v, BELIEF[k]) for k, v in b.items())):
        p.append(f"robot_belief may hold only {BELIEF} (numbers)")
    return p


def clean_picture(data: bytes, stand_in: bool = False) -> tuple[bytes, str]:
    """(picture without anything but its pixels, file ending). A PNG keeps only its size, pixel and end blocks: no text, time or other notes, nothing after the
    end. Any other format is refused; ``stand_in``: the made-up pictures of the tests are kept as they are."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        if stand_in:
            return data, "txt"
        raise ValueError("a picture must be a PNG file")
    out, i = data[:8], 8
    while i + 12 <= len(data):
        n, kind = int.from_bytes(data[i:i + 4], "big"), data[i + 4:i + 8]
        block, i = data[i:i + 12 + n], i + 12 + n
        if kind in (b"IHDR", b"PLTE", b"IDAT", b"IEND"):
            out += block
        if kind == b"IEND" and len(block) == 12 + n:
            return out, "png"
    raise ValueError("a picture is cut off")


def leaks(obj, trial: dict) -> list[str]:
    """Places in ``obj`` (JSON-like; what a runtime process gets, or a file or error text it can see) that hold the trial's
    id, seeds, scramble or solution. **A help, not a proof:** it finds literal copies only. The same cube as facelet letters, a list in another order, the
    length of the scramble, or anything drawn into the pixels of a picture is not found. What keeps the truth away is the fixed form of the request
    (``form_problems``), the separate process without files and environment (``g6_camera_g5.run_guarded``), and the test with a wrong scramble."""
    x = trial.get("scramble") or {}
    secret = {str(trial.get(k)) for k in ("tid", "seed", "draw_seed") if trial.get(k) is not None}
    texts = {s for s in (x.get("moves"), trial.get("solution")) if isinstance(s, str) and s.strip()}
    lists = [list(v) for v in (x.get("cubie") or {}).values()]
    found = []

    def walk(o, where):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(str(k), where + ".<key>")
                walk(v, f"{where}.{k}")
        elif isinstance(o, (list, tuple)):
            if list(o) in lists:
                found.append(f"{where}: part of the scramble's cube state")
            for i, v in enumerate(o):
                walk(v, f"{where}[{i}]")
        elif not isinstance(o, bool) and isinstance(o, (int, float, str)):
            s = str(o)
            if _HASH.fullmatch(s):                        # digits inside a SHA-256 (or the ticket) are chance: a false alarm would fail a good solve
                return
            if s in secret or (isinstance(o, str) and any(q in s for q in secret | texts)):
                found.append(f"{where}: {s[:60]}")
    walk(json.loads(json.dumps(obj, default=str)), "request")
    return found


def nothing_to_solve(reading: dict) -> str | None:
    """THE START ONLY: why solver and planner are not asked. A registered start is never a solved cube, so a start read as solved is a wrong reading, with a
    reason of its own. At the end of a solve "solved" is the success: the end reading must not use this function."""
    s = reading.get("state")
    if reading.get("label") != "KNOWN" or s is None:
        return "start_not_read"
    if not reading.get("legal"):
        return "start_reading_illegal"
    return "start_read_as_solved" if [list(s["cp"]), list(s["ep"])] == [list(range(8)), list(range(12))] and not any(s["co"]) and not any(s["eo"]) else None


GUARD_KINDS = ("refused", "barrier", "time", "memory", "program", "reply", "input", "not_available")      # ``g6_guard.GuardFailed.kind``


def guard_failure(rec) -> str | None:
    """The kind of failure if the guarded process ended this solve: the first line of the stored error that begins with it (what the program inside said comes after it)."""
    text = rec.get("harness_exception") if isinstance(rec, dict) else None
    m = re.search(r"^(?:\w+\.)*GuardFailed: guarded process: (\w+): ", text, re.M) if isinstance(text, str) else None
    return None if m is None else m.group(1) if m.group(1) in GUARD_KINDS else "not_known"


def planner_stop(said) -> str:
    """The reason of the failed solve for the words of a planner that stopped."""
    return PLANNER_STOPS.get(str(said or "").split(":")[0].strip(), STOP_NOT_KNOWN)


def start_outcome(reading: dict, solution, plan, solves) -> tuple[str, str | None]:
    """("RUN", None) or ("FAILED", reason). ``reading``: {"label", "state", "legal"}; ``solution``: move string or None;
    ``plan``: compiled plan or None; ``solves(state, solution)``: does the solution solve the state that was READ? The
    true scramble is not an argument: the harness cannot act on a misreading, it can only let the trial run."""
    why = nothing_to_solve(reading)
    if why is not None:
        return "FAILED", why
    if solution is None:
        return "FAILED", "no_solution"
    if not solves(reading["state"], solution):
        return "FAILED", "solution_does_not_solve_reading"
    if plan is None:
        return "FAILED", "no_plan"
    if plan.get("fail") is not None or not plan.get("ops"):
        return "FAILED", "plan_not_compiled"
    if (plan.get("meta") or {}).get("moves") != solution or [
            o.get("move") for o in plan["ops"] if o.get("op") == "turn"] != solution.split():
        return "FAILED", "plan_does_not_match_solution"
    if (plan.get("g6") or {}).get("status") != "COMPILED":                   # nobody asked the static gate (review 27331c66, W1)
        return "FAILED", "plan_not_compiled"
    return "RUN", None


def no_reset_problems(views: list[dict], pose_log: dict, sim_dt: float = 0.0005) -> list[str]:
    """Reading and tour are one simulation. ``views``: per camera view {"time", "steps", "state_before", "state_after"}
    (``pose_log.state_sha256`` and the simulator's step counter before the pictures and when the arms move on);
    ``pose_log``: the tour's ``cubepose_*`` arrays without the prefix. Checked: the state does not change while the
    pictures are taken, read and planned from; simulated time equals the steps taken; the first view is the tour's t0,
    bit for bit; every view lies before the first turn; readings never go back in time. A write to the state between
    two steps is caught separately by the simulator's edit audit. Not detectable: rewinding and replaying identically."""
    t, sha = [float(v) for v in pose_log["t"]], [str(s) for s in pose_log["state_sha256"]]
    p = [] if views else ["no camera view"]
    for i, v in enumerate(views):
        if v["state_before"] != v["state_after"]:
            p.append(f"view {i + 1}: the simulated state changed while the camera was read")
        if v["steps"] != round(v["time"] / sim_dt):
            p.append(f"view {i + 1}: {v['steps']} steps do not give {v['time']} s")
        if i and v["time"] < views[i - 1]["time"]:
            p.append(f"view {i + 1} is earlier than view {i}")
    if any(b < a for a, b in zip(t, t[1:])):
        p.append("the tour's readings go back in time")
    if views and not any(s == views[0]["state_before"] and x == views[0]["time"] for x, s in zip(t[:2], sha[:2])):
        p.append("the first view is not the tour's start state")
    n = len(t) - 2 - (len(t) - 2) % 3                       # 2 + 3 per turn, or one more (g6_pose_rescore)
    if views and n > 0 and views[-1]["time"] > t[len(t) - 1 - n]:
        p.append("a view was taken after the first turn had begun")
    return p
