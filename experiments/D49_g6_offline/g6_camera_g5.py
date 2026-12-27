"""What the camera route of G6 needs from G5, as one place to deliver it (UNSCORED; PROPOSAL; NOT IN FORCE). Standard library only.

G5 is not finished. Every function below therefore refuses with a plain message (``NotDelivered``) and names what is missing. When G5 delivers a
part, its function here is replaced by the real one; nothing else in the runner has to change for it. ``missing()`` lists what still refuses (the guarded process is G6's own part, built but not connected), and a
start of a camera list is refused while that list is not empty. Stand-ins for tests live in ``g6_camera_standin.py``; no pinned file imports it.

Field names were read on branch ``g5-plan-from-camera`` (``491d7e07``); see ``G6_CAMERA_ROUTE_RUNNER_DESIGN.md`` section 3.
"""
from __future__ import annotations


class NotDelivered(RuntimeError):
    """G5 has not delivered this part."""


def _waits(what: str, item: str, state: str = "G5 has not delivered"):
    def mark(f):
        def refuse(*_a, **_k):
            raise NotDelivered(f"the camera route cannot run: {state} {what} ({item})")
        refuse.__name__, refuse.__doc__, refuse.waits_for = f.__name__, f.__doc__, f"{state} {what} ({item})"
        return refuse
    return mark


@_waits("a tour that can pause for pictures and take its plan in the middle", "work item W-6, a new revision of seq_tour.py after the G4 sign-off")
def run_camera_tour(view: dict, guard_seeds, paint: dict, session) -> tuple[dict, dict]:
    """The tour in ONE simulation. ``paint``: the scramble, only for the painted model (it stays on the simulation side). The tour calls
    ``session.look(pictures, calibration_sha256, robot_joints, robot_belief, moment)`` for a view (again after turning the whole cube, if it returns
    False), then ``path = session.plan(moment)`` and follows the plan in that file. ``moment()`` gives {"time", "steps", "state_sha256"} of the
    simulation. After the last operation, with the arms standing still: ``session.read_end(shots, moment)`` (``g6_camera_end.read_at_end``); it raises no ``Exception`` and gives nothing back.
    Returns (record, arrays) as ``run_tour`` does."""


@_waits("the reading of pictures", "src/rubiknetic/perception, estimator and contract; not on this branch")
def read_view(request: bytes, pictures: list) -> dict:
    """One view. ``request``: ``g6_camera_start.runtime_request`` as JSON; ``pictures``: the picture bytes, in the order of request["views"].
    Returns {"known": bool, "raw": the logged view}."""


@_waits("the join of one or two views into a reading", "reading_log.make / choose, fusion.fuse, g6_adapter.record_fields; not on this branch")
def finish_reading(views: list) -> dict:
    """From the results of ``read_view``: {"fields": the six fields of ``perception.g6_adapter.G6StateInput.record_fields``, "raw": the logged reading}."""


@_waits("a planner for up to 20 turns from a camera reading", "D61 g6_wrapper.py on branch g5-plan-from-camera, not merged; the grasp after a second view needs W-14")
def plan_from_reading(reading: bytes) -> dict:
    """Solver and planner. Gets the bytes of the reading and nothing else. Returns at least {"action": "PLAN" | "SAFE_STOP", "reason",
    "solver": {"solution"}, "plan"}, the names of ``d59-g5-camera-plan-v2``."""


@_waits("the compiler for such a plan", "g6_compile.compile_from_reading is written and switched off; it needs MuJoCo and robot files inside a guarded process of its own")
def compile_plan(plan_result: bytes) -> dict:
    """Executable operations of a planning result, in the format of ``compile.py``: {"meta": {"moves"}, "ops": [...], "fail": None | {...}}."""


@_waits("the guarded separate process", "G6's own part: g6_guard.py, reviewed 2026-12-24, for reader, solver and planner; it waits for G5's program files and their hashes. The compiler "
        "has a second one (g6_compiler_start.py), tried with a stand-in only", "built, not connected:")
def run_guarded(part: str, inputs: list):
    """Runs one of ``read_view``, ``finish_reading``, ``plan_from_reading``, ``compile_plan`` in a process of its own: a new Python process, not a fork of the
    tour; an EMPTY environment (the tour's names the run folder, whose manifest holds every scramble); only the input bytes on its standard input;
    no file but the program, its tables and its model; the result bytes on its standard output. A refused access ends it, and the solve has failed."""


PARTS = ("run_guarded", "run_camera_tour", "read_view", "finish_reading", "plan_from_reading", "compile_plan")


def missing() -> list[str]:
    owed = [f"{n}: {globals()[n].waits_for}" for n in PARTS if hasattr(globals()[n], "waits_for")]
    if hasattr(run_guarded, "waits_for"):
        return owed
    import g6_guard                                      # connected: is it the guard, does this machine give every barrier, does the real program run in it?
    if not isinstance(run_guarded, g6_guard.RunGuarded):
        return [*owed, "run_guarded: this is not the guarded process of g6_guard.py"]
    return owed + [f"run_guarded: {x}" for x in run_guarded.start_problems(reader=not (hasattr(read_view, "waits_for") or hasattr(finish_reading, "waits_for")),
                                                                          **({} if hasattr(compile_plan, "waits_for") else {"compiler": True}))]


class Side:
    """The reading and planning side of a real start, the only one ``g6_camera_run.start_problems`` accepts. Every call goes through the guard: without it nothing
    is read or planned, even when the four parts themselves are there."""
    STAND_IN = False

    read_view = staticmethod(lambda *a: run_guarded("read_view", list(a)))
    finish_reading = staticmethod(lambda *a: run_guarded("finish_reading", list(a)))
    plan_from_reading = staticmethod(lambda *a: run_guarded("plan_from_reading", list(a)))
    compile_plan = staticmethod(lambda *a: run_guarded("compile_plan", list(a)))
