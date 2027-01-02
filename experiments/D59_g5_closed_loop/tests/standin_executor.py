"""STAND-IN for the executor of W-6 (tests only; 2027-01-01): D59's made-up letters, frames and monitor, and beside them a robot's tour that really pauses (D63's pause), reads and gets its plan.

What is real here: D63's ``pause.py``, ``keep.py`` and, with the world "Toy", G4's own text of the tour; D59's runner, witness, records, frames, both judges; the project's solver; the sealed process of reader and planner.
What is a stand-in: pictures, reader, planner, compiler, physics, the monitor's place in the robot's tour. **The monitor is not connected to the robot**: the letters are played first, and the robot is told afterwards
behind which operation the monitor ended the tour.
"""
from __future__ import annotations

import base64
import importlib
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parents[1]
sys.path[:0] = [p for p in (str(HERE), str(HERE.parent), str(EXPERIMENTS / "D63_pausing_tour")) if p not in sys.path]
import fake_loop_executor as F  # noqa: E402
import offline_list as OL  # noqa: E402
import robot_tour as RT  # noqa: E402
import standin_robot as SR  # noqa: E402
from rubiknetic.cube_logic import parse  # noqa: E402

PATHS = [HERE, EXPERIMENTS / "D63_pausing_tour", EXPERIMENTS / "D26_handoff_pilot"]
AIM = [EXPERIMENTS / "D28_g4_planner" / f for f in ("aim.py", "aim_numbers.json", "aim_numbers.sha256", "seq_tour.py", "turn_log.py")]


def think(request: bytes) -> bytes:
    """Reader, solver, planner and compiler. Runs in the sealed process: it gets the pictures and nothing else."""
    import camera_planner as CP
    import reading_log as RL
    from frame_store import image_sha256
    from frozen_reader import Picture
    q = json.loads(request)
    if q.get("first_call"):                                                                         # for tests: what a reader could try to do besides
        module, _, name = q["first_call"][0].partition(":")
        getattr(importlib.import_module(module), name)(*q["first_call"][1:])
    module, _, name = q["reader"].partition(":")
    reader = getattr(importlib.import_module(module), name)()
    if q["calibration"]:
        reader = reader.for_calibration(Path(q["calibration"]))
    reads = {}
    for v, cams in sorted(q["pictures"].items()):
        pics = {}
        for cam, im in cams.items():
            a = None if im is None else np.frombuffer(base64.b64decode(im["bytes"]), im["dtype"]).reshape(im["shape"])
            pics[cam] = None if a is None else Picture(a, image_sha256(a))
        reads[int(v)] = reader.read(pics, q["scene"])
    two = reads.get(2)
    reading = RL.canonical(RL.make("r0", reads[1].view, two.view if two else None, reader.fused(reads[1], two) if two else None))
    if q["second_view_next"] and RL.choose(RL.parse(reading)).state is None:                       # the first view was not enough: the carry that was compiled beforehand, and another pause
        plan = {"ops": [*SR.operations([SR.SECOND_VIEW]), SR.P.pause_op(SR.W.QA0)], "steps": [SR.SECOND_VIEW], "fail": None, "reading_sha256": RL.sha256(reading)}
        return json.dumps({"plan": plan, "reading": reading.decode(), "solver": None}).encode()
    result = CP.PlanFromReading(SR.Planner()).run(reading)
    if result["action"] != CP.PLAN:
        return json.dumps(None).encode()
    steps = result["plan"]["steps"]
    plan = {"ops": SR.operations(steps), "steps": steps, "fail": None, "reading_sha256": RL.sha256(reading)}
    return json.dumps({"plan": plan, "reading": reading.decode(), "solver": result["solver"]}).encode()


# what a curious reader could do first (``reaches_for``)
def opens(*path):
    with open(Path(*path), "rb") as f:
        f.read()


def swallows(*path):
    try:
        opens(*path)
    except OSError:
        pass


def lists(*path):
    os.listdir(Path(*path))


class Saw:
    """The frame store of the runner, which also keeps the delivered pictures of the first check for the robot's pause."""

    def __init__(self, store):
        self.store, self.first, self.scene = store, {}, None

    def __getattr__(self, name):
        return getattr(self.store, name)

    def new_check(self, time, scene, truth=None):
        self.scene = scene if self.scene is None else self.scene
        return self.store.new_check(time, scene, truth)

    def frame(self, view, camera, *a, **k):
        im, sha = self.store.frame(view, camera, *a, **k)
        if self.store.k == 0:
            self.first.setdefault(view, {})[camera] = im
        return im, sha

    def no_frame(self, view, camera, *a):
        if self.store.k == 0:
            self.first.setdefault(view, {})[camera] = None
        self.store.no_frame(view, camera, *a)


