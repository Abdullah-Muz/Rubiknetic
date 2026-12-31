"""D63: the pausing tour as an openly named version of G4's ``seq_tour.py`` (PROPOSAL; UNSCORED; SWITCHED OFF; 2026-12-24, fitted to the robot that aims on 2026-12-31). No MuJoCo; never run with a simulator.

G4's file is not touched. This module takes its text (pinned by git blob, the file of round 4 on main, 40235ea2), makes the replacements in ``EDITS``, each of
which must fit exactly once, and gives the text of a module of its own name, ``seq_tour_pausing``. ``undo`` gives G4's text back, byte for byte: nothing else differs.

What the replacements do. Without an operation "pause" in the plan, none has an effect on the tour itself:
  1. module variables PAUSE (the object that is asked for the rest of the plan, ``pause.Pause``; None as delivered) and PROGRAM (name and hashes of this version, set by ``load``)
  2. the checks of an injected fault wait for the operation they are about
  3. the record names this program, its pauses and a fault that is asked for relative to a pause: a record of this version is never a record of G4's file
  4. the check of arm B's start posture becomes a function, because the sideways turns that need it may only be known after the pause
  5. the carry asks for the next operation when it needs to know it, after the cube has been turned and before arm B comes down again: a pause may lie exactly there
  6. the loop: a "pause" is replaced by the operations that come out of it, at its place in the list; without a plan that fits the tour ends in SAFE_STOP, state KNOWN, with the pause's own reason

  7. (ninth replacement, three places, ``NINTH``) aiming. G4's file works out arm A's angles once, at the start, from the whole plan. Here a pause is no operation for that rule, and when a pause
     has given operations the angles are worked out again: from the operations really flown and the new rest. The rule itself is G4's aim.py, unchanged. A receive that is flown already cannot
     be given another angle any more: if the whole plan asks for one (a half turn that comes out of a pause directly after a receive of arm A), the plan does not fit, and the tour ends in SAFE_STOP.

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
BLOB = "65a46f0de300a808c234cc0b5b2da4ee4021c70e"            # the file at 40235ea2 (main, robot of round 4)
BESIDE = {"aim.py": "ed1ee1da91a7a589ec484332713d2d1bc861e517", "aim_numbers.json": "d2049418cca3e50d74845cf2c7d4ecdf6bc71f59", "turn_log.py": "f2a80702348075634ef44cf3dce5e5a462bbc43d"}  # what it loads from its own folder
NAME = "seq_tour_pausing"
ENABLED = False                                             # PROPOSAL, not reviewed, never run with a simulator

EIGHT = (                                                    # unchanged since round 3's file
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

NINTH = (                                                    # aiming (P-277): applied after the eight; the second and third place lie in the text of the fifth
    ("""    if AIM:
        aim, rec["aim"] = AM.angles(ops)
""", """    def angles_of(ops):                              # D63: G4's own rule, for the operations that are known; a pause is none
        return AM.angles([o for o in ops if o["op"] != "pause"])

    if AIM:
        aim, rec["aim"] = angles_of(ops)
"""),
    ("""            check_B_start(whole)
""", """            check_B_start(whole)
            if AIM:                                  # D63: a receive that is flown already keeps its angle; the whole plan must not want another one
                new, _ = angles_of(whole)
                for n in range(1, 1 + sum(o["op"] in ("a_receive", "b_receive") for o in whole[:i])):
                    assert new.get(n) == aim.get(n), (f"receive {n} was flown with the angle {aim.get(n)}, the plan that came out of the pause needs {new.get(n)}: "
                                                      "a half turn directly after a receive of arm A must be known before the receive")
"""),
    ("""        return bool(got)
""", """        if got and AIM:                              # D63: the operations really flown and the new rest
            new, rec["aim"] = angles_of(ops)
            aim.clear()
            aim.update(new)
        return bool(got)
"""),
)
EDITS = EIGHT + NINTH


def blob(raw: bytes) -> str:
    raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def original(path: Path = SOURCE) -> str:
    raw = Path(path).read_bytes().replace(b"\r\n", b"\n")
    if blob(raw) != BLOB:
        raise RuntimeError(f"{path} is not G4's file of round 4 ({BLOB[:8]}); the pausing version must be looked at again")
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
    return {"name": NAME, "sha256": hashlib.sha256(text.encode()).hexdigest(), "made_from": {"file": SOURCE.relative_to(REPO).as_posix(), "git_blob": BLOB}, "edits": len(EDITS), "beside_git_blobs": BESIDE,
            "pause_py_sha256": hashlib.sha256((HERE / "pause.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest(), "note": "G5's / G6's version of the tour with pauses; not G4's file"}


def load(handoff, pause=None, *, text: str | None = None, name: str = NAME) -> types.ModuleType:
    """A module with the pausing text on top of ``handoff`` (what G4's file imports as ``HO``). ``text``: another version, for the comparison."""
    if not ENABLED and not getattr(handoff, "TOY", False):
        raise RuntimeError("the pausing tour is switched off: not reviewed, never run with a simulator")
    mod = types.ModuleType(name)
    mod.__file__ = str(HERE / f"{NAME}.py")                  # its own name (no such file is written); seq_tour.py uses it only to find D26 beside its own folder, which is the same from here
    beside = {n: blob((SOURCE.parent / n).read_bytes()) for n in BESIDE}
    if beside != BESIDE:
        raise RuntimeError(f"not round 4's: {[n for n in BESIDE if beside[n] != BESIDE[n]]}; the pausing version must be looked at again")
    before = sys.modules.get("handoff"), list(sys.path)
    sys.modules["handoff"] = handoff
    sys.path.insert(0, str(SOURCE.parent))                   # aim.py and turn_log.py lie beside G4's file, not beside this one
    try:
        text = pausing(original()) if text is None else text
        exec(compile(text, f"<{name}>", "exec"), mod.__dict__)
        if "PROGRAM" in mod.__dict__:
            mod.PROGRAM = program(text)
        for n in ("aim", "turn_log"):
            if Path(sys.modules[n].__file__).resolve() != SOURCE.parent / f"{n}.py":
                raise RuntimeError(f"{n} came from {sys.modules[n].__file__}")
    finally:
        sys.path[:] = before[1]
        if before[0] is None:
            sys.modules.pop("handoff")
        else:
            sys.modules["handoff"] = before[0]
    if pause is not None:
        mod.PAUSE = pause
    return mod
