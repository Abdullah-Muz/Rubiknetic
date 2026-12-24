"""D61: from G6's reading record to what ``g6_camera_g5.plan_from_reading`` has to return (DEVELOPMENT; UNSCORED; NOT CONNECTED; 2026-12-24).

  side = ReadingToPlan(solve_reading, short_limit, long_limit)
  result = side.plan_from_reading(reading)          # reading: the bytes of G6's ``reading.json``

``solve_reading`` is handed over, not imported or copied: ``rubiknetic.g6.reading_solver.solve_reading`` of branch ``g6-offline-tools``, called as
``solve_reading(state, short_limit, long_limit)``; its answer must have ``to_record()``. The limits have no default, they are not registered yet.

G6's record is {"schema", "pictures", "fields", "raw"}: ``raw`` is the logged reading of D59, ``fields`` the same state in G6's cube format. The wrapper takes the
logged reading, works ``fields`` out again and compares. Order of the stops, each with its own reason, the solver asked only after all up to cube_read_as_solved:

  planner_files_changed                                      a file of the planner is not the pinned one (``long_planner``)
  malformed_g6_record / malformed_reading / state_unknown    nothing that can be planned from
  fields_differ_from_logged_reading                          the two halves of the record do not say the same
  start_after_second_view_not_supported                      the plan would begin in another grasp than the compiler (W-14)
  cube_read_as_solved
  no_solution_within_limit                                   the solver's own answer
  any reason of ``long_planner``                             among them solution_does_not_solve_reading, no_plan, plan_check_failed

The result has the names G6 reads (``action``, ``reason``, ``solver.solution``, ``plan``) and two hashes with different names: ``g6_reading_sha256`` (the bytes that came
in) and ``logged_reading_sha256`` (the logged reading inside). ``solver`` is the solver's full record with both limits, also if the planner stops afterwards, so G6 does
not take a planner's stop for "no solution". An error of the solver itself is not turned into a stop: it ends the process.
Whoever runs this must count ANY error after the reading, MemoryError and OSError too, as a failed solve and never read or plan again (review finding F7).
"""
from __future__ import annotations

import json

import long_planner as LP                                            # puts D59 on the path
import reading_log as RL

from rubiknetic.perception.g6_adapter import cubie_from_record

SCHEMA = "d61-g6-plan-from-reading-v1"
G6_SCHEMA, G6_FIELDS = "g6-start-reading-v1", {"schema", "pictures", "fields", "raw"}


class ReadingToPlan:
    def __init__(self, solve_reading, short_limit: int, long_limit: int, planner: LP.LongPlanner | None = None):
        self.solve_reading, self.limits = solve_reading, (short_limit, long_limit)
        self.planner = planner if planner is not None else LP.LongPlanner()

    def plan_from_reading(self, reading: bytes) -> dict:
        out = {"schema": SCHEMA, "g6_reading_sha256": RL.sha256(reading), "logged_reading_sha256": None, "action": LP.SAFE_STOP, "reason": "", "used": None,
               "read_state": None, "solver": {"solution": None}, "plan": None, "compiled": LP.NOT_COMPILED, "files": dict(self.planner.files)}

        def stop(why: str) -> dict:
            out["reason"] = why
            return out

        if self.planner.changed:                                     # the planner's own stop, before the solver is asked
            return stop(self.planner.plan(b"", "")["reason"])
        try:
            g6 = json.loads(reading)
            whole = isinstance(g6, dict) and set(g6) == G6_FIELDS and g6["schema"] == G6_SCHEMA and RL.canonical(g6) == reading
        except (ValueError, RecursionError):
            whole = False
        if not whole:                                                # one fixed form; a field given twice does not survive writing it out again
            return stop("malformed_g6_record")
        raw = RL.canonical(g6["raw"])
        out["logged_reading_sha256"] = RL.sha256(raw)
        try:
            d = RL.parse(raw)
        except RL.ReadingError as e:
            return stop(f"malformed_reading: {e}")
        c = RL.choose(d)
        if c.state is None:
            return stop(f"state_unknown: {c.reason}")
        if g6["fields"] != c.gate.record_fields():
            return stop("fields_differ_from_logged_reading")
        out["used"], out["read_state"] = c.used, c.state
        if d["grasp"] != RL.START_GRASP:
            return stop("start_after_second_view_not_supported")
        cube = cubie_from_record(c.gate.require_known())
        if cube.is_solved():
            return stop("cube_read_as_solved")
        rec = self.solve_reading(cube, *self.limits).to_record()
        out["solver"] = {**rec, "short_limit": self.limits[0], "long_limit": self.limits[1]}
        if rec["solution"] is None:
            return stop("no_solution_within_limit")
        r = self.planner.plan(raw, rec["solution"])
        out.update({k: r[k] for k in ("action", "reason", "plan", "compiled", "files")})
        return out
