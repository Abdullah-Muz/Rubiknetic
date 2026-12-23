"""D59 W-11: read-only access to the G4-frozen planner (DEVELOPMENT; UNSCORED; 2026-12-22).

``experiments/D28_g4_planner/planner.py`` and ``experiments/D22_face_reach/graph.py`` are under G4 FROZEN_PATHS. They are
loaded from source, unchanged and unpatched, with bytecode writing off. Neither imports MuJoCo (``FACT``, checked by test).
The compiler (``compile.py``) does import MuJoCo, so it is reached only through ``Compiler`` below, which has no
implementation here: every plan carries ``NOT_COMPILED``.

Edge set (``ASSUMPTION``: G5 uses the same one): the G4 round-2 set, i.e. the 12 run edges plus greedy ranks 1-4 and 7
(``compile_batch --k 8 --exclude-ranks 5,6,8``). The rule is written out here because ``compile_batch.py`` imports MuJoCo.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Protocol

REPO = Path(__file__).resolve().parents[2]
PLANNER = REPO / "experiments/D28_g4_planner/planner.py"
GRAPH = REPO / "experiments/D22_face_reach/graph.py"
REACH = REPO / "experiments/D22_face_reach/results/reach.json"
RUN_GRAPH = REPO / "experiments/D22_face_reach/results/graph.json"
COVERAGE = REPO / "experiments/D28_g4_planner/results/coverage_coax_L6.json"
FILES = (PLANNER, GRAPH, REACH, RUN_GRAPH, COVERAGE)
EDGE_K, EDGE_EXCLUDED = 8, (5, 6, 8)
EDGE_TAG = "k8-x568"
NOT_COMPILED = "NOT_COMPILED"


class Compiler(Protocol):
    """The missing step (needs MuJoCo kinematics; frozen ``compile.py``). ``compile`` gets a PLAN result of
    ``camera_planner`` and returns executable operations or None. It must not read anything else."""

    def compile(self, plan_result: dict) -> dict | None: ...


def file_sha256(p: Path) -> str:
    """SHA-256 with LF line ends, so that a Windows and a Linux checkout give the same value."""
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _load_planner_module():
    name = "d59_ro_d28_planner"
    if name in sys.modules:
        return sys.modules[name]
    prev, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(name, str(PLANNER))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    finally:
        sys.dont_write_bytecode = prev
    return mod


class FrozenPlanner:
    """All files are read in ``__init__``; ``plan`` opens nothing."""

    def __init__(self):
        self._mod = _load_planner_module()
        self._B, self._G, self._start = self._mod.load("coax")
        self.run_edges = self._mod.run_edges()
        order = json.loads(COVERAGE.read_text(encoding="utf-8"))["greedy_order"]
        extra = {tuple(int(x) if x.isdigit() else x for x in e)
                 for rank, (e, _) in enumerate(order[:EDGE_K], 1) if rank not in EDGE_EXCLUDED}
        self.allowed = self.run_edges | extra
        self.starts = {}                                     # {grasp of arm A at the cube: (planner state, reorientation already executed)}
        self._add_starts()
        self.files = {p.relative_to(REPO).as_posix(): file_sha256(p) for p in FILES}

    def _add_starts(self) -> None:
        """The standard start, and every grasp that one allowed reorientation reaches from it (view 2)."""
        m, B = self._mod, self._B
        gid = lambda s: B["lut"][s[2]][s[1]]  # noqa: E731
        self.starts[gid(self._start)] = (self._start, None)
        for _, how, s2 in m.GR.neighbours(B, self._G, self._start):
            e = m.edge_key(B, self._start, how, s2)
            if how[0] == "reorient" and e in self.allowed:
                if gid(s2) in self.starts:
                    raise RuntimeError("two reorientations end in the same grasp: the grasp would not fix the start")
                self.starts[gid(s2)] = (s2, {"kind": "reorient", "edge": list(e), "to": m.GR.oname(B["rots"][s2[2]]),
                                             "R_before": B["rots"][self._start[2]].tolist(), "R_after": B["rots"][s2[2]].tolist()})

    def plan(self, moves, grasp: str) -> dict | None:
        """Least-cost plan for a list of ``Move`` from the grasp that arm A holds; None if there is none or the grasp is no start.
        ``already_done``: the reorientation for view 2. A compiler that begins at the standard grasp must put it first and not repeat it."""
        if grasp not in self.starts:
            return None
        start, done = self.starts[grasp]
        p = self._mod.plan(self._B, self._G, start, list(moves), allowed=self.allowed)
        if p is None:
            return None
        return {"start_grasp": grasp, "already_done": done, "cost": list(p["cost"]), "steps": json.loads(json.dumps(p["steps"])),
                "unrun_edges": [list(map(str, s["edge"])) for s in p["steps"] if s["edge"] not in self.run_edges]}
