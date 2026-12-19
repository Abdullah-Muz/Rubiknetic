"""The G4 executor's phase sequence for a compiled plan (DRAFT; UNSCORED; D54, 2026-12-19).

``expand(plan)`` lists, for a compiled plan (``experiments/D28_g4_planner/compile.py`` output: ``ops`` + ``steps``),
every phase ``experiments/D28_g4_planner/seq_tour.py`` runs on the CLEAN path (no retry, no robot-signal stop), in
order, with the name ``run_phase`` gives it and the cube situation at the phase END.

FACT (``seq_tour.py`` at e32ff89, read-only; re-check against the frozen G4 executor before any scored use):
  start       H0 (0.5 s step + F/T tare)
  turn        Z_<tag> (holder re-centre, RECENTRE on), TP_<tag>, TA_<tag>, TURN_<tag>, TR_<tag>; tag = "t<k>" with k
              the number of handoffs so far, "+" appended while the tag exists (several turns after one handoff)
  carry       C1_park, C2_carry, C3_unpark (only if the next op is not a b_receive and not the end); a repeated name
              gets "#n" (``run_phase``: n = earlier uses + 1)
  b_receive k Z_k, P1_k, H1_k, H2_k, H3_k, H4_k, H5_k, H6_k   (k counts handoffs from 1)
  a_receive k Z_k, T1_k, R1_k, R2_k, R3_k, R4_k, R5_k, R6_k
  end         HOLD_end (HO.HOLD_S = 5.0 s); SAFE_STOP (1.0 s) only after a stop (not on the clean path)
Settle times are the commanded holds at the end of each phase (seq_tour / D26 handoff.py). The cube orientation
changes only in C2_carry (FACT: a handoff passes the cube in place at C; ``steps[i]["R_after"]`` of a reorient); turn
steps carry the orientation string, which ``expand`` checks against its own tracking.

INFERENCE (from what each phase commands; S3 note §1): contact motion in H2-H4, R2-R4 and TURN; both arms hold in
H2-H3 and R2-R3. The other arm's posture at a phase end is named coarsely (``OTHER_*``) for the visibility model.

Nothing here reads simulator state: the input is the compiled plan only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

#: cube -> world rotation at the G2 start (U = +x, B = +z). FACT: copy of D22 graph.py RC_G2 (columns: world
#: directions of the cube axes x = R, y = B, z = U).
RC_G2 = ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
G2_A_GRASP = "COAX-p97:n-x:y+y"   # FACT: D22 graph.start_states (arm A's G2 grasp at the tour start)
HOLD_END_S = 5.0          # FACT: D26 handoff.py HOLD_S
SAFE_STOP_S = 1.0         # FACT: seq_tour SAFE_STOP settle

# other arm's posture at a phase end (coarse; ASSUMPTION for visibility only)
OTHER_START = "start_pre_grasp"        # B at its start pose (+x pre-grasp)
OTHER_PRE = "pre_grasp"                # B at its +x pre-grasp / turn approach at +x
OTHER_SIDE_APPROACH = "side_approach"  # B at the approach pose of a +-y turn (open, not touching)
OTHER_OPEN_AT_CUBE = "open_at_cube"    # the other arm open around the cube (pads in place, not closed)
OTHER_PARKED = "parked"                # B 100 mm above its pre-grasp
OTHER_RETREATED = "retreated"          # the giver after release and retreat
OTHER_APPROACH = "approach"            # A at its approach pose after the transit
OTHER_HOLDING = "holding"              # both arms hold (contact phases)


@dataclass(frozen=True)
class PhaseSpec:
    contact_motion: bool          # contacts change or the cube moves during the phase
    settle_s: float               # commanded hold at the phase end (nominal)


#: family -> spec. FACT for the settle values (seq_tour / D26), INFERENCE for contact_motion (S3 note §1).
SPECS: dict[str, PhaseSpec] = {
    "H0": PhaseSpec(False, 0.5),
    "Z": PhaseSpec(False, 0.3),           # closed-loop steps, each followed by a 0.3 s settle
    "TP": PhaseSpec(False, 0.3),          # +x 0.3 s; +-y 0.5 s (set in expand)
    "TA": PhaseSpec(False, 1.0),
    "TURN": PhaseSpec(True, 0.0),
    "TR": PhaseSpec(False, 0.3),          # +x 0.3 s; +-y 0.5 s (set in expand)
    "C1": PhaseSpec(False, 0.3),
    "C2": PhaseSpec(False, 1.0),          # the carry itself moves the cube; the 1.0 s hold follows (if the rule is silent)
    "C3": PhaseSpec(False, 0.3),
    "P1": PhaseSpec(False, 0.3),
    "H1": PhaseSpec(False, 1.0),
    "H2": PhaseSpec(True, 0.3),
    "H3": PhaseSpec(True, 0.5),
    "H4": PhaseSpec(True, 0.3),
    "H5": PhaseSpec(False, 0.3),
    "H6": PhaseSpec(False, 1.0),
    "T1": PhaseSpec(False, 0.5),
    "R1": PhaseSpec(False, 0.5),
    "R2": PhaseSpec(True, 0.3),
    "R3": PhaseSpec(True, 0.5),
    "R4": PhaseSpec(True, 0.3),
    "R5": PhaseSpec(False, 0.3),
    "R6": PhaseSpec(False, 1.0),
    "HOLD_end": PhaseSpec(False, HOLD_END_S),
}

#: phases in which the cube is carried / rotated during the phase but still at its end (the carry): their
#: observation instant is after the end-of-phase settle.
MOVES_CUBE_THEN_SETTLES = ("C2",)


class PlanMismatch(ValueError):
    """The compiled plan is not internally consistent with this module's reading of the executor."""


