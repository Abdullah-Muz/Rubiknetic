"""STAND-INS for G5's whole path (tests only; 2027-01-01): a planner, a compiler and a robot. No MuJoCo, no physics, and **neither G4's planner nor its compiler**.

``route``      a small search of its own over the hand-overs, carries and turns that occur in the 132 stored plans of ``D28_g4_planner/results/compiled`` (written down below as a table). It makes rows of steps
               in the layout of G4's plans, which begin in the start grasp and, with ``home``, end there. It knows nothing of reach, costs or times: nothing about real plans follows from it
``Planner``    in the place of ``planner_adapter.FrozenPlanner``
``operations`` in the place of the compiler: the toy's operations (D63 ``toy_world.py``) with the hand directions that the steps mean, so that the aiming rule can be worked out
``Toy``        G4's own text of the tour with a pause, on the toy
``Quick``      a tour that only walks through its list; the pause in it is D63's real one. For many tours
"""
from __future__ import annotations

import heapq
import json
import sys
import types
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parents[1]
for p in (HERE, HERE.parent, EXPERIMENTS / "D63_pausing_tour"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import pause as P  # noqa: E402
import pausing_source as S  # noqa: E402
import toy_world as W  # noqa: E402
import whereabouts as WA  # noqa: E402

X, Y, YM, Z = "COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z", "COAX-p97:n-y:y+z", "COAX-p97:n+z:y-y"                  # arm A's grasps
BY, BZ = "COAX-c1:n+x:y+y", "COAX-c1:n+x:y+z"                                                                 # arm B's
TO_B, TO_A = {X: BY, Y: BY, Z: BZ}, {BY: (Y, YM), BZ: (X,)}
CARRIES = {X: (Z, Y), Y: (X,), YM: (Z, X)}
TURNS = {X: ("+x", "COAX-c1:n+x:y+y"), Y: ("-y", "COAX-c1:n-y:y+x"), YM: ("+y", "COAX-c1:n+y:y+x")}
AXES = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}
QUARTERS = {"": 1, "2": 2, "'": 3}


def hand(grasp: str) -> np.ndarray:
    """Arm A's hand in the room: across the pads, the pads' normal, the approach (against the normal of the face it holds)."""
    n, y = (np.array(AXES[x[1:]]) for x in grasp.split(":")[1:])
    return np.column_stack([np.cross(y, -n), y, -n])


def _carry(R: tuple, a: str, b: str) -> tuple:
    return tuple(tuple(int(x) for x in row) for row in hand(b) @ hand(a).T @ np.array(R))


def _lies(R: tuple, face: str) -> tuple:
    return tuple(int(x) for x in np.array(R) @ np.array(WA.FACE[face]))


@lru_cache(maxsize=None)
def _search(moves: tuple, start: str, R0: tuple, home: bool) -> str | None:
    first = ("A", start, R0, "y", 0, 0)
    best, before, todo, n = {first: 0}, {}, [(0, 0, first)], 0
    while todo:
        cost, _, node = heapq.heappop(todo)
        holder, g, R, pads, roll, i = node
        if cost > best[node]:
            continue
        if i == len(moves) and (not home or (holder, g, R, roll) == ("A", X, WA.START_R, 0)):
            steps = []
            while node in before:
                node, s = before[node]
                steps.append(s)
            return json.dumps(steps[::-1])
        nxt = []
        if holder == "B":
            nxt += [(1, ("A", a, R, pads, roll, i), {"kind": "handoff", "edge": ["handoff", "B", g, "A", a]}) for a in TO_A[g]]
        else:
            if i < len(moves) and g in TURNS and _lies(R, moves[i][0]) == AXES[TURNS[g][0]]:
                nxt.append((0, ("A", g, R, "y", 0, i + 1), {"kind": "turn", "move": moves[i], "edge": ["turn", g, TURNS[g][1], QUARTERS[moves[i][1:]]], "face_dir": TURNS[g][0]}))
            if g in TO_B:
                axis = TO_B[g][-1]
                nxt.append((1, ("B", TO_B[g], R, axis, roll + 90 * (axis != pads), i), {"kind": "handoff", "edge": ["handoff", "A", g, "B", TO_B[g]]}))
            for b in CARRIES.get(g, ()):
                new = _carry(R, g, b)
                nxt.append((3, ("A", b, new, pads, roll, i), {"kind": "reorient", "edge": ["reorient", "A", g, b], "R_before": [list(map(float, r)) for r in R], "R_after": [list(map(float, r)) for r in new]}))
        for w, new, s in nxt:
            if new[4] + 90 * (new[3] != "y") <= 180 and cost + w < best.get(new, 1 << 30):                    # as the limit of arm B's last joint, a turn on y pads included
                best[new], before[new], n = cost + w, (node, s), n + 1
                heapq.heappush(todo, (cost + w, n, new))
    return None


