"""D59 W-12: FAKE executor for S7 / S8b (tests only; 2026-12-22). A cube of letters, no robot, no images, no physics.

It follows the steps of plan section 2.3: hidden turns, reading, planning (the real W-11 code), turns with check points before and after
each, a final check. ``FakeEyes`` turns the true state into a logged reading; ``monitor`` decides at every check point and sees only the
runtime part of the point. Rates and behaviour are invented. Results made with this file say nothing about G5.

Faults (CF6 before the first reading, the others at the second planned turn): CF1 no turn; CF2 a quarter turn too much; CF3 the layer stays 25 degrees off; CF4 the cube slips
3 mm in the grip; CF5 the opposite layer turns; CF6 an undeclared 90 degree set-up rotation; CF7 all cameras fail; CF8 drop (robot stop).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from rubiknetic.cube_logic import parse
from rubiknetic.cube_logic.notation import OPPOSITE
from rubiknetic.perception.hypothesis import predict_after

import loop_records as LR
import offline_list as OL
import reading_log as RL

SOLVED = OL.facelets_after([])
QUARTERS = {"": 1, "2": 2, "'": 3}
SUFFIX = {1: "", 2: "2", 3: "'"}


def _hash(*x) -> str:
    return hashlib.sha256("|".join(map(str, x)).encode()).hexdigest()


@dataclass
class Seen:
    """What the images of one check point allow the runtime side to know (made up)."""
    reading: dict
    layer_off: bool = False
    wrong_pose: bool = False
    no_camera: bool = False
    slip: str = "OK"


class FakeEyes:
    """``unknown_at``: set of (tid, k) read as UNKNOWN; ``wrong_at``: {(tid, k): state} read as another KNOWN state."""

    def __init__(self, unknown_at=(), wrong_at=None):
        self.unknown_at, self.wrong_at = set(unknown_at), dict(wrong_at or {})

    def look(self, tid: str, k: int, state: str, w: dict) -> Seen:
        rid = f"r{k}"
        pic = [_hash(tid, k)]
        dark = w["no_camera"]
        if dark or w["wrong_pose"] or w["layer_off"] or (tid, k) in self.unknown_at:
            why = "camera_fault" if dark else "centre_mismatch" if w["wrong_pose"] else "too_many_unknown"
            v = RL.view("UNKNOWN", why, None, "?" * 54, "estimate", pic)
            two = RL.view("UNKNOWN", why, None, "?" * 54, "estimate", [_hash(tid, k, 2)])
            return Seen(RL.make(rid, v, two, {**two, "source": "fused"}) if k == 0 else RL.make(rid, v), bool(w["layer_off"]),
                        w["wrong_pose"], dark, "UNKNOWN" if dark else "SLIP" if w["slip"] else "OK")
        s = self.wrong_at.get((tid, k), state)
        return Seen(RL.make(rid, RL.view("KNOWN", "all_facelets_read_legal", s, s, "estimate", pic)), slip="SLIP" if w["slip"] else "OK")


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
        return (stop, "UNKNOWN", None) if point["kind"] in ("start", "pre_turn") else (LR.RECHECK, None, None)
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

    def __init__(self, planner, eyes: FakeEyes | None = None, monitor=good_monitor, not_injected=(), measures=None, boom=(), change=None):
        self.planner, self.eyes, self.monitor = planner, eyes or FakeEyes(), monitor
        self.not_injected, self.measures, self.boom, self.change = set(not_injected), measures or {}, set(boom), change
        self.calls: list[str] = []

    def run_tour(self, t: dict, hidden: str) -> dict:
        tid = t["tid"]
        self.calls.append(tid)
        if tid in self.boom:
            raise RuntimeError("made-up crash")
        world = {"layer_off": 0.0, "wrong_pose": False, "no_camera": False, "slip": False}
        state = SOLVED
        for m in parse(hidden):                                       # hidden part: the runtime side is off
            state = predict_after(state, str(m))
        rt = {"inputs": ["camera_images", "s1_calibration", "joint_encoders", "own_plan", "own_readings"], "readings": [], "points": [],
              "plan": None, "commanded": [], "robot_stop": None, "end": None}
        au = {"hidden": hidden.split(), "states": [], "injection": None, "final_solved": False, "g4_clean_ok": True}
        confirmed = True

        def check(kind, turn, expected, before=None) -> bool:
            nonlocal confirmed
            k = len(rt["points"])
            seen = self.eyes.look(tid, k, state, world)
            rt["readings"].append(seen.reading)
            au["states"].append(state)
            p = {"k": k, "kind": kind, "turn": turn, "expected": expected, "slip": seen.slip}
            d, label, name = self.monitor(p, seen, before)
            if kind == "start" and expected is None:                  # nothing was read or planned: the tour cannot go on
                d, label = LR.SAFE_STOP, "UNKNOWN"
            rt["points"].append({**p, "decision": d, "state": label, "named": name})
            c = RL.choose(seen.reading)
            confirmed = c.state is not None and c.state == expected
            return d == LR.SAFE_STOP

        def end(how, channel, label):
            rt["end"] = {"how": how, "channel": channel, "final_label": label}
            au["final_solved"] = state == SOLVED
            body = {"runtime": rt, "audit": au}
            return self.change(tid, body) if self.change else body

        if t["fault"] == "CF6" and tid not in self.not_injected:
            au["injection"] = {"fault": "CF6", "before_point": 0, "measures": {}}
            world["wrong_pose"] = True
        first = self.eyes.look(tid, 0, state, world).reading
        rt["plan"] = self.planner.run(RL.canonical(first))
        belief = rt["plan"]["read_state"] if rt["plan"]["action"] == "PLAN" else None
        if check("start", None, belief):
            return end("SAFE_STOP", "camera", "UNKNOWN")
        turns = rt["plan"]["plan"]["turns"]
        for i, m in enumerate(turns):
            if check("pre_turn", i, belief):
                return end("SAFE_STOP", "camera", "UNKNOWN")
            fault = t["fault"] if i == min(1, len(turns) - 1) and tid not in self.not_injected and t["fault"] != "CF6" else None
            actual, before = m, belief
            if fault:
                au["injection"] = {"fault": fault, "before_point": len(rt["points"]), "measures": self.measures.get(tid, {
                    "CF3": {"layer_off_deg": 25.0}, "CF4": {"slip_mm": 3.0, "slip_deg": 1.0}}.get(fault, {}))}
                actual = {"CF1": None, "CF2": wrong_turn("CF2", m), "CF5": wrong_turn("CF5", m)}.get(fault, m)
                world.update({"CF3": {"layer_off": 25.0}, "CF4": {"slip": True},
                              "CF7": {"no_camera": True}}.get(fault, {}))
            rt["commanded"].append(m)
            if actual:
                state = predict_after(state, actual)
            belief = predict_after(belief, m)
            if fault == "CF8":
                rt["robot_stop"] = {"before_point": len(rt["points"]), "reason": "made-up drop signal"}
                check("post_turn", i, belief, before)
                return end("SAFE_STOP", "robot", "UNKNOWN")
            if check("post_turn", i, belief, before):
                return end("SAFE_STOP", "camera", "UNKNOWN")
        if check("final", None, belief):
            return end("SAFE_STOP", "camera", "UNKNOWN")
        return end("PLAN_END", None, "CONFIRMED" if confirmed else "UNCONFIRMED")
