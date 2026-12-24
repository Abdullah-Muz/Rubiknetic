"""D59 W-12: FAKE executor for S7 / S8b (tests only; revision 5, 2026-12-24). A cube of letters, no robot, no images, no physics.

It follows the steps of plan section 2.3: hidden turns, reading, planning (the real W-11 code), a check point after each handoff and
reorientation, before and after each turn, a final check. ``FakeEyes`` (simulation side) makes pictures, which are
saved (``frame_store``) before the made-up reader reads them; ``monitor`` decides at every check point and sees only the
runtime part of the point. Rates and behaviour are invented. Results made with this file say nothing about G5.

Faults (CF6 before the first reading, the others at the second planned turn): CF1 no turn; CF2 a quarter turn too much; CF3 the layer stays 25 degrees off; CF4 the cube slips
3 mm in the grip; CF5 the opposite layer turns; CF6 an undeclared 90 degree set-up rotation; CF7 all cameras fail; CF8 drop (robot stop).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from rubiknetic.cube_logic import parse
from rubiknetic.cube_logic.notation import OPPOSITE
from rubiknetic.perception.hypothesis import predict_after

import fake_frames as FF
import loop_records as LR
import offline_list as OL
import expected_slide as X
import reading_log as RL
from frame_store import NoStore, noise_keys
from frozen_reader import Picture

SOLVED = OL.facelets_after([])
QUARTERS = {"": 1, "2": 2, "'": 3}
SUFFIX = {1: "", 2: "2", 3: "'"}


READER = FF.FakeReader()


@dataclass
class Seen:
    """What the images of one check point allow the runtime side to know (made up)."""
    reading: dict
    layer_off: bool = False
    wrong_pose: bool = False
    no_camera: bool = False
    slip: str = "UNKNOWN"


class FakeEyes:
    """SIMULATION side: makes the pictures of a check point. ``unknown_at``: set of (tid, k) that the reader will not be able to read;
    ``wrong_at``: {(tid, k): state} that it will read as another KNOWN state; ``two_views``: tours whose first view is UNKNOWN and whose fused
    reading is KNOWN; ``through_layer``: (tid, k) read as KNOWN although a layer stands half turned."""

    shown = (0.0, 0.0)                    # the slip that the pictures of this check show: the made-up truth

    def __init__(self, unknown_at=(), wrong_at=None, two_views=(), through_layer=()):
        self.unknown_at, self.wrong_at = set(unknown_at), dict(wrong_at or {})
        self.two_views, self.through_layer = set(two_views), set(through_layer)

    def look(self, tid: str, k: int, state: str, w: dict) -> dict[int, dict]:
        """{view: {camera: made-up picture or None}}"""
        self.shown = tuple(w["slip"])
        kw = {"slip": w["slip"], "lost": w["lost"], "trouble": "wrong_pose" if w["wrong_pose"] else "layer_off" if w["layer_off"] else None}
        known = lambda n, s, conf=None: FF.pictures((tid, k, n), "KNOWN", "all_facelets_read_legal", s, conf or s, **kw)  # noqa: E731
        half = lambda n, conf, why="too_many_unknown": FF.pictures((tid, k, n), "UNKNOWN", why, None, conf, **kw)  # noqa: E731
        s = self.wrong_at.get((tid, k), state)
        if (tid, k) in self.unknown_at or (kw["trouble"] and (tid, k) not in self.through_layer):
            conf, why = ("?" * 54, "centre_mismatch" if w["wrong_pose"] else "too_many_unknown") if kw["trouble"] else (s[:9] + "?" * 45, "too_many_unknown")
            return {n: half(n, conf, why) for n in ((1, 2) if k == 0 else (1,))}
        if k == 0 and tid in self.two_views:
            return {1: half(1, "?" * 30 + s[30:]), 2: half(2, s[:36] + "?" * 18)}
        return {1: known(1, s)}


# ------------------------------------------------------------------------------------------------------------ monitors
def good_monitor(point: dict, seen: Seen, before: str | None) -> tuple[str, str | None, str | None]:
    """(decision, state label, named fault). Made up: stops at the first sign, without the two-view rule of D54."""
    stop = LR.SAFE_STOP
    if seen.no_camera:
        return stop, "UNKNOWN", "camera_fault"
    if seen.wrong_pose:
        return stop, "UNKNOWN", "pose_mismatch"
    if seen.layer_off:
        return stop, "UNKNOWN", "partial_turn"
    if seen.slip == "SLIP":
        return stop, "UNKNOWN", "slip"
    c = RL.choose(seen.reading)
    if c.state is None:
        return (stop, "UNKNOWN", None) if point["kind"] in ("start", "pre_turn") else (LR.RECHECK, None, None)      # M3, M4
    if point["expected"] is not None and c.state != point["expected"]:
        return stop, "KNOWN", "missed_turn" if c.state == before else "other_state"
    return LR.CONTINUE, None, None


def always_stop(point, seen, before):
    return LR.SAFE_STOP, "UNKNOWN", None


def always_continue(point, seen, before):
    return LR.CONTINUE, None, None


def stop_at_the_end(point, seen, before):
    return (LR.SAFE_STOP, "UNKNOWN", None) if point["kind"] == "final" else (LR.CONTINUE, None, None)


def cries_wolf(point, seen, before):
    """Names a fault at the first turn of every tour."""
    return (LR.SAFE_STOP, "UNKNOWN", "missed_turn") if point["kind"] == "post_turn" else (LR.CONTINUE, None, None)


def blind_to(fault_name):
    def monitor(point, seen, before):
        d = good_monitor(point, seen, before)
        return (LR.CONTINUE, None, None) if d[2] == fault_name else d
    return monitor


# ------------------------------------------------------------------------------------------------------------ executor
def wrong_turn(fault: str, move: str) -> str:
    f, q = move[0], QUARTERS[move[1:]]
    return f + SUFFIX[q % 3 + 1] if fault == "CF2" else OPPOSITE[f] + move[1:]


class FakeLoopExecutor:
    name = "FAKE loop executor (made-up tours)"

    def __init__(self, planner, eyes: FakeEyes | None = None, monitor=good_monitor, not_injected=(), measures=None, boom=(), change=None,
                 readers=None, reader=None):
        self.readers, self.reader = readers, reader or READER         # ``readers.for_calibration(path)``: only for lists that name calibrations
        self.planner, self.eyes, self.monitor = planner, eyes or FakeEyes(), monitor
        self.not_injected, self.measures, self.boom, self.change = set(not_injected), measures or {}, set(boom), change
        self.calls: list[str] = []
        self.store = NoStore()

    def open_frames(self, store) -> None:
        """Called by the runner before each tour. Only the simulation side below uses it."""
        self.store = store

    def run_tour(self, t: dict, hidden: str) -> dict:
        tid, store = t["tid"], self.store
        self.store = NoStore()
        self.calls.append(tid)
        if tid in self.boom:
            raise RuntimeError("made-up crash")
        world = {"layer_off": 0.0, "wrong_pose": False, "lost": (), "slip": (0.0, 0.0)}
        state = SOLVED
        for m in parse(hidden):                                       # hidden part: the runtime side is off
            state = predict_after(state, str(m))
        rt = {"inputs": ["camera_images", "s1_calibration", "joint_encoders", "own_plan", "own_readings"], "calibration": None, "readings": [], "points": [],
              "plan": None, "commanded": [], "robot_stop": None, "end": None}
        au = {"hidden": hidden.split(), "states": [], "layer_off_deg": [], "injection": None, "final_solved": False, "g4_clean_ok": True}
        confirmed, reference, grasp, true_first, carries = False, {}, (0, "A"), {}, 0
        reader, file = self.reader, t.get("calibration")
        if file:                                                      # runtime side: loads the calibration of this tour
            reader = self.readers.for_calibration(file)
            rt["calibration"] = hashlib.sha256(Path(file).read_bytes()).hexdigest()

        def observe():
            """Simulation side: pictures of the present state, saved before anybody reads them. Runtime side: the reading of these pictures."""
            k, time = len(rt["points"]), 10.0 * (len(rt["points"]) + 1)
            shown = self.eyes.look(tid, k, state, world)
            (mm0, deg0), n0 = true_first.setdefault(grasp, (self.eyes.shown, carries))
            mm1, deg1 = self.eyes.shown
            scene = {"note": "made up", "carries": carries}
            store.new_check(time, scene, {"slip": [round(abs(mm1 - mm0 - getattr(reader, "usual_mm", 0.0) * (carries - n0)), 3), round(abs(deg1 - deg0), 3)],
                                          "whole": [round(abs(mm1 - mm0), 3), round(abs(deg1 - deg0), 3)]})
            reads = {}
            for v, made in shown.items():
                pics = {}
                for cam, im in made.items():
                    if im is None:
                        store.no_frame(v, cam, time)
                        pics[cam] = None
                    else:
                        noise = None if t.get("sensor") is None else {**t["sensor"], **noise_keys(t, k, v, cam, "metering")}
                        im, sha = store.frame(v, cam, "metering", time, im, sensor=noise)
                        pics[cam] = Picture(im, sha)
                reads[v] = reader.read(pics, scene)
            two = reads.get(2)
            fused = reader.fused(reads[1], two) if two else None
            return RL.make(f"r{k}", reads[1].view, two.view if two else None, fused), reads[1], fused, two

        def check(kind, step, expected, before=None, seen_already=None) -> bool:
            nonlocal confirmed
            k = len(rt["points"])
            reading, read, fused, two = seen_already or observe()
            rt["readings"].append(reading)
            au["states"].append(state)
            au["layer_off_deg"].append(world["layer_off"])
            moved = reader.slip(reference[grasp], read) if grasp in reference and grasp[1] == "A" else None
            whole = reader.whole(reference[grasp], read) if grasp in reference and grasp[1] == "A" else None
            if grasp not in reference and reader.has_pose(last := two or read):          # after a second view the gripper stands where that one was taken
                reference[grasp] = last
            mm, deg = moved or (None, None)
            slip = "SLIP" if X.over_the_line(whole) else "UNKNOWN" if moved is None else "SLIP" if mm > LR.FLAG_MM or deg > LR.FLAG_DEG else "OK"
            raw = read.raw or {}
            seen = Seen(reading, raw.get("trouble") == "layer_off", raw.get("trouble") == "wrong_pose", read.raw is None, slip)
            p = {"k": k, "sim_time": 10.0 * (k + 1), "kind": kind, "step": step, "expected": expected, "slip": slip, "slip_mm": mm, "slip_deg": deg,
                 **dict(zip(("whole_mm", "whole_deg"), whole or (None, None)))}
            d, label, name = self.monitor(p, seen, before)
            if kind == "start" and expected is None:                  # nothing was read or planned: the tour cannot go on
                d, label = LR.SAFE_STOP, "UNKNOWN"
            ev = reader.evidence(kind, expected, before, None, read, fused)
            confirmed = ev == LR.CONFIRM or (confirmed and kind != "post_turn")
            rt["points"].append({**p, "evidence": ev, "decision": d, "state": label, "named": name})
            return d == LR.SAFE_STOP

        def end(how, channel, label):
            rt["end"] = {"how": how, "channel": channel, "final_label": label}
            au["final_solved"] = state == SOLVED
            body = {"runtime": rt, "audit": au}
            return self.change(tid, body) if self.change else body

        def inject(fault, k):
            m = self.measures.get(tid, {"CF3": {"layer_off_deg": 25.0}, "CF4": {"slip_mm": 3.0, "slip_deg": 1.0}, "CF6": {"setup_rotation_deg": 90.0},
                                        "CF7": {"cameras": list(RL.CAMERAS), "way": "dead"},
                                        "CF8": {"fall_mm": 300.0, "arms_holding": 0}}.get(fault, {}))
            world.update({"CF3": {"layer_off": m.get("layer_off_deg", 0.0)}, "CF4": {"slip": (m.get("slip_mm", 0.0), m.get("slip_deg", 0.0))},
                          "CF6": {"wrong_pose": True}, "CF7": {"lost": tuple(m.get("cameras") or ()) if m.get("way") == "dead" else ()}}.get(fault, {}))
            au["injection"] = {"fault": fault, "before_point": k, "measures": {} if fault == "CF3" else m}

        if t["fault"] == "CF6" and tid not in self.not_injected:
            inject("CF6", 0)
        first = observe()
        rt["plan"] = self.planner.run(RL.canonical(first[0]))
        belief = rt["plan"]["read_state"] if rt["plan"]["action"] == "PLAN" else None
        if check("start", None, belief, seen_already=first):
            return end("SAFE_STOP", "camera", "UNKNOWN")
        turns, n = rt["plan"]["plan"]["turns"], 0
        for si, s in enumerate(rt["plan"]["plan"]["steps"]):
            if s["kind"] != "turn":
                carries += s["kind"] == "reorient"
                if s["kind"] == "handoff" or X.NEW_REFERENCE_AFTER_CARRY:
                    grasp = (grasp[0] + 1, s["edge"][3] if s["kind"] == "handoff" else grasp[1])
                if check("unchanged", si, belief):
                    return end("SAFE_STOP", "camera", "UNKNOWN")
                continue
            if check("pre_turn", si, belief):
                return end("SAFE_STOP", "camera", "UNKNOWN")
            m = turns[n]
            fault = t["fault"] if n == min(1, len(turns) - 1) and tid not in self.not_injected and t["fault"] != "CF6" else None
            n += 1
            actual, before = m, belief
            if fault:
                inject(fault, len(rt["points"]))
                actual = {"CF1": None, "CF2": wrong_turn("CF2", m), "CF5": wrong_turn("CF5", m)}.get(fault, m)
            rt["commanded"].append(m)
            if actual:
                state = predict_after(state, actual)
            belief = predict_after(belief, m)
            if fault == "CF8":
                rt["robot_stop"] = {"before_point": len(rt["points"]), "reason": "drop"}
                check("post_turn", si, belief, before)
                return end("SAFE_STOP", "robot", "UNKNOWN")
            if check("post_turn", si, belief, before):
                return end("SAFE_STOP", "camera", "UNKNOWN")
        if check("final", None, belief):
            return end("SAFE_STOP", "camera", "UNKNOWN")
        return end("PLAN_END", None, "CONFIRMED" if confirmed else "UNCONFIRMED")
