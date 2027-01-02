"""D63: what happens at a pause; second version, after the review 08bb08b1 (PROPOSAL; UNSCORED; not connected; 2026-12-24). No MuJoCo import.

``Pause(ask, state_of, ...)``. ``ask(moment)`` is where pictures, reader, solver, planner and compiler are called, all in OTHER processes (DESIGN.md section 5). It answers with a ``Given``, or None:
there is no plan. Meanwhile no step is made. Then, before anything moves:

  1. everything that the next step depends on must be as before (``state_of``, taken before and after). A difference is an error of the program, ``NotStill``: a tour that was disturbed must not go
     on, and must not end as a safe stop that looks like a result. The exception carries the record as far as it goes
  2. the plan must fit the state the tour is in: made for this very pause (ticket); made from the reading that comes with it (hash); its turns are the solver's and solve that reading; it begins with
     the holder, grasp, orientation and roll of arm B in which the operations carried out so far have left the cube; its operations are those of its steps; arm A stands where it begins; arm B stands
     in the plan's branch (the tour's own check, given as ``check``)
  3. plan, hash, reading, solver's record, times and outcome go into the tour's record; also the pairs and carries that the aiming rule has no number for (``aim_gaps.py``; M1, 2027-01-01)

Everything else that goes wrong ends the tour in SAFE_STOP with a complete record and an outcome from ``OUTCOMES``.

``moment`` = {"ticket", "seconds"}: a random number and the time limit. Time and step count of the simulation depend on the hidden turns of a G5 tour, so they stand in the log only.
"""
from __future__ import annotations

import collections
import hashlib
import json
import signal
import threading
import time
import types
import uuid
from dataclasses import dataclass

import numpy as np

import aim_gaps
from whereabouts import Where, operations_differ

PLAN, PICTURES_ONLY = "PLAN", "PICTURES_ONLY"
NO_PLAN, MISFIT, FAILED, TIME_LIMIT, TOO_MANY, NOT_HERE, NOT_STILL = "NO_PLAN", "MISFIT", "FAILED", "TIME_LIMIT", "TOO_MANY", "NOT_HERE", "NOT_STILL"
REASON = {NO_PLAN: "no plan after the pause", MISFIT: "the plan does not fit the tour", FAILED: "the work in the pause failed", TIME_LIMIT: "the pause took longer than its limit",
          TOO_MANY: "too many pauses without an operation between them", NOT_HERE: "no pause is allowed here"}
OUTCOMES = (PLAN, PICTURES_ONLY, *REASON, NOT_STILL)         # NOT_STILL is no safe stop but an error
START_TOL_RAD = 0.2                                          # as seq_tour.py line 126: arm A's commanded joints against the plan's
POSE_TOL_M, POSE_TOL_DEG = 0.005, 5.0                        # PROPOSAL: for a plan that names a pose instead of joints
MAX_IN_A_ROW = 3                                             # PROPOSAL: first view, second view, one more
KINDS = ("turn", "carry", "b_receive", "a_receive", "pause")


class NotStill(RuntimeError):
    """Something changed while the tour was standing still. ``record``: the tour's record so far, with this pause in it."""
    record: dict | None = None


class _TimeLimit(BaseException):
    """Not an ``Exception``, so that no ``except Exception`` in the work of the pause swallows it."""


@dataclass
class Given:
    """What comes out of a pause. ``plan``: as compile.py writes it ({"ops", "steps", "fail"}) with "reading_sha256"; ``reading``: the bytes of the logged reading; ``solver``: the solver's record
    with "solution"; ``ticket``: that of the moment."""
    plan: dict
    reading: bytes | None = None
    solver: dict | None = None
    ticket: str | None = None


# ---- what must stand still --------------------------------------------------------------------------------------------------------------------------
UNREAD = "not looked at"


def _raw(x: np.ndarray) -> tuple:
    return ("array", str(x.dtype), x.shape, hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest())