def route(moves, start: str = X, home: bool = False) -> list | None:
    """The steps for these turns; None if there are none. From the grasp of the second view: after the carry that brought the cube there."""
    got = _search(tuple(map(str, moves)), start, WA.START_R if start == X else _carry(WA.START_R, X, start), home)
    return None if got is None else json.loads(got)


class Planner:
    """The interface of ``FrozenPlanner``. ``files``: nothing of G4 is behind it."""

    def __init__(self):
        self.files, self.starts = {}, {X: None, Z: SECOND_VIEW}

    def plan(self, moves, grasp: str) -> dict | None:
        if grasp not in self.starts or (steps := route(moves, grasp)) is None:
            return None
        kinds = [s["kind"] for s in steps]
        return {"start_grasp": grasp, "already_done": self.starts[grasp], "cost": [kinds.count("handoff"), kinds.count("reorient")], "steps": steps, "unrun_edges": []}


SECOND_VIEW = {"kind": "reorient", "edge": ["reorient", "A", X, Z], "R_before": [list(map(float, r)) for r in WA.START_R], "R_after": [list(map(float, r)) for r in _carry(WA.START_R, X, Z)]}


def operations(steps: list) -> list:
    """Every part begins and ends with the toy's arm A in its start posture."""
    if not steps:
        return []
    ops = W.compiled(steps)["ops"]
    for s, o in zip(steps, ops, strict=True):
        if o["op"] == "carry":
            o["plan"]["Qc"] = (np.array(s["R_after"]) @ np.array(s["R_before"]).T).tolist()
        elif o["op"] == "a_receive":
            o["plan"]["chosen"]["R_grasp"] = o["nomA"]["R"] = hand(o["A_gid"]).astype(float).tolist()
    return ops


def first_plan(hidden: str) -> bytes:
    """The file of a tour's hidden part: the turns, the way back into the start grasp, a pause."""
    steps = route(hidden.split(), home=True)
    return json.dumps({"meta": {"moves": hidden}, "ops": [*operations(steps), P.pause_op(W.QA0)], "steps": steps, "fail": None}).encode()


# ---- the robot's side: what ``tour_worker.py`` asks for ---------------------------------------------------------------------------------------------------------------------------
class Toy:
    """G4's own text on the toy: a few seconds for each tour."""

    def __init__(self, job: dict):
        self.ho, _ = W.modules()
        self.arm = None

    def load(self):
        return S.load(self.ho)

    def state_of(self, arm, h) -> dict:
        self.arm = arm
        return {**P.physics_state(arm.d, W.DATA), **P.controller_state(arm, h)}

    def globals_of(self) -> dict:
        return {"K_P": self.ho.TA.K_P, "OPEN_MIDTURN": self.ho.TA.OPEN_MIDTURN, "callback": [id(x) for x in W.CALLBACK], "phases": len(self.ho.PHASES)}

    def scene(self) -> dict:
        """For the side that makes the pictures."""
        from rubiknetic.perception.facelets import from_geometric
        return {"state": "".join(from_geometric(self.arm.ro.cube))}

    def close(self) -> None:
        pass