@dataclass(frozen=True)
class Grip:
    arm: str                      # "A" or "B"
    gid: str                      # D22 grasp id in WORLD axes, e.g. "COAX-p97:n-x:y+y"
    closed: bool                  # pads closed on the cube (False: open around it, pads in place)


@dataclass(frozen=True)
class Phase:
    index: int
    name: str                     # executor phase name (seq_tour run_phase naming)
    family: str                   # SPECS key
    op_index: int | None          # index into plan["ops"] (None: H0 / HOLD_end)
    op: str | None
    holder: str | None            # "A", "B" or "AB" at the phase end
    other: str                    # posture of the non-holding arm at the phase end (OTHER_*)
    contact_motion: bool
    settle_s: float
    R: tuple                      # commanded cube -> world rotation at the phase end (3x3 nested tuple)
    grips: tuple                  # Grip at the cube at the phase end
    move: str | None = None       # turn phases: the commanded move (cube notation)
    turn_side: str | None = None  # turn phases: "+x", "+y", "-y"
    turns_before: int = 0         # turns completed before this phase ends (TURN counts at its own end)
    extra: dict = field(default_factory=dict)


def orientation_matrix(text: str) -> np.ndarray:
    """"U+x/B+z" -> cube -> world rotation (cube axes x = R, y = B, z = U as columns)."""
    try:
        u, b = text.split("/")
        assert u[0] == "U" and b[0] == "B"
        zu, yb = _axis(u[1:]), _axis(b[1:])
    except Exception as e:                                            # noqa: BLE001
        raise PlanMismatch(f"orientation {text!r}: {e}") from e
    R = np.column_stack([np.cross(yb, zu), yb, zu])
    if round(float(np.linalg.det(R))) != 1:
        raise PlanMismatch(f"orientation {text!r} is not a rotation")
    return R


def _axis(s: str) -> np.ndarray:
    v = np.zeros(3)
    v["xyz".index(s[1])] = 1.0 if s[0] == "+" else -1.0
    return v


def _tup(R) -> tuple:
    return tuple(tuple(float(x) for x in row) for row in np.asarray(R, float))


def _step_kind(op: str) -> str:
    return {"turn": "turn", "carry": "reorient", "b_receive": "handoff", "a_receive": "handoff"}[op]


