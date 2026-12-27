"""STAND-INS for the parts that G5 has not delivered. TESTS ONLY; no camera, no reader, no planner, no simulation. Nothing here is evidence.

``StandInSide`` replaces reader, planner and compiler, ``StandInCameraExecutor`` the tour that can pause (it replays a committed D10 record). Both carry
``STAND_IN = True``: a registered run refuses them (``g6_camera_run.start_problems``), a real start refuses them in every mode
(``real_start.camera_gate``), every start file and record names them, and a verdict over such a record is never final. No pinned file imports this one.

The "picture" is a line of text that shows the painted cube, so that what the reader knows really comes through the picture and not from the list.
"""
from __future__ import annotations

import json

import g6_camera_run as CR
import g6_fake_executor as F

from rubiknetic.cube_solve.facelets import cubie_to_facelets


def picture(paint: dict, camera: str, note: str = "") -> bytes:
    return json.dumps({"shows": paint, "camera": camera, "note": note}).encode()


def fields(state: dict | None, status: str = "KNOWN", reason: str = "all_facelets_read_legal") -> dict:
    c = CR.cube_of(state)
    return dict(zip(CR.FIELDS, ("d47-g5-to-g6-v1", status, reason, "estimate", state, "".join(cubie_to_facelets(c)) if c else None)))


class StandInSide:
    """``book``: {solution: compiled plan}; the stand-in planner tries each solution on the state it is given. ``faults``: what goes wrong, by name."""
    STAND_IN = True

    def __init__(self, book: dict, fault: str | None = None, other: dict | None = None, views_needed: int = 1):
        self.book, self.fault, self.other, self.views_needed = book, fault, other, views_needed
        self.got: list = []                              # everything this side was ever given

    def read_view(self, request: bytes, pictures: list) -> dict:
        self.got.append(("read_view", request, tuple(pictures)))
        shown = json.loads(pictures[0])["shows"]
        n = json.loads(request)["views"][0]["view"]
        return {"known": n >= self.views_needed, "raw": {"view": n, "shown": shown}}

    def finish_reading(self, views: list) -> dict:
        self.got.append(("finish_reading", json.dumps(views)))
        s = views[-1]["raw"]["shown"]
        if self.fault == "unknown" or not views[-1]["known"]:
            return {"fields": fields(None, "UNKNOWN", "too_many_unknown"), "raw": views}
        if self.fault == "wrong":                        # a state that exists, but not the one on the table
            return {"fields": fields(self.other), "raw": views}
        if self.fault == "solved":                       # a wrong reading of its own kind
            return {"fields": fields({"cp": list(range(8)), "co": [0] * 8, "ep": list(range(12)), "eo": [0] * 12}), "raw": views}
        if self.fault == "impossible":                   # one corner twisted: no cube can look like this
            bad = {**s, "co": [(s["co"][0] + 1) % 3, *s["co"][1:]]}
            return {"fields": {**fields(s), "camera_observed_state": bad}, "raw": views}
        return {"fields": fields(s), "raw": views}

    def plan_from_reading(self, reading: bytes) -> dict:
        self.got.append(("plan_from_reading", reading))
        state = json.loads(reading)["fields"]["camera_observed_state"]
        sol = next((s for s in self.book if CR.solves(state, s)), None)
        if (self.fault or "").startswith("says "):       # a planner that stops with these words, before it had a solution
            return {"action": "SAFE_STOP", "reason": self.fault[5:], "solver": {"solution": None}, "plan": None}
        if sol is None or self.fault == "no_solution":
            return {"action": "SAFE_STOP", "reason": "no_solution", "solver": {"solution": None}, "plan": None}
        if self.fault == "no_plan":
            return {"action": "SAFE_STOP", "reason": "no_plan", "solver": {"solution": sol}, "plan": None}
        if self.fault == "other_solution":
            sol = next(s for s in self.book if s != sol)
        return {"action": "PLAN", "reason": "planned_from_reading", "solver": {"solution": sol}, "plan": {"turns": sol.split(), **({"hold": "straddle"} if self.fault == "other_hold" else {})}}

    def compile_plan(self, plan_result: bytes) -> dict:
        self.got.append(("compile_plan", plan_result))
        plan = self.book[json.loads(plan_result)["result"]["solver"]["solution"]]
        plan = {**plan, "g6": {**(plan.get("g6") or {}), "status": "NOT_CHECKED" if self.fault == "not_checked" else "COMPILED"}}      # the stand-in speaks for the check outside as well
        return {**plan, "fail": {"kind": "ik"}, "ops": []} if self.fault == "not_compiled" else plan


