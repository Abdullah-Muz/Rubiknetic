"""D59 W-11: from one logged camera reading to a plan, and nothing else (runtime side; DEVELOPMENT; UNSCORED; 2026-12-22).

``PlanFromReading.run(raw)`` takes the bytes of one logged reading (``reading_log``) and returns a result:

  PLAN       the reading is KNOWN, the solver found a solution of at most 6 turns, and the planner found a plan for it
  SAFE_STOP  anything else, with a reason. No solver or planner call is made for an UNKNOWN reading

Solver rule (plan section 2.3 (3)): the length cap is raised from 0 to 6 and the first solution is used. The solution is
applied to the read state in both cube models before it goes to the planner. The plan starts from the grasp named in the reading.

The result is a function of the reading bytes and the pinned files: no clock, host or path value is in it. The one
exception is the solver's time limit. It gives SAFE_STOP ``solver_time_limit`` with ``reproducible`` false, never a plan.
"""
from __future__ import annotations

import json

from rubiknetic.cube_logic import SOLVED, GeometricCube, parse, to_string
from rubiknetic.cube_solve.solver import solve, tables
from rubiknetic.perception.facelets import from_geometric, validate
from rubiknetic.perception.g6_adapter import cubie_from_record

import reading_log as RL
from planner_adapter import EDGE_TAG, NOT_COMPILED, FrozenPlanner

SCHEMA = "d59-g5-camera-plan-v2"
PLAN, SAFE_STOP = "PLAN", "SAFE_STOP"
MAX_CAP = 6
SOLVER_TIME_LIMIT_S = 600.0            # per cap; far above need, see DESIGN_W11 and the result file


def solution_solves(state: str, moves) -> bool:
    """Both cube models agree that ``moves`` solves the 54-letter ``state``."""
    v = validate(state)
    if not v.legal:
        return False
    by_tables = v.state.apply_all(moves) == SOLVED
    g = GeometricCube().apply_all([m.inverse() for m in reversed(list(moves))])     # the state these moves solve
    return bool(by_tables and "".join(from_geometric(g)) == state)


class PlanFromReading:
    def __init__(self, planner=None, solver=solve, time_limit_s: float = SOLVER_TIME_LIMIT_S):
        self.planner = planner if planner is not None else FrozenPlanner()
        self.solver, self.time_limit_s = solver, time_limit_s
        tables()                                                    # built now, so that ``run`` does no set-up

    def _solve(self, cube) -> tuple[list | None, dict, str]:
        tried = []
        for cap in range(MAX_CAP + 1):
            r = self.solver(cube, max_length=cap, timeout_s=self.time_limit_s)
            if r.timed_out:
                return None, {"caps_tried": tried + [cap], "solution": None, "reproducible": False}, "solver_time_limit"
            tried.append(cap)
            if r.status == "solved":
                return r.moves, {"caps_tried": tried, "solution": to_string(r.moves), "reproducible": True}, ""
        return None, {"caps_tried": tried, "solution": None, "reproducible": True}, "no_solution_within_6_turns"

    def run(self, raw: bytes) -> dict:
        out = {"schema": SCHEMA, "reading_id": None, "reading_sha256": RL.sha256(raw), "action": SAFE_STOP, "reason": "",
               "used": None, "read_state": None, "solver": None, "plan": None, "compiled": NOT_COMPILED}

        def stop(why: str) -> dict:
            out["reason"] = why
            return out

        try:
            d = RL.parse(raw)
        except RL.ReadingError as e:
            return stop(f"malformed_reading: {e}")
        out["reading_id"] = d["id"]
        c = RL.choose(d)
        if c.state is None:
            return stop(f"state_unknown: {c.reason}")
        out["used"], out["read_state"] = c.used, c.state
        moves, out["solver"], why = self._solve(cubie_from_record(c.gate.require_known()))
        if moves is None:
            return stop(why)
        if len(moves) > MAX_CAP or not solution_solves(c.state, moves):
            return stop("solution_check_failed")
        p = self.planner.plan(moves, d["grasp"])
        if p is None:
            return stop("no_plan")
        if [s["move"] for s in p["steps"] if s["kind"] == "turn"] != [str(m) for m in moves]:
            return stop("plan_turns_differ_from_solution")
        out["plan"] = {**p, "turns": [str(m) for m in moves], "edge_set": EDGE_TAG}
        out["action"], out["reason"] = PLAN, "planned_from_reading"
        return out

    def run_bytes(self, raw: bytes) -> bytes:
        return RL.canonical(self.run(raw))


def json_action(raw_result: bytes) -> str:
    return json.loads(raw_result)["action"]


def turns_of(result: dict) -> list:
    """The planned turns as ``Move`` objects ([] for a stop)."""
    return parse(" ".join((result.get("plan") or {}).get("turns") or []))