def walk(x, name: str, out: dict, depth: int = 0, above: frozenset = frozenset()) -> None:
    """Every number, text, array and generator that hangs on ``x``, by name. What cannot be opened is entered as UNREAD, so that it can be listed (``unread``)."""
    if isinstance(x, np.random.Generator):
        out[name] = repr(x.bit_generator.state)
    elif isinstance(x, np.ndarray) and x.dtype != object:
        out[name] = _raw(x)
    elif isinstance(x, (int, float, complex, str, bytes, bool, type(None), np.generic)):
        out[name] = (type(x).__name__, repr(x))
    elif isinstance(x, (types.FunctionType, types.MethodType, types.BuiltinFunctionType, types.ModuleType, type)) or id(x) in above:
        return
    elif depth > 9:
        out[name] = (UNREAD, "too deep")
    elif isinstance(x, dict):
        out[f"{name}.keys"] = repr(list(x))
        for k in x:
            walk(x[k], f"{name}[{k!r}]", out, depth + 1, above | {id(x)})
    elif isinstance(x, (list, tuple, set, frozenset, collections.deque, np.ndarray)):
        out[f"{name}.len"] = len(x)
        for i, v in enumerate(sorted(x, key=repr) if isinstance(x, (set, frozenset)) else x):
            walk(v, f"{name}[{i}]", out, depth + 1, above | {id(x)})
    else:
        slots = [s for c in type(x).__mro__ for s in ([c.__dict__["__slots__"]] if isinstance(c.__dict__.get("__slots__"), str) else c.__dict__.get("__slots__", ()))]
        inside = {**getattr(x, "__dict__", {}), **{s: getattr(x, s) for s in slots if s not in ("__dict__", "__weakref__") and hasattr(x, s)}}
        if not inside:
            out[name] = (UNREAD, type(x).__name__)
        for k, v in inside.items():
            walk(v, f"{name}.{k}", out, depth + 1, above | {id(x)})


def unread(state: dict) -> dict:
    return {k: v[1] for k, v in state.items() if isinstance(v, tuple) and v[0] == UNREAD}


def digest(state: dict) -> dict:
    """{name: SHA-256} of arrays, numbers, texts and generator states."""
    return {n: hashlib.sha256(repr(_raw(x) if isinstance(x, np.ndarray) else x).encode()).hexdigest() for n, x in state.items()}


def model_state(m) -> dict:
    """The model: grip force, friction, limits and masses stand there. A model of MuJoCo shows its arrays and numbers as attributes without a ``__dict__``; they are gone through with ``dir``."""
    out: dict = {}
    if getattr(m, "__dict__", None):
        for k, v in vars(m).items():
            walk(v, f"model.{k}", out)
        return out
    for part, obj in (("model", m), ("model.opt", getattr(m, "opt", None)), ("model.stat", getattr(m, "stat", None))):
        for k in dir(obj):
            v = None if k.startswith("_") else getattr(obj, k, None)
            if isinstance(v, (np.ndarray, int, float, str, bytes)):
                walk(v, f"{part}.{k}", out)
    return out


def controller_state(arm, h) -> dict:
    """Everything that G4's program keeps outside the simulator's data, found by going through the objects, so that a new attribute is not forgotten: arm (two_arm.py 451-493), handoff wrapper
    (handoff.py 121-137) with its whole trace, monitor (signals.py 90-104) with all samples, **the magnets with their list of neighbours** (magnets.py 575-631), the simulator's wrapper with its copy
    of the last state (rig.py 35-104), readout, and the model.

    **A forward calculation anywhere in this process, also on a copy of the data, calls the magnets**; ``MagnetSystem.apply`` counts every call in ``stats``. So it is seen here even if it left the
    list of neighbours as it was. The callback itself belongs into ``globals_of``."""
    out: dict = {}
    for who, obj, leave in (("arm", arm, ("m", "d", "ms", "sim", "commands")), ("handoff", h, ("arm", "m", "d", "mon", "trace")), ("monitor", h.mon, ("h", "m", "d")),   # commands: the toy's own log
                            ("magnets", arm.ms, ("m",)), ("simulator", arm.sim, ("m", "d", "hooks"))):
        out[f"{who}.keys"] = repr(list(vars(obj)))
        for k, v in vars(obj).items():
            if k not in leave:
                walk(v, f"{who}.{k}", out)
    out["handoff.trace"] = _raw(np.asarray(h.trace))
    return {**out, **model_state(arm.m)}


def physics_state(d, names) -> dict:
    """Arrays of the simulator's data by name. For MuJoCo: everything of mjSTATE_INTEGRATION (time, qpos, qvel, act, qacc_warmstart, ctrl, applied forces, mocap, equality switches,
    user data) AND what the controllers read without a new forward pass: xpos, xmat, site_xmat, sensordata, actuator_force, cvel, contacts."""
    return {f"data.{n}": np.array(getattr(d, n), copy=True) for n in names}