class StandInCameraExecutor(F.FakeExecutor):
    """The replayed tour starts with a pause: pictures of the painted cube, a reading, a plan. Then the D10 record with that plan's operations is replayed."""
    STAND_IN = True

    def __init__(self, source_of: dict, side: StandInSide, *, pose: bool = False, break_at: str | None = None, noise: str = "", end: dict | None = None, **kw):
        super().__init__(source_of, **kw)
        self.camera_side, self.pose, self.break_at, self.noise, self.moved = side, pose, break_at, noise, 0
        self.end = end                                   # {"shows": state, "fault": of the reader at the end, "shots": other function, "moment": other function}; None: the tour never asks (as today)

    def moment(self) -> dict:
        return {"time": 0.0, "steps": 0, "state_sha256": CR.sha(f"home{self.moved}".encode())}

    def run_camera_tour(self, view: dict, guard_seeds, paint: dict, session) -> tuple[dict, dict]:
        for _ in range(CR.MAX_VIEWS):
            shots = [{"camera": c, "data": picture(paint, c, self.noise)} for c in ("left", "right")]
            if session.look(shots, "c" * 64, [0.1, 0.2], {"cube_position_m": [0.5, 0.0, 0.3], "gripper_opening_m": [0.057, 0.085]}, self.moment):
                break
        if self.break_at == "after_reading":
            raise ValueError("stand-in: the program broke between reading and plan")
        path = session.plan(self.moment)
        plan = json.loads(path.read_text(encoding="utf-8"))
        rec, arrays = None, None
        for src in F.D10_TIDS:                           # the recorded tour with exactly these operations
            old = json.loads((F.Path(self.records_dir) / f"{src}.json").read_text(encoding="utf-8"))
            if old.get("ops") == F.plan_op_strings(plan):
                self.source_of[view["tid"]] = src
                rec, arrays = super().run_tour({**view, "plan_path": str(path)}, guard_seeds)
                break
        if rec is None:
            raise ValueError("stand-in: no recorded tour with these operations")
        if self.pose:                                    # start state, then three readings for each turn, then the end: as pose_log writes them
            n = 1 + 3 * len([o for o in plan["ops"] if o["op"] == "turn"]) + 1
            h = [CR.sha(f"home{self.moved}".encode())] + [CR.sha(f"t{i}".encode()) for i in range(1, n)]
            arrays["trace"].update({"cubepose_t": F_array([float(i) for i in range(n)]), "cubepose_state_sha256": F_array(h)})
        if self.end is not None:
            n = 1 + 3 * len([o for o in plan["ops"] if o["op"] == "turn"]) + 1
            self.camera_side.fault, self.camera_side.other = self.end.get("fault"), self.end.get("other")
            session.read_end(self.end.get("shots") or (lambda view: ([{"camera": c, "data": picture(self.end["shows"], c, f"end {view}")} for c in ("left", "right")], "c" * 64, [0.3, 0.4], None)),
                             self.end.get("moment") or (lambda: {"time": n - 1.0, "steps": 2000 * (n - 1), "state_sha256": CR.sha(f"t{n - 1}".encode())}))
        if self.break_at == "after_end":
            raise ValueError("stand-in: the program broke after the reading at the end")
        return rec, arrays


def F_array(x):
    import numpy as np
    return np.array(x)
