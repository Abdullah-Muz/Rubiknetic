"""D63: what happens at a pause (PROPOSAL; UNSCORED; not connected; 2026-12-24). No MuJoCo import.

``Pause(ask, state_of)``: ``ask(moment)`` gives the operations that follow ([]: none, only pictures were taken), or None: there is no plan. It is where pictures, reader, planner and compiler are called, all outside this process
(section 5 of DESIGN.md). While it works no step is made: simulated time, arms, noise generators and controllers stand still. ``state_of(arm, h)`` lists everything that the next step
depends on, by name; it is taken before and after, and any difference stops the tour with an error, because then the pause was no pause.
Time and number of steps in ``moment`` depend on what the tour did before: in G5 on the hidden turns. They belong into the log, never into a request to the reader (DESIGN.md section 5).
"""
from __future__ import annotations

import hashlib

import numpy as np


class NotStill(RuntimeError):
    """Something changed while the tour was standing still."""


def digest(state: dict) -> dict:
    """{name: SHA-256} of arrays, numbers, texts and generator states."""
    out = {}
    for name, x in state.items():
        raw = x.tobytes() + str((x.dtype, x.shape)).encode() if isinstance(x, np.ndarray) else repr(x).encode()
        out[name] = hashlib.sha256(raw).hexdigest()
    return out


def controller_state(arm, h) -> dict:
    """What G4's controllers keep outside the simulator's data (two_arm.py 451-493, handoff.py 121-137, signals.py 90-104), found by going through the objects, so that a new
    attribute is not forgotten. Models, functions and the simulator's own data are left out; those are the business of ``physics_state``."""
    out = {}
    for who, obj in (("arm", arm), ("handoff", h), ("monitor", h.mon)):
        for k, v in sorted(vars(obj).items()):
            if isinstance(v, np.random.Generator):
                out[f"{who}.{k}"] = repr(v.bit_generator.state)
            elif isinstance(v, np.ndarray):
                out[f"{who}.{k}"] = v.copy()
            elif isinstance(v, (int, float, str, bool, type(None), tuple)):
                out[f"{who}.{k}"] = v
            elif isinstance(v, list) and all(isinstance(x, (int, float, str)) for x in v):
                out[f"{who}.{k}"] = list(v)
            elif isinstance(v, dict) and k in ("acc", "min_support", "unsupported_steps", "start"):
                out[f"{who}.{k}"] = {a: b if not isinstance(b, np.ndarray) else b.tolist() for a, b in v.items()}
    out["monitor.samples"] = {ph: len(s) for ph, s in h.mon.samples.items()}
    out["handoff.trace"] = len(h.trace)
    return out


def physics_state(d, names) -> dict:
    """Arrays of the simulator's data by name. For MuJoCo: everything of mjSTATE_INTEGRATION (time, qpos, qvel, act, qacc_warmstart, ctrl, applied forces, mocap, equality switches,
    user data) AND what the controllers read without a new forward pass: xpos, xmat, site_xmat, sensordata, actuator_force, cvel, contacts."""
    return {f"data.{n}": np.array(getattr(d, n), copy=True) for n in names}


class Pause:
    """``ask(moment) -> list of operations or None``. ``start``: arm A's joints with which the first operation after the pause must begin (compile.py, P1), or None."""

    def __init__(self, ask, state_of, globals_of=lambda: {}):
        self.ask, self.state_of, self.globals_of = ask, state_of, globals_of
        self.log, self.refused = [], None

    def _all(self, arm, h) -> dict:
        return digest({**self.state_of(arm, h), **{f"global.{k}": v for k, v in self.globals_of().items()}})

    def resume(self, ops: list, i: int, rec: dict, arm, h) -> bool:
        before = self._all(arm, h)
        moment = {"time": float(arm.d.time), "steps": int(h.k), "state_sha256": hashlib.sha256(repr(sorted(before.items())).encode()).hexdigest()}
        new = self.ask(moment)
        after = self._all(arm, h)
        if before != after:
            raise NotStill(f"changed during the pause: {sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))[:8]}")
        self.log.append({"op": i, **moment, "operations": None if new is None else len(new)})
        if new is None:
            self.refused = "no plan"
            return False
        if any(o["op"] not in ("turn", "carry", "b_receive", "a_receive", "pause") for o in new) or \
                any(o["op"] != "b_receive" and (o.get("plan") or {}).get("chosen") is None for o in new):          # the same demand as seq_tour.py line 283
            raise ValueError("the plan after the pause is not completely compiled")
        ops[i:i + 1] = new                                   # the list that the tour is walking through: no index of a later operation changes
        rec["ops"] = [o["op"] + (":" + o["move"] if o["op"] == "turn" else "") for o in ops]
        return True


def pause_op(q_start) -> dict:
    """The operation "pause". ``q_start``: arm A's joints where it stands; as in every first operation of a compiled plan (compile.py line 584). ``chosen`` only satisfies the demand of
    seq_tour.py line 283 that every operation of a plan is compiled."""
    return {"op": "pause", "nomA": {"kind": "fk", "q": [float(x) for x in q_start]}, "plan": {"chosen": "comes out of the pause"}}