# ---- does the plan fit? ------------------------------------------------------------------------------------------------------------------------------------
def solves(state, solution: str) -> bool:
    from rubiknetic.cube_logic import parse
    from rubiknetic.perception.facelets import validate
    try:
        c = validate(state).state
        return c is not None and c.apply_all(parse(solution)).is_solved()
    except Exception:  # noqa: BLE001  (whatever is wrong with a reading: it is not solved by this)
        return False


def incomplete(op: dict) -> str | None:
    """What the tour would only notice in the middle of its way: numbers that are missing or are none."""
    def numbers(x, *shape):
        a = np.array(x, float)
        if a.ndim != len(shape) or any(n is not None and n != m for n, m in zip(shape, a.shape)) or not np.isfinite(a).all():
            raise ValueError(f"shape {a.shape}, wanted {shape}")
    if op["op"] == "pause":
        return None
    try:
        nom, c = op["nomA"], (op.get("plan") or {}).get("chosen")
        numbers(nom["q"], 7) if nom["kind"] == "fk" else (numbers(nom["p"], 3), numbers(nom["R"], 3, 3))
        if op["op"] == "b_receive":
            return None if op["pad_axis"] in ("y", "z") else "pad_axis"
        if op["op"] != "turn" or op["side"] != "+x":
            numbers(c["waypoints"], None, 7)
        if op["op"] == "a_receive" or (op["op"] == "turn" and op["side"] != "+x"):
            numbers(c["p_grasp"], 3), numbers(c["R_grasp"], 3, 3)
        if op["op"] == "a_receive":
            numbers(c["q_app"], 7), numbers(c["q_grasp"], 7)
        if op["op"] == "turn" and not op["move"]:
            return "move"
    except (KeyError, TypeError, ValueError) as e:
        return f"{type(e).__name__}: {e}"
    return None


def arm_A_elsewhere(first: dict, arm) -> str | None:
    """Arm A's commanded joints (its measured pose, if the plan names a pose) against what the first operation begins with. None: it fits. Joints are compared as they are: a whole turn more is
    another posture."""
    plan = first.get("plan") or {}
    want = plan["chosen"]["waypoints"][0] if first["op"] in ("carry", "a_receive") else first["nomA"].get("q")
    if want is not None:
        off = float(np.max(np.abs(np.array(arm.d.ctrl[arm.aA], float) - np.array(want, float))))
        return None if off <= START_TOL_RAD else f"arm A stands {off:.3f} rad away from where the plan begins"
    R = arm.d.xmat[arm.baseA].reshape(3, 3)
    off = float(np.linalg.norm(arm.d.xpos[arm.baseA] - np.array(first["nomA"]["p"], float)))
    turned = float(np.degrees(np.arccos(np.clip((np.trace(R.T @ np.array(first["nomA"]["R"], float)) - 1) / 2, -1, 1))))
    return None if off <= POSE_TOL_M and turned <= POSE_TOL_DEG else f"arm A's gripper is {off * 1e3:.1f} mm and {turned:.1f} degrees away from where the plan begins"


def holder_after(done: list) -> str:
    return next(("B" if o["op"] == "b_receive" else "A" for o in reversed(done) if o["op"] != "pause"), "A")