def expand(plan: dict, recentre: bool = True) -> list[Phase]:
    """Clean-path phase sequence of a compiled plan (see module docstring). Raises PlanMismatch if the plan's
    ops / steps / orientations / A grasps are inconsistent with each other."""
    if plan.get("fail"):
        raise PlanMismatch(f"plan is a planner failure: {plan['fail']}")
    ops, steps = plan["ops"], plan["steps"]
    if len(ops) != len(steps):
        raise PlanMismatch(f"{len(ops)} ops vs {len(steps)} steps")
    out: list[Phase] = []
    used: dict[str, int] = {}
    R = np.array(RC_G2, float)
    a_gid = G2_A_GRASP
    k, turns, turn_tags = 0, 0, set()

    def add(base: str, family: str, op_i, holder, other, grips, **kw):
        name = base
        if base in used:                                  # run_phase: "#n", n = earlier uses + 1
            name = f"{base}#{used[base] + 1}"
        used[base] = used.get(base, 0) + 1
        spec = SPECS[family]
        settle = kw.pop("settle_s", spec.settle_s)
        out.append(Phase(len(out), name, family, op_i, None if op_i is None else ops[op_i]["op"], holder, other,
                         spec.contact_motion, settle, _tup(R), tuple(grips), turns_before=turns, **kw))

    A_closed = lambda g: Grip("A", g, True)                           # noqa: E731
    add("H0", "H0", None, "A", OTHER_START, [A_closed(a_gid)])
    for i, (op, st) in enumerate(zip(ops, steps)):
        kind = op["op"]
        if st["kind"] != _step_kind(kind):
            raise PlanMismatch(f"op {i} {kind} vs step kind {st['kind']}")
        nxt = ops[i + 1]["op"] if i + 1 < len(ops) else None
        if kind == "turn":
            if op["A_gid"] != a_gid:
                raise PlanMismatch(f"op {i}: turn with A at {op['A_gid']}, tracked {a_gid}")
            if "orientation" in st and not np.allclose(orientation_matrix(st["orientation"]), R):
                raise PlanMismatch(f"op {i}: turn orientation {st['orientation']} differs from the tracked one")
            if st.get("move") != op["move"]:
                raise PlanMismatch(f"op {i}: step move {st.get('move')} vs op move {op['move']}")
            tag = f"t{k}"
            while tag in turn_tags:
                tag += "+"
            turn_tags.add(tag)
            side = op["side"]
            b_turn = st["edge"][2]
            short = 0.3 if side == "+x" else 0.5
            g_a = A_closed(a_gid)
            if recentre:
                add(f"Z_{tag}", "Z", i, "A", OTHER_PRE, [g_a])
            add(f"TP_{tag}", "TP", i, "A", OTHER_PRE if side == "+x" else OTHER_SIDE_APPROACH, [g_a],
                settle_s=short, move=op["move"], turn_side=side)
            add(f"TA_{tag}", "TA", i, "A", OTHER_OPEN_AT_CUBE, [g_a, Grip("B", b_turn, False)], move=op["move"],
                turn_side=side)
            turns += 1                                                     # the TURN phase ends with the layer turned
            add(f"TURN_{tag}", "TURN", i, "A", OTHER_OPEN_AT_CUBE, [g_a, Grip("B", b_turn, False)], move=op["move"],
                turn_side=side)
            add(f"TR_{tag}", "TR", i, "A", OTHER_PRE, [g_a], settle_s=short, move=op["move"], turn_side=side)
        elif kind == "carry":
            if op["plan"].get("from") != a_gid:
                raise PlanMismatch(f"op {i}: carry from {op['plan'].get('from')}, tracked {a_gid}")
            if not np.allclose(np.array(st["R_before"], float), R):
                raise PlanMismatch(f"op {i}: reorient R_before differs from the tracked orientation")
            add("C1_park", "C1", i, "A", OTHER_PARKED, [A_closed(a_gid)])
            R = np.array(st["R_after"], float)
            if not np.allclose(orientation_matrix(st["to"]), R):
                raise PlanMismatch(f"op {i}: reorient 'to' {st['to']} differs from R_after")
            a_gid = op["A_gid"]
            add("C2_carry", "C2", i, "A", OTHER_PARKED, [A_closed(a_gid)])
            if nxt not in ("b_receive", None):
                add("C3_unpark", "C3", i, "A", OTHER_PRE, [A_closed(a_gid)])
        elif kind == "b_receive":
            if op["A_gid"] != a_gid:
                raise PlanMismatch(f"op {i}: b_receive with A at {op['A_gid']}, tracked {a_gid}")
            k += 1
            b_gid = op["B_gid"]
            gA, gB = A_closed(a_gid), Grip("B", b_gid, True)
            if recentre:
                add(f"Z_{k}", "Z", i, "A", OTHER_PRE, [gA])
            add(f"P1_{k}", "P1", i, "A", OTHER_PRE, [gA])
            add(f"H1_{k}", "H1", i, "A", OTHER_OPEN_AT_CUBE, [gA, Grip("B", b_gid, False)])
            add(f"H2_{k}", "H2", i, "AB", OTHER_HOLDING, [gA, gB])
            add(f"H3_{k}", "H3", i, "AB", OTHER_HOLDING, [gA, gB])
            add(f"H4_{k}", "H4", i, "B", OTHER_OPEN_AT_CUBE, [Grip("A", a_gid, False), gB])
            add(f"H5_{k}", "H5", i, "B", OTHER_RETREATED, [gB])
            add(f"H6_{k}", "H6", i, "B", OTHER_RETREATED, [gB])
            a_gid = None                                                   # A has no grasp until it receives
        elif kind == "a_receive":
            if op["plan"].get("to") != op["A_gid"]:
                raise PlanMismatch(f"op {i}: a_receive plan 'to' {op['plan'].get('to')} vs A_gid {op['A_gid']}")
            k += 1
            b_gid = op["B_gid"]
            new_a = op["A_gid"]
            gB, gA = Grip("B", b_gid, True), Grip("A", new_a, True)
            if recentre:
                add(f"Z_{k}", "Z", i, "B", OTHER_RETREATED, [gB])
            add(f"T1_{k}", "T1", i, "B", OTHER_APPROACH, [gB])
            add(f"R1_{k}", "R1", i, "B", OTHER_OPEN_AT_CUBE, [gB, Grip("A", new_a, False)])
            add(f"R2_{k}", "R2", i, "AB", OTHER_HOLDING, [gA, gB])
            add(f"R3_{k}", "R3", i, "AB", OTHER_HOLDING, [gA, gB])
            add(f"R4_{k}", "R4", i, "A", OTHER_OPEN_AT_CUBE, [gA, Grip("B", b_gid, False)])
            add(f"R5_{k}", "R5", i, "A", OTHER_PRE, [gA])
            add(f"R6_{k}", "R6", i, "A", OTHER_PRE, [gA])
            a_gid = new_a
        else:
            raise PlanMismatch(f"op {i}: unknown op {kind!r}")
    if a_gid is None:
        raise PlanMismatch("plan ends with B holding; the executor's HOLD_end assumes A holds")
    add("HOLD_end", "HOLD_end", None, "A", OTHER_PRE, [A_closed(a_gid)])
    return out


def phase_names(plan: dict, recentre: bool = True) -> list[str]:
    return [p.name for p in expand(plan, recentre)]
