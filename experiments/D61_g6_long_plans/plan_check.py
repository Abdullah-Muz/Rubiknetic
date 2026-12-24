"""D61: independent check of a long plan (DEVELOPMENT; UNSCORED; 2026-12-24).

``check(plan)`` returns a list of problems ([] = none). It imports neither the planner (D28 ``planner.py``), nor its graph (D22 ``graph.py``), nor D59,
nor ``long_planner`` (only the fixed hashes and names of ``pinned_files.py``); it reads the committed DATA files ``reach.json`` (which grasps, handoffs and turns passed the static collision and reach check),
``graph.json`` (the tour that was executed) and ``coverage_coax_L6.json`` (ranked extra edges). So it finds errors of the search and of the bookkeeping,
but not errors in those data. ``files``: their SHA-256 (line ends as LF).

1. ``follow``: step by step, which arm holds the cube, in which grasp (world), and how the cube is turned in the world. The face that a turn step moves is
   worked out from the cube's orientation and the side on which the turning arm grips, NOT read from the step; then it is compared with the step's move.
   Matrices are compared as they stand, nothing is rounded.
2. The statements beside the steps: ``hold`` (c1 only: P-211 limits G4 to one-layer receives), ``edge_set``, ``counts``, ``cost``, ``unrun_edges`` are worked
   out again from the steps. Plan and steps have exactly the known fields.
3. ``least_cost``: an own search for the cheapest plan (handoffs first, then carries) over the allowed steps. A plan that costs more has needless steps.

``turned_faces`` gives the moves worked out from the geometry, so that a cube model can be turned with them.
"""
from __future__ import annotations

import hashlib
import heapq
import json
from pathlib import Path

import numpy as np

from pinned_files import edge_set_name

REPO = Path(__file__).resolve().parents[2]
REACH = REPO / "experiments/D22_face_reach/results/reach.json"
COVERAGE = REPO / "experiments/D28_g4_planner/results/coverage_coax_L6.json"
TOUR = REPO / "experiments/D22_face_reach/results/graph.json"
HOLD = "c1"
PLAN_FIELDS = {"start_grasp", "already_done", "cost", "steps", "unrun_edges", "turns", "edge_set", "counts", "hold"}
STEP_FIELDS = {"handoff": {"kind", "edge"}, "turn": {"kind", "edge", "move", "face_dir", "orientation"}, "reorient": {"kind", "edge", "to", "R_before", "R_after"}}

AXIS = {s + a: np.eye(3, dtype=int)["xyz".index(a)] * (1 if s == "+" else -1) for s in "+-" for a in "xyz"}
FACE = {"U": "+z", "D": "-z", "R": "+x", "L": "-x", "F": "-y", "B": "+y"}         # cube frame, cube_logic/notation.py
SUFFIX = {"": 1, "2": 2, "'": 3}
START = "COAX-p97:n-x:y+y"
START_R = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])                             # cube -> world at the G2 pose: U = +x, B = +z, R = +y
VIEW2 = "COAX-p97:n+z:y-y"
TIPS = {"A": "p97", "B": "c1"}                                                    # which finger pads each arm carries


def file_sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def rotation(m) -> np.ndarray | None:
    """The matrix as whole numbers if it is exactly one of the 24 turns of a cube, else None. Nothing is rounded."""
    try:
        a = np.array(m, float)
    except (TypeError, ValueError):
        return None
    if a.shape != (3, 3) or not np.isin(a, (-1.0, 0.0, 1.0)).all():
        return None
    a = a.astype(int)
    return a if np.array_equal(a @ a.T, np.eye(3, dtype=int)) and np.array_equal(np.cross(a[:, 0], a[:, 1]), a[:, 2]) else None


def name_of(R: np.ndarray) -> str:
    """Where the U and the B face point, in the planner's spelling."""
    side = lambda f: next(k for k, v in AXIS.items() if np.array_equal(R @ AXIS[FACE[f]], v))  # noqa: E731
    return f"U{side('U')}/B{side('B')}"


def _run_edges() -> set:
    """Read from the text of the committed tour: 'ARM holds ... [GRASP; ...'."""
    g = json.loads(TOUR.read_text(encoding="utf-8"))
    tour = next(r["tour"] for r in g["runs"] if (r["scenario"], r["families"]) == ("FIXED", "coax"))
    out, last = set(), None
    for s in tour:
        now = (s["state"][0], s["state"].split("[")[1].split(";")[0])
        if s["step"] == "handoff":
            out.add(("handoff", *last, *now))
        if s["step"] == "reorient":
            out.add(("reorient", now[0], last[1], now[1]))
        if s["turn"]:
            out |= {("turn", now[1], s["turn"]["turn_grasp"], q) for q in ((1, 2, 3) if s["step"] == "start" else (1,))}
        last = now
    return out


