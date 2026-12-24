"""D59 W-7: runtime monitor of a camera-planned tour (DEVELOPMENT; UNSCORED; 2026-12-22).

``start_belief``    the belief comes from the logged first reading. There is no argument for a declared start; an UNKNOWN reading gives
                    no belief, and ``schedule_from_reading`` then gives no schedule
``LoopMonitor``     D54 ``RuntimeMonitor`` (rules M1-M6, imported unchanged) with the exception switched off, plus the slip rule
``run_loop``        a schedule, an executor and a monitor; asks before every handoff
``AlwaysStop``, ``AlwaysContinue``   dummies with the same interface

Slip rule (plan section 2.3), per grasp:
  S1  first SLIP: a flag is pending, decision RECHECK. No handoff or regrasp from now on
  S2  the next check point of the same grasp settles it: SLIP from other images -> SAFE_STOP, named "slip"; anything else -> SAFE_STOP,
      not named. While a flag is pending, every possible check point counts, also those D54 calls "extra"
  S3  a handoff asked for, or a new grasp seen, while a flag is pending -> SAFE_STOP. A new grasp never clears a flag
  S4  a flag at the last check point of the tour cannot be settled -> SAFE_STOP
  An OK never clears a flag (decision of the main session, 2026-12-23). "Other images" means: no image shared with the first view
The cube state at a slip stop is reported as UNKNOWN.

Inputs: check points of the plan, camera observations, slip points. No simulator value.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from rubiknetic.g5_motion import monitor as M
from rubiknetic.g5_motion.schedule import Schedule, ScheduleConfig, build_schedule
from rubiknetic.perception.hypothesis import NONE, predict_after

import expected_slide as X
import reading_log as RL
from frozen_reader import with_letters
from slip_interface import SLIP, VERDICTS, SlipPoint

G5_CONFIG = M.MonitorConfig(evidence_only_contradiction_blocks_turn=True)
GO = "GO"
APPROACH = ("H1", "R1")              # D54 phase families: the receiving arm goes to the cube
RELEASED = ("H4", "R4")              # the giving arm has let go: a new grasp


@dataclass(frozen=True)
class StartBelief:
    state: str | None                # 54 letters, or None
    reason: str
    used: str | None                 # view1 / fused
    reading_sha256: str


def start_belief(raw_reading: bytes) -> StartBelief:
    sha = RL.sha256(raw_reading)
    try:
        c = RL.choose(RL.parse(raw_reading))
    except RL.ReadingError as e:
        return StartBelief(None, f"malformed_reading: {e}", None, sha)
    return StartBelief(c.state, c.reason, c.used, sha)


def schedule_from_reading(compiled_plan: dict, raw_reading: bytes, cfg: ScheduleConfig = ScheduleConfig(), cameras=None) -> Schedule | None:
    """Check points of a compiled plan with beliefs from the reading. None if the state was not read. The plan's meta data, where a
    declared start could stand, does not go into the schedule."""
    b = start_belief(raw_reading)
    if b.state is None:
        return None
    s = build_schedule({"ops": compiled_plan["ops"], "steps": compiled_plan["steps"], "fail": compiled_plan.get("fail")}, b.state, cfg, cameras)
    s.meta["reading_sha256"] = b.reading_sha256
    return s


def grasp_numbers(schedule: Schedule) -> dict[str, tuple[int, str]]:
    """{phase: (grasp number, holder)} for phases with one holder."""
    n, out = 0, {}
    for p in schedule.phases:
        if p.family in RELEASED:
            n += 1
        if p.holder in ("A", "B"):
            out[p.name] = (n, p.holder)
    return out


def stand_numbers(schedule: Schedule, carry_begins_anew: bool = X.NEW_REFERENCE_AFTER_CARRY) -> dict[str, tuple[int, str]]:
    """As ``grasp_numbers``, but with the fallback (off) a carry begins a new number as well."""
    where, n, out = grasp_numbers(schedule), 0, {}
    for p in schedule.phases:
        n += p.family in RELEASED or (carry_begins_anew and p.name.split("#")[0] == "C2_carry")
        if p.name in where:
            out[p.name] = (n, where[p.name][1])
    return out


def fault_name(pre: str | None, commanded: str | None, seen: str | None) -> str:
    """Name of a contradiction from the belief before the last turn, the commanded turn and the state that was seen."""
    if seen is None or pre is None or not commanded or commanded == NONE:
        return "other_state"
    if seen == pre:
        return "missed_turn"
    if any(seen == predict_after(pre, commanded[0] + s) for s in ("", "2", "'")):
        return "over_rotation"
    if any(seen == predict_after(pre, f + s) for f in "URFDLB" for s in ("", "2", "'")):
        return "wrong_layer"
    return "other_state"


class LoopMonitor:
    def __init__(self, detector, cfg: M.MonitorConfig = G5_CONFIG):
        if not cfg.evidence_only_contradiction_blocks_turn:
            raise ValueError("G5: the D54 exception must be off (evidence_only_contradiction_blocks_turn=True)")
        if not cfg.require_confirmed_before_turn:
            raise ValueError("G5: no turn may start on an unconfirmed belief")
        self.base, self.detector = M.RuntimeMonitor(cfg), detector
        self.log: list[dict] = []
        self.pending: dict | None = None
        self.stopped: dict | None = None
        self.grasp: int | None = None
        self._last_turn = (None, None)
        self._first_named = None
        self.evidence: str | None = None         # D54 class of the last check, for the record
        self.slip_counts = dict.fromkeys(VERDICTS, 0)

    # ------------------------------------------------------------------------------------------------- interface
    def acts_on(self, cp) -> bool:
        return self.base.acts_on(cp) or (self.pending is not None and cp.possible)

    @property
    def final_label(self) -> str | None:
        return "UNKNOWN" if self.stopped else self.base.final_label

    def _stop(self, where: str, rule: str, named: str | None, state: str | None = None) -> str:
        self.stopped = {"phase": where, "rule": rule, "named": named, "state_label": "KNOWN" if state else "UNKNOWN", "state": state}
        self.pending = None
        return M.SAFE_STOP

    def before_handoff(self, where: str) -> str:
        """Must be asked before the receiving arm goes to the cube, and before any regrasp. GO or SAFE_STOP."""
        self._running()
        act = GO if self.pending is None else self._stop(where, "S3 handoff with a pending slip flag", None)
        self.log.append({"phase": where, "ask": "handoff", "decision": act})
        return act

    def new_grasp(self, grasp: int, holder: str, where: str = "") -> str:
        self._running()
        if self.pending is not None:
            return self._stop(where, "S3 new grasp with a pending slip flag", None)
        self.grasp = grasp
        self.detector.new_grasp(grasp, holder)
        return GO

    def step(self, cp, obs, slip_point: SlipPoint | None) -> str:
        """CONTINUE / RECHECK / SAFE_STOP for one check point."""
        self._running()
        if slip_point is not None and slip_point.grasp != self.grasp:
            if self.grasp is not None or self.pending is not None:
                if self.new_grasp(slip_point.grasp, slip_point.holder, cp.phase) == M.SAFE_STOP:
                    return self._note(cp, None, None, M.SAFE_STOP)
            else:
                self.new_grasp(slip_point.grasp, slip_point.holder, cp.phase)
        self.evidence = None
        slip = self._slip(cp, slip_point)
        state = self._state(cp, obs) if self.base.acts_on(cp) else None
        if cp.kind == "final" and self.pending is not None and self.stopped is None:
            self._stop(cp.phase, "S4 slip flag at the last check point", None)
        if self.stopped is not None:
            act = M.SAFE_STOP
        elif self.pending is not None:
            act = M.RECHECK
        else:
            act = state or M.CONTINUE
        return self._note(cp, slip, state, act)

    # --------------------------------------------------------------------------------------------------- parts
    def _running(self):
        if self.stopped is not None:
            raise RuntimeError("the monitor has already stopped the tour")

    def _note(self, cp, slip, state, act) -> str:
        self.log.append({"phase": cp.phase, "kind": cp.kind, "slip": slip, "state_rule": state, "decision": act,
                         "slip_pending": self.pending is not None, "stopped": self.stopped})
        return act

    def _slip(self, cp, point: SlipPoint | None) -> str | None:
        v = None
        if point is not None:
            v = self.detector.step(point)
            if v not in VERDICTS:
                raise ValueError(f"slip detector returned {v!r}")
            self.slip_counts[v] += 1
        if self.pending is None:
            if v == SLIP:
                self.pending = {"phase": cp.phase, "images": tuple(point.images)}
            return v
        other = point is not None and bool(point.images) and not set(point.images) & set(self.pending["images"])
        if v == SLIP and other:
            self._stop(cp.phase, "S2 slip confirmed in the same grasp", "slip")
        else:
            self._stop(cp.phase, f"S2 slip flag not confirmed ({v if other else 'no other images'})", None)
        return v

    def _state(self, cp, obs) -> str:
        if cp.kind == "post_turn":
            self._last_turn = (cp.pre_turn, cp.commanded)
        d = self.base.step(cp, obs)
        ev = d.evidence
        est = getattr(obs, "estimate", None)
        letters = "".join(f if r == "ok" else "?" for f, r in zip(est.facelets, est.reason)) if est is not None else ""
        self.evidence = with_letters(ev.cls, letters, cp.expected)
        if ev.cls == M.CONTRADICT and self._first_named is None:
            self._first_named = ("partial_turn" if ev.test == "MISALIGNED" else "pose_mismatch" if ev.test == "POSE_MISMATCH"
                                 else fault_name(*self._last_turn, ev.alt_state))
        if d.action == M.SAFE_STOP and self.stopped is None:
            s = self.base.stopped
            confirmed = s["rule"].startswith("M1 ")
            self._stop(cp.phase, s["rule"], self._first_named if confirmed else None, s["state"])
        elif d.action == M.CONTINUE and self.base.pending is None:
            self._first_named = None
        return d.action


class _Dummy:
    """Same interface; looks at nothing. The closed-loop verdict must fail both dummies (plan section 7.2 (5))."""
    act = M.CONTINUE

    def __init__(self, *_, **__):
        self.log, self.stopped, self.pending = [], None, None

    @property
    def final_label(self):
        return "UNKNOWN" if self.stopped else "CONFIRMED"

    def acts_on(self, cp) -> bool:
        return cp.possible and cp.o_point is not None

    def before_handoff(self, where: str) -> str:
        return GO

    def new_grasp(self, grasp: int, holder: str, where: str = "") -> str:
        return GO

    def step(self, cp, obs, slip_point) -> str:
        if self.act == M.SAFE_STOP:
            self.stopped = {"phase": cp.phase, "rule": "dummy", "named": None, "state_label": "UNKNOWN", "state": None}
        self.log.append({"phase": cp.phase, "decision": self.act})
        return self.act


class AlwaysContinue(_Dummy):
    pass


class AlwaysStop(_Dummy):
    act = M.SAFE_STOP


def run_loop(schedule: Schedule, observe, slip_point, monitor) -> dict:
    """Clean-path walk over the schedule. ``observe(cp)`` -> D54 Observation; ``slip_point(cp, grasp, holder)`` -> SlipPoint or None."""
    points = {cp.phase: cp for cp in schedule.candidates}
    where = grasp_numbers(schedule)
    grasp, asked = None, []
    for p in schedule.phases:
        if p.family in APPROACH:
            asked.append(p.name)
            if monitor.before_handoff(p.name) == M.SAFE_STOP:
                break
        g = where.get(p.name)
        if g is not None and g[0] != grasp:
            grasp = g[0]
            if monitor.new_grasp(*g, p.name) == M.SAFE_STOP:
                break
        cp = points.get(p.name)
        if cp is not None and monitor.acts_on(cp) and monitor.step(cp, observe(cp), slip_point(cp, *g)) == M.SAFE_STOP:
            break
    return {"stopped": monitor.stopped, "final_label": monitor.final_label, "handoffs_asked": asked, "log": monitor.log}


def confirm_points(schedule: Schedule) -> list[dict]:
    """For every check point where a slip flag can appear (not the first of its grasp): the next possible check point in the same grasp,
    with and without D54's extra points. None means that a flag there can only end in a stop."""
    where = stand_numbers(schedule)
    pts = [c for c in schedule.candidates if c.possible and c.phase in where]
    out = []
    for i, c in enumerate(pts):
        if c.o_point is None:
            continue
        g = where[c.phase]
        same = [x for x in pts[i + 1:] if where[x.phase] == g]
        first = not any(where[x.phase] == g and x.o_point is not None for x in pts[:i])
        out.append({"phase": c.phase, "o_point": c.o_point, "holder": g[1], "grasp": g[0], "sets_reference": first,
                    "next_any": same[0].phase if same else None,
                    "next_o_point": next((x.phase for x in same if x.o_point is not None), None)})
    return out


def with_slip_rule(cfg: M.MonitorConfig = M.MonitorConfig()) -> M.MonitorConfig:
    """A D54 configuration with the exception switched off."""
    return replace(cfg, evidence_only_contradiction_blocks_turn=True)
