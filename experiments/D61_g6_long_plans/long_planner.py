"""D61: from one logged camera reading and a solution of 1 to 20 turns to a robot plan (DEVELOPMENT; UNSCORED; NOT IN FORCE; 2026-12-24).

``LongPlanner.plan(raw, solution)``: ``raw`` = bytes of one logged reading (D59 ``reading_log``), ``solution`` = move string as
``cube_logic.to_string`` writes it. Returns a dictionary:

  PLAN       the reading is KNOWN, the solution solves the state that was READ, and the planner found a plan with exactly these turns
  SAFE_STOP  anything else, with a reason and no plan

It has no other input: no scramble, seed, trial name, clock, random number or environment value, and no solver. It does not know the true cube.
A reading that is KNOWN but wrong gives a plan for the cube that was read; only somebody who knows the true cube can see that.

The planner is the G4-frozen D28 planner with the G4 round-2 edge set, reached through D59's ``planner_adapter`` (both unchanged). It has no limit on the
number of turns: G5's limit of 6 is ``camera_planner.MAX_CAP``, a rule for the solver. Nothing here is compiled; that needs MuJoCo.

Command line, for two-process checks:  python -B long_planner.py < lines   (one JSON object {"reading", "solution"} per line, texts) > results
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.modules["mujoco"] = None                                     # any import of MuJoCo raises ImportError
    sys.dont_write_bytecode = True

D59 = Path(__file__).resolve().parents[1] / "D59_g5_closed_loop"
if str(D59) not in sys.path:
    sys.path.insert(0, str(D59))

import reading_log as RL  # noqa: E402
from camera_planner import solution_solves  # noqa: E402
from planner_adapter import EDGE_TAG, NOT_COMPILED, FrozenPlanner  # noqa: E402

from rubiknetic.cube_logic import parse, to_string  # noqa: E402

SCHEMA = "d61-g6-long-plan-v1"
PLAN, SAFE_STOP = "PLAN", "SAFE_STOP"
MAX_TURNS = 20


def read_solution(text) -> tuple[list | None, str]:
    """(moves, "") or (None, reason)."""
    if not isinstance(text, str):
        return None, "malformed_solution"
    try:
        moves = parse(text)
    except ValueError:
        return None, "malformed_solution"
    if to_string(moves) != text:
        return None, "malformed_solution"
    if len(moves) > MAX_TURNS:
        return None, f"solution_longer_than_{MAX_TURNS}_turns"
    return moves, ""


def counts(steps: list) -> dict:
    """Operations of a plan, with the names of G6's time estimate."""
    n = {"a_to_b": 0, "b_to_a": 0, "carry": 0, "turn": 0}
    for s in steps:
        n["turn" if s["kind"] == "turn" else "carry" if s["kind"] == "reorient" else "a_to_b" if s["edge"][1] == "A" else "b_to_a"] += 1
    return n


class LongPlanner:
    def __init__(self, planner=None):
        self.planner = planner if planner is not None else FrozenPlanner()

    def plan(self, raw: bytes, solution: str) -> dict:
        out = {"schema": SCHEMA, "reading_id": None, "reading_sha256": RL.sha256(raw), "action": SAFE_STOP, "reason": "", "used": None,
               "read_state": None, "solver": {"solution": None}, "plan": None, "compiled": NOT_COMPILED}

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
        moves, why = read_solution(solution)
        if moves is None:
            return stop(why)
        out["solver"] = {"solution": solution}
        if not solution_solves(c.state, moves):
            return stop("solution_does_not_solve_reading")
        if not moves:
            return stop("cube_read_as_solved")
        p = self.planner.plan(moves, d["grasp"])
        if p is None:
            return stop("no_plan")
        if [s["move"] for s in p["steps"] if s["kind"] == "turn"] != solution.split():
            return stop("plan_turns_differ_from_solution")
        out["plan"] = {**p, "turns": solution.split(), "edge_set": EDGE_TAG, "counts": counts(p["steps"])}
        out["action"], out["reason"] = PLAN, "planned_from_reading"
        return out

    def plan_bytes(self, raw: bytes, solution: str) -> bytes:
        return RL.canonical(self.plan(raw, solution))


def main() -> int:
    planner = LongPlanner()
    for line in sys.stdin.buffer:
        job = json.loads(line)
        sys.stdout.buffer.write(planner.plan_bytes(job["reading"].encode(), job["solution"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