class Quick(Toy):
    """``job["world_args"]``: {"stop_after": number of operations after which the tour is ended, or null, "stop_reason" and "stop_state": by whom; "trouble": [operation, what]}: what happens when that operation begins."""

    def __init__(self, job: dict):
        super().__init__(job)
        self.job, self.more = job, job.get("world_args") or {}

    def load(self):
        mod = types.ModuleType("quick_tour")
        mod.HO, mod.PAUSE, mod.PROGRAM = self.ho, None, S.program(S.pausing(S.original()))
        mod.scored_tour = lambda **how: self.fly(mod, **how)
        return mod

    def fly(self, mod, seed, hold, plan_path, fault=None, fault_op=None):
        sys.path.insert(0, str(EXPERIMENTS / "D28_g4_planner"))
        import aim as AM
        from rubiknetic.cube_logic import parse
        ops = json.loads(Path(plan_path).read_bytes())["ops"]
        arm = W.ToyArm()
        mon = types.SimpleNamespace(h=None, export=lambda: {"x": np.zeros(3)})
        h = types.SimpleNamespace(arm=arm, k=0, trace=[], mon=mon)
        real = lambda: [o for o in ops if o["op"] != "pause"]  # noqa: E731
        text = lambda o: o["op"] + (":" + o["move"] if o["op"] == "turn" else "")  # noqa: E731
        rec = {"seed": seed, "hold": hold, "program": mod.PROGRAM, "online_rules": {"aim": AM.NUMBERS_SHA256}, "pauses": [], "ops": [text(o) for o in ops], "aim": AM.angles(real())[1], "turn_logs": {}, "safe_stop": None, "ops_completed": 0}
        i, k, more, end, trouble = 0, 0, 0, self.more.get("stop_after"), self.more.get("trouble") or [None, None]
        while i < len(ops):
            o = ops[i]
            if o["op"] == "pause":
                if not mod.PAUSE.resume(ops, i, rec, arm, h):
                    rec["safe_stop"] = {"k": k, "op": i, "reason": mod.PAUSE.refused, "t": float(arm.d.time), "state": "KNOWN", "holder": mod.PAUSE.holder}
                    break
                rec["aim"] = AM.angles(real())[1]
                continue
            if i == end:
                break
            if i == trouble[0]:
                TROUBLE[trouble[1]](self.job)
            arm.step(1)
            h.k, h.trace = h.k + 1, [*h.trace, [float(arm.d.time), float(arm.d.chaos)]]
            if o["op"] in ("a_receive", "b_receive"):
                k, more = k + 1, 0
            elif o["op"] == "turn":
                rec["turn_logs"][f"t{k}" + "+" * more] = {"face": o["move"]}
                arm.ro.cube, more = arm.ro.cube.apply(parse(o["move"])[0]), more + 1
            i += 1
            rec["ops_completed"] = i
        if i == end and rec["safe_stop"] is None:            # also behind the last operation
            rec["safe_stop"] = {"k": k, "op": i, "reason": self.more["stop_reason"], "t": float(arm.d.time), "state": self.more["stop_state"], "holder": "A"}
        return rec, {"trace": {"tr": np.array(h.trace)}, "signals": mon.export()}


def _raise(e):
    raise e


def _fly_on(job, seconds_per_part=0.0):
    """Goes on "flying" for a minute; the file beside the run tells the test that it has begun, and by whom. Saving a part then takes ``seconds_per_part``."""
    import os
    import time
    os.fsync = lambda fd: time.sleep(seconds_per_part)
    f = Path(job["run"]).with_name("flying")
    f.with_suffix(".new").write_text(str(os.getpid()))
    os.replace(f.with_suffix(".new"), f)
    time.sleep(60)


def _full(job):
    import os
    os.fsync = lambda fd: _raise(OSError(28, "No space left on device"))
    raise ValueError("first")


TROUBLE = {"error": lambda job: _raise(ValueError("made up")), "memory": lambda job: _raise(MemoryError("made up")), "disk": lambda job: _raise(OSError(28, "No space left on device")), "full": _full,
           "long": _fly_on, "slow": lambda job: _fly_on(job, 2.0)}
