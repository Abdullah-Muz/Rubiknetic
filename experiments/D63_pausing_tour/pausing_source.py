"""D63: the pausing tour as an openly named version of G4's ``seq_tour.py`` (PROPOSAL; UNSCORED; SWITCHED OFF; 2026-12-24). No MuJoCo; never run with a simulator.

G4's file is not touched. This module takes its text (pinned by git blob, the file of round 3, 49cac47f), makes the replacements in ``EDITS``, each of
which must fit exactly once, and gives the text of a module of its own name, ``seq_tour_pausing``. ``undo`` gives G4's text back, byte for byte: nothing else differs.

What the replacements do. Without an operation "pause" in the plan, none has an effect on the tour itself:
  1. module variables PAUSE (the object that is asked for the rest of the plan, ``pause.Pause``; None as delivered) and PROGRAM (name and hashes of this version, set by ``load``)
  2. the checks of an injected fault wait for the operation they are about
  3. the record names this program, its pauses and a fault that is asked for relative to a pause: a record of this version is never a record of G4's file
  4. the check of arm B's start posture becomes a function, because the sideways turns that need it may only be known after the pause
  5. the carry asks for the next operation when it needs to know it, after the cube has been turned and before arm B comes down again: a pause may lie exactly there
  6. the loop: a "pause" is replaced by the operations that come out of it, at its place in the list; without a plan that fits the tour ends in SAFE_STOP, state KNOWN, with the pause's own reason

``load(handoff)`` makes the module. With the real ``handoff`` it refuses: ``ENABLED`` is False and stays so until this has been reviewed and G4's freeze is over.
"""
from __future__ import annotations

import hashlib
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE = REPO / "experiments/D28_g4_planner/seq_tour.py"
BLOB = "6d77ad2e290c20c1a75303e508ee0dccc396949a"            # the file at 49cac47f
NAME = "seq_tour_pausing"
ENABLED = False                                             # PROPOSAL, not reviewed, never run with a simulator

EDITS = (
    ("FAULT, FAULT_OP = None, None\n",
     "FAULT, FAULT_OP = None, None\nPAUSE = None                                         # D63: gives the rest of the plan at an operation \"pause\"; None: none is accepted\n"
     "PROGRAM = None                                       # D63: name and hashes of this version, set by pausing_source.load\n"),
    ("""    if FAULT is not None:                            # P-181: the fault's operation kind, after at least one turn
        assert FAULT in FAULTS and""", """    def check_fault(ops, FAULT, FAULT_OP):           # D63: a function, called here and again when a pause has given operations
        first = next((i for i, o in enumerate(ops) if o["op"] == "pause"), None)
        if FAULT is None or (first is not None and FAULT_OP is not None and FAULT_OP >= first):
            return                                   # D63: no fault, or its operation is not known yet
        assert FAULT in FAULTS and"""),
    ("""    rec.update({"stop_mode": "robot signals (P-181 R1); oracle audit only",
""", """    check_fault(ops, FAULT, FAULT_OP)
    rec.update({"program": PROGRAM, "pauses": [], "fault_asked_for": getattr(PAUSE, "fault", None)})      # D63: not G4's file
    rec.update({"stop_mode": "robot signals (P-181 R1); oracle audit only",
"""),
    ("""    if any(o["op"] == "turn" and o["side"] != "+x" for o in ops):
        q_sim = np.array(arm.q0B, float)
""", """    def check_B_start(ops):                          # D63: a function, called here and again when a pause has given operations
        if not any(o["op"] == "turn" and o["side"] != "+x" for o in ops):
            return
        q_sim = np.array(arm.q0B, float)
"""),
    ("""        rec["B_start_posture_minus_plan_rad"] = (q_sim - q_plan).round(4).tolist()
    d2 = HO.mujoco.MjData(arm.m)
""", """        rec["B_start_posture_minus_plan_rad"] = (q_sim - q_plan).round(4).tolist()
    check_B_start(ops)

    def resume(i):                                   # D63: a "pause" at place i becomes the operations that follow it; False: there is no plan that fits
        global FAULT, FAULT_OP
        if PAUSE is None:
            raise RuntimeError("an operation \\"pause\\" in a tour without a pause")

        def check(whole, fault):                     # before anything moves: the same checks as for a plan at the start
            check_fault(whole, *(fault or (FAULT, FAULT_OP)))
            check_B_start(whole)
        got = PAUSE.resume(ops, i, rec, arm, h, check, FAULTS)
        if isinstance(got, tuple):                   # a fault that was asked for relative to the pause
            FAULT, FAULT_OP = got
            rec["fault"] = {"id": FAULT, "op": FAULT_OP, "op_kind": FAULTS[FAULT]}
        return bool(got)
    d2 = HO.mujoco.MjData(arm.m)
"""),
    ("""        if unpark:
            log["phases"].append(run_phase("C3_unpark", back))
""", """        if unpark():                                 # D63: asked only now, the next operation may come out of a pause
            log["phases"].append(run_phase("C3_unpark", back))
"""),
    ("""                nxt = ops[i_op + 1]["op"] if i_op + 1 < len(ops) else None
                clog, stop = carry(op, unpark=nxt not in ("b_receive", None))
""", """                def unpark(i=i_op + 1):              # D63
                    while i < len(ops) and ops[i]["op"] == "pause":
                        if not resume(i):
                            return True              # no plan: arm B comes down, the loop then stops at the pause
                    return (ops[i]["op"] if i < len(ops) else None) not in ("b_receive", None)
                clog, stop = carry(op, unpark=unpark)
"""),
    ("""            if rec["safe_stop"]:
                break
            if op["op"] == "turn":
""", """            if rec["safe_stop"]:
                break
            while op is not None and op["op"] == "pause" and getattr(PAUSE, "refused", None) is None and resume(i_op):
                op = ops[i_op] if i_op < len(ops) else None      # D63: replaced in place, so that every number of an operation is that of the whole plan
            if op is None:                           # D63: pictures only, and nothing follows
                break
            if op["op"] == "pause":
                rec["safe_stop"] = {"k": k, "op": i_op, "reason": PAUSE.refused, "t": float(d.time), "state": "KNOWN",
                                    "holder": PAUSE.holder}
                break
            if op["op"] == "turn":
"""),
)


