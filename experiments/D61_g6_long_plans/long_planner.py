"""D61: from one logged camera reading and a solution of 1 to 20 turns to a robot plan (DEVELOPMENT; UNSCORED; NOT IN FORCE; 2026-12-24).

``LongPlanner.plan(raw, solution, hold="c1")``: ``raw`` = bytes of one logged reading (D59 ``reading_log``), ``solution`` = move string as
``cube_logic.to_string`` writes it, ``hold`` = how deep arm B grips when it receives the cube. Only c1 is planned: G4 covers one-layer receives only (P-211).
Returns a dictionary:

  PLAN       the reading is KNOWN, the solution solves the state that was READ, the planner found a plan with exactly these turns, and the
             independent check (``plan_check.py``, no shared code) found nothing wrong with it
  SAFE_STOP  anything else, with a reason and no plan

It has no other input: no scramble, seed, trial name, clock, random number or environment value, and no solver. It does not know the true cube.
Before anything else the planner's five files are compared with fixed hashes (``pinned_files.py``); a changed or missing one is the stop ``planner_files_changed``.
``files`` names the planner's files and data with their SHA-256 (line ends as LF); the plan depends on them. A reading that is KNOWN but wrong gives a plan for the cube that was read; only somebody who knows the true cube can see that.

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

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parent / "D59_g5_closed_loop"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import reading_log as RL  # noqa: E402
from camera_planner import solution_solves  # noqa: E402
import pinned_files as PF  # noqa: E402
from plan_check import HOLD, PlanCheck  # noqa: E402
from planner_adapter import GRAPH, NOT_COMPILED, FrozenPlanner  # noqa: E402

from rubiknetic.cube_logic import parse, to_string  # noqa: E402

SCHEMA = "d61-g6-long-plan-v2"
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
    def __init__(self, planner=None, check=None):
        self.changed = PF.changed(PF.on_disk())                       # before anything of them is loaded or run
        if self.changed:
            self.planner, self.check, self.files, self.edge_set = None, None, PF.on_disk(), None
            return
        self.planner = planner if planner is not None else self._frozen()
        self.check = check if check is not None else PlanCheck()
        used = getattr(self.planner, "files", {})
        if any(used.get(k, v) != v for k, v in self.check.files.items()):
            raise RuntimeError("planner and check did not read the same data files")
        self.files = {**self.check.files, **used}
        self.edge_set = self.check.edge_set
        edges = getattr(self.planner, "allowed", self.check.allowed)
        self.changed = PF.changed(self.files) or ([] if self.edge_set == PF.edge_set_name(edges) and self.edge_set in PF.EDGE_SETS.values() else ["allowed steps"])

    @staticmethod
    def _frozen() -> FrozenPlanner:
        """The planner imports a module by the common name ``graph``. Another one that was loaded first would be used in its place: refused."""
        p = FrozenPlanner()
        used = getattr(p._mod.GR, "__file__", None)
        if used is None or Path(used).resolve() != GRAPH.resolve():
            raise RuntimeError(f"the planner did not get its own module 'graph' but {used}")
        return p

    def _problem(self, plan: dict) -> str | None:
        """The first thing the independent check finds, or None. A plan it cannot even follow is refused as well."""
        try:
            bad = self.check.check(plan)
        except Exception as e:  # noqa: BLE001
            return f"cannot be followed ({type(e).__name__})"
        return bad[0] if bad else None

    def plan(self, raw: bytes, solution: str, hold: str = HOLD) -> dict:
        out = {"schema": SCHEMA, "reading_id": None, "reading_sha256": RL.sha256(raw), "action": SAFE_STOP, "reason": "", "used": None,
               "read_state": None, "solver": {"solution": None}, "plan": None, "compiled": NOT_COMPILED, "files": dict(self.files)}

        def stop(why: str) -> dict:
            out["reason"] = why
            return out

        if self.changed:
            return stop(f"planner_files_changed: {', '.join(self.changed)}")
        if hold != HOLD:
            return stop("hold_not_covered_by_g4")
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
        plan = {**p, "turns": solution.split(), "edge_set": self.edge_set, "counts": counts(p["steps"]), "hold": HOLD}
        wrong = self._problem(plan)
        if wrong is not None:
            return stop(f"plan_check_failed: {wrong}")
        out["plan"] = plan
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
