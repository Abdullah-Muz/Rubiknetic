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
import re

_HASH = re.compile(r"[0-9a-f]{32}|[0-9a-f]{64}")
START_SOURCE = "camera"                                # list field ``start_source``; absent = the design of draft v2
AFTER_READING = ("solution", "plan_spec", "plan_spec_sha256", "plan", "plan_sha256")   # must be null when registered
REQUEST_KEYS = ("ticket", "views", "calibration_sha256", "robot_joints", "robot_belief")
FAILED_REASONS = ("start_not_read", "start_reading_illegal", "no_solution", "solution_does_not_solve_reading", "no_plan",
                  "plan_not_compiled", "plan_does_not_match_solution")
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


def leaks(obj, trial: dict) -> list[str]:
    """Places in ``obj`` (JSON-like; what a runtime process gets, or a file or error text it can see) that hold the trial's
    id, seeds, scramble or solution."""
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


def start_outcome(reading: dict, solution, plan, solves) -> tuple[str, str | None]:
    """("RUN", None) or ("FAILED", reason). ``reading``: {"label", "state", "legal"}; ``solution``: move string or None;
    ``plan``: compiled plan or None; ``solves(state, solution)``: does the solution solve the state that was READ? The
    true scramble is not an argument: the harness cannot act on a misreading, it can only let the trial run."""
    if reading.get("label") != "KNOWN" or reading.get("state") is None:
        return "FAILED", "start_not_read"
    if not reading.get("legal"):
        return "FAILED", "start_reading_illegal"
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
