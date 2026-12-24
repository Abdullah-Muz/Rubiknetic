"""D61: independent check of a long plan (DEVELOPMENT; UNSCORED; 2026-12-24).

``check(plan)`` follows a plan step by step and returns a list of problems ([] = none). It imports neither the planner (D28 ``planner.py``), nor its graph
(D22 ``graph.py``), nor D59, nor ``long_planner``; it reads the committed DATA files ``reach.json`` (which grasps, handoffs and turns passed the
static collision and reach check), ``graph.json`` (the tour that was executed) and ``coverage_coax_L6.json`` (ranked extra edges). So it finds errors of the
search and of the bookkeeping, but not errors in those data.

What is followed: which arm holds the cube, in which grasp (world), and how the cube is turned in the world. The face that a turn step moves is worked
out from the cube's orientation and the side on which the turning arm grips, NOT read from the step; then it is compared with the step's move.
``turned_faces`` gives the moves worked out this way, so that a cube model can be turned with them.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
REACH = REPO / "experiments/D22_face_reach/results/reach.json"
COVERAGE = REPO / "experiments/D28_g4_planner/results/coverage_coax_L6.json"

AXIS = {s + a: np.eye(3, dtype=int)["xyz".index(a)] * (1 if s == "+" else -1) for s in "+-" for a in "xyz"}
FACE = {"U": "+z", "D": "-z", "R": "+x", "L": "-x", "F": "-y", "B": "+y"}         # cube frame, cube_logic/notation.py
SUFFIX = {"": 1, "2": 2, "'": 3}
START = "COAX-p97:n-x:y+y"
START_R = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])                             # cube -> world at the G2 pose: U = +x, B = +z, R = +y
VIEW2 = "COAX-p97:n+z:y-y"
TIPS = {"A": "p97", "B": "c1"}                                                    # which finger pads each arm carries


def _run_edges() -> set:
    """Read from the text of the committed tour: 'ARM holds ... [GRASP; ...'."""
    g = json.loads((REPO / "experiments/D22_face_reach/results/graph.json").read_text(encoding="utf-8"))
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
        self.allowed = _run_edges() | {tuple(int(x) if x.isdigit() else x for x in ranked[k - 1][0]) for k in (1, 2, 3, 4, 7)}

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
        R1, R2 = np.array(s["R_before"]).round().astype(int), np.array(s["R_after"]).round().astype(int)
        if (who, g1) != (arm, grasp):
            bad.append(f"{at}: {who} carries in {g1}, but {arm} holds the cube in {grasp}")
        if not np.array_equal(R1, R):
            bad.append(f"{at}: the cube does not stand as the step says")
        if not np.array_equal(R2 @ R2.T, np.eye(3, dtype=int)) or round(np.linalg.det(R2)) != 1:
            bad.append(f"{at}: not a rotation")
        if g2 not in self.grasps or not self._can_hold(who, g2) or not self._moved_with(g1, g2, R2 @ R1.T):
            bad.append(f"{at}: the grasp after the carry does not follow from the cube's rotation")
        return R2, g2

    def check(self, plan: dict) -> list:
        return self.follow(plan)[0]

    def turned_faces(self, plan: dict) -> list:
        return self.follow(plan)[1]