class Pause:
    """``seconds``: limit of wall time for each pause. ``steps``: the steps of the plan with which the tour begins (the runner has them; the asker is never told). ``state_from(reading bytes)``: the
    54 letters read, or None. ``fault``: {"id": "TF4", "n": 2}: the second operation of that fault's kind that comes out of a pause (G5's faults lie there, when nobody knows the plan yet).

    ``toy_plans=True`` accepts bare lists of operations, without steps, reading and ticket, and a pause while arm B holds the cube. For tests of the tour's logic; refused with any arm but the toy's (and
    but the proof tour's, which repeats a stored plan)."""

    _loose = False                                           # proof_tour.py only

    def __init__(self, ask, state_of, globals_of=lambda: {}, *, seconds: float, steps=(), state_from=None, fault: dict | None = None, toy_plans: bool = False):
        if not toy_plans and state_from is None:
            raise ValueError("a pause needs to know how a reading is read (state_from)")
        self.ask, self.state_of, self.globals_of, self.seconds, self.steps, self.state_from = ask, state_of, globals_of, seconds, list(steps), state_from
        self.fault, self.toy = dict(fault) if fault else None, toy_plans
        self.log, self.refused, self.holder, self._in_a_row, self._at, self._first, self._fault_set = [], None, None, 0, None, None, False
        self.rec, self.h = None, None                        # the tour's record and wrapper, kept for the case that the tour ends in an error (keep.py)

    # ---- pieces -----------------------------------------------------------------------------------------------------------------------------------------
    def _all(self, arm, h) -> dict:
        state = self.state_of(arm, h)
        walk(dict(self.globals_of()), "global", state)
        return digest(state)

    def _work(self, ticket: str):
        """(answer, outcome if there is none, details). The limit also ends a wait for another process; that needs the main thread, which a tour's worker has."""
        main = threading.current_thread() is threading.main_thread()
        armed, late = [main], (None, TIME_LIMIT, f"{self.seconds:g} s")

        def over(*_a):
            if armed[0]:
                armed[0] = False
                raise _TimeLimit
        old, t0 = signal.signal(signal.SIGALRM, over) if main else None, time.monotonic()
        try:
            if main:
                signal.setitimer(signal.ITIMER_REAL, self.seconds)
            got = self.ask({"ticket": ticket, "seconds": self.seconds})
            armed[0] = False
        except _TimeLimit:
            return late
        except (Exception, SystemExit) as e:  # noqa: BLE001  (whatever fails there, MemoryError and OSError too, must not lose the tour's record)
            return None, FAILED, f"{type(e).__name__}: {e}"[:300]
        finally:
            armed[0] = False
            if main:
                signal.setitimer(signal.ITIMER_REAL, 0)
                signal.signal(signal.SIGALRM, old)
        if time.monotonic() - t0 > self.seconds:
            return late
        return (None, NO_PLAN, None) if got is None else (got, None, None)

    def _here(self, done: list) -> tuple[Where | None, str | None]:
        """(where the cube is, why no pause is allowed here)."""
        if self.toy:
            return None, None
        why = operations_differ(self.steps, done)
        if why:
            return None, f"what the tour has done is not what the pause was told: {why}"
        where, why = Where().follow(self.steps)
        return where, why or ("arm B holds the cube" if where.holder != "A" else None)

    def _misfit(self, given: Given, plan: dict, ticket: str, where: Where | None, arm) -> str | None:
        new = plan.get("ops")
        if plan.get("fail") is not None or not isinstance(new, list) or any(o.get("op") not in KINDS for o in new) or \
                any(o["op"] != "b_receive" and (o.get("plan") or {}).get("chosen") is None for o in new):                          # as seq_tour.py lines 281-283
            return "it is not completely compiled"
        for n, o in enumerate(new):
            if incomplete(o):
                return f"it is not complete: operation {n}, {incomplete(o)}"
        real = [o for o in new if o["op"] != "pause"]
        if not self.toy:
            if given.ticket != ticket:
                return "it was made for another pause"
            if (real or given.reading is not None) and (given.reading is None or plan.get("reading_sha256") != hashlib.sha256(given.reading).hexdigest()):
                return "it was not made from the reading that comes with it"
            turns = " ".join(o["move"] for o in real if o["op"] == "turn")
            if turns and (given.solver or {}).get("solution") != turns:
                return "its turns are not the solver's"
            if turns and not solves(self.state_from(given.reading), turns):
                return "its turns do not solve the cube that was read"
            why = operations_differ(plan.get("steps") or [], real) or where.follow(plan.get("steps") or [])[1]
            if why:
                return why
        return arm_A_elsewhere(real[0], arm) if real else None

    def _fault(self, whole: list, i: int, kinds: dict) -> tuple | None:
        """(fault, number of its operation) as soon as that operation is known."""
        if self.fault is None or self._fault_set:
            return None
        first = i if self._first is None else self._first
        at = [n for n, o in enumerate(whole) if n >= first and o["op"] == kinds[self.fault["id"]]]
        return (self.fault["id"], at[self.fault["n"] - 1]) if len(at) >= self.fault["n"] else None

    # ---- the pause -------------------------------------------------------------------------------------------------------------------------------------------
    def resume(self, ops: list, i: int, rec: dict, arm, h, check=lambda whole, fault: None, kinds: dict | None = None):
        """The operation "pause" at place ``i`` of the tour's own list becomes what comes out of it. Gives True, or (fault, operation) if a fault is now known; False: the tour ends here and
        ``refused`` says why. ``check(whole list, fault)``: the tour's own checks of a plan; an AssertionError is a plan that does not fit."""
        if self.toy and not (self._loose or getattr(arm, "TOY", False)):
            raise RuntimeError("bare lists of operations are for the toy only")
        self.rec, self.h = rec, h
        self.holder = holder_after(ops[:i])
        before, t0, ticket = self._all(arm, h), time.monotonic(), uuid.uuid4().hex
        entry = {"n": len(self.log) + 1, "op": i, "holder": self.holder, "ticket": ticket, "sim_time_before": float(arm.d.time), "steps_before": int(h.k),
                 "state_sha256": hashlib.sha256(repr(sorted(before.items())).encode()).hexdigest()}
        self.log.append(entry)
        rec.setdefault("pauses", []).append(entry)
        self._in_a_row, self._at = self._in_a_row + 1 if i == self._at else 1, i                                  # in a row = at the same place, with no operation flown in between
        where, why = self._here([o for o in ops[:i] if o["op"] != "pause"])
        got, outcome, detail = (None, NOT_HERE, why) if why else (None, TOO_MANY, None) if self._in_a_row > MAX_IN_A_ROW else self._work(ticket)
        after = self._all(arm, h)
        entry.update(sim_time_after=float(arm.d.time), steps_after=int(h.k), wall_s=round(time.monotonic() - t0, 3))
        if before != after:
            entry.update(outcome=NOT_STILL, detail=sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))[:20])
            e = NotStill(f"changed during the pause: {entry['detail']}")
            e.record = rec
            raise e
        fault, plan, whole = None, None, ops
        if outcome is None:
            try:
                given = Given({"ops": got}) if self.toy and isinstance(got, list) else got
                raw = json.dumps(given.plan, sort_keys=True, separators=(",", ":"), allow_nan=False)
                plan = json.loads(raw)                       # what is carried out is what stands in the record
                entry.update(plan=plan, plan_sha256=hashlib.sha256(raw.encode()).hexdigest(), solver=json.loads(json.dumps(given.solver)),
                             reading=None if given.reading is None else given.reading.decode("utf-8", "replace"),
                             reading_sha256=None if given.reading is None else hashlib.sha256(given.reading).hexdigest())
                detail = self._misfit(given, plan, ticket, where, arm)
                if detail is None:
                    whole = [*ops[:i], *plan["ops"], *ops[i + 1:]]
                    entry["angle_table"] = aim_gaps.note(whole)  # pairs and carries that the aiming rule counts as zero because it has no number for them
                    fault = self._fault(whole, i, kinds or {})
                    check(whole, fault)
            except AssertionError as e:
                detail = f"the tour's own check: {e}"[:300]
            except Exception as e:  # noqa: BLE001  (a plan in another form than agreed)
                detail = f"it is not in the agreed form ({type(e).__name__}: {e})"[:300]
            outcome = MISFIT if detail else PLAN if plan["ops"] else PICTURES_ONLY
        entry.update(outcome=outcome, detail=detail)
        if outcome in REASON:
            self.refused = REASON[outcome] + (f": {detail}" if detail else "")
            return False
        self.steps += plan.get("steps") or []
        self._first = i if self._first is None else self._first
        if self.fault and not self._fault_set:
            self._fault_set = fault is not None
            entry["fault"] = {"id": fault[0], "op": fault[1]} if fault else "not set: that operation is not in the plan yet"
        ops[:] = whole                                       # the list that the tour is walking through: no index of a later operation changes
        rec["ops"] = [o["op"] + (":" + o["move"] if o["op"] == "turn" else "") for o in ops]
        return fault or True


def pause_op(q_start) -> dict:
    """The operation "pause". ``q_start``: arm A's joints where it stands; as in every first operation of a compiled plan (compile.py line 584). ``chosen`` only satisfies the demand of
    seq_tour.py line 283 that every operation of a plan is compiled."""
    return {"op": "pause", "nomA": {"kind": "fk", "q": [float(x) for x in q_start]}, "plan": {"chosen": "comes out of the pause"}}
