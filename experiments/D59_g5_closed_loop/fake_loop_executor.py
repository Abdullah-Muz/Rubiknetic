"""D59 W-12: FAKE executor for S7 / S8b (tests only; revision 2, 2026-12-23). A cube of letters, no robot, no images, no physics.

It follows the steps of plan section 2.3: hidden turns, reading, planning (the real W-11 code), a check point after each handoff and
reorientation, before and after each turn, a final check. ``FakeEyes`` turns the true state into a logged reading; ``monitor`` decides at every check point and sees only the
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


def cameras(*what, samples: int = 500) -> dict:
    return {c: {"sha256": _hash(*what, c), "samples": samples} for c in RL.CAMERAS}


class FakeEyes:
    """``unknown_at``: set of (tid, k) read as UNKNOWN; ``wrong_at``: {(tid, k): state} read as another KNOWN state; ``two_views``: tours whose
    first view is UNKNOWN and whose fused reading is KNOWN."""

    def __init__(self, unknown_at=(), wrong_at=None, two_views=()):
        self.unknown_at, self.wrong_at, self.two_views = set(unknown_at), dict(wrong_at or {}), set(two_views)

    def look(self, tid: str, k: int, state: str, w: dict) -> Seen:
        rid, dark = f"r{k}", w["no_camera"]
        slip = "UNKNOWN" if dark else "SLIP" if w["slip"] else "OK"
        if dark or w["wrong_pose"] or w["layer_off"] or (tid, k) in self.unknown_at:
            why = "camera_fault" if dark else "centre_mismatch" if w["wrong_pose"] else "too_many_unknown"
            v = [RL.view("UNKNOWN", why, None, "?" * 54, "estimate", {} if dark else cameras(tid, k, n)) for n in (1, 2)]
            d = RL.make(rid, v[0], v[1], RL.view("UNKNOWN", "view_conflict", None, "?" * 54, "none")) if k == 0 else RL.make(rid, v[0])
            return Seen(d, bool(w["layer_off"]), w["wrong_pose"], dark, slip)
        s = self.wrong_at.get((tid, k), state)
        if k == 0 and tid in self.two_views:
            half = RL.view("UNKNOWN", "too_many_unknown", None, "?" * 30 + s[30:], "estimate", cameras(tid, k, 1))
            other = RL.view("UNKNOWN", "too_many_unknown", None, s[:36] + "?" * 18, "estimate", cameras(tid, k, 2))
            return Seen(RL.make(rid, half, other, RL.view("KNOWN", "all_facelets_read_legal", s, s, "fused")), slip=slip)
        return Seen(RL.make(rid, RL.view("KNOWN", "all_facelets_read_legal", s, s, "estimate", cameras(tid, k, 1))), slip=slip)


def honest_evidence(seen: Seen, expected: str | None, before: str | None) -> str:
    """Made-up stand-in for D54's ``assess``, for monitors that do not report an evidence class themselves."""
    if seen.no_camera or expected is None:
        return LR.ABSTAIN
    if seen.wrong_pose or seen.layer_off:
        return LR.CONTRADICT
    c = RL.choose(seen.reading)
    return LR.ABSTAIN if c.state is None else LR.CONFIRM if c.state == expected else LR.CONTRADICT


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
        au = {"hidden": hidden.split(), "states": [], "layer_off_deg": [], "injection": None, "final_solved": False, "g4_clean_ok": True}
        confirmed = False

        def check(kind, step, expected, before=None) -> bool:
            nonlocal confirmed
            k = len(rt["points"])
            seen = self.eyes.look(tid, k, state, world)
            rt["readings"].append(seen.reading)
            au["states"].append(state)
            au["layer_off_deg"].append(world["layer_off"])
            p = {"k": k, "kind": kind, "step": step, "expected": expected, "slip": seen.slip}
            d, label, name, *more = self.monitor(p, seen, before)
            if kind == "start" and expected is None:                  # nothing was read or planned: the tour cannot go on
                d, label = LR.SAFE_STOP, "UNKNOWN"
            ev = more[0] if more else honest_evidence(seen, expected, before)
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
                                        "CF7": {"cameras": list(RL.CAMERAS), "way": "dead"}, "CF8": {"fall_mm": 300.0}}.get(fault, {}))
            world.update({"CF3": {"layer_off": m.get("layer_off_deg", 0.0)}, "CF4": {"slip": True}, "CF6": {"wrong_pose": True},
                          "CF7": {"no_camera": True}}.get(fault, {}))
            au["injection"] = {"fault": fault, "before_point": k, "measures": {} if fault == "CF3" else m}

        if t["fault"] == "CF6" and tid not in self.not_injected:
            inject("CF6", 0)
        first = self.eyes.look(tid, 0, state, world).reading
        rt["plan"] = self.planner.run(RL.canonical(first))
        belief = rt["plan"]["read_state"] if rt["plan"]["action"] == "PLAN" else None
        if check("start", None, belief):
            return end("SAFE_STOP", "camera", "UNKNOWN")
        turns, n = rt["plan"]["plan"]["turns"], 0
        for si, s in enumerate(rt["plan"]["plan"]["steps"]):
            if s["kind"] != "turn":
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