def blob(raw: bytes) -> str:
    raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def original(path: Path = SOURCE) -> str:
    raw = Path(path).read_bytes().replace(b"\r\n", b"\n")
    if blob(raw) != BLOB:
        raise RuntimeError(f"{path} is not G4's file of round 3 ({BLOB[:8]}); the pausing version must be looked at again")
    return raw.decode("utf-8")


def pausing(text: str) -> str:
    for old, new in EDITS:
        if text.count(old) != 1 or text.count(new):
            raise RuntimeError(f"an edit does not fit exactly once: {old[:60]!r}")
        text = text.replace(old, new)
    return text


def undo(text: str) -> str:
    for old, new in reversed(EDITS):
        if text.count(new) != 1:
            raise RuntimeError(f"an edit is not there exactly once: {new[:60]!r}")
        text = text.replace(new, old)
    return text


def program(text: str) -> dict:
    """What the record says about the program: its own name, and G4's hash beside its own."""
    return {"name": NAME, "sha256": hashlib.sha256(text.encode()).hexdigest(), "made_from": {"file": SOURCE.relative_to(REPO).as_posix(), "git_blob": BLOB}, "edits": len(EDITS),
            "pause_py_sha256": hashlib.sha256((HERE / "pause.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest(), "note": "G5's / G6's version of the tour with pauses; not G4's file"}


def load(handoff, pause=None, *, text: str | None = None, name: str = NAME) -> types.ModuleType:
    """A module with the pausing text on top of ``handoff`` (what G4's file imports as ``HO``). ``text``: another version, for the comparison."""
    if not ENABLED and not getattr(handoff, "TOY", False):
        raise RuntimeError("the pausing tour is switched off: not reviewed, never run with a simulator")
    mod = types.ModuleType(name)
    mod.__file__ = str(HERE / f"{NAME}.py")                  # its own name (no such file is written); seq_tour.py uses it only to find D26 beside its own folder, which is the same from here
    before = sys.modules.get("handoff"), list(sys.path)
    sys.modules["handoff"] = handoff
    try:
        text = pausing(original()) if text is None else text
        exec(compile(text, f"<{name}>", "exec"), mod.__dict__)
        if "PROGRAM" in mod.__dict__:
            mod.PROGRAM = program(text)
    finally:
        sys.path[:] = before[1]
        if before[0] is None:
            sys.modules.pop("handoff")
        else:
            sys.modules["handoff"] = before[0]
    if pause is not None:
        mod.PAUSE = pause
    return mod