class PlanCheck:
    def __init__(self):
        r = json.loads(REACH.read_text(encoding="utf-8"))
        self.grasps = {g["id"]: g for g in r["grasps"]}
        self.handoffs = {(h["holder"], h["hold_grasp"], h["receiver"], h["recv_grasp"]) for h in r["handoffs"] if h["ok"] and h["scenario"] == "FIXED"}
        self.turns = {}
        for t in r["turns"]:
            if t["ok"]:
                self.turns.setdefault((t["holder"], t["hold_grasp"], t["turner"], t["turn_grasp"]), []).append(t)
        ranked = json.loads(COVERAGE.read_text(encoding="utf-8"))["greedy_order"]
        self.run = _run_edges()
        self.files = {p.relative_to(REPO).as_posix(): file_sha256(p) for p in (REACH, TOUR, COVERAGE)}
        self.allowed = self.run | {tuple(int(x) if x.isdigit() else x for x in ranked[k - 1][0]) for k in (1, 2, 3, 4, 7)}
        self.edge_set = edge_set_name(self.allowed)                               # from the edges themselves, not a label

    def _can_hold(self, arm: str, grasp: str) -> bool:
        g = self.grasps.get(grasp)
        return bool(g and g["kind"] == "COAX" and g["tip"] == TIPS[arm] and any(s["ok"] for s in g[f"solo_{arm}"]))

    def _moved_with(self, before: str, after: str, Q: np.ndarray) -> bool:
        """Turning the held cube by Q carries the grasp ``before`` onto ``after`` (all its direction vectors)."""
        a, b = self.grasps[before], self.grasps[after]
        return (a["kind"], a["tip"]) == (b["kind"], b["tip"]) and all(
            (a[k] is None) == (b[k] is None) and (a[k] is None or np.array_equal(Q @ AXIS[a[k]], AXIS[b[k]])) for k in ("n", "x", "y", "fe"))

    def follow(self, plan: dict) -> tuple[list, list]:
        """(problems, turns worked out from the geometry)."""
        bad, faces = [], []
        R, arm, grasp = START_R.copy(), "A", START
        done = plan["already_done"]
        if plan["start_grasp"] == VIEW2 and done:
            R, grasp = self._reorient(bad, "before the plan", done, R, arm, grasp)
        elif plan["start_grasp"] != START or done:
            bad.append("the start grasp does not fit what was done before")
        if grasp != plan["start_grasp"]:
            bad.append("the plan does not begin in the grasp it names")
        for i, s in enumerate(plan["steps"]):
            e, at = tuple(s["edge"]), f"step {i}"
            if e not in self.allowed:
                bad.append(f"{at}: edge {e} is not in the allowed set")
            if e[0] != s["kind"]:
                bad.append(f"{at}: kind and edge differ")
            if s["kind"] == "handoff":
                _, giver, g1, taker, g2 = e
                if (giver, g1) != (arm, grasp):
                    bad.append(f"{at}: {giver} gives from {g1}, but {arm} holds the cube in {grasp}")
                if giver == taker or e[1:] not in self.handoffs or not self._can_hold(taker, g2):
                    bad.append(f"{at}: this handoff did not pass the reach check")
                arm, grasp = taker, g2
            elif s["kind"] == "reorient":
                R, grasp = self._reorient(bad, at, s, R, arm, grasp)
            elif s["kind"] == "turn":
                _, g1, g2, q = e
                if (arm, g1) != ("A", grasp):
                    bad.append(f"{at}: the cube is turned in {g1}, but {arm} holds it in {grasp}")
                ts = self.turns.get(("A", g1, "B", g2), [])
                if not ts or (q == 2 and not any(t["half_ok"] for t in ts)):
                    bad.append(f"{at}: this turn did not pass the reach check")
                side = self.grasps[g2]["n"]                              # the turning gripper comes in on this side of the cube
                if any(t["face_dir"] != side for t in ts) or s["face_dir"] != side:
                    bad.append(f"{at}: side of the turn")
                if self.grasps[g1]["n"] != {"+": "-", "-": "+"}[side[0]] + side[1]:
                    bad.append(f"{at}: the holding gripper is not on the opposite face")
                if s["orientation"] != name_of(R):
                    bad.append(f"{at}: the cube does not stand as the step says")
                face = next(f for f, n in FACE.items() if np.array_equal(R @ AXIS[n], AXIS[side]))
                move = face + next(x for x, n in SUFFIX.items() if n == q)
                faces.append(move)
                if move != s["move"]:
                    bad.append(f"{at}: the plan says {s['move']}, the geometry gives {move}")
            else:
                bad.append(f"{at}: unknown kind {s['kind']}")
        if faces != plan["turns"]:
            bad.append("the turns of the geometry are not the turns the plan names")
        return bad, faces

    def _reorient(self, bad: list, at: str, s: dict, R, arm: str, grasp: str):
        _, who, g1, g2 = s["edge"]
        R1, R2 = rotation(s["R_before"]), rotation(s["R_after"])
        if R1 is None or R2 is None:
            bad.append(f"{at}: a matrix is not a turn of the cube")
            return R, g2
        if (who, g1) != (arm, grasp):
            bad.append(f"{at}: {who} carries in {g1}, but {arm} holds the cube in {grasp}")
        if not np.array_equal(R1, R) or s["to"] != name_of(R2):
            bad.append(f"{at}: the cube does not stand as the step says")
        if g2 not in self.grasps or not self._can_hold(who, g2) or not self._moved_with(g1, g2, R2 @ R1.T):
            bad.append(f"{at}: the grasp after the carry does not follow from the cube's rotation")
        return R2, g2

    def _statements(self, plan: dict) -> list:
        """What the plan says about itself, against its steps."""
        e = [tuple(s["edge"]) for s in plan["steps"]]
        n = {"a_to_b": sum(x[:2] == ("handoff", "A") for x in e), "b_to_a": sum(x[:2] == ("handoff", "B") for x in e),
             "carry": sum(x[0] == "reorient" for x in e), "turn": sum(x[0] == "turn" for x in e)}
        cost = [n["a_to_b"] + n["b_to_a"], n["carry"]]
        want = {"hold": HOLD, "edge_set": self.edge_set, "counts": n, "cost": cost, "unrun_edges": [[str(v) for v in x] for x in e if x not in self.run]}
        bad = [f"{k}: the plan says {plan.get(k)!r}, not {v!r}" for k, v in want.items() if plan.get(k) != v]
        least = self.least_cost(plan["start_grasp"], plan["already_done"], plan["turns"])
        return bad if least == cost else [*bad, f"the cheapest plan has {least} handoffs and carries, this one {cost}"]

    def least_cost(self, start_grasp: str, done: dict | None, turns: list) -> list | None:
        """[handoffs, carries] of the cheapest plan for ``turns``, by a search of its own over the allowed steps; None if there is none."""
        R = START_R if done is None else rotation(done["R_after"])
        axes = lambda g: np.column_stack([AXIS[self.grasps[g][k]] for k in ("n", "x", "y")])  # noqa: E731
        here = lambda R: tuple(R.ravel().tolist())  # noqa: E731
        todo, best, no = [(0, 0, 0, 0, "A", start_grasp, here(R))], {}, 0
        while todo:
            h, c, _, i, arm, grasp, r = heapq.heappop(todo)
            if (i, arm, grasp, r) in best:
                continue
            best[i, arm, grasp, r] = True
            if i == len(turns):
                return [h, c]
            R = np.array(r).reshape(3, 3)
            for e in sorted(self.allowed, key=str):
                if e[0] == "handoff" and e[1:3] == (arm, grasp) and e[1:] in self.handoffs:
                    nxt = (h + 1, c, i, e[3], e[4], r)
                elif e[0] == "reorient" and e[1:3] == (arm, grasp):
                    nxt = (h, c + 1, i, arm, e[3], here(axes(e[3]) @ np.linalg.inv(axes(grasp)).round().astype(int) @ R))
                elif e[0] == "turn" and (arm, grasp) == ("A", e[1]) and np.array_equal(R @ AXIS[FACE[turns[i][0]]], AXIS[self.grasps[e[2]]["n"]]) \
                        and SUFFIX[turns[i][1:]] == e[3]:
                    nxt = (h, c, i + 1, arm, grasp, r)
                else:
                    continue
                no += 1
                heapq.heappush(todo, (*nxt[:2], no, *nxt[2:]))
        return None

    @staticmethod
    def _fields(plan: dict) -> list:
        """Nothing missing and nothing that does not belong there."""
        done = [("before the plan", plan["already_done"])] if plan.get("already_done") else []
        return ([] if set(plan) == PLAN_FIELDS else [f"fields of the plan: {sorted(set(plan) ^ PLAN_FIELDS)}"]) + [
            f"{at}: fields {sorted(set(s) ^ STEP_FIELDS.get(s['kind'], set()))}" for at, s in [*done, *((f"step {i}", s) for i, s in enumerate(plan["steps"]))] if set(s) != STEP_FIELDS.get(s["kind"])]

    def check(self, plan: dict) -> list:
        return self._fields(plan) + self.follow(plan)[0] + self._statements(plan)

    def turned_faces(self, plan: dict) -> list:
        return self.follow(plan)[1]