class PausingExecutor(F.FakeLoopExecutor):
    """``world``: "Quick" or "Toy"; ``processes``: worker and reader in processes of their own, as with a real robot, or all in this one (for the many tours of older tests). ``tamper(tid, given)`` changes what comes out of
    a pause; ``trouble``: {tid: [operation, what]} of ``Quick``; ``reaches_for``: {tid: [module:function, arguments]}: what the reader of that tour does first."""
    name = "STAND-IN for the pausing executor (made-up tours)"
    reader_name = "fake_frames:FakeReader"

    def __init__(self, planner, *, world="Quick", processes=True, tamper=None, trouble=None, reaches_for=None, seconds=60.0, fly=None, **kw):
        super().__init__(planner, **kw)
        self.world, self.processes, self.tamper, self.trouble, self.reaches_for, self.seconds = world, processes, tamper or (lambda tid, g: g), trouble or {}, reaches_for or {}, seconds
        self.place, self.questions, self.fly = None, [], fly or (RT.fly if processes else fly_here)

    def open_tour(self, place) -> None:
        self.place = place

    def open_frames(self, store) -> None:
        self.saw = Saw(store)
        super().open_frames(self.saw)

    def run_tour(self, t: dict, hidden: str) -> dict:
        place, self.place = self.place, None
        body = super().run_tour(t, hidden)
        self.state = OL.facelets_after(parse(hidden))
        self.ended_at_the_start = body["runtime"]["points"][-1]["kind"] == "start"
        first = SR.route(hidden.split(), home=True)
        job = {"world": f"standin_robot:{self.world}", "paths": [str(p) for p in PATHS], "seed": 28163 if t["seed"] is None else t["seed"], "hold": "c1", "seconds": self.seconds,
               "world_args": {"stop_after": self.stop_after(body["runtime"], len(first) + (len(self.saw.first) > 1)), "trouble": self.trouble.get(t["tid"]), **self.stopped_by(body["runtime"])}}
        return {**body, "robot": self.fly(place, job, lambda x: self.answer(t, place, x))}

    @staticmethod
    def stopped_by(rt: dict) -> dict:
        """What the real executor has to hand to the robot: whose stop it is. The robot's own signal goes first."""
        own = {code: text for text, code in reversed(RT.SIGNALS.items())}
        return {"stop_reason": own[rt["robot_stop"]["reason"]] if rt["robot_stop"] else RT.CAMERA_STOP, "stop_state": "UNKNOWN" if rt["robot_stop"] else rt["points"][-1]["state"]}

    @staticmethod
    def stop_after(rt: dict, n: int) -> int | None:
        p = rt["points"][-1]
        if rt["end"]["how"] == "PLAN_END" or p["step"] is None:
            return None
        return n + p["step"] + (p["kind"] != "pre_turn")

    def answer(self, t: dict, place, x: dict):
        """Simulation side first: the cube that the robot holds must be the one in the pictures. Then the sealed side, which is told the pictures only."""
        self.questions.append(x)
        if x["scene"]["state"] != self.state:
            raise RuntimeError("the robot's cube is not the one that the cameras saw")
        if self.ended_at_the_start and x["ask"] >= len(self.saw.first):                              # the monitor said so at the first look, plan or not
            return None
        views = {v: cams for v, cams in self.saw.first.items() if v <= x["ask"]}                     # the second view exists only after the carry
        pictures = {v: {c: None if im is None else {"bytes": base64.b64encode(np.ascontiguousarray(im).tobytes()).decode(), "dtype": str(im.dtype), "shape": list(im.shape)} for c, im in cams.items()} for v, cams in views.items()}
        request = json.dumps({"pictures": pictures, "scene": self.saw.scene, "second_view_next": len(views) < len(self.saw.first), "reader": self.reader_name, "calibration": t.get("calibration"), "first_call": self.reaches_for.get(t["tid"])}).encode()
        if self.processes:
            import sealed
            raw = sealed.call("standin_executor:think", request, hidden=place.hidden, paths=PATHS, files=[*AIM, *([t["calibration"]] if t.get("calibration") else [])], seconds=x["seconds"])
        else:
            raw = think(request)
        got = json.loads(raw)
        return self.tamper(t["tid"], None if got is None else {**got, "reading": got["reading"].encode()})


def plans(folder: Path, trials: list[dict]) -> dict:
    """Writes the plans of the hidden parts; {tid: {"file", "sha256"}}."""
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for t in trials:
        raw = SR.first_plan(t["hidden"])
        (folder / f"{t['tid']}.plan.json").write_bytes(raw)
        out[t["tid"]] = {"file": f"{t['tid']}.plan.json", "sha256": RT.sha(raw)}
    return out


def fly_here(place, job: dict, answer, log=lambda s: None) -> dict:
    """``robot_tour.fly`` without a process: for the many tours of tests that are about something else."""
    import tour_worker as TW
    raw, box, n = Path(place.plan).read_bytes(), [], [0]
    place.tour.mkdir(parents=True)
    RT.write_new(place.tour / RT.PLAN, raw)

    def send(x):
        n[0] += 1
        box.append(RT.reply(place, n[0], x, answer, log))
    x = TW.fly({**job, "tid": place.tid, "run": str(place.run), "kept": str(place.kept), "tour": str(place.tour), "plan_path": str(place.tour / RT.PLAN)}, send, lambda: box.pop(0))
    if "broken" in x:
        raise RT.Broken(x["broken"], x["interruption"], RT.short(x["kept"]))
    return {"files": {**x["done"], RT.PLAN: RT.sha(raw)}}
